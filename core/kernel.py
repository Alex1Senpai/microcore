import logging
import asyncio
from typing import Dict, Any, Optional

from .security import SecurityManager
from .request_handler import RequestBus
from .data_models import ApiResponse
from .data_storage import DataStorage
from .db import engine, Base
from .watchdog import PluginWatchdog

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("Kernel")

class KernelAPI:
    """Фасад, который передается плагинам (в режиме Multi-Process он используется меньше, т.к. плагины сами шлют запросы)"""
    def __init__(self, kernel, token: str):
        self._kernel = kernel
        self._token = token

    def log(self, message: str, level: str = "INFO"):
        logger.info(f"[Plugin Log] {message}")

class Kernel:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Kernel, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        
        # Init DB
        Base.metadata.create_all(bind=engine)
        
        self.security_manager = SecurityManager()
        self.request_bus = RequestBus(self.security_manager)
        self.data_storage = DataStorage()
        self.watchdog = PluginWatchdog(self)
        self._plugins: Dict[str, Any] = {}
        
        self._initialized = True
        logger.info("Kernel initialized.")

    async def initialize(self):
        """Асинхронная инициализация компонентов ядра."""
        await self.request_bus.initialize()
        await self.watchdog.start()
        logger.info("Kernel async components initialized.")

    async def register_plugin(self, plugin_instance):
        """Регистрация плагина (в режиме Multi-Process вызывается для проверки манифеста)."""
        manifest = plugin_instance.manifest
        self.watchdog.register_plugin(manifest.name) # Добавляем в мониторинг
        # ... остальная логика

    async def shutdown(self):
        """Корректное завершение работы."""
        logger.info("Kernel shutting down...")
        await self.watchdog.stop()
        logger.info("Shutdown complete.")
