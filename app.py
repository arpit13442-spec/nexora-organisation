import os
from fastapi import Request  

from contextlib import asynccontextmanager
from dotenv import load_dotenv
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")
import ssl
from urllib.parse import unquote, urlparse
import pg8000.dbapi
def get_db_conn():
    parsed = urlparse(DATABASE_URL)
    return pg8000.dbapi.connect(
        user=unquote(parsed.username or ""),
        password=unquote(parsed.password or ""),
        host=parsed.hostname,
        port=parsed.port or 5432,
        database=(parsed.path or "/").lstrip("/") or "neondb",
        ssl_context=ssl.create_default_context(),
        timeout=15,
    )

def init_db() -> None:
    if not DATABASE_URL:
        return
    conn = get_db_conn()
    try:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS inquiries (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                interest TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TIMESTAMPTZ DEFAULT NOW()
            )
        """)
        conn.commit()
        cur.close()
    finally:
        conn.close()

def get_inquiry_count() -> int:
    if not DATABASE_URL:
        return 0
    conn = get_db_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM inquiries")
        row = cur.fetchone()
        cur.close()
        return row[0] if row else 0
    finally:
        conn.close()



from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield
app = FastAPI(title="Nexora Organisation API", lifespan=lifespan)

def get_client_ip(request: Request) -> str:
    return (
        request.headers.get("cf-connecting-ip")
        or request.headers.get("true-client-ip")
        or get_remote_address(request)
    )

limiter = Limiter(key_func=get_client_ip)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Permits frontend requests even if you later host the frontend separately
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict this to your real domain before going public
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

# Temporary in-memory storage (acts like a lightweight Database for this prototype)
SERVICES = [
    {
        "id": 1,
        "title": "Web Development",
        "category": "Technology",
        "description": "Building modern , responsive, and high-performance websites to help business grow their digital presence."
    },
    {
        "id": 2,
        "title": "UI/UX & creative design",
        "category": "Design",
        "description": "Designing beautiful, intutive, and user-friendly digital experinence that make brands stand out."
    },
    {
        "id": 3,
        "title": "Cybersecurity Solutions",
        "category": "Security",
        "description": "Helping organisation improve digitall security through security assesments and cybersecurity awarness.",
    },
    {    
        "id": 4,
        "title": "Digital Consulting",
        "category": "Consulting",
        "description": "Supporting business in adopting modern technologies and improving their digital workflows."
    },    
]

INQUIRIES = []


class InquiryRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    email: str = Field(..., min_length=5, max_length=120)
    interest: str = Field(..., min_length=2, max_length=60)
    message: str = Field(..., min_length=5, max_length=500)


class AskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=300)


# --- API Endpoints ---

@app.get("/api/health")
def health_check():
    return {
        "status": "Online",
        "services_count": len(SERVICES),
        "inquiries_received": get_inquiry_count(),
        "ai_connected": bool(os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_MODEL")),
        "db_connected": bool(DATABASE_URL),
    }


@app.get("/api/services")
def get_services():
    return {"services": SERVICES}

@app.post("/api/inquiries")
def submit_inquiry(payload: InquiryRequest):
    if not DATABASE_URL:
        raise HTTPException(status_code=503, detail="Database is not configured.")

    name = payload.name.strip()
    email = payload.email.strip()
    interest = payload.interest.strip()
    message = payload.message.strip()

    conn = get_db_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO inquiries (name, email, interest, message)
            VALUES (%s, %s, %s, %s)
            RETURNING id, name
            """,
            (name, email, interest, message),
        )
        saved_id, saved_name = cur.fetchone()
        cur.execute("SELECT COUNT(*) FROM inquiries")
        total_inquiries = cur.fetchone()[0]
        conn.commit()
        cur.close()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    return {
        "message": f"Thanks {saved_name}! Your inquiry is saved on the server.",
        "inquiry_id": saved_id,
        "total_inquiries": total_inquiries,
    }    




@app.post("/api/ask")
@limiter.limit("10/minute")
def ask_assistant(request: Request, payload: AskRequest):

    question = payload.question.strip()
    api_key = os.getenv("GEMINI_API_KEY")
    model_name = os.getenv("GEMINI_MODEL")

    # Safe fallback so your website still demos cleanly before adding an API key
    if not api_key or not model_name:
        return {
            "source": "demo-mode",
            "answer": (
                f"Server received: '{question}'. Set GEMINI_API_KEY and GEMINI_MODEL "
                "in PowerShell and restart to switch from demo mode to live AI replies."
            ),
        }

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(api_version="v1beta"),
        )
        prompt = (
            "You are the friendly assistant for Nexora Organisation, a digital technology and consulting organisation. "
            "We offer four core services: "
            "1) Web Development (Technology) — building modern, responsive, and high-performance websites to help businesses grow their digital presence; "
            "2) UI/UX & Creative Design (Design) — designing intuitive and user-friendly digital experiences that make brands stand out; "
            "3) Cybersecurity Solutions (Security) — helping organisations improve digital security through security assessments and cybersecurity awareness; "
            "4) Digital Consulting — advising organisations on digital strategy and solutions. "
            "Visitors who want to work with us or request a service can reach out through the Join or Collaborate form on this page. "
            "If you do not know a specific detail such as pricing or timelines, direct the visitor to the form instead of guessing. "
            "Answer in 2 concise sentences.\n"
            f"Visitor question: {question}"
        )
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
        )
        return {"source": "gemini-api", "answer": response.text or "No response text returned."}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"AI request failed: {exc}")


# --- Serve the Frontend ---
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.api_route("/", methods=["GET", "HEAD"])
def serve_home():
    return FileResponse(STATIC_DIR / "index.html")
    