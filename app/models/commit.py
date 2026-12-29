
from sqlalchemy import Column, Enum as SAEnum
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base
from app.models.enums import Provider


def utcnow():
    return datetime.now(timezone.utc)


class Commit(Base):
    __tablename__ = "commits"
    __table_args__ = (UniqueConstraint("repository_id", "sha"),) #Suppose Uniflow syncs the same repository multiple times.
    #Without this constraint, the same commit could be inserted repeatedly.

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    repository_id = Column(
        UUID(as_uuid=True),
        ForeignKey("repositories.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sha = Column(String(64), nullable=False) #Unique commit identifier provided by GitHub/Bitbucket
    message = Column(Text)
    author_name = Column(String(255))
    author_username = Column(String(255))
    committed_at = Column(DateTime(timezone=True), index=True)
    web_url = Column(String(500))
    synced_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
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