# AssessIQ API Specification

Base path: `/api/v1`  
Auth: Bearer JWT (access token) + refresh token rotation.  
Content-Type: `application/json`.

**Implemented response format (current):** resource objects are returned directly (or arrays of
them). Errors use FastAPI's standard `{ "detail": "<message>" }` shape with the appropriate
status code (400/401/403/404/409/422). The `{ data, meta, error }` envelope described in early
planning is **not** implemented yet; it is deferred and would be a breaking change, so it will
only be introduced together with an API version bump or a documented migration.

**Pagination:** every list endpoint accepts `skip` (default `0`, must be `>= 0`) and `limit`
(default `100`, must be `1..100`; larger values are rejected with `422`). Response bodies stay
plain arrays; the total number of rows matching the filters is returned in the
`X-Total-Count` response header (exposed to browsers through
`Access-Control-Expose-Headers`). Counts are scoped to the same filters as the items
(e.g. `exam_id`, `subject_id`, `parent_id`, `include_inactive`).

```
GET /api/v1/exams?skip=25&limit=25
HTTP/1.1 200 OK
X-Total-Count: 137

[ ...25 exams... ]
```

## 1. Auth — `/api/v1/auth`

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/auth/register` | Register new student account | Public |
| POST | `/auth/login` | Authenticate, issue access + refresh tokens | Public |
| POST | `/auth/refresh` | Rotate refresh token, issue new access token | Public (refresh cookie) |
| POST | `/auth/logout` | Invalidate refresh token | Authenticated |
| GET | `/auth/me` | Current user profile | Authenticated |
| PATCH | `/auth/me` | Update own profile | Authenticated (self) |

## 2. Users — `/api/v1/users`

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/users` | List users (`q`, `role`, `is_active`, pagination) | Admin |
| POST | `/users` | Create a user with an explicit role | Admin |
| GET | `/users/{id}` | Get user | Admin / self |
| PATCH | `/users/{id}` | Update email/alias/active/password | Admin / self (alias only) |
| DELETE | `/users/{id}` | Deactivate user | Admin |
| GET | `/users/{id}/roles` | List user roles | Admin / self |
| POST | `/users/{id}/roles` | Assign role (`role_id`) | Admin |
| DELETE | `/users/{id}/roles/{role_id}` | Remove role | Admin |
| GET | `/users/{id}/exams` | List enrolled examinations | Admin / self |
| POST | `/users/{id}/exams` | Enroll in examination | Admin / self |

Create body: `email`, `password` (min 8), optional `display_alias`, `role`
(`student|administrator|question_reviewer`, default `student`) and `is_active` (default true).
Duplicate emails return 409; invalid roles/passwords return 422. Only administrators can create
users.

List responses include `roles` (role names). `GET /users` supports `q` (matches email or alias),
`role` (role name) and `is_active`. Editing: administrators may change email, alias, active state
and reset the password (min 8); other users may only change their own alias. Self-deactivation is
rejected. Removing the `administrator` role from yourself or from the last active administrator
returns 409.

## 3. Roles — `/api/v1/roles`

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/roles` | Admin |
| POST | `/roles` | Admin |
| GET | `/roles/{id}` | Admin |
| PATCH | `/roles/{id}` | Admin |
| DELETE | `/roles/{id}` | Admin (custom roles only) |

Role names must match `^[a-z][a-z0-9_]*$` (2–50 chars) and are unique among live roles.
`PATCH /roles/{id}` updates the description and renames custom roles (system roles cannot be
renamed). Deleting a system role or a role still assigned to users returns 409.

## 4. Examinations — `/api/v1/exams`

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/exams?state=active\|deactivated` | List exams (`deactivated` admin only) |
| POST | `/exams` | Create exam | Admin |
| GET | `/exams/{id}` | Get exam |
| PATCH | `/exams/{id}` | Update exam (name/description/active) | Admin |
| DELETE | `/exams/{id}` | Soft-delete (deactivate) exam | Admin |
| POST | `/exams/{id}/restore` | Restore a deactivated exam (409 if code reused) | Admin |

## 4a. Exam Patterns — `/api/v1/exam-patterns`

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/exam-patterns?exam_id=` | List patterns (all if `exam_id` omitted) |
| POST | `/exam-patterns` | Create pattern (404 unknown exam) | Admin |
| GET | `/exam-patterns/{id}` | Get pattern |
| PATCH | `/exam-patterns/{id}` | Update pattern | Admin |
| DELETE | `/exam-patterns/{id}` | Soft-delete pattern | Admin |

Notes: at most one pattern per exam may be the default. Setting `is_default: true` clears the
flag on other live patterns of the same exam; the rule is also enforced by a partial unique
index, so a conflicting write returns 409 rather than creating two defaults.
`marks_per_correct`, `negative_marking_penalty`, `total_questions`, `duration_minutes` are
optional. `difficulty_distribution` is free-form text for now.

## 5. Subjects — `/api/v1/subjects`

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/subjects?state=active\|deactivated` | List subjects (`deactivated` admin only) |
| POST | `/subjects` | Create subject | Admin |
| GET | `/subjects/{id}` | Get subject |
| PATCH | `/subjects/{id}` | Update subject (409 duplicate code) | Admin |
| DELETE | `/subjects/{id}` | Soft-delete subject; cascades topic soft-deletion | Admin |
| POST | `/subjects/{id}/restore` | Restore subject + its topics (409 if code reused) | Admin |

## 6. Exam-Subjects — `/api/v1/exam-subjects`

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/exam-subjects?exam_id=` | List mappings (all if `exam_id` omitted) |
| POST | `/exam-subjects` | Map subject to exam (404 unknown exam/subject, 409 duplicate) | Admin |
| GET | `/exam-subjects/{id}` | Get mapping |
| PATCH | `/exam-subjects/{id}` | Update weightage | Admin |
| DELETE | `/exam-subjects/{id}` | Unmap | Admin |

Mapping responses embed a `subject: {id, code, name}` reference.

## 7. Topics — `/api/v1/topics`

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/topics?subject_id=&parent_id=` | List topics (roots when `parent_id` omitted) |
| POST | `/topics` | Create topic/subtopic (404 unknown/mismatched parent) | Admin |
| GET | `/topics/{id}` | Get topic |
| PATCH | `/topics/{id}` | Update topic (409 on cycle, 404 unknown parent) | Admin |
| DELETE | `/topics/{id}` | Delete topic (409 if it still has subtopics) | Admin |
| GET | `/topics/{id}/children` | List subtopics |

## 8. Syllabus Versions — `/api/v1/syllabus-versions`

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/syllabus-versions?exam_id=&include_inactive=` | List |
| POST | `/syllabus-versions` | Create (404 unknown exam, 409 duplicate version per exam) | Admin |
| GET | `/syllabus-versions/{id}` | Get |
| PATCH | `/syllabus-versions/{id}` | Update | Admin |
| POST | `/syllabus-versions/{id}/activate` | Activate; deactivates siblings of the same exam | Admin |
| DELETE | `/syllabus-versions/{id}` | Soft-delete | Admin |

## 9. Sources — `/api/v1/sources`

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/sources` | List sources |
| POST | `/sources` | Register source | Admin |
| GET | `/sources/{id}` | Get source |
| PATCH | `/sources/{id}` | Update source | Admin |
| DELETE | `/sources/{id}` | Retire source | Admin |
| POST | `/sources/{id}/documents` | Upload document (multipart: `file`, optional `version_label`, `notes`) | Admin |
| GET | `/sources/{id}/chunks` | List extracted chunks (pagination) | Admin / Reviewer |
| POST | `/sources/{id}/versions` | Add source version (`version_label`, `notes` as form fields) | Admin |
| GET | `/sources/{id}/versions` | List source versions | Admin / Reviewer |

Notes: uploads are checksum-deduplicated (409 on re-upload). Text documents are extracted,
split into ~1200-character chunks and embedded; non-text files are stored without chunks.

## 10. Questions — `/api/v1/questions`

Student-facing endpoints EXCLUDE correct answers and explanations before submission.

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/questions` | List published questions (filter/exam/subject/topic/difficulty, pagination) | Student+ |
| GET | `/questions/{id}` | Get question (published only for students; staff see drafts) | Student+ |
| GET | `/questions/manage` | List all statuses (filters: `status`, `exam_id`, `subject_id`, `topic_id`, `difficulty`) | Admin / Reviewer |
| POST | `/questions` | Create draft question with options and provenance | Admin |
| PATCH | `/questions/{id}` | Update draft / correction-requested version (published → 409) | Admin |
| POST | `/questions/{id}/versions` | Create new immutable version (option `submit_for_review`) | Admin |
| GET | `/questions/{id}/versions` | List versions (newest first) | Admin / Reviewer |
| GET | `/questions/{id}/sources` | List provenance of the current version | Admin / Reviewer |
| POST | `/questions/{id}/submit` | Submit current draft for review (creates pending review) | Admin |
| POST | `/questions/{id}/publish` | Publish current version directly (admin override) | Admin |
| POST | `/questions/{id}/duplicate-check` | Run duplicate detection (body optional `question_text`, `threshold`, `limit`) | Admin |
| POST | `/questions/duplicate-check?exam_id=` | Check arbitrary text before creating | Admin |

Notes: option rules — `mcq_single`/`true_false` need exactly one correct option,
`mcq_multi` at least one, all types need ≥2 options (true/false exactly 2). Topic must belong
to the given subject (409 otherwise). Duplicate detection compares against all non-rejected
versions in the same exam and reports `method` (`exact`/`normalized`/`trigram`/`semantic`) and
`score`.

## 11. Question Reviews — `/api/v1/question-reviews`

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/question-reviews` | Review queue (`decision` defaults to `pending`; `all` disables filter; optional `exam_id`) | Reviewer / Admin |
| GET | `/question-reviews/{id}` | Review detail (includes nested version) | Reviewer / Admin |
| POST | `/question-reviews/{id}/decision` | `{decision: approved|rejected|changes_requested, notes?, publish?}` | Reviewer / Admin |
| GET | `/question-reviews/{id}/history` | All decisions for the same version | Reviewer / Admin |

Notes: `approved` + `publish: true` sets the version live and makes it current; decisions on an
already-decided review return 409.

## 12. Tests — `/api/v1/tests`

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/tests` | List tests (students: published only; staff: all, optional `status`) | Authenticated |
| POST | `/tests` | Create draft test (auto-select or explicit `question_version_ids`) | Admin |
| GET | `/tests/{id}` | Test config (students: no answer keys/explanations) | Authenticated (published) / Admin |
| PATCH | `/tests/{id}` | Update a draft test only (published → 409) | Admin |
| POST | `/tests/{id}/publish` | Publish (requires ≥1 question) | Admin |
| POST | `/tests/{id}/retire` | Retire (hidden from students) | Admin |

Create body: `exam_id`, `title`, optional `description`, `test_type`
(`topic_wise|subject_wise|full_length|previous_year|custom_practice|ai_recommended`),
`subject_id`, `topic_id`, `duration_minutes`, `marks_per_correct`, `negative_marks`,
`randomize_questions`, `randomize_options`, `count`, `difficulty`, or an explicit
`question_version_ids` list. Only published question versions are accepted. Marks for each
question default to `marks_per_correct`.

## 13. Attempts — `/api/v1/attempts`

| Method | Endpoint | Access |
|--------|----------|--------|
| POST | `/attempts?test_id=` | Start attempt (returns attempt id, ordered questions without answers) | Authenticated |
| GET | `/attempts/{id}` | Attempt state (answers, remaining seconds, flags); auto-finalizes when expired | Owner / Admin |
| POST | `/attempts/{id}/answers` | Upsert answer: `{question_version_id, selected_option_ids, time_spent_seconds, is_marked_for_review?}` | Owner |
| PATCH | `/attempts/{id}/review-flag` | `{question_version_id, is_marked_for_review}` | Owner |
| POST | `/attempts/{id}/submit` | Submit and score (idempotent; returns existing result) | Owner |
| GET | `/attempts/{id}/result` | Fetch the attempt result | Owner / Admin |

One active attempt per student/test (409). `expires_at` is server-side; once passed, reads and
writes finalize the attempt as `expired` and answers are rejected (409). Randomised question and
option order is persisted per attempt.

## 14. Results — `/api/v1/results`

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/results` | List results (students: own; admin: all; pagination) | Authenticated |
| GET | `/results/{id}` | Detailed result with per-question correct answers and explanations | Owner / Admin |
| GET | `/results/{id}/analytics` | Subject/topic/difficulty breakdown | Owner / Admin |

Scoring: `marks = correct × marks_per_correct − incorrect × negative_marks`; unanswered questions
score 0. `accuracy = correct / answered × 100` (unanswered excluded), while
`marks_percentage = marks_obtained / total_marks × 100`. Multi-select questions are correct only when the selected set
exactly matches the key. Correct answers and explanations are never exposed before submission.

## 15. Analytics — `/api/v1/analytics`

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/analytics/me` | Personal aggregates, breakdowns and trend | Authenticated |
| GET | `/analytics/students/{id}` | Same view for one student | Owner / Admin |
| GET | `/analytics/overview` | Platform totals, averages, per-exam stats, recent results | Admin |

Analytics are deterministic (no LLM) and computed on demand from `test_results` and the
attempt's answers. Student responses include summary counts/marks/accuracy/time, `by_subject`,
`by_topic`, `by_difficulty`, `by_exam`, an ascending `trend`, `repeated_mistakes`, and
`strongest_topic`/`weakest_topic`. The admin overview adds student/test/attempt/result totals,
average marks/accuracy/time, per-exam accuracy and the 10 most recent results with student names.
No new tables or migrations are required.

## 16. AI — `/api/v1/ai`

The AI layer is provider-independent. `AI_PROVIDER=mock` (default) uses a deterministic
offline provider; `AI_PROVIDER=openai_compatible` calls an OpenAI-style
`/chat/completions` endpoint using `AI_PROVIDER_API_KEY`, `AI_PROVIDER_BASE_URL` and
`AI_MODEL_DEFAULT`. Generation can run synchronously (default) or be enqueued through
Celery/Redis with `AI_ASYNC_JOBS=true`.

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| POST | `/ai/generate-questions` | Create and run a RAG generation job | Admin / AI service |
| GET | `/ai/generation-jobs` | List generation jobs | Admin / AI service |
| GET | `/ai/generation-jobs/{id}` | Job status, generated drafts and citations | Admin / AI service |
| POST | `/ai/generation-jobs/{id}/run` | Re-run a job | Admin / AI service |
| GET | `/ai/usage` | Job/conversation/message counters | Admin / AI service |
| POST | `/ai/chat` | Grounded tutor reply | Student (or admin) |
| GET | `/ai/conversations` | List the caller's conversations | Student (owner) |
| GET | `/ai/conversations/{id}` | Conversation with messages and citations | Student (owner) |
| DELETE | `/ai/conversations/{id}` | Soft-delete a conversation | Student (owner) |

Generation retrieves the top indexed `source_chunks` by cosine similarity, prompts the provider
for structured JSON, validates every question with Pydantic, skips duplicates above `0.9`
similarity, and creates **draft** questions only (`category=ai_generated`) linked to the source
chunk used. Generated questions never enter tests until an administrator reviews and publishes
them. The tutor combines the caller's computed analytics, recent conversation history and
retrieved source excerpts, stores both messages, and returns source citations. AI endpoints are
rate-limited per user by `AI_RATE_LIMIT_PER_MIN` (HTTP 429 with `Retry-After`).

## 17. Gamification — `/api/v1/gamification`

Gamification is deterministic and derived from stored results; it never changes scoring or
correctness. Badges are one-time awards, streaks are computed from distinct practice dates, and
leaderboards expose display aliases only.

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/gamification/badges` | Active badges with the caller's awarded status | Authenticated |
| GET | `/gamification/badges/awarded` | Caller's earned badges | Authenticated |
| POST | `/gamification/badges` | Create a custom badge rule | Admin |
| PATCH | `/gamification/badges/{id}` | Edit threshold/min-tests/active state | Admin |
| DELETE | `/gamification/badges/{id}` | Retire a custom badge | Admin |
| GET | `/gamification/streaks` | Caller's current/longest streak and practice days | Authenticated |
| GET | `/gamification/summary` | Streak + earned badges + badge catalogue | Authenticated |
| GET | `/gamification/leaderboards` | Live leaderboard by `exam_id` and `category` (`overall`, `accuracy`, `improvement`, `consistency`) | Authenticated |
| POST | `/gamification/recompute` | Rebuild streaks/awards from stored results | Admin |

Default badge rules cover completion milestones (`1/5/10` tests), accuracy (`70%/85%` with
minimum test counts), a perfect score, a 10-point improvement between tests, 3/7-day streaks and
10 distinct practice days. Submitting a result updates the streak and awards any newly eligible
badges. Administrators can add custom rules, adjust thresholds, disable badges, or recompute all
students. Leaderboards are computed on demand from `test_results` (no cached snapshot table) and
never expose email addresses.

## 18. System health

| Method | Endpoint | Description | Access |
|--------|----------|-------------|--------|
| GET | `/health` | Liveness check with app name, environment and version | Public |
| GET | `/health/ready` | Readiness check including a database round-trip; 503 when not ready | Public |

Both responses include the security headers described in `docs/SECURITY.md`. `/health/ready`
is intended for container/orchestrator probes.

## 19. Admin — `/api/v1/admin`

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/admin/dashboard` | System dashboard stats | Admin |
| GET | `/admin/audit-logs` | Audit log stream | Admin |
| GET | `/admin/reports` | System reports | Admin |
| GET | `/admin/settings` | System settings | Admin |
| PATCH | `/admin/settings` | Update settings | Admin |

## 20. Error Response

Current implementation uses FastAPI's default error shape:

```json
{ "detail": "Exam code already exists" }
```

Validation failures (422) return the FastAPI `detail` array with `loc`/`msg` entries; the
frontend flattens these into a readable message.

Status code semantics in use:

| Code | Meaning |
|------|---------|
| 400 | Malformed request |
| 401 | Missing/invalid/expired access token |
| 403 | Authenticated but lacks the required role |
| 404 | Referenced resource not found (e.g. unknown `exam_id`, missing parent topic) |
| 409 | Business conflict: duplicate live unique value, duplicate mapping/syllabus version, topic with subtopics, hierarchy cycle |
| 422 | Request body validation failure |
| 500 | Unexpected server/database error |

Unique-constraint violations that bypass service-level checks are mapped to **409**
("A record with the same unique value already exists"), never 500. Uniqueness is enforced
only among live rows (`deleted_at IS NULL`), so a soft-deleted record does not block re-use
of its code/name/email.

OpenAPI docs available at `/docs` (Swagger UI) and `/openapi.json`.
