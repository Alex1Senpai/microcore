from plugins.base_plugin import BasePlugin, PluginManifest
import asyncio

class OurHRPlugin(BasePlugin):
    def define_manifest(self) -> PluginManifest:
        return PluginManifest(
            name="OurHR",
            version="1.0.0",
            permissions=[] 
        )

    async def initialize(self):
        self.log("Initializing OurHR (Multi-Process)...")
        self.register_handler("hr.get_employee_status", self.handle_get_status)

    async def run_business_logic(self):
        # Просто слушаем
        pass

    def handle_get_status(self, payload, requester):
        self.log(f"Received request from {requester}")
        return {"id": payload.get("employee_id"), "status": "working", "department": "Sales"}
