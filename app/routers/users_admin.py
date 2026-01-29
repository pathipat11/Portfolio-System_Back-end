from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import get_db
from app.models.user import User
from app.models.audit_log import AuditLog
from app.schemas.user_admin import SetGlobalRoleRequest
from app.policies.guards import require_admin

router = APIRouter(prefix="/admin/users", tags=["Admin: Users"])

@router.put("/{user_id}/global-role")
def set_global_role(
    user_id: str,
    payload: SetGlobalRoleRequest,
    db: Session = Depends(get_db),
    admin_user=Depends(require_admin),
):
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(404, "User not found")

    old = u.global_role
    u.global_role = payload.global_role

    db.add(
        AuditLog(
            actor_id=admin_user.id,
            action="user.global_role.change",
            entity_type="user",
            entity_id=u.id,
            meta={"from": str(old), "to": str(payload.global_role), "email": u.email},
        )
    )

    db.commit()
    return {"status": "ok"}

@router.put("/{user_id}/disable")
def disable_user(
    user_id: str,
    db: Session = Depends(get_db),
    admin_user=Depends(require_admin),
):
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(404, "User not found")

    u.is_active = False

    db.add(
        AuditLog(
            actor_id=admin_user.id,
            action="user.disable",
            entity_type="user",
            entity_id=u.id,
            meta={"email": u.email},
        )
    )
    db.commit()
    return {"status": "disabled"}