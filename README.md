# SWA Website V1

SWA is a 20-question self-reflection quiz. Its existing browser personality engine, prompts, answers, archetypes, result copy, and visual language remain the scoring and content source of truth. The backend mirrors the existing weighted scoring behavior and has automated parity coverage against `frontend/swa_personality_model.js`.

This is an entertainment and self-reflection experience, not a clinical, diagnostic, or validated psychological test.

## Project layout

```text
.
├── frontend/
│   ├── index.html
│   ├── swa_personality_model.js
│   ├── swa-app.js
│   ├── analytics.js
│   ├── config.js
│   ├── admin.html
│   ├── privacy.html
│   └── vercel.json
├── backend/
│   ├── app/             FastAPI API and server-side scoring
│   ├── tests/           API and JavaScript/Python scoring parity tests
│   ├── requirements.txt
│   ├── .env.example
│   ├── schema.sql
│   ├── retention.sql
│   └── render.yaml
├── .env                 Local backend secrets (ignored by Git)
└── README.md
```

## Local setup

Requirements: Python 3.11+, Node.js for the JavaScript parity tests, and PostgreSQL 14+.

1. Create a database, then apply `backend/schema.sql` with a database owner/admin.
2. Install dependencies from the project root:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r backend/requirements.txt
   ```

3. Set backend environment variables. Copy `backend/.env.example` to a local `.env` at the project root and fill it in. Generate an admin password hash and session secret:

   ```powershell
   python -c "import bcrypt; print(bcrypt.hashpw(input('Admin password: ').encode(), bcrypt.gensalt()).decode())"
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

   Put the first output in `ADMIN_PASSWORD_HASH`, the second in `SESSION_SECRET`. Keep `.env` out of version control.

4. Start the API from the project root:

   ```powershell
   python -m uvicorn app.main:app --app-dir backend --reload --port 8001
   ```

5. Set `apiUrl` in `frontend/config.js` to `http://localhost:8001`, then serve the `frontend/` directory in another terminal:

   ```powershell
   Set-Location frontend
   python -m http.server 8000
   ```

6. Visit `http://localhost:8000/`. The local frontend origin is listed in the default CORS configuration. API documentation is at `http://localhost:8001/api/docs`.

When testing database writes locally, use a disposable database and never put real research responses in development fixtures.

## API

All API routes are under `/api`.

| Method and route | Purpose | Access |
|---|---|---|
| `GET /api/health` | Basic API and database health; no secrets | Public |
| `GET /api/quiz/config` | Quiz/model/policy versions, question and option configuration | Public |
| `POST /api/quiz/submit` | Validates consent and all 20 answer arrays, recalculates scores server-side, saves opted-in response | Research consent required |
| `POST /api/feedback` | Stores optional ratings and bounded free text; links only when research consent and valid submission ID are supplied | Public |
| `POST /api/events` | Stores allowlisted events only after separate analytics consent | Analytics consent required |
| `POST /api/admin/login` | Validates Basic credentials and issues a signed HTTP-only cookie | Public login route |
| `POST /api/admin/logout` | Ends admin session | Admin session |
| `GET /api/admin/overview` | Descriptive traffic, funnel, archetype, rating, and version summaries | Admin session |
| `GET /api/admin/quiz-analytics` | Multi-select frequencies, skips, dimension scores, rating/recommendation summaries | Admin session |
| `GET /api/admin/export/{submissions,answers,feedback,events}` | CSV exports with retention and research-consent filtering | Admin session |

Quiz submissions do not accept browser-calculated scores. `swa-model-v1` is compared to the existing JavaScript engine in tests. Empty answer arrays are permitted because the existing quiz lets people continue without choosing an option. The frontend displays the local result even if API submission fails.

## Analytics event dictionary

Events are sent only after analytics is separately opted into. They use a random `sessionStorage` UUID for the current browser tab. No tracking code blocks quiz completion.

| Event | When it fires | Allowed properties |
|---|---|---|
| `page_view` | Quiz page is opened after consent selection | none |
| `quiz_start` | User starts the question flow | none |
| `question_view` | A question is shown | `question_id` (0–19) |
| `question_skip` | User advances from an unanswered question | `question_id` |
| `quiz_complete` | User reveals a result | none |
| `result_view` | Result is displayed | none |
| `result_share_click` | Existing result share/copy/download control is used | none |
| `feedback_open` | User interacts with feedback | none |
| `feedback_submit` | Feedback API accepts the form | none |
| `social_click` | A configured social link is selected | none |
| `quiz_restart` | User selects “Try again” | none |

Campaign capture is limited to `utm_source`, `utm_medium`, `utm_campaign`, and `utm_content`; each is truncated to 100 characters. Referrers are reduced to broad sources (Instagram, LinkedIn, WhatsApp, Search, Direct, Other). No full referrer URL is stored.

## Data dictionary

| Field | Table | Type | Purpose / source | Required | Retention and linkage |
|---|---|---|---|---|---|
| `submission_id` | `quiz_submissions` | UUID | Server-generated response key | Yes | Research dataset, 730-day default; links answer rows and consented feedback |
| `quiz_version`, `model_version` | `quiz_submissions` | text | Identify question/model version | Yes | Research, 730 days |
| `research_consent` | `quiz_submissions` | boolean | Records affirmative research participation | Yes; only true submissions are stored | Research, 730 days |
| `consent_policy_version`, `consent_timestamp` | `quiz_submissions` | text, timestamptz | Policy accepted and client timestamp at affirmative consent | Yes | Research, 730 days |
| `primary_archetype`, `secondary_archetype` | `quiz_submissions` | text | Derived from server scoring | Yes | Research, 730 days |
| `dimension_scores` | `quiz_submissions` | JSONB | Six derived descriptive scores | Yes | Research, 730 days |
| `session_ref` | `quiz_submissions` | UUID nullable | Temporary current-tab reference, only if analytics is also enabled | No | Research table, 730 days; may connect opted-in research to analytics events |
| `answer_id` | `quiz_answers` | identity integer | Database row key | Yes | Deleted with submission |
| `question_id` | `quiz_answers` | smallint | Existing zero-based question position | Yes | Deleted with submission |
| `selected_options` | `quiz_answers` | JSONB integer array | Selected option indexes; supports multi-select and empty answers | Yes | Deleted with submission |
| `feedback_id` | `feedback` | UUID | Feedback row key | Yes | 730-day default |
| `submission_id` | `feedback` | nullable UUID | Quiz link only for consented research | No | Unlinked feedback remains unlinked |
| `quiz_rating`, `question_clarity_rating`, `result_relatability_rating` | `feedback` | smallint 1–5 | Optional structured experience ratings | No | 730 days |
| `liked_feedback`, `improvement_feedback`, `additional_feedback` | `feedback` | bounded text | Optional feedback; UI warns against personal/sensitive details | No | 730 days; review cautiously |
| `recommendation` | `feedback` | enum-like text | Yes/Maybe/No response | No | 730 days |
| `event_id` | `analytics_events` | identity integer | Analytics row key | Yes | 180-day default |
| `event_name` | `analytics_events` | allowlisted text | Event dictionary above | Yes | Analytics only, 180 days |
| `analytics_consent_version`, `analytics_consent_timestamp` | `analytics_events` | text, timestamptz | Policy version and saved affirmative analytics choice time | Yes | Analytics only, 180 days |
| `session_id` | `analytics_events` | nullable UUID | Random current-tab ID | No | Analytics only, 180 days |
| `created_at` | `analytics_events` | timestamptz | Server event time | Yes | Analytics only, 180 days |
| `page_path` | `analytics_events` | bounded text | Page path without query string | Yes | Analytics only, 180 days |
| `event_properties` | `analytics_events` | JSONB | Small allowlisted event attributes | Yes | Analytics only, 180 days |
| `source`, `campaign` | `analytics_events` | text, JSONB | Broad source and limited UTM metadata | No | Analytics only, 180 days |
| `swa_analytics_consent`, `swa_analytics_policy`, `swa_analytics_consent_at` | browser local storage | strings | Remembers affirmative analytics choice, policy version, and choice timestamp; removed on opt-out or policy mismatch | Optional | Stays on that browser until cleared; the positive choice evidence is copied to events |
| `version`, `description`, `created_at`, `active` | version tables | text, text, timestamptz, bool | Version catalog metadata; not user data | Yes | Retain with application versions |

The app does not request names, emails, phone numbers, precise GPS, contact lists, or device fingerprints. Hosting/network providers may still process IP addresses in infrastructure logs; this application cannot control those provider logs.

## Database and retention

`backend/schema.sql` defines the PostgreSQL schema, foreign keys, checks, indexes, version records, RLS with no public policies, and revoked public/anon/authenticated grants. The API uses parameterized PostgreSQL statements through psycopg. Give the backend a restricted database credential; do not place database credentials in the static frontend. A server-side owner or privileged connection can bypass RLS, so keep its credential only in backend secrets.

The deployment defaults are 730 days for research/feedback and 180 days for analytics. Schedule `backend/retention.sql` daily with a protected Supabase scheduled job or operator task. Backups may have separate retention; confirm provider backup behavior. The SQL file uses the documented defaults and should be revised alongside the published notice if policy changes.

## Deployment

### Supabase PostgreSQL

1. Create a Supabase project and apply `backend/schema.sql` in its SQL editor.
2. Use a server-side database connection string with SSL. Store it only in Render/Railway environment variables.
3. Do not put the Supabase service-role key in `frontend/config.js`. This backend connects to Postgres directly and the static site never accesses the database.
4. Configure the scheduled retention job and check backup retention before launch.

### Render API

1. Create a Render web service using `backend/render.yaml` and set its Root Directory to `backend`.
2. Set `DATABASE_URL`, `ADMIN_USERNAME`, a bcrypt `ADMIN_PASSWORD_HASH`, `SESSION_SECRET`, and the exact frontend domain in `CORS_ORIGINS`.
3. `SESSION_SECURE=true` must remain enabled in production. Generate a fresh random secret; do not reuse the example.
4. Attach a same-site API hostname/reverse proxy or use the Vercel `/api/*` rewrite. Same-origin proxying lets the private dashboard use an HTTP-only strict same-site cookie without third-party cookie dependence.

### Vercel frontend

1. Replace `YOUR-SWA-API.onrender.com` in `frontend/vercel.json` with the actual API hostname.
2. Keep `frontend/config.js` `apiUrl` empty when Vercel proxies `/api/*` to the API. If hosting on a separate same-site API hostname, set `apiUrl` to that origin and configure CORS accordingly.
3. Set Vercel's Root Directory to `frontend` and deploy. It serves `index.html`, `admin.html`, and `privacy.html` from that directory.
4. Configure a custom domain and use HTTPS. Verify API rewrites, `Set-Cookie`, CORS, and secure cookie behavior on the final domain.

The shipped Vercel CSP permits inline scripts/styles because the preserved quiz is a single HTML file with inline code. Do not add untrusted script or style content to the page.

Railway can run the same Python start command if preferred. Configure environment variables, health check `/api/health`, and the same proxy/CORS rules.

## Configuration

`frontend/config.js` is public browser configuration: API URL, versions, policy version and consent text, privacy path, and empty social/contact values. No real social accounts, logo file, email address or SWA URL were present in the source project, so none has been invented. Add SWA-owned URLs/email there before public launch. The existing logo is embedded in `frontend/index.html`.

Backend variables are documented in `backend/.env.example`. `.env` is not provided or committed. Admin passwords are bcrypt hashes, not plaintext. Admin cookies are signed, HTTP-only, `SameSite=Strict`, and secure in production. The in-process API rate guard is a basic per-process abuse control; enable edge/proxy rate limits too, especially with multiple workers. Proxy IP forwarding must be configured carefully.

## Testing

From `backend/` run:

```powershell
python -m pytest -q
```

Tests cover API validation, quiz and feedback/event writes through a fake database connection, admin authentication/session behavior, missing and invalid answers, multiselect handling, score bounds, archetype ranking, and four JavaScript/Python parity answer patterns. The database integration behavior is mocked; apply the SQL to a real disposable PostgreSQL database before production deployment. Browser visual/mobile and end-to-end interaction testing still needs to be performed against the configured deployment.

## Privacy and launch limitations

- The privacy notice is an implementation baseline, not legal advice or a claim of compliance/certification under India's DPDP framework. Have SWA review the final legal basis, purposes, retention, processor contracts and deletion/contact workflow with qualified counsel.
- A declined research participant gets a local result and no quiz-answer submission is sent. Optional feedback remains a separately disclosed service-improvement collection and is not linked to that quiz.
- A failed research submission does not remove the result; the result view displays the save error. Analytics errors are intentionally silent and non-blocking.
- Hosting access/security logs can contain IP addresses even though the application database does not store them.
- The project had only two source files. No actual social/contact configuration or separate logo asset was available. The existing embedded logo is retained.
- Admin aggregates are descriptive, not clinically meaningful. Free-text feedback is not automatically surfaced in the dashboard.
- Configure production secrets, a real PostgreSQL project, proxy/domain, social links/contact, retention scheduler and a deletion request route before inviting real users.

## Public launch checklist

- [ ] Replace the Render hostname placeholder in `frontend/vercel.json` and deploy the API with production secrets.
- [ ] Apply the schema to the production database and verify inserts, exports and admin access with a disposable test account.
- [ ] Configure a same-origin/same-site HTTPS API route, CORS origin, and secure admin cookie.
- [ ] Configure owned social links, contact email, final website URL, and a working deletion-request contact route in `frontend/config.js` and the privacy notice.
- [ ] Review research and analytics consent wording, intended purposes, the privacy notice and DPDP obligations with qualified counsel.
- [ ] Schedule and verify retention cleanup; confirm hosting and backup retention with providers.
- [ ] Complete a mobile browser journey for consent opt-in and opt-out, results/share, feedback, and admin export on the production domain.
- [ ] Confirm analytics events stop after opt-out and results remain available during API/database failure.
