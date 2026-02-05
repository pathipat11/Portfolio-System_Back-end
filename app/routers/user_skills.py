from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from uuid import UUID

from app.core.auth import get_current_user, get_db
from app.models.user import User
from app.models.user_skill import UserSkill
from app.models.skill import Skill
from app.models.audit_log import AuditLog
from app.models.email_outbox import EmailOutbox
from app.models.enums import ApprovalStatus
from app.policies.rbac import can_manage_team, is_team_member
from app.schemas.user_skill import (
    UserSkillCreate, UserSkillUpdate, UserSkillSubmit, UserSkillReview, UserSkillRead
)

router = APIRouter(prefix="/user-skills", tags=["User Skills"])

def queue_email(db: Session, *, to_email: str, subject: str, body: str, meta: dict):
    db.add(
        EmailOutbox(
            to_email=to_email,
            subject=subject,
            body=body,
            meta=meta,
        )
    )

@router.post("/", response_model=UserSkillRead)
def create_user_skill(
    payload: UserSkillCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # ต้องเป็น member ของทีม
    if not is_team_member(db, user, payload.team_id):
        raise HTTPException(403, "Not a member of this team")

    # skill ต้องมีจริง
    skill = db.get(Skill, payload.skill_id)
    if not skill:
        raise HTTPException(404, "Skill not found")

    # กันซ้ำ (uq_user_team_skill จะกันอีกชั้น)
    exists = (
        db.query(UserSkill)
        .filter_by(user_id=user.id, team_id=payload.team_id, skill_id=payload.skill_id)
        .first()
    )
    if exists:
        raise HTTPException(400, "Skill already exists in this team for this user")

    record = UserSkill(
        user_id=user.id,
        team_id=payload.team_id,
        skill_id=payload.skill_id,
        level=payload.level,
        years_exp=payload.years_exp,
        notes=payload.notes,
        status=ApprovalStatus.draft,
    )
    db.add(record)
    db.flush()

    db.add(
        AuditLog(
            actor_id=user.id,
            action="user_skill.create",
            entity_type="user_skill",
            entity_id=record.id,
            meta={"team_id": str(payload.team_id), "skill_id": str(payload.skill_id)},
        )
    )

    db.commit()
    return record

@router.put("/{user_skill_id}", response_model=UserSkillRead)
def update_user_skill(
    user_skill_id: UUID,
    payload: UserSkillUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    record = db.get(UserSkill, user_skill_id)
    if not record or record.user_id != user.id:
        raise HTTPException(404)

    if record.status not in (ApprovalStatus.draft, ApprovalStatus.rejected):
        raise HTTPException(400, "Only draft/rejected can be edited")

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(record, k, v)

    db.add(
        AuditLog(
            actor_id=user.id,
            action="user_skill.update",
            entity_type="user_skill",
            entity_id=record.id,
            meta={"team_id": str(record.team_id)},
        )
    )

    db.commit()
    return record

@router.post("/{user_skill_id}/submit")
def submit_user_skill(
    user_skill_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    record = db.get(UserSkill, user_skill_id)
    if not record or record.user_id != user.id:
        raise HTTPException(404)

    if record.status != ApprovalStatus.draft and record.status != ApprovalStatus.rejected:
        raise HTTPException(400, "Invalid state")

    record.status = ApprovalStatus.pending
    record.submitted_at = datetime.utcnow()

    db.add(
        AuditLog(
            actor_id=user.id,
            action="user_skill.submit",
            entity_type="user_skill",
            entity_id=record.id,
            meta={"team_id": str(record.team_id), "skill_id": str(record.skill_id)},
        )
    )

    db.commit()
    return {"status": "pending"}

@router.get("/", response_model=list[UserSkillRead])
def list_my_user_skills(
    team_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # user เห็นของตัวเองในทีม
    if not is_team_member(db, user, team_id):
        raise HTTPException(403)

    return (
        db.query(UserSkill)
        .filter(UserSkill.user_id == user.id, UserSkill.team_id == team_id)
        .order_by(UserSkill.updated_at.desc())
        .all()
    )

@router.get("/pending", response_model=list[UserSkillRead])
def list_pending_for_team(
    team_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not can_manage_team(db, user, team_id):
        raise HTTPException(403)

    return (
        db.query(UserSkill)
        .filter(UserSkill.team_id == team_id, UserSkill.status == ApprovalStatus.pending)
        .order_by(UserSkill.submitted_at.desc())
        .all()
    )

@router.get("/config", response_model=list[UserSkillRead])
def list_user_skills_config(
    team_id: UUID,
    user_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not can_manage_team(db, user, team_id):
        raise HTTPException(403)

    return (
        db.query(UserSkill)
        .filter(UserSkill.team_id == team_id, UserSkill.user_id == user_id)
        .order_by(UserSkill.updated_at.desc())
        .all()
    )

@router.post("/{user_skill_id}/review")
def review_user_skill(
    user_skill_id: UUID,
    payload: UserSkillReview,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    record = db.get(UserSkill, user_skill_id)
    if not record:
        raise HTTPException(404)

    if not can_manage_team(db, user, record.team_id):
        raise HTTPException(403)

    if record.status != ApprovalStatus.pending:
        raise HTTPException(400, "Invalid state")

    record.reviewed_by = user.id
    record.reviewed_at = datetime.utcnow()
    record.review_comment = payload.comment

    if payload.approve:
        record.status = ApprovalStatus.approved
        action = "user_skill.approve"
        subject = "Your skill was approved 🎉"
        body = payload.comment or "Approved"
    else:
        record.status = ApprovalStatus.rejected
        action = "user_skill.reject"
        subject = "Your skill needs revision ❗"
        body = payload.comment or "Rejected, please revise."

    # audit log
    db.add(
        AuditLog(
            actor_id=user.id,
            action=action,
            entity_type="user_skill",
            entity_id=record.id,
            meta={"team_id": str(record.team_id), "approve": payload.approve},
        )
    )

    # email to owner (ใช้ email จาก users table ได้เลย)
    owner = db.query(User).filter(User.id == record.user_id).first()
    if owner:
        queue_email(
            db,
            to_email=owner.email,
            subject=subject,
            body=body,
            meta={"entity": "user_skill", "id": str(record.id), "team_id": str(record.team_id)},
        )

    db.commit()
    return {"status": record.status}