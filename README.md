<div align="center">

<br/>

<!-- Hero Banner -->
<a href="https://github.com/inbharatai/RHCF-Seva">
<img src="docs/images/banner.svg" alt="Sahaayak Seva Banner" width="100%"/>
</a>

<br/><br/>

<!-- Animated Typing SVG -->
<a href="https://github.com/inbharatai/RHCF-Seva">
<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1000&color=059669&center=true&vCenter=true&repeat=true&width=1000&height=50&lines=AI+Field+Assistant+for+India's+1.4+Million+Community+Health+Workers" alt="Typing SVG" />
</a>

<br/><br/>

<!-- Built with Claude Code -->
[![Built with Claude Code](https://img.shields.io/badge/Built_with-Claude_Code-6B4FBB?style=for-the-badge&logo=anthropic&logoColor=white)](https://claude.ai/claude-code)

<br/>

<!-- Badge Row 1 -->
[![Private](https://img.shields.io/badge/Private_Enterprise_Repo-FF0000?style=for-the-badge&logo=github&logoColor=white)]()
[![Version](https://img.shields.io/badge/v3.3.0-059669?style=for-the-badge&label=version)](https://github.com/inbharatai/RHCF-Seva/releases)
[![Build](https://img.shields.io/badge/passing-047857?style=for-the-badge&logo=github-actions&logoColor=white&label=build)]()
[![License](https://img.shields.io/badge/MIT-000080?style=for-the-badge&label=license)](LICENSE)

<br/>

<!-- Tech badges row -->
![Python](https://img.shields.io/badge/Python_3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js_14-000000?style=flat-square&logo=next.js&logoColor=white)
![React](https://img.shields.io/badge/React_18-61DAFB?style=flat-square&logo=react&logoColor=black)
![GPT-4o](https://img.shields.io/badge/GPT--4o_Vision-412991?style=flat-square&logo=openai&logoColor=white)
![Sarvam AI](https://img.shields.io/badge/Sarvam_AI-FF9933?style=flat-square&logoColor=white)
![Claude](https://img.shields.io/badge/Claude-6B4FBB?style=flat-square&logo=anthropic&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-3FCF8E?style=flat-square&logo=supabase&logoColor=white)
![APScheduler](https://img.shields.io/badge/APScheduler-FF6B35?style=flat-square)
![CalDAV](https://img.shields.io/badge/CalDAV-4285F4?style=flat-square&logo=googlecalendar&logoColor=white)

<br/>

[**Get Started**](#-quick-start) &nbsp;&middot;&nbsp; [**Features**](#-features) &nbsp;&middot;&nbsp; [**Architecture**](#%EF%B8%8F-architecture) &nbsp;&middot;&nbsp; [**API Docs**](#-api-reference) &nbsp;&middot;&nbsp; [**Deploy**](#-deployment) &nbsp;&middot;&nbsp; [**Contributing**](#-contributing)

</div>

<br/>

<!-- Capsule Render Divider -->
<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## What is Sahaayak Seva?

**Sahaayak Seva** (&#2360;&#2361;&#2366;&#2351;&#2325; &#2360;&#2375;&#2357;&#2366; -- *"Helpful Service"* in Hindi) is an AI-powered field assistant designed for **India's 1.4 million Community Health Workers**. It combines child growth monitoring, maternal health tracking, AI chat, voice I/O, document scanning, visual health screening, a patient media vault, government scheme lookup, nutrition guidance, and multilingual workflows -- built for low-bandwidth, high-impact environments with a shipped UI in **English, Hindi, and Bengali**.

<div align="center">

> *"Replacing paper registers with AI that speaks your language."*

</div>

**Hybrid AI architecture:**
- **Sarvam AI** (India-first) -- TTS via Bulbul v3, STT via Saaras v3, Translation via Mayura v1. Purpose-built for Indian languages with low latency and high accuracy.
- **OpenAI GPT-4o** -- Document OCR (Vision), visual health screening, chat reasoning, nutrition advice, and scheme lookups.
- **Offline-first** -- Child/mother tracking, notes, reminders, reports, and nutrition guides work fully without any API key.

**Database:** Supports both **PostgreSQL** (via `DATABASE_URL` -- used on Railway) and **SQLite** (local development fallback). All routers use the same parameterized SQL regardless of engine.

**Ethical guardrails:** X-ray and ultrasound uploads are stored with mandatory doctor review, and the app does not present them as final AI diagnosis. AI health responses always include safety disclaimers.

**Scope boundary:** MVP supports images, PDFs, and videos. DICOM is intentionally deferred.

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## Features

<div align="center">

<img src="docs/images/features.svg" alt="Sahaayak Seva Features" width="100%"/>

</div>

<br/>

<details>
<summary><b>Full Feature List -- 14 capabilities (click to expand)</b></summary>

<br/>

| Feature | Description | Key Details |
|:--------|:------------|:------------|
| **Child Growth Monitoring** | WHO weight-for-age classification for children 0-72 months | Auto-alerts for underweight children; visual AI screening from photos |
| **Maternal Health Tracking** | Risk assessment for pregnant and lactating mothers | Flags high-risk pregnancies based on age, history, and checkup frequency |
| **AI Visual Health Screening** | Camera-based anomaly detection for children and mothers | Detects signs of malnutrition, anaemia, skin conditions, oedema, eye problems; auto-creates urgent reminders for high-risk findings |
| **Patient Media & Imaging Vault** | Patient-linked storage for images, PDFs, videos, and imaging records | Reuses existing document storage path, supports doctor review, and can add reviewed media summaries into reports |
| **AI Chat Assistant** | Context-aware Q&A on health, nutrition, and government programs | GPT-4o with persistent memory across sessions |
| **GPT-4o Vision Document Scanner** | Extract text from Aadhaar, ration cards, health records, prescriptions | GPT-4o Vision OCR with auto-category detection, image preprocessing, multilingual script support |
| **Government Schemes** | Six major schemes: POSHAN, PMMVY, JSY, PMAY, ICDS, JSSK | AI-enriched search using live `.gov.in` web results |
| **Nutrition Advisor** | Tailored dietary guidance by category | Covers infants, toddlers, pregnant, and lactating mothers; vegetarian options |
| **News Feed** | Dual-tab feed: general news and government Seva notifications | Multilingual, state-aware, scored by trust, freshness, and locality |
| **Voice I/O** | Speech-to-text and text-to-speech for hands-free operation | Sarvam Bulbul v3 (TTS), Saaras v3 (STT) with gTTS/VOSK fallback; Read Aloud on chat |
| **Translation** | Full UI and content translation across 13 Indian languages | Sarvam Mayura v1 (primary), OpenAI fallback; three modes: literal, natural, formal |
| **Notes and Reminders** | Field notes with browser notifications and iCalendar export | Searchable, shareable, auto-generated for high-risk screenings |
| **Google Calendar Sync** | Auto-push reminders to Google Calendar via CalDAV | Uses Gmail App Password -- no OAuth required; syncs on reminder creation |
| **Smart Notifications** | Email + web push alerts when reminders are due | APScheduler polls every minute; email confirmation on creation + due-date alerts |
| **Reports and Visits** | Log field visits, generate reports, view dashboard statistics | Aggregate views for supervisors and auditors |
| **Offline Support** | PWA with service worker and request queuing | Works without internet; syncs when connection returns |
| **WhatsApp Sharing** | Share notes, reports, and scanned documents | Native share sheet integration and WhatsApp click-to-chat |

</details>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## At a Glance

<div align="center">

<table>
<tr>
<td align="center"><h3>70+</h3><sub>API Endpoints</sub></td>
<td align="center"><h3>13</h3><sub>Languages</sub></td>
<td align="center"><h3>20</h3><sub>Routers</sub></td>
<td align="center"><h3>12</h3><sub>Nav Items</sub></td>
<td align="center"><h3>10</h3><sub>Security Layers</sub></td>
<td align="center"><h3>6</h3><sub>Gov Schemes</sub></td>
</tr>
</table>

<br/>

**v3.3 Released** &nbsp;&middot;&nbsp; **Patient-Centric Workflow** &nbsp;&middot;&nbsp; **PostgreSQL + SQLite** &nbsp;&middot;&nbsp; **Railway + Render Deploy** &nbsp;&middot;&nbsp; **Streamlined Navigation**

</div>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## Screenshots & Demo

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

### Multilingual — Hindi Interface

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

## What's New in v3.3

| Upgrade | Before | After |
|:--------|:-------|:------|
| **Streamlined Navigation** | Transcribe & Field Form pages in sidebar | **Removed** -- voice transcription still available inline in Prescription and Survey workflows |
| **Field Survey Module Removed** | Separate `field_survey_responses` table, `/api/field-survey/` endpoints | **Replaced by Patient Encounters** -- `patient_encounters` table linked to patients via `patient_id` |
| **PostgreSQL + SQLite** | SQLite only | **Dual engine** -- PostgreSQL via `DATABASE_URL` (production), SQLite fallback (local dev) |
| **Railway Deployment** | Render only | **Railway CI/CD** via GitHub Actions with `--path-as-root` monorepo support |
| **Daily Summary Fixed** | Queried deleted `field_survey_responses` table | Uses `patient_encounters` for field activity aggregation |
| **Partial Updates** | PUT endpoints required all fields (422 on missing fields) | **`ChildUpdate`/`MotherUpdate` models** -- only sent fields are changed |

<details>
<summary><b>v3.2 Changes (click to expand)</b></summary>

| Upgrade | Before | After |
|:--------|:-------|:------|
| **Patient-Centric Navigation** | 14 pages scattered across NGO Workflows, Field Data, Resources | **12 focused nav items** -- Patients is the center; clean two-section layout |
| **Patient Encounters** | Field Form saved to a separate `field_survey_responses` table, disconnected from patients | **`patient_encounters` table** -- every field visit is linked to a patient via `patient_id`, enabling longitudinal history |
| **Create-With-Encounter API** | No way to create patient + visit data in one call | **`POST /api/patients/create-with-encounter`** -- voice-fill creates a patient and their first encounter atomically |
| **Analytics Dashboard** | Simple stat cards (children, mothers, visits) | **8 KPI cards** + patient type distribution + follow-up status + vitals summary + village coverage + recent activity |
| **Encounter CRUD** | No way to manage visit records per patient | **Full CRUD** at `/api/patients/{id}/encounters` -- list, create, read, update, delete |
| **Analytics Endpoints** | No analytics beyond basic dashboard stats | **`/api/analytics/dashboard`**, **`/patient-trends`**, **`/vitals`**, **`/worker-performance`** -- deterministic SQL, no AI hallucination |
| **Dashboard UX** | "NGO Workflows" with 5 cards | **"Today's Field Work"** with 4 patient-centric actions: Add Patient, Record Visit, Scan Document, Create Prescription |

</details>

<details>
<summary><b>v3.1 Changes (click to expand)</b></summary>

| Upgrade | Before | After |
|:--------|:-------|:------|
| **Patient Media & Imaging Vault** | OCR and imaging lived as disconnected document actions | **Patient-linked media vault** -- images, PDFs, videos, doctor review status, and report handoff inside patient profiles |
| **Google Calendar Sync** | Manual iCal export only | **Auto CalDAV sync** -- reminders push to Google Calendar on creation, no OAuth |
| **Due-Date Notifications** | Browser notifications only | **Email + Web Push** -- APScheduler polls every minute, sends email and push when due |
| **Reminder Creation Alerts** | Silent creation | **Instant email confirmation** when a reminder is created |
| **Calendar Settings UI** | Not available | **Settings page card** -- connect/disconnect Google Calendar with Gmail App Password |
| **Notification Architecture** | Client-side only | **Server-side APScheduler** with graceful degradation if not installed |

</details>

<details>
<summary><b>v3.0 Changes (click to expand)</b></summary>

| Upgrade | Before | After |
|:--------|:-------|:------|
| **Text-to-Speech** | OpenAI tts-1-hd (English-centric) | **Sarvam Bulbul v3** -- natural Indian-language voices across 11 languages |
| **Speech-to-Text** | OpenAI Whisper-1 | **Sarvam Saaras v3** -- optimized for Indian speech with auto language detection |
| **Translation** | OpenAI GPT-4o-mini (generic LLM) | **Sarvam Mayura v1** -- purpose-built Indian language translation with formal/colloquial modes |
| **Architecture** | Single AI provider (OpenAI) | **Hybrid** -- Sarvam AI for speech/translation, OpenAI for reasoning/vision |
| **Fallback Chain** | OpenAI or nothing | **Graceful** -- Sarvam → gTTS/VOSK/OpenAI fallback on every path |
| **Landing Page** | No technology branding | **Sarvam AI technology partner section** with capability cards |
| **Latency** | Global API roundtrip | **India-optimized** -- Sarvam APIs serve from Indian infrastructure |

</details>

<details>
<summary><b>v2.0 Changes (click to expand)</b></summary>

| Upgrade | Before | After |
|:--------|:-------|:------|
| **OCR Engine** | Tesseract (local, English-heavy) | GPT-4o Vision -- reads all Indian scripts, handwritten text, stamps, and watermarks |
| **Image Preprocessing** | Manual resize only | Auto EXIF rotation, contrast/sharpness boost, resolution optimization |
| **PDF Scanning** | Text extraction only | PyMuPDF page rendering at 2x resolution + GPT-4o Vision for scanned PDFs |
| **Auto-Category Detection** | User must select document type | AI identifies document type on first pass, re-runs with specialized prompt |
| **Visual Health Screening** | Not available | Camera-based anomaly detection -- malnutrition, anaemia, skin conditions, oedema |
| **Screening Intelligence** | N/A | Subject-specific sign checklists (child vs. mother), auto-reminders for high-risk |
| **Deployment** | Local only | Render Blueprint (render.yaml) for one-click cloud deployment |
| **Configurable Storage** | Hardcoded paths | `SAHAAYAK_DB_PATH` and `SAHAAYAK_UPLOAD_DIR` env vars for cloud storage |

</details>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## Architecture

<div align="center">

<img src="docs/images/architecture.svg" alt="System Architecture" width="100%"/>

</div>

<br/>

**Key design decisions:**

| Decision | Reason |
|:---------|:-------|
| **No ORM** | Intentional raw SQL (works identically on PostgreSQL and SQLite) for minimal dependencies and full control |
| **AI via `utils/ai.py` + `utils/sarvam.py`** | All AI calls go through dedicated modules -- routers never import AI clients directly |
| **Sarvam AI for Speech & Translation** | India-first TTS (Bulbul v3), STT (Saaras v3), Translation (Mayura v1) with graceful fallbacks |
| **GPT-4o Vision as sole OCR** | Reads all Indian scripts, handwritten text, and degraded documents |
| **CalDAV for Calendar** | Google Calendar sync uses Gmail App Password via CalDAV -- no OAuth complexity |
| **APScheduler for Notifications** | Background scheduler polls reminders every minute for email + push delivery |
| **WHO Growth Engine** | Built-in weight-for-age classification using official WHO reference data |
| **Parameterized Queries** | All SQL uses parameterized inputs -- no string interpolation, ever |
| **Magic-Byte Validation** | File uploads validated by content bytes, not client-reported MIME headers |
| **PostgreSQL + SQLite dual engine** | Set `DATABASE_URL` for PostgreSQL (production), omit it for SQLite (local dev) |

<br/>

<details>
<summary><b>Full Project Structure (click to expand)</b></summary>

<br/>

```
RHCF-Seva/
|
+-- backend/
|   +-- main.py                    # FastAPI app, CORS, security middleware, rate limiting
|   +-- database.py                # PostgreSQL/SQLite setup, schema, migrations
|   +-- models.py                  # Pydantic request/response models
|   +-- requirements.txt           # Python dependencies
|   +-- routers/
|   |   +-- chat.py                # AI chat + memory management
|   |   +-- children.py            # Child CRUD + growth + visual screening
|   |   +-- mothers.py             # Mother CRUD + risk assessment + visual screening
|   |   +-- patients.py            # Unified patient CRUD + visual screening + media vault + prescriptions
|   |   +-- encounters.py          # Patient encounter CRUD + create-with-encounter
|   |   +-- analytics.py           # Analytics dashboard + patient trends + vitals + worker performance
|   |   +-- notes.py               # Notes + reminders + iCal export + calendar sync
|   |   +-- nutrition.py           # AI nutrition advice + guides
|   |   +-- schemes.py             # Government scheme lookup + web search
|   |   +-- reports.py             # Visits + reports + dashboard stats + daily summary
|   |   +-- ocr.py                 # GPT-4o Vision scanner + auto-category detection
|   |   +-- translation.py         # Multilingual translation
|   |   +-- voice.py               # STT + TTS + voice Q&A + long-form transcription
|   |   +-- news.py                # Multilingual news feed
|   |   +-- calendar.py            # Google Calendar CalDAV sync
|   |   +-- email.py               # Gmail IMAP/SMTP integration
|   |   +-- push.py                # Web push notifications (VAPID)
|   |   +-- alerts.py              # Pending alerts aggregator
|   |   +-- tasks.py                # Task management
|   |   +-- fhir.py                 # FHIR-compliant data export
|   +-- utils/
|       +-- ai.py                  # OpenAI client, GPT-4o Vision, health screening, preprocessing
|       +-- sarvam.py              # Sarvam AI: Bulbul TTS, Saaras STT, Mayura Translation
|       +-- calendar.py            # CalDAV utility (Google Calendar via Gmail App Password)
|       +-- growth.py              # WHO growth classification logic
|       +-- audit.py               # Action audit logging
|       +-- email_reader.py        # Gmail IMAP read + SMTP send
|       +-- push.py                # Web push broadcast utility
|       +-- news_router.py         # News scoring, caching, fallback
|
+-- frontend/
|   +-- package.json
|   +-- next.config.js             # Standalone output, strict mode
|   +-- tailwind.config.js         # Custom seva color theme
|   +-- public/
|   |   +-- manifest.json          # PWA manifest
|   |   +-- sw.js                  # Service worker for offline support
|   |   +-- icons/                 # App icons (192, 512)
|   +-- src/
|       +-- app/
|       |   +-- layout.tsx         # Root layout (auth, i18n, sidebar)
|       |   +-- page.tsx           # Landing page
|       |   +-- auth/              # Authentication
|       |   +-- dashboard/         # Analytics dashboard with KPIs, vitals, village coverage
|       |   +-- chat/              # AI assistant
|       |   +-- patients/          # Unified patient module (child/mother/adult/elderly)
|       |   +-- prescription/       # Prescription workflow (voice transcription built in)
|       |   +-- scanner/           # Document scanner
|       |   +-- survey/            # Survey & feedback (voice transcription built in)
|       |   +-- reports/           # Reports and visits
|       |   +-- tasks/             # Task management
|       |   +-- email/             # Email integration
|       |   +-- nutrition/         # Nutrition guides
|       |   +-- audit/             # Audit logs
|       |   +-- settings/          # App settings
|       |   +-- feedback/          # Feedback (deep link, not in sidebar)
|       +-- components/            # Reusable UI components
|       +-- hooks/                 # Custom React hooks
|       +-- lib/                   # API client, i18n, offline, media, PDF
|       +-- locales/               # 3 locale files (en, hi, bn)
|
+-- .github/workflows/deploy.yml   # Railway CI/CD (auto-deploy on push to main)
+-- render.yaml                    # Render Blueprint -- one-click cloud deploy
+-- CLAUDE.md                      # AI assistant project context
+-- LICENSE
+-- README.md
```

</details>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## Quick Start

> [!TIP]
> **Prerequisites:** Python 3.10+ (3.12 recommended) &middot; Node.js 18+ LTS

### One-Command Setup

<table>
<tr>
<td width="50%">

**macOS / Linux**
```bash
git clone https://github.com/inbharatai/RHCF-Seva.git
cd RHCF-Seva
chmod +x setup.sh && ./setup.sh
```

</td>
<td width="50%">

**Windows (PowerShell)**
```powershell
git clone https://github.com/inbharatai/RHCF-Seva.git
cd RHCF-Seva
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
git clone https://github.com/inbharatai/RHCF-Seva.git && cd RHCF-Seva

# 2. Backend
cd backend
python -m venv ../.venv && source ../.venv/bin/activate   # Windows: ..\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env                                      # then add your OPENAI_API_KEY

# 3. Frontend (new terminal)
cd frontend && npm install
cp .env.local.example .env.local                          # set NEXT_PUBLIC_API_URL=http://localhost:8005
```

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
| Swagger | [`http://localhost:8005/docs`](http://localhost:8005/docs) | **Interactive API Docs** |
| Health | [`http://localhost:8005/api/health`](http://localhost:8005/api/health) | **Health Check** |

</div>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## AI-Powered Capabilities

### GPT-4o Vision Document Scanner

The document scanner uses **GPT-4o Vision as the sole OCR engine** -- no Tesseract dependency. It reads printed text, handwritten notes, stamps, watermarks, and degraded documents across all Indian scripts.

**How it works:**
1. **Upload** -- image or PDF via camera or file picker
2. **Preprocess** -- auto EXIF rotation, contrast/sharpness enhancement, resolution optimization
3. **First pass** -- GPT-4o Vision extracts all text and identifies document type
4. **Auto-detect** -- if uploaded as "general", AI identifies the category (Aadhaar, ration card, health record, birth certificate, scheme form)
5. **Specialized re-run** -- re-analyzes with category-specific prompt for richer field extraction
6. **Structured output** -- returns typed JSON with all extracted fields, scheme eligibility, and worker action items

**Supported document types:** Aadhaar Card &middot; Ration Card &middot; Health/MCP Card &middot; Birth Certificate &middot; Scheme Application Form &middot; Prescriptions &middot; Lab Reports &middot; General Documents

**PDF support:** Text-based PDFs use pypdf extraction followed by GPT-4o analysis. Scanned PDFs render via PyMuPDF at 2x resolution and then use GPT-4o Vision.

### Visual Health Screening

Point the camera at a child or mother -- GPT-4o Vision analyzes the photo for visible health indicators.

**For children:** Visible wasting, distended belly, pallor, skin conditions, eye problems (Bitot's spots), hair discolouration (kwashiorkor), oedema, oral signs, hygiene indicators

**For mothers:** Anaemia signs (pale conjunctiva/nails), oedema (pre-eclampsia), jaundice, thyroid swelling, nutritional status, posture/mobility concerns

**Safety built in:**
- Returns `low` / `moderate` / `high` risk classification
- Always includes disclaimer: *"This is not a diagnosis; consult qualified doctor/ANM/PHC"*
- Auto-creates urgent 15-minute follow-up reminder for high-risk findings
- Refuses to analyze document photos -- asks for actual person photos
- Output in any of the 13 supported languages

### Voice-First Workflows

Voice transcription is built directly into the **Prescription** and **Survey** workflows -- no separate page needed:

1. **Record** audio in any Indian language (Sarvam Saaras v3)
2. **Transcribe** automatically with speaker diarization support
3. **Extract** structured data from transcript (prescription draft, survey Q&A, feedback sentiment)
4. **Review & edit** before saving -- confidence indicators flag uncertain fields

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
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite_Fallback-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic_v2-E92063?style=for-the-badge&logo=pydantic&logoColor=white)
![APScheduler](https://img.shields.io/badge/APScheduler-FF6B35?style=for-the-badge)
![CalDAV](https://img.shields.io/badge/CalDAV_(Google_Calendar)-4285F4?style=for-the-badge&logo=googlecalendar&logoColor=white)

### AI, Speech & Vision
![Sarvam AI](https://img.shields.io/badge/Sarvam_AI-FF9933?style=for-the-badge&logoColor=white)
![Bulbul TTS](https://img.shields.io/badge/Bulbul_v3_(TTS)-138808?style=for-the-badge)
![Saaras STT](https://img.shields.io/badge/Saaras_v3_(STT)-1D4ED8?style=for-the-badge)
![Mayura](https://img.shields.io/badge/Mayura_v1_(Translate)-6B21A8?style=for-the-badge)
![GPT-4o](https://img.shields.io/badge/GPT--4o-412991?style=for-the-badge&logo=openai&logoColor=white)
![GPT-4o Vision](https://img.shields.io/badge/GPT--4o_Vision-412991?style=for-the-badge&logo=openai&logoColor=white)
![PyMuPDF](https://img.shields.io/badge/PyMuPDF-2E8B57?style=for-the-badge)
![Pillow](https://img.shields.io/badge/Pillow-3776AB?style=for-the-badge)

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
</table>

<br/>

**UI locales shipped:** English, Hindi, Bengali (3 locale files)

**AI language support:** All 13 languages via Sarvam AI (TTS/STT/Translation) and OpenAI (chat/OCR)

**Translation Quality Modes:** &nbsp; `Literal` &middot; `Natural` &middot; `Formal`

**GPT-4o Vision OCR:** Reads all 12 scripts including handwritten text, stamps, and degraded documents

</div>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## API Reference

> [!NOTE]
> Full interactive API docs at [`/docs`](http://localhost:8005/docs) (Swagger UI) when running locally. The backend exposes **70+ REST endpoints** across **20 routers**.

<details>
<summary><b>Complete API -- 20 Domains (click to expand)</b></summary>

<br/>

| Domain | Key Endpoints | Description |
|:-------|:-------------|:------------|
| **Chat** | `POST /api/chat/` &middot; `GET/POST/DELETE /api/chat/memory` | AI conversation with persistent memory context |
| **Patients** | `GET/POST/PUT/DELETE /api/patients/` &middot; `POST .../visual-screening` &middot; `GET .../stats/summary` &middot; `GET .../alerts/all` | Unified patient module (child/mother/adult/elderly) |
| **Patient Encounters** | `GET/POST /api/patients/{id}/encounters` &middot; `GET/PUT/DELETE .../{eid}` &middot; `POST /api/patients/create-with-encounter` | Field visit records linked to patients -- longitudinal encounter history |
| **Analytics** | `GET /api/analytics/dashboard` &middot; `GET .../patient-trends` &middot; `GET .../vitals` &middot; `GET .../worker-performance` | KPIs, patient distribution, visit trends, vitals, village coverage, follow-ups |
| **Children** | `GET/POST/PUT/DELETE /api/children/` &middot; `POST .../assess-growth` | Legacy child CRUD (backward compatible) |
| **Mothers** | `GET/POST/PUT/DELETE /api/mothers/` &middot; `GET .../alerts/all` | Legacy mother CRUD (backward compatible) |
| **Scanner** | `POST /api/ocr/scan` &middot; `GET/DELETE /api/ocr/documents` &middot; `POST .../analyze` | GPT-4o Vision OCR with auto-category detection |
| **Notes** | `GET/POST/PUT/DELETE /api/notes/` &middot; `GET/POST/PUT/DELETE .../reminders` &middot; `GET .../ical` | Field notes, reminders with iCal export |
| **Nutrition** | `POST /api/nutrition/advice` &middot; `GET .../categories` &middot; `GET .../quick-guide/{category}` | AI nutrition advice + offline quick guides |
| **Schemes** | `GET /api/schemes/list` &middot; `POST .../info` &middot; `GET .../info/{id}` | Government scheme lookup with AI-enriched search |
| **Reports** | `GET/POST/DELETE /api/reports/visits` &middot; `GET/POST/DELETE /api/reports/` &middot; `GET .../dashboard/stats` &middot; `GET .../daily-summary` | Field visits, reports, dashboard statistics, AI daily summary |
| **Voice** | `POST /api/voice/transcribe` &middot; `POST .../speak` &middot; `POST .../ask` &middot; `POST .../transcribe-long` | Sarvam Saaras STT, Bulbul TTS, voice Q&A, long-form transcription |
| **Translation** | `POST /api/translation/` &middot; `GET .../languages` | Sarvam Mayura translation (12 languages) |
| **Calendar** | `GET/POST/DELETE /api/calendar/credentials` &middot; `GET/POST/DELETE /api/calendar/events` &middot; `GET .../status` | Google Calendar sync via CalDAV |
| **Email** | `GET/POST/DELETE /api/email/credentials` &middot; `GET /api/email/inbox` &middot; `POST /api/email/send` &middot; `GET .../status` | Gmail IMAP/SMTP integration |
| **Push** | `POST /api/push/subscribe` &middot; `DELETE /api/push/subscribe` | Web push notifications (VAPID) |
| **Alerts** | `GET /api/alerts/pending` | Aggregated pending alerts |
| **Tasks** | `GET/POST/PUT/DELETE /api/tasks/` | Task management |
| **News** | `GET /api/news/feed` &middot; `GET .../categories` &middot; `DELETE .../cache` | Multilingual news & Seva feed |
| **FHIR** | `GET /api/fhir/...` | FHIR-compliant data export |

**Auth:** Routes require API key via `x-api-key` header when `SAHAAYAK_REQUIRE_API_KEY=true`. Health and root endpoints are always public.

</details>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## Security

<div align="center">

| | Layer | Details |
|:--:|:------|:--------|
| 1 | **API Key Auth** | Constant-time key comparison, configurable enforcement |
| 2 | **Prompt Injection Guard** | `_sanitize_external()` on every user input flowing into AI prompts |
| 3 | **Rate Limiting** | Configurable per-window throttling (default: 180 req/60s) |
| 4 | **Security Headers** | `X-Frame-Options: DENY` &middot; `nosniff` &middot; HSTS &middot; `Referrer-Policy` |
| 5 | **CORS** | Strict origin allowlist via `SAHAAYAK_CORS_ORIGINS` |
| 6 | **SQL Safety** | Parameterized queries everywhere -- no string interpolation |
| 7 | **Magic-Byte Validation** | File uploads validated by content bytes, not client-reported MIME |
| 8 | **Audit Logging** | `log_action()` on every create/update/delete operation |
| 9 | **Request Timeouts** | Timeout on all external API calls with retry logic |
| 10 | **Medical Disclaimers** | AI health responses include mandatory safety disclaimers |

</div>

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## Deployment

### Railway (CI/CD -- Recommended)

The repo includes a GitHub Actions workflow (`.github/workflows/deploy.yml`) that auto-deploys both services on every push to `main`.

```bash
# 1. Push to GitHub -- Railway deploys automatically
git push origin main

# 2. First-time setup: connect GitHub repo to Railway services
# 3. Set rootDirectory: backend/ → rhcf-seva-api, frontend/ → rhcf-seva-web
# 4. Set secrets: OPENAI_API_KEY, SARVAM_API_KEY, SAHAAYAK_API_KEY
# 5. Set DATABASE_URL for PostgreSQL
```

| Service | Runtime | Root Directory | Details |
|:--------|:--------|:---------------|:--------|
| `rhcf-seva-api` | Python 3.12 | `backend/` | FastAPI backend with PostgreSQL |
| `rhcf-seva-web` | Node 20 | `frontend/` | Next.js frontend (standalone build) |

**Monorepo note:** The deploy workflow uses `railway up . --path-as-root` to upload the full monorepo so `rootDirectory` settings resolve correctly.

<details>
<summary><b>Manual Railway CLI Deploy (click to expand)</b></summary>

```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Deploy backend (from project root)
railway up . --path-as-root --service rhcf-seva-api --environment production --detach

# Deploy frontend (from project root)
railway up . --path-as-root --service rhcf-seva-web --environment production --detach
```

</details>

### Render (Alternative)

The repo includes a [`render.yaml`](render.yaml) Blueprint for one-click deployment.

```bash
# 1. Push to GitHub
# 2. Go to render.com → New Blueprint Instance
# 3. Connect your repo -- Render auto-detects render.yaml
# 4. Set secrets: OPENAI_API_KEY, SARVAM_API_KEY, SAHAAYAK_API_KEY, NEXT_PUBLIC_API_KEY
# 5. Deploy
```

| Service | Runtime | Details |
|:--------|:--------|:--------|
| `rhcf-seva-api` | Python | FastAPI backend with 1 GB persistent disk at `/data` |
| `rhcf-seva-web` | Node | Next.js frontend (standalone build) |

The persistent disk stores your SQLite database and uploaded documents -- they survive redeployments.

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
| `OPENAI_API_KEY` | For AI | Chat, GPT-4o Vision OCR, visual screening, nutrition, schemes |
| `SARVAM_API_KEY` | For speech | TTS (Bulbul v3), STT (Saaras v3), Translation (Mayura v1) |
| `SARVAM_BASE_URL` | No | Sarvam API base URL (default: `https://api.sarvam.ai`) |
| `SARVAM_TTS_MODEL` | No | TTS model (default: `bulbul:v3`) |
| `SARVAM_STT_MODEL` | No | STT model (default: `saaras:v3`) |
| `SARVAM_TRANSLATE_MODEL` | No | Translation model (default: `mayura:v1`) |
| `SERPER_API_KEY` | No | Live web search for schemes and news |
| `DATABASE_URL` | Prod | PostgreSQL connection string (omit for SQLite) |
| `SAHAAYAK_API_KEY` | Prod | API key for protected routes |
| `SAHAAYAK_REQUIRE_API_KEY` | No | `true`/`false` -- enforce API key auth (default: false) |
| `SAHAAYAK_DB_PATH` | No | SQLite path (default: `backend/sahaayakseva.db`) |
| `SAHAAYAK_UPLOAD_DIR` | No | Upload directory (default: `backend/uploads/documents`) |
| `SAHAAYAK_CORS_ORIGINS` | No | Comma-separated allowed origins |
| `SAHAAYAK_RATE_LIMIT_WINDOW_SECONDS` | No | Rate limit window (default: 60) |
| `SAHAAYAK_RATE_LIMIT_MAX_REQUESTS` | No | Max requests per window (default: 180) |
| `SUPABASE_URL` | No | User authentication (leave blank for open mode) |
| `SUPABASE_ANON_KEY` | No | User authentication |
| `SUPABASE_SERVICE_KEY` | No | Server-side auth operations |

**Frontend** (`frontend/.env.local`):

| Variable | Required | Purpose |
|:---------|:--------:|:--------|
| `NEXT_PUBLIC_API_URL` | Yes | Backend URL (default: `http://localhost:8005`) |
| `NEXT_PUBLIC_API_KEY` | Prod | Must match `SAHAAYAK_API_KEY` on backend |
| `NEXT_PUBLIC_ALLOW_DEMO_MODE` | No | `true` = skip auth when Supabase is unconfigured |
| `NEXT_PUBLIC_SUPABASE_URL` | No | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | No | Supabase anonymous key |

> [!IMPORTANT]
> **Without API keys:** Child/mother tracking, notes, reminders, reports, nutrition guides, and the scheme database remain fully functional. AI chat, vision OCR, and visual screening require OpenAI. TTS, STT, and translation require Sarvam AI (with gTTS/VOSK/OpenAI fallbacks).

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
> **Project conventions:** No ORM (raw SQL) &middot; Never hardcode English strings (use `t()`) &middot; All AI calls through `utils/ai.py` or `utils/sarvam.py` &middot; Parameterized SQL queries only &middot; Audit every mutation with `log_action()` &middot; Magic-byte validation on file uploads &middot; Add translations for all shipped locales

<br/>

<img src="https://capsule-render.vercel.app/api?type=rect&color=gradient&customColorList=12,20,28&height=2&section=header" width="100%"/>

<br/>

## License

This project is licensed under the **MIT License** -- see the [LICENSE](LICENSE) file for details.

<br/>

---

<div align="center">

<br/>

<img src="frontend/public/icons/logo-namaste.svg" alt="Sahaayak Seva" width="48"/>

<br/>

**Built with love for Bharat by [InBharat AI](https://github.com/inbharatai)**

*Empowering India's 1.4 million Community Health Workers with AI in their own language*

<br/>

[![Star this repo](https://img.shields.io/github/stars/inbharatai/RHCF-Seva?style=for-the-badge&logo=github&label=Star%20RHCF-Seva&color=059669)](https://github.com/inbharatai/RHCF-Seva)

<br/>

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-000000?style=flat-square&logo=next.js&logoColor=white)
![React](https://img.shields.io/badge/React-61DAFB?style=flat-square&logo=react&logoColor=black)
![Sarvam AI](https://img.shields.io/badge/Sarvam_AI-FF9933?style=flat-square&logoColor=white)
![GPT-4o](https://img.shields.io/badge/GPT--4o-412991?style=flat-square&logo=openai&logoColor=white)
![Claude](https://img.shields.io/badge/Claude-6B4FBB?style=flat-square&logo=anthropic&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Tailwind](https://img.shields.io/badge/Tailwind-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)

<sub>If Sahaayak Seva helped you, give it a star -- it means the world to us!</sub>

<br/>

[![Built with Claude Code](https://img.shields.io/badge/Built_with-Claude_Code-6B4FBB?style=for-the-badge&logo=anthropic&logoColor=white)](https://claude.ai/claude-code)

</div>

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=12,20,28&height=100&section=footer" width="100%"/>