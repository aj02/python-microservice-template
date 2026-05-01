from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING, Annotated

from fastapi import Depends
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.redis import get_redis
from app.db.session import get_session
from app.services.item import ItemService

DbSession = Annotated[AsyncSession, Depends(get_session)]

if TYPE_CHECKING:
    RedisClient = Annotated[Redis[str], Depends(get_redis)]
else:
    RedisClient = Annotated[Redis, Depends(get_redis)]


async def get_item_service(session: DbSession) -> AsyncGenerator[ItemService, None]:
    yield ItemService(session)


ItemServiceDep = Annotated[ItemService, Depends(get_item_service)]
