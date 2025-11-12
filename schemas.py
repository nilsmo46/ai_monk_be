from pydantic import BaseModel, ConfigDict
from typing import Optional, List
from uuid import UUID


class NodeBase(BaseModel):
    name: str
    parent_id: Optional[UUID] = None
    data: Optional[str] = None


class NodeCreate(NodeBase):
    pass


class NodeUpdate(BaseModel):
    name: Optional[str] = None
    parent_id: Optional[UUID] = None


class NodeRead(BaseModel):
    id: UUID
    name: str
    parent_id: Optional[UUID]
    path: Optional[str] = None
    data: Optional[str] = None
    children: List["NodeRead"] = []
    
    model_config = ConfigDict(from_attributes=True)

class NodeNestedCreate(BaseModel):
    id: Optional[UUID] = None
    name: str
    data: Optional[str] = None
    children: List["NodeNestedCreate"] = []

NodeNestedCreate.model_rebuild()
NodeRead.model_rebuild()
