import datetime as dt
import uuid

from pydantic import BaseModel, ConfigDict


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    elevage_id: uuid.UUID | None
    utilisateur_id: uuid.UUID | None
    actor_email: str | None
    action: str
    cible_type: str | None
    cible_id: str | None
    details: str | None
    ip_address: str | None
    created_at: dt.datetime
