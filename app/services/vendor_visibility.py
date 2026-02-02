from sqlalchemy.orm import Session
from sqlalchemy import select, and_, or_, not_
from uuid import UUID

from app.models.vendor import Vendor
from app.models.user_vendor_access import UserVendorAccess
from app.models.team_vendor_access import TeamVendorAccess
from app.models.enums import AccessMode, GlobalRole
from app.models.user import User

def get_visible_vendor_ids(
    db: Session,
    *,
    user: User,
    team_id: UUID,
) -> list[UUID]:
    # 1) admin เห็นหมด
    if user.global_role == GlobalRole.admin:
        return [v.id for v in db.query(Vendor.id).all()]

    # --- subqueries ---
    deny_sq = (
        select(UserVendorAccess.vendor_id)
        .where(
            UserVendorAccess.user_id == user.id,
            UserVendorAccess.mode == AccessMode.deny,
        )
    )

    allow_sq = (
        select(UserVendorAccess.vendor_id)
        .where(
            UserVendorAccess.user_id == user.id,
            UserVendorAccess.mode == AccessMode.allow,
        )
    )

    team_sq = (
        select(TeamVendorAccess.vendor_id)
        .where(TeamVendorAccess.team_id == team_id)
    )

    # visible = (allow OR team) AND NOT deny
    visible_sq = (
        select(Vendor.id)
        .where(
            and_(
                or_(
                    Vendor.id.in_(allow_sq),
                    Vendor.id.in_(team_sq),
                ),
                not_(Vendor.id.in_(deny_sq)),
            )
        )
    )

    return [row[0] for row in db.execute(visible_sq).all()]

def get_visible_vendors(
    db: Session,
    *,
    user: User,
    team_id: UUID,
):
    ids = get_visible_vendor_ids(db, user=user, team_id=team_id)
    if not ids:
        return []

    return (
        db.query(Vendor)
        .filter(Vendor.id.in_(ids))
        .order_by(Vendor.name)
        .all()
    )
