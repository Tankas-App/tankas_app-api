from typing import List
from datetime import datetime
from fastapi import HTTPException
from supabase import Client
from app.schemas.pledge import PledgeCreate, PledgeResponse

class PledgeService:
    def __init__(self, supabase: Client):
        self.supabase = supabase
    
    async def create_pledge(
        self, 
        issue_id: str, 
        username: str, 
        pledge_data: PledgeCreate
    ) -> PledgeResponse:
        # Validate
        if pledge_data.reward_type in ["points", "money"] and not pledge_data.reward_amount:
            raise HTTPException(status_code=400, detail="reward_amount required for points/money")
        
        if pledge_data.reward_type == "item" and not pledge_data.reward_description:
            raise HTTPException(status_code=400, detail="reward_description required for items")
        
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
        
        # Check issue exists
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
            raise HTTPException(status_code=400, detail="Cannot pledge for resolved issue")
        
        # Create pledge
        pledge_dict = {
            "issue_id": issue_id,
            "pledger_id": user["id"],
            "reward_type": pledge_data.reward_type,
            "reward_amount": pledge_data.reward_amount,
            "reward_description": pledge_data.reward_description,
            "status": "active",
            "created_at": datetime.now().isoformat()
        }
        
        # Note: The plan used `pledges` table with `user_id`, `issue_id`, `pledge_type`, `amount`, `description`.
        # The existing code used `reward_type`, `reward_amount`, `reward_description`.
        # I should adapt to the SQL schema I proposed in the plan.
        # Plan: user_id, issue_id, pledge_type, amount, description.
        
        result = self.supabase.table("pledges").insert(pledge_dict).execute()
        
        # Handle dict response
        if isinstance(result, dict):
            result_data = result.get("data", [])
        else:
            result_data = result.data if hasattr(result, 'data') else []
            
        if not result_data:
             raise HTTPException(status_code=500, detail="Failed to create pledge")
        pledge = result_data[0]
        
        # Award pledger points for generosity
        new_points = (user.get("points") or 0) + 20
        self.supabase.table("profiles").update({"points": new_points}).eq("id", user["id"]).execute()
        
        # Update issue priority (more pledges = higher priority)
        count_res = self.supabase.table("pledges").select("*", count="exact").eq("issue_id", issue_id).eq("status", "active").execute()
        if count_res.count >= 3:
            self.supabase.table("issues").update({"priority": "high"}).eq("id", issue_id).execute()
        
        # Format response
        # Need to map back to PledgeResponse schema which expects:
        # id, issue_id, pledger_id, pledger_username, reward_type, reward_amount, reward_description...
        return self._format_pledge_response(pledge, user["username"])
    
    async def get_pledges_for_issue(self, issue_id: str) -> List[PledgeResponse]:
        # Join with profiles to get username
        response = self.supabase.table("pledges").select("*, profiles(username)").eq("issue_id", issue_id).eq("status", "active").execute()
        
        # Handle dict response
        if isinstance(response, dict):
            data = response.get("data", [])
        else:
            data = response.data if hasattr(response, 'data') else []
        
        return [self._format_pledge_response(p, p.get("profiles", {}).get("username")) for p in data]
    
    async def distribute_pledges(self, issue_id: str, resolver_id: str):
        """Distribute all pledges to the resolver when issue is completed"""
        response = self.supabase.table("pledges").select("*").eq("issue_id", issue_id).eq("status", "active").execute()
        
        # Handle dict response
        if isinstance(response, dict):
            pledges = response.get("data", [])
        else:
            pledges = response.data if hasattr(response, 'data') else []
        
        total_points = 0
        total_money = 0
        
        for pledge in pledges:
            # Schema: reward_type, reward_amount
            p_type = pledge.get("reward_type")
            amount = pledge.get("reward_amount")
            
            if p_type == "points" and amount:
                try:
                    total_points += int(amount)
                except:
                    pass
            elif p_type == "money" and amount:
                try:
                    total_money += float(amount)
                except:
                    pass
            
            # Mark as distributed
            self.supabase.table("pledges").update({
                "status": "distributed",
                "distributed_to": resolver_id,
                "distributed_at": datetime.now().isoformat()
            }).eq("id", pledge["id"]).execute()
        
        # Award points to resolver
        if total_points > 0:
            resolver_res = self.supabase.table("profiles").select("points").eq("id", resolver_id).execute()
            
            # Handle dict response
            if isinstance(resolver_res, dict):
                resolver_data = resolver_res.get("data", [])
            else:
                resolver_data = resolver_res.data if hasattr(resolver_res, 'data') else []
                
            if resolver_data:
                current_points = resolver_data[0].get("points") or 0
                self.supabase.table("profiles").update({"points": current_points + total_points}).eq("id", resolver_id).execute()
        
        return {
            "total_points": total_points,
            "total_money": total_money,
            "pledge_count": len(pledges)
        }
    
    def _format_pledge_response(self, pledge: dict, username: str = None) -> PledgeResponse:
        return PledgeResponse(
            id=str(pledge["id"]),
            issue_id=str(pledge["issue_id"]),
            pledger_id=str(pledge["pledger_id"]),
            pledger_username=username or "Unknown",
            reward_type=pledge.get("reward_type"),
            reward_amount=pledge.get("reward_amount") or 0,
            reward_description=pledge.get("reward_description"),
            status=pledge.get("status", "active"),
            created_at=datetime.fromisoformat(pledge["created_at"].replace('Z', '+00:00')) if isinstance(pledge["created_at"], str) else pledge["created_at"],
            distributed_at=datetime.fromisoformat(pledge["distributed_at"].replace('Z', '+00:00')) if pledge.get("distributed_at") else None
        )
