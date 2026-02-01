import enum

class GlobalRole(str, enum.Enum):
    admin = "admin"
    user = "user"

class TeamRole(str, enum.Enum):
    manager = "manager"
    team_leader = "team_leader"
    employee = "employee"
    # optional: viewer = "viewer"

class PublishStatus(str, enum.Enum):
    draft = "draft"
    published = "published"
    archived = "archived"

class NodeType(str, enum.Enum):
    folder = "folder"
    page = "page"
    link = "link"

class AssetType(str, enum.Enum):
    image = "image"
    file = "file"
    video = "video"
    other = "other"

# NEW
class ApprovalStatus(str, enum.Enum):
    draft = "draft"
    pending = "pending"
    approved = "approved"
    rejected = "rejected"

class SkillLevel(str, enum.Enum):
    beginner = "beginner"
    intermediate = "intermediate"
    advanced = "advanced"
    expert = "expert"

class AccessMode(str, enum.Enum):
    allow = "allow"
    deny = "deny"

class EmailStatus(str, enum.Enum):
    queued = "queued"
    sent = "sent"
    failed = "failed"
