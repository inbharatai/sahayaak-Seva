<div align="center">

<svg xmlns="http://www.w3.org/2000/svg" width="800" height="200" viewBox="0 0 800 200">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" style="stop-color:#059669" />
      <stop offset="100%" style="stop-color:#047857" />
    </linearGradient>
    <linearGradient id="accent" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" style="stop-color:#34d399;stop-opacity:0.3" />
      <stop offset="100%" style="stop-color:#6ee7b7;stop-opacity:0.1" />
    </linearGradient>
  </defs>
  <rect width="800" height="200" rx="16" fill="url(#bg)" />
  <circle cx="90" cy="100" r="60" fill="url(#accent)" />
  <circle cx="710" cy="100" r="80" fill="url(#accent)" />
  <circle cx="400" cy="180" r="120" fill="url(#accent)" />
  <rect x="60" y="85" width="4" height="30" rx="2" fill="#6ee7b7" opacity="0.5" />
  <rect x="72" y="75" width="4" height="50" rx="2" fill="#6ee7b7" opacity="0.4" />
  <rect x="84" y="80" width="4" height="40" rx="2" fill="#6ee7b7" opacity="0.5" />
  <rect x="712" y="80" width="4" height="40" rx="2" fill="#6ee7b7" opacity="0.4" />
  <rect x="724" y="70" width="4" height="60" rx="2" fill="#6ee7b7" opacity="0.5" />
  <rect x="736" y="85" width="4" height="30" rx="2" fill="#6ee7b7" opacity="0.4" />
  <text x="400" y="95" text-anchor="middle" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="52" font-weight="700" fill="#ffffff" letter-spacing="2">Sahaayak Seva</text>
  <text x="400" y="135" text-anchor="middle" font-family="Noto Sans Devanagari, Segoe UI, sans-serif" font-size="28" fill="#d1fae5" letter-spacing="4">&#x0938;&#x0939;&#x093E;&#x092F;&#x0915; &#x0938;&#x0947;&#x0935;&#x093E;</text>
  <text x="400" y="170" text-anchor="middle" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="14" fill="#a7f3d0" letter-spacing="6">AI-POWERED FIELD ASSISTANT FOR ANGANWADI WORKERS</text>
</svg>

<br />

[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js_14-000000?style=for-the-badge&logo=next.js&logoColor=white)](https://nextjs.org)
[![GPT-4o](https://img.shields.io/badge/GPT--4o--mini-412991?style=for-the-badge&logo=openai&logoColor=white)](https://openai.com)
[![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white)](https://www.typescriptlang.org)
[![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)](https://tailwindcss.com)
[![License](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)](LICENSE)
[![Languages](https://img.shields.io/badge/Languages-13-orange?style=for-the-badge)](#supported-languages)

<br />

**Sahaayak Seva empowers India's 1.4 million Anganwadi workers with an AI field assistant that speaks their language.** From tracking child growth using WHO standards to scanning Aadhaar cards and surfacing government scheme eligibility, it replaces paper registers with a single offline-capable app -- built for low-bandwidth, high-impact environments across all 13 major Indian languages.

[Getting Started](#getting-started) | [Features](#features) | [API Reference](#api-reference) | [Architecture](#architecture) | [Contributing](#contributing)

</div>

---

## Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [API Reference](#api-reference)
- [Supported Languages](#supported-languages)
- [Deployment](#deployment)
- [Contributing](#contributing)
- [License](#license)

---

## Features

| Feature | Description | Key Details |
|:--------|:------------|:------------|
| **Child Growth Monitoring** | WHO weight-for-age classification for children 0-72 months | Auto-alerts for underweight children; visual AI screening from photos |
| **Maternal Health Tracking** | Risk assessment for pregnant and lactating mothers | Flags high-risk pregnancies based on age, history, and checkup frequency |
| **AI Chat Assistant** | Context-aware Q&A on health, nutrition, and government programs | GPT-4o-mini with persistent memory across sessions |
| **Document Scanner** | Extract text from Aadhaar, ration cards, health records | Tesseract OCR (10 languages) + GPT-4o Vision for field identification |
| **Government Schemes** | Six major schemes: POSHAN, PMMVY, JSY, PMAY, ICDS, JSSK | AI-enriched search using live `.gov.in` web results |
| **Nutrition Advisor** | Tailored dietary guidance by category | Covers infants, toddlers, pregnant, and lactating mothers; vegetarian options |
| **News Feed** | Dual-tab feed: general news and government Seva notifications | Multilingual, state-aware, scored by trust, freshness, and locality |
| **Voice I/O** | Speech-to-text and text-to-speech for hands-free operation | Whisper / VOSK (STT) and gTTS / Piper (TTS) |
| **Translation** | Full UI and content translation across 13 Indian languages | Three modes: literal, natural, and formal |
| **Notes and Reminders** | Field notes with browser notifications and iCalendar export | Searchable, shareable, offline-capable |
| **Reports and Visits** | Log field visits, generate reports, view dashboard statistics | Aggregate views for supervisors and auditors |
| **Offline / PWA** | Queue actions offline, auto-sync on reconnect | Service worker caching and push notifications; installable on any device |
| **WhatsApp Sharing** | Share notes, reports, and scanned documents | Native share sheet integration and WhatsApp click-to-chat |

---

## Architecture

```
                          +-----------------------------------------+
                          |         Client (Browser / PWA)          |
                          |  Next.js 14  |  React 18  |  TypeScript |
                          |  Tailwind CSS | 13 Locales | SW + Cache |
                          +-------------------+---------------------+
                                              |
                                        REST API (JSON)
                                              |
                          +-------------------v---------------------+
                          |           FastAPI Backend (Python)       |
                          |  11 Routers  |  Pydantic v2  |  SQLite  |
                          +------+----------------+---------+-------+
                                 |                |         |
                  +--------------+--+    +--------+---+  +--+-----------+
                  |  AI Services    |    | External   |  | Local        |
                  |                 |    | APIs       |  | Fallbacks    |
                  |  OpenAI GPT-4o  |    |            |  |              |
                  |  Whisper (STT)  |    | Serper     |  | Tesseract    |
                  |  Vision (OCR)   |    | Supabase   |  | VOSK (STT)   |
                  |                 |    | (optional) |  | Piper (TTS)  |
                  +-----------------+    +------------+  | gTTS         |
                                                         +--------------+
                                              |
                                   +----------v----------+
                                   |   SQLite Database    |
                                   |   11 Tables | WAL    |
                                   +---------------------+
```

Every AI feature degrades gracefully when API keys are absent. Child/mother tracking, notes, reminders, reports, offline nutrition guides, and the scheme database work without any external service.

---

## Tech Stack

| Layer | Technology | Purpose |
|:------|:-----------|:--------|
| **Frontend** | Next.js 14, React 18, TypeScript, Tailwind CSS | Responsive PWA with offline support |
| **Backend** | FastAPI, Pydantic v2, Uvicorn | High-performance async REST API |
| **Database** | SQLite with WAL mode | Zero-config embedded database (upgradeable to PostgreSQL) |
| **AI Engine** | OpenAI GPT-4o-mini | Chat, translation, nutrition advice, vision analysis |
| **OCR** | Tesseract (10 languages) + GPT-4o Vision | Document text extraction and field identification |
| **Voice** | Whisper / VOSK (STT), gTTS / Piper (TTS) | Multilingual voice input and output |
| **Authentication** | Supabase (optional) | JWT-based auth; app works fully without it |
| **Search** | Serper API (optional) | Live web enrichment for schemes and news |

---

## Project Structure

```
SahaayakSeva/
|
+-- backend/
|   +-- main.py                    # FastAPI app, CORS, router mounting
|   +-- database.py                # SQLite setup, schema, migrations
|   +-- models.py                  # Pydantic request/response models
|   +-- requirements.txt           # Python dependencies
|   +-- routers/
|   |   +-- chat.py                # AI chat + memory management
|   |   +-- children.py            # Child CRUD + growth + visual screening
|   |   +-- mothers.py             # Mother CRUD + risk + visual screening
|   |   +-- notes.py               # Notes + reminders + iCal export
|   |   +-- nutrition.py           # AI nutrition advice + offline guides
|   |   +-- schemes.py             # Government scheme lookup + web search
|   |   +-- reports.py             # Visits + reports + dashboard stats
|   |   +-- ocr.py                 # Document scan + AI analysis
|   |   +-- translation.py         # Multilingual translation
|   |   +-- voice.py               # STT + TTS + voice Q&A
|   |   +-- news.py                # Multilingual news feed
|   +-- utils/
|       +-- ai.py                  # OpenAI client, vision, safety
|       +-- growth.py              # WHO growth classification logic
|       +-- audit.py               # Action audit logging
|       +-- news_router.py         # News scoring, caching, fallback
|
+-- frontend/
|   +-- package.json
|   +-- next.config.js             # Standalone output, strict mode
|   +-- tailwind.config.js         # Custom seva color theme
|   +-- public/
|   |   +-- manifest.json          # PWA manifest
|   |   +-- sw.js                  # Service worker
|   |   +-- icons/                 # App icons (192, 512)
|   +-- src/
|       +-- app/
|       |   +-- layout.tsx         # Root layout (auth, i18n, sidebar)
|       |   +-- page.tsx           # Landing page
|       |   +-- auth/              # Authentication
|       |   +-- dashboard/         # Stats dashboard
|       |   +-- chat/              # AI assistant
|       |   +-- children/          # Child management
|       |   +-- mothers/           # Mother management
|       |   +-- nutrition/         # Nutrition guides
|       |   +-- schemes/           # Government schemes
|       |   +-- news/              # News and Seva feed
|       |   +-- scanner/           # Document scanner
|       |   +-- reports/           # Reports and visits
|       |   +-- settings/          # App settings
|       +-- components/            # Reusable UI components
|       +-- hooks/                 # Custom React hooks
|       +-- lib/                   # API client, i18n, sharing, offline
|       +-- locales/               # 13 language translation files
|
+-- scripts/                       # Utility and deployment scripts
+-- LICENSE
+-- README.md
```

---

## Getting Started

### Prerequisites

| Requirement | Version | Notes |
|:------------|:--------|:------|
| Python | 3.10+ (3.12 recommended) | Backend runtime |
| Node.js | 18+ LTS | Frontend runtime |
| Tesseract OCR | 4.x+ | Required for document text extraction |

**Installing Tesseract:**

| Platform | Command |
|:---------|:--------|
| Windows | [Download installer](https://github.com/UB-Mannheim/tesseract/wiki) |
| macOS | `brew install tesseract` |
| Ubuntu/Debian | `sudo apt install tesseract-ocr tesseract-ocr-hin tesseract-ocr-tam` |

### Installation

**1. Clone the repository**

```bash
git clone https://github.com/your-username/SahaayakSeva.git
cd SahaayakSeva
```

**2. Set up the backend**

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

**3. Set up the frontend**

```bash
cd frontend
npm install
```

### Environment Variables

**Backend** -- copy the template and configure:

```bash
cp backend/.env.example backend/.env
```

| Variable | Required | Purpose |
|:---------|:---------|:--------|
| `OPENAI_API_KEY` | For AI features | Chat, vision, translation, nutrition advice |
| `SERPER_API_KEY` | Optional | Live web search for schemes and news |
| `SUPABASE_URL` | Optional | User authentication |
| `SUPABASE_ANON_KEY` | Optional | User authentication |
| `SUPABASE_SERVICE_KEY` | Optional | Server-side auth operations |
| `DATABASE_URL` | Optional | Defaults to local SQLite; set PostgreSQL URL for production |

> **Without `OPENAI_API_KEY`:** Child/mother tracking, notes, reminders, reports, offline nutrition guides, and the scheme database remain fully functional. Only AI chat, vision analysis, and AI-powered translations require this key.

**Frontend** -- copy the template:

```bash
cp frontend/.env.local.example frontend/.env.local
```

| Variable | Required | Purpose |
|:---------|:---------|:--------|
| `NEXT_PUBLIC_API_URL` | Yes | Backend URL (default: `http://localhost:8001`) |
| `NEXT_PUBLIC_SUPABASE_URL` | Optional | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | Optional | Supabase anonymous key |

### Running the App

**Start the backend** (from `backend/`):

```bash
python main.py
```

**Start the frontend** (from `frontend/`):

```bash
npm run dev
```

**Verify the setup:**

| Service | URL |
|:--------|:----|
| Frontend | http://localhost:3006 |
| Backend API | http://localhost:8001 |
| Swagger UI (API Docs) | http://localhost:8001/docs |
| Health Check | http://localhost:8001/api/health |

---

## API Reference

The backend exposes **57 REST endpoints** across **11 routers**. Full interactive documentation is available at `/docs` (Swagger UI) when the server is running.

### Chat

| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `POST` | `/api/chat/` | Send a message and receive an AI response |
| `GET` | `/api/chat/history` | Retrieve conversation history |
| `POST` | `/api/chat/memory` | Store a personal fact in memory |
| `GET` | `/api/chat/memory/search` | Vector search over stored memories |

### Children

| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `GET` | `/api/children/` | List all registered children |
| `POST` | `/api/children/` | Register a new child |
| `GET` | `/api/children/{id}` | Get child details |
| `PUT` | `/api/children/{id}` | Update child record |
| `DELETE` | `/api/children/{id}` | Delete child record |
| `POST` | `/api/children/{id}/visual-screening` | AI visual health screening from photo |
| `GET` | `/api/children/stats/summary` | Aggregate growth statistics |

### Mothers

| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `GET` | `/api/mothers/` | List all registered mothers |
| `POST` | `/api/mothers/` | Register a new mother |
| `GET` | `/api/mothers/{id}` | Get mother details |
| `PUT` | `/api/mothers/{id}` | Update mother record |
| `DELETE` | `/api/mothers/{id}` | Delete mother record |
| `POST` | `/api/mothers/{id}/visual-screening` | AI visual health screening from photo |
| `GET` | `/api/mothers/alerts/active` | Get active alerts for high-risk cases |

### Notes and Reminders

| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `GET` | `/api/notes/` | List notes (supports `?q=` full-text search) |
| `POST` | `/api/notes/` | Create a note |
| `PUT` | `/api/notes/{id}` | Update a note |
| `DELETE` | `/api/notes/{id}` | Delete a note |
| `POST` | `/api/notes/summarize` | AI summary of all notes |
| `GET` | `/api/notes/reminders` | List reminders |
| `POST` | `/api/notes/reminders` | Create a reminder |
| `PUT` | `/api/notes/reminders/{id}` | Update a reminder |
| `DELETE` | `/api/notes/reminders/{id}` | Delete a reminder |
| `GET` | `/api/notes/reminders/{id}/ical` | Download iCalendar (.ics) file |
| `POST` | `/api/notes/reminders/check` | Check for pending notifications |

### Nutrition

| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `POST` | `/api/nutrition/advice` | Get AI-generated nutrition advice |
| `GET` | `/api/nutrition/categories` | List nutrition categories |
| `GET` | `/api/nutrition/quick-guides` | Offline-ready nutrition quick guides |

### Government Schemes

| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `GET` | `/api/schemes/` | List all schemes |
| `POST` | `/api/schemes/query` | AI-powered scheme search with web enrichment |
| `GET` | `/api/schemes/{id}` | Get scheme details |

### Reports and Visits

| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `GET` | `/api/reports/visits` | List field visits |
| `POST` | `/api/reports/visits` | Log a field visit |
| `PUT` | `/api/reports/visits/{id}` | Update a visit |
| `DELETE` | `/api/reports/visits/{id}` | Delete a visit |
| `GET` | `/api/reports/` | List generated reports |
| `POST` | `/api/reports/` | Generate a new report |
| `GET` | `/api/reports/dashboard` | Dashboard aggregate statistics |

### OCR (Document Scanner)

| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `POST` | `/api/ocr/scan` | Upload and scan a document (image or PDF) |
| `GET` | `/api/ocr/documents` | List scanned documents |
| `GET` | `/api/ocr/documents/{id}` | Get scan details |
| `DELETE` | `/api/ocr/documents/{id}` | Delete a scanned document |
| `GET` | `/api/ocr/documents/{id}/download` | Download original file |
| `POST` | `/api/ocr/documents/{id}/reanalyze` | Re-run AI analysis |

### Translation

| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `POST` | `/api/translation/translate` | Translate text between languages |
| `GET` | `/api/translation/languages` | List supported languages |

### Voice

| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `POST` | `/api/voice/transcribe` | Audio file to text (STT) |
| `POST` | `/api/voice/speak` | Text to audio (TTS) |
| `POST` | `/api/voice/qa` | Voice question and answer (STT + AI + TTS) |

### News

| Method | Endpoint | Description |
|:-------|:---------|:------------|
| `GET` | `/api/news/feed` | Get news feed (filterable by lang, state, category, tab) |
| `GET` | `/api/news/categories` | List news categories |
| `POST` | `/api/news/clear-cache` | Clear the news cache |

---

## Supported Languages

The full UI and all translation features support **13 Indian languages**:

| Code | Language | Native Name | Script |
|:-----|:---------|:------------|:-------|
| `en` | English | English | Latin |
| `hi` | Hindi | हिन्दी | Devanagari |
| `bn` | Bengali | বাংলা | Bengali |
| `ta` | Tamil | தமிழ் | Tamil |
| `te` | Telugu | తెలుగు | Telugu |
| `mr` | Marathi | मराठी | Devanagari |
| `gu` | Gujarati | ગુજરાતી | Gujarati |
| `kn` | Kannada | ಕನ್ನಡ | Kannada |
| `ml` | Malayalam | മലയാളം | Malayalam |
| `pa` | Punjabi | ਪੰਜਾਬੀ | Gurmukhi |
| `as` | Assamese | অসমীয়া | Assamese |
| `or` | Odia | ଓଡ଼ିଆ | Odia |
| `ur` | Urdu | اردو | Nastaliq |

**OCR support (Tesseract):** English, Hindi, Tamil, Telugu, Kannada, Malayalam, Marathi, Gujarati, Bengali, and Punjabi.

---

## Deployment

### Production Build

**Frontend:**

```bash
cd frontend
npm run build
npm start
```

Next.js `standalone` output mode produces a minimal deployment bundle.

**Backend:**

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8001 --workers 4
```

### Production Considerations

| Concern | Recommendation |
|:--------|:---------------|
| **Database** | SQLite works for single-instance deployments. Override `DATABASE_URL` with PostgreSQL for multi-instance setups. |
| **CORS** | Update the origins list in `backend/main.py` to include your production domain. |
| **HTTPS** | Terminate TLS with a reverse proxy (Nginx, Caddy, or a cloud load balancer). |
| **File uploads** | Scanned documents are stored in `backend/uploads/`. Ensure this directory persists across deploys. |
| **Process management** | Use systemd, Docker, or a cloud platform to keep processes running. |
| **Monitoring** | All endpoints return structured JSON errors. Integrate with your logging/alerting stack. |

### Docker (Example)

```dockerfile
# Backend
FROM python:3.12-slim
WORKDIR /app
COPY backend/ .
RUN pip install --no-cache-dir -r requirements.txt
RUN apt-get update && apt-get install -y tesseract-ocr && rm -rf /var/lib/apt/lists/*
EXPOSE 8001
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
```

```dockerfile
# Frontend
FROM node:18-alpine
WORKDIR /app
COPY frontend/ .
RUN npm ci && npm run build
EXPOSE 3006
CMD ["npm", "start"]
```

---

## Contributing

Contributions are welcome. To get started:

1. **Fork** the repository
2. **Create a branch** for your feature or fix:
   ```bash
   git checkout -b feature/your-feature-name
   ```
3. **Make your changes** and test locally
4. **Commit** with a clear message:
   ```bash
   git commit -m "Add: brief description of change"
   ```
5. **Push** and open a **Pull Request**

### Guidelines

- Follow existing code style and conventions
- Add translations for any new user-facing strings (all 13 locales)
- Test both backend endpoints (`/docs`) and frontend build before submitting
- Keep PRs focused -- one feature or fix per PR
- All AI interactions must go through `utils/ai.py`, never import OpenAI directly in routers
- Use parameterized queries for all database operations (no ORM)
- Use the `t()` i18n function for all user-facing strings in the frontend

---

## License

This project is licensed under the [MIT License](LICENSE).

---

<div align="center">

<br />

<svg xmlns="http://www.w3.org/2000/svg" width="400" height="50" viewBox="0 0 400 50">
  <defs>
    <linearGradient id="footerGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" style="stop-color:#059669" />
      <stop offset="100%" style="stop-color:#047857" />
    </linearGradient>
  </defs>
  <rect width="400" height="50" rx="8" fill="url(#footerGrad)" />
  <text x="200" y="32" text-anchor="middle" font-family="Segoe UI, Helvetica, Arial, sans-serif" font-size="16" font-weight="600" fill="#ffffff">Built for India's Anganwadi Workers</text>
</svg>

<br />

*Sahaayak Seva -- सहायक सेवा -- Helpful Service*

</div>
