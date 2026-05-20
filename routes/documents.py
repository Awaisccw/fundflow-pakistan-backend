import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from models.schemas import DocumentDetail, DocumentGenerationRequest
from routes.auth import get_current_user
from services import firebase_service, storage_service
from agents.document_identifier_agent import DocumentIdentifierAgent
from agents.document_generation_agent import DocumentGenerationAgent

router = APIRouter(prefix="/api/documents", tags=["Document Management"])
identifier_agent = DocumentIdentifierAgent()
generation_agent = DocumentGenerationAgent()

@router.post("/upload", response_model=DocumentDetail, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """
    Upload a document (e.g. CNIC, NTN, Bank Statement) to Cloudinary.
    The document is then processed by Gemini to automatically identify its type,
    and metadata is stored in Firestore.
    """
    user_id = current_user.get("uid")
    
    # Retrieve the user's business profile
    business = await firebase_service.get_business_profile_by_user(user_id)
    if not business:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Business profile required. Please create a business profile before uploading files."
        )
        
    business_id = business.get("business_id")
    
    # 1. Upload file to Cloudinary
    try:
        upload_result = await storage_service.upload_file(file)
        secure_url = upload_result.get("secure_url")
        public_id = upload_result.get("public_id")
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Cloudinary upload failed: {str(e)}"
        )
        
    # 2. Run Gemini Document Identifier to classify document
    try:
        classification = await identifier_agent.identify_document(file.filename, secure_url)
        identified_type = classification.get("identified_type")
        status_val = "identified" if classification.get("is_recognized") else "uploaded"
    except Exception as e:
        # Graceful fallback: mark as uploaded, identify later
        identified_type = "Other/Unknown Document"
        status_val = "uploaded"
        
    # 3. Create document record and save metadata in Firestore
    document_id = str(uuid.uuid4())
    doc_data = {
        "document_id": document_id,
        "name": file.filename,
        "url": secure_url,
        "file_type": file.content_type or "application/octet-stream",
        "uploaded_at": datetime.utcnow().isoformat() + "Z",
        "status": status_val,
        "document_type": identified_type
    }
    
    saved_doc = await firebase_service.save_document_meta(business_id, document_id, doc_data)
    return saved_doc

@router.post("/generate", response_model=DocumentDetail, status_code=status.HTTP_201_CREATED)
async def generate_document(
    gen_request: DocumentGenerationRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    AI-Powered Document Generation. Uses Gemini to draft business documents (like a Business Plan),
    automatically uploads the draft to Cloudinary, and saves its metadata in Firestore.
    """
    user_id = current_user.get("uid")
    
    # Retrieve user's business profile
    business = await firebase_service.get_business_profile_by_user(user_id)
    if not business:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Business profile required. Please create a business profile before generating documents."
        )
        
    business_id = business.get("business_id")
    
    # Generate and upload using Gemini Document Generation Agent
    try:
        gen_result = await generation_agent.generate_document(
            document_type=gen_request.document_type,
            business_profile=business,
            additional_context=gen_request.additional_context
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document generation failed: {str(e)}"
        )
        
    # Save generated document metadata in Firestore
    document_id = str(uuid.uuid4())
    doc_data = {
        "document_id": document_id,
        "name": f"{gen_request.document_type.replace(' ', '_').lower()}_draft.txt",
        "url": gen_result.get("url"),
        "file_type": "text/plain",
        "uploaded_at": datetime.utcnow().isoformat() + "Z",
        "status": "generated",
        "document_type": gen_request.document_type
    }
    
    saved_doc = await firebase_service.save_document_meta(business_id, document_id, doc_data)
    return saved_doc

@router.get("/{document_id}/download")
async def get_document_download_url(
    document_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Retrieves a secure download URL for a specific document from Cloudinary.
    """
    user_id = current_user.get("uid")
    
    # Retrieve business
    business = await firebase_service.get_business_profile_by_user(user_id)
    if not business:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Business profile required."
        )
        
    business_id = business.get("business_id")
    
    # Find the document metadata in Firestore
    doc_meta = await firebase_service.get_document_meta(business_id, document_id)
    if not doc_meta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found."
        )
        
    # Extract public ID from Cloudinary URL to generate secure URL
    # Format of URL: https://res.cloudinary.com/<cloud_name>/image/upload/v<version>/<folder>/<public_id>
    # We can fetch directly from storage_service or simply return the secure_url stored in DB.
    # To demonstrate get_download_url dynamic capability:
    try:
        url_parts = doc_meta.get("url", "").split("/")
        # Find index after 'upload/'
        if "upload" in url_parts:
            upload_idx = url_parts.index("upload")
            # public_id includes folders and filename without extension, e.g. folder/filename
            # E.g. url_parts = [..., 'upload', 'v12345678', 'fundflow_documents', 'filename.pdf']
            # We want 'fundflow_documents/filename'
            public_id_parts = url_parts[upload_idx + 2:]
            public_id = "/".join(public_id_parts).split(".")[0]
            
            secure_url = await storage_service.get_download_url(public_id)
            return {"download_url": secure_url}
    except Exception:
        pass
        
    # Fallback to the saved secure URL
    return {"download_url": doc_meta.get("url")}
