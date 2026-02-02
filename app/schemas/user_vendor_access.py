from pydantic import BaseModel
from uuid import UUID
from app.models.enums import AccessMode
from typing import Optional

class UserVendorOverrideCreate(BaseModel):
    vendor_id: UUID
    mode: AccessMode
    reason: Optional[str] = None

class UserVendorOverrideRead(BaseModel):
    id: UUID
    user_id: UUID
    vendor_id: UUID
    mode: AccessMode
    reason: Optional[str]

    class Config:
        from_attributes = True
