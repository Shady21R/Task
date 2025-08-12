import json
import logging
from typing import Optional, Any
import redis.asyncio as redis

from core.config import settings
from core.exceptions.tasks import CacheError

logger = logging.getLogger(__name__)


class RedisCache:
    def __init__(self, host: str = None, port: int = None, db: int = 0):
        self.host = host or settings.REDIS_HOST
        self.port = port or settings.REDIS_PORT
        self.db = db
        self._client = None

    async def get_client(self) -> redis.Redis:
        """Получает Redis клиент (ленивая инициализация)"""
        if self._client is None:
            self._client = redis.Redis(
                host=self.host,
                port=self.port,
                db=self.db,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
        return self._client

    async def get(self, key: str) -> Optional[Any]:
        """Получает значение из кеша"""
        try:
            client = await self.get_client()
            value = await client.get(key)
            if value is None:
                return None
            return json.loads(value)
        except Exception as e:
            logger.error(f"Error getting key {key} from cache: {e}")
            return None  # При ошибке возвращаем None, чтобы не ломать основную логику

    async def set(self, key: str, value: Any, expiration: int = 300) -> bool:
        """Устанавливает значение в кеш"""
        try:
            client = await self.get_client()
            serialized_value = json.dumps(value, default=str)  # default=str для datetime
            await client.setex(key, expiration, serialized_value)
            return True
        except Exception as e:
            logger.error(f"Error setting key {key} in cache: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """Удаляет значение из кеша"""
        try:
            client = await self.get_client()
            result = await client.delete(key)
            return result > 0
        except Exception as e:
            logger.error(f"Error deleting key {key} from cache: {e}")
            return False

    async def invalidate_pattern(self, pattern: str) -> int:
        """Удаляет все ключи, соответствующие паттерну"""
        try:
            client = await self.get_client()
            keys = await client.keys(pattern)
            if keys:
                return await client.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"Error invalidating pattern {pattern}: {e}")
            return 0

    async def close(self) -> None:
        """Закрывает соединение с Redis"""
        if self._client:
            await self._client.aclose()
            self._client = None


# Глобальный экземпляр кеша
cache = RedisCache()
