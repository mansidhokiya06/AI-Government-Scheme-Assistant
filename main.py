from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import or_, func
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

import os
import re
import time
import json
import hmac
import hashlib
import base64
import secrets
import requests

from database import (
    SessionLocal,
    init_db,
    User,
    Scheme,
    Application,
    ChatLog,
    SavedScheme,
    Notification,
    verify_password,
    hash_password
)

app = FastAPI(
    title="AI Government Scheme Assistant API",
    description=(
        "Professional open-source AI Government Scheme Assistant using "
        "FastAPI, SQLAlchemy, SQLite, Streamlit and Ollama."
    ),
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


SECRET_KEY = os.getenv(
    "SECRET_KEY",
    "change-this-secret-key-in-production"
)

TOKEN_TTL = int(
    os.getenv(
        "TOKEN_TTL",
        60 * 60 * 12
    )
)

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://localhost:11434/api/chat"
)

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")

ALLOWED_APPLICATION_STATUSES = {
    "Submitted",
    "Under Review",
    "Approved",
    "Rejected",
    "Withdrawn"
}


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.on_event("startup")
def startup():
    init_db()


def model_to_dict(model, exclude_unset=False):
    if hasattr(model, "model_dump"):
        return model.model_dump(exclude_unset=exclude_unset)

    return model.dict(exclude_unset=exclude_unset)


class LoginRequest(BaseModel):
    username: str
    password: str
class ForgotPasswordRequest(BaseModel):
    username: str
    email: str
    new_password: str
@app.post("/forgot-password")
def forgot_password(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.username == payload.username).first()

    if not user or (user.email or "").lower() != payload.email.strip().lower():
        raise HTTPException(
            status_code=400,
            detail="Username and email do not match our records"
        )

    if len(payload.new_password) < 6:
        raise HTTPException(
            status_code=400,
            detail="Password must be at least 6 characters"
        )

    user.password_hash = hash_password(payload.new_password)
    db.commit()

    return {"ok": True, "message": "Password reset successfully"}

class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str


class SchemeCreate(BaseModel):
    title: str
    category: Optional[str] = "General"
    description: Optional[str] = ""
    benefits: Optional[str] = ""
    eligibility: Optional[str] = ""
    documents: Optional[str] = ""
    application_link: Optional[str] = ""
    state: Optional[str] = "All India"
    department: Optional[str] = ""
    tags: Optional[str] = ""



class SchemeUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    benefits: Optional[str] = None
    eligibility: Optional[str] = None
    documents: Optional[str] = None
    application_link: Optional[str] = None
    state: Optional[str] = None
    department: Optional[str] = None
    tags: Optional[str] = None


class ApplicationCreate(BaseModel):
    scheme_id: int


class ApplicationStatusUpdate(BaseModel):
    status: str
    remarks: Optional[str] = ""
class ProfileUpdate(BaseModel):
    age: Optional[int] = None
    annual_income: Optional[int] = None
    category: Optional[str] = None
    state: Optional[str] = None
    education: Optional[str] = None
    employment: Optional[str] = None


class AIRequest(BaseModel):
    message: str


class EligibilityRequest(BaseModel):
    age: int
    annual_income: int
    category: str
    state: str
    education: str
    employment: str
    goal: str

class BroadcastRequest(BaseModel):
    title: str
    message: str


def _b64decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_token(user: User) -> str:
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "exp": int(time.time() + TOKEN_TTL)
    }

    b64 = base64.urlsafe_b64encode(
        json.dumps(payload).encode()
    ).decode().rstrip("=")

    signature = hmac.new(
        SECRET_KEY.encode(),
        b64.encode(),
        hashlib.sha256
    ).hexdigest()

    return f"{b64}.{signature}"


def decode_token(token: str):
    try:
        b64, signature = token.split(".")

        expected = hmac.new(
            SECRET_KEY.encode(),
            b64.encode(),
            hashlib.sha256
        ).hexdigest()

        if not secrets.compare_digest(expected, signature):
            return None

        payload = json.loads(_b64decode(b64))

        if payload.get("exp", 0) < time.time():
            return None

        return payload
    except Exception:
        return None


def get_current_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Not authenticated"
        )

    token = authorization.split(" ")[1]
    payload = decode_token(token)

    if not payload:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    try:
        user_id = int(payload.get("sub"))
    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid token payload"
        )

    user = db.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    return user


def get_optional_user(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    try:
        return get_current_user(authorization, db)
    except HTTPException:
        return None


def require_admin(user: User = Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )

    return user


def user_to_dict(user: User):
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "created_at": user.created_at.isoformat() if user.created_at else None
    }


def scheme_to_dict(scheme: Scheme):
    return {
        "id": scheme.id,
        "title": scheme.title,
        "category": scheme.category or "General",
        "description": scheme.description or "",
        "benefits": scheme.benefits or "",
        "eligibility": scheme.eligibility or "",
        "documents": scheme.documents or "",
        "application_link": scheme.application_link or "",
        "state": scheme.state or "All India",
        "department": scheme.department or "",
        "tags": scheme.tags or "",
        "created_at": scheme.created_at.isoformat() if scheme.created_at else None
    }
def profile_dict(user: User):
    data = user_to_dict(user)
    data.update({
        "age": user.age,
        "annual_income": user.annual_income,
        "category": user.category or "",
        "state": user.state or "",
        "education": user.education or "",
        "employment": user.employment or "",
    })
    return data

def create_notification(db: Session, user_id: int, title: str, message: str, kind: str = "info"):
    notification = Notification(
        user_id=user_id,
        title=title,
        message=message,
        kind=kind,
        is_read=False
    )
    db.add(notification)
@app.get("/profile")
def get_profile(user: User = Depends(get_current_user)):
    return profile_dict(user)


@app.put("/profile")
def update_profile(
    payload: ProfileUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    if payload.age is not None:
        user.age = payload.age
    if payload.annual_income is not None:
        user.annual_income = payload.annual_income
    if payload.category is not None:
        user.category = payload.category
    if payload.state is not None:
        user.state = payload.state
    if payload.education is not None:
        user.education = payload.education
    if payload.employment is not None:
        user.employment = payload.employment

    db.commit()
    db.refresh(user)

    return profile_dict(user)


@app.get("/saved")
def list_saved(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    rows = db.query(SavedScheme).filter(
        SavedScheme.user_id == user.id
    ).order_by(SavedScheme.created_at.desc()).all()

    return [
        {
            "id": row.id,
            "scheme": scheme_to_dict(row.scheme) if row.scheme else None,
            "created_at": row.created_at.isoformat() if row.created_at else None
        }
        for row in rows
    ]


@app.post("/saved")
def add_saved(
    payload: ApplicationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    scheme = db.get(Scheme, payload.scheme_id)

    if not scheme:
        raise HTTPException(status_code=404, detail="Scheme not found")

    exists = db.query(SavedScheme).filter(
        SavedScheme.user_id == user.id,
        SavedScheme.scheme_id == scheme.id
    ).first()

    if exists:
        raise HTTPException(status_code=400, detail="Scheme already saved")

    row = SavedScheme(user_id=user.id, scheme_id=scheme.id)
    db.add(row)
    db.commit()

    return {"ok": True, "message": "Scheme saved"}


@app.delete("/saved/{scheme_id}")
def remove_saved(
    scheme_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    row = db.query(SavedScheme).filter(
        SavedScheme.user_id == user.id,
        SavedScheme.scheme_id == scheme_id
    ).first()

    if not row:
        raise HTTPException(status_code=404, detail="Saved scheme not found")

    db.delete(row)
    db.commit()

    return {"ok": True, "message": "Saved scheme removed"}


@app.get("/ai/history")
def ai_history(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    rows = db.query(ChatLog).filter(
        ChatLog.user_id == user.id
    ).order_by(ChatLog.created_at.desc()).limit(50).all()

    return [
        {
            "question": row.question,
            "answer": row.answer,
            "created_at": row.created_at.isoformat() if row.created_at else None
        }
        for row in rows
    ]


@app.get("/recommendations")
def recommendations(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    parts = [
        user.employment or "",
        user.education or "",
        user.category or "",
        user.state or "",
    ]

    if (user.age or 0) >= 60:
        parts.append("senior citizen pension elderly")

    if user.education in ("Student", "10th Pass", "12th Pass", "Graduate", "Diploma"):
        parts.append("student scholarship education")

    if (user.annual_income or 0) and user.annual_income <= 250000:
        parts.append("low income welfare support")

    profile_text = " ".join([p for p in parts if p])

    schemes = retrieve_relevant_schemes(db, profile_text, limit=4)

    return [scheme_to_dict(s) for s in schemes]


def application_to_dict(application: Application):
    return {
        "id": application.id,
        "user_id": application.user_id,
        "scheme_id": application.scheme_id,
        "scheme_title": application.scheme.title if application.scheme else "",
        "status": application.status,
        "remarks": application.remarks or "",
        "created_at": application.created_at.isoformat() if application.created_at else None,
        "updated_at": application.updated_at.isoformat() if application.updated_at else None
    }


@app.get("/")
def root():
    return {
        "message": "AI Government Scheme Assistant API is running.",
        "docs": "/docs"
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "time": datetime.now().isoformat(),
        "model": OLLAMA_MODEL
    }


@app.post("/register")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    username = payload.username.strip().lower()
    email = payload.email.strip().lower()

    if not username or not email or not payload.password:
        raise HTTPException(
            status_code=400,
            detail="All fields are required"
        )

    if "@" not in email:
        raise HTTPException(
            status_code=400,
            detail="Invalid email address"
        )

    if len(payload.password) < 6:
        raise HTTPException(
            status_code=400,
            detail="Password must be at least 6 characters"
        )

    existing = db.query(User).filter(
        or_(
            User.username == username,
            User.email == email
        )
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Username or email already exists"
        )

    user = User(
        username=username,
        email=email,
        hashed_password=hash_password(payload.password),
        role="citizen"
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_token(user)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user_to_dict(user)
    }

@app.get("/notifications/unread-count")
def notification_unread_count(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    count = db.query(Notification).filter(
        Notification.user_id == user.id,
        Notification.is_read == False
    ).count()

    return {"unread": count}


@app.get("/notifications")
def list_notifications(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    rows = db.query(Notification).filter(
        Notification.user_id == user.id
    ).order_by(Notification.created_at.desc()).limit(30).all()

    return [
        {
            "id": row.id,
            "title": row.title,
            "message": row.message,
            "kind": row.kind,
            "is_read": bool(row.is_read),
            "created_at": row.created_at.isoformat() if row.created_at else None
        }
        for row in rows
    ]


@app.post("/notifications/read-all")
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    rows = db.query(Notification).filter(
        Notification.user_id == user.id,
        Notification.is_read == False
    ).all()

    for row in rows:
        row.is_read = True

    db.commit()

    return {"ok": True}
@app.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    identifier = payload.username.strip().lower()

    user = db.query(User).filter(
        or_(
            User.username == identifier,
            User.email == identifier
        )
    ).first()

    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials"
        )

    token = create_token(user)

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user_to_dict(user)
    }


@app.get("/auth/me")
def auth_me(user: User = Depends(get_current_user)):
    return user_to_dict(user)


@app.get("/stats/public")
def public_stats(db: Session = Depends(get_db)):
    return {
        "scheme_count": db.query(Scheme).count(),
        "category_count": db.query(Scheme.category).distinct().count()
    }


@app.get("/meta/filters")
def meta_filters(db: Session = Depends(get_db)):
    categories = db.query(Scheme.category).distinct().order_by(Scheme.category).all()
    states = db.query(Scheme.state).distinct().order_by(Scheme.state).all()

    return {
        "categories": [item[0] for item in categories if item[0]],
        "states": [item[0] for item in states if item[0]]
    }


@app.get("/schemes")
def list_schemes(
    q: Optional[str] = None,
    category: Optional[str] = None,
    state: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    query = db.query(Scheme)

    if q:
        like = f"%{q}%"

        query = query.filter(
            or_(
                Scheme.title.ilike(like),
                Scheme.description.ilike(like),
                Scheme.tags.ilike(like),
                Scheme.category.ilike(like),
                Scheme.department.ilike(like),
                Scheme.eligibility.ilike(like),
                Scheme.benefits.ilike(like)
            )
        )

    if category and category.lower() != "all":
        query = query.filter(Scheme.category.ilike(category))

    if state and state.lower() != "all":
        query = query.filter(Scheme.state.ilike(state))

    limit = min(max(limit, 1), 500)

    schemes = query.order_by(Scheme.created_at.desc()).limit(limit).all()

    return [scheme_to_dict(scheme) for scheme in schemes]


@app.get("/schemes/{scheme_id}")
def get_scheme(scheme_id: int, db: Session = Depends(get_db)):
    scheme = db.get(Scheme, scheme_id)

    if not scheme:
        raise HTTPException(
            status_code=404,
            detail="Scheme not found"
        )

    return scheme_to_dict(scheme)


@app.post("/schemes")
def create_scheme(
    payload: SchemeCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    data = model_to_dict(payload)

    if not data.get("title"):
        raise HTTPException(
            status_code=400,
            detail="Scheme title is required"
        )

    scheme = Scheme(**data)

    db.add(scheme)
    db.commit()
    db.refresh(scheme)

    return scheme_to_dict(scheme)


@app.put("/schemes/{scheme_id}")
def update_scheme(
    scheme_id: int,
    payload: SchemeUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    scheme = db.get(Scheme, scheme_id)

    if not scheme:
        raise HTTPException(
            status_code=404,
            detail="Scheme not found"
        )

    update_data = model_to_dict(payload, exclude_unset=True)

    for key, value in update_data.items():
        setattr(scheme, key, value)

    db.commit()
    db.refresh(scheme)

    return scheme_to_dict(scheme)


@app.delete("/schemes/{scheme_id}")
def delete_scheme(
    scheme_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    scheme = db.get(Scheme, scheme_id)

    if not scheme:
        raise HTTPException(
            status_code=404,
            detail="Scheme not found"
        )

    application_count = db.query(Application).filter(
        Application.scheme_id == scheme_id
    ).count()

    if application_count > 0:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete scheme because applications already exist for it."
        )

    db.delete(scheme)
    db.commit()

    return {
        "ok": True,
        "message": "Scheme deleted successfully"
    }


@app.post("/applications")
def create_application(
    payload: ApplicationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    scheme = db.get(Scheme, payload.scheme_id)

    if not scheme:
        raise HTTPException(
            status_code=404,
            detail="Scheme not found"
        )

    existing = db.query(Application).filter(
        Application.user_id == user.id,
        Application.scheme_id == scheme.id,
        Application.status.in_(["Submitted", "Under Review", "Approved"])
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="You already have an active application for this scheme."
        )

    application = Application(
        user_id=user.id,
        scheme_id=scheme.id,
        status="Submitted",
        remarks=""
    )

    db.add(application)

    create_notification(
        db,
        user.id,
        "Application Submitted",
        f"Your application for '{scheme.title}' was submitted successfully.",
        "success"
    )

    db.commit()
    db.refresh(application)

    return application_to_dict(application)

@app.get("/applications/me")
def my_applications(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    applications = db.query(Application).filter(
        Application.user_id == user.id
    ).order_by(Application.created_at.desc()).all()

    return [application_to_dict(item) for item in applications]


@app.get("/admin/applications")
def admin_applications(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    applications = db.query(Application).order_by(
        Application.created_at.desc()
    ).all()

    result = []

    for application in applications:
        result.append({
            "id": application.id,
            "username": application.user.username if application.user else "",
            "email": application.user.email if application.user else "",
            "scheme_id": application.scheme_id,
            "scheme_title": application.scheme.title if application.scheme else "",
            "status": application.status,
            "remarks": application.remarks or "",
            "created_at": application.created_at.isoformat() if application.created_at else None,
            "updated_at": application.updated_at.isoformat() if application.updated_at else None
        })

    return result


@app.put("/applications/{application_id}/status")
def update_application_status(
    application_id: int,
    payload: ApplicationStatusUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    if payload.status not in ALLOWED_APPLICATION_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid application status")

    application = db.get(Application, application_id)

    if not application:
        raise HTTPException(status_code=404, detail="Application not found")

    application.status = payload.status
    application.remarks = payload.remarks or ""
    application.updated_at = datetime.now()

    kind_map = {
        "Approved": "success",
        "Rejected": "danger",
        "Under Review": "warning",
        "Submitted": "info",
    }

    create_notification(
        db,
        application.user_id,
        f"Application {payload.status}",
        f"Your application for '{application.scheme.title if application.scheme else 'a scheme'}' is now '{payload.status}'."
        + (f" Remarks: {payload.remarks}" if payload.remarks else ""),
        kind_map.get(payload.status, "info")
    )

    db.commit()
    db.refresh(application)

    return application_to_dict(application)
@app.post("/applications/{application_id}/withdraw")
def withdraw_application(
    application_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    application = db.get(Application, application_id)

    if not application:
        raise HTTPException(status_code=404, detail="Application not found")

    if application.user_id != user.id:
        raise HTTPException(status_code=403, detail="Not your application")

    if application.status != "Submitted":
        raise HTTPException(
            status_code=400,
            detail="Only 'Submitted' applications can be withdrawn"
        )

    application.status = "Withdrawn"
    application.updated_at = datetime.now()

    create_notification(
        db,
        user.id,
        "Application Withdrawn",
        f"Your application for '{application.scheme.title if application.scheme else 'a scheme'}' was withdrawn.",
        "warning"
    )

    db.commit()
    db.refresh(application)

    return application_to_dict(application)
@app.get("/admin/ai-logs")
def admin_ai_logs(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    rows = db.query(ChatLog).order_by(ChatLog.created_at.desc()).limit(100).all()

    return [
        {
            "id": row.id,
            "username": row.user.username if row.user else "Unknown",
            "question": row.question,
            "answer": row.answer,
            "created_at": row.created_at.isoformat() if row.created_at else None
        }
        for row in rows
    ]


@app.post("/admin/broadcast")
def broadcast_announcement(
    payload: BroadcastRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    citizens = db.query(User).filter(User.role != "admin").all()

    for citizen in citizens:
        create_notification(
            db,
            citizen.id,
            f"📢 {payload.title}",
            payload.message,
            "info"
        )

    db.commit()

    return {"ok": True, "count": len(citizens)}

@app.get("/admin/stats")
def admin_stats(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    total_users = db.query(User).count()
    total_schemes = db.query(Scheme).count()
    total_applications = db.query(Application).count()

    application_status_rows = db.query(
        Application.status,
        func.count(Application.id)
    ).group_by(Application.status).all()

    applications_by_status = dict(application_status_rows)

    scheme_category_rows = db.query(
        Scheme.category,
        func.count(Scheme.id)
    ).group_by(Scheme.category).all()

    schemes_by_category = dict(scheme_category_rows)

    recent_applications = db.query(Application).order_by(
        Application.created_at.desc()
    ).limit(10).all()

    recent = []

    for application in recent_applications:
        recent.append({
            "id": application.id,
            "username": application.user.username if application.user else "",
            "scheme_title": application.scheme.title if application.scheme else "",
            "status": application.status,
            "created_at": application.created_at.isoformat() if application.created_at else None
        })

    return {
        "total_users": total_users,
        "total_schemes": total_schemes,
        "total_applications": total_applications,
        "applications_by_status": applications_by_status,
        "schemes_by_category": schemes_by_category,
        "recent_applications": recent
    }


STOPWORDS = {
    "i", "me", "my", "we", "our", "you", "your", "he", "she", "it", "they",
    "am", "is", "are", "was", "were", "be", "been", "being",
    "a", "an", "the", "and", "or", "but", "if", "then",
    "for", "to", "of", "in", "on", "at", "with", "without",
    "can", "could", "should", "would", "may", "might", "must",
    "what", "which", "who", "whom", "how", "when", "where", "why",
    "please", "need", "want", "about", "tell", "give", "show"
}


def extract_keywords(text: str):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [word for word in words if word not in STOPWORDS]


def retrieve_relevant_schemes(db: Session, question: str, limit: int = 5):
    keywords = extract_keywords(question)

    schemes = db.query(Scheme).limit(500).all()

    if not keywords:
        return schemes[:limit]

    scored = []

    for scheme in schemes:
        title = (scheme.title or "").lower()
        tags = (scheme.tags or "").lower()
        category = (scheme.category or "").lower()
        department = (scheme.department or "").lower()
        state = (scheme.state or "").lower()
        description = (scheme.description or "").lower()
        eligibility = (scheme.eligibility or "").lower()
        benefits = (scheme.benefits or "").lower()
        documents = (scheme.documents or "").lower()

        haystack = " ".join([
            title,
            tags,
            category,
            department,
            state,
            description,
            eligibility,
            benefits,
            documents
        ])

        score = 0

        for keyword in keywords:
            if keyword in title:
                score += 3
            elif keyword in tags:
                score += 2
            elif keyword in haystack:
                score += 1

        if score > 0:
            scored.append((score, scheme))

    scored.sort(key=lambda item: item[0], reverse=True)

    return [scheme for _, scheme in scored[:limit]]


def format_context(schemes):
    if not schemes:
        return "No scheme database context available."

    parts = []

    for index, scheme in enumerate(schemes, start=1):
        parts.append(
            f"{index}. Title: {scheme.title}\n"
            f"Category: {scheme.category}\n"
            f"Department: {scheme.department}\n"
            f"State: {scheme.state}\n"
            f"Description: {scheme.description}\n"
            f"Benefits: {scheme.benefits}\n"
            f"Eligibility: {scheme.eligibility}\n"
            f"Documents: {scheme.documents}\n"
            f"Application Link: {scheme.application_link}"
        )

    return "\n\n".join(parts)


def call_ollama(messages):
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": OLLAMA_MODEL,
            "messages": messages,
            "stream": False,
                        "options": {
                "temperature": 0.2,
                "num_predict": 250,
                "num_ctx": 2048
            }
        },
        timeout=180
    )

    response.raise_for_status()

    return response.json().get("message", {}).get("content", "").strip()


def fallback_answer(question: str, schemes):
    if not schemes:
        return (
            "I could not find a matching scheme in the local database.\n\n"
            "Try keywords such as:\n"
            "- farmer\n"
            "- health\n"
            "- housing\n"
            "- scholarship\n"
            "- skill\n"
            "- women\n"
            "- pension\n"
            "- rural employment\n\n"
            "Please verify scheme details on the official government portal."
        )

    lines = [
        "⚠️ AI model is not reachable, so I used keyword-based matching.",
        "",
        "Possible schemes:",
        ""
    ]

    for scheme in schemes[:3]:
        lines.append(f"### {scheme.title}")
        lines.append(f"**Category:** {scheme.category}")
        lines.append(f"**Eligibility:** {scheme.eligibility}")
        lines.append(f"**Benefits:** {scheme.benefits}")
        lines.append(f"**Documents:** {scheme.documents}")
        lines.append("")

    lines.append("Please verify details on the official government portal before applying.")

    return "\n".join(lines)


def generate_scheme_answer(question: str, db: Session, user: Optional[User] = None):
    relevant_schemes = retrieve_relevant_schemes(db, question, limit=3)
    context = format_context(relevant_schemes)

    system_prompt = """
You are a professional AI Government Scheme Assistant.

Your job is to help citizens discover government schemes, understand eligibility,
prepare documents, and apply correctly.

Rules:
1. Use only the provided scheme database context.
2. Do not invent official rules, deadlines, benefits, or links.
3. If the user's details are incomplete, ask clear follow-up questions.
4. Provide concise, respectful, citizen-friendly answers.
5. Use bullet points for eligibility, benefits, documents, and steps.
6. If no scheme matches, clearly say no matching scheme was found.
7. Always advise the citizen to verify information on official government portals.
8. Keep answers short: maximum 120 words, use bullet points.
"""

    user_prompt = f"""
Scheme Database Context:

{context}

Citizen Question:
{question}

Answer professionally and concisely.
"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]

    try:
        answer = call_ollama(messages)

        if not answer:
            raise ValueError("Empty AI response")
    except Exception:
        answer = fallback_answer(question, relevant_schemes)

    if user:
        chat_log = ChatLog(
            user_id=user.id,
            question=question,
            answer=answer
        )

        db.add(chat_log)
        db.commit()

    return {
        "answer": answer,
        "sources": [scheme.title for scheme in relevant_schemes],
        "model": OLLAMA_MODEL
    }

@app.post("/ai/assistant")
def ai_assistant(
    payload: AIRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user)
):
    question = payload.message.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    return generate_scheme_answer(question, db, user)


@app.post("/eligibility/check")
def eligibility_check(
    payload: EligibilityRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user)
):
    question = f"""
Please check my eligibility for government schemes.

My details:
- Age: {payload.age}
- Annual Income: {payload.annual_income}
- Category: {payload.category}
- State: {payload.state}
- Education: {payload.education}
- Employment Status: {payload.employment}
- Goal: {payload.goal}

Recommend the best matching schemes from the provided database.
Explain eligibility, documents required, and application steps.
If uncertain, ask for missing details and advise verification on official portals.
"""

    return generate_scheme_answer(question, db, user)