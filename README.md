# AssessIQ

AI-powered competitive examination assessment and performance analytics platform.

**Tagline:** Test Your Preparation. Understand Your Performance. Improve Your Potential.

## Repository Structure

```
assessiq/
├── frontend/          # Next.js App Router (TypeScript, Tailwind, shadcn/ui)
├── backend/           # FastAPI (Python 3.12, SQLAlchemy 2.0, Alembic)
├── infrastructure/    # Docker, compose, nginx
├── docs/              # PRD, architecture, DB design, API spec, roadmap, progress
├── scripts/           # seed and dev helpers
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

## Technology Stack

**Frontend:** Next.js App Router, TypeScript (strict), Tailwind CSS, shadcn/ui, Lucide icons, Recharts, React Hook Form, Zod, TanStack Query.

**Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, PostgreSQL, JWT, Argon2.

**AI/Data:** Provider-independent LLM service layer, structured JSON outputs, RAG, pgvector, Pandas/NumPy, Celery + Redis.

**Testing:** Pytest, HTTPX, Playwright, TypeScript type checking, ESLint.

## Getting Started

### Prerequisites
- Node.js >= 18 (recommended 20 LTS)
- Python 3.12
- PostgreSQL 15+ (or Docker)
- Redis (for Celery)

### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env   # fill in required values
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
```

API docs: http://localhost:8000/docs

`UVICORN_WORKERS` controls the number of worker processes (default 2 in the bundled
scripts). Each worker shares the database through a bounded connection pool.

### Frontend
```bash
cd frontend
npm install
cp ../.env.example .env.local   # fill in required values
npm run dev
```

App: http://localhost:3000

### Docker Compose
```bash
docker compose up --build
```

## Concurrency and multi-user sessions

- **Independent tabs.** Auth tokens live in `sessionStorage`, so every browser tab keeps its
  own signed-in user. Signing in as a different account in a second tab does not affect the
  first tab, and signing out only ends that tab's session.
- **Silent refresh.** Access tokens last 15 minutes; the frontend refreshes them automatically
  with the per-tab refresh token and retries the request, so active sessions are not dropped.
- **Concurrent requests.** The API runs multiple uvicorn workers behind a pooled database
  connection; SQLite uses WAL journaling plus a 30s busy timeout so readers never block and
  writers queue instead of failing. Momentary lock contention returns HTTP 503 with
  `Retry-After` rather than a crash.
- **Production.** Point `DATABASE_URL` at PostgreSQL (pool size via `DB_POOL_SIZE`,
  `DB_MAX_OVERFLOW`, `DB_POOL_TIMEOUT`) and raise `UVICORN_WORKERS` to match available CPUs.
  Authentication is stateless JWT, so any worker can serve any session. Development currently
  uses a Neon PostgreSQL database; SQLite remains supported for tests and offline work.

## Environment

See `.env.example` for required variables. Never commit `.env` files or secrets.

## Documentation

- `docs/PRD.md` — product requirements
- `docs/ARCHITECTURE.md` — system architecture
- `docs/DATABASE_DESIGN.md` — schema design
- `docs/API_SPECIFICATION.md` — REST API reference
- `docs/IMPLEMENTATION_ROADMAP.md` — phased delivery plan
- `docs/PROGRESS.md` — development status tracker

## GitHub Workflow

Work is delivered phase by phase. Each phase is implemented, tested, documented, committed, and pushed before the next begins. A phase is complete only when its changes are successfully pushed to the configured GitHub remote.

No `.env`, secrets, or credentials are ever committed.
