import io
import uuid
import cloudinary
import cloudinary.uploader
from fastapi import UploadFile, HTTPException, status
from app.config import settings
from app.utils.image_processing import validate_image, compress_image
from typing import Optional
import logging

logger = logging.getLogger(__name__)

cloudinary.config(
    cloud_name=settings.cloudinary_cloud_name,
    api_key=settings.cloudinary_api_key,
    api_secret=settings.cloudinary_api_secret,
    secure=True
)

class StorageService:
    
    async def save_upload_file(
        self,
        upload_file: UploadFile,
        folder: Optional[str] = None
    ) -> str:
        """Save uploaded file to Cloudinary and return URL"""
        
        # Validate file extension
        file_ext = upload_file.filename.split('.')[-1].lower()
        if file_ext not in settings.allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"File type not allowed. Allowed: {settings.allowed_extensions}"
            )
        
        # Read file
        file_bytes = await upload_file.read()

        return await self.save_upload_file_bytes(
            file_bytes,
            upload_file.filename,
            folder=folder
        )
    
    @staticmethod
    async def save_upload_file_bytes(
        file_bytes: bytes,
        filename: str,
        folder: Optional[str] = None
    ) -> str:
        """Save file bytes to Cloudinary and return URL"""
        
        try:
            # Validate file extension
            file_ext = filename.split('.')[-1].lower()
            if file_ext not in settings.allowed_extensions:
                raise HTTPException(
                    status_code=400,
                    detail=f"File type not allowed. Allowed: {settings.allowed_extensions}"
                )
            
            # Validate file size
            if len(file_bytes) > settings.max_file_size:
                raise HTTPException(
                    status_code=400,
                    detail=f"File too large. Max size: {settings.max_file_size} bytes"
                )
            
            # Validate image
            if not validate_image(file_bytes):
                raise HTTPException(status_code=400, detail="Invalid image file")
            
            # Compress image
            compressed_bytes = compress_image(file_bytes)
            
            # Generate unique public_id
            unique_id = f"{uuid.uuid4()}"
            
            # Determine folder
            upload_folder = folder if folder else settings.cloudinary_folder
            
            # Upload to Cloudinary
            upload_result = cloudinary.uploader.upload(
                io.BytesIO(compressed_bytes),
                folder=upload_folder,
                public_id=unique_id,
                resource_type="image",
                format="jpg",
                transformation=[
                    {'width': 1920, 'height': 1080, 'crop': 'limit'},
                    {'quality': 'auto:good'}
                ]
            )
            
            logger.info(f"✅ File uploaded to Cloudinary: {upload_result['secure_url']}")
            return upload_result['secure_url']
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Upload error: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail=f"Failed to upload image: {str(e)}"
            )
    
    @staticmethod
    def delete_file(file_url: str):
        """Delete file from Cloudinary"""
        try:
            if 'cloudinary.com' in file_url:
                parts = file_url.split('/')
                public_id_with_ext = parts[-1]
                public_id = public_id_with_ext.rsplit('.', 1)[0]
                full_public_id = f"{settings.cloudinary_folder}/{public_id}"
                cloudinary.uploader.destroy(full_public_id, resource_type="image")
                logger.info(f"✅ File deleted from Cloudinary: {full_public_id}")
        except Exception as e:
            logger.error(f"Delete error: {str(e)}")
            pass

    async def upload_avatar(self, file: UploadFile) -> str:
        """Upload avatar to Cloudinary"""
        try:
            result = cloudinary.uploader.upload(
                file.file,
                folder="tankas_avatars",
                resource_type="auto",
                allowed_formats=["jpg", "jpeg", "png", "gif"],
                max_bytes=5242880,
                transformation=[
                    {"width": 500, "height": 500, "crop": "fill"},
                    {"quality": "auto"}
                ]
            )
            logger.info(f"✅ Avatar uploaded: {result['secure_url']}")
            return result["secure_url"]
        except Exception as e:
            logger.error(f"Avatar upload error: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File upload failed: {str(e)}"
            )