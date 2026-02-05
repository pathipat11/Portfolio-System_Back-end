from collections import defaultdict
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.auth import get_db, get_current_user
from app.models.department import Department
from app.models.experience_submission import ExperienceSubmission
from app.models.experience_submission_skill import ExperienceSubmissionSkill
from app.models.membership import TeamMembership
from app.core.security import hash_password
from app.models.skill import Skill
from app.models.team_vendor_access import TeamVendorAccess
from app.models.user import User
from app.models.team import Team

from app.models.user_vendor_access import UserVendorAccess
from app.models.vendor import Vendor
from app.schemas.user import RegisterRequest

router = APIRouter(prefix="/users", tags=["Users"])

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

@router.get("/graph")
def list_users_graph(
    user_id: str | None = None,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    # ----------------------------
    # 1) USERS
    # ----------------------------
    q = db.query(User).filter(User.is_active == True)
    if user_id:
        q = q.filter(User.id == user_id)

    users = q.order_by(User.email).all()
    user_ids = [u.id for u in users]
    if not users:
        return {"count": 0, "users": []}

    # =====================================================
    # 2) USER -> USER_VENDOR_ACCESS (vendor ของ user)
    # =====================================================
    uva_rows = (
        db.query(UserVendorAccess, Vendor)
        .join(Vendor, Vendor.id == UserVendorAccess.vendor_id)
        .filter(UserVendorAccess.user_id.in_(user_ids))
        .order_by(UserVendorAccess.user_id, Vendor.slug)
        .all()
    )

    user_vendor_map: dict[str, list[dict]] = defaultdict(list)
    for (uva, v) in uva_rows:
        user_vendor_map[str(uva.user_id)].append({
            "vendor": {
                "id": str(v.id),
                "name": v.name,
                "slug": v.slug,
                "website": v.website,
            },
            "access": {
                "id": str(uva.id),
                "mode": uva.mode,
                "reason": uva.reason,
                "created_by": str(uva.created_by) if uva.created_by else None,
                "created_at": uva.created_at,
            },
        })

    # =====================================================
    # 3) MEMBERSHIPS + TEAM + DEPARTMENT  (ดึงทุกทีมที่แต่ละ user อยู่)
    # =====================================================
    mem_rows = (
        db.query(TeamMembership, Team, Department)
        .join(Team, Team.id == TeamMembership.team_id)
        .join(Department, Department.id == Team.department_id)
        .filter(TeamMembership.user_id.in_(user_ids))
        .order_by(TeamMembership.user_id, Department.slug, Team.slug)
        .all()
    )

    team_ids = list({m.team_id for (m, t, d) in mem_rows})

    # สร้างโครง department->teams ให้ต่อ user
    user_dept_map: dict[str, dict[str, dict]] = defaultdict(dict)
    # team_obj เก็บ global เพื่อให้เติม vendors/experiences ได้ทีเดียว (ไม่ซ้ำ)
    team_obj_map: dict[str, dict] = {}

    for (m, t, d) in mem_rows:
        uid = str(m.user_id)
        did = str(d.id)
        tid = str(t.id)

        # dept node per user
        if did not in user_dept_map[uid]:
            user_dept_map[uid][did] = {
                "id": did,
                "name": d.name,
                "slug": d.slug,
                "description": d.description,
                "is_active": d.is_active,
                "teams": [],
            }

        # team object (shared)
        if tid not in team_obj_map:
            team_obj_map[tid] = {
                "id": tid,
                "name": t.name,
                "slug": t.slug,
                "description": t.description,
                "is_active": t.is_active,
                "created_at": t.created_at,
                "updated_at": t.updated_at,
                "membership": None,   # ใส่ per-user ข้างล่าง (จะ copy แยก)
                "team_vendors": [],
                "experiences": [],
            }

        # ***สำคัญ*** team เดียวกันอาจมีหลาย user
        # ห้ามยัด team_obj_map[tid] ตัวเดียวลงไปในหลาย user แบบอ้างอิงร่วม
        # ให้ทำ shallow copy ต่อ user เพื่อใส่ membership role ของคนนั้น
        team_view = {
            **team_obj_map[tid],
            "membership": {
                "id": str(m.id),
                "role": m.role,
                "created_at": m.created_at,
            },
        }

        user_dept_map[uid][did]["teams"].append(team_view)

    # =====================================================
    # 4) TEAM -> VENDORS IN TEAM
    # =====================================================
    if team_ids:
        tva_rows = (
            db.query(TeamVendorAccess, Vendor, Skill)
            .join(Vendor, Vendor.id == TeamVendorAccess.vendor_id)
            .join(Skill, Skill.vendor_id == Vendor.id)
            .filter(TeamVendorAccess.team_id.in_(team_ids))
            .order_by(TeamVendorAccess.team_id, Vendor.slug)
            .all()
        )

        for (tva, v, s) in tva_rows:
            tid = str(tva.team_id)
            if tid in team_obj_map:
                team_obj_map[tid]["team_vendors"].append({
                    "vendor": {
                        "id": str(v.id),
                        "name": v.name,
                        "slug": v.slug,
                        "website": v.website,
                    },
                    # "access": {
                    #     "id": str(tva.id),
                    #     "created_by": str(tva.created_by) if tva.created_by else None,
                    #     "created_at": tva.created_at,
                    # },
                    "skill_count": db.query(Skill).filter(Skill.vendor_id == v.id).count(),
                    "skills": [
                        {
                            "id": str(s.id),
                            "name": s.name,
                            "slug": s.slug,
                            "category": s.category,
                            "description": s.description,
                            "is_active": s.is_active,
                        }
                    ]
                })

    # =====================================================
    # 5) EXPERIENCES IN TEAM (ของ user ทุกคน)
    # =====================================================
    exp_rows = []
    if team_ids:
        exp_rows = (
            db.query(ExperienceSubmission)
            .filter(
                ExperienceSubmission.user_id.in_(user_ids),
                ExperienceSubmission.team_id.in_(team_ids),
            )
            .order_by(ExperienceSubmission.team_id, ExperienceSubmission.created_at.desc())
            .all()
        )
    exp_ids = [e.id for e in exp_rows]

    # =====================================================
    # 6) EXPERIENCE -> SKILLS (+ Skill + Vendor)
    # =====================================================
    exp_skill_map: dict[str, list[dict]] = defaultdict(list)

    if exp_ids:
        exp_skill_rows = (
            db.query(ExperienceSubmissionSkill, Skill, Vendor)
            .join(Skill, Skill.id == ExperienceSubmissionSkill.skill_id)
            .join(Vendor, Vendor.id == Skill.vendor_id)
            .filter(ExperienceSubmissionSkill.submission_id.in_(exp_ids))
            .order_by(ExperienceSubmissionSkill.submission_id, Vendor.slug, Skill.slug)
            .all()
        )

        for (ess, s, v) in exp_skill_rows:
            exp_skill_map[str(ess.submission_id)].append({
                "level": ess.level,
                "years_exp": ess.years_exp,
                "notes": ess.notes,
                "skill": {
                    "id": str(s.id),
                    "name": s.name,
                    "slug": s.slug,
                    "category": s.category,
                    "description": s.description,
                    "is_active": s.is_active,
                    "vendor": {
                        "id": str(v.id),
                        "name": v.name,
                        "slug": v.slug,
                        "website": v.website,
                    },
                },
            })

    # ใส่ experience ลง team_obj_map (แล้ว user ที่มีทีมนี้จะเห็นด้วย แต่เราจะ filter ตอน build response)
    # แต่เพื่อไม่ให้ทุกคนเห็น experience ของทุกคนในทีมเดียวกัน:
    # เราจะเก็บแยกเป็น key (team_id, user_id)
    exp_by_team_user: dict[tuple[str, str], list[dict]] = defaultdict(list)

    for e in exp_rows:
        key = (str(e.team_id), str(e.user_id))
        exp_by_team_user[key].append({
            "id": str(e.id),
            "title": e.title,
            "description": e.description,
            "role_in_project": e.role_in_project,
            "evidence_urls": e.evidence_urls,
            "status": e.status,
            "submitted_at": e.submitted_at,
            "reviewed_by": str(e.reviewed_by) if e.reviewed_by else None,
            "reviewed_at": e.reviewed_at,
            "review_comment": e.review_comment,
            "created_at": e.created_at,
            "updated_at": e.updated_at,
            "skills": exp_skill_map.get(str(e.id), []),
        })

    # =====================================================
    # FINAL BUILD (User -> Departments -> Teams)
    # =====================================================
    out_users = []
    for u in users:
        uid = str(u.id)

        # แปลง dept map -> list และเติม experiences ต่อทีมแบบถูก user
        dept_list = list(user_dept_map.get(uid, {}).values())

        for dept in dept_list:
            for team in dept["teams"]:
                tid = team["id"]

                # เติม team_vendors จาก global map
                team["team_vendors"] = team_obj_map[tid]["team_vendors"]

                # เติม experiences ของ user คนนี้ในทีมนี้เท่านั้น
                team["experiences"] = exp_by_team_user.get((tid, uid), [])

        out_users.append({
            "id": uid,
            "email": u.email,
            "full_name": u.full_name,
            "global_role": u.global_role,
            "user_vendors": user_vendor_map.get(uid, []),
            "departments": dept_list,
        })

    return {"count": len(out_users), "users": out_users}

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
    
@router.get("/me/graph")
def me_graph(
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    uid = user.id

    # ----------------------------
    # A) user -> vendors ของตัวเอง (UserVendorAccess + Vendor)
    # ----------------------------
    uva_rows = (
        db.query(UserVendorAccess, Vendor)
        .join(Vendor, Vendor.id == UserVendorAccess.vendor_id)
        .filter(UserVendorAccess.user_id == uid)
        .order_by(Vendor.slug)
        .all()
    )

    user_vendors = [
        {
            "id": str(v.id),
            "name": v.name,
            "slug": v.slug,
            "website": v.website,
            "access": {
                "id": str(uva.id),
                "mode": uva.mode,
                "reason": uva.reason,
                "created_by": str(uva.created_by) if uva.created_by else None,
                "created_at": uva.created_at,
            },
        }
        for (uva, v) in uva_rows
    ]

    # ----------------------------
    # B) memberships -> teams (+ department)
    # ----------------------------
    mem_rows = (
        db.query(TeamMembership, Team, Department)
        .join(Team, Team.id == TeamMembership.team_id)
        .join(Department, Department.id == Team.department_id)
        .filter(TeamMembership.user_id == uid)
        .order_by(Department.slug, Team.slug)
        .all()
    )

    team_ids = [m.team_id for (m, t, d) in mem_rows]

    memberships = []
    team_map: dict[str, dict] = {}
    for (m, t, d) in mem_rows:
        tid = str(t.id)
        team_obj = {
            "id": tid,
            "name": t.name,
            "slug": t.slug,
            "description": t.description,
            "is_active": t.is_active,
            "created_at": t.created_at,
            "updated_at": t.updated_at,
            "department": {
                "id": str(d.id),
                "name": d.name,
                "slug": d.slug,
                "description": d.description,
                "is_active": d.is_active,
                "created_at": d.created_at,
                "updated_at": d.updated_at,
            },
            "team_vendors": [],   # ใส่ทีหลัง
            "experiences": [],    # ใส่ทีหลัง
        }
        team_map[tid] = team_obj

        memberships.append(
            {
                "id": str(m.id),
                "user_id": str(m.user_id),
                "team_id": tid,
                "role": m.role,
                "created_at": m.created_at,
                "team": team_obj,
            }
        )

    # ----------------------------
    # C) teams -> vendors in team (TeamVendorAccess + Vendor)
    # ----------------------------
    if team_ids:
        tva_rows = (
            db.query(TeamVendorAccess, Vendor)
            .join(Vendor, Vendor.id == TeamVendorAccess.vendor_id)
            .filter(TeamVendorAccess.team_id.in_(team_ids))
            .order_by(TeamVendorAccess.team_id, Vendor.slug)
            .all()
        )

        for (tva, v) in tva_rows:
            tid = str(tva.team_id)
            if tid in team_map:
                team_map[tid]["team_vendors"].append(
                    {
                        "id": str(v.id),
                        "name": v.name,
                        "slug": v.slug,
                        "website": v.website,
                        "access": {
                            "id": str(tva.id),
                            "team_id": str(tva.team_id),
                            "vendor_id": str(tva.vendor_id),
                            "created_by": str(tva.created_by) if tva.created_by else None,
                            "created_at": tva.created_at,
                        },
                    }
                )

    # ----------------------------
    # D) experience in team (ExperienceSubmission)
    # ----------------------------
    exp_rows = []
    if team_ids:
        exp_rows = (
            db.query(ExperienceSubmission)
            .filter(
                ExperienceSubmission.user_id == uid,
                ExperienceSubmission.team_id.in_(team_ids),
            )
            .order_by(ExperienceSubmission.team_id, ExperienceSubmission.created_at.desc())
            .all()
        )

    exp_ids = [e.id for e in exp_rows]

    # ----------------------------
    # E) experience skills (ExperienceSubmissionSkill + Skill + Vendor)
    # ----------------------------
    exp_skill_rows = []
    if exp_ids:
        exp_skill_rows = (
            db.query(ExperienceSubmissionSkill, Skill, Vendor)
            .join(Skill, Skill.id == ExperienceSubmissionSkill.skill_id)
            .join(Vendor, Vendor.id == Skill.vendor_id)
            .filter(ExperienceSubmissionSkill.submission_id.in_(exp_ids))
            .order_by(ExperienceSubmissionSkill.submission_id, Vendor.slug, Skill.slug)
            .all()
        )

    exp_skills_map: dict[str, list[dict]] = {}
    for (ess, s, v) in exp_skill_rows:
        sid = str(ess.submission_id)
        exp_skills_map.setdefault(sid, []).append(
            {
                "skill": {
                    "id": str(s.id),
                    "vendor_id": str(s.vendor_id),
                    "name": s.name,
                    "slug": s.slug,
                    "category": s.category,
                    "description": s.description,
                    "is_active": s.is_active,
                    "created_at": s.created_at,
                    "updated_at": s.updated_at,
                    "vendor": {
                        "id": str(v.id),
                        "name": v.name,
                        "slug": v.slug,
                        "website": v.website,
                    },
                },
                "level": ess.level,
                "years_exp": ess.years_exp,
                "notes": ess.notes,
            }
        )

    # ใส่ experiences ลง team_map
    for e in exp_rows:
        tid = str(e.team_id)
        if tid not in team_map:
            continue
        team_map[tid]["experiences"].append(
            {
                "id": str(e.id),
                "user_id": str(e.user_id),
                "team_id": str(e.team_id),
                "title": e.title,
                "description": e.description,
                "role_in_project": e.role_in_project,
                "evidence_urls": e.evidence_urls,
                "status": e.status,
                "submitted_at": e.submitted_at,
                "reviewed_by": str(e.reviewed_by) if e.reviewed_by else None,
                "reviewed_at": e.reviewed_at,
                "review_comment": e.review_comment,
                "created_at": e.created_at,
                "updated_at": e.updated_at,
                "skills": exp_skills_map.get(str(e.id), []),
            }
        )

    # ----------------------------
    # FINAL RESPONSE
    # ----------------------------
    return {
        "user": {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "global_role": user.global_role,
        },
        "user_vendor_access": user_vendors,
        "memberships": memberships,
    }