# Contributing to SahaayakSeva

Thank you for your interest in contributing to SahaayakSeva! This project helps India's 1.4 million Community Health Workers deliver better healthcare and nutrition services through AI-powered tools.

## Code of Conduct

We are committed to providing a welcoming and inclusive experience for everyone. By participating in this project, you agree to:
- Be respectful and considerate in all interactions
- Accept constructive criticism gracefully
- Focus on what is best for the community and end users (Community Health Workers)
- Show empathy towards other contributors

Unacceptable behavior includes harassment, trolling, personal attacks, and publishing others' private information. Report violations by opening a confidential issue or contacting the maintainers directly.

## How to Report Bugs

1. **Search existing issues** first to avoid duplicates.
2. Open a new issue with the **Bug Report** label and include:
   - Steps to reproduce the problem
   - Expected behavior vs. actual behavior
   - Screenshots or error logs if applicable
   - Your environment (OS, Python version, Node.js version, browser)
3. For security vulnerabilities, **do not open a public issue**. Email the maintainers directly.

## How to Suggest Features

1. Open an issue with the **Feature Request** label.
2. Describe:
   - The problem this feature solves
   - Who benefits (Community Health Workers, supervisors, administrators)
   - Proposed implementation approach (optional)
3. Feature requests related to Community Health Worker workflows, Indian government schemes, or offline-first functionality are especially welcome.

## Development Setup

### Prerequisites
- Python 3.12+
- Node.js 18+ and npm
- Git

### Backend Setup

```bash
cd backend
python -m venv ../.venv

# Linux/macOS
source ../.venv/bin/activate

# Windows
..\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# Run the server
uvicorn main:app --reload --host 127.0.0.1 --port 8005
```

### Frontend Setup

```bash
cd frontend
npm install
cp .env.local.example .env.local
# Ensure NEXT_PUBLIC_API_URL=http://localhost:8005

npm run dev
```

### Verify Everything Works

- Backend health check: `http://localhost:8005/api/health`
- Interactive API docs: `http://localhost:8005/docs`
- Frontend: `http://localhost:3006`

## Code Style Guidelines

### Python (Backend)

- Follow PEP 8 conventions.
- Use type hints for function signatures.
- Keep route handlers thin — business logic goes in `utils/` modules.
- Always use `_sanitize_external()` before passing user input to AI prompts.
- Always use parameterized queries (`?` placeholders) — never interpolate user input into SQL.
- Call `log_action()` for every create, update, and delete operation.
- Never import `openai` directly in routers — use the shared client from `utils/ai.py`.
- No ORM — use raw `sqlite3` via `get_db()` from `database.py`.

### TypeScript (Frontend)

- Use functional components with hooks.
- Never use raw `fetch` — use the API helpers from `src/lib/api.ts`.
- Never hardcode English strings in JSX — use `t("key")` and add keys to locale files.
- Keep components focused and composable.
- Use TypeScript strict mode — avoid `any` types where possible.

## Pull Request Guidelines

1. **Branch from `main`** and give your branch a descriptive name:
   - `feature/offline-visit-sync`
   - `fix/growth-classification-edge-case`
   - `docs/api-endpoint-examples`

2. **Keep PRs focused** — one feature or fix per PR.

3. **Write a clear description** that includes:
   - What the PR does and why
   - How to test the changes
   - Screenshots for UI changes

4. **Ensure all existing tests pass** before submitting:
   ```bash
   cd backend
   pytest
   ```

5. **Follow the existing code patterns** — consistency matters more than personal preference.

6. **Do not commit** `.env`, `sahaayakseva.db`, `node_modules/`, `__pycache__/`, or uploaded files.

## Testing Requirements

- **Backend**: Write pytest tests for new routes and utility functions. Place tests in `backend/tests/`.
- Test both success cases and error cases (400, 404, etc.).
- AI-dependent tests should degrade gracefully when `OPENAI_API_KEY` is not set.
- Database tests should use a fresh in-memory SQLite database or clean up after themselves.

Run the test suite:
```bash
cd backend
pytest -v
```

## Translation Contribution Guide

SahaayakSeva supports 13 Indian languages. Translation contributions are highly valued.

### How to Add or Update Translations

1. Locale files are in `frontend/src/locales/`. Each language has its own file:
   - `en.ts` (English — source of truth)
   - `hi.ts` (Hindi)
   - `bn.ts` (Bengali)
   - `ta.ts` (Tamil)
   - `te.ts` (Telugu)
   - `mr.ts` (Marathi)
   - `gu.ts` (Gujarati)
   - `kn.ts` (Kannada)
   - `ml.ts` (Malayalam)
   - `pa.ts` (Punjabi)
   - `asm.ts` (Assamese)
   - `od.ts` (Odia)

2. **Adding a new key**: Add the key and English value to `en.ts` first, then add translations to all other locale files.

3. **Fixing a translation**: Edit the relevant locale file directly. If you are a native speaker, your corrections are especially welcome.

4. **Translation guidelines**:
   - Use terminology familiar to Community Health Workers and rural communities.
   - Keep medical/nutrition terms simple and widely understood.
   - Maintain consistency with government scheme names (use official translations where available).
   - Test that translated strings fit in the UI without overflow or truncation.

5. **Using translations in code**: Always use `t("key")` from `useTranslation()`. Never hardcode display strings.

## Questions?

If you have questions about contributing, open a Discussion or reach out to the maintainers. We are happy to help you get started.
