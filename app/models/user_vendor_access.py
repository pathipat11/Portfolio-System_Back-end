from sqlalchemy import ForeignKey, UniqueConstraint, Enum, String, Index
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import DateTime, func
from app.core.database import Base
from app.models.enums import AccessMode
from sqlalchemy.dialects.postgresql import UUID
import uuid
from datetime import datetime

class UserVendorAccess(Base):
    __tablename__ = "user_vendor_access"
    __table_args__ = (
        UniqueConstraint("user_id", "vendor_id", name="uq_user_vendor"),
        Index("ix_user_vendor_access_user_id", "user_id"),
        Index("ix_user_vendor_access_vendor_id", "vendor_id"),
        Index("ix_user_vendor_access_mode", "mode"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    vendor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id"), nullable=False)

    mode: Mapped[AccessMode] = mapped_column(Enum(AccessMode), nullable=False)
    reason: Mapped[str | None] = mapped_column(String)

    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
