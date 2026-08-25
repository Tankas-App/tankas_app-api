from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from uuid import UUID

class RewardModel(BaseModel):
    id: Optional[UUID] = None
    name: str
    description: str
    points_required: int
    image_url: Optional[str] = None
    available: Optional[bool] = None
    created_at: datetime = Field(default_factory=datetime.now)

    class Config:
        from_attributes = True