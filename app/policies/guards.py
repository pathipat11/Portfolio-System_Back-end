from fastapi import Depends, HTTPException
from app.core.auth import get_current_user
from app.policies.rbac import is_admin

def require_admin(user=Depends(get_current_user)):
    if not is_admin(user):
        raise HTTPException(403, "Admin only")
    return user
