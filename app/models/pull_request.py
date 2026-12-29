import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Enum as SAEnum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base
from app.models.enums import Provider, PullRequestState


def utcnow():
    return datetime.now(timezone.utc)


class PullRequest(Base):
    __tablename__ = "pull_requests"
    __table_args__ = (UniqueConstraint("repository_id", "external_id"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repository_id = Column(
        UUID(as_uuid=True),
        ForeignKey("repositories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    provider = Column(
            SAEnum(
                Provider,
                native_enum=False,
                length=20,
                values_callable=lambda e: [m.value for m in e],
            ),
            nullable=False,
            index=True,
        )
    external_id = Column(String(100), nullable=False)
    number = Column(Integer)
    title = Column(String(500), nullable=False)
    description = Column(Text)
    state = Column(
        SAEnum(
            PullRequestState,
            native_enum=False,
            length=20,
            values_callable=lambda e: [m.value for m in e],
        ),
        nullable=False,
    )
    author_username = Column(String(255))
    source_branch = Column(String(255))
    target_branch = Column(String(255))
    web_url = Column(String(500))
    provider_created_at = Column(DateTime(timezone=True))
    provider_updated_at = Column(DateTime(timezone=True))
    merged_at = Column(DateTime(timezone=True))
    synced_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)