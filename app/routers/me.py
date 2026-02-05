from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from typing import Optional, List

from app.core.auth import get_current_user, get_db
from app.models.user import User
from app.models.user_skill import UserSkill
from app.models.skill import Skill
from app.models.vendor import Vendor
from app.models.team import Team
from app.models.department import Department
from app.models.enums import ApprovalStatus
from app.schemas.me_skills import MySkillItem

router = APIRouter(prefix="/me", tags=["Me"])

@router.get("/skills", response_model=List[MySkillItem])
def my_skills(
    team_id: Optional[UUID] = None,
    statuses: Optional[List[ApprovalStatus]] = None,
    vendor_id: Optional[UUID] = None,
    q: Optional[str] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not statuses:
        statuses = [ApprovalStatus.approved, ApprovalStatus.pending]

    query = (
        db.query(
            UserSkill.id.label("user_skill_id"),

            Team.id.label("team_id"),
            Team.name.label("team_name"),
            Team.slug.label("team_slug"),

            Department.id.label("department_id"),
            Department.name.label("department_name"),
            Department.slug.label("department_slug"),

            Skill.id.label("skill_id"),
            Skill.name.label("skill_name"),
            Skill.slug.label("skill_slug"),
            Skill.category.label("category"),
            Skill.description.label("skill_description"),

            Vendor.id.label("vendor_id"),
            Vendor.name.label("vendor_name"),
            Vendor.slug.label("vendor_slug"),

            UserSkill.level.label("level"),
            UserSkill.years_exp.label("years_exp"),
            UserSkill.notes.label("notes"),
            UserSkill.status.label("status"),
            UserSkill.submitted_at.label("submitted_at"),
            UserSkill.reviewed_at.label("reviewed_at"),
            UserSkill.review_comment.label("review_comment"),
            UserSkill.updated_at.label("updated_at"),
        )
        .join(Skill, Skill.id == UserSkill.skill_id)
        .join(Vendor, Vendor.id == Skill.vendor_id)
        .join(Team, Team.id == UserSkill.team_id)
        .join(Department, Department.id == Team.department_id)
        .filter(UserSkill.user_id == user.id)
        .filter(UserSkill.status.in_(statuses))
    )

    if team_id:
        query = query.filter(UserSkill.team_id == team_id)

    if vendor_id:
        query = query.filter(Skill.vendor_id == vendor_id)

    if q:
        query = query.filter(Skill.name.ilike(f"%{q.strip()}%"))

    rows = query.order_by(
        Department.name.asc(),
        Team.name.asc(),
        Vendor.name.asc(),
        Skill.name.asc(),
    ).all()

    return [MySkillItem(**row._asdict()) for row in rows]