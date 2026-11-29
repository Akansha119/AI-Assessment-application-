# AssessIQ Development Progress

## Status Conventions
- `planned` — not started
- `in_progress` — actively being implemented
- `implemented` — code written, not yet verified
- `tested` — implemented and verified by automated tests / manual API checks
- `completed` — implemented + tested + documented + committed + pushed

> Phase 1 and Phase 2 are **`completed`**: implemented, tested, documented, committed and
> pushed. Phase 2 was pushed as commit `c446f99` to `origin/assessiq-phase2` because the
> remote `develop` branch contains an unrelated history (a separate Phase 1+2 implementation
> with no merge base).

## Phase 1 — Foundation

| Feature | Status | Notes |
|---------|--------|-------|
| Repository & git init | completed | `/home/tarun/assessiq`, branch `develop` |
| PRD.md | completed | docs/PRD.md |
| ARCHITECTURE.md | completed | docs/ARCHITECTURE.md |
| DATABASE_DESIGN.md | completed | docs/DATABASE_DESIGN.md |
| API_SPECIFICATION.md | completed | docs/API_SPECIFICATION.md |
| IMPLEMENTATION_ROADMAP.md | completed | docs/IMPLEMENTATION_ROADMAP.md |
| README.md | completed | |
| .env.example / .gitignore / docker-compose.yml | completed | compose not runnable in this WSL env (no Docker) |
| Next.js frontend init | completed | App Router, TS strict, Tailwind, shadcn-style UI, auth pages |
| FastAPI backend init | completed | api/core/models/schemas/repositories/services + empty ai/analytics/tasks |
| requirements.txt (pinned) | completed | backend/requirements.txt |
| PostgreSQL + SQLAlchemy 2.0 + Alembic | tested | Three migrations: `100d7c8da84a_initial_schema.py`, `4f2a9c7d1b6e_soft_delete_aware_unique_indexes.py`, `8c1d5b7e2f90_exam_pattern_single_default.py`, all verified by upgrading a fresh SQLite DB from scratch; dev DB at head, `alembic check` clean. Local dev DB is SQLite (`backend/assessiq.db`); Postgres not installed in this environment |
| Identity models (users, roles, user_roles, user_exams) | tested | |
| Examination models (exams, patterns, subjects, exam_subjects, topics, syllabus_versions) | tested | |
| Authentication (JWT access + refresh, Argon2) + RBAC | tested | |
| Backend test suite | tested | `pytest`: **74 passed** (13 Phase 1 + 25 Phase 2 + 9 regression + 5 pagination + 22 Phase 3) |
| Lint/typecheck | tested | `tsc --noEmit` clean; `next lint` clean |

## Phase 2 — Examination Management

| Feature | Status | Notes |
|---------|--------|-------|
| Exam CRUD | completed | `GET/POST /exams`, `GET/PATCH/DELETE /exams/{id}` (PATCH added) |
| Exam pattern CRUD | completed | `/exam-patterns` (list/filter by `exam_id`, create, get, patch, delete); default flag kept unique per exam |
| Exam-subject mapping | completed | `/exam-subjects` (list/filter, create, get, patch weightage, delete); 409 on duplicate pair; response embeds subject ref |
| Syllabus versions | completed | `/syllabus-versions` (list, create, get, patch, delete, `POST /{id}/activate`); duplicate version per exam → 409; activating deactivates siblings |
| Subject management | completed | PATCH (409 duplicate code) + DELETE (soft-delete, cascades topic soft-deletion) |
| Topic hierarchy | completed | PATCH (cycle/parent-subject guards) + DELETE (409 when subtopics exist) + `GET /topics/{id}/children` |
| Admin RBAC enforcement | completed | All write endpoints require `administrator`; reads require authentication |
| Pagination + totals | completed | All list endpoints take `skip`/`limit` (`limit` 1–100, else 422) and return `X-Total-Count`; admin tables and exam-detail tabs have Previous/Next + rows-per-page controls, scoped counts for `exam_id`/`subject_id`/`parent_id` filters |
| Frontend: Admin layout & dashboard | completed | sidebar navigation, stats, quick links |
| Frontend: Exam management | completed | list, create, edit, deactivate, link to detail |
| Frontend: Exam detail | completed | `/admin/exams/[id]` with tabs: patterns, subject weightage, syllabus versions (full CRUD + activate) |
| Frontend: Subject management | completed | list, create, edit, delete |
| Frontend: Topic management | completed | subject selector, root/subtopic tree view, create with parent, edit, delete |
| Phase 2 backend tests | completed | 34 new tests across patterns, mappings, syllabus, subjects/topics, soft-delete uniqueness and default-pattern rules |
| Soft-delete-aware uniqueness | completed | Partial unique indexes (`WHERE deleted_at IS NULL`) on `users.email`, `roles.name`, `exams.code`, `subjects.code`; re-using a value after soft delete now succeeds (was HTTP 500). `IntegrityError` now maps to 409 instead of 500 |
| Single default pattern per exam | completed | Partial unique index `uq_exam_patterns_default_per_exam` on `exam_patterns (exam_id) WHERE is_default AND deleted_at IS NULL`; service clears the previous default before insert so the DB constraint is never hit in normal use. Migration also de-duplicates pre-existing defaults (keeps the newest) |

### Phase 2 verification evidence
- `cd backend && pytest -q` → **52 passed** (warnings are pre-existing deprecations).
- `cd frontend && npx tsc --noEmit` → exit 0.
- `cd frontend && npm run lint` → no warnings/errors.
- `alembic upgrade head` on a fresh DB (both migrations) → 10 tables, 0 column diffs vs
  `Base.metadata`; `alembic check` clean on both fresh and dev DBs.
- Soft-delete reuse verified on a **migration-created** DB: create → delete → re-create with the
  same subject/exam code returns 201; duplicate live codes still return 409. Confirmed live on
  the dev server as well (204 delete → 201 recreate → 409 duplicate).
- Default-pattern rule verified: (a) API path — creating a second default unsets the first and
  returns 201 (confirmed live on the dev server); (b) DB path — with the service check
  monkeypatched out, a second default is rejected with 409; (c) data migration — a DB with two
  existing defaults is de-duplicated to the newest one during `upgrade head`.
- 28-check end-to-end API smoke script against a **migration-created** DB (login, pattern
  defaults, duplicate mapping/syllabus conflicts, RBAC 403s, activate-syllabus switching,
  topic cycle/children guards, full cleanup) → 28/28 passed.
- Admin pages `/admin/exams`, `/admin/subjects`, `/admin/topics`, `/admin/exams/[id]` compile and
  return 200 from the dev server.
- Pagination verified live: `GET /exams?limit=2` → 1 item with `X-Total-Count: 1` and
  `Access-Control-Expose-Headers: X-Total-Count`; `GET /subjects?skip=1&limit=1` → 1 item,
  `X-Total-Count: 2`; `GET /users?limit=500` → 422.

### Known Phase 2 limitations
- `difficulty_distribution` is free-form text, not structured JSON.
- Topic parent dropdown lists only root topics from the current page (pagination trade-off).
- Dashboard "active" hints are computed from the first 100 rows; the headline totals use
  `X-Total-Count`.
- Exam list endpoint returns all exams to any authenticated user (no active-only filtering).
- No automated browser E2E yet (Playwright not installed; no Chromium in this environment).
- Subject/topic deletion is soft-delete; no restore/undelete UI. (Soft-deleted rows no longer
  block re-using their unique values.)
- Syllabus versions store `effective_from` as a string, not a date column.

## Phase 3 — Question Bank

| Feature | Status | Notes |
|---------|--------|-------|
| Source repository | tested | `sources` table + `/sources` CRUD (soft-delete/retire); duplicate title → 409 |
| Source versions & documents | tested | `/sources/{id}/versions`, `POST /sources/{id}/documents` (multipart, checksum de-dup); text files (.txt/.md/.csv/.json/.html) are extracted, chunked (~1200 chars) and embedded |
| Source chunks | tested | `GET /sources/{id}/chunks` with pagination + `X-Total-Count`; embeddings stored as JSON vectors |
| Question CRUD | tested | `/questions` (create draft with options + provenance), `PATCH /questions/{id}` only for draft/changes_requested, option rules per type |
| Immutable versioning | tested | `question_versions` append-only; published versions cannot be edited (409); new version via `POST /questions/{id}/versions` |
| Publication | tested | `POST /questions/{id}/publish` (admin) and approval decision with `publish=true`; previous versions become non-current |
| Student-safe reads | tested | `GET /questions` returns only published questions without `is_correct`/`explanation`; drafts 404 for students |
| Review workflow | tested | `POST /questions/{id}/submit` creates a pending review; `/question-reviews` queue (default `pending`, filters by exam), decisions approve/reject/request-changes, history |
| Duplicate detection | tested | Exact + normalized hashes, trigram Jaccard, semantic cosine (mock embeddings); scoped per exam; self-excluded; pre-create check via `POST /questions/duplicate-check?exam_id=` |
| Admin UI: questions | tested | `/admin/questions` — create/edit drafts, submit, publish, status/exam filters, duplicate panel |
| Admin UI: reviews | tested | `/admin/reviews` — queue with decision filters and approve/reject/request-changes actions |
| Admin UI: sources | tested | `/admin/sources` — register, upload text documents, browse versions and chunks |
| Alembic migration | tested | `61d7028e09b3_phase_3_question_bank_and_sources.py` (10 tables); fresh-DB upgrade → 21 tables, `alembic check` clean |

### Phase 3 verification evidence
- `cd backend && pytest -q` → **74 passed**.
- Fresh DB: `DATABASE_URL=sqlite:////tmp/phase3_fresh.db alembic upgrade head` → 21 tables;
  `alembic check` → no new operations.
- Live smoke against the dev server: source create → text upload → 1 chunk; question create →
  submit → review queue 1 → approve/publish; student list returns 1 published question without
  answer keys; duplicate check on the question itself returns 0 matches.
- `npx tsc --noEmit` clean; `npm run lint` clean; `/admin/questions`, `/admin/reviews`,
  `/admin/sources` return 200.

### Known Phase 3 limitations
- Embeddings are deterministic hashed bag-of-words vectors (64 dims) stored as JSON text; no
  pgvector column/index and no real embedding provider yet (semantic score is lexical hashing).
- Only text-based documents are chunked; PDFs are stored but not text-extracted (no pypdf).
- Duplicate detection is advisory only; no DB uniqueness constraint on normalized question text.
- The admin question form supports up to four options and does not attach source provenance
  (the API supports arbitrary options and `sources`).
- Review notes are collected via browser prompt; there is no dedicated review detail page.
- Question reviewers can enter the admin area; admin-only pages still return 403 for them.

## Phases 4–8
All planned.

## Git
- Branch: `develop`
- Remote: `origin` https://github.com/Akansha119/AI-Assessment-application-.git
- Working tree: **dirty** (Phase 2 changes uncommitted as of this update)
- Phase 1 commit: `f9fa9cd`; docs commit: `e848968`

## Environment notes
- Working copy: `/home/tarun/assessiq` (WSL). Node 20 via nvm (source `~/.nvm/nvm.sh`).
- Docker is not available in this WSL distro; PostgreSQL is not installed. Dev DB is SQLite at
  `backend/assessiq.db`; tests use a throwaway SQLite file. Production target remains PostgreSQL
  (compose file uses `pgvector/pgvector:pg16`).
- Dev servers: `backend/.run/start-backend.sh` (port 8000), `.run/start-frontend.sh` (port 3000).
- Seeded dev users (`backend/scripts_seed_users.py`): `admin@example.com / AdminPass123`
  (administrator), `demo@example.com / DemoPass123` (student).

## Next steps
1. ~~Commit and push Phase 2.~~ Done: `c446f99` on `origin/assessiq-phase2`.
2. Phase 3 implemented and tested (see above); pending commit/push to move to `completed`.
3. Phase 4 (Assessment Engine): test configuration/creation, server-controlled timer,
   autosave, idempotent submission, scoring and result generation.
