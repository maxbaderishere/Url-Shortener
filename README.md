# URL Shortener

A small URL shortening service built with FastAPI, async SQLAlchemy and PostgreSQL. It stores a long URL under a random 6-character slug and redirects visitors from the short link to the original address.

## Requirements

- Docker with Docker Compose, or
- Python 3.12+, [uv](https://docs.astral.sh/uv/) and a running PostgreSQL server

## Run with Docker

```bash
cp .env.example .env
# edit .env: set SECRET_KEY and POSTGRES_PASSWORD
docker compose up --build
```

The service is available at http://127.0.0.1:8000. Tables are created on startup.

## Run locally

Create a PostgreSQL database, then:

```bash
cp .env.example .env
# edit .env: set DATABASE_URL and SECRET_KEY
uv sync
uv run uvicorn main:app --reload
```

## Usage

Interactive API documentation is at http://127.0.0.1:8000/docs.

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/` | Creates a short link from the JSON body `{"long_url": "<url>"}` and returns it as a JSON string |
| `GET` | `/{slug}` | Redirects (302) to the original URL |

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
| `SECRET_KEY` | Yes | – | Application secret, reserved for future use |
| `BASE_URL` | No | `http://127.0.0.1:8000` | Prefix of generated short links. Not passed to the container by `docker-compose.yml` |
| `DEBUG` | No | `false` | Debug flag, reserved for future use |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Docker | – | Credentials for the database container |
| `APP_PORT` | No | `8000` | Host port of the app container |

## Project structure

```text
main.py                 FastAPI application and routes
src/core/config.py      Settings
src/db/                 Database engine, sessions and table creation
src/models/             SQLAlchemy models
src/schemas/            Pydantic request schemas
src/slug_generator.py   Random slug generation
```

## Known limitations

- The `clicks` column exists, but visits are not counted yet.

## To-do

- [ ] Count link visits in background tasks with [Taskiq](https://taskiq-python.github.io/) and Redis
