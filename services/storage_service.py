import asyncio
import logging
from typing import Dict, Any
from fastapi import UploadFile
import cloudinary
import cloudinary.uploader
import cloudinary.utils
from config import settings

logger = logging.getLogger(__name__)

# Initialize Cloudinary Configuration
try:
    cloudinary.config(
        cloud_name=settings.cloudinary_cloud_name,
        api_key=settings.cloudinary_api_key,
        api_secret=settings.cloudinary_api_secret,
        secure=True
    )
    logger.info("Cloudinary configuration initialized successfully.")
except Exception as e:
    logger.error(f"Error configuring Cloudinary: {e}")

async def upload_file(file: UploadFile, folder: str = "fundflow_documents") -> Dict[str, Any]:
    """
    Uploads a FastAPI UploadFile to Cloudinary asynchronously.
    
    Args:
        file: FastAPI UploadFile object.
        folder: Cloudinary directory folder name.
        
    Returns:
        dict: The result metadata returned from Cloudinary.
    """
    # Read file content from SpooledTemporaryFile (blocking I/O, so FastAPI provides async read)
    content = await file.read()
    
    # Reset file cursor just in case the file needs to be read again
    await file.seek(0)
    
    def _upload() -> Dict[str, Any]:
        return cloudinary.uploader.upload(
            content,
            public_id=file.filename.split('.')[0] if file.filename else None,
            folder=folder,
            resource_type="auto"
        )
    
    # Run the blocking upload function in a worker thread
    return await asyncio.to_thread(_upload)

async def upload_bytes(file_bytes: bytes, filename: str, folder: str = "fundflow_generated") -> Dict[str, Any]:
    """
    Uploads raw bytes (e.g., generated business plans or guides) to Cloudinary asynchronously.
    
    Args:
        file_bytes: Raw file content in bytes.
        filename: Name of the file (e.g. 'business_plan.txt').
        folder: Cloudinary directory folder name.
        
    Returns:
        dict: The result metadata returned from Cloudinary.
    """
    def _upload() -> Dict[str, Any]:
        return cloudinary.uploader.upload(
            file_bytes,
            public_id=filename.split('.')[0] if filename else None,
            folder=folder,
            resource_type="auto"
        )
        
    return await asyncio.to_thread(_upload)

async def get_download_url(public_id: str) -> str:
    """
    Generates a secure download URL for a given public ID.
    
    Args:
        public_id: The public ID of the uploaded asset in Cloudinary.
        
    Returns:
        str: Secure URL to access the document.
    """
    url, _ = cloudinary.utils.cloudinary_url(
        public_id,
        secure=True
    )
    return url
