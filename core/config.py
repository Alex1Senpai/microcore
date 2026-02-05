import os

class Config:
    # Database
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "5432")
    DB_NAME = os.getenv("DB_NAME", "plugin_system")
    
    # Для разработки используем SQLite по умолчанию, в проде - PostgreSQL
    DATABASE_URL = os.getenv(
        "DATABASE_URL", 
        f"sqlite:///./plugin_system.db"
    )

    # Redis
    REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB = int(os.getenv("REDIS_DB", "0"))
    
    # Security
    SECRET_KEY = os.getenv("SECRET_KEY", "super-secret-key-change-in-prod")
    
    # Plugins
    PLUGIN_TIMEOUT = int(os.getenv("PLUGIN_TIMEOUT", "10"))

settings = Config()
