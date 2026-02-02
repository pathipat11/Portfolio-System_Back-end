from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.auth import get_current_user, get_db
from app.models.user_vendor_access import UserVendorAccess
from app.models.audit_log import AuditLog
from app.models.user import User
from app.schemas.user_vendor_access import (
    UserVendorOverrideCreate,
    UserVendorOverrideRead,
)
from app.policies.rbac import can_manage_team_vendors

router = APIRouter(
    prefix="/teams/{team_id}/users/{user_id}/vendors",
    tags=["User Vendor Override"],
)

@router.post("/", response_model=UserVendorOverrideRead)
def set_user_vendor_override(
    team_id: UUID,
    user_id: UUID,
    payload: UserVendorOverrideCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not can_manage_team_vendors(db, user, team_id):
        raise HTTPException(403, "Permission denied")

    override = (
        db.query(UserVendorAccess)
        .filter_by(user_id=user_id, vendor_id=payload.vendor_id)
        .first()
    )

    if override:
        override.mode = payload.mode
        override.reason = payload.reason
    else:
        override = UserVendorAccess(
            user_id=user_id,
            vendor_id=payload.vendor_id,
            mode=payload.mode,
            reason=payload.reason,
            created_by=user.id,
        )
        db.add(override)
        db.flush()

    db.add(
        AuditLog(
            actor_id=user.id,
            action="user.vendor.override.set",
            entity_type="user_vendor_access",
            entity_id=override.id,
            meta={
                "team_id": str(team_id),
                "user_id": str(user_id),
                "vendor_id": str(payload.vendor_id),
                "mode": payload.mode,
            },
        )
    )

    db.commit()
    return override

@router.get("/", response_model=list[UserVendorOverrideRead])
def list_user_vendor_overrides(
    team_id: UUID,
    user_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # manager ดูได้ / user ดูของตัวเองได้
    if user.id != user_id and not can_manage_team_vendors(db, user, team_id):
        raise HTTPException(403)

    return (
        db.query(UserVendorAccess)
        .filter_by(user_id=user_id)
        .all()
    )

@router.delete("/{vendor_id}")
def remove_user_vendor_override(
    team_id: UUID,
    user_id: UUID,
    vendor_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not can_manage_team_vendors(db, user, team_id):
        raise HTTPException(403)

    override = (
        db.query(UserVendorAccess)
        .filter_by(user_id=user_id, vendor_id=vendor_id)
        .first()
    )
    if not override:
        raise HTTPException(404)

    db.delete(override)

    db.add(
        AuditLog(
            actor_id=user.id,
            action="user.vendor.override.remove",
            entity_type="user_vendor_access",
            entity_id=None,
            meta={
                "team_id": str(team_id),
                "user_id": str(user_id),
                "vendor_id": str(vendor_id),
            },
        )
    )

    db.commit()
    return {"status": "removed"}
