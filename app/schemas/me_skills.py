from pydantic import BaseModel
from uuid import UUID
from typing import Optional
from datetime import datetime
from app.models.enums import SkillLevel, ApprovalStatus

class MySkillItem(BaseModel):
    user_skill_id: UUID

    # team + department
    team_id: UUID
    team_name: str
    team_slug: str
    department_id: UUID
    department_name: str
    department_slug: str

    # skill
    skill_id: UUID
    skill_name: str
    skill_slug: str
    category: Optional[str] = None
    skill_description: Optional[str] = None

    # vendor
    vendor_id: UUID
    vendor_name: str
    vendor_slug: str

    # user skill fields
    level: SkillLevel
    years_exp: Optional[int] = None
    notes: Optional[str] = None
    status: ApprovalStatus
    submitted_at: Optional[datetime] = None
    reviewed_at: Optional[datetime] = None
    review_comment: Optional[str] = None
    updated_at: datetime

    class Config:
        from_attributes = True