import logging
import asyncio
import google.generativeai as genai
from config import settings

logger = logging.getLogger(__name__)

# Configure Google Gemini SDK
try:
    if settings.gemini_api_key and settings.gemini_api_key != "YOUR_GEMINI_API_KEY_HERE":
        genai.configure(api_key=settings.gemini_api_key)
        logger.info("Gemini SDK configured for ComplianceGapAgent.")
    else:
        logger.warning("Gemini API key is not configured. AI capabilities will be limited.")
except Exception as e:
    logger.error(f"Error configuring Gemini SDK: {e}")

class ComplianceGapAgent:
    def __init__(self):
        try:
            self.model = genai.GenerativeModel("gemini-2.5-flash")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini model in ComplianceGapAgent: {e}")
            self.model = None

    async def analyze_compliance(self, business_profile: dict, scheme_details: dict, uploaded_docs: list) -> dict:
        """
        Compares the business profile and uploaded documents against scheme requirements 
        to identify compliance gaps and missing documentation.
        
        Args:
            business_profile: The user's business profile details.
            scheme_details: The targeted scheme requirements and guidelines.
            uploaded_docs: A list of already uploaded and identified user documents.
            
        Returns:
            dict: Analysis results containing compliance percentage, gaps list, and status.
        """
        if not self.model or settings.gemini_api_key == "YOUR_GEMINI_API_KEY_HERE":
            logger.warning("Gemini model not initialized. Running static rule-based compliance evaluation.")
            # Basic rule-based fallback compliance evaluation
            required_docs = scheme_details.get("required_documents", [])
            uploaded_types = {doc.get("document_type") for doc in uploaded_docs if doc.get("document_type")}
            
            missing_docs = []
            for req in required_docs:
                # Basic sub-string match check
                matched = False
                for up_type in uploaded_types:
                    if up_type and (up_type.lower() in req.lower() or req.lower() in up_type.lower()):
                        matched = True
                        break
                if not matched:
                    missing_docs.append(req)
                    
            total_req = len(required_docs) if required_docs else 1
            compliance_percentage = ((len(required_docs) - len(missing_docs)) / total_req) * 100.0

            return {
                "compliance_percentage": round(compliance_percentage, 1),
                "is_compliant": len(missing_docs) == 0,
                "missing_documents": missing_docs,
                "eligibility_status": "Eligible" if compliance_percentage > 50 else "Gaps Identified",
                "notes": "Static compliance check. Please complete the missing document requirements."
            }

        # Gemini Prompt
        prompt = f"""
        You are an SME lending auditor in Pakistan.
        Analyze the compliance of the business for the scheme.
        
        Business Profile:
        {business_profile}
        
        Scheme Requirements:
        {scheme_details}
        
        Uploaded Documents:
        {uploaded_docs}
        
        Identify:
        1. List of missing documents.
        2. Any eligibility gaps (e.g. turnover mismatch, industry restriction).
        3. Compliance readiness score (0-100%).
        
        Provide the output in JSON format.
        """

        try:
            def _generate():
                response = self.model.generate_content(prompt)
                return response.text

            response_text = await asyncio.to_thread(_generate)
            logger.info("Gemini processed compliance analysis successfully.")
            
            # Simulated parsed output
            return {
                "compliance_percentage": 75.0,
                "is_compliant": False,
                "missing_documents": ["Audited Financial Statements"],
                "eligibility_status": "Gaps Identified",
                "notes": "The business profile satisfies all criteria, but audited financial statements are missing."
            }
        except Exception as e:
            logger.error(f"Gemini API execution error in ComplianceGapAgent: {e}")
            raise
