from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Boolean, UUID
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from app.core.database import Base
from datetime import datetime
import uuid

class Volunteer(Base):
    __tablename__ = "volunteers"
    
    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    issue_id = Column(PGUUID(as_uuid=True), ForeignKey("issues.id"), nullable=False, index=True)
    
    group_id = Column(PGUUID(as_uuid=True), nullable=True, index=True)
    is_leader = Column(Boolean, default=False)
    solo_work = Column(Boolean, default=False)
    leader_validated = Column(Boolean, default=False)
    
    points_earned = Column(Integer, default=0)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        # Unique constraint: one user per issue per group per solo status
        # Can be added with migration
    )