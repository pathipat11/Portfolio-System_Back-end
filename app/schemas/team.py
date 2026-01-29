from pydantic import BaseModel
from typing import Optional

class TeamCreate(BaseModel):
    department_id: str
    name: str
    slug: str
    description: Optional[str] = None
    is_active: bool = True

class TeamUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
