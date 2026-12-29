import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import IntegrationStatus, Provider



class IntegrationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    provider: Provider
    external_username: str | None
    external_account_id: str
    status: IntegrationStatus
    created_at: datetime
    updated_at: datetime