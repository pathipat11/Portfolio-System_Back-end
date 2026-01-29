from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import get_db, get_current_user
from app.models.department import Department
from app.models.audit_log import AuditLog
from app.schemas.department import DepartmentCreate, DepartmentUpdate
from app.policies.rbac import is_admin

router = APIRouter(prefix="/departments", tags=["Departments"])


@router.get("/")
def list_departments(db: Session = Depends(get_db), user=Depends(get_current_user)):
    
    q = db.query(Department).order_by(Department.name).all()
    return {
        "count": len(q),
        "departments": q,
    }


@router.post("/")
def create_department(
    payload: DepartmentCreate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    if not is_admin(user):
        raise HTTPException(403, "Admin only")

    dep = Department(**payload.model_dump())
    db.add(dep)
    db.flush()

    db.add(
        AuditLog(
            actor_id=user.id,
            action="department.create",
            entity_type="department",
            entity_id=dep.id,
            meta={"name": dep.name, "slug": dep.slug},
        )
    )

    db.commit()
    db.refresh(dep)
    return dep


@router.patch("/{department_id}")
def update_department(
    department_id: str,
    payload: DepartmentUpdate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    if not is_admin(user):
        raise HTTPException(403, "Admin only")

    dep = db.get(Department, department_id)
    if not dep:
        raise HTTPException(404, "Department not found")

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(dep, k, v)

    db.add(
        AuditLog(
            actor_id=user.id,
            action="department.update",
            entity_type="department",
            entity_id=dep.id,
            meta={"slug": dep.slug},
        )
    )

    db.commit()
    return dep
