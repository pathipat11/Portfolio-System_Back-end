from sqlalchemy.orm import Session
from sqlalchemy import select
from app.models.membership import TeamMembership
from app.models.team import Team
from app.models.enums import TeamRole, GlobalRole
from app.models.user import User

def is_admin(user: User) -> bool:
    return user.global_role == GlobalRole.admin

def get_team_role(db: Session, user_id, team_id):
    return (
        db.query(TeamMembership)
        .filter_by(user_id=user_id, team_id=team_id)
        .first()
    )

def is_team_member(db: Session, user: User, team_id) -> bool:
    if is_admin(user):
        return True
    return get_team_role(db, user.id, team_id) is not None

def can_manage_team(db: Session, user: User, team_id) -> bool:
    if is_admin(user):
        return True

    membership = get_team_role(db, user.id, team_id)
    if not membership:
        return False

    return membership is not None and membership.role == TeamRole.manager

def can_manage_team_vendors(db: Session, user: User, team_id) -> bool:
    if user.global_role == GlobalRole.admin:
        return True

    membership = get_team_role(db, user.id, team_id)
    if not membership:
        return False

    return membership.role == TeamRole.manager

def can_config_team(db: Session, user: User, team_id) -> bool:
    if is_admin(user):
        return True

    membership = get_team_role(db, user.id, team_id)
    return membership is not None and membership.role == TeamRole.manager

def can_manage_department(db: Session, user: User, department_id) -> bool:
    if is_admin(user):
        return True

    team_ids = db.query(Team.id).filter(Team.department_id == department_id).subquery()

    membership = (
        db.query(TeamMembership)
        .filter(
            TeamMembership.user_id == user.id,
            TeamMembership.team_id.in_(select(team_ids.c.id)),
            TeamMembership.role == TeamRole.manager,
        )
        .first()
    )
    return membership is not None

def can_publish_node(db: Session, user: User, team_id) -> bool:
    return can_manage_team(db, user, team_id)
