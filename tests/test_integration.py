import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from core.request_handler import RequestBus
from core.security import SecurityManager
from core.queue_manager import QueueManager


def unreachable_redis(*_args, **_kwargs):
    """A Redis client whose ping fails, as if the server were down."""
    client = MagicMock()
    client.ping = AsyncMock(side_effect=ConnectionError("Redis is down"))
    return client


class TestIntegration(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.security = SecurityManager()
        self.bus = RequestBus(self.security)
        self.token = self.security.register_plugin("IntegrationTestPlugin", [])
        with patch("core.request_handler.redis.Redis", side_effect=unreachable_redis):
            await self.bus.initialize()

    async def test_local_handler_works_without_redis(self):
        async def handler(payload, requester):
            return {"echo": payload, "from": requester}

        self.bus.register_handler("echo.service", handler)
        response = await self.bus.dispatch("echo.service", "test_data", self.token)

        self.assertTrue(response.success)
        self.assertEqual(response.data, {"echo": "test_data", "from": "IntegrationTestPlugin"})

    async def test_remote_topic_without_redis_fails_fast(self):
        response = await self.bus.dispatch("crm.create_lead", {"name": "x"}, self.token)

        self.assertFalse(response.success)
        self.assertIn("Redis is not connected", response.error)

    async def test_queue_publish_degrades_gracefully(self):
        QueueManager._instance = None  # singleton: start from a clean instance
        with patch("core.queue_manager.redis.Redis", side_effect=unreachable_redis):
            qm = QueueManager()
            await qm.initialize()

        self.assertFalse(await qm.publish_task("test_queue", {"task": 1}))


if __name__ == "__main__":
    unittest.main()
