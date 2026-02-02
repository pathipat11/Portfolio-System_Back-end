from pydantic import BaseModel
from typing import List, Optional
from app.models.enums import SkillLevel, ApprovalStatus
from uuid import UUID


class ExperienceSkillInput(BaseModel):
    skill_id: UUID
    level: SkillLevel
    years_exp: Optional[int] = None
    notes: Optional[str] = None


class ExperienceCreate(BaseModel):
    team_id: UUID
    title: str
    description: Optional[str] = None
    role_in_project: Optional[str] = None
    skills: List[ExperienceSkillInput]


class ExperienceSubmit(BaseModel):
    pass


class ExperienceReview(BaseModel):
    approve: bool
    comment: Optional[str] = None