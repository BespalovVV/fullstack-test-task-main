from celery import Celery
from src.core.config import REDIS_URL

celery_app = Celery("file_tasks", broker=REDIS_URL, backend=REDIS_URL)

# Configure Celery (e.g. task serialization, etc. if needed, otherwise default)
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
)
