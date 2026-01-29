from pydantic import BaseModel
from typing import Optional

class DepartmentCreate(BaseModel):
    name: str
    slug: str
    description: Optional[str] = None
    is_active: bool = True

class DepartmentUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
