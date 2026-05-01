from __future__ import annotations

import uuid

import pytest
from app.core.errors import ConflictError, NotFoundError
from app.schemas.item import ItemCreate, ItemUpdate
from app.services.item import ItemService
from sqlalchemy.ext.asyncio import AsyncSession


async def test_create_then_get(session: AsyncSession) -> None:
    service = ItemService(session)

    created = await service.create(ItemCreate(name="svc", price_cents=42))
    fetched = await service.get(created.id)

    assert fetched.id == created.id
    assert fetched.price_cents == 42


async def test_create_duplicate_raises_conflict(session: AsyncSession) -> None:
    service = ItemService(session)
    await service.create(ItemCreate(name="dup", price_cents=1))

    with pytest.raises(ConflictError):
        await service.create(ItemCreate(name="dup", price_cents=2))


async def test_get_missing_raises_not_found(session: AsyncSession) -> None:
    service = ItemService(session)

    with pytest.raises(NotFoundError):
        await service.get(uuid.uuid4())


async def test_update_changes_only_supplied_fields(session: AsyncSession) -> None:
    service = ItemService(session)
    item = await service.create(ItemCreate(name="up", description="orig", price_cents=10))

    updated = await service.update(item.id, ItemUpdate(price_cents=99))

    assert updated.name == "up"
    assert updated.description == "orig"
    assert updated.price_cents == 99


async def test_delete_then_get_raises_not_found(session: AsyncSession) -> None:
    service = ItemService(session)
    item = await service.create(ItemCreate(name="byebye", price_cents=1))

    await service.delete(item.id)

    with pytest.raises(NotFoundError):
        await service.get(item.id)
