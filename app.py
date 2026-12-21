import os
from dotenv import load_dotenv
load_dotenv()
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

app = FastAPI(title="Nexora Organisation API")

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
        "status": "online",
        "services_count": len(SERVICES),
        "inquiries_received": len(INQUIRIES),
        "ai_connected": bool(os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_MODEL")),
    }


@app.get("/api/services")
def get_services():
    return {"services": SERVICES}


@app.post("/api/inquiries")
def submit_inquiry(payload: InquiryRequest):
    record = {
        "id": len(INQUIRIES) + 1,
        "name": payload.name.strip(),
        "email": payload.email.strip(),
        "interest": payload.interest.strip(),
        "message": payload.message.strip(),
        "submitted_at": datetime.now().isoformat(timespec="seconds"),
    }
    INQUIRIES.append(record)
    return {
        "message": f"Thanks {record['name']}! Your inquiry is saved on the server.",
        "inquiry_id": record["id"],
        "total_inquiries": len(INQUIRIES),
    }


@app.post("/api/ask")
def ask_assistant(payload: AskRequest):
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
        from google import genai  # Installed via: pip install google-genai

        client = genai.Client(api_key=api_key)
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


@app.get("/")
def serve_home():
    return FileResponse(STATIC_DIR / "index.html")
    