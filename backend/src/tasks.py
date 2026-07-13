import asyncio
from src.core.celery_app import celery_app
from src.services.processing import ProcessingService

@celery_app.task
def process_file_pipeline(file_id: str) -> None:
    """
    Combined asynchronous task to scan file, extract metadata, and create alert.
    Uses its own isolated database engine and event loop to prevent event-loop conflicts.
    """
    async def _run():
        from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
        from src.core.config import DB_URL

        # Create engine and session maker specific to this event loop
        local_engine = create_async_engine(DB_URL, future=True, echo=False)
        local_session_maker = async_sessionmaker(local_engine, expire_on_commit=False)

        try:
            async with local_session_maker() as session:
                service = ProcessingService(session)
                await service.process_file(file_id)
        finally:
            await local_engine.dispose()

    asyncio.run(_run())
