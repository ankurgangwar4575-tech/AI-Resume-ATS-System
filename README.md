# 📄 AI Resume ATS Scorer

An AI-assisted resume analysis app that reviews a resume against common ATS (Applicant Tracking System) checks and, optionally, a job description. It extracts resume content, identifies skills and experience, calculates a weighted score, and returns feedback and keyword gaps.

The project has a Streamlit frontend and a FastAPI backend. The frontend handles the user experience and authentication. The backend handles file parsing, analysis, authenticated API requests, history, and PDF generation.

## ✨ Features

- Upload PDF or DOCX resumes for analysis. Legacy DOC files are identified but are reported as unsupported for extraction.
- Analyze a resume with or without a pasted job description.
- Parse resume and job-description details with the Groq API.
- Calculate an overall ATS score from formatting, keywords, content, skill validation, and ATS compatibility components.
- Show strengths, detailed issues, skill evidence, keyword matches, missing keywords, and improvement suggestions.
- Sign in and create accounts with Supabase email/password authentication.
- Start Google OAuth sign-in through Supabase.
- Save, view, and delete analysis history in Supabase.
- Generate a multi-section PDF report from HTML templates.

## 🧰 Tech Stack

| Area | Technologies |
| --- | --- |
| Frontend | Python, Streamlit |
| API | FastAPI, Uvicorn, Pydantic |
| Resume parsing | pdfplumber, PyPDF2, python-docx, file-signature detection |
| NLP and scoring | spaCy, Sentence Transformers, NumPy, RapidFuzz |
| LLM parsing | Groq API, `openai/gpt-oss-120b` |
| Authentication and data | Supabase Auth, Supabase REST API, PyJWT |
| PDF reports | Jinja2, WeasyPrint |

## 🏗️ Architecture

```text
Browser
  |
  v
Streamlit frontend (frontend/streamlit_app.py)
  |-- Supabase Auth client for email/password and Google OAuth
  |-- HTTP requests with the Supabase access token
  v
FastAPI backend (backend/main.py)
  |-- Verify Supabase access tokens
  |-- Validate and parse PDF or DOCX resume files
  |-- Parse resume and job description with Groq
  |-- Score resume and build feedback/recommendations
  |-- Save and load analysis history through Supabase REST
  |-- Render Jinja2 reports and export PDF with WeasyPrint
```

The frontend and backend run as separate local processes. In a deployment, each process must be hosted or started by a platform that supports both services. The frontend needs the backend URL in Streamlit secrets when the API is not at `http://localhost:8000`.

> **Deployment status:** The Streamlit frontend may be online while the FastAPI backend is unavailable. The frontend checks the API on startup and displays a warning when it cannot reach the backend. Resume analysis, history, and PDF export require a running backend.

## 📊 Scoring Overview

The backend combines these weighted components. The weights are defined in `backend/core/config.py`.

| Component | Weight |
| --- | ---: |
| Formatting | 20% |
| Keywords | 25% |
| Content | 25% |
| Skill validation | 15% |
| ATS compatibility | 15% |

When a job description is provided, the app also reports keyword matching and semantic similarity. It highlights missing terms and skills so the user can decide whether they accurately reflect their experience.

## 🗂️ Project Layout

```text
backend/
  api/             FastAPI routes and Supabase token verification
  core/            Application configuration
  database/        Supabase analysis history operations
  models/          Pydantic response schemas
  services/        Parsing, scoring, matching, feedback, recommendations, reports
  templates/       HTML templates used by PDF export
  utils/           Matching and logging helpers
frontend/
  components/      Streamlit score, feedback, and comparison components
  services/        Backend HTTP client and Supabase auth client
  views/           Home, scorer, history, and resources screens
  assets/          Streamlit styling
  .streamlit/      Local Streamlit settings and secrets
notebooks/         Jupyter/Colab notebooks
data/              Project dataset
```

## ✅ Requirements

- Python 3.11 or newer
- A Groq API key
- A Supabase project
- GTK/Pango native libraries for WeasyPrint PDF export. On Windows, install the GTK runtime and make its `bin` directory available to the backend process. Linux deployments need the system libraries listed in the [WeasyPrint installation guide](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html).

## ⚙️ Local Setup

Create and activate a virtual environment from the project root, then install Python dependencies.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m spacy download en_core_web_md
```

The backend loads the spaCy model and Sentence Transformer model during startup. The Sentence Transformer may download its model the first time the backend runs.

### 🔐 Configure Environment Variables

Create a root `.env` file for backend settings and local values shared with Python processes.

```dotenv
GROQ_API_KEY="your-groq-api-key"
SUPABASE_URL="https://your-project-ref.supabase.co"
SUPABASE_ANON_KEY="your-supabase-anon-or-publishable-key"
SUPABASE_KEY="your-server-side-database-key"
SUPABASE_JWT_SECRET="your-jwt-secret-if-using-hs256-tokens"
AUTH_REDIRECT_URL="http://localhost:8501"
```

For Streamlit, create or update `frontend/.streamlit/secrets.toml`. TOML values must be quoted strings.

```toml
SUPABASE_URL = "https://your-project-ref.supabase.co"
SUPABASE_ANON_KEY = "your-supabase-anon-or-publishable-key"
AUTH_REDIRECT_URL = "http://localhost:8501"

[backend]
url = "http://localhost:8000"
```

Keep `.env` and `secrets.toml` out of version control. Do not put the Supabase server-side key in frontend code or share it publicly. The frontend needs the anon/publishable key. The backend uses the root environment settings for token verification and database operations.

### 🔑 Configure Google Sign-In

1. In Google Cloud, create a **Web application** OAuth client.
2. Add the Supabase OAuth callback URL shown in Supabase under **Authentication → Providers → Google** to Google’s **Authorized redirect URIs**. It usually has the form `https://<project-ref>.supabase.co/auth/v1/callback`.
3. Add the Google client ID and client secret to **Supabase → Authentication → Providers → Google**, then enable the provider.
4. Add `http://localhost:8501` to **Supabase → Authentication → URL Configuration → Redirect URLs** for local development.

The Google redirect URI is Supabase’s callback URL. The app return URL is configured in Supabase’s redirect allow list and in `AUTH_REDIRECT_URL`.

## 🚀 Run Locally

Start the FastAPI backend from the project root in one terminal.

```powershell
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

Start the Streamlit frontend from the project root in a second terminal.

```powershell
streamlit run frontend/streamlit_app.py
```

Open `http://localhost:8501`. The API root and interactive documentation are available at `http://localhost:8000/` and `http://localhost:8000/docs`.

## 🔌 API Endpoints

Protected endpoints require `Authorization: Bearer <supabase_access_token>`.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/v1/analyze-resume` | Analyze an uploaded resume and optional job description |
| `GET` | `/api/v1/health` | Check backend/model readiness |
| `GET` | `/api/v1/history` | List the signed-in user’s saved analyses |
| `DELETE` | `/api/v1/history/{analysis_id}` | Delete one of the user’s saved analyses |
| `POST` | `/api/v1/generate-pdf` | Generate a PDF from an analysis result |
| `GET` | `/api/v1/history/{analysis_id}/pdf` | Generate a PDF for a saved analysis |

## 🛠️ Troubleshooting

- **Supabase appears unconfigured:** check that `frontend/.streamlit/secrets.toml` uses valid TOML with quoted values and includes `SUPABASE_URL` and `SUPABASE_ANON_KEY`. Restart Streamlit after editing settings.
- **Backend says auth is not configured:** check the root `.env` for `SUPABASE_URL` and restart FastAPI. The backend also reads the frontend secrets file for local configuration.
- **Google OAuth says the code verifier is missing:** restart Streamlit and begin a fresh Google sign-in. The callback code from a failed attempt cannot be reused.
- **Resume upload fails with `libmagic`:** the parser uses file signatures and DOCX contents, so it does not require native `libmagic`.
- **PDF export cannot load `libgobject-2.0-0`:** install GTK on Windows and expose its `bin` folder to the backend process, or run the backend in a Linux environment with WeasyPrint’s required system libraries.
- **Groq returns model not found:** check `backend/services/groq_parser.py` for the configured model ID and confirm that the Groq project key has access to that model.

## 🛡️ Privacy and Limitations

Resume and job-description text is sent to Groq for structured parsing. Avoid uploading information you do not want processed by that service. Results are automated suggestions and should be reviewed for accuracy. Scanned image-only PDFs may not yield extractable text because OCR is not implemented in the current parser.

## 📜 License

No license file is currently included. Add a `LICENSE` file before redistributing the project if you want to grant reuse rights.
