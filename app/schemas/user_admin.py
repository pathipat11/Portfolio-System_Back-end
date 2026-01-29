from pydantic import BaseModel
from app.models.enums import GlobalRole

class SetGlobalRoleRequest(BaseModel):
    global_role: GlobalRole
