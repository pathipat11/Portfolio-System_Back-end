from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.auth import get_current_user, get_db
from app.models.vendor import Vendor
from app.models.audit_log import AuditLog
from app.models.user import User
from app.schemas.vendor import VendorCreate, VendorUpdate, VendorRead
from app.services.vendor_visibility import get_visible_vendors
from app.models.enums import GlobalRole
from app.policies.rbac import can_config_team

router = APIRouter(prefix="/vendors", tags=["Vendors"])

@router.post("/", response_model=VendorRead)
def create_vendor(
    payload: VendorCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.global_role != GlobalRole.admin:
        raise HTTPException(403)

    vendor = Vendor(**payload.model_dump())
    db.add(vendor)
    db.flush()

    db.add(
        AuditLog(
            actor_id=user.id,
            action="vendor.create",
            entity_type="vendor",
            entity_id=vendor.id,
        )
    )

    db.commit()
    return vendor

@router.get("/", response_model=list[VendorRead])
def list_vendors(
    team_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return get_visible_vendors(db, user=user, team_id=team_id)

@router.get("/config", response_model=list[VendorRead])
def list_vendors_config(
    team_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not can_config_team(db, user, team_id):
        raise HTTPException(403, "Permission denied")

    return db.query(Vendor).order_by(Vendor.name).all()

@router.put("/{vendor_id}", response_model=VendorRead)
def update_vendor(
    vendor_id: UUID,
    payload: VendorUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.global_role != GlobalRole.admin:
        raise HTTPException(403)

    vendor = db.get(Vendor, vendor_id)
    if not vendor:
        raise HTTPException(404)

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(vendor, k, v)

    db.add(
        AuditLog(
            actor_id=user.id,
            action="vendor.update",
            entity_type="vendor",
            entity_id=vendor.id,
        )
    )

    db.commit()
    return vendor
