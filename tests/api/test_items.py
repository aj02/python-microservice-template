from __future__ import annotations

import uuid

from httpx import AsyncClient


async def test_create_item_returns_201(client: AsyncClient) -> None:
    payload = {"name": "widget", "description": "a thing", "price_cents": 1999}

    response = await client.post("/items", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "widget"
    assert body["description"] == "a thing"
    assert body["price_cents"] == 1999
    assert uuid.UUID(body["id"])


async def test_create_item_rejects_duplicate_name(client: AsyncClient) -> None:
    payload = {"name": "dup", "price_cents": 100}
    await client.post("/items", json=payload)

    response = await client.post("/items", json=payload)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


async def test_create_item_validation_error(client: AsyncClient) -> None:
    response = await client.post("/items", json={"name": "", "price_cents": -1})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


async def test_get_item_returns_404_for_missing(client: AsyncClient) -> None:
    response = await client.get(f"/items/{uuid.uuid4()}")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


async def test_list_items_pagination(client: AsyncClient) -> None:
    for i in range(3):
        await client.post("/items", json={"name": f"item-{i}", "price_cents": i})

    response = await client.get("/items", params={"limit": 2, "offset": 0})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert len(body["items"]) == 2
    assert body["limit"] == 2
    assert body["offset"] == 0


async def test_update_item_partial(client: AsyncClient) -> None:
    create = await client.post("/items", json={"name": "orig", "price_cents": 100})
    item_id = create.json()["id"]

    response = await client.patch(f"/items/{item_id}", json={"price_cents": 250})

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "orig"
    assert body["price_cents"] == 250


async def test_delete_item(client: AsyncClient) -> None:
    create = await client.post("/items", json={"name": "todelete", "price_cents": 1})
    item_id = create.json()["id"]

    response = await client.delete(f"/items/{item_id}")
    assert response.status_code == 204

    follow_up = await client.get(f"/items/{item_id}")
    assert follow_up.status_code == 404
