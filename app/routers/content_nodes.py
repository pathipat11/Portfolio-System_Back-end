from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from app.core.auth import get_current_user, get_db
from app.models.content_node import ContentNode
from app.models.audit_log import AuditLog
from app.models.enums import PublishStatus
from app.schemas.content_node import NodeCreate, NodeUpdate, NodeMove
from app.policies.rbac import can_manage_team, can_publish_node
from sqlalchemy import asc

router = APIRouter(prefix="/nodes", tags=["Content"])

@router.post("/")
def create_node(
    payload: NodeCreate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    if not can_manage_team(db, user, payload.team_id):
        raise HTTPException(403, "Permission denied")

    node = ContentNode(
        **payload.model_dump(),
        created_by=user.id,
    )
    db.add(node)
    db.flush()

    db.add(
        AuditLog(
            actor_id=user.id,
            action="node.create",
            entity_type="content_node",
            entity_id=node.id,
            meta={
                "team_id": payload.team_id,
                "title": payload.title,
            },
        )
    )

    db.commit()
    return node

@router.put("/{node_id}")
def update_node(
    node_id: str,
    payload: NodeUpdate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    node = db.get(ContentNode, node_id)
    if not node:
        raise HTTPException(404, "Node not found")

    if not can_manage_team(db, user, node.team_id):
        raise HTTPException(403, "Permission denied")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(node, field, value)

    node.updated_by = user.id

    db.add(
        AuditLog(
            actor_id=user.id,
            action="node.update",
            entity_type="content_node",
            entity_id=node.id,
            meta={"team_id": str(node.team_id)},
        )
    )

    db.commit()
    return node

@router.post("/{node_id}/move")
def move_node(
    node_id: str,
    payload: NodeMove,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    node = db.get(ContentNode, node_id)
    if not node:
        raise HTTPException(404)

    if not can_manage_team(db, user, node.team_id):
        raise HTTPException(403)

    node.parent_id = payload.new_parent_id
    node.sort_order = payload.new_sort_order
    node.updated_by = user.id

    db.add(
        AuditLog(
            actor_id=user.id,
            action="node.move",
            entity_type="content_node",
            entity_id=node.id,
            meta={
                "team_id": str(node.team_id),
                "new_parent_id": payload.new_parent_id,
            },
        )
    )

    db.commit()
    return {"status": "moved"}

@router.post("/{node_id}/publish")
def publish_node(
    node_id: str,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    node = db.get(ContentNode, node_id)
    if not node:
        raise HTTPException(404)

    if not can_publish_node(db, user, node.team_id):
        raise HTTPException(403)

    node.status = PublishStatus.published
    node.published_at = datetime.utcnow()
    node.published_by = user.id

    db.add(
        AuditLog(
            actor_id=user.id,
            action="node.publish",
            entity_type="content_node",
            entity_id=node.id,
            meta={"team_id": str(node.team_id)},
        )
    )

    db.commit()
    return {"status": "published"}

@router.get("/{node_id}")
def get_node(
    node_id: str,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    node = db.get(ContentNode, node_id)
    if not node:
        raise HTTPException(404, "Node not found")

    if not can_manage_team(db, user, node.team_id):
        raise HTTPException(403, "Permission denied")

    return node


@router.delete("/{node_id}")
def delete_node(
    node_id: str,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    node = db.get(ContentNode, node_id)
    if not node:
        raise HTTPException(404)

    if not can_manage_team(db, user, node.team_id):
        raise HTTPException(403)

    db.delete(node)

    db.add(
        AuditLog(
            actor_id=user.id,
            action="node.delete",
            entity_type="content_node",
            entity_id=node.id,
            meta={"team_id": str(node.team_id), "title": node.title},
        )
    )

    db.commit()
    return {"status": "deleted"}

def _build_tree(nodes):
    by_parent = {}
    for n in nodes:
        by_parent.setdefault(str(n.parent_id) if n.parent_id else None, []).append(n)

    for k in by_parent.keys():
        by_parent[k].sort(key=lambda x: (x.sort_order, x.title))

    def make_node(n):
        nid = str(n.id)
        children = [make_node(c) for c in by_parent.get(nid, [])]
        return {
            "id": nid,
            "team_id": str(n.team_id),
            "parent_id": str(n.parent_id) if n.parent_id else None,
            "node_type": n.node_type,
            "title": n.title,
            "slug": n.slug,
            "status": n.status,
            "sort_order": n.sort_order,
            "children": children,
        }

    roots = [make_node(r) for r in by_parent.get(None, [])]
    return roots

@router.get("/team/{team_id}/tree")
def get_team_tree(
    team_id: str,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    if not can_manage_team(db, user, team_id):
        raise HTTPException(403)

    nodes = (
        db.query(ContentNode)
        .filter(ContentNode.team_id == team_id)
        .order_by(asc(ContentNode.sort_order), asc(ContentNode.title))
        .all()
    )
    return {"team_id": team_id, "tree": _build_tree(nodes)}

@router.get("/public/team/{team_id}/tree")
def get_public_team_tree(team_id: str, db: Session = Depends(get_db)):
    nodes = (
        db.query(ContentNode)
        .filter(ContentNode.team_id == team_id, ContentNode.status == PublishStatus.published)
        .order_by(asc(ContentNode.sort_order), asc(ContentNode.title))
        .all()
    )
    return {"team_id": team_id, "tree": _build_tree(nodes)}