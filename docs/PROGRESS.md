# AssessIQ Development Progress

## Status Conventions
- `planned` — not started
- `in_progress` — actively being implemented
- `implemented` — code written, not yet verified
- `tested` — implemented and verified by automated tests / manual API checks
- `completed` — implemented + tested + documented + committed + pushed

> Phases 1–8 are **`completed`**: implemented, tested, documented, committed and pushed.
> Because the remote `develop` branch contains an unrelated history (a separate Phase 1+2
> implementation with no merge base), each phase is pushed as its own branch:
> `origin/assessiq-phase2` (`c446f99`), `origin/assessiq-phase3` (`327d137`),
> `origin/assessiq-phase4` (`19df65d`), `origin/assessiq-phase5` (`c98f9af`), `origin/assessiq-phase6` (`d5f8bc3`) and
> `origin/assessiq-phase7` (`94d6d81`) and `origin/assessiq-phase8` (Phase 8 feature commit `c7f17db`).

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
| PostgreSQL + SQLAlchemy 2.0 + Alembic | tested | Full chain verified on a fresh SQLite DB and on Neon PostgreSQL (`assessiq_linux`), both at head `d1b2c3e4f5a6`; `alembic check` clean on both. Dev DB is Neon Postgres; SQLite remains the test/offline fallback. `8c1d5b7e2f90` now uses `FALSE` instead of `0` for the boolean dedupe so it is portable |
| Identity models (users, roles, user_roles, user_exams) | tested | |
| Admin user management | tested | `POST/PATCH /users` create, edit and reset passwords; `/admin/users` search (`q`), role/status filters, role checkboxes and custom-role creation; role assign/remove endpoints; duplicate email → 409; system/assigned role deletion → 409 |
| Examination models (exams, patterns, subjects, exam_subjects, topics, syllabus_versions) | tested | |
| Deactivated exam/subject listings | tested | `GET /exams|/subjects?state=deactivated` (admin only) + `POST /{id}/restore`; subjects restore their cascaded topics; `/admin/exams` and `/admin/subjects` have Active/Deactivated views with Restore |
| Authentication (JWT access + refresh, Argon2) + RBAC | tested | |
| Backend test suite | tested | `pytest`: **105 passed** (13 Phase 1 + 25 Phase 2 + 9 regression + 5 pagination + 22 Phase 3 + 7 Phase 4 + 2 sessions + 3 user admin + 5 user management + 3 deactivated + 3 analytics + 3 AI + 3 gamification + 2 health/security) |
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

## Phase 4 — Assessment Engine

| Feature | Status | Notes |
|---------|--------|-------|
| Test configuration | tested | `tests` + `test_questions`; `/tests` CRUD, publish/retire; auto-selection of published questions by exam/subject/topic/difficulty/count or explicit version IDs |
| Question immutability in tests | tested | Only published versions can be attached; test questions reference exact `question_version_id` |
| Start attempt | tested | `POST /attempts?test_id=` returns ordered questions without answers; one active attempt per student/test; expiry stored server-side |
| Randomization | tested | Per-attempt question and option order persisted on the attempt (`question_order`, `option_orders`) |
| Autosave & flags | tested | `POST /attempts/{id}/answers` upserts (idempotent) with time tracking; `PATCH /attempts/{id}/review-flag` |
| Server-controlled timer | tested | `expires_at = started_at + duration`; reads/saves after expiry auto-finalize the attempt as `expired` |
| Idempotent submission | tested | Repeat `POST /attempts/{id}/submit` returns the same result; auto-submit on expiry |
| Scoring | tested | Per-question marks, negative marking, multi-select exact-match, unanswered excluded from accuracy; marks % separate from accuracy |
| Results | tested | `test_results` with counts, marks, accuracy, average response time; detailed review exposes correct options and explanations only after submission |
| Result analytics | tested | `/results/{id}/analytics` breakdown by subject, topic and difficulty |
| Admin UI: tests | tested | `/admin/tests` — create draft tests from published questions, publish/retire, inspect answer keys |
| Student UI: tests & attempts | tested | `/tests` catalogue, timed `/attempts/{id}` runner with palette, autosave, review flags and submit |
| Student UI: results | tested | `/results` history and `/results/{id}` detailed review with analytics |
| Alembic migration | tested | `b7e3f1a2c9d4_phase_4_assessment_engine.py` (5 tables); fresh-DB upgrade → 26 tables, `alembic check` clean |

### Phase 4 verification evidence
- `cd backend && pytest -q` → **81 passed**.
- Fresh DB: `DATABASE_URL=sqlite:////tmp/phase4_fresh.db alembic upgrade head` → 26 tables;
  `alembic check` → no new operations.
- Live smoke: create test from a published question → publish → student list; start attempt →
  save answer → review flag → submit (2.0 marks, 100% accuracy) → result detail + analytics;
  retire test.
- `npx tsc --noEmit` clean; `npm run lint` clean; `/tests`, `/results`, `/results/{id}`,
  `/attempts/{id}`, `/admin/tests` return 200.

### Known Phase 4 limitations
- No resume link for an in-progress attempt from the test catalogue (refresh the attempt tab);
  there is no "my attempts" list yet.
- Admin UI selects questions automatically by filters; choosing individual questions is
  API-only (`question_version_ids`).
- `student_answers.selected_option_ids` is JSON text (portable to Postgres JSONB later);
  `DATABASE_DESIGN.md` still shows a single `option_id` column.
- Result analytics are computed on demand from the attempt; Phase 5 adds cross-attempt
  aggregates, still without cached rollup tables.
- Auto-submit happens lazily on the next request or client tick; there is no background worker.

## Phase 5 — Analytics

| Feature | Status | Notes |
|---------|--------|-------|
| Student analytics API | completed | `GET /analytics/me` — summary (tests, marks %, accuracy, counts, time), by subject/topic/difficulty/exam, ascending trend, repeated mistakes, strongest/weakest topic |
| Student access control | completed | `/analytics/students/{id}` for owner or admin; other students get 404 |
| Admin overview | completed | `GET /analytics/overview` — student/test/attempt/result totals, average marks/accuracy/time, per-exam accuracy, 10 recent results |
| Deterministic aggregation | completed | Computed from `test_results` + answers; no LLM, no cached rollups, no migration |
| Student dashboard UI | completed | Recharts line chart for marks/accuracy over time, subject/topic/difficulty bars, insights and summary cards |
| Admin dashboard UI | completed | Live overview cards, per-exam accuracy chart, recent results table, manual **Refresh**, refetch on window focus and every 60s |

### Phase 5 verification evidence
- `cd backend && pytest -q` → **97 passed** (3 new analytics tests).
- Live: `/analytics/me` 200, `/analytics/overview` 200 for admin, 403 for student;
  `/dashboard` and `/admin` return 200.
- `npx tsc --noEmit` clean; `npm run lint` clean.
- No migration: analytics reuse `test_results`, `test_attempts`, `student_answers`.

## Phase 6 — AI Integration

| Feature | Status | Notes |
|---------|--------|-------|
| Provider-independent LLM layer | completed | `app/ai`: abstract provider, deterministic `mock` default, OpenAI-compatible hosted provider; selected with `AI_PROVIDER` |
| RAG question generation | completed | Cosine retrieval over indexed `source_chunks`; prompt includes only retrieved excerpts; generated drafts cite the source/chunk |
| Generation jobs | completed | Persistent jobs with `pending/running/completed/failed`, counts, errors, source filter and draft IDs; admin list/detail/re-run endpoints |
| Validation and duplicate safety | completed | Every question validated with Pydantic; invalid items skipped; duplicates ≥0.9 skipped; only `draft`/`ai_generated` questions are created (never published) |
| Celery/Redis support | completed | Optional `AI_ASYNC_JOBS=true` enqueues `ai.generate_questions`; synchronous execution remains the default for local/dev |
| Rate limiting | completed | Per-process sliding window keyed by user and scope; HTTP 429 + `Retry-After`; Redis-backed limiting noted for multi-worker production |
| AI assessment tutor | completed | `/ai/chat` combines authoritative analytics, recent conversation history and retrieved source excerpts; stores messages with citations |
| Conversation privacy | completed | Conversations are scoped to the owner; other users receive 404; soft-delete supported |
| Admin AI console | completed | `/admin/ai`: exam/subject/topic/source filters, count/difficulty/instructions, usage cards, latest drafts and recent jobs |
| Student tutor UI | completed | `/ai-tutor`: conversation list, new chat, grounded replies and expandable source citations; linked from student navigation |

### Phase 6 verification evidence
- `cd backend && pytest -q` → **100 passed** (3 new AI tests: generation drafts/citations,
  validation/access control, tutor persistence/citations/privacy).
- Neon PostgreSQL migrated `b7e3f1a2c9d4 → c9a1d2e3f4b5` (3 new tables); live `/ai/usage`,
  `/ai/generation-jobs` and `/ai/chat` return 200 with the mock provider.
- `npx tsc --noEmit` clean; `npm run lint` clean; `/admin/ai` and `/ai-tutor` return 200.
- Generation creates only drafts with `category=ai_generated`; publication remains an explicit
  administrator action.

### Known Phase 6 limitations
- The default mock provider produces deterministic but deliberately simple questions; configure
  a hosted provider for production-quality generation.
- RAG uses hashed bag-of-words embeddings (64 dims) and scans up to 5,000 chunks per query;
  pgvector/real embeddings are the intended production upgrade.
- Rate limiting is per process; use Redis or an API gateway when running multiple workers.
- Celery is optional and requires a running Redis broker/worker; the dev default is synchronous.

## Phase 7 — Gamification

| Feature | Status | Notes |
|---------|--------|-------|
| Badge catalogue and awards | completed | 10 seeded rules plus admin-created custom badges; one-time awards with source result and timestamps; earned/available state per student |
| Badge criteria engine | completed | Completion, overall accuracy (with minimum tests), perfect score, improvement between tests, consecutive-day streaks and distinct practice days |
| Streaks | completed | Current/longest streak and total practice days rebuilt from distinct result dates; current streak expires after a missed day |
| Automatic awarding | completed | Result submission updates streaks and awards newly eligible badges without changing scoring; failures are logged and never block submission |
| Leaderboards | completed | Live overall/accuracy/improvement/consistency boards, filterable by exam; display aliases only, no emails |
| Admin rule management | completed | `/admin/gamification`: create/edit/retire badges, adjust thresholds/min-tests/active state, recompute all students |
| Student achievements UI | completed | `/achievements`: streak cards, earned/available badge grid and filterable leaderboards; linked from student navigation |
| Privacy | completed | Leaderboards expose display aliases; conversation and result ownership rules unchanged |

### Phase 7 verification evidence
- `cd backend && pytest -q` → **103 passed** (3 new gamification tests: first awards/streak,
  improvement/accuracy/recompute, leaderboard ordering/privacy and admin badge rules).
- Neon PostgreSQL migrated `c9a1d2e3f4b5 → d1b2c3e4f5a6` (badges, badge_awards, streaks);
  live `/gamification/{streaks,summary,badges,leaderboards}` and admin `/recompute` return 200.
- `npx tsc --noEmit` clean; `npm run lint` clean; `/achievements` and `/admin/gamification`
  return 200.
- Leaderboards are computed from stored results; gamification does not alter marks or accuracy.

### Known Phase 7 limitations
- Leaderboards are computed on demand and scan up to 5,000 results per request; a snapshot/cache
  table is the intended scale-up.
- Streak days use the result submission date in UTC; timezone-local day boundaries are not
  configurable yet.
- Badge awards are one-time; repeatable tiered awards would need a separate award key.
- Email notifications for new badges are not implemented.

## Phase 8 — Quality & Deployment

| Feature | Status | Notes |
|---------|--------|-------|
| Production backend image | completed | Multi-stage Dockerfile, runtime-only libs, non-root `appuser`, healthcheck, pinned startup command |
| Production frontend image | completed | Multi-stage Node 20 build using Next.js `standalone` output, non-root `nextjs`, healthcheck |
| Production compose stack | completed | `docker-compose.prod.yml`: PostgreSQL + pgvector, Redis, backend, optional Celery worker, frontend, nginx reverse proxy; restart policies and healthchecks |
| nginx reverse proxy | completed | `/api/`, `/docs`, `/openapi.json` and health routes to backend; everything else to frontend; forwarded headers and 25 MB upload limit |
| System health endpoints | completed | Public `GET /health` (liveness) and `GET /health/ready` (database round-trip, 503 when not ready) |
| Security headers | completed | API and Next.js send nosniff/frame/referrer/permissions headers; HSTS when `APP_ENV=production`; `X-Powered-By` disabled |
| Dependency security | completed | Upgraded Next.js 14.2.15 → 16.5.1 and ESLint 9; `npm audit` and `npm audit --omit=dev` both report 0 vulnerabilities |
| Playwright E2E | completed | 6 Chromium tests: admin/student login, achievements/badges, grounded AI tutor, admin AI and gamification consoles |
| CI pipeline | completed | GitHub Actions: backend pytest (SQLite), frontend lint/typecheck/build, backend+frontend Docker image builds |
| Dependency automation | completed | Dependabot for pip, npm, Docker and GitHub Actions |
| Performance smoke test | completed | `scripts/benchmark_api.py` logs in once and measures concurrent read latency/throughput/error rate |
| Deployment and security docs | completed | `docs/DEPLOYMENT.md` (TLS, migrations, backups, health, E2E, rollback) and `docs/SECURITY.md` (controls and gaps) |

### Phase 8 verification evidence
- Backend: `rm -f /tmp/assessiq_pytest.db && .venv/bin/python -m pytest -q` → **105 passed**
  (2 new health/security-header tests).
- Frontend: `npx tsc --noEmit` clean; `npm run lint` 0 errors (1 pre-existing navigation warning);
  production `next build` succeeds with all 22 app routes.
- Playwright: **6 passed** against the live dev servers and seeded users.
- `npm audit` and `npm audit --omit=dev` → **0 vulnerabilities**.
- Benchmark (100 requests, concurrency 10, remote Neon): 0 errors, 3.6 req/s, p95 4.7 s;
  `/health` is ~9 ms, so latency is dominated by the remote database round-trips.
- Docker images/compose could not be executed in this WSL environment (Docker unavailable);
  compose/YAML files parse cleanly and CI builds both images.

### Known Phase 8 limitations
- Playwright needs seeded users and Chromium system libraries; CI keeps E2E as a staging/manual job.
- Rate limiting remains per process; no WAF, CSP or global gateway limit is included.
- Production Docker images were validated by CI configuration but not run locally (no Docker in WSL).
- React 18 is still used; Next.js 16 warns that React 18 support will be removed in Next.js 17.

## Git
- Branch: `develop`
- Remote: `origin` https://github.com/Akansha119/AI-Assessment-application-.git
- Phase 1 commit: `f9fa9cd`; docs commit: `e848968`
- Phase 2: `c446f99` + docs `85ce888` on `origin/assessiq-phase2`
- Phase 3: `327d137` on `origin/assessiq-phase3`
- Phase 4: `19df65d` + docs `74e7d95`; follow-ups `95e2aa9`, `340fe6f` on `origin/assessiq-phase4`
- Phase 5: `c847dec` + docs `c98f9af` on `origin/assessiq-phase5`
- Phase 6: `9d58934` + docs `d5f8bc3` on `origin/assessiq-phase6`
- Phase 7: `94d6d81` on `origin/assessiq-phase7`
- Phase 8: `c7f17db` on `origin/assessiq-phase8`

## Environment notes
- Working copy: `/home/tarun/assessiq` (WSL). Node 20 via nvm (source `~/.nvm/nvm.sh`).
- Docker is not available in this WSL distro. The dev database now lives on Neon PostgreSQL
  (`assessiq_linux`); tests use a throwaway SQLite file, and SQLite remains a supported fallback
  (compose file uses `pgvector/pgvector:pg16`).
- Dev servers: `backend/.run/start-backend.sh` (port 8000), `.run/start-frontend.sh` (port 3000).
- Seeded dev users (`backend/scripts_seed_users.py`): `admin@example.com / AdminPass123`
  (administrator), `demo@example.com / DemoPass123` (student).

## Scalability & multi-user sessions
- Auth tokens are stored per browser tab (`sessionStorage`) with automatic refresh, so two tabs
  can be signed in as different users without logging each other out; a 401 only clears the
  current tab.
- Access tokens are refreshed transparently using the per-tab refresh token before redirecting
  to login.
- SQLite runs in WAL mode with `busy_timeout=30000`, `synchronous=NORMAL` and foreign keys on;
  the engine uses a bounded connection pool. PostgreSQL uses the same pool settings plus
  `pool_recycle`.
- The API runs with `UVICORN_WORKERS` (default 2) uvicorn workers; transient SQLite lock
  contention returns HTTP 503 with `Retry-After` instead of a 500/crash.
- JWT auth is stateless, so concurrent users and repeated logins are independent by design;
  covered by `tests/test_sessions.py`.

## Next steps
1. ~~Phase 2~~ Done: `c446f99` on `origin/assessiq-phase2`.
2. ~~Phase 3~~ Done: `327d137` on `origin/assessiq-phase3`.
3. ~~Phase 4~~ Done: `19df65d` on `origin/assessiq-phase4`.
4. ~~Phase 5~~ Done: `c847dec` on `origin/assessiq-phase5`.
5. ~~Phase 6~~ Done: `9d58934` on `origin/assessiq-phase6`.
6. ~~Phase 7~~ Done: `94d6d81` on `origin/assessiq-phase7`.
7. ~~Phase 8~~ Done: Playwright E2E, security/performance checks, production Docker/nginx config, CI and deployment docs.
