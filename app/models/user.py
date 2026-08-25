from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional

# Deprecated SQLAlchemy model replaced by Pydantic model for Supabase integration
class User(BaseModel):
    id: str
    username: str
    email: Optional[str] = None
    phone_number: Optional[str] = None
    display_name: Optional[str] = None
    avatar: Optional[str] = None
    points: int = 0
    tasks_completed: int = 0
    tasks_reported: int = 0
    badge_tier: str = "bronze"
    created_at: Optional[datetime] = None
    
    model_config = ConfigDict(from_attributes=True)

UserModel = User