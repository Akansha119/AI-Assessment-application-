# AssessIQ Security Notes

## Authentication and authorization

- Passwords are hashed with Argon2; plaintext passwords are never stored or logged.
- Access tokens are short-lived JWTs (default 15 minutes); refresh tokens default to 7 days.
- Tokens are stored in `sessionStorage`, so each browser tab has an independent session.
- The frontend refreshes an expired access token transparently and clears only the current tab
  when refresh fails.
- Role-based access control is enforced server-side with `student`, `administrator`,
  `question_reviewer` and `ai_service` roles. Frontend checks are convenience only.
- AI conversations, results and attempts are owner-scoped; administrators do not read private
  tutor conversations through student endpoints.

## Transport and headers

- nginx sets `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` and forwards
  `X-Forwarded-Proto`.
- FastAPI adds the same headers to every response and adds `Strict-Transport-Security` when
  `APP_ENV=production`.
- Next.js adds security headers and disables `X-Powered-By`.
- Terminate TLS at the edge or in nginx; never expose the app over plain HTTP in production.
- CORS is restricted to `CORS_ORIGINS`; the default is `http://localhost:3000` for development.

## Secrets and configuration

- `.env`, `.env.local`, database files and uploaded source documents are git-ignored.
- Use a unique high-entropy `JWT_SECRET_KEY` and `APP_SECRET_KEY` per environment.
- The production compose file overrides database/Redis URLs to container DNS names.
- Rotate the AI provider key and JWT secret after any suspected exposure; rotating the JWT secret
  invalidates all existing sessions.
- Do not run `scripts_seed_users.py` on a public production database with the documented demo
  passwords; create real accounts and remove the demo users.

## Input and data handling

- All request bodies are validated with Pydantic v2 schemas.
- SQL access uses SQLAlchemy ORM/parameterized expressions; no string-built SQL is used for user
  input.
- Soft-deleted rows are excluded from uniqueness checks through partial unique indexes.
- AI-generated questions are drafts and never enter a live test without administrator review.
- The tutor is prompted to use only retrieved source excerpts and the caller's recorded results;
  it must not invent marks, answers or sources. Provider output is never executed.
- File/source ingestion should be size-limited at the proxy (`client_max_body_size 25m`) and
  validated by the application before storage.

## Rate limiting and abuse

- AI endpoints use an in-process sliding-window limiter (`AI_RATE_LIMIT_PER_MIN`, default 20/min
  per user) and return HTTP 429 with `Retry-After`.
- Login and general API rate limiting should be added at the edge/API gateway for public
  deployments. The in-process limiter is per worker, not global.
- Pagination limits are bounded (`limit` 1–100) to prevent unbounded reads.
- Leaderboards expose display aliases only, never email addresses.

## Dependency and build security

- Frontend production dependencies were upgraded to Next.js `16.5.1` and audited with
  `npm audit --omit=dev` → **0 vulnerabilities**. `npm audit` (including dev dependencies) is
  also clean after the `cross-spawn` update.
- Backend dependencies are pinned in `backend/requirements.txt`. Run `pip-audit` (or the
  equivalent scanner) in the deployment pipeline when available.
- Production images run as non-root users and install only runtime system packages.
- Rebuild images on every deploy; do not reuse a mutable `latest` image for long-lived services.

## Known gaps / recommended hardening

- No global distributed rate limiter or WAF yet; add Redis/gateway enforcement.
- No token revocation/denylist; a stolen access token remains valid until it expires (15 min).
- No Content-Security-Policy yet; add a tested CSP at the proxy or in Next.js.
- No automated dependency/container scanning in CI yet; add Dependabot, `pip-audit`,
  `npm audit` and an image scanner such as Trivy.
- Database backups contain personal data; encrypt backups at rest and restrict access.
- Review AI provider data-retention terms before sending real student data to a hosted provider.
