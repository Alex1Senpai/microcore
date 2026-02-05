import ast
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger("ManifestLoader")

class ManifestLoader:
    @staticmethod
    def load_manifest(file_path: str) -> Optional[Dict[str, Any]]:
        """
        Безопасно извлекает данные манифеста из кода плагина, используя статический анализ AST.
        Ищет метод define_manifest и возвращает параметры PluginManifest.
        Не выполняет код модуля!
        """
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                source = f.read()
            
            tree = ast.parse(source)
            
            # Ищем класс, наследующийся от BasePlugin (упрощенно ищем любой класс с define_manifest)
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    manifest_data = ManifestLoader._extract_from_class(node)
                    if manifest_data:
                        return manifest_data
            
            logger.warning(f"No manifest definition found in {file_path}")
            return None
            
        except Exception as e:
            logger.error(f"Error parsing manifest from {file_path}: {e}")
            return None

    @staticmethod
    def _extract_from_class(class_node: ast.ClassDef) -> Optional[Dict[str, Any]]:
        # Ищем метод define_manifest
        for item in class_node.body:
            if isinstance(item, ast.FunctionDef) and item.name == "define_manifest":
                return ManifestLoader._extract_from_return(item)
        return None

    @staticmethod
    def _extract_from_return(func_node: ast.FunctionDef) -> Optional[Dict[str, Any]]:
        # Ищем return PluginManifest(...)
        for stmt in func_node.body:
            if isinstance(stmt, ast.Return):
                if isinstance(stmt.value, ast.Call):
                    # Проверяем, что это вызов PluginManifest (или просто вызов чего-то)
                    # В реальном коде можно добавить проверку имени класса
                    return ManifestLoader._parse_keywords(stmt.value.keywords)
        return None

    @staticmethod
    def _parse_keywords(keywords: list) -> Dict[str, Any]:
        result = {}
        for kw in keywords:
            if isinstance(kw.value, ast.Constant): # Python 3.8+ for strings/numbers
                result[kw.arg] = kw.value.value
            elif isinstance(kw.value, ast.List): # For permissions list
                # Извлекаем только константы из списка
                values = []
                for elt in kw.value.elts:
                    if isinstance(elt, ast.Constant):
                        values.append(elt.value)
                result[kw.arg] = values
        return result
