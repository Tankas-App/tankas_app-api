from supabase import Client
from typing import List
from app.schemas.user import WarriorResponse
from fastapi import HTTPException, status
import logging

logger = logging.getLogger(__name__)

class WarriorService:
    def __init__(self, supabase: Client):
        self.supabase = supabase
    
    async def get_all_warriors(self, limit: int = 100, skip: int = 0) -> List[WarriorResponse]:
        """Get all users sorted by points (leaderboard)"""
        try:
            response = self.supabase.table("profiles").select("*").order(
                "points", desc=True
            ).range(skip, skip + limit - 1).execute()
            
            # Handle dict response
            if isinstance(response, dict):
                data = response.get("data", [])
            else:
                data = response.data if hasattr(response, 'data') else []
            
            warriors = [
                WarriorResponse(
                    id=warrior["id"],
                    username=warrior["username"],
                    display_name=warrior.get("display_name"),
                    avatar=warrior.get("avatar_url"),
                    points=warrior["points"],
                    tasks_completed=warrior["tasks_completed"]
                )
                for warrior in data
            ]
            
            return warriors
            
        except Exception as e:
            logger.error(f"Error getting warriors: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to get warriors"
            )
    
    async def get_warrior_by_id(self, user_id: str) -> WarriorResponse:
        """Get specific warrior details"""
        try:
            response = self.supabase.table("profiles").select("*").eq("id", user_id).execute()
            
            # Handle dict response
            if isinstance(response, dict):
                data = response.get("data", [])
            else:
                data = response.data if hasattr(response, 'data') else []
            
            if not data:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Warrior not found"
                )
            
            warrior = data[0]
            
            return WarriorResponse(
                id=warrior["id"],
                username=warrior["username"],
                display_name=warrior.get("display_name"),
                avatar=warrior.get("avatar_url"),
                points=warrior["points"],
                tasks_completed=warrior["tasks_completed"]
            )
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting warrior: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to get warrior"
            )