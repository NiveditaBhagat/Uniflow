from sqlalchemy import Column, Enum as SAEnum
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base
from app.models.enums import IntegrationStatus, Provider


def utcnow():
    return datetime.now(timezone.utc)


class Integration(Base):
    __tablename__ = "integrations"
    __table_args__ = (UniqueConstraint("user_id", "provider", "external_account_id"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    provider = Column(SAEnum(
        Provider,
        native_enum=False,
        length=20,
        values_callable=lambda e: [m.value for m in e],
         ),
        nullable=False,
        )
    external_account_id = Column(String(100), nullable=False)
    external_username = Column(String(100))

    encrypted_access_token = Column(Text, nullable=False)
    encrypted_refresh_token = Column(Text, nullable=True)
    token_expires_at = Column(DateTime(timezone=True), nullable=True)
    refresh_token_expires_at = Column(DateTime(timezone=True), nullable=True)

    scopes = Column(String(255))
    status = Column(
    SAEnum(
        IntegrationStatus,
        native_enum=False,
        length=20,
        values_callable=lambda e: [m.value for m in e],
    ),
    default=IntegrationStatus.ACTIVE,
    nullable=False,
)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)