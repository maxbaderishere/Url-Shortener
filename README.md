# URL Shortener

A small URL shortening service built with FastAPI, async SQLAlchemy, PostgreSQL, Taskiq and Redis. It stores a long URL under a random 6-character slug, redirects visitors from the short link to the original address and counts visits in a background worker.

## Requirements

- Docker with Docker Compose, or
- Python 3.12+, [uv](https://docs.astral.sh/uv/) and running PostgreSQL and Redis servers

## Run with Docker

```bash
cp .env.example .env
# edit .env: set SECRET_KEY and POSTGRES_PASSWORD
docker compose up --build
```

The service is available at http://127.0.0.1:8000. Tables are created on startup. Compose also starts PostgreSQL, Redis and the worker that counts visits.

## Run locally

Create a PostgreSQL database, then:

```bash
cp .env.example .env
# edit .env: set DATABASE_URL, REDIS_URL and SECRET_KEY
uv sync
uv run uvicorn main:app --reload
```

Start the worker in a second terminal, otherwise visits stay in the queue and are not counted:

```bash
uv run taskiq worker src.tasks:broker
```

## Usage

Interactive API documentation is at http://127.0.0.1:8000/docs.

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/` | Creates a short link from the JSON body `{"long_url": "<url>"}` and returns it as a JSON string |
| `GET` | `/{slug}` | Redirects (302) to the original URL and queues a visit for counting |

Create a short link (`long_url` must be a valid `http` or `https` URL, otherwise the API responds with 422):

```bash
curl -X POST "http://127.0.0.1:8000/" \
  -H "Content-Type: application/json" \
  -d '{"long_url": "https://example.com/some/page"}'
```

```json
"http://127.0.0.1:8000/YsUBbL"
```

## Configuration

Settings are read from environment variables or `.env`.

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `DATABASE_URL` | Local runs | – | `postgresql+asyncpg://USER:PASSWORD@HOST:PORT/DB_NAME`. Docker Compose builds it from the `POSTGRES_*` variables |
| `REDIS_URL` | Local runs | – | `redis://HOST:PORT/DB_NUMBER`, the task queue. Docker Compose sets it to its own Redis container |
| `SECRET_KEY` | Yes | – | Application secret, reserved for future use |
| `BASE_URL` | No | `http://127.0.0.1:8000` | Prefix of generated short links. Not passed to the container by `docker-compose.yml` |
| `DEBUG` | No | `false` | Debug flag, reserved for future use |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Docker | – | Credentials for the database container |
| `APP_PORT` | No | `8000` | Host port of the app container |

## Tests

Unit tests need no external services:

```bash
uv run pytest tests/unit
```

Integration tests start temporary PostgreSQL and Redis containers, so Docker must be running. They do not use the database from `.env`. Run everything with a coverage report:

```bash
uv run pytest --cov
```

The tests cover 100% of lines and branches in `main.py` and `src/`.

## Project structure

```text
main.py                 FastAPI application and routes
src/core/config.py      Settings
src/db/                 Database engine, sessions and table creation
src/models/             SQLAlchemy models
src/schemas/            Pydantic request schemas
src/slug_generator.py   Random slug generation
src/tasks.py            Taskiq broker and the visit counting task
tests/unit/             Tests without external services
tests/integration/      Tests with real PostgreSQL and Redis
```

## Known limitations

- Redirects depend on Redis: if it is unavailable, `GET /{slug}` responds with 500.
- The queue keeps about the last 10,000 visits. If the worker falls further behind, the oldest ones are not counted.
- Visit counts are stored in the `clicks` column, but the API does not return them yet.

## To-do

- [x] Count link visits in background tasks with [Taskiq](https://taskiq-python.github.io/) and Redis
- [x] Cover the code with unit and integration tests (100% coverage)
- [x] Fix broken short links: `POST /` could return a link that was not saved when a random slug was already taken or the same URL was sent in parallel requests
