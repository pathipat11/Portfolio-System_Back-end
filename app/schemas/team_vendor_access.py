from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import List

class TeamVendorAdd(BaseModel):
    vendor_id: UUID

class TeamVendorRead(BaseModel):
    id: UUID
    team_id: UUID
    vendor_id: UUID
    created_by: UUID | None
    created_at: datetime

    class Config:
        from_attributes = True

class TeamVendorBulk(BaseModel):
    vendor_ids: List[UUID]

class TeamVendorPatch(BaseModel):
    add_vendor_ids: List[UUID] = []
    remove_vendor_ids: List[UUID] = []

class TeamVendorReplace(BaseModel):
    vendor_ids: List[UUID]