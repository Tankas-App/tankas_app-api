from datetime import datetime
from typing import List, Optional
from supabase import Client
from fastapi import HTTPException, status, UploadFile
from app.schemas.issue import IssueCreate, IssueUpdate, IssueResponse, CommentCreate, CommentResponse
from app.services.location_service import LocationService
from app.services.storage_service import StorageService
from app.utils.points_calculator import calculate_points
from app.models.issue import IssueModel
from app.utils.exif_helper import extract_gps_from_image
from math import radians, sin, cos, sqrt, atan2

class IssueService:
    def __init__(self, supabase: Client):
        self.supabase = supabase
        self.location_service = LocationService()
        self.storage_service = StorageService()
        self.MAX_VERIFICATION_DISTANCE = 100
    
    def calculate_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance between two GPS coordinates in meters using Haversine formula"""
        R = 6371000
        lat1_rad = radians(lat1)
        lat2_rad = radians(lat2)
        delta_lat = radians(lat2 - lat1)
        delta_lon = radians(lon2 - lon1)
        a = sin(delta_lat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(delta_lon / 2) ** 2
        c = 2 * atan2(sqrt(a), sqrt(1 - a))
        return R * c
    
    async def create_issue(
        self, 
        issue_data: IssueCreate, 
        user_id: str,
        picture: Optional[UploadFile] = None
    ) -> IssueResponse:
        # Variables for location
        latitude = issue_data.latitude
        longitude = issue_data.longitude

        # Read picture once if provided
        picture_bytes = None
        if picture:
            picture_bytes = await picture.read()

        # If picture is provided and no coordinates given, try to extract from EXIF
        if picture_bytes and (latitude is None or longitude is None):
            gps_coords = extract_gps_from_image(picture_bytes)
            if gps_coords:
                latitude, longitude = gps_coords
            
        # Validate coordinates
        if latitude is None or longitude is None:
            raise HTTPException(status_code=400, detail="Location required")

        if not self.location_service.validate_coordinates(latitude, longitude):
            raise HTTPException(status_code=400, detail="Invalid coordinates")
        
        # Upload picture
        picture_url = None
        if picture_bytes:
            picture_url = await self.storage_service.save_upload_file_bytes(picture_bytes, picture.filename)
        
        points = calculate_points(issue_data.difficulty, issue_data.priority)
        
        # Create issue in Supabase
        # PostGIS WKT format: POINT(lng lat)
        location_wkt = f"POINT({longitude} {latitude})"
        
        issue_dict = {
            "user_id": user_id,
            "title": issue_data.title,
            "description": issue_data.description,
            "location": location_wkt,
            "picture_url": picture_url,
            "priority": issue_data.priority,
            "difficulty": issue_data.difficulty,
            "status": "open",
            "points_assigned": points,
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat()
        }
        
        response = self.supabase.table("issues").insert(issue_dict).execute()
        
        # Handle dict response
        if isinstance(response, dict):
            data = response.get("data", [])
        else:
            data = response.data if hasattr(response, 'data') else []
            
        if not data:
            raise HTTPException(status_code=500, detail="Failed to create issue")
            
        return self._format_issue_response(data[0])
    
    async def get_all_issues(
        self, 
        status: Optional[str] = None,
        limit: int = 100,
        skip: int = 0
    ) -> List[IssueResponse]:
        query = self.supabase.table("issues").select("*")
        if status:
            query = query.eq("status", status)
            
        response = query.order("created_at", desc=True).range(skip, skip + limit - 1).execute()
        
        # Handle dict response
        if isinstance(response, dict):
            data = response.get("data", [])
        else:
            data = response.data if hasattr(response, 'data') else []
            
        return [self._format_issue_response(issue) for issue in data]
    
    async def get_issue_by_id(self, issue_id: str) -> IssueResponse:
        response = self.supabase.table("issues").select("*").eq("id", issue_id).execute()
        
        # Handle dict response
        if isinstance(response, dict):
            data = response.get("data", [])
        else:
            data = response.data if hasattr(response, 'data') else []
            
        if not data:
            raise HTTPException(status_code=404, detail="Issue not found")
        return self._format_issue_response(data[0])
    
    async def update_issue(self, issue_id: str, update_data: IssueUpdate, user_id: str) -> IssueResponse:
        # Check ownership
        existing = await self.get_issue_by_id(issue_id)
        if existing.user_id != user_id:
            raise HTTPException(status_code=403, detail="Not authorized")
        
        update_dict = update_data.model_dump(exclude_unset=True)
        update_dict["updated_at"] = datetime.now().isoformat()
        
        response = self.supabase.table("issues").update(update_dict).eq("id", issue_id).execute()
        
        # Handle dict response
        if isinstance(response, dict):
            data = response.get("data", [])
        else:
            data = response.data if hasattr(response, 'data') else []
            
        return self._format_issue_response(data[0])
    
    async def resolve_issue(
        self, 
        issue_id: str, 
        user_id: str,
        resolution_picture: Optional[UploadFile] = None
    ) -> IssueResponse:
        issue = await self.get_issue_by_id(issue_id)
        
        if issue.status == "resolved":
            raise HTTPException(status_code=400, detail="Issue already resolved")
            
        if not resolution_picture:
            raise HTTPException(status_code=400, detail="Resolution picture required")
            
        picture_bytes = await resolution_picture.read()
        resolution_gps = extract_gps_from_image(picture_bytes)
        
        if not resolution_gps:
            raise HTTPException(status_code=400, detail="No GPS in resolution picture")
            
        res_lat, res_lng = resolution_gps
        
        # Calculate distance
        distance = self.calculate_distance(issue.latitude, issue.longitude, res_lat, res_lng)
        
        if distance > self.MAX_VERIFICATION_DISTANCE:
            raise HTTPException(status_code=400, detail=f"Too far away: {distance:.0f}m")
            
        # Upload picture
        res_url = await self.storage_service.save_upload_file_bytes(
            picture_bytes, resolution_picture.filename, folder="resolutions"
        )
        
        # Update issue
        update_data = {
            "status": "resolved",
            "resolved_by": user_id,
            "resolved_at": datetime.now().isoformat(),
            "resolution_picture_url": res_url,
            "resolution_location": f"POINT({res_lng} {res_lat})",
            "verification_distance_meters": round(distance, 2),
            "updated_at": datetime.now().isoformat()
        }
        
        self.supabase.table("issues").update(update_data).eq("id", issue_id).execute()
        
        # Award points (RPC call or direct update if RLS allows)
        # Assuming we can update profiles directly for now
        # Ideally this should be a database function/trigger
        user_res = self.supabase.table("profiles").select("points, tasks_completed, areas_cleaned").eq("id", user_id).execute()
        
        # Handle dict response
        if isinstance(user_res, dict):
            user_data = user_res.get("data", [])
        else:
            user_data = user_res.data if hasattr(user_res, 'data') else []
            
        if user_data:
            user = user_data[0]
            new_points = (user.get("points") or 0) + issue.points_assigned
            self.supabase.table("profiles").update({
                "points": new_points,
                "tasks_completed": (user.get("tasks_completed") or 0) + 1,
                "areas_cleaned": (user.get("areas_cleaned") or 0) + 1
            }).eq("id", user_id).execute()
            
        return await self.get_issue_by_id(issue_id)

    async def add_comment(self, issue_id: str, comment_data: CommentCreate, user_id: str) -> IssueResponse:
        comment_dict = {
            "issue_id": issue_id,
            "user_id": user_id,
            "content": comment_data.comment,
            "created_at": datetime.now().isoformat()
        }
        self.supabase.table("comments").insert(comment_dict).execute()
        return await self.get_issue_by_id(issue_id)

    async def get_comments(self, issue_id: str):
        # Join with profiles to get user info
        response = self.supabase.table("comments").select("*, profiles(username, avatar)").eq("issue_id", issue_id).execute()
        
        # Handle dict response
        if isinstance(response, dict):
            data = response.get("data", [])
        else:
            data = response.data if hasattr(response, 'data') else []
        
        formatted = []
        for c in data:
            profile = c.get("profiles") or {}
            formatted.append({
                "_id": c["id"],
                "user": {
                    "id": c["user_id"],
                    "username": profile.get("username"),
                    "avatar": profile.get("avatar")
                },
                "content": c["content"],
                "created_at": c["created_at"]
            })
        return formatted

    def _format_issue_response(self, issue: dict) -> IssueResponse:
        # Parse location (WKT or GeoJSON)
        # Supabase returns GeoJSON object for geography columns usually
        lat, lng = 0.0, 0.0
        if issue.get("location"):
            # If it's a dict (GeoJSON)
            if isinstance(issue["location"], dict) and "coordinates" in issue["location"]:
                lng, lat = issue["location"]["coordinates"]
            # If it's WKT string (unlikely with supabase-py but possible)
            elif isinstance(issue["location"], str) and "POINT" in issue["location"]:
                parts = issue["location"].replace("POINT(", "").replace(")", "").split()
                lng, lat = float(parts[0]), float(parts[1])
        
        # Fetch comments if needed, or return empty list (IssueResponse expects comments)
        # For list view, we might not want to fetch all comments.
        # For detail view, we usually do.
        # For now, return empty list to avoid N+1 queries in list view.
        # Detail view can fetch comments separately or we can join.
        
        return IssueResponse(
            id=str(issue["id"]),
            user_id=str(issue["user_id"]),
            title=issue["title"],
            description=issue["description"],
            latitude=lat,
            longitude=lng,
            picture_url=issue.get("picture_url"),
            priority=issue["priority"],
            difficulty=issue["difficulty"],
            status=issue["status"],
            points_assigned=issue["points_assigned"],
            reward_listing=None, # Not in new schema yet
            comments=[], # Fetched separately
            resolved_by=str(issue["resolved_by"]) if issue.get("resolved_by") else None,
            resolved_at=issue.get("resolved_at"),
            resolution_picture_url=issue.get("resolution_picture_url"),
            resolution_latitude=None, # Extract if needed
            resolution_longitude=None,
            verification_distance_meters=issue.get("verification_distance_meters"),
            created_at=datetime.fromisoformat(issue["created_at"].replace('Z', '+00:00')) if isinstance(issue["created_at"], str) else issue["created_at"],
            updated_at=datetime.fromisoformat(issue["updated_at"].replace('Z', '+00:00')) if isinstance(issue["updated_at"], str) else issue["updated_at"]
        )