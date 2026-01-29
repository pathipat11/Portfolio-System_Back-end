from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import get_db, get_current_user
from app.models.membership import TeamMembership
from app.core.security import hash_password
from app.models.user import User
from app.models.team import Team

from app.schemas.user import RegisterRequest

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/")
def list_users(
    user_id: str | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    q = db.query(User).filter(User.is_active == True)
    if user_id:
        q = q.filter(User.id == user_id)

    users = q.order_by(User.email).all()
    user_ids = [u.id for u in users]

    rows = (
        db.query(TeamMembership, Team)
        .join(Team, Team.id == TeamMembership.team_id)
        .filter(TeamMembership.user_id.in_(user_ids))
        .order_by(TeamMembership.user_id, TeamMembership.team_id)
        .all()
    )

    mem_map: dict[str, list[dict]] = {}
    for m, t in rows:
        uid = str(m.user_id)
        mem_map.setdefault(uid, []).append({
            "team_id": str(m.team_id),
            "team_name": t.slug,
            "role": m.role,
        })

    return {
        "count": len(users),
        "users": [
            {
                "id": str(u.id),
                "email": u.email,
                "full_name": u.full_name,
                "global_role": u.global_role,
                "memberships": mem_map.get(str(u.id), []),
            }
            for u in users
        ],
    }

@router.post("/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    exists = db.query(User).filter(User.email == payload.email).first()
    if exists:
        raise HTTPException(400, "Email already registered")

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name,
        # global_role = user (default)
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"id": str(user.id), "email": user.email}

@router.get("/me")
def me(
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    memberships = (
        db.query(TeamMembership)
        .filter(TeamMembership.user_id == user.id)
        .all()
    )

    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "global_role": user.global_role,
        "memberships": [
            {"team_id": str(m.team_id), "role": m.role}
            for m in memberships
        ],
    }