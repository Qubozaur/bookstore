"""Cache-aside for catalog reads.

Every key embeds the current value of ``catalog:version``. Bumping that counter
makes all old entries unreachable at once (they expire on their own TTL), so
invalidation is a single INCR instead of scanning for keys.
"""

import hashlib
import json
import logging
from collections.abc import Callable
from typing import Any

from redis import Redis, RedisError

from app.config import get_settings

logger = logging.getLogger(__name__)

VERSION_KEY = "catalog:version"


def _make_key(redis: Redis, name: str, params: dict[str, Any]) -> str:
    version = redis.get(VERSION_KEY) or "0"
    payload = json.dumps(params, sort_keys=True, default=str)
    digest = hashlib.sha256(payload.encode()).hexdigest()[:24]
    return f"catalog:v{version}:{name}:{digest}"


def get_or_load(redis: Redis, name: str, params: dict[str, Any], load: Callable[[], Any]) -> Any:
    """Return a cached JSON-serializable value, or compute it with ``load`` and cache it."""
    key: str | None = None
    try:
        key = _make_key(redis, name, params)
        cached = redis.get(key)
        if cached is not None:
            return json.loads(cached)
    except RedisError:
        logger.warning("Catalog cache read failed, loading from database", exc_info=True)

    value = load()

    if key is not None:
        try:
            redis.set(key, json.dumps(value), ex=get_settings().catalog_cache_ttl_seconds)
        except RedisError:
            logger.warning("Catalog cache write failed", exc_info=True)
    return value


def invalidate_catalog(redis: Redis) -> None:
    try:
        redis.incr(VERSION_KEY)
    except RedisError:
        logger.warning("Catalog cache invalidation failed", exc_info=True)
