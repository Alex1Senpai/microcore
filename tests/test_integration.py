import unittest
import asyncio
from unittest.mock import MagicMock, patch
from core.request_handler import RequestBus
from core.security import SecurityManager
from core.queue_manager import QueueManager

class TestIntegration(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        # Мокаем Redis для тестов, чтобы они проходили без запущенного сервера
        with patch("redis.asyncio.Redis") as mock_redis:
            self.security = SecurityManager()
            self.bus = RequestBus(self.security)
            self.token = self.security.register_plugin("IntegrationTestPlugin", [])
    
    async def asyncSetUp(self):
        await self.bus.initialize()

    async def test_full_request_flow(self):
        async def handler(payload, requester):
            return {"echo": payload}

        self.bus.register_handler("echo.service", handler)
        
        # 1. Прямой вызов
        response = await self.bus.dispatch("echo.service", "test_data", self.token)
        self.assertTrue(response.success)
        self.assertEqual(response.data["echo"], "test_data")

    async def test_queue_publish(self):
        # Тестируем, что менеджер очередей не падает без Redis
        qm = QueueManager()
        await qm.initialize()
        
        res = await qm.publish_task("test_queue", {"task": 1})
        # Ожидаем False, так как Redis не подключен (graceful degradation)
        self.assertFalse(res)

if __name__ == "__main__":
    unittest.main()
