import logging
import asyncio
import inspect
import json
import uuid
from typing import Callable, Dict, Any, Optional, Tuple
from .security import SecurityManager
from .data_models import ApiResponse
from .config import settings
import redis.asyncio as redis

logger = logging.getLogger("RequestBus")

class RequestBus:
    def __init__(self, security_manager: SecurityManager):
        self._security = security_manager
        # Локальные обработчики больше не используются для межпроцессного взаимодействия,
        # но могут использоваться ядром для обработки системных вызовов.
        # topic -> (handler, required_permission)
        self._local_handlers: Dict[str, Tuple[Callable, Optional[str]]] = {}
        self._redis_sub = None
        self._redis_pub = None
        self._listener_task: Optional[asyncio.Task] = None
        self._response_futures: Dict[str, asyncio.Future] = {}

    def _new_redis_client(self):
        return redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            db=settings.REDIS_DB,
            decode_responses=True,
            socket_connect_timeout=2,
        )

    async def initialize(self):
        """Подключение к Redis. Без Redis шина работает только с локальными обработчиками ядра."""
        try:
            self._redis_pub = self._new_redis_client()
            # Отдельное соединение для подписки: нужно, чтобы получать ответы в RPC
            self._redis_sub = self._new_redis_client()
            await self._redis_pub.ping()
        except Exception as e:
            logger.warning(f"Redis unavailable ({e}). RequestBus runs in local-only mode.")
            self._redis_pub = None
            self._redis_sub = None
            return

        # Запускаем слушателя ответов
        self._listener_task = asyncio.create_task(self._listen_for_responses())
        logger.info("RequestBus initialized (Redis Mode).")

    async def _listen_for_responses(self):
        """Слушает канал ответов RPC."""
        pubsub = self._redis_sub.pubsub()
        await pubsub.subscribe("kernel:responses")
        
        async for message in pubsub.listen():
            if message["type"] == "message":
                try:
                    data = json.loads(message["data"])
                    request_id = data.get("request_id")
                    if request_id in self._response_futures:
                        future = self._response_futures.pop(request_id)
                        if not future.done():
                            future.set_result(data)
                except Exception as e:
                    logger.error(f"Error processing response: {e}")

    def register_handler(self, topic: str, handler: Callable, required_permission: str = None):
        """Регистрация локального обработчика (для самого Ядра)."""
        self._local_handlers[topic] = (handler, required_permission)
        logger.info(f"Registered LOCAL handler for '{topic}'")

    async def dispatch(self, topic: str, payload: Any, token: str, use_cache: bool = False, timeout: int = 5) -> ApiResponse:
        """
        Отправка запроса. Теперь это RPC вызов через Redis.
        """
        try:
            requester_name = self._security.validate_token(token)
            
            # 1. Локальные обработчики ядра: прямой вызов с проверкой прав
            local = self._local_handlers.get(topic)
            if local:
                handler, required_permission = local
                if required_permission and not self._security.check_permission(token, required_permission):
                    return ApiResponse(
                        success=False,
                        error=f"Permission denied: '{topic}' requires '{required_permission}'",
                    )
                result = handler(payload, requester_name)
                if inspect.isawaitable(result):
                    result = await asyncio.wait_for(result, timeout=timeout)
                return ApiResponse(success=True, data=result)

            # 2. RPC через Redis
            if self._redis_pub is None:
                return ApiResponse(success=False, error=f"No local handler for '{topic}' and Redis is not connected")

            request_id = str(uuid.uuid4())
            message = {
                "request_id": request_id,
                "topic": topic,
                "payload": payload,
                "requester": requester_name,
                "reply_to": "kernel:responses" 
            }
            
            # Создаем Future для ожидания ответа
            loop = asyncio.get_running_loop()
            future = loop.create_future()
            self._response_futures[request_id] = future
            
            # Публикуем в общий канал запросов (все плагины слушают его и фильтруют по топику)
            # В оптимизированной версии можно иметь канал на каждый плагин/топик.
            await self._redis_pub.publish("bus:requests", json.dumps(message))
            
            try:
                # Ждем ответ
                response_data = await asyncio.wait_for(future, timeout=timeout)
                
                if response_data.get("success"):
                    return ApiResponse(success=True, data=response_data.get("data"))
                else:
                    return ApiResponse(success=False, error=response_data.get("error"))
                    
            except asyncio.TimeoutError:
                self._response_futures.pop(request_id, None)
                return ApiResponse(success=False, error=f"Timeout waiting for response to '{topic}'")

        except Exception as e:
            logger.error(f"Error dispatching '{topic}': {e}", exc_info=True)
            return ApiResponse(success=False, error=str(e))
