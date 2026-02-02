from pydantic import BaseModel
from typing import Optional
from uuid import UUID


class VendorCreate(BaseModel):
    name: str
    slug: str
    website: Optional[str] = None


class VendorUpdate(BaseModel):
    name: Optional[str]
    website: Optional[str]


class VendorRead(BaseModel):
    id: UUID
    name: str
    slug: str
    website: Optional[str]

    class Config:
        from_attributes = True
