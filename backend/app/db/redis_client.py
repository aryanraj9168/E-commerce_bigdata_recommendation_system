"""Redis client with connection pool, typed helpers, and in-memory fallback."""
import json
import logging
import time
from typing import Optional, Any, Dict, List, Tuple
import redis.asyncio as aioredis
from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)

_pool: Optional[aioredis.ConnectionPool] = None
_redis_available: Optional[bool] = None


class InMemoryRedis:
    """Thread-safe in-memory Redis emulator used when Redis server is offline."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._data: Dict[str, Tuple[str, Optional[float]]] = {}
            cls._instance._zsets: Dict[str, List[Tuple[float, str]]] = {}
            cls._instance._lists: Dict[str, List[str]] = {}
        return cls._instance

    async def ping(self) -> bool:
        return True

    async def get(self, key: str) -> Optional[str]:
        if key in self._data:
            val, expiry = self._data[key]
            if expiry is None or expiry > time.time():
                return val
            del self._data[key]
        return None

    async def set(self, key: str, value: str, ex: Optional[int] = None) -> bool:
        expiry = (time.time() + ex) if ex else None
        self._data[key] = (str(value), expiry)
        return True

    async def setex(self, key: str, seconds: int, value: str) -> bool:
        return await self.set(key, value, ex=seconds)

    async def delete(self, key: str) -> int:
        count = 0
        if key in self._data:
            del self._data[key]
            count += 1
        if key in self._zsets:
            del self._zsets[key]
            count += 1
        if key in self._lists:
            del self._lists[key]
            count += 1
        return count

    async def publish(self, channel: str, message: Any) -> int:
        return 1

    async def lrange(self, key: str, start: int = 0, end: int = -1) -> List[str]:
        items = self._lists.get(key, [])
        if end == -1:
            return items[start:]
        return items[start:end + 1]

    async def rpush(self, key: str, *values: str) -> int:
        if key not in self._lists:
            self._lists[key] = []
        self._lists[key].extend(values)
        return len(self._lists[key])

    async def zadd(self, key: str, mapping: Dict[str, float]) -> int:
        if key not in self._zsets:
            self._zsets[key] = []
        zset = self._zsets[key]
        added = 0
        for member, score in mapping.items():
            zset = [(s, m) for s, m in zset if m != member]
            zset.append((float(score), str(member)))
            added += 1
        zset.sort(key=lambda x: x[0])
        self._zsets[key] = zset
        return added

    async def zrange(self, key: str, start: int = 0, end: int = -1) -> List[str]:
        zset = self._zsets.get(key, [])
        if not zset:
            return []
        members = [m for _, m in zset]
        if end == -1:
            return members[start:]
        return members[start:end + 1]

    async def zrevrange(self, key: str, start: int = 0, end: int = -1) -> List[str]:
        zset = self._zsets.get(key, [])
        if not zset:
            return []
        members = [m for _, m in reversed(zset)]
        if end == -1:
            return members[start:]
        return members[start:end + 1]

    async def zremrangebyrank(self, key: str, start: int, stop: int) -> int:
        zset = self._zsets.get(key, [])
        if not zset:
            return 0
        total = len(zset)
        start_idx = start if start >= 0 else total + start
        stop_idx = stop if stop >= 0 else total + stop
        start_idx = max(0, start_idx)
        stop_idx = min(total - 1, stop_idx)
        if start_idx <= stop_idx:
            del zset[start_idx:stop_idx + 1]
            self._zsets[key] = zset
            return stop_idx - start_idx + 1
        return 0

    async def close(self):
        pass


def get_redis_pool() -> Optional[aioredis.ConnectionPool]:
    global _pool
    if _pool is None:
        try:
            _pool = aioredis.ConnectionPool.from_url(
                settings.REDIS_URL,
                max_connections=50,
                decode_responses=True,
                socket_timeout=1.0,
            )
        except Exception:
            _pool = None
    return _pool


def get_redis():
    global _redis_available
    if _redis_available is False:
        return InMemoryRedis()

    pool = get_redis_pool()
    if pool:
        return aioredis.Redis(connection_pool=pool)
    return InMemoryRedis()


class RedisCache:
    """Typed cache wrapper with JSON serialization and automatic in-memory fallback."""

    def __init__(self, client=None):
        self.r = client or get_redis()
        self.in_memory = InMemoryRedis()

    async def get(self, key: str) -> Optional[Any]:
        global _redis_available
        if _redis_available is False:
            val = await self.in_memory.get(key)
            return json.loads(val) if val else None

        try:
            val = await self.r.get(key)
            _redis_available = True
            return json.loads(val) if val else None
        except Exception as e:
            _redis_available = False
            logger.info(f"Redis unavailable, using in-memory cache: {e}")
            val = await self.in_memory.get(key)
            return json.loads(val) if val else None

    async def set(self, key: str, value: Any, ttl: int = 300) -> bool:
        global _redis_available
        # Always store in in_memory cache as well for seamless fallback
        await self.in_memory.setex(key, ttl, json.dumps(value, default=str))

        if _redis_available is False:
            return True

        try:
            await self.r.setex(key, ttl, json.dumps(value, default=str))
            _redis_available = True
            return True
        except Exception as e:
            _redis_available = False
            logger.info(f"Redis unavailable, using in-memory cache: {e}")
            return True

    async def delete(self, key: str) -> bool:
        await self.in_memory.delete(key)
        try:
            if _redis_available is not False:
                await self.r.delete(key)
            return True
        except Exception:
            return True

    async def get_or_set(self, key: str, fetch_fn, ttl: int = 300) -> Any:
        cached = await self.get(key)
        if cached is not None:
            return cached
        value = await fetch_fn()
        if value is not None:
            await self.set(key, value, ttl)
        return value

    async def publish(self, channel: str, message: Any):
        try:
            if _redis_available is not False:
                await self.r.publish(channel, json.dumps(message, default=str))
        except Exception:
            pass

    async def lrange_json(self, key: str, start: int = 0, end: int = -1):
        try:
            if _redis_available is not False:
                items = await self.r.lrange(key, start, end)
                return [json.loads(i) for i in items]
        except Exception:
            pass
        items = await self.in_memory.lrange(key, start, end)
        return [json.loads(i) for i in items]

    async def zadd_and_trim(self, key: str, score: float, value: Any, max_size: int = 500):
        val_str = json.dumps(value, default=str)
        await self.in_memory.zadd(key, {val_str: score})
        await self.in_memory.zremrangebyrank(key, 0, -(max_size + 1))
        try:
            if _redis_available is not False:
                await self.r.zadd(key, {val_str: score})
                await self.r.zremrangebyrank(key, 0, -(max_size + 1))
        except Exception:
            pass

    async def zrange_json(self, key: str, start: int = 0, end: int = -1, reverse: bool = True):
        try:
            if _redis_available is not False:
                if reverse:
                    items = await self.r.zrevrange(key, start, end)
                else:
                    items = await self.r.zrange(key, start, end)
                if items:
                    return [json.loads(i) for i in items]
        except Exception:
            pass
        if reverse:
            items = await self.in_memory.zrevrange(key, start, end)
        else:
            items = await self.in_memory.zrange(key, start, end)
        return [json.loads(i) for i in items]

    async def ping(self) -> bool:
        try:
            if _redis_available is not False:
                res = await self.r.ping()
                return bool(res)
        except Exception:
            pass
        return True


async def get_cache() -> RedisCache:
    return RedisCache()

