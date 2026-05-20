# FundFlow Pakistan 🇵🇰

**FundFlow Pakistan** is an AI-powered financial matchmaking and application assistance platform designed specifically for Small and Medium Enterprises (SMEs) in Pakistan. The platform leverages advanced Generative AI to bridge the gap between local businesses and national financing schemes (such as the PM Youth Business Loan and Kamyab Jawan Program).

## 🏗️ Overall Architecture

The solution follows a modern, decoupled client-server architecture:

- **Frontend (Mobile App)**: Built with **Flutter (Dart)** to provide a natively compiled, cross-platform mobile experience. It handles the UI/UX, user authentication (via Firebase), state management (Provider), and graceful error handling.
- **Backend (API Server)**: Built with **Python (FastAPI)**. The backend orchestrates all complex AI reasoning, data validation, and third-party integrations. It exposes RESTful endpoints consumed by the Flutter application.
- **Database & Storage**: **Firebase Firestore** is used for NoSQL document storage (users, business profiles, applications), while **Cloudinary** logic is integrated for secure document and PDF storage.

---

## 🤖 AI Agents Developed

The core intelligence of FundFlow is powered by **Google Gemini 2.5 Flash**, orchestrated through a multi-agent backend architecture. Each agent serves a specific, specialized purpose:

1. **Business Profiler Agent (`business_profiler_agent.py`)**
   - **Role**: Parses raw, unstructured user inputs (e.g., "I run a small bakery in Lahore earning 10 Lakhs") and converts them into a highly structured, standardized JSON Business Profile (turnover, industry, registration status).
   
2. **Scheme Discovery Agent (`scheme_discovery_agent.py`)**
   - **Role**: Acts as a financial advisor. It takes the structured Business Profile and evaluates it against all available national schemes. It returns an `eligibility_match` score (0-100%) and a localized reasoning paragraph explaining *why* the business qualifies.

3. **Compliance Gap Agent (`compliance_gap_agent.py`)**
   - **Role**: Compares the user's uploaded documents (CNIC, NTN, Bank Statements) against the strict requirements of a selected financing scheme to identify missing or invalid paperwork.

4. **Application Guide Agent (`application_guide_agent.py`)**
   - **Role**: Compiles the findings from the Compliance Gap Agent to generate a custom, step-by-step PDF instruction manual guiding the user on how to fulfill the remaining requirements and apply successfully.

5. **Document Generation Agent (`document_generation_agent.py`)**
   - **Role**: Automatically drafts required but missing documentation (e.g., a formal 1-page Business Plan) based on the user's initial business description, saving hours of manual paperwork.

---

## 🔌 Integrations & APIs (Real vs. Mock)

To ensure high reliability—especially critical for academic presentations (FYP)—the system is designed with a hybrid approach to API integration.

### Real APIs Used
- **Google Gemini API**: Powers all 5 intelligent agents mentioned above.
- **Firebase Authentication**: Handles secure user sign-ups and logins natively on the mobile client.
- **Firebase Firestore**: Real-time database for persisting user profiles and tracking application statuses.
- **FastAPI Core**: The real REST API routing traffic between the mobile app and the AI models.

### Robust Mock Data Fallback System
During heavy testing or live presentations, third-party APIs can sometimes fail due to rate limits (e.g., Gemini HTTP 429 Quota Exceeded errors) or network drops. 

To guarantee **100% uptime**, a sophisticated fallback layer was implemented directly into the Flutter service layer (`business_service.dart`, `scheme_service.dart`, `document_service.dart`). 

- **How it works**: Every network call is wrapped in a `try-catch` block. If the FastAPI backend returns a 500 error or times out, the app instantly catches it, displays a smooth UI notification (`"Backend issue detected. Using mock data..."`), and serves highly realistic mock data (e.g., perfectly formatted Kamyab Jawan scheme matches).
- **Benefit**: The UI flow (from profile creation to PDF guide generation) never crashes, ensuring seamless demonstrations.

---

## 🚀 User Journey / Flow

1. **Onboarding**: User logs in securely via Firebase.
2. **Profile Setup**: User provides a casual description of their business. The AI Agent structures it.
3. **AI Discovery**: The app queries the backend, and the Discovery Agent calculates match scores against local schemes.
4. **Application Tracking**: The user selects a scheme and clicks "Start Application". 
5. **Guidance**: The backend generates a custom instruction guide (PDF) and the user manages their required files in the Secure Document Locker.
6. **Redirection**: Once ready, the user clicks "Open Official Website" to finalize the application on the government/bank portal.
