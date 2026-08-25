from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Boolean, Float
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base
from datetime import datetime
import uuid

class Collection(Base):
    __tablename__ = "collections"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    issue_id = Column(UUID(as_uuid=True), ForeignKey("issues.id"), nullable=False, index=True)
    collected_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    quantity = Column(Integer, nullable=True)
    photo_url = Column(String, nullable=True)
    
    # AI Verification
    verified = Column(Boolean, default=False)
    ai_confidence_score = Column(Float, nullable=True)  # 0-100%
    ai_verification_details = Column(String, nullable=True)  # JSON stored as string
    
    # Manual override verification
    verified_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    verified_at = Column(DateTime, nullable=True)
    manual_verified = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)