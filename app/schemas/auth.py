from pydantic import BaseModel, EmailStr
from typing import Optional
from uuid import UUID
from datetime import datetime

# ==================== REQUEST SCHEMAS ====================

class SignupRequest(BaseModel):
    username: str
    email: Optional[EmailStr] = None
    phone_number: Optional[str] = None
    password: str
    display_name: Optional[str] = None

class SignupPhoneRequest(BaseModel):
    phone_number: str  # e.g., "+233201234567" or "0201234567"

class VerifyOTPRequest(BaseModel):
    phone_number: str
    otp_code: str

class LoginRequest(BaseModel):
    username: str
    password: str

# ==================== RESPONSE SCHEMAS ====================

class UserResponse(BaseModel):
    """User information returned after auth"""
    id: UUID
    username: str
    email: Optional[str]
    phone_number: Optional[str]
    display_name: Optional[str]
    avatar: Optional[str]
    points: int
    badge_tier: str
    tasks_completed: int
    tasks_reported: int
    created_at: datetime

    class Config:
        from_attributes = True

class SignupResponse(BaseModel):
    """Complete response after signup"""
    user: UserResponse
    access_token: str
    token_type: str = "bearer"
    message: str = "Account created successfully"

class LoginResponse(BaseModel):
    """Complete response after login"""
    user: UserResponse
    access_token: str
    token_type: str = "bearer"
    message: str = "Login successful"

class SignupPhoneResponse(BaseModel):
    """Response after phone signup (OTP sent)"""
    phone_number: str
    message: str = "OTP sent to your phone"
    expires_in: int = 600  # 10 minutes

class VerifyOTPResponse(BaseModel):
    """Response after OTP verification"""
    user: UserResponse
    access_token: str
    token_type: str = "bearer"
    message: str = "Phone verified successfully"

class Token(BaseModel):
    """Generic token response"""
    access_token: str
    token_type: str = "bearer"