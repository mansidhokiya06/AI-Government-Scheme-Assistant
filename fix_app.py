from pathlib import Path

BASE = Path(__file__).parent
APP = BASE / "app.py"

# ---------- 1) Remove the broken CSS junk from app.py ----------
src = APP.read_text(encoding="utf-8")

start = src.find('DARK_CSS = """')
end = src.find('if "chat" not in st.session_state:')

if start != -1 and end != -1 and end > start:
    src = src[:start] + src[end:]
    APP.write_text(src, encoding="utf-8")
    print("[OK] Removed broken CSS block from app.py")
else:
    print("[OK] app.py already clean (no broken block found).")

# ---------- 2) Create typing.css ----------
(BASE / "typing.css").write_text("""
.typing-wrap {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 4px 2px;
}

.typing-dots {
    display: inline-flex;
    gap: 6px;
}

.typing-dots span {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: #4f6df5;
    animation: typingBounce 1.2s infinite;
}

.typing-dots span:nth-child(2) { animation-delay: 0.2s; }
.typing-dots span:nth-child(3) { animation-delay: 0.4s; }

@keyframes typingBounce {
    0%, 60%, 100% { transform: translateY(0); opacity: 0.5; }
    30% { transform: translateY(-6px); opacity: 1; }
}
""", encoding="utf-8")
print("[OK] typing.css created")

# ---------- 3) Create dark_theme.css ----------
(BASE / "dark_theme.css").write_text("""
html, body, .stApp {
    background: #0b1220 !important;
    color: #e5e7eb !important;
}

section[data-testid="stSidebar"] {
    background: #0f172a !important;
    border-right: 1px solid rgba(255,255,255,0.06);
}

.glass, .scheme-card, .notif-card,
[data-testid="stMetric"], [data-testid="stExpander"] {
    background: rgba(15, 23, 42, 0.85) !important;
    border: 1px solid rgba(255,255,255,0.08) !important;
    box-shadow: 0 10px 30px rgba(0,0,0,0.35) !important;
    color: #e5e7eb;
}

.scheme-card h3, .scheme-card p, .page-title, .section-title,
.small, .notif-time, .user-meta span, .page-subtitle {
    color: #cbd5e1 !important;
}

.badge { background: rgba(79,109,245,0.25); color: #93c5fd; }
.pill { background: #1e293b; color: #e5e7eb; box-shadow: none; }
.sidebar-logo { background: linear-gradient(135deg, #1d4ed8, #6d28d9); color: white; }
.user-chip { background: rgba(79,109,245,0.15); border-color: rgba(79,109,245,0.3); }
.divider { background: rgba(255,255,255,0.08); }

[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea {
    background: #1e293b !important;
    color: #e5e7eb !important;
    border-color: rgba(255,255,255,0.12) !important;
}

[data-testid="stChatMessage"] {
    background: rgba(30, 41, 59, 0.7);
    color: #e5e7eb;
}

.stTabs [data-baseweb="tab-list"] { background: rgba(30,41,59,0.8); }
.stTabs [data-baseweb="tab"] { color: #cbd5e1; }
.stTabs [aria-selected="true"] { color: white; }

.stButton > button {
    background: #1e293b;
    color: #e5e7eb;
    border: 1px solid rgba(255,255,255,0.12);
}

.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"] {
    background: linear-gradient(135deg, #4f6df5, #7c3aed) !important;
    color: white !important;
    border: none !important;
}

.notif-unread { background: rgba(79,109,245,0.12) !important; }

.status-submitted { background: rgba(79,109,245,0.25); color: #93c5fd; }
.status-review { background: rgba(217,119,6,0.25); color: #fbbf24; }
.status-approved { background: rgba(22,163,74,0.25); color: #4ade80; }
.status-rejected { background: rgba(220,38,38,0.25); color: #f87171; }

section[data-testid="stSidebar"] .stButton > button {
    background: transparent;
    border: none;
    color: #cbd5e1;
}

section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #4f6df5, #7c3aed);
    color: white;
}
""", encoding="utf-8")
print("[OK] dark_theme.css created")

print("\n✅ ALL FIXED! Now run: streamlit run app.py")