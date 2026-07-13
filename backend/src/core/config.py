import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
STORAGE_DIR = BASE_DIR / "storage" / "files"

# Ensure storage directory exists
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

POSTGRES_USER = os.environ.get("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "postgres")
POSTGRES_HOST = os.environ.get("POSTGRES_HOST", "backend-db")
POSTGRES_PORT = os.environ.get("PGPORT", "5433")
POSTGRES_DB = os.environ.get("POSTGRES_DB", "test")

DB_URL = (
    f"postgresql+asyncpg://{POSTGRES_USER}:{POSTGRES_PASSWORD}@"
    f"{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)

REDIS_URL = os.environ.get("REDIS_URL", "redis://backend-redis:6379/0")
