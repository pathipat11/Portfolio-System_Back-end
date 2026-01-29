from sqlalchemy import (
    String, ForeignKey, Enum, Integer, UniqueConstraint, Text
)
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from app.models.enums import NodeType, PublishStatus
import uuid
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
from sqlalchemy import DateTime, func

class ContentNode(Base):
    __tablename__ = "content_nodes"
    __table_args__ = (
        UniqueConstraint("team_id", "parent_id", "slug", name="uq_node_tree"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    team_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("teams.id"), nullable=False)
    parent_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("content_nodes.id"))

    node_type: Mapped[NodeType] = mapped_column(Enum(NodeType), default=NodeType.folder)
    title: Mapped[str] = mapped_column(String, nullable=False)
    slug: Mapped[str] = mapped_column(String, nullable=False)

    content_md: Mapped[str | None] = mapped_column(Text)
    link_url: Mapped[str | None] = mapped_column(String)

    status: Mapped[PublishStatus] = mapped_column(Enum(PublishStatus), default=PublishStatus.draft)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))

    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=func.now())
