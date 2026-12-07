# AssessIQ Deployment Guide

This guide covers the production container stack, environment configuration, health checks,
migrations, backups, end-to-end tests and the performance smoke test.

## Production topology

```
Internet -> nginx :80
              ├── /            -> Next.js frontend :3000
              └── /api, /docs  -> FastAPI backend :8000
                                     ├── PostgreSQL (pgvector image)
                                     └── Redis -> optional Celery worker
```

`docker-compose.prod.yml` runs:

| Service | Purpose |
|---------|---------|
| `postgres` | PostgreSQL 16 with pgvector, persistent volume |
| `redis` | Celery broker/result backend |
| `backend` | FastAPI + Alembic migration on start, non-root user |
| `celery-worker` | Optional asynchronous AI generation (`AI_ASYNC_JOBS=true`) |
| `frontend` | Next.js standalone production build, non-root user |
| `nginx` | Reverse proxy and public entry point |

## Prerequisites

- Docker Engine 24+ and Docker Compose v2
- A domain name and TLS termination (cloud load balancer, Caddy, or certbot/nginx)
- At least 2 vCPU / 4 GB RAM for the full stack
- Outbound network access if `AI_PROVIDER=openai_compatible`

## Environment

Copy `.env.example` to `.env` and set real values. Never commit `.env`.

```bash
cp .env.example .env
```

Required production values:

```dotenv
APP_ENV=production
APP_DEBUG=false
JWT_SECRET_KEY=<long-random-secret>
APP_SECRET_KEY=<long-random-secret>

POSTGRES_USER=assessiq
POSTGRES_PASSWORD=<strong-password>
POSTGRES_DB=assessiq

CORS_ORIGINS=https://your-domain.example
PUBLIC_BASE_URL=https://your-domain.example
HTTP_PORT=80

AI_PROVIDER=mock                 # or openai_compatible
AI_PROVIDER_API_KEY=
AI_PROVIDER_BASE_URL=
AI_MODEL_DEFAULT=gpt-4o-mini
AI_RATE_LIMIT_PER_MIN=20
```

Notes:

- `PUBLIC_BASE_URL` is compiled into the browser bundle as `NEXT_PUBLIC_API_URL`. Use the public
  origin, not the internal container name; nginx proxies `/api/` to the backend.
- `DATABASE_URL`, `REDIS_URL` and Celery URLs are overridden by compose to use container DNS
  (`postgres`, `redis`) and are not read from `.env` in the production stack.
- Generate secrets with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.
- Keep `APP_ENV=production` so HSTS is sent by the API and production build behaviour is used.

## Deploy

```bash
docker compose -f docker-compose.prod.yml build
docker compose -f docker-compose.prod.yml up -d
docker compose -f docker-compose.prod.yml ps
```

The backend container runs `alembic upgrade head` before starting uvicorn. Migrations are
idempotent; a failed migration stops the backend instead of serving an inconsistent schema.

Seed the two development accounts only on a fresh non-production environment:

```bash
docker compose -f docker-compose.prod.yml exec backend python scripts_seed_users.py
```

Create real administrator accounts through the application or a controlled one-off script and
delete/disable the demo accounts before exposing the service publicly.

### TLS

Terminate TLS in front of nginx (recommended) or add a TLS server block. When TLS is terminated
upstream, forward `X-Forwarded-Proto: https`. The API sends HSTS only when `APP_ENV=production`.

### Health checks

```bash
curl -fsS https://your-domain.example/health
curl -fsS https://your-domain.example/health/ready
```

- `/health` is a liveness check (process only).
- `/health/ready` checks a database round-trip and returns 503 when the DB is unavailable.
- Compose also health-checks postgres, redis, backend and frontend containers.

### Logs and restart

```bash
docker compose -f docker-compose.prod.yml logs -f backend
docker compose -f docker-compose.prod.yml restart backend
```

## Scaling

- Increase `UVICORN_WORKERS` (default 2) up to available CPU cores; JWT auth is stateless.
- Increase Celery `--concurrency` only when `AI_ASYNC_JOBS=true` and Redis is healthy.
- PostgreSQL connection pool is controlled by `DB_POOL_SIZE`, `DB_MAX_OVERFLOW` and
  `DB_POOL_TIMEOUT`. Keep total workers × pool size below the database connection limit.
- The in-process AI rate limiter is per worker. For strict global limits, put Redis or an API
  gateway in front of `/api/v1/ai/`.
- Leaderboards and analytics are computed on demand; add read replicas/caching before very high
  traffic.

## Backup and restore

```bash
docker compose -f docker-compose.prod.yml exec postgres \
  pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" > assessiq-$(date +%F).sql
```

Restore into an empty database:

```bash
cat assessiq-YYYY-MM-DD.sql | docker compose -f docker-compose.prod.yml exec -T postgres \
  psql -U "$POSTGRES_USER" "$POSTGRES_DB"
```

Test restores regularly and store backups off-host. The compose volumes are
`postgres_data` and `redis_data`; Redis is not the source of truth.

## End-to-end tests (Playwright)

Playwright tests live in `frontend/e2e/` and expect the backend and frontend to be running with
seeded users.

```bash
# one-time browser install (needs OS dependencies; use --with-deps on CI/root images)
cd frontend
npx playwright install --with-deps chromium

# with servers already running on :3000 and :8000
npm run test:e2e
# or against another environment
E2E_BASE_URL=https://staging.example.com npm run test:e2e
```

Coverage: administrator login/dashboard, student login/dashboard, achievements + badges, grounded
AI tutor reply, admin AI console and admin gamification console. Reports and traces are written to
`frontend/playwright-report/` and `frontend/test-results/` (git-ignored). Use `npm run test:e2e:ui`
for interactive debugging.

## Performance smoke test

```bash
cd backend
.venv/bin/python ../scripts/benchmark_api.py \
  --base-url http://localhost:8000 \
  --email demo@example.com --password DemoPass123 \
  --requests 200 --concurrency 20 --fail-error-rate 0.01
```

The script logs in once, then issues concurrent reads against `/auth/me`, `/exams`,
`/analytics/me`, `/gamification/summary` and leaderboards. Use a local PostgreSQL for a meaningful
baseline; the development database is remote Neon, so network round-trips dominate latency.
`--fail-error-rate` makes the command non-zero for CI-style checks.

## CI

`.github/workflows/ci.yml` runs on every push/PR:

1. Backend pytest against a throwaway SQLite database.
2. Frontend ESLint, `tsc --noEmit`, and a production `next build`.
3. Production Docker image builds for backend and frontend.

Playwright is not run in CI by default because it needs seeded application data; run it against a
staging deployment or add a dedicated compose-based job when a stable fixture exists.

## Rollback

1. Keep the previous image tags and the pre-deploy database backup.
2. `docker compose -f docker-compose.prod.yml down` (volumes are preserved).
3. Check out the previous release and `up -d --build`.
4. Restore the backup only if the rollback crosses a schema migration that cannot be reversed.

## Verification checklist

- [ ] `docker compose -f docker-compose.prod.yml config` succeeds
- [ ] `.env` contains strong secrets and is not committed
- [ ] `/health` and `/health/ready` return 200
- [ ] Alembic is at head and the startup log shows no migration error
- [ ] TLS is active and HTTP redirects to HTTPS
- [ ] Admin/demo seed accounts are removed or rotated
- [ ] Backups run and a restore has been tested
- [ ] `npm run test:e2e` passes against staging
- [ ] `scripts/benchmark_api.py --fail-error-rate 0.01` passes at expected load
