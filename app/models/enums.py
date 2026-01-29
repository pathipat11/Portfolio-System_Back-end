import enum

class GlobalRole(str, enum.Enum):
    admin = "admin"
    user = "user"

class TeamRole(str, enum.Enum):
    super_manager = "super_manager"
    manager = "manager"
    member = "member"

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
