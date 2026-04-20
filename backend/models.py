from sqlalchemy import Column, DateTime, Integer, String, Text, func
from database import Base


class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    hcp_id = Column(String(64), index=True, nullable=False)
    rep_id = Column(String(64), index=True, nullable=False)
    interaction_type = Column(String(64), nullable=False)
    channel = Column(String(64), nullable=False)
    raw_notes = Column(Text, nullable=False)
    summary = Column(Text, nullable=False)
    key_entities = Column(Text, nullable=True)
    next_action = Column(String(255), nullable=True)
    status = Column(String(32), default="logged")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
