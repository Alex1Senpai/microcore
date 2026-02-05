from plugins.base_plugin import BasePlugin, PluginManifest
import asyncio

class OurCRMPlugin(BasePlugin):
    def define_manifest(self) -> PluginManifest:
        return PluginManifest(
            name="OurCRM",
            version="1.0.0",
            permissions=["hr.read"] 
        )

    async def initialize(self):
        self.log("Initializing OurCRM (Multi-Process)...")
        self.register_handler("crm.get_client_info", self.handle_get_client_info)

    async def run_business_logic(self):
        """Метод для симуляции работы плагина."""
        await asyncio.sleep(2)
        
        self.log("Starting business logic...")
        
        # Тест реального RPC вызова через Redis
        self.log("Sending request to HR...")
        response = await self.request("hr.get_employee_status", {"employee_id": "emp_123"})
        
        if response.success:
            self.log(f"Received from HR: {response.data}")
        else:
            self.log(f"Error from HR: {response.error}")
            
        # Тест Heartbeat (просто продолжаем работать, чтобы слать heartbeat)
        while True:
            await asyncio.sleep(10)

    def handle_get_client_info(self, payload, requester):
        self.log(f"Handling request from {requester}")
        return {"client_id": payload.get("id"), "name": "Ivanov", "status": "active"}
