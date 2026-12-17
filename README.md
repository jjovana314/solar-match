# Solar Match

Marketplace connecting homeowners who want solar panels with installers who compete for the job.
A homeowner describes their home once, receives quotes, compares them side by side and accepts one.

Monorepo: FastAPI + SQLAlchemy + PostgreSQL backend (`backend/`), Vue 3 + Vite + TypeScript +
Vue Router + Pinia SPA (`frontend/`), and a `docker-compose.yml` that runs all three.

## Run it

```bash
cp .env.example .env          # set POSTGRES_PASSWORD and SECRET_KEY
docker compose up --build     # add -d to run in the background
```

| Service | What it is | URL |
| --- | --- | --- |
| `frontend` | Vue build served by nginx; proxies `/api` to the backend | http://localhost:8080 |
| `backend` | FastAPI; runs migrations (and the demo seed) on start | http://localhost:8000/docs |
| `db` | PostgreSQL 18, data in the `db-data` volume (not exposed to the host) | — |

```bash
docker compose logs -f backend               # follow backend logs
docker compose exec db psql -U solar_match   # SQL shell
docker compose down                          # stop (data is kept)
docker compose down -v                       # stop and delete the database
```

### Demo logins

Created automatically by Docker (`SEED_DEMO_DATA=true`); locally run `uv run python -m app.seed`
in `backend/`. Password for all: **`demo-password`**

| Email | Role | What to look at |
| --- | --- | --- |
| `homeowner@example.com` | Homeowner | **9 Harbor Way** (TX): 3 quotes to compare and accept. **742 Evergreen Terrace** (CA): already closed. |
| `homeowner2@example.com` | Homeowner | Two open projects (AZ, OR) with no quotes yet. |
| `installer@example.com` | Installer, BrightPeak Solar | 2 pending quotes, 1 declined; open projects in TX, AZ, OR. |
| `installer2@example.com` | Installer, SunHarbor Energy | An accepted quote, with the homeowner's address and contact revealed; 1 pending, 1 withdrawn. |

### Local development (hot reload)

Backend, from `backend/` (Python 3.14, [uv](https://docs.astral.sh/uv/), a local PostgreSQL):

```bash
uv sync                                # creates backend/.venv with all dependencies
cp .env.example .env                   # set DATABASE_URL and SECRET_KEY
createdb solar_match
uv run alembic upgrade head            # create the tables
uv run python -m app.seed              # optional demo data
uv run fastapi dev app/main.py         # http://localhost:8000/docs
```

Frontend, from `frontend/` (Node 22.18+ or 24.12+):

```bash
npm install
npm run dev                            # http://localhost:5173, proxies /api to localhost:8000
```

New migration: `uv run alembic revision --autogenerate -m "describe change"`, then `uv run alembic upgrade head`.

## Test and lint

| | Command | Notes |
| --- | --- | --- |
| Backend tests | `cd backend && uv run pytest` | Needs a `solar_match_test` database (`createdb solar_match_test`, or set `TEST_DATABASE_URL`). The schema is built by running the real migrations. |
| Backend lint | `cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy` | Ruff for lint and formatting, mypy (with the Pydantic plugin) type-checks `app/`. |
| Frontend tests | `cd frontend && npx vitest run` | Vitest + Vue Test Utils; `fetch` is stubbed, no backend needed. `npm run test:unit` for watch mode. |
| Frontend lint | `cd frontend && npm run lint && npm run type-check` | oxlint + ESLint, `vue-tsc` (covers the tests too). |

10 backend tests: 6 call the service layer directly (one winner, simultaneous accepts, closed projects,
pending-only edits, price per watt, homeowner visibility and sorting) and 4 go through HTTP (registration
validation, address protection, input validation and exact money, access control). 10 frontend tests
cover the API client, the US-states store, the login/register page and the accept dialog.
What to test next is in [TEST_PLAN.md](TEST_PLAN.md).

## Rules the backend enforces

These hold even when the UI is skipped and the API is called directly.

- **People see only what is theirs.** Homeowners see their own projects and the quotes on them;
  installers see their own quotes. Someone else's project or quote answers 404, so ids can't be probed.
- **The address is protected.** Installers see ZIP code and state only. The street address (and the
  homeowner's name and email) appear for an installer only once *their* quote is accepted. Decided in
  one place: `ProjectForInstaller.from_project` in `app/schemas/project.py`.
- **One winner.** Accepting a quote closes the project and declines every other pending quote, from
  any installer. A closed project takes no new quotes, edits or withdrawals.
  Project: `open` → `closed`. Quote: `pending` → `accepted` | `declined` | `withdrawn`.
- **Price per watt** comes from the backend: `total_price / (system_size_kw × 1000)`, rounded to 2
  decimals (half up). $21,000 for 7.5 kW → `"2.80"`. Sorting uses the same rounded value.
- **Money is exact** and nonsense is refused: 0 kW, negative or sub-cent prices, `true` as a number,
  unknown fields → 422 naming the field. CHECK constraints back this up in the database.

Backend layout: `app/api/routes/` (thin HTTP layer) → `app/services/` (the rules, locking) →
`app/models/` (SQLAlchemy), with `app/schemas/` for strict request models and per-role response models.
Adding a field: model column → autogenerated migration → schema field → test.

## Decisions and trade-offs

| Decision | Why | Trade-off |
| --- | --- | --- |
| **Lock the project row** (`SELECT … FOR UPDATE`) in every operation that changes quotes, always project before quote; partial unique index "one accepted quote per project" as a backstop | Two simultaneous accepts, or accept vs withdraw/edit/new quote, always end in a valid state; the loser gets a clear 409. Fixed lock order rules out deadlocks. | Writes on one project are serialised. Fine at this scale; a very hot project would queue. |
| **Accept sends the `updated_at` the homeowner saw** | If the installer edits the price while the homeowner is deciding, the accept is refused instead of accepting an unseen price. | One more field in the request; the UI must refresh and ask again. |
| **Money as `NUMERIC`, sent as decimal strings** (`"21000.00"`) | Exact; no float rounding anywhere. | Clients parse strings to display them. |
| **Price per watt computed, not stored** (SQLAlchemy hybrid property, same formula in SQL for sorting) | Can never drift from price and size. | Computed on every read and not indexable; irrelevant for a handful of quotes per project. |
| **Service layer with domain errors** (`NotFoundError`, `ConflictError`) | Each rule lives in one readable function; routes stay a few lines; rules are testable without HTTP. | One more layer than a small app strictly needs. |
| **404 (not 403) for other people's projects and quotes** | Doesn't reveal which ids exist. | Slightly less explicit for API users. |
| **Strict request models**: unknown fields and bool-as-int refused; validation errors don't echo the input | Clients can't smuggle `status` or `price_per_watt`; passwords never come back in error bodies. | Clients must send exactly the documented fields. |
| **Statuses as VARCHAR + CHECK constraint** (not native PG enums) | Database refuses invalid values; simpler migrations than `ALTER TYPE`. | A new status still needs a migration to widen the CHECK. |
| **One `users` table with a role**; company name required for installers, forbidden for homeowners (Pydantic + DB CHECK) | Simple; matches the two roles in the brief. | One account can't be both homeowner and installer. |
| **JWT bearer token in `localStorage`**, 24 h expiry | Simple for a SPA; no CSRF handling needed. | Readable by injected scripts (XSS); no refresh or revocation. See below. |
| **US states served by the backend** (`GET /reference/us-states`) | One source of truth for the list and the validation. | One extra request per session (cached). |
| **Migrations (and demo seed) run on container start** | `docker compose up` gives a working app in one step. | With several backend replicas, migrations belong in a separate one-off job. |
| **Small test suites** (10 + 10) focused on the rules | Matches the project's size; each test guards a rule from the brief. | Less coverage of edge cases and of individual endpoints; see TEST_PLAN.md. |
| **Health check** (`GET /api/v1/health`, pings the database) used by Docker | The frontend starts only once the backend has migrated and answers. | Reports `"database": "unavailable"` with HTTP 200, so it signals liveness, not full readiness. |

## Left out, or would change

- **Auth hardening**: httpOnly cookie instead of `localStorage`, refresh tokens, rate limiting on
  login and register, email verification, password reset.
- **Homeowner project management**: edit or cancel a project; reopen after a deal falls through.
- **Notifications**: installers learn about acceptance or decline only by reloading; email or
  in-app notifications would close the loop the brief describes.
- **Pagination and search** on the project and quote lists.
- **Roof types** are still listed on both sides (backend enum, frontend labels); they could be served
  like US states.
- **Operations**: a readiness check that fails when the database is down, CI running tests and lint, structured logging,
  migrations as a separate deploy step.
- **End-to-end tests** in a real browser (see TEST_PLAN.md).

## Time spent

_TODO: fill in, e.g. "about N hours over M days"._

## Use of AI assistants

<!-- Draft: check that this matches how you worked, and edit before submitting. -->

Built with Claude Code (Anthropic) as a pair programmer, driven by me through short instructions.
I chose the stack, the scope and the product rules, and reviewed and adjusted the results (for example
the homeowner/company-name rule).

The assistant was used to:
- scaffold the backend, the frontend and the Docker setup;
- implement the API, the service layer, migrations and the Vue pages and components;
- work through the concurrency design (row locking, lock order, stale-accept check) and write the
  tests that prove it, including checking that the race test fails without the locks;
- write and trim the test suites, and draft this README and TEST_PLAN.md.
