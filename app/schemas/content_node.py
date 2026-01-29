from pydantic import BaseModel
from typing import Optional
from app.models.enums import NodeType, PublishStatus

class NodeCreate(BaseModel):
    team_id: str
    parent_id: Optional[str] = None
    title: str
    slug: str
    node_type: NodeType = NodeType.folder
    content_md: Optional[str] = None
    link_url: Optional[str] = None
    sort_order: int = 0

class NodeUpdate(BaseModel):
    title: Optional[str]
    slug: Optional[str]
    content_md: Optional[str]
    link_url: Optional[str]
    sort_order: Optional[int]

class NodeMove(BaseModel):
    new_parent_id: Optional[str]
    new_sort_order: int
