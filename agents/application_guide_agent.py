import logging
import asyncio
import google.generativeai as genai
from config import settings
from services.storage_service import upload_bytes

logger = logging.getLogger(__name__)

# Configure Google Gemini SDK
try:
    if settings.gemini_api_key and settings.gemini_api_key != "YOUR_GEMINI_API_KEY_HERE":
        genai.configure(api_key=settings.gemini_api_key)
        logger.info("Gemini SDK configured for ApplicationGuideAgent.")
    else:
        logger.warning("Gemini API key is not configured. AI capabilities will be limited.")
except Exception as e:
    logger.error(f"Error configuring Gemini SDK: {e}")

class ApplicationGuideAgent:
    def __init__(self):
        try:
            self.model = genai.GenerativeModel("gemini-2.5-flash")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini model in ApplicationGuideAgent: {e}")
            self.model = None

    async def generate_guide(self, business_profile: dict, scheme_details: dict, compliance_report: dict) -> dict:
        """
        Generates a step-by-step application guide custom-tailored for the user's business
        applying for a specific scheme in Pakistan, taking compliance gaps into account.
        
        Args:
            business_profile: The structured business profile dict.
            scheme_details: Details of the scheme in Firestore.
            compliance_report: Output dict from the ComplianceGapAgent.
            
        Returns:
            dict: Contains guide text and a secure URL if uploaded to Cloudinary.
        """
        guide_content = ""
        
        if not self.model or settings.gemini_api_key == "YOUR_GEMINI_API_KEY_HERE":
            logger.warning("Gemini model not initialized. Using guide templates.")
            guide_content = f"""
            # APPLICATION GUIDE FOR {scheme_details.get('title', 'Scheme')}
            Prepared for: {business_profile.get('company_name', 'Your Company')}
            
            ## STEP 1: Address Compliance Gaps
            You have some missing items that must be resolved first:
            {', '.join(compliance_report.get('missing_documents', [])) or 'No missing documents!'}
            
            ## STEP 2: Gather Required Documentation
            Make sure you have:
            {', '.join(scheme_details.get('required_documents', []))}
            
            ## STEP 3: Submission Process
            1. Visit the nearest {scheme_details.get('provider')} branch.
            2. Request the SME/Commercial lending desk.
            3. Submit the completed application form along with the documents.
            """
        else:
            prompt = f"""
            You are a leading SME loan facilitation expert in Pakistan.
            Create a highly detailed, step-by-step application guide for:
            
            Business Profile:
            {business_profile}
            
            Scheme Information:
            {scheme_details}
            
            Compliance Report (Gaps & Missing Items):
            {compliance_report}
            
            Construct a comprehensive guide covering:
            1. Immediate pre-requisites (fixing the gaps).
            2. Exact list of documents to prepare and how to verify them (FBR, SECP, etc.).
            3. The physical or online step-by-step submission workflow in Pakistan.
            4. Timeline expectations and tips for approval.
            
            Format nicely using Markdown.
            """
            try:
                def _generate():
                    response = self.model.generate_content(prompt)
                    return response.text

                guide_content = await asyncio.to_thread(_generate)
                logger.info("Gemini generated application guide successfully.")
            except Exception as e:
                logger.error(f"Gemini API execution error in ApplicationGuideAgent: {e}")
                raise

        # Upload guide to Cloudinary for persistence and sharing
        file_bytes = guide_content.encode("utf-8")
        filename = f"guide_{scheme_details.get('scheme_id', 'scheme')}.md"
        
        try:
            upload_result = await upload_bytes(file_bytes, filename=filename, folder="fundflow_guides")
            logger.info("Application guide uploaded to Cloudinary successfully.")
            return {
                "guide_text": guide_content,
                "url": upload_result.get("secure_url"),
                "public_id": upload_result.get("public_id"),
                "created_at": upload_result.get("created_at")
            }
        except Exception as e:
            logger.error(f"Failed to upload application guide to Cloudinary: {e}")
            # Fallback to returning just the guide text
            return {
                "guide_text": guide_content,
                "url": None,
                "notes": "Failed to upload guide to storage. Returning text representation."
            }
        
