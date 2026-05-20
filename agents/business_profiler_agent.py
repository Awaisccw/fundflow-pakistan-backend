import logging
import asyncio
import json
import re
import google.generativeai as genai
from config import settings

logger = logging.getLogger(__name__)

# Configure Google Gemini SDK
try:
    if settings.gemini_api_key and settings.gemini_api_key != "YOUR_GEMINI_API_KEY_HERE":
        genai.configure(api_key=settings.gemini_api_key)
        logger.info("Gemini SDK configured for BusinessProfilerAgent.")
    else:
        logger.warning("Gemini API key is not configured. AI capabilities will be limited.")
except Exception as e:
    logger.error(f"Error configuring Gemini SDK: {e}")

class BusinessProfilerAgent:
    def __init__(self):
        # Initializing the model. Using 'gemini-2.5-flash' for robust compliance and accuracy.
        try:
            self.model = genai.GenerativeModel("gemini-2.5-flash")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini model in BusinessProfilerAgent: {e}")
            self.model = None

    async def parse_from_description(self, description: str) -> dict:
        """
        Uses Gemini to parse a raw, unstructured business description (voice or text transcript)
        into a structured business profile template.
        """
        fallback_data = {
            "company_name": "",
            "business_type": "",
            "industry": "",
            "annual_turnover": -1.0,
            "employee_count": -1,
            "registration_number": None,
            "description": description
        }

        if not self.model or settings.gemini_api_key == "YOUR_GEMINI_API_KEY_HERE":
            logger.warning("Gemini API key missing or SDK uninitialized. Using description parse fallback.")
            return fallback_data

        prompt = f"""
        You are an expert SME business analyst in Pakistan. 
        The user describes their business with the following text or voice transcript:
        "{description}"

        Analyze the description and extract the following fields. If a field is not explicitly mentioned or cannot be accurately determined, set it to null (do NOT make up dummy defaults):
        1. company_name: (Name of the business if mentioned, e.g. "Ali Textile". If no name is mentioned, set to null)
        2. business_type: (Legal structure: Sole Proprietorship, Partnership, Private Limited, or Public Limited. If not mentioned, set to null)
        3. industry: (Primary sector, e.g., Textile Manufacturing, E-commerce, Agriculture, Retail, Food & Beverage. If not mentioned, set to null)
        4. annual_turnover: (Estimated or stated annual revenue in PKR as a number. If not mentioned or not clear, set to null)
        5. employee_count: (Stated number of workers/employees as an integer. If not mentioned, set to null)
        6. registration_number: (Registration NTN or SECP ID if mentioned, otherwise null)
        7. description: (A clean, polished, professional business pitch summarizing what they do)

        Return ONLY a valid JSON object matching these keys. Do not include markdown wraps (like ```json).
        """

        try:
            def _generate():
                response = self.model.generate_content(prompt)
                return response.text

            response_text = await asyncio.to_thread(_generate)
            match = re.search(r"\{.*\}", response_text, re.DOTALL)
            if match:
                data = json.loads(match.group(0))
                return {
                    "company_name": data.get("company_name") or "",
                    "business_type": data.get("business_type") or "",
                    "industry": data.get("industry") or "",
                    "annual_turnover": float(data.get("annual_turnover")) if data.get("annual_turnover") is not None else -1.0,
                    "employee_count": int(data.get("employee_count")) if data.get("employee_count") is not None else -1,
                    "registration_number": data.get("registration_number"),
                    "description": data.get("description") or description
                }
            return fallback_data
        except Exception as e:
            logger.error(f"Error parsing description using Gemini: {e}")
            return fallback_data

    async def profile_business(self, raw_input: dict) -> dict:
        """
        Uses Gemini to refine and format an existing structured business profile.
        """
        fallback_data = {
            "company_name": raw_input.get("company_name", "Unknown Company"),
            "business_type": raw_input.get("business_type", "Sole Proprietorship"),
            "industry": raw_input.get("industry", "General Business"),
            "annual_turnover": float(raw_input.get("annual_turnover", 0.0)),
            "employee_count": int(raw_input.get("employee_count", 1)),
            "registration_number": raw_input.get("registration_number"),
            "description": raw_input.get("description", "No description provided.")
        }

        if not self.model or settings.gemini_api_key == "YOUR_GEMINI_API_KEY_HERE":
            return fallback_data

        prompt = f"""
        You are an expert SME financial analyst in Pakistan. 
        Refine the following structured business profile details into a professional format.
        
        Business Info:
        {raw_input}
        
        Provide the output in JSON format with fields:
        company_name, business_type, industry, annual_turnover, employee_count, registration_number, description.
        """

        try:
            def _generate():
                response = self.model.generate_content(prompt)
                return response.text

            response_text = await asyncio.to_thread(_generate)
            match = re.search(r"\{.*\}", response_text, re.DOTALL)
            if match:
                data = json.loads(match.group(0))
                return {
                    "company_name": data.get("company_name", fallback_data["company_name"]),
                    "business_type": data.get("business_type", fallback_data["business_type"]),
                    "industry": data.get("industry", fallback_data["industry"]),
                    "annual_turnover": float(data.get("annual_turnover", fallback_data["annual_turnover"])),
                    "employee_count": int(data.get("employee_count", fallback_data["employee_count"])),
                    "registration_number": data.get("registration_number", fallback_data["registration_number"]),
                    "description": data.get("description", fallback_data["description"])
                }
            return fallback_data
        except Exception as e:
            logger.error(f"Gemini API execution error: {e}")
            return fallback_data
