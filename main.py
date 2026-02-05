import os
import asyncio
from core.kernel import Kernel
from core.plugin_manager import PluginManager

async def main():
    print("Starting Plugin System (Final Architecture)...")
    
    # 1. Инициализация ядра
    kernel = Kernel()
    await kernel.initialize() 
    
    # 2. Менеджер плагинов
    plugin_manager = PluginManager(kernel)
    
    # 3. Загрузка плагинов
    current_dir = os.path.dirname(os.path.abspath(__file__))
    plugins_dir = os.path.join(current_dir, "plugins")
    
    print(f"Loading plugins from {plugins_dir}...")
    await plugin_manager.discover_and_load_plugins(plugins_dir)
    
    print("\nSystem running. Press Ctrl+C to stop.")
    
    try:
        # Держим главный процесс живым
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down...")
        plugin_manager.shutdown_all()
        await kernel.shutdown()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
