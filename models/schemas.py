from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
from datetime import datetime

# --- Authentication Schemas ---

class UserRegistration(BaseModel):
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., min_length=6, description="User's password (min 6 characters)")
    full_name: str = Field(..., description="User's full name")

class UserLogin(BaseModel):
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., description="User's password")

class Token(BaseModel):
    access_token: str = Field(..., description="Firebase custom token or ID token")
    token_type: str = Field(default="Bearer", description="Token type")
    uid: str = Field(..., description="Firebase unique User ID")

class UserProfile(BaseModel):
    uid: str = Field(..., description="Firebase unique User ID")
    email: EmailStr = Field(..., description="User's email address")
    full_name: str = Field(..., description="User's full name")
    created_at: str = Field(..., description="Timestamp when profile was created")

# --- Business Profile Schemas ---

class BusinessProfileInput(BaseModel):
    company_name: str = Field(..., description="Registered or trading name of the company")
    business_type: str = Field(..., description="Sole Proprietorship, Partnership, Private Limited, etc.")
    industry: str = Field(..., description="E-commerce, Agriculture, Tech, Manufacturing, etc.")
    annual_turnover: float = Field(..., description="Annual revenue in PKR")
    employee_count: int = Field(..., description="Number of employees")
    registration_number: Optional[str] = Field(None, description="SECP or NTN registration number if available")
    description: Optional[str] = Field(None, description="Brief description of the business operations")

class BusinessProfileOutput(BusinessProfileInput):
    business_id: str = Field(..., description="Unique ID of the business profile in Firestore")
    user_id: str = Field(..., description="Owner's Firebase user ID")
    created_at: str = Field(..., description="Timestamp of profile creation")
    updated_at: Optional[str] = Field(None, description="Timestamp of last update")

# --- Document Storage Schemas ---

class DocumentDetail(BaseModel):
    document_id: str = Field(..., description="Unique ID of the document")
    name: str = Field(..., description="Original name of the uploaded file")
    url: str = Field(..., description="Secure URL of the document on Cloudinary")
    file_type: str = Field(..., description="MIME type or file extension")
    uploaded_at: str = Field(..., description="Upload timestamp")
    status: str = Field(default="uploaded", description="Status of the document (uploaded, identified, verified)")
    document_type: Optional[str] = Field(None, description="Identified type (e.g. CNIC, SECP, NTN, Bank Statement)")

# --- Schemes & Application Schemas ---

class SchemeDetails(BaseModel):
    scheme_id: str = Field(..., description="Unique ID of the scheme in Firestore")
    title: str = Field(..., description="Name of the scheme")
    provider: str = Field(..., description="Provider institution (e.g., SBP, Bank Al-Habib, PM Youth)")
    max_amount: float = Field(..., description="Maximum loan/funding amount in PKR")
    interest_rate: Optional[float] = Field(None, description="Annual markup rate, percentage")
    description: str = Field(..., description="Detailed description of the program")
    eligibility_criteria: List[str] = Field(default=[], description="List of criteria for eligibility")
    required_documents: List[str] = Field(default=[], description="List of document types required")

class BusinessApplicationDetail(BaseModel):
    application_id: str = Field(..., description="Unique ID of the application")
    scheme_id: str = Field(..., description="ID of the applied scheme")
    business_id: str = Field(..., description="ID of the business applying")
    status: str = Field(default="pending", description="Status of the application (pending, under_review, complete)")
    created_at: str = Field(..., description="Timestamp of submission")
    guide_url: Optional[str] = Field(None, description="Cloudinary URL for the compiled step-by-step PDF/guide")

class DocumentGenerationRequest(BaseModel):
    document_type: str = Field(..., description="Type of document to generate (e.g. Business Plan, Cover Letter)")
    additional_context: Optional[str] = Field(None, description="Custom guidelines, inputs, or parameters for the generation")
