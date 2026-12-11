from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Index, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
import uuid

from app.core.db import Base


class TopicPrerequisite(Base):
    """Directed edge: `topic_id` requires `prerequisite_topic_id` first."""

    __tablename__ = "topic_prerequisites"
    __table_args__ = (
        UniqueConstraint(
            "topic_id", "prerequisite_topic_id", name="uq_topic_prerequisite_pair"
        ),
        CheckConstraint(
            "topic_id != prerequisite_topic_id", name="ck_topic_prerequisite_not_self"
        ),
        Index("idx_topic_prereq_topic", "topic_id"),
        Index("idx_topic_prereq_prerequisite", "prerequisite_topic_id"),
    )

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    topic_id = Column(
        UUID(as_uuid=True),
        ForeignKey("topics.id", ondelete="CASCADE"),
        nullable=False,
    )
    prerequisite_topic_id = Column(
        UUID(as_uuid=True),
        ForeignKey("topics.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at = Column(DateTime(timezone=True), server_default=func.now())
