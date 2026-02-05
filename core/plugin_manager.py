import logging
import os
import sys
import multiprocessing
import importlib.util
from typing import Dict
from .kernel import Kernel
from plugins.base_plugin import BasePlugin, PluginManifest
from .manifest_loader import ManifestLoader

logger = logging.getLogger("PluginManager")

class PluginManager:
    def __init__(self, kernel: Kernel):
        self._kernel = kernel
        self._processes: Dict[str, multiprocessing.Process] = {}

    async def discover_and_load_plugins(self, plugins_dir: str):
        """Сканирует директорию и запускает плагины в отдельных процессах."""
        if not os.path.exists(plugins_dir):
            logger.warning(f"Plugin directory not found: {plugins_dir}")
            return

        sys.path.append(plugins_dir)

        for item in os.listdir(plugins_dir):
            plugin_path = os.path.join(plugins_dir, item)
            main_file = os.path.join(plugin_path, "main.py")
            if os.path.isdir(plugin_path) and os.path.exists(main_file):
                await self._load_and_spawn_plugin(main_file, item)

    async def _load_and_spawn_plugin(self, file_path: str, module_name: str):
        try:
            # 1. Безопасная загрузка манифеста (AST)
            logger.info(f"Analyzing manifest for {module_name}...")
            manifest_data = ManifestLoader.load_manifest(file_path)
            
            if not manifest_data:
                logger.error(f"Could not load manifest data from {file_path}")
                return

            # Создаем объект манифеста из данных
            manifest = PluginManifest(
                name=manifest_data.get("name", "Unknown"),
                version=manifest_data.get("version", "0.0.0"),
                description=manifest_data.get("description", ""),
                permissions=manifest_data.get("permissions", [])
            )

            # 2. Регистрируем в ядре (получаем токен)
            token = self._kernel.security_manager.register_plugin(manifest.name, manifest.permissions)
            
            # 3. Запускаем процесс
            # Нам все еще нужно импортировать класс для запуска, но теперь мы знаем,
            # что манифест (права) валидны, и мы делаем это только для найденного класса.
            # В идеале сам запуск тоже должен быть без импорта в ядре, но это требует отдельного launcher скрипта.
            logger.info(f"Spawning process for plugin: {manifest.name}")
            
            process = multiprocessing.Process(
                target=self._run_plugin_process, # Используем обертку
                args=(file_path, module_name, token),
                name=f"Plugin-{manifest.name}",
                daemon=True
            )
            process.start()
            self._processes[manifest.name] = process
                        
        except Exception as e:
            logger.error(f"Failed to spawn plugin from {file_path}: {e}", exc_info=True)

    @staticmethod
    def _run_plugin_process(file_path: str, module_name: str, token: str):
        """Функция-обертка, которая выполняется уже ВНУТРИ нового процесса."""
        # Здесь безопасно делать импорт, так как это изолированный процесс
        try:
            spec = importlib.util.spec_from_file_location(module_name, file_path)
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                # Ищем класс плагина
                for attr_name in dir(module):
                    attr = getattr(module, attr_name)
                    if isinstance(attr, type) and issubclass(attr, BasePlugin) and attr is not BasePlugin:
                        # Запускаем
                        attr.start_process(token)
                        return
        except Exception as e:
            print(f"CRITICAL ERROR in plugin process {module_name}: {e}")

    def shutdown_all(self):
        for name, p in self._processes.items():
            logger.info(f"Terminating plugin process {name}")
            p.terminate()
            p.join()
