from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers.auth import router as auth_router
from app.routers.users import router as users_router
from app.routers.users_admin import router as users_admin_router
from app.routers.content_nodes import router as nodes_router
from app.routers.assets import router as assets_router
from app.routers.memberships import router as memberships_router
from app.routers.departments import router as departments_router
from app.routers.teams import router as teams_router
from app.routers.experiences import router as experience_router
from app.routers.vendors import router as vendors_router
from app.routers.skills import router as skills_router
from app.routers.user_skills import router as user_skills_router
from app.routers.me import router as me_router
from app.routers.team_vendor_access import router as team_vendor_access_router
from app.routers.user_vendor_access import router as user_vendor_access_router

app = FastAPI(
    title="Portfolio System API",
    version="1.0.0",
    openapi_tags=[
        {"name": "Auth", "description": "Authentication"},
        {"name": "Users", "description": "User registration"},
        {"name": "Admin: Users", "description": "Admin user management"},
        {"name": "Departments", "description": "Department management"},
        {"name": "Teams", "description": "Team management"},
        {"name": "Memberships", "description": "Team membership & roles"},
        {"name": "Vendors", "description": "Vendor management"},
        {"name": "Skills", "description": "Skill management"},
        {"name": "Team Vendor Access", "description": "Team vendor access management"},
        {"name": "User Vendor Override", "description": "User vendor access overrides"},
        {"name": "Experiences", "description": "Experience management"},
        {"name": "User Skills", "description": "User skill profiles"},
        {"name": "Me", "description": "Current user profile"},
        {"name": "Content", "description": "Content tree"},
        {"name": "Assets", "description": "File uploads"},
    ],
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(users_router)
app.include_router(users_admin_router)
app.include_router(departments_router)
app.include_router(teams_router)
app.include_router(memberships_router)
app.include_router(vendors_router)
app.include_router(skills_router)
app.include_router(team_vendor_access_router)
app.include_router(user_vendor_access_router)
app.include_router(experience_router)
app.include_router(user_skills_router)
app.include_router(me_router)
app.include_router(nodes_router)
app.include_router(assets_router)

@app.get("/health")
def health():
    return {"status": "ok"}
