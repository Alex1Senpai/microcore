import asyncio
import logging
import time
import redis.asyncio as redis
from .config import settings

logger = logging.getLogger("Watchdog")

class PluginWatchdog:
    def __init__(self, kernel):
        self._kernel = kernel
        self._redis = None
        self._running = False
        self._monitored_plugins = set()

    async def start(self):
        """Запуск мониторинга."""
        self._redis = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            decode_responses=True
        )
        self._running = True
        logger.info("Plugin Watchdog started.")
        asyncio.create_task(self._monitor_loop())

    def register_plugin(self, plugin_name: str):
        """Добавить плагин в список мониторинга."""
        self._monitored_plugins.add(plugin_name)

    async def _monitor_loop(self):
        while self._running:
            for plugin_name in list(self._monitored_plugins):
                try:
                    # Проверяем наличие ключа heartbeat
                    # Плагин должен обновлять его с TTL (например, 10 сек)
                    last_beat = await self._redis.get(f"heartbeat:{plugin_name}")
                    
                    if not last_beat:
                        logger.warning(f"HEARTBEAT MISSED for plugin '{plugin_name}'. It might be dead.")
                        # Здесь можно запустить процедуру перезапуска
                        # await self._kernel.plugin_manager.restart_plugin(plugin_name)
                    else:
                        # logger.debug(f"Plugin {plugin_name} is alive.")
                        pass
                        
                except Exception as e:
                    logger.error(f"Error monitoring {plugin_name}: {e}")
            
            await asyncio.sleep(5) # Проверка каждые 5 секунд

    async def stop(self):
        self._running = False
        if self._redis:
            await self._redis.close()
