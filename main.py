from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from config import settings
from routes import auth, business, documents, schemes

app = FastAPI(
    title="FundFlow Pakistan API",
    description="Backend API for FundFlow Pakistan - SME loan matching, document generation, and AI-powered lending facilitation.",
    version="1.0.0"
)

# Configure CORS for mobile clients
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict to mobile app schemes or domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Route Modules
app.include_router(auth.router)
app.include_router(business.router)
app.include_router(documents.router)
app.include_router(schemes.router)

@app.get("/", tags=["Health"])
async def health_check():
    """
    Service health check endpoint.
    """
    import os
    firebase_found = os.path.exists(settings.firebase_service_account_path)
    gemini_key_configured = settings.gemini_api_key != "YOUR_GEMINI_API_KEY_HERE"
    
    return {
        "status": "healthy",
        "application": "FundFlow Pakistan API",
        "version": "1.0.0",
        "checks": {
            "firebase_credentials_present": firebase_found,
            "gemini_api_key_configured": gemini_key_configured
        }
    }

if __name__ == "__main__":
    import uvicorn
    # Start the server (useful if run directly)
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=True
    )
