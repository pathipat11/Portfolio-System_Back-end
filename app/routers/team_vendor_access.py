from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, insert, delete
from uuid import UUID
from sqlalchemy.orm import Session
from app.core.auth import get_db, get_current_user
from app.models.team_vendor_access import TeamVendorAccess
from app.models.audit_log import AuditLog
from app.models.vendor import Vendor
from app.schemas.vendor import VendorRead
from app.models.user import User
from app.schemas.team_vendor_access import TeamVendorAdd, TeamVendorRead, TeamVendorBulk, TeamVendorPatch, TeamVendorReplace
from app.policies.rbac import can_manage_team_vendors, can_config_team

router = APIRouter(
    prefix="/teams/{team_id}/vendors",
    tags=["Team Vendor Access"],
)

@router.post("/", response_model=TeamVendorRead)
def add_vendor_to_team(
    team_id: UUID,
    payload: TeamVendorAdd,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not can_manage_team_vendors(db, user, team_id):
        raise HTTPException(403, "Permission denied")

    vendor = db.get(Vendor, payload.vendor_id)
    if not vendor:
        raise HTTPException(404, "Vendor not found")

    exists = (
        db.query(TeamVendorAccess)
        .filter_by(team_id=team_id, vendor_id=payload.vendor_id)
        .first()
    )
    if exists:
        raise HTTPException(400, "Vendor already added to team")

    record = TeamVendorAccess(
        team_id=team_id,
        vendor_id=payload.vendor_id,
        created_by=user.id
    )
    db.add(record)
    db.flush()

    db.add(
        AuditLog(
            actor_id=user.id,
            action="team.vendor.add",
            entity_type="team_vendor_access",
            entity_id=record.id,
            meta={
                "team_id": str(team_id),
                "vendor_id": str(payload.vendor_id),
            },
        )
    )

    db.commit()
    return record

@router.post("/bulk")
def bulk_add_vendors_to_team(
    team_id: UUID,
    payload: TeamVendorBulk,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not can_manage_team_vendors(db, user, team_id):
        raise HTTPException(403, "Permission denied")

    vendor_ids = list(dict.fromkeys(payload.vendor_ids))  # กันซ้ำใน request
    if not vendor_ids:
        return {"added": 0, "skipped_existing": 0}

    # ตรวจ vendor ที่มีอยู่จริง
    existing_vendors = (
        db.query(Vendor.id)
        .filter(Vendor.id.in_(vendor_ids))
        .all()
    )
    existing_vendor_ids = {row[0] for row in existing_vendors}

    missing = [str(v) for v in vendor_ids if v not in existing_vendor_ids]
    if missing:
        raise HTTPException(
            404,
            detail={"message": "Some vendors not found", "missing_vendor_ids": missing},
        )

    already = (
        db.query(TeamVendorAccess.vendor_id)
        .filter(
            TeamVendorAccess.team_id == team_id,
            TeamVendorAccess.vendor_id.in_(vendor_ids),
        )
        .all()
    )
    already_ids = {row[0] for row in already}

    to_add = [vid for vid in vendor_ids if vid not in already_ids]
    if not to_add:
        return {"added": 0, "skipped_existing": len(vendor_ids)}
    db.execute(
        insert(TeamVendorAccess),
        [{"team_id": team_id, "vendor_id": vid, "created_by": user.id} for vid in to_add],
    )

    db.add(
        AuditLog(
            actor_id=user.id,
            action="team.vendor.bulk_add",
            entity_type="team_vendor_access",
            entity_id=None,
            meta={
                "team_id": str(team_id),
                "vendor_ids": [str(v) for v in to_add],
                "skipped_existing": [str(v) for v in already_ids],
            },
        )
    )

    db.commit()
    return {
        "added": len(to_add),
        "skipped_existing": len(vendor_ids) - len(to_add),
    }

@router.get("/", response_model=list[TeamVendorRead])
def list_team_vendors(
    team_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not can_config_team(db, user, team_id):
        raise HTTPException(403, "Permission denied")
    
    rows = (
        db.query(TeamVendorAccess)
        .filter(TeamVendorAccess.team_id == team_id)
        .all()
    )
    return [
        {
            "id": str(tva.id),
            "team_id": str(tva.team_id),
            "vendor_id": str(tva.vendor_id),
            "created_by": str(tva.created_by) if tva.created_by else None,
            "created_at": tva.created_at,
        }
        for tva in rows
    ]
    
@router.get("/available", response_model=list[VendorRead])
def list_available_vendors_for_team(
    team_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not can_config_team(db, user, team_id):
        raise HTTPException(403, "Permission denied")

    assigned_sq = (
        select(TeamVendorAccess.vendor_id)
        .where(TeamVendorAccess.team_id == team_id)
    )

    vendors = (
        db.query(Vendor)
        .filter(~Vendor.id.in_(assigned_sq))
        .order_by(Vendor.name)
        .all()
    )

    return vendors

@router.get("/assigned", response_model=list[VendorRead])
def list_assigned_vendors_for_team(
    team_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not can_config_team(db, user, team_id):
        raise HTTPException(403, "Permission denied")

    assigned_sq = (
        select(TeamVendorAccess.vendor_id)
        .where(TeamVendorAccess.team_id == team_id)
    )

    vendors = (
        db.query(Vendor)
        .filter(Vendor.id.in_(assigned_sq))
        .order_by(Vendor.name)
        .all()
    )

    return vendors

@router.patch("/")
def patch_team_vendors(
    team_id: UUID,
    payload: TeamVendorPatch,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not can_manage_team_vendors(db, user, team_id):
        raise HTTPException(403, "Permission denied")

    add_ids = list(dict.fromkeys(payload.add_vendor_ids or []))
    remove_ids = list(dict.fromkeys(payload.remove_vendor_ids or []))

    # กันเคสส่งซ้ำใน add/remove พร้อมกัน
    overlap = set(add_ids) & set(remove_ids)
    if overlap:
        raise HTTPException(
            400,
            detail={"message": "Same vendor_id in both add and remove", "vendor_ids": [str(v) for v in overlap]},
        )

    # --- validate add vendors exist ---
    if add_ids:
        existing_vendors = db.query(Vendor.id).filter(Vendor.id.in_(add_ids)).all()
        existing_vendor_ids = {row[0] for row in existing_vendors}
        missing = [str(v) for v in add_ids if v not in existing_vendor_ids]
        if missing:
            raise HTTPException(404, detail={"message": "Some vendors not found", "missing_vendor_ids": missing})

    # --- bulk add ---
    added = 0
    skipped_existing = 0
    if add_ids:
        already = (
            db.query(TeamVendorAccess.vendor_id)
            .filter(TeamVendorAccess.team_id == team_id, TeamVendorAccess.vendor_id.in_(add_ids))
            .all()
        )
        already_ids = {row[0] for row in already}

        to_add = [vid for vid in add_ids if vid not in already_ids]
        skipped_existing = len(add_ids) - len(to_add)

        if to_add:
            db.execute(
                insert(TeamVendorAccess),
                [{"team_id": team_id, "vendor_id": vid, "created_by": user.id} for vid in to_add],
            )
            added = len(to_add)

    # --- bulk remove ---
    removed = 0
    skipped_missing = 0
    if remove_ids:
        assigned = (
            db.query(TeamVendorAccess.vendor_id)
            .filter(TeamVendorAccess.team_id == team_id, TeamVendorAccess.vendor_id.in_(remove_ids))
            .all()
        )
        assigned_ids = {row[0] for row in assigned}

        to_remove = [vid for vid in remove_ids if vid in assigned_ids]
        skipped_missing = len(remove_ids) - len(to_remove)

        if to_remove:
            db.execute(
                delete(TeamVendorAccess).where(
                    TeamVendorAccess.team_id == team_id,
                    TeamVendorAccess.vendor_id.in_(to_remove),
                )
            )
            removed = len(to_remove)

    db.add(
        AuditLog(
            actor_id=user.id,
            action="team.vendor.patch",
            entity_type="team_vendor_access",
            entity_id=None,
            meta={
                "team_id": str(team_id),
                "add_vendor_ids": [str(v) for v in add_ids],
                "remove_vendor_ids": [str(v) for v in remove_ids],
                "added": added,
                "removed": removed,
                "skipped_existing": skipped_existing,
                "skipped_missing": skipped_missing,
            },
        )
    )

    db.commit()
    return {
        "added": added,
        "removed": removed,
        "skipped_existing": skipped_existing,
        "skipped_missing": skipped_missing,
    }

@router.put("/")
def replace_team_vendors(
    team_id: UUID,
    payload: TeamVendorReplace,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # manager/admin เท่านั้น
    if not can_manage_team_vendors(db, user, team_id):
        raise HTTPException(403, "Permission denied")

    desired_ids = list(dict.fromkeys(payload.vendor_ids or []))  # final state
    desired_set = set(desired_ids)

    # validate vendor ids exist
    if desired_ids:
        existing = db.query(Vendor.id).filter(Vendor.id.in_(desired_ids)).all()
        existing_set = {row[0] for row in existing}
        missing = [str(v) for v in desired_ids if v not in existing_set]
        if missing:
            raise HTTPException(404, detail={"message": "Some vendors not found", "missing_vendor_ids": missing})

    # current assigned
    current = (
        db.query(TeamVendorAccess.vendor_id)
        .filter(TeamVendorAccess.team_id == team_id)
        .all()
    )
    current_set = {row[0] for row in current}

    to_add = sorted(desired_set - current_set)
    to_remove = sorted(current_set - desired_set)

    # apply changes
    if to_add:
        db.execute(
            insert(TeamVendorAccess),
            [{"team_id": team_id, "vendor_id": vid, "created_by": user.id} for vid in to_add],
        )

    if to_remove:
        db.execute(
            delete(TeamVendorAccess).where(
                TeamVendorAccess.team_id == team_id,
                TeamVendorAccess.vendor_id.in_(to_remove),
            )
        )

    db.add(
        AuditLog(
            actor_id=user.id,
            action="team.vendor.replace",
            entity_type="team_vendor_access",
            entity_id=None,
            meta={
                "team_id": str(team_id),
                "desired_vendor_ids": [str(v) for v in desired_ids],
                "added_vendor_ids": [str(v) for v in to_add],
                "removed_vendor_ids": [str(v) for v in to_remove],
            },
        )
    )

    db.commit()
    return {"added": len(to_add), "removed": len(to_remove)}

@router.delete("/{vendor_id}")
def remove_vendor_from_team(
    team_id: UUID,
    vendor_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not can_manage_team_vendors(db, user, team_id):
        raise HTTPException(403, "Permission denied")

    record = (
        db.query(TeamVendorAccess)
        .filter_by(team_id=team_id, vendor_id=vendor_id)
        .first()
    )
    if not record:
        raise HTTPException(404, "Vendor not assigned to team")

    db.delete(record)

    db.add(
        AuditLog(
            actor_id=user.id,
            action="team.vendor.remove",
            entity_type="team_vendor_access",
            entity_id=record.id,
            meta={
                "team_id": str(team_id),
                "vendor_id": str(vendor_id),
            },
        )
    )

    db.commit()
    return {"status": "removed"}

@router.delete("/bulk")
def bulk_remove_vendors_from_team(
    team_id: UUID,
    payload: TeamVendorBulk,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not can_manage_team_vendors(db, user, team_id):
        raise HTTPException(403, "Permission denied")

    vendor_ids = list(dict.fromkeys(payload.vendor_ids))
    if not vendor_ids:
        return {"removed": 0, "skipped_missing": 0}

    assigned = (
        db.query(TeamVendorAccess.vendor_id)
        .filter(
            TeamVendorAccess.team_id == team_id,
            TeamVendorAccess.vendor_id.in_(vendor_ids),
        )
        .all()
    )
    assigned_ids = {row[0] for row in assigned}

    to_remove = [vid for vid in vendor_ids if vid in assigned_ids]
    skipped = [vid for vid in vendor_ids if vid not in assigned_ids]

    if to_remove:
        db.execute(
            delete(TeamVendorAccess).where(
                TeamVendorAccess.team_id == team_id,
                TeamVendorAccess.vendor_id.in_(to_remove),
            )
        )

    db.add(
        AuditLog(
            actor_id=user.id,
            action="team.vendor.bulk_remove",
            entity_type="team_vendor_access",
            entity_id=None,
            meta={
                "team_id": str(team_id),
                "vendor_ids_removed": [str(v) for v in to_remove],
                "vendor_ids_skipped_missing": [str(v) for v in skipped],
            },
        )
    )

    db.commit()
    return {"removed": len(to_remove), "skipped_missing": len(skipped)}