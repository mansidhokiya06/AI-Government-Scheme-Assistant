🏛️ AI Government Scheme Assistant
An AI-powered Government Scheme Recommendation and Assistance Platform built using FastAPI, Streamlit, SQLite, and Ollama.

The system helps citizens discover government schemes, check eligibility, receive personalized recommendations, apply for schemes, track applications, and interact with an AI-powered assistant. It also includes a complete administrative dashboard for managing schemes, approvals, notifications, and AI monitoring.

🚀 Features
Citizen Portal
User Registration & Login
Forgot Password Recovery
AI Government Scheme Assistant
Eligibility Checker
Personalized Recommendations
Scheme Explorer
Save Schemes (Wishlist)
Online Application Submission
Application Status Tracking
PDF Receipt Generation
Notifications and Alerts
Chat History
User Profile Management
Admin Portal
Scheme Management (Add / Edit / Delete)
Application Review & Approval Workflow
Analytics Dashboard
User Application Monitoring
Broadcast Notifications
AI Conversation Logs
Administrative Controls

🤖 AI Features
Local AI Inference using Ollama
Qwen 2.5 / Llama Models Support
Retrieval-Augmented Response Generation
Eligibility Analysis
Personalized Scheme Recommendations
Fallback Keyword-Based Recommendation Engine
Offline AI Support

🛠️ Technology Stack
Technology	Purpose
Streamlit	Frontend UI
FastAPI	REST Backend
SQLite	Database
SQLAlchemy	ORM
Ollama	Local LLM Runtime
Python	Core Programming Language

📂 Project Structure
AI-Government-Scheme-Assistant/
│
├── app.py
├── main.py
├── database.py
├── requirements.txt
├── gov_scheme_assistant.db
│
├── documentation/
├── presentation/
├── screenshots/
│
└── README.md
🗄️ Database Design
The system uses SQLite with SQLAlchemy ORM.

Main Tables:

Users
Schemes
Applications
Chat Logs
Notifications
Saved Schemes

🔒 Security Features
PBKDF2-HMAC-SHA256 Password Hashing
Random Salt Generation
Authentication Tokens
Role-Based Access Control (RBAC)
Protected Admin Endpoints
Secure Password Verification

⚙️ Installation
1. Clone Repository
git clone https://github.com/your-username/AI-Government-Scheme-Assistant.git
cd AI-Government-Scheme-Assistant
2. Create Virtual Environment
python -m venv venv
3. Activate Virtual Environment
Windows:

venv\Scripts\activate
Linux/Mac:

source venv/bin/activate

4. Install Dependencies
pip install -r requirements.txt

5. Start FastAPI Backend
uvicorn main:app --reload

6. Start Streamlit Frontend
streamlit run app.py

🌐 Access Application
Frontend:

http://localhost:8501
Backend API:

http://127.0.0.1:8000
Swagger Documentation:

http://127.0.0.1:8000/docs
📸 Application Modules
Landing Page
Authentication System
Citizen Dashboard
AI Assistant
Eligibility Checker
For You Recommendation Page
Scheme Explorer
Saved Schemes
Application Management
Notifications
Admin Dashboard
Analytics
Broadcast System
AI Logs

🎓 Academic Information
Project Title: AI Government Scheme Assistant

Course: Bachelor of Computer Applications (BCA)

Domain: Artificial Intelligence / E-Governance

Academic Purpose: Educational and Research Project

📖 Future Improvements
Government API Integration
Multi-language Support
Voice Assistant
Aadhaar-Based Verification
SMS & Email Notifications
PostgreSQL Migration
Advanced AI Recommendation Engine

📜 Disclaimer
This project is developed for academic and educational purposes. Government scheme information should always be verified through official government portals before making decisions or submitting applications.

