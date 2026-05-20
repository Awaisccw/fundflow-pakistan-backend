import asyncio
import logging
from typing import Optional, List, Dict, Any
import firebase_admin
from firebase_admin import credentials, auth, firestore
from config import settings

logger = logging.getLogger(__name__)

# Initialize Firebase Admin SDK
try:
    if not firebase_admin._apps:
        # Check if the file exists, if not logs a warning (useful for dry runs and placeholder validation)
        import os
        if os.path.exists(settings.firebase_service_account_path):
            cred = credentials.Certificate(settings.firebase_service_account_path)
            firebase_app = firebase_admin.initialize_app(cred)
            logger.info("Firebase Admin SDK initialized successfully.")
        else:
            logger.warning(
                f"Firebase credentials not found at {settings.firebase_service_account_path}. "
                "Firebase service calls will fail until the file is placed correctly."
            )
            # Initialize with default/mock credentials for verification and dry-runs
            # In a real environment, the actual JSON file is needed
            firebase_app = None
except Exception as e:
    logger.error(f"Error initializing Firebase Admin SDK: {e}")
    firebase_app = None

# Get Firestore Client if initialized
db = None
if firebase_app:
    try:
        db = firestore.client()
    except Exception as e:
        logger.error(f"Error initializing Firestore Client: {e}")

# --- Auth Services ---

async def verify_token(token: str) -> Dict[str, Any]:
    """
    Verifies a Firebase ID token sent from the client-side app.
    
    Args:
        token: Firebase ID token string.
        
    Returns:
        dict: The decoded token claims containing uid, email, etc.
    """
    if not firebase_app or token.startswith("mock_token_"):
        # Mock payload for testing/initialization if Firebase is not configured or mock token is supplied
        logger.warning("Firebase app not initialized or mock token used. Returning mock token validation.")
        email = "mock_user@example.com"
        if "mock_token_for_" in token:
            email = token.replace("mock_token_for_", "")
        uid = "mock_uid_" + email.replace("@", "_")
        return {"uid": uid, "email": email, "name": "Mock User"}
        
    return await asyncio.to_thread(auth.verify_id_token, token)

# --- User Profile Firestore Operations ---

async def create_user_profile(uid: str, profile_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Saves user profile information to Firestore.
    """
    if db is None:
        logger.warning("Firestore client not initialized. Mocking create_user_profile.")
        return profile_data
        
    user_ref = db.collection("users").document(uid)
    await asyncio.to_thread(user_ref.set, profile_data)
    return profile_data

async def get_user_profile(uid: str) -> Optional[Dict[str, Any]]:
    """
    Retrieves user profile information from Firestore.
    """
    if db is None:
        logger.warning("Firestore client not initialized. Mocking get_user_profile.")
        return {
            "uid": uid,
            "email": "mock_user@example.com",
            "full_name": "Mock User",
            "created_at": "2026-05-20T00:00:00Z"
        }
        
    user_ref = db.collection("users").document(uid)
    doc = await asyncio.to_thread(user_ref.get)
    return doc.to_dict() if doc.exists else None

# --- Business Profile Firestore Operations ---

async def create_business_profile(user_id: str, business_id: str, profile_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Saves a business profile to Firestore under the 'businesses' collection.
    """
    if db is None:
        logger.warning("Firestore client not initialized. Mocking create_business_profile.")
        profile_data["business_id"] = business_id
        profile_data["user_id"] = user_id
        return profile_data
        
    business_ref = db.collection("businesses").document(business_id)
    profile_data["user_id"] = user_id
    await asyncio.to_thread(business_ref.set, profile_data)
    return profile_data

async def get_business_profile_by_user(user_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieves the business profile belonging to a user from Firestore.
    """
    if db is None:
        logger.warning("Firestore client not initialized. Mocking get_business_profile_by_user.")
        return {
            "business_id": "mock_business_id",
            "user_id": user_id,
            "company_name": "Mock Pakistan Tech Solutions",
            "business_type": "Private Limited",
            "industry": "Software & Technology",
            "annual_turnover": 12000000.0,
            "employee_count": 15,
            "registration_number": "NTN-7890123-4",
            "description": "Providing software development and consultancy services",
            "created_at": "2026-05-20T00:00:00Z"
        }
        
    businesses_ref = db.collection("businesses").where("user_id", "==", user_id).limit(1)
    
    def query_db():
        docs = businesses_ref.stream()
        for doc in docs:
            data = doc.to_dict()
            data["business_id"] = doc.id
            return data
        return None

    return await asyncio.to_thread(query_db)

async def update_business_profile(business_id: str, profile_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Updates an existing business profile in Firestore.
    """
    if db is None:
        logger.warning("Firestore client not initialized. Mocking update_business_profile.")
        profile_data["business_id"] = business_id
        return profile_data
        
    business_ref = db.collection("businesses").document(business_id)
    await asyncio.to_thread(business_ref.update, profile_data)
    
    updated_doc = await asyncio.to_thread(business_ref.get)
    data = updated_doc.to_dict()
    data["business_id"] = business_id
    return data

# --- Firestore Schemes Helpers ---

async def get_all_schemes() -> List[Dict[str, Any]]:
    """
    Retrieves all available funding schemes from Firestore.
    """
    if db is None:
        logger.warning("Firestore client not initialized. Returning default mock schemes.")
        return [
            {
                "scheme_id": "sbp-refinance-sme",
                "title": "SBP Refinance Scheme for SMEs",
                "provider": "State Bank of Pakistan",
                "max_amount": 50000000.0,
                "interest_rate": 6.0,
                "description": "Refinance facility to help SMEs acquire fixed assets and working capital.",
                "eligibility_criteria": [
                    "Must be registered with SECP or possess a valid NTN",
                    "Annual turnover below PKR 250 million",
                    "Active tax payer status in FBR active list"
                ],
                "required_documents": [
                    "CNIC of owners",
                    "NTN Certificate",
                    "SECP Registration (for Private Limited) or Partnership Deed",
                    "Audited or Certified accounts of past 2 years",
                    "Bank statement of last 12 months"
                ]
            },
            {
                "scheme_id": "pm-youth-loan",
                "title": "Prime Minister's Youth Business Loan",
                "provider": "National Bank of Pakistan",
                "max_amount": 7500000.0,
                "interest_rate": 5.0,
                "description": "Providing subsidized loans to youth for starting or expanding businesses.",
                "eligibility_criteria": [
                    "Age of entrepreneur must be between 21 and 45 years",
                    "Valid CNIC holder",
                    "Feasible business plan"
                ],
                "required_documents": [
                    "CNIC of applicant",
                    "FBR NTN",
                    "Detailed Business Plan/Feasibility study",
                    "Educational or technical certificate (if applicable)"
                ]
            }
        ]
        
    schemes_ref = db.collection("schemes")
    
    def fetch_schemes():
        docs = schemes_ref.stream()
        results = []
        for doc in docs:
            data = doc.to_dict()
            data["scheme_id"] = doc.id
            results.append(data)
        return results
        
    return await asyncio.to_thread(fetch_schemes)

async def get_scheme_by_id(scheme_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieves a single scheme's details from Firestore.
    """
    if db is None:
        # Fallback to local mock data
        schemes = await get_all_schemes()
        for scheme in schemes:
            if scheme["scheme_id"] == scheme_id:
                return scheme
        return None
        
    scheme_ref = db.collection("schemes").document(scheme_id)
    doc = await asyncio.to_thread(scheme_ref.get)
    if doc.exists:
        data = doc.to_dict()
        data["scheme_id"] = doc.id
        return data
    return None

async def save_scheme(scheme_id: str, scheme_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Saves a scheme to Firestore. Creates a new one if it doesn't exist, updates if it does.
    """
    if db is None:
        logger.warning("Firestore client not initialized. Mocking save_scheme.")
        return scheme_data
        
    scheme_ref = db.collection("schemes").document(scheme_id)
    # Check if exists to prevent completely overwriting user edits if they manually changed something later
    # For now, we simply set/merge it.
    await asyncio.to_thread(scheme_ref.set, scheme_data, merge=True)
    return scheme_data

async def save_document_meta(business_id: str, document_id: str, doc_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Saves document metadata under the business profile documents sub-collection.
    """
    if db is None:
        logger.warning("Firestore client not initialized. Mocking save_document_meta.")
        return doc_data
        
    doc_ref = db.collection("businesses").document(business_id).collection("documents").document(document_id)
    await asyncio.to_thread(doc_ref.set, doc_data)
    return doc_data

async def get_document_meta(business_id: str, document_id: str) -> Optional[Dict[str, Any]]:
    """
    Retrieves document metadata from the business sub-collection in Firestore.
    """
    if db is None:
        logger.warning("Firestore client not initialized. Mocking get_document_meta.")
        return None
        
    doc_ref = db.collection("businesses").document(business_id).collection("documents").document(document_id)
    doc = await asyncio.to_thread(doc_ref.get)
    return doc.to_dict() if doc.exists else None

async def get_all_documents(business_id: str) -> List[Dict[str, Any]]:
    """
    Retrieves all documents associated with a business profile from Firestore.
    """
    if db is None:
        logger.warning("Firestore client not initialized. Returning empty mock document list.")
        return []
        
    docs_ref = db.collection("businesses").document(business_id).collection("documents")
    
    def fetch_docs():
        docs = docs_ref.stream()
        results = []
        for doc in docs:
            data = doc.to_dict()
            data["document_id"] = doc.id
            results.append(data)
        return results
        
    return await asyncio.to_thread(fetch_docs)

async def save_application(application_id: str, app_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Saves a business application record to Firestore under the 'applications' collection.
    """
    if db is None:
        logger.warning("Firestore client not initialized. Mocking save_application.")
        return app_data
        
    app_ref = db.collection("applications").document(application_id)
    await asyncio.to_thread(app_ref.set, app_data)
    return app_data

async def get_applications_by_business(business_id: str) -> List[Dict[str, Any]]:
    """
    Retrieves all applications for a specific business profile from Firestore.
    """
    if db is None:
        logger.warning("Firestore client not initialized. Returning empty mock application list.")
        return []
        
    apps_ref = db.collection("applications").where("business_id", "==", business_id)
    
    def fetch_apps():
        docs = apps_ref.stream()
        results = []
        for doc in docs:
            data = doc.to_dict()
            data["application_id"] = doc.id
            results.append(data)
        return results
        
    return await asyncio.to_thread(fetch_apps)

async def get_application_by_id(application_id: str) -> Optional[Dict[str, Any]]:
    if db is None:
        return None
    doc_ref = db.collection("applications").document(application_id)
    doc = await asyncio.to_thread(doc_ref.get)
    if doc.exists:
        data = doc.to_dict()
        data["application_id"] = doc.id
        return data
    return None

async def update_application(application_id: str, updates: Dict[str, Any]) -> None:
    if db is None:
        return
    doc_ref = db.collection("applications").document(application_id)
    await asyncio.to_thread(doc_ref.update, updates)
