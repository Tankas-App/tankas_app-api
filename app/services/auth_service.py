from datetime import datetime, timedelta
from fastapi import HTTPException, status
from app.config import settings, supabase
from app.schemas.auth import SignupRequest, SignupPhoneRequest, VerifyOTPRequest, LoginRequest
import logging

logger = logging.getLogger(__name__)

class AuthService:
    def __init__(self):
        self.supabase = supabase
    
    async def signup(self, signup_data: SignupRequest) -> dict:
        """Email/username signup using Supabase Auth"""
        try:
            # 1. Sign up with Supabase Auth
            auth_response = self.supabase.auth.sign_up({
                "email": signup_data.email,
                "password": signup_data.password,
                "options": {
                    "data": {
                        "username": signup_data.username,
                        "display_name": signup_data.display_name or signup_data.username
                    }
                }
            })
            
            if not auth_response.user:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Signup failed"
                )
                
            user = auth_response.user
            
            # 2. Return success (Profile creation should be handled by trigger or manually if needed)
            # Since we don't have a confirmed trigger, we will check/upsert the profile
            # However, standard practice with Supabase is to use a Trigger.
            # For now, we'll try to insert a profile record if it doesn't exist, to be safe.
            
            # Try to populate profile manually just in case trigger is missing
            try:
                self.supabase.table("profiles").upsert({
                    "id": user.id,
                    "username": signup_data.username,
                    "display_name": signup_data.display_name or signup_data.username,
                    "email": signup_data.email, # Storing email in profile for convenience, though strictly valid in auth.users
                    "updated_at": datetime.now().isoformat()
                }).execute()
            except Exception as e:
                logger.warning(f"Failed to auto-create profile, possibly handled by trigger: {e}")

            return {
                "user": {
                    "id": user.id,
                    "username": signup_data.username,
                    "email": user.email,
                    "display_name": signup_data.display_name or signup_data.username,
                    "created_at": user.created_at
                },
                "access_token": auth_response.session.access_token if auth_response.session else None,
                "token_type": "bearer",
                "message": "Account created successfully. Please check your email for verification link."
            }
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Signup error: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )

    async def signup_phone(self, signup_data: SignupPhoneRequest) -> dict:
        """Phone signup - use Supabase Auth"""
        try:
            # Use Supabase Auth to send OTP
            # Note: For phone signup, we often treat it as a sign-in with OTP request
            response = self.supabase.auth.sign_in_with_otp({
                "phone": signup_data.phone_number,
            })
            
            print(f"✅ Supabase sent OTP to {signup_data.phone_number}")
            
            return {
                "phone_number": signup_data.phone_number,
                "message": "OTP sent to your phone",
                "expires_in": 600
            }
        except Exception as e:
            print(f"❌ Supabase OTP error: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to send OTP: {str(e)}"
            )
    
    async def verify_otp(self, verify_data: VerifyOTPRequest) -> dict:
        """Verify OTP with Supabase"""
        try:
            # Verify with Supabase Auth
            response = self.supabase.auth.verify_otp({
                "phone": verify_data.phone_number,
                "token": verify_data.otp_code,
                "type": "sms"
            })
            
            user = response.user
            session = response.session
            
            if not user or not session:
                 raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Verification failed"
                )

            # Check/Create profile if needed
            try:
                # Check if profile exists
                profile_res = self.supabase.table("profiles").select("id").eq("id", user.id).execute()
                if not profile_res.data:
                    # Create default profile for phone user
                    self.supabase.table("profiles").insert({
                        "id": user.id,
                        "username": verify_data.phone_number, # Default username to phone
                        "display_name": "User",
                        "phone_number": verify_data.phone_number,
                        "phone_verified": True
                    }).execute()
            except Exception as e:
                 logger.warning(f"Profile check/create failed: {e}")
            
            return {
                "user": {
                    "id": user.id,
                    "phone_number": user.phone,
                    "created_at": user.created_at
                },
                "access_token": session.access_token,
                "token_type": "bearer",
                "message": "Phone verified successfully"
            }
        except Exception as e:
            print(f"❌ OTP verification failed: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid OTP or verification failed"
            )
    
    async def login(self, login_data: LoginRequest) -> dict:
        """Email/username login using Supabase Auth"""
        try:
            # Supabase login typically uses email, but we might want to support username.
            # Supabase Auth default is email/password.
            # If username is provided, we might need to resolve it to email first if Supabase doesn't support username login directly
            # OR we assume the "username" field in LoginRequest might contain an email.
            
            # Simple assumption: Input is email. If it's not email, this might fail unless we lookup email by username first.
            # Let's check `user_service` - it doesn't have `get_email_by_username`.
            # Since we are migrating, let's assume login uses Email for now as standard Supabase practice, 
            # OR try to sign in.
            
            response = self.supabase.auth.sign_in_with_password({
                "email": login_data.username, # Assuming username field holds email
                "password": login_data.password
            })
            
            user = response.user
            session = response.session
            
            if not user or not session:
                raise HTTPException(status_code=401, detail="Login failed")

            return {
                "user": {
                    "id": user.id,
                    "email": user.email,
                    # We could fetch profile data here if we needed to return full profile
                },
                "access_token": session.access_token,
                "token_type": "bearer",
                "message": "Login successful"
            }
        except Exception as e:
            logger.error(f"Login error: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password"
            )
