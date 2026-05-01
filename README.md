# python-microservice-template

A production-ready FastAPI microservice template. Fork it and ship a service in
under 5 minutes.

---

## Features

- **FastAPI + uvicorn** with a clean route → schema → service → repository → model layering.
- **Pydantic v2** for request/response models and **pydantic-settings** for env-based config.
- **SQLAlchemy 2.0 (async)** with **Alembic** migrations and a Postgres 16 stack.
- **Redis 7** wired in (used by `/ready` out of the box, ready for caching/queues).
- **structlog** JSON logs with per-request correlation IDs and access logs.
- **Consistent JSON error envelope** (`{"error": {"code", "message", "request_id"}}`) across all failure modes.
- **ruff** for lint + format and **mypy** in strict mode.
- **pytest + httpx** with an in-memory SQLite + fakeredis test stack — no Docker needed to run tests.
- **Multi-stage Dockerfile** (slim base, non-root user, builder/runtime split, healthcheck).
- **docker-compose** for the full app + Postgres + Redis dev loop.
- **GitHub Actions CI** — lint, format check, type check, test, Docker build.
- **pre-commit** hooks for ruff (`pre-commit install` to enable).

## Quickstart (5 minutes)

Prereqs: Docker + Docker Compose, or Python 3.12 if you'd rather run locally.

```bash
git clone <your-fork-url> my-service
cd my-service
cp .env.example .env

# Start app + Postgres + Redis. Migrations run automatically on first boot.
make up
```

The service is now live:

- API: <http://localhost:8000>
- Swagger UI: <http://localhost:8000/docs>
- ReDoc: <http://localhost:8000/redoc>
- Health: <http://localhost:8000/health>
- Readiness: <http://localhost:8000/ready>

Try it:

```bash
curl -s -X POST http://localhost:8000/items \
  -H 'content-type: application/json' \
  -d '{"name":"widget","description":"first item","price_cents":1999}' | jq

curl -s http://localhost:8000/items | jq
```

### Local development without Docker

```bash
python -m venv .venv && source .venv/bin/activate   # or .venv\Scripts\activate on Windows
make install
make test           # runs against in-memory SQLite + fakeredis
make lint
make typecheck
```

## Endpoints

| Method | Path                | Purpose                                     |
| ------ | ------------------- | ------------------------------------------- |
| GET    | `/health`           | Liveness probe — no external deps           |
| GET    | `/ready`            | Readiness probe — verifies DB + Redis       |
| POST   | `/items`            | Create an item                              |
| GET    | `/items`            | List items (`limit`, `offset`)              |
| GET    | `/items/{item_id}`  | Get an item                                 |
| PATCH  | `/items/{item_id}`  | Partially update an item                    |
| DELETE | `/items/{item_id}`  | Delete an item                              |

## Project structure

```
app/
  api/           HTTP layer — routers, dependency wiring, request/response shape
  core/          Config, structured logging, error envelope, middleware
  db/            Async SQLAlchemy engine/session, declarative base, Redis client
  models/        ORM models (`Item`)
  schemas/       Pydantic request/response models
  repositories/  Data access — pure SQL, no business logic
  services/      Domain logic — orchestrates repositories, raises domain errors
  main.py        `create_app()` factory + lifespan
alembic/         Migrations (env.py wired to `Base.metadata`)
tests/           pytest tests mirroring the package layout
Dockerfile       Multi-stage build, non-root, healthcheck
docker-compose.yml  app + Postgres 16 + Redis 7
```

## Architecture decisions

- **Layered architecture (route → schema → service → repository → model).** Routes only translate HTTP; services own business rules and transactions; repositories isolate SQL. Easy to test each layer in isolation and swap implementations.
- **Async SQLAlchemy 2.0 with `asyncpg`.** Async all the way down avoids thread-pool bottlenecks under load. Alembic still uses the sync `psycopg2` driver because Alembic itself is synchronous.
- **Database-agnostic `Uuid` column type.** Lets the same model run on Postgres in prod and SQLite for fast tests, without test-specific hacks.
- **Pydantic v2 + pydantic-settings.** Settings load from env vars only — the same image runs in any environment by changing config, never code.
- **structlog + ContextVars for request IDs.** Every log line in a request is automatically tagged with the same `request_id`, propagated to clients via the `X-Request-ID` response header.
- **Single error envelope.** Domain errors (`AppError` subclasses), validation errors, and uncaught exceptions all return `{"error": {"code", "message", "request_id"}}` with the right status code. Clients only need to parse one shape.
- **Liveness vs readiness split.** `/health` is dependency-free so an orchestrator never restarts a healthy pod because the DB blipped; `/ready` reflects whether the pod should receive traffic.
- **Multi-stage Dockerfile, non-root user, slim base.** Build deps (`libpq-dev`, compilers) stay out of the final image; the runtime image only has `libpq5` and the venv. Smaller image, smaller attack surface.
- **Tests run without Docker.** SQLite + `fakeredis` give correctness coverage in milliseconds; Postgres-specific behavior is exercised in integration tests against the real stack via `docker compose`.
- **Ruff for lint + format (no black, no isort).** One tool, one config, faster CI.
- **Mypy strict.** Type errors caught before runtime; FastAPI dependencies + Pydantic models give the type checker enough to be useful.

## Common workflows

```bash
make up                        # start the stack
make down                      # stop and wipe volumes
make logs                      # tail app logs
make test                      # run pytest with coverage
make lint                      # ruff check + format check
make format                    # auto-fix lint and format
make typecheck                 # mypy strict
make migrate                   # apply pending Alembic migrations
make revision m="add foo"      # autogenerate a new migration
make shell                     # bash inside the running app container
```

## Configuration

All config comes from environment variables. See [`.env.example`](.env.example).

| Variable                  | Default                                              | Notes                                |
| ------------------------- | ---------------------------------------------------- | ------------------------------------ |
| `APP_ENV`                 | `development`                                        | One of dev/test/staging/production   |
| `APP_DEBUG`               | `false`                                              | Enables Swagger UI extras            |
| `APP_LOG_LEVEL`           | `INFO`                                               |                                       |
| `DATABASE_URL`            | `postgresql+asyncpg://app:app@db:5432/app`           | Used by the app at runtime           |
| `DATABASE_SYNC_URL`       | `postgresql+psycopg2://app:app@db:5432/app`          | Used by Alembic                      |
| `DATABASE_POOL_SIZE`      | `5`                                                  |                                      |
| `DATABASE_MAX_OVERFLOW`   | `10`                                                 |                                      |
| `REDIS_URL`               | `redis://redis:6379/0`                               |                                      |
| `REDIS_TIMEOUT_SECONDS`   | `2`                                                  | Used for both connect and operations |
| `CORS_ORIGINS`            | `*`                                                  | Comma-separated list                 |

## Deploying to AWS ECS / Fargate

This template is infra-agnostic — bring your own Terraform/CDK/Pulumi. A typical setup:

1. **Image registry.** Push `Dockerfile`'s output to ECR (`docker buildx build --platform linux/amd64 ...`). The image is multi-stage, ~150 MB, and runs as UID 1001 — set Fargate `user` accordingly.
2. **Task definition.**
   - One container, port `8000`.
   - `APP_ENV=production`, `APP_DEBUG=false`, `APP_LOG_LEVEL=INFO`.
   - Pull `DATABASE_URL` and `REDIS_URL` from **AWS Secrets Manager** (use `secrets` block, not `environment`).
   - Set `awslogs` log driver — the container already emits structured JSON, so CloudWatch Logs Insights queries against `request_id`, `path`, `status_code`, etc., work immediately.
3. **Networking.** Run tasks in private subnets; put an ALB in front. ALB target group → port 8000.
4. **Health checks.**
   - ALB target group: `GET /health`, 200, 10s interval.
   - Container health check: already in the Dockerfile (`HEALTHCHECK`).
   - For draining behavior, also wire `/ready` to a higher-level readiness gate if you use one.
5. **Database.** RDS Postgres 16 in the same VPC. Set `DATABASE_POOL_SIZE` to roughly `(max_connections / task_count) − slack`.
6. **Cache.** ElastiCache Redis 7 in the same VPC.
7. **Migrations.** Run `alembic upgrade head` as a one-shot ECS task (or a CodeBuild step) gated **before** the new task set is rolled out. Don't run migrations from the app container at startup in production — concurrent boots race.
8. **Autoscaling.** Target tracking on ALB request count + CPU. The app is stateless; horizontal scale is the only knob you need.
9. **Observability.** CloudWatch Logs is enough to start; add OTLP traces by dropping in `opentelemetry-instrumentation-fastapi` when you need them.
10. **Secrets rotation.** RDS rotation works because `DATABASE_URL` is read fresh on each container start; restart the service after rotation.

## Adding a new resource

The `Item` resource is the example. To add `User`:

1. **Model** → `app/models/user.py` (subclass `Base`, optionally `TimestampMixin`).
2. **Schemas** → `app/schemas/user.py` (`UserBase`, `UserCreate`, `UserUpdate`, `UserRead`).
3. **Repository** → `app/repositories/user.py` (only SQL, no business rules).
4. **Service** → `app/services/user.py` (orchestrates the repo, raises `AppError` subclasses, owns `commit()`).
5. **Router** → `app/api/users.py`, then register it in `app/api/router.py`.
6. **Migration** → `make revision m="add users"`, review, then `make migrate`.
7. **Tests** → mirror the layout under `tests/`.

## Troubleshooting

**Port already in use (8000, 5432, or 6379).** Drop a `docker-compose.override.yml`
next to `docker-compose.yml` to remap or hide ports — it's git-ignored, so it
stays local to your machine:

```yaml
# docker-compose.override.yml
services:
  app:
    ports: !override
      - "8080:8000"   # expose the app on host 8080 instead of 8000
  redis:
    ports: !reset []  # don't publish Redis to the host at all
  db:
    ports: !reset []  # ditto for Postgres
```

`!override` and `!reset` require Docker Compose ≥ 2.24.

**`/ready` returns 503.** Check `docker compose logs app` and `docker compose ps`.
The response body tells you whether DB, Redis, or both are unreachable; the
container logs give the underlying error class and stack.

**Tests fail locally but CI is green.** The test suite uses SQLite + fakeredis,
not the real Postgres/Redis stack. If a test depends on Postgres-only behavior
(e.g. `JSONB`, partial indexes), mark it `@pytest.mark.integration` and run it
against `docker compose up -d db redis` instead.

## License

MIT — see `pyproject.toml`.
