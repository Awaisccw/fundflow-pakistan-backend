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
        logger.info("Gemini SDK configured for DocumentGenerationAgent.")
    else:
        logger.warning("Gemini API key is not configured. AI capabilities will be limited.")
except Exception as e:
    logger.error(f"Error configuring Gemini SDK: {e}")

class DocumentGenerationAgent:
    def __init__(self):
        try:
            self.model = genai.GenerativeModel("gemini-2.5-flash")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini model in DocumentGenerationAgent: {e}")
            self.model = None

    async def generate_document(self, document_type: str, business_profile: dict, additional_context: str = None) -> dict:
        """
        Generates drafted business documentation (e.g. Business Plan, cover letter) 
        customized for Pakistani lenders, and automatically uploads the output to Cloudinary.
        
        Args:
            document_type: The type of document to generate (e.g. "Business Plan", "Cover Letter").
            business_profile: Dictionary of the business profile.
            additional_context: Any optional additional prompt instructions.
            
        Returns:
            dict: Cloudinary upload result containing URL and file details.
        """
        document_content = ""
        
        if not self.model or settings.gemini_api_key == "YOUR_GEMINI_API_KEY_HERE":
            logger.warning("Gemini model not initialized. Using draft templates.")
            # Fallback document generation mock text
            document_content = f"""
            =========================================
            GENERATED DOCUMENT: {document_type.upper()}
            =========================================
            For: {business_profile.get('company_name', 'Unknown Company')}
            Type: {business_profile.get('business_type')}
            Industry: {business_profile.get('industry')}
            
            This is a mock draft of the requested {document_type} to serve as a placeholder.
            Please configure the Gemini API key in your .env file to enable professional AI generation.
            
            Additional Details:
            - Annual Turnover: PKR {business_profile.get('annual_turnover')}
            - Employees: {business_profile.get('employee_count')}
            - Context: {additional_context or 'None'}
            =========================================
            """
        else:
            prompt = f"""
            You are a professional business writer helping a small business in Pakistan secure funding.
            Generate a detailed, professional '{document_type}' in clean text format.
            
            Business Details:
            {business_profile}
            
            Additional Context / Specific Requirements:
            {additional_context or 'None'}
            
            Ensure the style is formal and tailored for Pakistani commercial banks or public funding entities.
            """
            try:
                def _generate():
                    response = self.model.generate_content(prompt)
                    return response.text

                document_content = await asyncio.to_thread(_generate)
                logger.info(f"Gemini generated {document_type} successfully.")
            except Exception as e:
                logger.error(f"Gemini API execution error in DocumentGenerationAgent: {e}")
                raise

        # Convert text to bytes
        file_bytes = document_content.encode("utf-8")
        filename = f"{document_type.lower().replace(' ', '_')}_draft.txt"
        
        # Upload the draft directly to Cloudinary
        try:
            upload_result = await upload_bytes(file_bytes, filename=filename, folder="fundflow_generated")
            logger.info("Generated document uploaded to Cloudinary successfully.")
            return {
                "document_type": document_type,
                "url": upload_result.get("secure_url"),
                "public_id": upload_result.get("public_id"),
                "format": upload_result.get("format"),
                "bytes": upload_result.get("bytes"),
                "created_at": upload_result.get("created_at")
            }
        except Exception as e:
            logger.error(f"Failed to upload generated document to Cloudinary: {e}")
            raise
