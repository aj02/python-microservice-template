from __future__ import annotations

import uuid

from fastapi import APIRouter, Query, status

from app.api.deps import ItemServiceDep
from app.schemas.item import ItemCreate, ItemList, ItemRead, ItemUpdate

router = APIRouter(prefix="/items", tags=["items"])


@router.post(
    "",
    response_model=ItemRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an item",
)
async def create_item(payload: ItemCreate, service: ItemServiceDep) -> ItemRead:
    return await service.create(payload)


@router.get("", response_model=ItemList, summary="List items")
async def list_items(
    service: ItemServiceDep,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> ItemList:
    return await service.list(limit=limit, offset=offset)


@router.get("/{item_id}", response_model=ItemRead, summary="Get an item")
async def get_item(item_id: uuid.UUID, service: ItemServiceDep) -> ItemRead:
    return await service.get(item_id)


@router.patch("/{item_id}", response_model=ItemRead, summary="Update an item")
async def update_item(item_id: uuid.UUID, payload: ItemUpdate, service: ItemServiceDep) -> ItemRead:
    return await service.update(item_id, payload)


@router.delete(
    "/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an item",
)
async def delete_item(item_id: uuid.UUID, service: ItemServiceDep) -> None:
    await service.delete(item_id)
