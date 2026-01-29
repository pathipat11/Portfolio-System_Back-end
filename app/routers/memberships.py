from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import get_db, get_current_user
from app.models.membership import TeamMembership
from app.models.team import Team
from app.models.audit_log import AuditLog
from app.schemas.membership import UpsertMembershipRequest, UpdateMembershipRoleRequest
from app.policies.rbac import is_admin, can_manage_department

router = APIRouter(prefix="/memberships", tags=["Memberships"])

@router.get("/user/{user_id}")
def list_user_memberships(
    user_id: str,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    # กันแอบส่อง: admin ดูได้หมด, user ดูของตัวเองได้
    if not (is_admin(user) or str(user.id) == user_id):
        return []

    rows = (
        db.query(TeamMembership)
        .filter(TeamMembership.user_id == user_id)
        .all()
    )
    return rows

@router.post("/upsert")
def upsert_membership(
    payload: UpsertMembershipRequest,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    team = db.get(Team, payload.team_id)
    if not team:
        raise HTTPException(404, "Team not found")

    # permission:
    # admin -> ok
    # super_manager -> ok (ถ้าคุม department นั้น)
    if not (is_admin(user) or can_manage_department(db, user, team.department_id)):
        raise HTTPException(403, "Permission denied")

    m = (
        db.query(TeamMembership)
        .filter(TeamMembership.user_id == payload.user_id, TeamMembership.team_id == payload.team_id)
        .first()
    )

    action = "member.add"
    if m:
        action = "member.role_change"
        m.role = payload.role
    else:
        m = TeamMembership(user_id=payload.user_id, team_id=payload.team_id, role=payload.role)
        db.add(m)

    db.add(
        AuditLog(
            actor_id=user.id,
            action=action,
            entity_type="team_membership",
            entity_id=m.id if getattr(m, "id", None) else None,
            meta={
                "team_id": payload.team_id,
                "user_id": payload.user_id,
                "role": payload.role,
            },
        )
    )
    
    db.commit()
    return {
        "status": "ok",
        "user_id": str(payload.user_id),
        "team_id": str(payload.team_id),
        "role": payload.role
    }

@router.patch("/{user_id}/{team_id}")
def update_membership(
    user_id: str,
    team_id: str,
    payload: UpdateMembershipRoleRequest,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(404, "Team not found")

    if not (is_admin(user) or can_manage_department(db, user, team.department_id)):
        raise HTTPException(403, "Permission denied")

    m = (
        db.query(TeamMembership)
        .filter(TeamMembership.user_id == user_id, TeamMembership.team_id == team_id)
        .first()
    )
    if not m:
        raise HTTPException(404, "Membership not found")

    old = m.role
    m.role = payload.role

    db.add(
        AuditLog(
            actor_id=user.id,
            action="member.role_change",
            entity_type="team_membership",
            entity_id=m.id,
            meta={"team_id": team_id, "user_id": user_id, "from": old, "to": payload.role},
        )
    )

    db.commit()
    return {"status": "ok"}