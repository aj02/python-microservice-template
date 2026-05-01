from __future__ import annotations

from app.models.item import Item
from app.repositories.item import ItemRepository
from sqlalchemy.ext.asyncio import AsyncSession


async def test_add_and_get_by_name(session: AsyncSession) -> None:
    repo = ItemRepository(session)
    item = Item(name="alpha", description=None, price_cents=10)

    await repo.add(item)
    await session.commit()

    fetched = await repo.get_by_name("alpha")
    assert fetched is not None
    assert fetched.id == item.id


async def test_list_returns_total_and_paginated_rows(session: AsyncSession) -> None:
    repo = ItemRepository(session)
    for i in range(5):
        await repo.add(Item(name=f"row-{i}", price_cents=i))
    await session.commit()

    items, total = await repo.list(limit=2, offset=0)

    assert total == 5
    assert len(items) == 2


async def test_delete_removes_row(session: AsyncSession) -> None:
    repo = ItemRepository(session)
    item = Item(name="gone", price_cents=1)
    await repo.add(item)
    await session.commit()

    await repo.delete(item)
    await session.commit()

    assert await repo.get(item.id) is None
