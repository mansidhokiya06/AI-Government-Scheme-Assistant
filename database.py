from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    Index
)
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
from datetime import datetime
import hashlib
import secrets
import os


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./gov_scheme_assistant.db"
)

connect_args = (
    {"check_same_thread": False}
    if DATABASE_URL.startswith("sqlite")
    else {}
)

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False
)

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(20), default="citizen")
    created_at = Column(DateTime, default=datetime.now)
    age = Column(Integer, nullable=True)
    annual_income = Column(Integer, nullable=True)
    category = Column(String(50), default="")
    state = Column(String(100), default="")
    education = Column(String(100), default="")
    employment = Column(String(100), default="")

    applications = relationship("Application", back_populates="user")
    chats = relationship("ChatLog", back_populates="user")


class Scheme(Base):
    __tablename__ = "schemes"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    category = Column(String(100), default="General")
    description = Column(Text, default="")
    benefits = Column(Text, default="")
    eligibility = Column(Text, default="")
    documents = Column(Text, default="")
    application_link = Column(String(500), default="")
    state = Column(String(100), default="All India")
    department = Column(String(200), default="")
    tags = Column(String(500), default="")
    created_at = Column(DateTime, default=datetime.now)


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    scheme_id = Column(Integer, ForeignKey("schemes.id"), nullable=False)

    status = Column(String(50), default="Submitted")
    remarks = Column(Text, default="")

    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(
        DateTime,
        default=datetime.now,
        onupdate=datetime.now
    )

    user = relationship("User", back_populates="applications")
    scheme = relationship("Scheme")

    __table_args__ = (
        Index("ix_applications_status", "status"),
    )


class ChatLog(Base):
    __tablename__ = "chat_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.now)

    user = relationship("User", back_populates="chats")
class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, default="")
    kind = Column(String(50), default="info")
    is_read = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.now)

    user = relationship("User")
class SavedScheme(Base):
    __tablename__ = "saved_schemes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    scheme_id = Column(Integer, ForeignKey("schemes.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.now)

    user = relationship("User")
    scheme = relationship("Scheme")


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        200_000
    ).hex()

    return f"{salt}${hashed}"


def verify_password(password: str, stored_password: str) -> bool:
    try:
        salt, hashed = stored_password.split("$", 1)

        candidate = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt.encode(),
            200_000
        ).hex()

        return secrets.compare_digest(candidate, hashed)
    except Exception:
        return False


def seed_admin(db):
    admin = db.query(User).filter(User.role == "admin").first()

    if not admin:
        admin_user = User(
            username="admin",
            email="admin@example.com",
            hashed_password=hash_password("Admin@123"),
            role="admin"
        )

        db.add(admin_user)


def seed_schemes(db):
    count = db.query(Scheme).count()

    if count > 0:
        return

    schemes = [
        {
            "title": "Farmer Income Support Scheme",
            "category": "Agriculture",
            "description": "Sample scheme to support farmers with direct income assistance and agricultural welfare benefits.",
            "benefits": "Direct income support, subsidy guidance, agricultural advisory support.",
            "eligibility": "Farmers owning or cultivating agricultural land. Valid land records required.",
            "documents": "Land record, Aadhaar or ID proof, bank account details.",
            "application_link": "#",
            "state": "All India",
            "department": "Department of Agriculture",
            "tags": "farmer, agriculture, income, subsidy, land"
        },
        {
            "title": "Universal Health Coverage Scheme",
            "category": "Health",
            "description": "Sample health protection scheme providing cashless treatment and hospitalization support.",
            "benefits": "Cashless treatment, hospitalization coverage, preventive health checkups.",
            "eligibility": "Low and middle income families as per defined income limit.",
            "documents": "ID proof, income certificate, family declaration, ration card if applicable.",
            "application_link": "#",
            "state": "All India",
            "department": "Department of Health",
            "tags": "health, hospital, insurance, treatment, medical"
        },
        {
            "title": "Affordable Housing Assistance Scheme",
            "category": "Housing",
            "description": "Sample scheme to support construction or upgrade of affordable houses for eligible families.",
            "benefits": "Financial assistance for house construction or repair.",
            "eligibility": "Families without permanent housing or living in kutcha houses.",
            "documents": "Address proof, income certificate, land ownership or residence proof.",
            "application_link": "#",
            "state": "All India",
            "department": "Department of Housing",
            "tags": "housing, home, construction, repair, awas"
        },
        {
            "title": "Student Scholarship Program",
            "category": "Education",
            "description": "Sample scholarship scheme for students from economically weaker sections.",
            "benefits": "Scholarship amount for tuition, books and academic expenses.",
            "eligibility": "Students studying in recognized institutions with family income below defined limit.",
            "documents": "Student ID, previous marksheet, income certificate, bank details.",
            "application_link": "#",
            "state": "All India",
            "department": "Department of Education",
            "tags": "student, scholarship, education, tuition, study"
        },
        {
            "title": "Youth Skill Development Mission",
            "category": "Employment",
            "description": "Sample skill training scheme for youth to improve employability.",
            "benefits": "Free skill training, certification, placement assistance.",
            "eligibility": "Youth between 18 and 35 years.",
            "documents": "ID proof, educational qualification, residence proof.",
            "application_link": "#",
            "state": "All India",
            "department": "Department of Skill Development",
            "tags": "skill, youth, training, job, employment"
        },
        {
            "title": "Women Entrepreneurship Fund",
            "category": "Entrepreneurship",
            "description": "Sample scheme to support women-led startups and small businesses.",
            "benefits": "Seed funding, mentorship, business training.",
            "eligibility": "Women applicants with viable business idea or existing small business.",
            "documents": "ID proof, business plan, bank account details.",
            "application_link": "#",
            "state": "All India",
            "department": "Department of Women and Child Development",
            "tags": "women, entrepreneurship, startup, business, loan"
        },
        {
            "title": "Senior Citizen Pension Scheme",
            "category": "Social Welfare",
            "description": "Sample pension support for senior citizens from economically weaker families.",
            "benefits": "Monthly pension amount.",
            "eligibility": "Citizens above 60 years meeting income criteria.",
            "documents": "Age proof, ID proof, income certificate, bank details.",
            "application_link": "#",
            "state": "All India",
            "department": "Department of Social Welfare",
            "tags": "senior citizen, pension, elderly, welfare"
        },
        {
            "title": "Rural Employment Guarantee Program",
            "category": "Employment",
            "description": "Sample rural employment scheme providing wage employment for unskilled manual work.",
            "benefits": "Guaranteed wage employment for eligible rural households.",
            "eligibility": "Rural households willing to do unskilled manual work.",
            "documents": "ID proof, residence proof, job card if applicable.",
            "application_link": "#",
            "state": "All India",
            "department": "Department of Rural Development",
            "tags": "rural, employment, wage, job, labor"
        }
    ]

    for scheme in schemes:
        db.add(Scheme(**scheme))
def seed_real_schemes(db):
    real_schemes = [
        {
            "title": "PM-KISAN (Kisan Samman Nidhi)",
            "category": "Agriculture",
            "description": "Central scheme providing income support of Rs. 6,000 per year to farmer families, paid in three equal installments directly to bank accounts.",
            "benefits": "Rs. 6,000 per year in 3 installments via DBT; e-KYC and status tracking online.",
            "eligibility": "Landholding farmer families. Excludes income-tax payers and government employees.",
            "documents": "Aadhaar, land records, bank passbook, mobile number linked with Aadhaar.",
            "application_link": "https://pmkisan.gov.in",
            "state": "All India",
            "department": "Ministry of Agriculture and Farmers Welfare",
            "tags": "farmer, kisan, agriculture, income support, dbt, land"
        },
        {
            "title": "Ayushman Bharat PM-JAY",
            "category": "Health",
            "description": "Health assurance scheme providing cashless and paperless treatment at empanelled hospitals.",
            "benefits": "Coverage up to Rs. 5 lakh per family per year for hospitalization.",
            "eligibility": "Families identified under SECC data and defined poor/low-income categories.",
            "documents": "Aadhaar, ration card, income certificate, mobile number.",
            "application_link": "https://pmjay.gov.in",
            "state": "All India",
            "department": "Ministry of Health and Family Welfare",
            "tags": "health, hospital, insurance, treatment, ayushman, medical"
        },
        {
            "title": "Pradhan Mantri Awas Yojana (PMAY)",
            "category": "Housing",
            "description": "Housing scheme to support construction of pucca houses with basic amenities for eligible households.",
            "benefits": "Financial assistance for new house construction or upgradation.",
            "eligibility": "Households without a pucca house; priority to SC/ST, women and economically weaker sections.",
            "documents": "Aadhaar, income certificate, land or residence proof, bank account details.",
            "application_link": "https://pmaymis.gov.in",
            "state": "All India",
            "department": "Ministry of Housing and Urban Affairs",
            "tags": "housing, home, awas, construction, pucca house"
        },
        {
            "title": "National Scholarship Portal (NSP) Schemes",
            "category": "Education",
            "description": "One portal for central and state scholarships for students from SC, ST, OBC, minority and EWS backgrounds.",
            "benefits": "Scholarships for tuition, maintenance and academic expenses at school to higher education levels.",
            "eligibility": "Students meeting course, income and category criteria of each scholarship.",
            "documents": "Student ID, previous marksheet, income certificate, caste certificate if applicable, bank details with Aadhaar seeding.",
            "application_link": "https://scholarships.gov.in",
            "state": "All India",
            "department": "Ministry of Electronics and IT / Multiple Ministries",
            "tags": "student, scholarship, education, tuition, study, minority"
        },
        {
            "title": "MGNREGA (Rural Employment Guarantee)",
            "category": "Employment",
            "description": "Guarantees 100 days of wage employment in a financial year to rural households whose adult members volunteer for unskilled manual work.",
            "benefits": "Guaranteed wage employment, job card, unemployment allowance if work not provided in time.",
            "eligibility": "Rural households with adult members willing to do unskilled manual work.",
            "documents": "Aadhaar, residence proof, bank or post office account, job card.",
            "application_link": "https://nrega.nic.in",
            "state": "All India",
            "department": "Ministry of Rural Development",
            "tags": "rural, employment, wage, job, labor, mgnrega"
        },
        {
            "title": "PM SVANidhi (Street Vendor Loan)",
            "category": "Entrepreneurship",
            "description": "Collateral-free working capital loan scheme for urban street vendors to restart and grow their business.",
            "benefits": "Loans up to Rs. 50,000 initially with interest subsidy on timely repayment; higher loans in later stages.",
            "eligibility": "Street vendors selling in urban areas with vending certificate or letter of recommendation.",
            "documents": "Aadhaar, vending certificate or ID card, bank account details.",
            "application_link": "https://pmsvanidhi.mohua.gov.in",
            "state": "All India",
            "department": "Ministry of Housing and Urban Affairs",
            "tags": "vendor, loan, business, street, working capital, entrepreneurship"
        },
        {
            "title": "PM Mudra Yojana (Micro Business Loans)",
            "category": "Entrepreneurship",
            "description": "Loans for non-farm micro and small enterprises in Shishu, Kishor and Tarun categories.",
            "benefits": "Collateral-free loans up to defined limits for small business purchase of equipment and working capital.",
            "eligibility": "Non-corporate, non-farm small/micro enterprises with a business plan.",
            "documents": "KYC documents, business plan or quotation, bank account details.",
            "application_link": "https://www.mudra.org.in",
            "state": "All India",
            "department": "Ministry of Finance",
            "tags": "mudra, loan, business, startup, shop, small enterprise"
        },
        {
            "title": "PM Kaushal Vikas Yojana (PMKVY)",
            "category": "Employment",
            "description": "Skill certification training scheme to make youth employable with industry-relevant skills.",
            "benefits": "Free training, certification, and placement assistance; reward on successful certification.",
            "eligibility": "Youth in the working-age group, school or college dropouts and unemployed youth.",
            "documents": "Aadhaar, ID proof, educational qualification, bank account details.",
            "application_link": "https://www.pmkvyofficial.org",
            "state": "All India",
            "department": "Ministry of Skill Development and Entrepreneurship",
            "tags": "skill, youth, training, job, employment, certification"
        },
        {
            "title": "Sukanya Samriddhi Yojana",
            "category": "Social Welfare",
            "description": "Small savings scheme for the girl child with attractive interest rate and tax benefits.",
            "benefits": "High interest rate, tax exemption, long-term savings for education and marriage of girl child.",
            "eligibility": "Girl child below 10 years; account opened by parent or guardian.",
            "documents": "Girl child birth certificate, Aadhaar of child and guardian, guardian bank details.",
            "application_link": "https://www.india.gov.in",
            "state": "All India",
            "department": "Ministry of Finance",
            "tags": "girl child, savings, daughter, sukanya, welfare"
        },
        {
            "title": "Atal Pension Yojana (APY)",
            "category": "Social Welfare",
            "description": "Pension scheme mainly for workers in the unorganised sector with guaranteed monthly pension after 60 years.",
            "benefits": "Guaranteed monthly pension of Rs. 1,000 to Rs. 5,000 depending on contribution; spouse benefit.",
            "eligibility": "Citizens aged 18 to 40 with a savings bank or post office account.",
            "documents": "Aadhaar, bank account details, mobile number.",
            "application_link": "https://www.npscra.nsdl.co.in",
            "state": "All India",
            "department": "Ministry of Finance",
            "tags": "pension, retirement, worker, unorganised, atal"
        }
    ]

    for scheme in real_schemes:
        exists = db.query(Scheme).filter(Scheme.title == scheme["title"]).first()

        if not exists:
            db.add(Scheme(**scheme))

def init_db():
    Base.metadata.create_all(bind=engine)
    migrate_db()

    db = SessionLocal()
    try:
        seed_admin(db)
        seed_schemes(db)
        seed_real_schemes(db)
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()
def migrate_db():
    if not DATABASE_URL.startswith("sqlite"):
        return

    import sqlite3
    path = DATABASE_URL.replace("sqlite:///", "")

    conn = sqlite3.connect(path)
    cur = conn.cursor()

    cur.execute("PRAGMA table_info(users)")
    existing = [row[1] for row in cur.fetchall()]

    additions = {
        "age": "INTEGER",
        "annual_income": "INTEGER",
        "category": "VARCHAR(50)",
        "state": "VARCHAR(100)",
        "education": "VARCHAR(100)",
        "employment": "VARCHAR(100)",
    }

    for name, typ in additions.items():
        if name not in existing:
            try:
                cur.execute(f"ALTER TABLE users ADD COLUMN {name} {typ}")
            except Exception:
                pass

    conn.commit()
    conn.close()
