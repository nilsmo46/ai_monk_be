import uuid
from sqlalchemy import Column, Text, String, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.types import UserDefinedType
from sqlalchemy.dialects.postgresql import UUID
from database import Base


class LtreeType(UserDefinedType):
    def get_col_spec(self, **kw):
        return "LTREE"

    def bind_processor(self, dialect):
        return lambda value: value

    def result_processor(self, dialect, coltype):
        return lambda value: value


class Node(Base):
    __tablename__ = "nodes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    name = Column(String, nullable=False)
    parent_id = Column(UUID(as_uuid=True), ForeignKey("nodes.id", ondelete="CASCADE"), nullable=True)
    path = Column(LtreeType)
    data = Column(Text, nullable=True)
    children = relationship("Node", cascade="all, delete", lazy="selectin")
