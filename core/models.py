from sqlalchemy import Column, String, Integer, DateTime, JSON, UniqueConstraint
from datetime import datetime
import uuid
from .db import Base

def generate_uuid():
    return str(uuid.uuid4())

class GenericEntity(Base):
    __tablename__ = "entities"

    id = Column(String, primary_key=True, default=generate_uuid)
    entity_type = Column(String, index=True, nullable=False) # e.g. "people", "event"
    version = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Хранение произвольных данных (JSON)
    # В PostgreSQL использовать postgresql.JSONB для индексации
    data = Column(JSON, nullable=False)

    __table_args__ = (
        # Optimistic locking requires we handle version updates carefully
        # We don't strictly need a constraint here, but it helps logic
    )

class PluginAuth(Base):
    __tablename__ = "plugin_auth"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    plugin_name = Column(String, unique=True, index=True, nullable=False)
    api_token = Column(String, unique=True, index=True, nullable=False)
    permissions = Column(JSON, default=list) # List of permission strings
    is_active = Column(Integer, default=1) # 1 = active, 0 = disabled
