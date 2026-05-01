from __future__ import annotations

from httpx import AsyncClient


async def test_health_returns_ok(client: AsyncClient) -> None:
    response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert "X-Request-ID" in response.headers


async def test_ready_returns_ok_when_dependencies_healthy(client: AsyncClient) -> None:
    response = await client.get("/ready")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["database"]["ok"] is True
    assert body["redis"]["ok"] is True


async def test_ready_returns_503_when_redis_down(client: AsyncClient, fake_redis: object) -> None:
    async def _broken_ping() -> bool:
        raise OSError("redis offline")

    fake_redis.ping = _broken_ping  # type: ignore[attr-defined]

    response = await client.get("/ready")

    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "not_ready"
    assert body["redis"]["ok"] is False
