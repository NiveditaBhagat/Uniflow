import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, Enum as SAEnum
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base
from app.models.enums import Provider


def utcnow():
    return datetime.now(timezone.utc)


class Repository(Base):
    __tablename__ = "repositories"
    __table_args__ = (UniqueConstraint("integration_id", "external_id"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    integration_id = Column(
        UUID(as_uuid=True),
        ForeignKey("integrations.id", ondelete="CASCADE"),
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
    external_id = Column(String(100), nullable=False)      # the provider's repo id
    name = Column(String(255), nullable=False)
    full_name = Column(String(500), nullable=False)        # "owner/name"
    description = Column(Text)
    is_private = Column(Boolean, default=False, nullable=False)
    default_branch = Column(String(255))
    web_url = Column(String(500))
    provider_updated_at = Column(DateTime(timezone=True))  # when the provider says it last changed
    synced_at = Column(DateTime(timezone=True), default=utcnow, nullable=False) #When Uniflow last fetched or synchronized that repository.
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False) #When the corresponding database record was last updated.
    archived = Column(Boolean, default=False, nullable=False)