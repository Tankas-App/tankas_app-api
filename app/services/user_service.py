from datetime import datetime
from supabase import Client
from fastapi import HTTPException, status
from app.schemas.user import UserResponse, UserUpdate
from app.schemas.dashboard import DashboardStats
import logging

logger = logging.getLogger(__name__)

class UserService:
    def __init__(self, supabase: Client):
        self.supabase = supabase
    
    async def get_user_by_username(self, username: str) -> UserResponse:
        """Get user profile by username"""
        try:
            response = self.supabase.table("profiles").select("*").eq("username", username).execute()
            
            if not response.data:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )
            
            user = response.data[0]
            
            return UserResponse(
                id=user["id"],
                username=user["username"],
                email="",  # Email not stored in profiles, only in auth
                display_name=user.get("display_name"),
                avatar=user.get("avatar_url"),
                points=user["points"],
                tasks_completed=user["tasks_completed"],
                tasks_reported=user["tasks_reported"],
                areas_cleaned=user["areas_cleaned"],
                created_at=user["created_at"]
            )
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting user: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to get user"
            )
    
    async def get_user_by_id(self, user_id: str) -> UserResponse:
        """Get user profile by UUID"""
        try:
            response = self.supabase.table("profiles").select("*").eq("id", user_id).execute()
            
            if not response.data:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )
            
            user = response.data[0]
            
            return UserResponse(
                id=user["id"],
                username=user["username"],
                email="",
                display_name=user.get("display_name"),
                avatar=user.get("avatar_url"),
                points=user["points"],
                tasks_completed=user["tasks_completed"],
                tasks_reported=user["tasks_reported"],
                areas_cleaned=user["areas_cleaned"],
                created_at=user["created_at"]
            )
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting user by ID: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to get user"
            )
    
    async def update_user(self, user_id: str, update_data: UserUpdate) -> UserResponse:
        """Update user profile"""
        try:
            update_dict = update_data.model_dump(exclude_unset=True)
            update_dict["updated_at"] = datetime.now().isoformat()
            
            self.supabase.table("profiles").update(update_dict).eq("id", user_id).execute()
            
            return await self.get_user_by_id(user_id)
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error updating user: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update user"
            )
    
    async def update_avatar(self, user_id: str, avatar_url: str) -> UserResponse:
        """Update user avatar"""
        try:
            self.supabase.table("profiles").update({
                "avatar_url": avatar_url,
                "updated_at": datetime.now().isoformat()
            }).eq("id", user_id).execute()
            
            return await self.get_user_by_id(user_id)
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error updating avatar: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update avatar"
            )
    
    async def get_dashboard(self, user_id: str) -> DashboardStats:
        """Get user dashboard stats"""
        try:
            # Get user profile
            user_response = self.supabase.table("profiles").select("*").eq("id", user_id).execute()
            
            # Handle dict response
            if isinstance(user_response, dict):
                user_data = user_response.get("data", [])
            else:
                user_data = user_response.data if hasattr(user_response, 'data') else []
            
            if not user_data:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="User not found"
                )
            
            user = user_data[0]
            
            # Get recent issues reported by user
            issues_response = self.supabase.table("issues").select(
                "id, title, status, created_at"
            ).eq("user_id", user_id).order("created_at", desc=True).limit(5).execute()
            
            # Handle dict response
            if isinstance(issues_response, dict):
                issues_data = issues_response.get("data", [])
            else:
                issues_data = issues_response.data if hasattr(issues_response, 'data') else []
            
            recent_issues = [
                {
                    "id": issue["id"],
                    "title": issue["title"],
                    "status": issue["status"],
                    "created_at": issue["created_at"]
                }
                for issue in issues_data
            ]
            
            return DashboardStats(
                username=user["username"],
                display_name=user.get("display_name"),
                avatar=user.get("avatar_url"),
                points=user["points"],
                tasks_completed=user["tasks_completed"],
                tasks_reported=user["tasks_reported"],
                areas_cleaned=user["areas_cleaned"],
                recent_issues=recent_issues
            )
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error getting dashboard: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to get dashboard"
            )