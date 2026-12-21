# Nexora Organisation

A full-stack prototype website for **Nexora Organisation** featuring service listings, a contact/collaboration form, and a live AI assistant powered by the Google Gemini API.

## Live Demo

Pending Stage 4 deployment on Render. Replace this line with your live `https://` URL once deployed.

## Features

- **Dynamic Service Showcase:** Loads organization services from the FastAPI backend (`GET /api/services`).
- **Live AI Assistant:** Answers visitor questions about Nexora Organisation using Google Gemini (`POST /api/ask`) while keeping the API key hidden on the server.
- **Collaboration & Inquiry Form:** Validates and submits visitor inquiries to the backend (`POST /api/inquiries`) and updates the live inquiry count.
- **Health Check & API Docs:** Exposes live server/AI status (`GET /api/health`) and automatic interactive Swagger documentation (`/docs`).

## Services Highlighted

- **Web Development** (Technology) — Modern, responsive, and high-performance websites to help businesses grow their digital presence.
- **UI/UX & Creative Design** (Design) — Intuitive, user-friendly digital experiences that make brands stand out.
- **Cybersecurity Solutions** (Security) — Security assessments and cybersecurity awareness to improve digital security.
- **Digital Consulting** — Advisory support for digital strategy and solutions.

## Tech Stack

- **Backend:** Python 3.12, FastAPI, Uvicorn, Pydantic
- **AI Integration:** Google GenAI SDK (`google-genai`) with `gemini-3.5-flash-lite`
- **Frontend:** Vanilla HTML, CSS, and JavaScript
- **Configuration:** Environment variables loaded locally via `python-dotenv` (`.env` excluded from Git)

## Run Locally (Windows PowerShell)

1. Open PowerShell inside the `org-prototype` folder and activate the virtual environment:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

3. Create a `.env` file directly inside `org-prototype` (beside `app.py`) with your own Gemini API key:

   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   GEMINI_MODEL=gemini-3.5-flash-lite
   ```

4. Start the FastAPI server:

   ```powershell
   uvicorn app:app --reload
   ```

5. Open `http://127.0.0.1:8000` in your browser (or `http://127.0.0.1:8000/docs` for interactive API docs).

## Security Note

- The Gemini API key is never placed inside `static/index.html` or committed to Git.
- Local secrets (`.env`), virtual environments (`.venv/`), and cache/database files are excluded via `.gitignore`.
