import json

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.config import settings
from app.schemas import ProjectRead


_redis: Redis | None = None


def project_list_key(owner_id: int) -> str:
    return f"projects:owner:{owner_id}"


async def get_redis() -> Redis | None:
    global _redis
    if not settings.redis_url:
        return None
    if _redis is None:
        _redis = Redis.from_url(settings.redis_url, decode_responses=True)
    return _redis


async def get_cached_projects(owner_id: int) -> list[ProjectRead] | None:
    client = await get_redis()
    if client is None:
        return None
    try:
        cached = await client.get(project_list_key(owner_id))
        if cached is None:
            return None
        return [ProjectRead.model_validate(item) for item in json.loads(cached)]
    except (RedisError, ValueError, TypeError):
        return None


async def cache_projects(owner_id: int, projects: list[ProjectRead]) -> None:
    client = await get_redis()
    if client is None:
        return
    try:
        payload = json.dumps([item.model_dump() for item in projects])
        await client.setex(project_list_key(owner_id), settings.cache_ttl_seconds, payload)
    except RedisError:
        return


async def invalidate_projects_cache(owner_id: int) -> None:
    client = await get_redis()
    if client is None:
        return
    try:
        await client.delete(project_list_key(owner_id))
    except RedisError:
        return


async def close_redis() -> None:
    global _redis
    if _redis is not None:
        await _redis.aclose()
        _redis = None
