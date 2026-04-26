# Franky

Async FastAPI service for managing appointments. It uses SQLModel with SQLite (via `aiosqlite`), optional Alembic migrations, and a small middleware layer that wraps successful JSON responses in a uniform envelope.

## Requirements

- [Python](https://www.python.org/) 3.13+
- [uv](https://docs.astral.sh/uv/) for dependency management and running commands

## Project structure

```
franky/
├── main.py                 # FastAPI app, lifespan, route registration
├── README.md
├── alembic.ini             # Alembic configuration (DB URL for CLI migrations)
├── pyproject.toml          # Dependencies, pytest options, and project metadata
├── uv.lock                 # Locked dependency versions
├── migrations/             # Alembic migration environment
│   ├── env.py              # Async engine; SQLModel metadata for autogenerate
│   ├── script.py.mako      # Template for new revision files
│   ├── README              # Alembic-generated readme
│   └── versions/           # Revision scripts (e.g. initial schema)
├── tests/                  # Pytest suite (`pythonpath` includes repo root)
│   ├── conftest.py         # Test DB env, schema reset, async HTTP client fixture
│   └── test_appointments_api.py
└── src/
    ├── core/               # Shared infrastructure
    │   ├── config.py       # Settings (env / `.env`)
    │   ├── dependencies.py # Async SQLAlchemy engine and session
    │   ├── exceptions.py   # Exception handlers
    │   ├── logging.py
    │   ├── middlewares.py  # Unified JSON response wrapper
    │   └── models.py       # `IResponse`, pagination types
    └── appointments/       # Appointments domain
        ├── dependencies.py # Service DI
        ├── models.py       # SQLModel entities and request/response schemas
        ├── router.py       # HTTP routes under `/appointments`
        └── service.py      # Business logic
```

Tests use a dedicated relative SQLite filename (see `tests/conftest.py`) so they do not clash with your local `DB_NAME` in `.env`. Temporary files match `.pytest_franky_*.sqlite` (ignored in `.gitignore`).

## Libraries

Declared in `pyproject.toml` (installed with `uv sync`):

| Package | Role |
|--------|------|
| **FastAPI** (`fastapi[standard]`) | HTTP API, validation, OpenAPI, CLI helpers |
| **Uvicorn** | ASGI server |
| **SQLModel** | Models and Pydantic schemas on top of SQLAlchemy |
| **aiosqlite** | Async SQLite driver |
| **Alembic** | Schema migrations |
| **pydantic-settings** | Typed configuration |
| **python-dotenv** | Load `.env` for local development |
| **httpx** | HTTP client (async API tests via `httpx.AsyncClient`, outbound calls) |
| **pytest** / **pytest-asyncio** | Test runner and async fixtures (`pytest` config in `pyproject.toml`) |

## Configuration

Create a `.env` file in the project root, for example:

```env
DB_NAME=db.sqlite3
```

The app reads at least:

| Variable | Purpose |
|----------|---------|
| `DB_NAME` | SQLite filename used by the app (e.g. `db.sqlite3`). The async URL is `sqlite+aiosqlite:///./{DB_NAME}`. |

`alembic.ini` contains `sqlalchemy.url` used **only when you run the Alembic CLI**. Keep that URL consistent with `DB_NAME` (same database file), or point Alembic at the same database your app uses.

## How to run

From the repository root:

```bash
uv sync
```

Set `DB_NAME` in `.env`, then start the API (either command works):

```bash
uv run fastapi dev main.py
```

```bash
uv run uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

- Interactive docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)  
- OpenAPI JSON: [http://127.0.0.1:8000/openapi.json](http://127.0.0.1:8000/openapi.json)

On startup, the app runs `SQLModel.metadata.create_all` against the configured engine so tables exist without running Alembic. For production or team workflows, prefer driving schema changes through Alembic and consider turning off automatic `create_all` once migrations are authoritative.

## Tests

From the repository root:

```bash
uv run pytest
```

Run only the appointments HTTP tests:

```bash
uv run pytest tests/test_appointments_api.py -v
```

Pytest is configured under `[tool.pytest.ini_options]` in `pyproject.toml` (`asyncio_mode`, `testpaths`, `pythonpath` so `main` imports as `main` from the project root).

## APIs

Base URL: `http://127.0.0.1:8000` (default Uvicorn port).

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Health-style hello response |
| GET | `/error` | Throws an exception (useful for testing error handling) |
| POST | `/appointments/` | Create an appointment (201) |
| GET | `/appointments/` | List appointments (`offset`, `limit` query params) |
| GET | `/appointments/{appointment_id}` | Get one appointment |
| PATCH | `/appointments/{appointment_id}` | Partial update |
| DELETE | `/appointments/{appointment_id}` | Delete (204) |

Appointment fields (create/read) include `title`, optional `description`, `start_time`, `end_time`, optional `location`, and `status` (`scheduled` \| `completed` \| `cancelled`). List uses `offset` (default `0`) and `limit` (default `20`, max `100`).

### Response shape

Successful JSON responses (except `/openapi.json`, `/docs`, `/redoc`) are wrapped by middleware into:

```json
{ "success": true, "message": "Operation successful", "data": <payload> }
```

Errors are handled by the registered exception handlers and are not necessarily wrapped the same way.

## How to apply migrations

Run Alembic from the project root so `alembic.ini` and `migrations/` resolve correctly:

```bash
uv run alembic upgrade head
```

Other common commands:

```bash
uv run alembic current          # show current revision
uv run alembic history          # list revisions
uv run alembic revision --autogenerate -m "describe change"
```

Ensure `sqlalchemy.url` in `alembic.ini` targets the same SQLite file as the running app (`DB_NAME`).
