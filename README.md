# Solar Match

Marketplace connecting homeowners who want solar panels with installers who compete for the job.
Monorepo with a FastAPI + PostgreSQL backend and a Vue 3 (Vite, TypeScript, Vue Router, Pinia) SPA.

## How it works

- **Homeowner**: registers, creates a project (address, ZIP, state, monthly bill, roof type, note),
  compares quotes side by side (sortable by total price, price per watt or warranty) and accepts one.
- **Installer**: registers with a company name, browses open projects filtered by state, submits one
  or more quotes per project, edits or withdraws them while pending and follows their status.

Rules that always hold, enforced by the backend (not the UI) and covered by `backend/tests/test_rules.py`:

- **People see only what is theirs.** Homeowners see their own projects and the quotes on them;
  installers see their own quotes. Someone else's project or quote answers 404, so ids can't be probed.
- **The address is protected.** Installers see ZIP code and state only. The street address (and the
  homeowner's name and email) appear for an installer only once *their* quote is accepted. This is
  decided in one place: `ProjectForInstaller.from_project` in `app/schemas/project.py`.
- **One winner.** Accepting a quote closes the project and declines every other pending quote,
  from any installer. A closed project takes no new quotes, edits or withdrawals.
  Project: `open` → `closed`. Quote: `pending` → `accepted` | `declined` | `withdrawn`.
- **Concurrency.** Every operation that changes quotes locks the project row first
  (`app/services/quotes.py`), so accept, submit, edit and withdraw on one project run one at a time.
  A partial unique index also makes a second accepted quote impossible in the database.
  Accept can send the `updated_at` the homeowner saw; if the installer edited the quote since, it is refused.
- **Price per watt** is computed by the backend: `total_price / (system_size_kw × 1000)`, rounded to
  2 decimals (half up). $21,000 for 7.5 kW → `"2.80"`. Sorting uses the same rounded value.
- **Money is exact.** Stored as `NUMERIC`, returned as decimal strings (`"21000.00"`), never floats.
  Nonsense input (0 kW, negative or sub-cent prices, `true` as a number, unknown fields) is refused
  with a 422 naming the field. CHECK constraints back this up in the database.

## Run everything with Docker

```bash
cp .env.example .env          # set POSTGRES_PASSWORD and SECRET_KEY
docker compose up --build     # add -d to run in the background
```

| Service | What it is | URL |
| --- | --- | --- |
| `frontend` | Vue build served by nginx; proxies `/api` to the backend | http://localhost:8080 |
| `backend` | FastAPI; runs `alembic upgrade head` on every start | http://localhost:8000/docs |
| `db` | PostgreSQL 18, data in the `db-data` volume (not exposed to the host) | — |

```bash
docker compose logs -f backend               # follow backend logs
docker compose exec db psql -U solar_match   # SQL shell
docker compose up -d --build backend         # rebuild after backend changes
docker compose down                          # stop (data is kept)
docker compose down -v                       # stop and delete the database volume
```

For day-to-day development with hot reload, run the backend and frontend locally as below.

### Backend

All backend commands run from `backend/`:

```bash
cd backend
uv sync                                # creates backend/.venv and installs dependencies
cp .env.example .env                   # then set DATABASE_URL and SECRET_KEY
createdb solar_match
uv run alembic upgrade head            # create the tables
uv run fastapi dev app/main.py         # http://localhost:8000, docs at /docs
```

Migrations:

```bash
uv run alembic revision --autogenerate -m "describe change"
uv run alembic upgrade head
uv run alembic current                 # which migration the database is at
```

Tests use a separate `solar_match_test` database (`createdb solar_match_test`, or point
`TEST_DATABASE_URL` elsewhere):

```bash
uv run pytest
uv run ruff check . && uv run ruff format .
```

## Frontend

```bash
cd frontend
npm install
npm run dev                            # http://localhost:5173
```

The Vite dev server proxies `/api` to `http://localhost:8000`, so the frontend calls `/api/v1/...` without CORS setup in development.

Tests (Vitest + Vue Test Utils, `fetch` is stubbed so no backend is needed):

```bash
npm run test:unit                      # watch mode; `npx vitest run` for a single run
```

Other scripts: `npm run build`, `npm run lint`, `npm run format`, `npm run type-check`.
