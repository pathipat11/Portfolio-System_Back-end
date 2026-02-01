from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from app.core.auth import get_current_user, get_db
from app.models.user import User
from app.models.experience_submission import ExperienceSubmission
from app.models.experience_submission_skill import ExperienceSubmissionSkill
from app.models.user_skill import UserSkill
from app.models.audit_log import AuditLog
from app.models.email_outbox import EmailOutbox
from app.models.enums import ApprovalStatus
from app.schemas.experience import (
    ExperienceCreate,
    ExperienceSubmit,
    ExperienceReview,
)
from app.policies.rbac import can_manage_team

router = APIRouter(prefix="/experiences", tags=["Experiences"])

@router.post("/")
def create_experience(
    payload: ExperienceCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    exp = ExperienceSubmission(
        user_id=user.id,
        team_id=payload.team_id,
        title=payload.title,
        description=payload.description,
        role_in_project=payload.role_in_project,
        status=ApprovalStatus.draft,
    )
    db.add(exp)
    db.flush()

    for s in payload.skills:
        db.add(
            ExperienceSubmissionSkill(
                submission_id=exp.id,
                skill_id=s.skill_id,
                level=s.level,
                years_exp=s.years_exp,
                notes=s.notes,
            )
        )

    db.add(
        AuditLog(
            actor_id=user.id,
            action="experience.create",
            entity_type="experience_submission",
            entity_id=exp.id,
            meta={"team_id": str(payload.team_id)},
        )
    )

    db.commit()
    return {"id": exp.id, "status": exp.status}

@router.post("/{experience_id}/submit")
def submit_experience(
    experience_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    exp = db.get(ExperienceSubmission, experience_id)
    if not exp or exp.user_id != user.id:
        raise HTTPException(404)

    if exp.status != ApprovalStatus.draft:
        raise HTTPException(400, "Already submitted")

    exp.status = ApprovalStatus.pending
    exp.submitted_at = datetime.utcnow()

    db.add(
        AuditLog(
            actor_id=user.id,
            action="experience.submit",
            entity_type="experience_submission",
            entity_id=exp.id,
            meta={"team_id": str(exp.team_id)},
        )
    )

    db.commit()
    return {"status": "pending"}

@router.post("/{experience_id}/review")
def review_experience(
    experience_id: str,
    payload: ExperienceReview,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    exp = db.get(ExperienceSubmission, experience_id)
    if not exp:
        raise HTTPException(404)

    if not can_manage_team(db, user, exp.team_id):
        raise HTTPException(403)

    if exp.status != ApprovalStatus.pending:
        raise HTTPException(400, "Invalid state")

    exp.reviewed_by = user.id
    exp.reviewed_at = datetime.utcnow()
    exp.review_comment = payload.comment

    if payload.approve:
        exp.status = ApprovalStatus.approved

        # 🔁 sync skills → user_skills
        skills = (
            db.query(ExperienceSubmissionSkill)
            .filter_by(submission_id=exp.id)
            .all()
        )

        for s in skills:
            existing = (
                db.query(UserSkill)
                .filter_by(
                    user_id=exp.user_id,
                    team_id=exp.team_id,
                    skill_id=s.skill_id,
                )
                .first()
            )

            if existing:
                existing.level = s.level
                existing.years_exp = s.years_exp
                existing.notes = s.notes
                existing.reviewed_by = user.id
                existing.reviewed_at = datetime.utcnow()
                existing.status = ApprovalStatus.approved
            else:
                db.add(
                    UserSkill(
                        user_id=exp.user_id,
                        team_id=exp.team_id,
                        skill_id=s.skill_id,
                        level=s.level,
                        years_exp=s.years_exp,
                        notes=s.notes,
                        status=ApprovalStatus.approved,
                        reviewed_by=user.id,
                        reviewed_at=datetime.utcnow(),
                    )
                )

        action = "experience.approve"
        email_subject = "Your experience was approved 🎉"

    else:
        exp.status = ApprovalStatus.rejected
        action = "experience.reject"
        email_subject = "Your experience needs revision ❗"

    # audit log
    db.add(
        AuditLog(
            actor_id=user.id,
            action=action,
            entity_type="experience_submission",
            entity_id=exp.id,
            meta={"comment": payload.comment},
        )
    )

    # email outbox
    db.add(
        EmailOutbox(
            to_email="USER_EMAIL_LOOKUP_LATER",
            subject=email_subject,
            body=payload.comment or "",
        )
    )

    db.commit()
    return {"status": exp.status}
