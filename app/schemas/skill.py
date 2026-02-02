from pydantic import BaseModel
from typing import Optional
from uuid import UUID


class SkillCreate(BaseModel):
    vendor_id: UUID
    name: str
    slug: str
    category: Optional[str] = None
    description: Optional[str] = None


class SkillUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class SkillRead(BaseModel):
    id: UUID
    vendor_id: UUID
    name: str
    slug: str
    category: Optional[str]
    description: Optional[str]
    is_active: bool

    class Config:
        from_attributes = True
