import unittest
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

    async def test_dispatch_sync_handler(self):
        self.bus.register_handler("sync.topic", lambda payload, requester: payload * 2)
        response = await self.bus.dispatch("sync.topic", 21, self.token)

        self.assertTrue(response.success)
        self.assertEqual(response.data, 42)

    async def test_permission_denied(self):
        async def protected_handler(payload, requester):
            return "Secret"

        self.bus.register_handler("secure.topic", protected_handler, required_permission="admin")
        response = await self.bus.dispatch("secure.topic", "data", self.token)

        self.assertFalse(response.success)
        self.assertIn("Permission denied", response.error)

    async def test_permission_granted(self):
        async def protected_handler(payload, requester):
            return f"Secret for {requester}"

        admin_token = self.security.register_plugin("AdminPlugin", ["admin"])
        self.bus.register_handler("secure.topic", protected_handler, required_permission="admin")
        response = await self.bus.dispatch("secure.topic", "data", admin_token)

        self.assertTrue(response.success)
        self.assertEqual(response.data, "Secret for AdminPlugin")

    async def test_invalid_token_is_rejected(self):
        self.bus.register_handler("test.topic", lambda payload, requester: "never")
        response = await self.bus.dispatch("test.topic", "data", "not-a-real-token")

        self.assertFalse(response.success)
        self.assertIn("Invalid", response.error)


if __name__ == "__main__":
    unittest.main()
