from sqlalchemy import ForeignKey, String, Text, Enum, Index
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import DateTime, func
from app.core.database import Base
from app.models.enums import ApprovalStatus
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
from datetime import datetime

class ExperienceSubmission(Base):
    __tablename__ = "experience_submissions"
    __table_args__ = (
        Index("ix_exp_submissions_user_id", "user_id"),
        Index("ix_exp_submissions_team_id", "team_id"),
        Index("ix_exp_submissions_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    team_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("teams.id"), nullable=False)

    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    role_in_project: Mapped[str | None] = mapped_column(String)

    evidence_urls: Mapped[list] = mapped_column(JSONB, default=list)  # optional (คุณจะทำ table evidences ก็ได้)

    status: Mapped[ApprovalStatus] = mapped_column(Enum(ApprovalStatus), default=ApprovalStatus.draft)

    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    review_comment: Mapped[str | None] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
