from fastapi import APIRouter, Depends, HTTPException, status
from app.schemas.auth import (
    SignupRequest, SignupResponse, 
    LoginRequest, LoginResponse,
    SignupPhoneRequest, SignupPhoneResponse,
    VerifyOTPRequest, VerifyOTPResponse
)
from app.services.auth_service import AuthService

router = APIRouter()

@router.post("/signup", response_model=SignupResponse, status_code=201)
async def signup(
    signup_data: SignupRequest
):
    """
    Sign up a new user with email/username
    
    **Request:**
    - username: Unique username
    - email: Valid email address
    - phone_number: Optional phone number
    - password: Strong password (min 6 characters)
    - display_name: Optional display name
    
    **Response:**
    - user: Complete user profile
    - access_token: JWT token for authenticated requests
    - message: Success message
    """
    auth_service = AuthService()
    return await auth_service.signup(signup_data)

@router.post("/signup-phone", response_model=SignupPhoneResponse)
async def signup_phone(
    data: SignupPhoneRequest
):
    """
    Sign up with phone number - sends OTP via SMS
    
    **Request:**
    - phone_number: Phone in format +233201234567 or 0201234567
    
    **Response:**
    - phone_number: Confirmed phone number
    - message: Confirmation message
    - expires_in: OTP expiry time in seconds (600 = 10 minutes)
    """
    auth_service = AuthService()
    return await auth_service.signup_phone(data)

@router.post("/verify-otp", response_model=VerifyOTPResponse, status_code=201)
async def verify_otp(
    data: VerifyOTPRequest
):
    """
    Verify OTP and complete phone signup
    
    **Request:**
    - phone_number: Phone number used for signup
    - otp_code: 6-digit code sent via SMS
    
    **Response:**
    - user: Complete user profile
    - access_token: JWT token for authenticated requests
    - message: Success message
    """
    auth_service = AuthService()
    return await auth_service.verify_otp(data)

@router.post("/login", response_model=LoginResponse)
async def login(
    login_data: LoginRequest
):
    """
    Login with username and password
    
    **Request:**
    - username: Your username
    - password: Your password
    
    **Response:**
    - user: Complete user profile
    - access_token: JWT token valid for 30 minutes
    - message: Success message
    """
    auth_service = AuthService()
    return await auth_service.login(login_data)