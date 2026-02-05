from abc import ABC, abstractmethod
import asyncio
import json
import logging
import time
import uuid
import redis.asyncio as redis
from typing import Dict, Any, Callable
from core.data_models import ApiResponse
from core.config import settings

# Настройка логгера для процессов плагинов
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(processName)s - %(levelname)s - %(message)s')

class PluginManifest:
    def __init__(self, name: str, version: str, description: str = "", permissions: list = None):
        self.name = name
        self.version = version
        self.description = description
        self.permissions = permissions or []

class BasePlugin(ABC):
    def __init__(self):
        self._manifest = self.define_manifest()
        self._token = None
        self._redis_sub = None
        self._redis_pub = None
        self._handlers: Dict[str, Callable] = {}
        self.logger = logging.getLogger(self.name)
        self._response_futures: Dict[str, asyncio.Future] = {}
        self._running = False

    @abstractmethod
    def define_manifest(self) -> PluginManifest:
        pass

    @abstractmethod
    async def initialize(self):
        pass
    
    @abstractmethod
    async def run_business_logic(self):
        pass

    @property
    def name(self) -> str:
        return self._manifest.name

    @property
    def manifest(self) -> PluginManifest:
        return self._manifest
        
    def set_context(self, token: str):
        self._token = token

    def register_handler(self, topic: str, handler: Callable):
        self._handlers[topic] = handler
        self.logger.info(f"Registered handler for {topic}")

    async def _start_event_loop(self):
        self._running = True
        self._redis_pub = redis.Redis(
            host=settings.REDIS_HOST, port=settings.REDIS_PORT, db=settings.REDIS_DB, decode_responses=True
        )
        self._redis_sub = redis.Redis(
            host=settings.REDIS_HOST, port=settings.REDIS_PORT, db=settings.REDIS_DB, decode_responses=True
        )
        
        # Подписка на общие запросы и личные ответы
        pubsub = self._redis_sub.pubsub()
        await pubsub.subscribe("bus:requests", f"plugin:{self.name}:responses")
        self.logger.info(f"Plugin {self.name} started listening")

        await asyncio.gather(
            self._listen_loop(pubsub),
            self._heartbeat_loop(),
            self.run_business_logic()
        )

    async def _heartbeat_loop(self):
        """Отправляет пульс каждые 3 секунды."""
        while self._running:
            try:
                # Ставим ключ с TTL 10 секунд
                await self._redis_pub.set(f"heartbeat:{self.name}", str(time.time()), ex=10)
                await asyncio.sleep(3)
            except Exception as e:
                self.logger.error(f"Heartbeat error: {e}")
                await asyncio.sleep(5)

    async def _listen_loop(self, pubsub):
        async for message in pubsub.listen():
            if message["type"] == "message":
                try:
                    channel = message["channel"]
                    data = json.loads(message["data"])
                    
                    if channel == "bus:requests":
                        await self._handle_request(data)
                    elif channel == f"plugin:{self.name}:responses":
                        await self._handle_response(data)
                            
                except Exception as e:
                    self.logger.error(f"Error processing message: {e}")

    async def _handle_request(self, data):
        """Обработка входящего запроса."""
        topic = data.get("topic")
        # Версионирование API
        api_version = data.get("api_version", "v1") 
        
        if topic in self._handlers:
            self.logger.info(f"Handling topic {topic} (v{api_version})")
            handler = self._handlers[topic]
            
            try:
                if asyncio.iscoroutinefunction(handler):
                    result = await handler(data.get("payload"), data.get("requester"))
                else:
                    result = handler(data.get("payload"), data.get("requester"))
                
                response = {"success": True, "data": result}
            except Exception as e:
                self.logger.error(f"Error in handler: {e}")
                response = {"success": False, "error": str(e)}
            
            response["request_id"] = data.get("request_id")
            reply_to = data.get("reply_to")
            if reply_to:
                await self._redis_pub.publish(reply_to, json.dumps(response))

    async def _handle_response(self, data):
        """Обработка ответа на наш запрос."""
        request_id = data.get("request_id")
        if request_id in self._response_futures:
            future = self._response_futures.pop(request_id)
            if not future.done():
                future.set_result(data)

    # --- Реальный RPC request ---
    async def request(self, topic: str, payload: Any, timeout: int = 5):
        """Отправка запроса другим плагинам."""
        request_id = str(uuid.uuid4())
        message = {
            "request_id": request_id,
            "topic": topic,
            "payload": payload,
            "requester": self.name,
            "reply_to": f"plugin:{self.name}:responses",
            "api_version": "v1" # Версионирование
        }
        
        loop = asyncio.get_running_loop()
        future = loop.create_future()
        self._response_futures[request_id] = future
        
        await self._redis_pub.publish("bus:requests", json.dumps(message))
        
        try:
            response_data = await asyncio.wait_for(future, timeout=timeout)
            if response_data.get("success"):
                return ApiResponse(success=True, data=response_data.get("data"))
            else:
                return ApiResponse(success=False, error=response_data.get("error"))
        except asyncio.TimeoutError:
            self._response_futures.pop(request_id, None)
            return ApiResponse(success=False, error=f"Timeout waiting for response to '{topic}'")

    def log(self, msg: str):
        self.logger.info(msg)

    @classmethod
    def start_process(cls, token: str):
        plugin = cls()
        plugin.set_context(token)
        try:
            asyncio.run(plugin._bootstrap())
        except KeyboardInterrupt:
            pass

    async def _bootstrap(self):
        await self.initialize()
        await self._start_event_loop()
