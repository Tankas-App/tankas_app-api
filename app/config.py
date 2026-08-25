import os
from pathlib import Path
from dotenv import load_dotenv
from supabase import create_client
import httpx
print(f"DEBUG: httpx version: {httpx.__version__}")
print(f"DEBUG: httpx file: {httpx.__file__}")

# Load .env file
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

class Settings:
    """Simple settings class"""
    
    # Database
    database_url: str = os.getenv("DATABASE_URL", "")
    
    # Supabase
    supabase_url: str = os.getenv("SUPABASE_URL", "")
    supabase_key: str = os.getenv("SUPABASE_KEY", "")
    supabase_service_role_key: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    
    # JWT
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "default-secret-key")
    algorithm: str = os.getenv("ALGORITHM", "HS256")
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    
    # Cloudinary
    cloudinary_cloud_name: str = os.getenv("CLOUDINARY_CLOUD_NAME", "")
    cloudinary_api_key: str = os.getenv("CLOUDINARY_API_KEY", "")
    cloudinary_api_secret: str = os.getenv("CLOUDINARY_API_SECRET", "")
    cloudinary_folder: str = os.getenv("CLOUDINARY_FOLDER", "tankas_app")
    
    # File Upload
    max_file_size: int = int(os.getenv("MAX_FILE_SIZE", "5242880"))
    allowed_extensions: list = ["jpg", "jpeg", "png", "webp"]
    
    # CORS
    allowed_origins: list = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:8080",
        "http://127.0.0.1:8080",
        "http://127.0.0.1:5500"
    ]

settings = Settings()

# Initialize Supabase client
supabase = create_client(settings.supabase_url, settings.supabase_service_role_key)

print("=" * 50)
print("✅ CONFIG LOADED")
print("=" * 50)
print(f"DATABASE_URL: {'✅ Found' if settings.database_url else '❌ NOT FOUND'}")
print(f"SUPABASE_URL: {'✅ Found' if settings.supabase_url else '❌ NOT FOUND'}")
print(f"JWT_SECRET_KEY: {'✅ Found' if settings.jwt_secret_key else '❌ NOT FOUND'}")
print("=" * 50)