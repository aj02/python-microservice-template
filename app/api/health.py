from __future__ import annotations

import asyncio

from fastapi import APIRouter, Response, status
from pydantic import BaseModel
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.deps import DbSession, RedisClient
from app.core.logging import get_logger

router = APIRouter(tags=["health"])
logger = get_logger(__name__)


class HealthResponse(BaseModel):
    status: str


class DependencyStatus(BaseModel):
    ok: bool
    error: str | None = None


class ReadinessResponse(BaseModel):
    status: str
    database: DependencyStatus
    redis: DependencyStatus


@router.get("/health", response_model=HealthResponse, summary="Liveness probe")
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


async def _check_database(session: DbSession) -> DependencyStatus:
    try:
        await session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.warning("readiness_db_failed", error=str(exc))
        return DependencyStatus(ok=False, error=exc.__class__.__name__)
    return DependencyStatus(ok=True)


async def _check_redis(redis: RedisClient) -> DependencyStatus:
    try:
        pong = await redis.ping()
    except (RedisError, OSError, TimeoutError) as exc:
        logger.warning("readiness_redis_failed", error=str(exc))
        return DependencyStatus(ok=False, error=exc.__class__.__name__)
    if not pong:
        return DependencyStatus(ok=False, error="ping_returned_false")
    return DependencyStatus(ok=True)


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Readiness probe",
    responses={503: {"model": ReadinessResponse}},
)
async def ready(
    response: Response,
    session: DbSession,
    redis: RedisClient,
) -> ReadinessResponse:
    db_status, redis_status = await asyncio.gather(
        _check_database(session),
        _check_redis(redis),
    )
    healthy = db_status.ok and redis_status.ok
    if not healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return ReadinessResponse(
        status="ready" if healthy else "not_ready",
        database=db_status,
        redis=redis_status,
    )
