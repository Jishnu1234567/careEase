from sqlalchemy import Boolean, Column, DateTime, Index, Integer, JSON, String, Text, func

from app.database.base import Base


class KnowledgeChunk(Base):
    """A retrievable, non-patient hospital information chunk."""

    __tablename__ = "knowledge_chunks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    category = Column(String(80), nullable=False, default="general")
    source = Column(String(300), nullable=True)
    content = Column(Text, nullable=False)
    embedding = Column(JSON, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True, server_default="1")
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        Index("ix_knowledge_chunk_active_category", "is_active", "category"),
    )
