from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.item import Item


class ItemRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, item_id: uuid.UUID) -> Item | None:
        return await self._session.get(Item, item_id)

    async def get_by_name(self, name: str) -> Item | None:
        result = await self._session.execute(select(Item).where(Item.name == name))
        return result.scalar_one_or_none()

    async def list(self, *, limit: int, offset: int) -> tuple[list[Item], int]:
        total = await self._session.scalar(select(func.count(Item.id)))
        result = await self._session.execute(
            select(Item).order_by(Item.created_at.desc()).limit(limit).offset(offset)
        )
        return list(result.scalars().all()), int(total or 0)

    async def add(self, item: Item) -> Item:
        self._session.add(item)
        await self._session.flush()
        await self._session.refresh(item)
        return item

    async def delete(self, item: Item) -> None:
        await self._session.delete(item)
        await self._session.flush()
