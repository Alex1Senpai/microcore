import logging
import copy
from typing import Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from .models import GenericEntity
from .db import SessionLocal

logger = logging.getLogger("DataStorage")

class DataStorage:
    def __init__(self):
        # В реальном приложении session factory можно передавать снаружи
        pass

    def get(self, entity_type: str, entity_id: str) -> Optional[Tuple[Dict[str, Any], int]]:
        """Возвращает данные и версию объекта из БД."""
        db: Session = SessionLocal()
        try:
            entity = db.query(GenericEntity).filter_by(entity_type=entity_type, id=entity_id).first()
            if not entity:
                return None
            return copy.deepcopy(entity.data), entity.version
        except Exception as e:
            logger.error(f"DB Error get: {e}")
            return None
        finally:
            db.close()

    def save(self, entity_type: str, entity_id: str, data: Dict[str, Any], expected_version: int = None) -> bool:
        """
        Сохраняет данные с проверкой версии (Optimistic Locking).
        """
        db: Session = SessionLocal()
        try:
            # Пытаемся найти существующую запись
            entity = db.query(GenericEntity).filter_by(entity_type=entity_type, id=entity_id).first()
            
            if entity:
                # Проверка версии
                if expected_version is not None and entity.version != expected_version:
                    logger.warning(f"Version conflict for {entity_type}:{entity_id}. Expected {expected_version}, found {entity.version}")
                    return False
                
                # Обновление
                entity.data = data
                entity.version += 1
                db.commit()
                logger.info(f"Updated {entity_type}:{entity_id} to v{entity.version}")
                return True
            else:
                # Создание новой
                if expected_version is not None and expected_version != 0:
                     # Пытаемся обновить несуществующую запись
                     return False
                
                new_entity = GenericEntity(
                    id=entity_id,
                    entity_type=entity_type,
                    data=data,
                    version=1
                )
                db.add(new_entity)
                db.commit()
                logger.info(f"Created {entity_type}:{entity_id} v1")
                return True
                
        except Exception as e:
            logger.error(f"DB Error save: {e}")
            db.rollback()
            return False
        finally:
            db.close()
