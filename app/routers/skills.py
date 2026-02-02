from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.auth import get_current_user, get_db
from app.models.skill import Skill
from app.models.vendor import Vendor
from app.models.audit_log import AuditLog
from app.models.user import User
from app.models.enums import GlobalRole
from app.schemas.skill import SkillCreate, SkillUpdate, SkillRead
from app.services.vendor_visibility import get_visible_vendor_ids
from app.policies.rbac import can_config_team

router = APIRouter(prefix="/skills", tags=["Skills"])

@router.post("/", response_model=SkillRead)
def create_skill(
    payload: SkillCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.global_role != GlobalRole.admin:
        raise HTTPException(403)

    vendor = db.get(Vendor, payload.vendor_id)
    if not vendor:
        raise HTTPException(404, "Vendor not found")

    skill = Skill(**payload.model_dump())
    db.add(skill)
    db.flush()

    db.add(
        AuditLog(
            actor_id=user.id,
            action="skill.create",
            entity_type="skill",
            entity_id=skill.id,
            meta={"vendor_id": str(skill.vendor_id)},
        )
    )

    db.commit()
    return skill

@router.get("/", response_model=list[SkillRead])
def list_skills(
    team_id: UUID,
    vendor_id: UUID | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    visible_vendor_ids = get_visible_vendor_ids(db, user=user, team_id=team_id)
    if not visible_vendor_ids:
        return []

    q = (
        db.query(Skill)
        .filter(
            Skill.is_active == True,
            Skill.vendor_id.in_(visible_vendor_ids),
        )
    )

    if vendor_id:
        if vendor_id not in visible_vendor_ids:
            return []
        q = q.filter(Skill.vendor_id == vendor_id)

    return q.order_by(Skill.name).all()

@router.get("/config", response_model=list[SkillRead])
def list_skills_config(
    team_id: UUID,
    vendor_id: UUID | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not can_config_team(db, user, team_id):
        raise HTTPException(403, "Permission denied")

    q = db.query(Skill)

    if vendor_id:
        q = q.filter(Skill.vendor_id == vendor_id)

    return q.order_by(Skill.name).all()


@router.put("/{skill_id}", response_model=SkillRead)
def update_skill(
    skill_id: UUID,
    payload: SkillUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.global_role != GlobalRole.admin:
        raise HTTPException(403)

    skill = db.get(Skill, skill_id)
    if not skill:
        raise HTTPException(404)

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(skill, k, v)

    db.add(
        AuditLog(
            actor_id=user.id,
            action="skill.update",
            entity_type="skill",
            entity_id=skill.id,
        )
    )

    db.commit()
    return skill
