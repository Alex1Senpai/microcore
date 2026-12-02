import redis.asyncio as redis
import json
import asyncio
import logging
from typing import Callable, Awaitable, Any, Optional
from .config import settings

logger = logging.getLogger("QueueManager")

class QueueManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(QueueManager, cls).__new__(cls)
            cls._instance._redis = None
            cls._is_connected = False
        return cls._instance

    async def initialize(self):
        try:
            self._redis = redis.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                decode_responses=True,
                socket_connect_timeout=2,
            )
            await self._redis.ping()
            self._is_connected = True
            logger.info("Connected to Redis queue.")
        except Exception as e:
            logger.warning(f"Failed to connect to Redis queue: {e}. Falling back to direct calls.")
            self._is_connected = False

    async def publish_task(self, queue_name: str, payload: Any):
        """Публикует задачу в очередь Redis."""
        if not self._is_connected:
            return False
        
        try:
            await self._redis.rpush(f"queue:{queue_name}", json.dumps(payload))
            return True
        except Exception as e:
            logger.error(f"Error publishing to queue {queue_name}: {e}")
            return False

    async def consume(self, queue_name: str, handler: Callable[[Any], Awaitable[None]]):
        """Бесконечный цикл обработки задач из очереди."""
        if not self._is_connected:
            logger.warning("Redis not connected, consumer cannot start.")
            return

        logger.info(f"Starting consumer for queue: {queue_name}")
        while True:
            try:
                # Блокирующее чтение из списка (0 = ждать бесконечно)
                # blpop возвращает кортеж (ключ, значение)
                result = await self._redis.blpop(f"queue:{queue_name}", timeout=1)
                
                if result:
                    _, data_str = result
                    payload = json.loads(data_str)
                    await handler(payload)
                else:
                    # Timeout, просто продолжаем цикл (нужно для корректной остановки task)
                    await asyncio.sleep(0.01)
                    
            except asyncio.CancelledError:
                logger.info(f"Consumer for {queue_name} stopped.")
                break
            except Exception as e:
                logger.error(f"Error in consumer {queue_name}: {e}")
                await asyncio.sleep(1) # Пауза перед ретраем
