import json
import logging
from typing import Optional, Any
import redis.asyncio as aioredis
from app.config import settings

logger = logging.getLogger(__name__)

redis_client: Optional[aioredis.Redis] = None


async def init_cache() -> None:
    global redis_client
    logger.info("Connecting to Redis cache...")
    redis_client = aioredis.from_url(
        settings.redis_url,
        encoding="utf-8",
        decode_responses=True,
    )
    logger.info("Redis client connected.")


async def close_cache() -> None:
    global redis_client
    if redis_client:
        logger.info("Closing Redis connection...")
        await redis_client.aclose()
        redis_client = None


async def check_cache_health() -> bool:
    if not redis_client:
        return False
    try:
        res = await redis_client.ping()
        return res is True
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        return False


async def get_cached_json(key: str) -> Optional[Any]:
    if not redis_client:
        return None
    try:
        val = await redis_client.get(key)
        if val:
            return json.loads(val)
    except Exception as e:
        logger.warning(f"Error reading cache key {key}: {e}")
    return None


async def set_cached_json(key: str, data: Any, ttl: Optional[int] = None) -> None:
    if not redis_client:
        return
    try:
        ttl = ttl if ttl is not None else settings.cache_ttl_seconds
        await redis_client.set(key, json.dumps(data), ex=ttl)
    except Exception as e:
        logger.warning(f"Error setting cache key {key}: {e}")


async def invalidate_pattern(pattern: str) -> None:
    if not redis_client:
        return
    try:
        keys = await redis_client.keys(pattern)
        if keys:
            await redis_client.delete(*keys)
    except Exception as e:
        logger.warning(f"Error invalidating cache pattern {pattern}: {e}")
