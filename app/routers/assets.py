from fastapi import APIRouter, Depends, HTTPException
from uuid import uuid4
from sqlalchemy.orm import Session

from app.services.s3 import s3
from app.core.auth import get_current_user, get_db
from app.core.config import settings
from app.models.asset import Asset, NodeAsset
from app.models.audit_log import AuditLog
from app.models.content_node import ContentNode
from app.policies.rbac import can_manage_team

router = APIRouter(prefix="/assets", tags=["Assets"])


@router.post("/presign")
def create_presigned_upload(
    file_name: str,
    content_type: str,
    user=Depends(get_current_user),
):
    if not settings.AWS_S3_BUCKET:
        raise HTTPException(500, "AWS_S3_BUCKET is not configured")

    key = f"uploads/{user.id}/{uuid4()}-{file_name}"

    url = s3.generate_presigned_url(
        "put_object",
        Params={
            "Bucket": settings.AWS_S3_BUCKET,
            "Key": key,
            "ContentType": content_type,
        },
        ExpiresIn=300,
    )

    return {
        "upload_url": url,
        "object_key": key,
        "bucket": settings.AWS_S3_BUCKET,
    }


@router.post("/")
def register_asset(
    bucket: str,
    object_key: str,
    file_name: str,
    mime_type: str,
    size_bytes: int,
    url: str | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    asset = Asset(
        bucket=bucket,
        object_key=object_key,
        file_name=file_name,
        mime_type=mime_type,
        size_bytes=size_bytes,
        url=url,
        uploaded_by=user.id,
    )
    db.add(asset)
    db.flush()

    db.add(
        AuditLog(
            actor_id=user.id,
            action="asset.upload",
            entity_type="asset",
            entity_id=asset.id,
            meta={"file_name": file_name},
        )
    )

    db.commit()
    db.refresh(asset)
    return asset


# ✅ attach asset เข้ากับ node (cover/attachment/gallery)
@router.post("/{asset_id}/attach")
def attach_asset_to_node(
    asset_id: str,
    node_id: str,
    usage: str = "attachment",
    sort_order: int = 0,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    node = db.get(ContentNode, node_id)
    if not node:
        raise HTTPException(404, "Node not found")

    if not can_manage_team(db, user, node.team_id):
        raise HTTPException(403, "Permission denied")

    asset = db.get(Asset, asset_id)
    if not asset:
        raise HTTPException(404, "Asset not found")

    link = NodeAsset(node_id=node.id, asset_id=asset.id, usage=usage, sort_order=sort_order)
    db.add(link)

    db.add(
        AuditLog(
            actor_id=user.id,
            action="node.asset.attach",
            entity_type="node_asset",
            entity_id=None,
            meta={"team_id": str(node.team_id), "node_id": str(node.id), "asset_id": str(asset.id), "usage": usage},
        )
    )

    db.commit()
    return {"status": "attached"}


@router.delete("/{asset_id}/detach")
def detach_asset_from_node(
    asset_id: str,
    node_id: str,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    node = db.get(ContentNode, node_id)
    if not node:
        raise HTTPException(404, "Node not found")

    if not can_manage_team(db, user, node.team_id):
        raise HTTPException(403, "Permission denied")

    link = db.query(NodeAsset).filter_by(node_id=node_id, asset_id=asset_id).first()
    if not link:
        raise HTTPException(404, "Link not found")

    db.delete(link)

    db.add(
        AuditLog(
            actor_id=user.id,
            action="node.asset.detach",
            entity_type="node_asset",
            entity_id=None,
            meta={"team_id": str(node.team_id), "node_id": str(node.id), "asset_id": str(asset_id)},
        )
    )

    db.commit()
    return {"status": "detached"}
