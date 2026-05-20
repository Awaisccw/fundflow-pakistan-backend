import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
    
    # Firebase
    firebase_service_account_path: str = Field(default="firebase-service-account.json")
    
    # Cloudinary
    cloudinary_cloud_name: str = Field(default="dffm1k7uz")
    cloudinary_api_key: str = Field(default="6579257236946869")
    cloudinary_api_secret: str = Field(default="bIbCvzI8MCOqw7FZ7kUJMdvF1gk")
    
    # Gemini
    gemini_api_key: str = Field(default="YOUR_GEMINI_API_KEY_HERE")
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

# Instantiate settings
settings = Settings()
