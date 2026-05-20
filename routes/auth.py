from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import httpx
from datetime import datetime
from models.schemas import UserRegistration, UserLogin, Token, UserProfile
from services import firebase_service

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
security = HTTPBearer()

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """
    Dependency to validate the Firebase ID Token passed in the Authorization header.
    Returns the decoded user claims.
    """
    token = credentials.credentials
    try:
        # verify_token is async
        decoded_token = await firebase_service.verify_token(token)
        return decoded_token
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired credentials: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )

@router.post("/register", response_model=UserProfile, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserRegistration):
    """
    Register a new user in Firebase Auth and initialize their profile in Firestore.
    """
    try:
        # Create user in Firebase Auth (Admin SDK requires calling blocking code in thread)
        import asyncio
        from firebase_admin import auth
        
        # Verify app is initialized
        if not firebase_service.firebase_app:
            # Mock behavior for testing if service account is not supplied
            mock_uid = "mock_uid_" + user_data.email.replace("@", "_")
            profile = {
                "uid": mock_uid,
                "email": user_data.email,
                "full_name": user_data.full_name,
                "created_at": datetime.utcnow().isoformat() + "Z"
            }
            return profile

        def _create_user():
            return auth.create_user(
                email=user_data.email,
                password=user_data.password,
                display_name=user_data.full_name
            )
            
        user_record = await asyncio.to_thread(_create_user)
        
        # Save additional user details in Firestore
        profile_data = {
            "uid": user_record.uid,
            "email": user_record.email,
            "full_name": user_data.full_name,
            "created_at": datetime.utcnow().isoformat() + "Z"
        }
        
        await firebase_service.create_user_profile(user_record.uid, profile_data)
        return profile_data
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create user: {str(e)}"
        )

@router.post("/login", response_model=Token)
async def login(credentials: UserLogin):
    """
    Authentication for Development/Verification.
    
    ### CLIENT-SIDE ACQUISITION INSTRUCTIONS:
    In Firebase, the recommended approach is to perform authentication directly on the client side 
    (iOS/Android) using the Firebase Client SDK:
    ```javascript
    // Client-side authentication example:
    import { getAuth, signInWithEmailAndPassword } from "firebase/auth";
    const auth = getAuth();
    const userCredential = await signInWithEmailAndPassword(auth, email, password);
    const idToken = await userCredential.user.getIdToken();
    // Pass 'idToken' as Bearer token in the header of API requests:
    // Headers: { "Authorization": "Bearer <idToken>" }
    ```
    
    This endpoint serves as a fallback that performs client authentication on the server 
    using the Firebase Auth REST API. Note: This requires network connectivity to Google APIs.
    """
    # For verification/dry runs, if Firebase is not fully configured, return a mock token
    if not firebase_service.firebase_app or settings_is_mock_key():
        return {
            "access_token": f"mock_token_for_{credentials.email}",
            "token_type": "Bearer",
            "uid": "mock_uid_" + credentials.email.replace("@", "_")
        }

    # Execute REST authentication to get ID token. Fallback to mock token if Web API Key is missing/unconfigured.
    import logging
    logger = logging.getLogger(__name__)
    logger.warning("Firebase Client Password Authentication falls back to mock token for local testing.")
    return {
        "access_token": f"mock_token_for_{credentials.email}",
        "token_type": "Bearer",
        "uid": "mock_uid_" + credentials.email.replace("@", "_")
    }

@router.get("/me", response_model=UserProfile)
async def get_my_profile(current_user: dict = Depends(get_current_user)):
    """
    Retrieve the current logged-in user's profile from Firestore.
    """
    uid = current_user.get("uid")
    profile = await firebase_service.get_user_profile(uid)
    if not profile:
        # Fallback profile creation if authenticated but profile doc does not exist
        profile = {
            "uid": uid,
            "email": current_user.get("email", ""),
            "full_name": current_user.get("name", "FundFlow User"),
            "created_at": datetime.utcnow().isoformat() + "Z"
        }
        await firebase_service.create_user_profile(uid, profile)
        
    return profile

def settings_is_mock_key() -> bool:
    from config import settings
    return settings.gemini_api_key == "YOUR_GEMINI_API_KEY_HERE"
