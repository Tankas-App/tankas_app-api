from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer
from app.config import supabase
from app.models.user import User
from datetime import datetime

security = HTTPBearer()

async def get_current_user(
    credentials = Depends(security)
) -> User:
    """
    Get current authenticated user from Supabase JWT token
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        token = credentials.credentials
        
        # Verify token with Supabase
        user_response = supabase.auth.get_user(token)
        
        if not user_response.user:
            raise credentials_exception
            
        auth_user = user_response.user
        
        # Fetch user profile using user ID
        # We use the service role client (imported as supabase) or just reuse the client.
        # Ideally we should use the authenticated user's context, but for reading profile (which might be public or protected),
        # querying the profiles table is better.
        
        # To make it secure, we should probably rely on RLS, but here we are in python backend.
        # We can just fetch the profile by ID.
        
        profile_res = supabase.table("profiles").select("*").eq("id", auth_user.id).execute()
        
        if not profile_res.data:
            # If no profile exists (shouldn't happen for valid users if we handle creation well), 
            # we might return a basic user object from auth data
            return User(
                id=auth_user.id,
                username=auth_user.user_metadata.get("username", auth_user.email), # Fallback
                email=auth_user.email,
                created_at=datetime.fromisoformat(auth_user.created_at) if auth_user.created_at else None
            )
            
        profile = profile_res.data[0]
        
        return User(
            id=profile["id"],
            username=profile["username"],
            email=auth_user.email, # Email comes from auth user
            display_name=profile.get("display_name"),
            avatar=profile.get("avatar"),
            points=profile.get("points", 0),
            tasks_completed=profile.get("tasks_completed", 0),
            tasks_reported=profile.get("tasks_reported", 0),
            badge_tier="bronze", # Default or fetch if in schema (schema has points but migration sql has it too)
            created_at=profile.get("created_at")
        )
            
    except Exception as e:
        print(f"Auth error: {e}")
        raise credentials_exception