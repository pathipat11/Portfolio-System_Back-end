from pydantic import BaseModel
from app.models.enums import TeamRole

class UpsertMembershipRequest(BaseModel):
    team_id: str
    user_id: str
    role: TeamRole

class UpdateMembershipRoleRequest(BaseModel):
    role: TeamRole