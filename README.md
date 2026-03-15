<div align="center">

<br/>

<!-- Hero Banner -->
<a href="https://github.com/inbharatai/SahaayakSeva">
<img src="docs/images/banner.svg" alt="Sahaayak Seva Banner" width="100%"/>
</a>

<br/><br/>

<!-- Animated Typing SVG -->
<a href="https://github.com/inbharatai/SahaayakSeva">
<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1000&color=059669&center=true&vCenter=true&repeat=true&width=1000&height=50&lines=AI+Field+Assistant+for+India's+Anganwadi+Workers" alt="Typing SVG" />
</a>

<br/><br/>

<!-- Built with Claude Code -->
[![Built with Claude Code](https://img.shields.io/badge/Built_with-Claude_Code-6B4FBB?style=for-the-badge&logo=anthropic&logoColor=white)](https://claude.ai/claude-code)

<br/>

<!-- Badge Row 1 -->
[![Version](https://img.shields.io/badge/v1.0.0-059669?style=for-the-badge&label=version)](https://github.com/inbharatai/SahaayakSeva/releases)
[![Build](https://img.shields.io/badge/passing-047857?style=for-the-badge&logo=github-actions&logoColor=white&label=build)]()
[![License](https://img.shields.io/badge/MIT-000080?style=for-the-badge&label=license)](LICENSE)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-059669?style=for-the-badge)](https://github.com/inbharatai/SahaayakSeva/pulls)

<br/>

<!-- Tech badges row -->
![Python](https://img.shields.io/badge/Python_3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js_14-000000?style=flat-square&logo=next.js&logoColor=white)
![React](https://img.shields.io/badge/React_18-61DAFB?style=flat-square&logo=react&logoColor=black)
![GPT](https://img.shields.io/badge/GPT-412991?style=flat-square&logo=openai&logoColor=white)
![Claude](https://img.shields.io/badge/Claude-6B4FBB?style=flat-square&logo=anthropic&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)

<br/>

[**Get Started**](#-quick-start) &nbsp;&middot;&nbsp; [**Features**](#-features) &nbsp;&middot;&nbsp; [**Architecture**](#%EF%B8%8F-architecture) &nbsp;&middot;&nbsp; [**API Docs**](#-api-reference) &nbsp;&middot;&nbsp; [**Contributing**](#-contributing)

</div>

<br/>

<!-- Capsule Render Divider -->
<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## What is Sahaayak Seva?

**Sahaayak Seva** (&#2360;&#2361;&#2366;&#2351;&#2325; &#2360;&#2375;&#2357;&#2366; -- *"Helpful Service"* in Hindi) is an AI-powered field assistant designed for **India's 1.4 million Anganwadi workers**. It combines child growth monitoring, maternal health tracking, AI chat, voice I/O, document scanning, government scheme lookup, nutrition guidance, and multilingual news -- built for low-bandwidth, high-impact environments across **13 Indian languages**.

<div align="center">

> *"Replacing paper registers with AI that speaks your language."*

</div>

Powered by GPT and Claude -- child/mother tracking, notes, reminders, reports, nutrition guides, and the scheme database work fully without any API key.

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## Features

<div align="center">

<img src="docs/images/features.svg" alt="Sahaayak Seva Features" width="100%"/>

</div>

<br/>

<details>
<summary><b>Full Feature List -- 12 capabilities (click to expand)</b></summary>

<br/>

| Feature | Description | Key Details |
|:--------|:------------|:------------|
| **Child Growth Monitoring** | WHO weight-for-age classification for children 0-72 months | Auto-alerts for underweight children; visual AI screening from photos |
| **Maternal Health Tracking** | Risk assessment for pregnant and lactating mothers | Flags high-risk pregnancies based on age, history, and checkup frequency |
| **AI Chat Assistant** | Context-aware Q&A on health, nutrition, and government programs | GPT with persistent memory across sessions |
| **Document Scanner** | Extract text from Aadhaar, ration cards, health records | Tesseract OCR (10 languages) + GPT Vision for field identification |
| **Government Schemes** | Six major schemes: POSHAN, PMMVY, JSY, PMAY, ICDS, JSSK | AI-enriched search using live `.gov.in` web results |
| **Nutrition Advisor** | Tailored dietary guidance by category | Covers infants, toddlers, pregnant, and lactating mothers; vegetarian options |
| **News Feed** | Dual-tab feed: general news and government Seva notifications | Multilingual, state-aware, scored by trust, freshness, and locality |
| **Voice I/O** | Speech-to-text and text-to-speech for hands-free operation | OpenAI `tts-1-hd` (primary), gTTS fallback; Whisper / VOSK (STT); 🔊 Read Aloud on chat |
| **Translation** | Full UI and content translation across 13 Indian languages | Three modes: literal, natural, and formal |
| **Notes and Reminders** | Field notes with browser notifications and iCalendar export | Searchable, shareable |
| **Reports and Visits** | Log field visits, generate reports, view dashboard statistics | Aggregate views for supervisors and auditors |
| **WhatsApp Sharing** | Share notes, reports, and scanned documents | Native share sheet integration and WhatsApp click-to-chat |

</details>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## At a Glance

<div align="center">

<table>
<tr>
<td align="center"><h3>57+</h3><sub>API Endpoints</sub></td>
<td align="center"><h3>13</h3><sub>Languages</sub></td>
<td align="center"><h3>11</h3><sub>Routers</sub></td>
<td align="center"><h3>12</h3><sub>App Pages</sub></td>
<td align="center"><h3>10</h3><sub>Security Layers</sub></td>
<td align="center"><h3>6</h3><sub>Gov Schemes</sub></td>
</tr>
</table>

<br/>

**v1.0 Released** &nbsp;&middot;&nbsp; **13 Indian Languages** &nbsp;&middot;&nbsp; **Security Audited** &nbsp;&middot;&nbsp; **WHO Growth Standards** &nbsp;&middot;&nbsp; **10-Script OCR** &nbsp;&middot;&nbsp; **Full Voice Pipeline**

</div>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## 📸 Screenshots & Demo

<div align="center">

### Landing Page
<img src="docs/images/landing-page.png" alt="Sahaayak Seva Landing Page" width="100%"/>

<br/>

### Dashboard
<img src="docs/images/dashboard.png" alt="Dashboard with child growth monitoring" width="100%"/>

<br/>

### AI Chat Assistant
<img src="docs/images/chat.png" alt="AI Chat with multilingual support and Read Aloud" width="100%"/>

<br/>

### Feature Highlights
<img src="docs/images/features.png" alt="Feature cards and field workflow" width="100%"/>

<br/>

### 🇮🇳 Multilingual — Hindi Interface

<table>
<tr>
<td width="50%"><img src="docs/images/dashboard-hindi.png" alt="Dashboard in Hindi"/></td>
<td width="50%"><img src="docs/images/chat-hindi.png" alt="Chat in Hindi"/></td>
</tr>
<tr>
<td align="center"><sub>Dashboard — डैशबोर्ड</sub></td>
<td align="center"><sub>AI Chat — एआई चैट</sub></td>
</tr>
</table>

</div>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## 🏗️ Architecture

<div align="center">

<img src="docs/images/architecture.svg" alt="System Architecture" width="100%"/>

</div>

<br/>

**Key design decisions:**

| Decision | Reason |
|:---------|:-------|
| **No ORM** | Intentional raw SQLite for minimal dependencies and full control |
| **AI via `utils/ai.py`** | All AI calls go through a single module -- routers never import AI clients directly |
| **WHO Growth Engine** | Built-in weight-for-age classification using official WHO reference data |
| **Parameterized Queries** | All SQL uses parameterized inputs -- no string interpolation, ever |

<br/>

<details>
<summary><b>Full Project Structure (click to expand)</b></summary>

<br/>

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
|   |   +-- nutrition.py           # AI nutrition advice + guides
|   |   +-- schemes.py             # Government scheme lookup + web search
|   |   +-- reports.py             # Visits + reports + dashboard stats
|   |   +-- ocr.py                 # Document scan + AI analysis
|   |   +-- translation.py         # Multilingual translation
|   |   +-- voice.py               # STT + TTS + voice Q&A
|   |   +-- news.py                # Multilingual news feed
|   +-- utils/
|       +-- ai.py                  # AI client, vision, safety
|       +-- growth.py              # WHO growth classification logic
|       +-- audit.py               # Action audit logging
|       +-- news_router.py         # News scoring, caching, fallback
|
+-- frontend/
|   +-- package.json
|   +-- next.config.js             # Standalone output, strict mode
|   +-- tailwind.config.js         # Custom seva color theme
|   +-- public/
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
|       +-- lib/                   # API client, i18n, sharing
|       +-- locales/               # 13 language translation files
|
+-- scripts/                       # Utility and deployment scripts
+-- LICENSE
+-- README.md
```

</details>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## Quick Start

> [!TIP]
> **Prerequisites:** Python 3.10+ (3.12 recommended) &middot; Node.js 18+ LTS &middot; Tesseract OCR 4.x+ *(required for document scanning)*

### One-Command Setup

<table>
<tr>
<td width="50%">

**macOS / Linux**
```bash
git clone https://github.com/inbharatai/SahaayakSeva.git
cd SahaayakSeva
chmod +x setup.sh && ./setup.sh
```

</td>
<td width="50%">

**Windows (PowerShell)**
```powershell
git clone https://github.com/inbharatai/SahaayakSeva.git
cd SahaayakSeva
.\setup.ps1
```

</td>
</tr>
</table>

<details>
<summary><b>Manual Setup (click to expand)</b></summary>

<br/>

```bash
# 1. Clone
git clone https://github.com/inbharatai/SahaayakSeva.git && cd SahaayakSeva

# 2. Backend
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                 # then add your API keys

# 3. Frontend (new terminal)
cd frontend && npm install
```

**Installing Tesseract:**

| Platform | Command |
|:---------|:--------|
| Windows | [Download installer](https://github.com/UB-Mannheim/tesseract/wiki) |
| macOS | `brew install tesseract` |
| Ubuntu/Debian | `sudo apt install tesseract-ocr tesseract-ocr-hin tesseract-ocr-tam` |

</details>

### Run

```bash
# Terminal 1 -- Backend
cd backend && python main.py

# Terminal 2 -- Frontend
cd frontend && npm run dev
```

<div align="center">

| | URL | Description |
|---|---|---|
| Frontend | [`http://localhost:3006`](http://localhost:3006) | **Application** |
| Swagger | [`http://localhost:8001/docs`](http://localhost:8001/docs) | **Interactive API Docs** |
| Health | [`http://localhost:8001/api/health`](http://localhost:8001/api/health) | **Health Check** |

</div>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## Tech Stack

<div align="center">

### Frontend
![Next.js](https://img.shields.io/badge/Next.js_14-000000?style=for-the-badge&logo=next.js&logoColor=white)
![React](https://img.shields.io/badge/React_18-61DAFB?style=for-the-badge&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-3FCF8E?style=for-the-badge&logo=supabase&logoColor=white)

### Backend
![Python](https://img.shields.io/badge/Python_3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite_(WAL)-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic_v2-E92063?style=for-the-badge&logo=pydantic&logoColor=white)
![JWT](https://img.shields.io/badge/JWT-000000?style=for-the-badge&logo=jsonwebtokens&logoColor=white)

### AI and ML
![GPT](https://img.shields.io/badge/GPT-412991?style=for-the-badge&logo=openai&logoColor=white)
![Claude](https://img.shields.io/badge/Claude-6B4FBB?style=for-the-badge&logo=anthropic&logoColor=white)
![Whisper](https://img.shields.io/badge/Whisper_(STT)-FF6F00?style=for-the-badge)
![Tesseract](https://img.shields.io/badge/Tesseract_OCR-4285F4?style=for-the-badge&logo=google&logoColor=white)
![Vosk](https://img.shields.io/badge/Vosk_(STT)-FF4444?style=for-the-badge)

</div>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## Supported Languages

<div align="center">

<table>
<tr>
<td align="center"><b>Language</b></td>
<td align="center"><b>Code</b></td>
<td align="center"><b>Script</b></td>
<td>&nbsp;&nbsp;&nbsp;</td>
<td align="center"><b>Language</b></td>
<td align="center"><b>Code</b></td>
<td align="center"><b>Script</b></td>
</tr>
<tr><td>English</td><td><code>en</code></td><td>Latin</td><td></td><td>Hindi &#2361;&#2367;&#2344;&#2381;&#2342;&#2368;</td><td><code>hi</code></td><td>Devanagari</td></tr>
<tr><td>Bengali &#2476;&#2494;&#2434;&#2482;&#2494;</td><td><code>bn</code></td><td>Bengali</td><td></td><td>Tamil &#2980;&#2990;&#2992;&#3007;&#2996;&#3021;</td><td><code>ta</code></td><td>Tamil</td></tr>
<tr><td>Telugu &#3108;&#3142;&#3122;&#3137;&#3095;&#3137;</td><td><code>te</code></td><td>Telugu</td><td></td><td>Marathi &#2350;&#2352;&#2366;&#2336;&#2368;</td><td><code>mr</code></td><td>Devanagari</td></tr>
<tr><td>Gujarati &#2711;&#2753;&#2716;&#2736;&#2750;&#2724;&#2752;</td><td><code>gu</code></td><td>Gujarati</td><td></td><td>Kannada &#3221;&#3240;&#3277;&#3240;&#3233;</td><td><code>kn</code></td><td>Kannada</td></tr>
<tr><td>Malayalam &#3374;&#3378;&#3375;&#3390;&#3379;&#3330;</td><td><code>ml</code></td><td>Malayalam</td><td></td><td>Punjabi &#2602;&#2672;&#2588;&#2622;&#2604;&#2624;</td><td><code>pa</code></td><td>Gurmukhi</td></tr>
<tr><td>Assamese &#2437;&#2488;&#2478;&#2496;&#2479;&#2492;&#2494;</td><td><code>as</code></td><td>Assamese</td><td></td><td>Odia &#2835;&#2849;&#2876;&#2879;&#2822;</td><td><code>or</code></td><td>Odia</td></tr>
<tr><td>Urdu &#1575;&#1585;&#1583;&#1608;</td><td><code>ur</code></td><td>Nastaliq</td><td></td><td></td><td></td><td></td></tr>
</table>

<br/>

**Translation Quality Modes:** &nbsp; `Literal` &nbsp;&middot;&nbsp; `Natural` &nbsp;&middot;&nbsp; `Formal`

**OCR Support (Tesseract):** English, Hindi, Tamil, Telugu, Kannada, Malayalam, Marathi, Gujarati, Bengali, Punjabi

</div>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## API Reference

> [!NOTE]
> Full interactive API docs at [`/docs`](http://localhost:8001/docs) (Swagger UI) when running locally. The backend exposes **57 REST endpoints** across **11 routers**.

<details>
<summary><b>11 API Domains &middot; 57+ Endpoints (click to expand)</b></summary>

<br/>

| | Domain | Key Endpoints | Description |
|:--|:-------|:---------|:------------|
| **Chat** | Chat | `POST /api/chat/` &middot; `GET /api/chat/history` &middot; `POST /api/chat/memory` &middot; `GET /api/chat/memory/search` | AI conversation with persistent vector memory and gov scheme search |
| **Children** | Children | `GET/POST/PUT/DELETE /api/children/` &middot; `POST .../visual-screening` &middot; `GET .../stats/summary` | Child registration, WHO growth tracking, AI visual screening |
| **Mothers** | Mothers | `GET/POST/PUT/DELETE /api/mothers/` &middot; `POST .../visual-screening` &middot; `GET .../alerts/active` | Mother registration, risk assessment, high-risk alerts |
| **Notes** | Notes | `GET/POST/PUT/DELETE /api/notes/` &middot; `POST .../summarize` | Field notes with AI summarization and full-text search |
| **Reminders** | Reminders | `GET/POST/PUT/DELETE /api/notes/reminders` &middot; `GET .../ical` &middot; `POST .../check` | Scheduled reminders with push notifications and iCal export |
| **Nutrition** | Nutrition | `POST /api/nutrition/advice` &middot; `GET .../categories` &middot; `GET .../quick-guides` | AI nutrition advice with quick guides |
| **Schemes** | Schemes | `GET /api/schemes/` &middot; `POST .../query` &middot; `GET .../{id}` | Government scheme lookup with AI-enriched web search |
| **Reports** | Reports | `GET/POST /api/reports/` &middot; `GET/POST/PUT/DELETE .../visits` &middot; `GET .../dashboard` | Field visits, report generation, dashboard statistics |
| **OCR** | Scanner | `POST /api/ocr/scan` &middot; `GET/DELETE .../documents` &middot; `POST .../reanalyze` | Document scanning with Tesseract + GPT Vision analysis |
| **Voice** | Voice | `POST /api/voice/transcribe` &middot; `POST .../speak` &middot; `POST .../qa` | Speech-to-text, text-to-speech, voice Q&A pipeline |
| **Translation** | Translation | `POST /api/translation/translate` &middot; `GET .../languages` | Multilingual text translation (public -- no auth required) |
| **News** | News | `GET /api/news/feed` &middot; `GET .../categories` &middot; `POST .../clear-cache` | State-wise categorized news with multilingual translation |

> **Auth:** Endpoints require Supabase JWT when `SUPABASE_URL` is configured. In dev mode (no Supabase vars), all endpoints are open.

</details>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## Security

<div align="center">

| | Layer | Details |
|:--:|:------|:--------|
| 1 | **Timing-Safe Auth** | Supabase JWT validation with constant-time comparison |
| 2 | **Prompt Injection Guard** | Multi-pattern regex detection on every chat-like route |
| 3 | **Rate Limiting** | Per-endpoint throttling on all mutation endpoints |
| 4 | **Security Headers** | `X-Frame-Options: DENY` &middot; `nosniff` &middot; HSTS &middot; `Referrer-Policy` |
| 5 | **CORS** | Strict origin allowlist, production domain lock |
| 6 | **SQL Safety** | Parameterized queries everywhere -- no string interpolation |
| 7 | **File Upload Validation** | Filename-only validation, directory separator rejection |
| 8 | **Audit Logging** | Action audit trail for all sensitive operations |
| 9 | **Connection Timeout** | Request-level timeouts on all external API calls |
| 10 | **Medical Disclaimers** | AI health responses include mandatory safety disclaimers |

</div>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## Environment Variables

<details>
<summary><b>Configuration Reference (click to expand)</b></summary>

<br/>

**Backend** (`backend/.env`):

| Variable | Required | Purpose |
|:---------|:--------:|:--------|
| `API_KEY` | For AI | Chat, vision, translation, nutrition advice |
| `SERPER_API_KEY` | No | Live web search for schemes and news |
| `SUPABASE_URL` | No | User authentication |
| `SUPABASE_ANON_KEY` | No | User authentication |
| `SUPABASE_SERVICE_KEY` | No | Server-side auth operations |
| `DATABASE_URL` | No | Defaults to local SQLite; set PostgreSQL URL for production |

**Frontend** (`frontend/.env.local`):

| Variable | Required | Purpose |
|:---------|:--------:|:--------|
| `NEXT_PUBLIC_API_URL` | Yes | Backend URL (default: `http://localhost:8001`) |
| `NEXT_PUBLIC_SUPABASE_URL` | No | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | No | Supabase anonymous key |

> [!IMPORTANT]
> **Without an AI API key:** Child/mother tracking, notes, reminders, reports, nutrition guides, and the scheme database remain fully functional. Only AI chat, vision analysis, and AI-powered translations require an API key.

</details>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## Contributing

<div align="center">

**We welcome contributions!** Whether it is a bug fix, new feature, or translation improvement.

</div>

<br/>

1. **Fork** the repository
2. **Branch** -- `git checkout -b feature/amazing-feature`
3. **Commit** -- `git commit -m 'Add amazing feature'`
4. **Push** -- `git push origin feature/amazing-feature`
5. **Open** a Pull Request

> [!NOTE]
> **Project conventions:** No ORM (raw SQLite) &middot; Never hardcode English strings (use `t()`) &middot; All AI calls through `utils/ai.py` &middot; Parameterized SQL queries only &middot; Add translations for all 13 locales &middot; Test backend (`/docs`) and frontend build before submitting

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## License

This project is licensed under the **MIT License** -- see the [LICENSE](LICENSE) file for details.

<br/>

---

<div align="center">

<br/>

<img src="frontend/public/icons/icon-192.svg" alt="Sahaayak Seva" width="48"/>

<br/>

**Built with love for Bharat by [InBharat AI](https://github.com/inbharatai)**

*Empowering India's 1.4 million Anganwadi workers with AI in their own language*

<br/>

[![Star this repo](https://img.shields.io/github/stars/inbharatai/SahaayakSeva?style=for-the-badge&logo=github&label=Star%20SahaayakSeva&color=059669)](https://github.com/inbharatai/SahaayakSeva)

<br/>

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-000000?style=flat-square&logo=next.js&logoColor=white)
![React](https://img.shields.io/badge/React-61DAFB?style=flat-square&logo=react&logoColor=black)
![GPT](https://img.shields.io/badge/GPT-412991?style=flat-square&logo=openai&logoColor=white)
![Claude](https://img.shields.io/badge/Claude-6B4FBB?style=flat-square&logo=anthropic&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)

<sub>If Sahaayak Seva helped you, give it a star -- it means the world to us!</sub>

<br/>

[![Built with Claude Code](https://img.shields.io/badge/Built_with-Claude_Code-6B4FBB?style=for-the-badge&logo=anthropic&logoColor=white)](https://claude.ai/claude-code)

</div>

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=12,20,28&height=100&section=footer" width="100%"/>
