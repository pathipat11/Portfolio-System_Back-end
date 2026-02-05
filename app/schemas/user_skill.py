from pydantic import BaseModel
from uuid import UUID
from typing import Optional, List
from datetime import datetime
from app.models.enums import SkillLevel, ApprovalStatus

class UserSkillCreate(BaseModel):
    team_id: UUID
    skill_id: UUID
    level: SkillLevel = SkillLevel.beginner
    years_exp: Optional[int] = None
    notes: Optional[str] = None

class UserSkillUpdate(BaseModel):
    level: Optional[SkillLevel] = None
    years_exp: Optional[int] = None
    notes: Optional[str] = None

class UserSkillSubmit(BaseModel):
    pass

class UserSkillReview(BaseModel):
    approve: bool
    comment: Optional[str] = None

class UserSkillRead(BaseModel):
    id: UUID
    user_id: UUID
    team_id: UUID
    skill_id: UUID
    level: SkillLevel
    years_exp: Optional[int]
    notes: Optional[str]
    status: ApprovalStatus
    submitted_at: Optional[datetime]
    reviewed_by: Optional[UUID]
    reviewed_at: Optional[datetime]
    review_comment: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True