import logging
import asyncio
import google.generativeai as genai
from config import settings

logger = logging.getLogger(__name__)

# Configure Google Gemini SDK
try:
    if settings.gemini_api_key and settings.gemini_api_key != "YOUR_GEMINI_API_KEY_HERE":
        genai.configure(api_key=settings.gemini_api_key)
        logger.info("Gemini SDK configured for SchemeDiscoveryAgent.")
    else:
        logger.warning("Gemini API key is not configured. AI capabilities will be limited.")
except Exception as e:
    logger.error(f"Error configuring Gemini SDK: {e}")

class SchemeDiscoveryAgent:
    def __init__(self):
        try:
            self.model = genai.GenerativeModel("gemini-2.5-flash")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini model in SchemeDiscoveryAgent: {e}")
            self.model = None

    async def discover_schemes(self, business_profile: dict, available_schemes: list) -> list:
        """
        Dynamically finds and generates real financial schemes in Pakistan using Gemini 2.5 Flash.
        """
        if not self.model or settings.gemini_api_key == "YOUR_GEMINI_API_KEY_HERE":
            logger.warning("Gemini model not initialized. Returning empty list.")
            return []

        prompt = f"""
        You are an expert financial consultant specializing in Pakistani corporate/SME funding schemes.
        Analyze this business profile:
        {business_profile}
        
        Using your knowledge of the Pakistani financial sector, identify and generate details for 2 to 4 REAL, currently active (or recently active) funding schemes, loans, or refinance facilities that this business is highly eligible for.
        Examples of real schemes: 'PM Youth Business Loan', 'SBP SME Asaan Finance', 'Kamyab Jawan', 'JS Bank SME Loan', 'Bank Alfalah SME Financing', etc.
        
        For each scheme, provide:
        - scheme_id: A unique URL-friendly slug (e.g., 'sbp-asaan-finance')
        - title: The official name of the scheme
        - provider: The bank, institution, or government body providing it
        - max_amount: The maximum financing amount in PKR (as a float/number)
        - interest_rate: The approximate markup rate (as a float/number)
        - description: A detailed description of the facility and its purpose
        - eligibility_criteria: A list of string criteria
        - required_documents: A list of standard required documents in Pakistan
        - eligibility_match: Match rating (e.g., "Highly Eligible", "Eligible")
        - reasoning: A specific, concise reason why this business fits the scheme based on their profile.
        
        Return the result ONLY as a JSON array of objects. Do not include markdown wraps (like ```json).
        """

        try:
            def _generate():
                response = self.model.generate_content(prompt)
                return response.text

            response_text = await asyncio.to_thread(_generate)
            logger.info("Gemini processed dynamic scheme discovery successfully.")
            
            import json
            import re
            match = re.search(r"\[.*\]", response_text, re.DOTALL)
            if match:
                schemes_data = json.loads(match.group(0))
                return schemes_data
            else:
                logger.error("Could not parse JSON array from Gemini output.")
                return []
                
        except Exception as e:
            logger.error(f"Gemini API execution error in SchemeDiscoveryAgent: {e}")
            raise
