from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import get_db, get_current_user
from app.models.team import Team
from app.models.department import Department
from app.models.audit_log import AuditLog
from app.schemas.team import TeamCreate, TeamUpdate
from app.policies.rbac import is_admin, can_manage_department

router = APIRouter(prefix="/teams", tags=["Teams"])


@router.get("/")
def list_teams(department_id: str | None = None, db: Session = Depends(get_db), user=Depends(get_current_user)):
    q = db.query(Team).order_by(Team.name)
    if department_id:
        q = q.filter(Team.department_id == department_id)
    teams = q.all()
    return {
        "count": len(teams),
        "teams": teams,
    }
    
@router.post("/")
def create_team(
    payload: TeamCreate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    dep = db.get(Department, payload.department_id)
    if not dep:
        raise HTTPException(404, "Department not found")

    # admin หรือ super_manager ของแผนกนั้น
    if not (is_admin(user) or can_manage_department(db, user, dep.id)):
        raise HTTPException(403, "Permission denied")

    team = Team(**payload.model_dump())
    db.add(team)
    db.flush()

    db.add(
        AuditLog(
            actor_id=user.id,
            action="team.create",
            entity_type="team",
            entity_id=team.id,
            meta={"department_id": str(dep.id), "name": team.name, "slug": team.slug},
        )
    )

    db.commit()
    db.refresh(team)
    return team


@router.patch("/{team_id}")
def update_team(
    team_id: str,
    payload: TeamUpdate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(404, "Team not found")

    # admin หรือ super_manager ของแผนกทีมนี้
    if not (is_admin(user) or can_manage_department(db, user, team.department_id)):
        raise HTTPException(403, "Permission denied")

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(team, k, v)

    db.add(
        AuditLog(
            actor_id=user.id,
            action="team.update",
            entity_type="team",
            entity_id=team.id,
            meta={"department_id": str(team.department_id)},
        )
    )

    db.commit()
    return team
