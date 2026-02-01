from sqlalchemy import ForeignKey, Enum, Integer, Text, CheckConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from app.models.enums import SkillLevel
from sqlalchemy.dialects.postgresql import UUID
import uuid

class ExperienceSubmissionSkill(Base):
    __tablename__ = "experience_submission_skills"
    __table_args__ = (
        CheckConstraint("years_exp IS NULL OR years_exp >= 0", name="chk_exp_sub_skills_years_nonneg"),
    )

    submission_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("experience_submissions.id"), primary_key=True
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("skills.id"), primary_key=True
    )

    level: Mapped[SkillLevel] = mapped_column(Enum(SkillLevel), default=SkillLevel.beginner)
    years_exp: Mapped[int | None] = mapped_column(Integer)
    notes: Mapped[str | None] = mapped_column(Text)
