from sqlalchemy import String, Text, Integer, Enum, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import func
from app.core.database import Base
from app.models.enums import EmailStatus
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
from datetime import datetime

class EmailOutbox(Base):
    __tablename__ = "email_outbox"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    to_email: Mapped[str] = mapped_column(String, nullable=False)
    subject: Mapped[str] = mapped_column(String, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    meta: Mapped[dict] = mapped_column(JSONB, default=dict)
    status: Mapped[EmailStatus] = mapped_column(Enum(EmailStatus), default=EmailStatus.queued)

    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str | None] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
