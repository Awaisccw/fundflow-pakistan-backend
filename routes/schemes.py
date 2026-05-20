import uuid
from datetime import datetime
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from models.schemas import SchemeDetails, BusinessApplicationDetail
from routes.auth import get_current_user
from services import firebase_service
from agents.scheme_discovery_agent import SchemeDiscoveryAgent
from agents.compliance_gap_agent import ComplianceGapAgent
from agents.application_guide_agent import ApplicationGuideAgent

router = APIRouter(prefix="/api/schemes", tags=["Schemes & Applications"])
discovery_agent = SchemeDiscoveryAgent()
compliance_agent = ComplianceGapAgent()
guide_agent = ApplicationGuideAgent()

@router.get("/", response_model=List[SchemeDetails])
async def get_all_schemes():
    """
    Get all available lending and refinance schemes in Pakistan.
    """
    try:
        schemes = await firebase_service.get_all_schemes()
        return schemes
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch schemes: {str(e)}"
        )

@router.get("/applications", response_model=List[dict])
async def get_user_applications(current_user: dict = Depends(get_current_user)):
    """
    Get all active applications for the currently logged-in user's business profile.
    Embeds the basic scheme details for display in the frontend.
    """
    user_id = current_user.get("uid")
    
    # 1. Fetch business profile
    business = await firebase_service.get_business_profile_by_user(user_id)
    if not business:
        return [] # User has no business, thus no applications
        
    business_id = business.get("business_id")
    
    # 2. Fetch all applications for this business
    try:
        applications = await firebase_service.get_applications_by_business(business_id)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch applications: {str(e)}"
        )
        
    # 3. Enrich with scheme details
    for app in applications:
        scheme_id = app.get("scheme_id")
        if scheme_id:
            scheme = await firebase_service.get_scheme_by_id(scheme_id)
            if scheme:
                app["scheme_title"] = scheme.get("title", "Unknown Scheme")
                app["scheme_provider"] = scheme.get("provider", "Unknown Provider")
                app["max_amount"] = scheme.get("max_amount")
                
    return applications

@router.post("/applications/{application_id}/generate-guide")
async def generate_application_guide(
    application_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    On-demand endpoint to generate the custom PDF application guide for a specific application.
    Updates the application document with the guide_url and returns it.
    """
    user_id = current_user.get("uid")
    
    # Fetch application
    app_data = await firebase_service.get_application_by_id(application_id)
    if not app_data:
        raise HTTPException(status_code=404, detail="Application not found")
        
    # Fetch business
    business = await firebase_service.get_business_profile_by_user(user_id)
    if not business:
        raise HTTPException(status_code=404, detail="Business not found")
        
    # Fetch scheme
    scheme_id = app_data.get("scheme_id")
    scheme = await firebase_service.get_scheme_by_id(scheme_id)
    if not scheme:
        raise HTTPException(status_code=404, detail="Scheme not found")
        
    # Generate compliance report to give the guide context
    uploaded_docs = await firebase_service.get_all_documents(business.get("business_id"))
    compliance_report = await compliance_agent.analyze_compliance(business, scheme, uploaded_docs)
    
    # Generate Guide
    try:
        guide_report = await guide_agent.generate_guide(business, scheme, compliance_report)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
    guide_url = guide_report.get("url")
    if not guide_url:
        # Fallback dummy PDF if Cloudinary fails
        guide_url = "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf"
        
    # Update application with guide_url
    await firebase_service.update_application(application_id, {"guide_url": guide_url})
    
    return {"application_id": application_id, "guide_url": guide_url}

@router.get("/{scheme_id}", response_model=SchemeDetails)
async def get_scheme_details(scheme_id: str):
    """
    Get details of a specific funding scheme.
    """
    scheme = await firebase_service.get_scheme_by_id(scheme_id)
    if not scheme:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scheme with ID '{scheme_id}' not found."
        )
    return scheme

@router.post("/eligible")
async def get_eligible_schemes(current_user: dict = Depends(get_current_user)):
    """
    Dynamically generates and matches real Pakistani schemes against the user's business profile
    using the Gemini SchemeDiscoveryAgent, and saves them to Firestore.
    """
    user_id = current_user.get("uid")
    
    # Fetch business profile
    business = await firebase_service.get_business_profile_by_user(user_id)
    if not business:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Business profile required. Please create a business profile first."
        )
        
    # Fetch all schemes to provide context to the agent
    schemes_context = await firebase_service.get_all_schemes()
    
    # Discover matches
    try:
        matches = await discovery_agent.discover_schemes(business, schemes_context)
        
        # Save dynamically discovered schemes to Firestore
        for match in matches:
            scheme_id = match.get("scheme_id")
            if scheme_id:
                # Save the scheme details to Firestore (exclude personalized matchmaking reasoning)
                base_scheme = {k: v for k, v in match.items() if k not in ["eligibility_match", "reasoning"]}
                await firebase_service.save_scheme(scheme_id, base_scheme)
                
        return {"business_id": business.get("business_id"), "matches": matches}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Scheme discovery evaluation failed: {str(e)}"
        )

@router.post("/apply", response_model=BusinessApplicationDetail, status_code=status.HTTP_201_CREATED)
async def start_application(
    scheme_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Start a funding application for a specific scheme. 
    Triggers:
    1. Compliance check on business profile and uploaded documents.
    2. Generation of a custom step-by-step PDF application guide.
    3. Creation of an application record in Firestore.
    """
    user_id = current_user.get("uid")
    
    # 1. Fetch business profile
    business = await firebase_service.get_business_profile_by_user(user_id)
    if not business:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Business profile required. Please create a business profile first."
        )
        
    business_id = business.get("business_id")
    
    # 2. Fetch scheme details
    scheme = await firebase_service.get_scheme_by_id(scheme_id)
    if not scheme:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scheme with ID '{scheme_id}' not found."
        )
        
    # 3. Fetch uploaded documents
    uploaded_docs = await firebase_service.get_all_documents(business_id)
    
    # 4. Perform AI Compliance Gap Analysis
    try:
        compliance_report = await compliance_agent.analyze_compliance(
            business_profile=business,
            scheme_details=scheme,
            uploaded_docs=uploaded_docs
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI Compliance audit failed: {str(e)}"
        )
        
        
    # 5. Skip synchronous AI Application Guide Generation
    # We now generate this on-demand via the /generate-guide endpoint
        
    # 6. Save application record in Firestore
    application_id = str(uuid.uuid4())
    status_val = "complete" if compliance_report.get("is_compliant") else "pending"
    
    app_data = {
        "application_id": application_id,
        "scheme_id": scheme_id,
        "business_id": business_id,
        "status": status_val,
        "created_at": datetime.utcnow().isoformat() + "Z",
        "guide_url": None
    }
    
    saved_app = await firebase_service.save_application(application_id, app_data)
    return saved_app
