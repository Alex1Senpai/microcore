import unittest
import asyncio
from core.request_handler import RequestBus
from core.security import SecurityManager

class TestRequestBus(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.security = SecurityManager()
        self.bus = RequestBus(self.security)
        self.token = self.security.register_plugin("TestPlugin", [])

    async def test_dispatch_async(self):
        async def handler(payload, requester):
            return f"Hello {payload}"

        self.bus.register_handler("test.topic", handler)
        response = await self.bus.dispatch("test.topic", "World", self.token)
        
        self.assertTrue(response.success)
        self.assertEqual(response.data, "Hello World")

    async def test_permission_denied(self):
        async def protected_handler(payload, requester):
            return "Secret"
            
        self.bus.register_handler("secure.topic", protected_handler, required_permission="admin")
        response = await self.bus.dispatch("secure.topic", "data", self.token)
        
        self.assertFalse(response.success)
        self.assertIn("Permission denied", response.error)

if __name__ == "__main__":
    unittest.main()
