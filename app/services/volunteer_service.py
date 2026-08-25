from datetime import datetime
from typing import List
from supabase import Client
from fastapi import HTTPException, status
from app.schemas.volunteer import VolunteerCreate, VolunteerResponse, DiscussionMessageCreate, DiscussionMessageResponse 

class VolunteerService:
    def __init__(self, supabase: Client):
        self.supabase = supabase

    # ------------------------------------------------------------------
    # CORE VOLUNTEER METHODS
    # ------------------------------------------------------------------
    
    async def volunteer_for_issue(
        self, 
        issue_id: str, 
        username: str, 
        volunteer_data: VolunteerCreate
    ) -> VolunteerResponse:
        # Get user
        user_res = self.supabase.table("profiles").select("*").eq("username", username).execute()
        
        # Handle dict response
        if isinstance(user_res, dict):
            user_data = user_res.get("data", [])
        else:
            user_data = user_res.data if hasattr(user_res, 'data') else []
            
        if not user_data:
            raise HTTPException(status_code=404, detail="User not found")
        user = user_data[0]
        
        # Check if issue exists and is open
        issue_res = self.supabase.table("issues").select("*").eq("id", issue_id).execute()
        
        # Handle dict response
        if isinstance(issue_res, dict):
            issue_data = issue_res.get("data", [])
        else:
            issue_data = issue_res.data if hasattr(issue_res, 'data') else []
            
        if not issue_data:
            raise HTTPException(status_code=404, detail="Issue not found")
        issue = issue_data[0]
        
        if issue["status"] == "resolved":
            raise HTTPException(status_code=400, detail="Issue already resolved")
        
        # Check if already volunteered
        existing = self.supabase.table("volunteers").select("*").eq("issue_id", issue_id).eq("user_id", user["id"]).eq("status", "active").execute()
        
        # Handle dict response
        if isinstance(existing, dict):
            existing_data = existing.get("data", [])
        else:
            existing_data = existing.data if hasattr(existing, 'data') else []
        
        if existing_data:
            raise HTTPException(status_code=400, detail="Already volunteered for this issue")
        
        # Create volunteer record
        volunteer_dict = {
            "issue_id": issue_id,
            "user_id": user["id"],
            "status": "active",
            "contribution": volunteer_data.contribution,
            "volunteered_at": datetime.now().isoformat()
        }
        
        result = self.supabase.table("volunteers").insert(volunteer_dict).execute()
        
        # Handle dict response
        if isinstance(result, dict):
            result_data = result.get("data", [])
        else:
            result_data = result.data if hasattr(result, 'data') else []
            
        if not result_data:
             raise HTTPException(status_code=500, detail="Failed to volunteer")
        
        # Award points for volunteering
        new_points = (user.get("points") or 0) + 5
        self.supabase.table("profiles").update({"points": new_points}).eq("id", user["id"]).execute()
        
        # Update issue status to "in_progress" if first volunteer
        # Count active volunteers
        count_res = self.supabase.table("volunteers").select("*", count="exact").eq("issue_id", issue_id).eq("status", "active").execute()
        volunteer_count = count_res.count
        
        if volunteer_count == 1 and issue["status"] == "open":
            self.supabase.table("issues").update({
                "status": "in_progress", 
                "updated_at": datetime.now().isoformat()
            }).eq("id", issue_id).execute()
        
        # Return volunteer record with username (join needed or fetch)
        # For simplicity, we construct response since we have user info
        volunteer = result_data[0]
        volunteer["username"] = user["username"]
        volunteer["avatar"] = user.get("avatar_url")
        return self._format_volunteer_response(volunteer)
    
    async def withdraw_volunteer(self, issue_id: str, username: str):
        user_res = self.supabase.table("profiles").select("id").eq("username", username).execute()
        
        # Handle dict response
        if isinstance(user_res, dict):
            user_data = user_res.get("data", [])
        else:
            user_data = user_res.data if hasattr(user_res, 'data') else []
            
        if not user_data:
             raise HTTPException(status_code=404, detail="User not found")
        user_id = user_data[0]["id"]
        
        # Update status
        result = self.supabase.table("volunteers").update({
            "status": "withdrawn"
            # "withdrawn_at": datetime.now().isoformat() # Add column if needed
        }).eq("issue_id", issue_id).eq("user_id", user_id).eq("status", "active").execute()
        
        # Handle dict response
        if isinstance(result, dict):
            result_data = result.get("data", [])
        else:
            result_data = result.data if hasattr(result, 'data') else []
        
        if not result_data:
            raise HTTPException(status_code=404, detail="Volunteer record not found")
        
        return {"message": "Volunteer withdrawn successfully"}
    
    async def get_volunteers_for_issue(self, issue_id: str) -> List[VolunteerResponse]:
        # Join with profiles
        response = self.supabase.table("volunteers").select("*, profiles(username, avatar_url)").eq("issue_id", issue_id).eq("status", "active").execute()
        
        # Handle dict response
        if isinstance(response, dict):
            data = response.get("data", [])
        else:
            data = response.data if hasattr(response, 'data') else []
        
        volunteers = []
        for v in data:
            profile = v.get("profiles") or {}
            v["username"] = profile.get("username")
            v["avatar"] = profile.get("avatar_url")
            volunteers.append(v)
            
        return [self._format_volunteer_response(v) for v in volunteers]
    
    def _format_volunteer_response(self, volunteer: dict) -> VolunteerResponse:
        return VolunteerResponse(
            id=str(volunteer["id"]),
            issue_id=str(volunteer["issue_id"]),
            user_id=str(volunteer["user_id"]),
            username=volunteer.get("username", "Unknown"),
            avatar=volunteer.get("avatar"),
            volunteered_at=datetime.fromisoformat(volunteer["volunteered_at"].replace('Z', '+00:00')) if isinstance(volunteer["volunteered_at"], str) else volunteer["volunteered_at"],
            status=volunteer["status"],
            contribution=volunteer.get("contribution")
        )

    # ------------------------------------------------------------------
    # DISCUSSION METHODS
    # ------------------------------------------------------------------

    async def post_discussion_message(
        self,
        issue_id: str,
        username: str,
        message_data: DiscussionMessageCreate
    ) -> DiscussionMessageResponse:
        """Post a message in the volunteer discussion"""
        
        # Get user
        user_res = self.supabase.table("profiles").select("*").eq("username", username).execute()
        
        # Handle dict response
        if isinstance(user_res, dict):
            user_data = user_res.get("data", [])
        else:
            user_data = user_res.data if hasattr(user_res, 'data') else []
            
        if not user_data:
            raise HTTPException(status_code=404, detail="User not found")
        user = user_data[0]
        
        # Check if issue exists
        issue_res = self.supabase.table("issues").select("id").eq("id", issue_id).execute()
        
        # Handle dict response
        if isinstance(issue_res, dict):
            issue_data = issue_res.get("data", [])
        else:
            issue_data = issue_res.data if hasattr(issue_res, 'data') else []
            
        if not issue_data:
            raise HTTPException(status_code=404, detail="Issue not found")
        
        # Check if user is a volunteer for this issue (Authorization)
        is_volunteer = self.supabase.table("volunteers").select("id").eq("issue_id", issue_id).eq("user_id", user["id"]).eq("status", "active").execute()
        
        # Handle dict response
        if isinstance(is_volunteer, dict):
            is_volunteer_data = is_volunteer.get("data", [])
        else:
            is_volunteer_data = is_volunteer.data if hasattr(is_volunteer, 'data') else []
        
        if not is_volunteer_data:
            raise HTTPException(
                status_code=403, 
                detail="Only active volunteers can post in discussion"
            )
        
        # Create discussion message
        message_dict = {
            "issue_id": issue_id,
            "user_id": user["id"],
            "content": message_data.message,
            "created_at": datetime.now().isoformat()
        }
        
        result = self.supabase.table("volunteer_discussions").insert(message_dict).execute()
        
        # Handle dict response
        if isinstance(result, dict):
            result_data = result.get("data", [])
        else:
            result_data = result.data if hasattr(result, 'data') else []
        
        # Return the message
        message = result_data[0]
        message["username"] = user["username"]
        message["avatar"] = user.get("avatar_url")
        
        return self._format_discussion_message(message)

    async def get_discussion_messages(
        self,
        issue_id: str,
        username: str
    ) -> List[DiscussionMessageResponse]:
        """Get all discussion messages for an issue"""
        
        # Check if user is a volunteer (Authorization)
        user_res = self.supabase.table("profiles").select("id").eq("username", username).execute()
        
        # Handle dict response
        if isinstance(user_res, dict):
            user_data = user_res.get("data", [])
        else:
            user_data = user_res.data if hasattr(user_res, 'data') else []
            
        if not user_data:
             raise HTTPException(status_code=404, detail="User not found")
        user_id = user_data[0]["id"]

        is_volunteer = self.supabase.table("volunteers").select("id").eq("issue_id", issue_id).eq("user_id", user_id).eq("status", "active").execute()
        
        # Handle dict response
        if isinstance(is_volunteer, dict):
            is_volunteer_data = is_volunteer.get("data", [])
        else:
            is_volunteer_data = is_volunteer.data if hasattr(is_volunteer, 'data') else []
        
        if not is_volunteer_data:
            raise HTTPException(
                status_code=403,
                detail="Only volunteers can view discussion"
            )
        
        # Get messages with profiles
        response = self.supabase.table("volunteer_discussions").select("*, profiles(username, avatar_url)").eq("issue_id", issue_id).order("created_at").execute()
        
        # Handle dict response
        if isinstance(response, dict):
            data = response.get("data", [])
        else:
            data = response.data if hasattr(response, 'data') else []
        
        messages = []
        for m in data:
            profile = m.get("profiles") or {}
            m["username"] = profile.get("username")
            m["avatar"] = profile.get("avatar_url")
            messages.append(m)
        
        return [self._format_discussion_message(m) for m in messages]

    def _format_discussion_message(self, message: dict) -> DiscussionMessageResponse:
        return DiscussionMessageResponse(
            id=str(message["id"]),
            issue_id=str(message["issue_id"]),
            user_id=str(message["user_id"]),
            username=message.get("username", "Unknown"),
            avatar=message.get("avatar"),
            message=message["content"],
            created_at=datetime.fromisoformat(message["created_at"].replace('Z', '+00:00')) if isinstance(message["created_at"], str) else message["created_at"]
        )