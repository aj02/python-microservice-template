from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ConflictError, NotFoundError
from app.models.item import Item
from app.repositories.item import ItemRepository
from app.schemas.item import ItemCreate, ItemList, ItemRead, ItemUpdate


class ItemService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repo = ItemRepository(session)

    async def create(self, payload: ItemCreate) -> ItemRead:
        if await self._repo.get_by_name(payload.name) is not None:
            raise ConflictError(f"Item with name {payload.name!r} already exists.")
        item = Item(**payload.model_dump())
        await self._repo.add(item)
        await self._session.commit()
        return ItemRead.model_validate(item)

    async def get(self, item_id: uuid.UUID) -> ItemRead:
        item = await self._repo.get(item_id)
        if item is None:
            raise NotFoundError(f"Item {item_id} not found.")
        return ItemRead.model_validate(item)

    async def list(self, *, limit: int, offset: int) -> ItemList:
        items, total = await self._repo.list(limit=limit, offset=offset)
        return ItemList(
            items=[ItemRead.model_validate(item) for item in items],
            total=total,
            limit=limit,
            offset=offset,
        )

    async def update(self, item_id: uuid.UUID, payload: ItemUpdate) -> ItemRead:
        item = await self._repo.get(item_id)
        if item is None:
            raise NotFoundError(f"Item {item_id} not found.")
        changes = payload.model_dump(exclude_unset=True)
        if "name" in changes and changes["name"] != item.name:
            existing = await self._repo.get_by_name(changes["name"])
            if existing is not None and existing.id != item.id:
                raise ConflictError(f"Item with name {changes['name']!r} already exists.")
        for field, value in changes.items():
            setattr(item, field, value)
        await self._session.flush()
        await self._session.commit()
        await self._session.refresh(item)
        return ItemRead.model_validate(item)

    async def delete(self, item_id: uuid.UUID) -> None:
        item = await self._repo.get(item_id)
        if item is None:
            raise NotFoundError(f"Item {item_id} not found.")
        await self._repo.delete(item)
        await self._session.commit()
