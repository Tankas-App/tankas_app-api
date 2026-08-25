from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Float, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base
from datetime import datetime
import uuid

class Issue(Base):
    __tablename__ = "issues"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    
    # Location (GeoJSON)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    
    picture_url = Column(String, nullable=True)
    priority = Column(String, default="medium")  # low, medium, high
    difficulty = Column(String, default="medium")  # easy, medium, hard
    status = Column(String, default="open", index=True)  # open, in_progress, resolved
    
    points_assigned = Column(Integer, default=0)
    reward_listing = Column(String, nullable=True)
    
    # Resolution
    resolved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    resolution_picture_url = Column(String, nullable=True)
    resolution_latitude = Column(Float, nullable=True)
    resolution_longitude = Column(Float, nullable=True)
    verification_distance_meters = Column(Float, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

# Alias for backward compatibility with old code
IssueModel = Issue
