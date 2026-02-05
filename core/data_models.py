from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from datetime import datetime
import uuid

@dataclass
class VariablesData:
    data: Dict[str, Any] = field(default_factory=dict)

@dataclass
class Event:
    id: str
    name: str
    timestamp: datetime
    payload: Dict[str, Any]
    source_plugin: str

@dataclass
class Person:
    id: str
    first_name: str
    last_name: str
    status: str  # e.g., "рассматривается", "принят", "отклонен"
    attributes: Dict[str, Any] = field(default_factory=dict)
    
    # Для примера: связь с детьми (другие Person или просто список)
    children: List[str] = field(default_factory=list) # List of IDs

# Общий ответ от API
@dataclass
class ApiResponse:
    success: bool
    data: Any = None
    error: Optional[str] = None
