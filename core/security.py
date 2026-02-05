import logging
import uuid
from typing import List, Set
from sqlalchemy.orm import Session
from .db import SessionLocal
from .models import PluginAuth

logger = logging.getLogger("SecurityManager")

class SecurityManager:
    def __init__(self):
        pass
    
    def register_plugin(self, plugin_name: str, permissions: List[str]) -> str:
        """Регистрирует плагин и выдает токен, сохраняя его в БД."""
        db: Session = SessionLocal()
        try:
            # Проверяем, существует ли уже плагин
            plugin = db.query(PluginAuth).filter_by(plugin_name=plugin_name).first()
            if plugin:
                # В реальной системе мы бы, возможно, не перегенерировали токен автоматически,
                # или требовали админского подтверждения. Для упрощения - обновляем.
                logger.info(f"Plugin {plugin_name} already registered. Refreshing token.")
                # new_token = str(uuid.uuid4()) # Опционально: смена токена при перезапуске
                # plugin.api_token = new_token
                plugin.permissions = permissions
                plugin.is_active = 1
                db.commit()
                return plugin.api_token
            
            token = str(uuid.uuid4())
            new_plugin = PluginAuth(
                plugin_name=plugin_name,
                api_token=token,
                permissions=permissions,
                is_active=1
            )
            db.add(new_plugin)
            db.commit()
            logger.info(f"Registered new plugin: {plugin_name}")
            return token
        except Exception as e:
            logger.error(f"Error registering plugin {plugin_name}: {e}")
            db.rollback()
            raise
        finally:
            db.close()
    
    def validate_token(self, token: str) -> str:
        """Проверяет токен через БД и возвращает имя плагина."""
        db: Session = SessionLocal()
        try:
            plugin = db.query(PluginAuth).filter_by(api_token=token, is_active=1).first()
            if not plugin:
                raise PermissionError("Invalid or inactive token")
            return plugin.plugin_name
        finally:
            db.close()
    
    def check_permission(self, token: str, required_permission: str) -> bool:
        """Проверяет права через БД."""
        if not required_permission:
            return True
            
        db: Session = SessionLocal()
        try:
            plugin = db.query(PluginAuth).filter_by(api_token=token, is_active=1).first()
            if not plugin:
                return False
            
            # Простая проверка вхождения строки в список
            return required_permission in plugin.permissions
        finally:
            db.close()

    def revoke_token(self, token: str):
        """Отзывает токен (деактивирует плагин)."""
        db: Session = SessionLocal()
        try:
            plugin = db.query(PluginAuth).filter_by(api_token=token).first()
            if plugin:
                plugin.is_active = 0
                db.commit()
                logger.info(f"Revoked token for {plugin.plugin_name}")
        finally:
            db.close()
