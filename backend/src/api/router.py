from fastapi import APIRouter
from src.api.endpoints import files, alerts

api_router = APIRouter()
api_router.include_router(files.router, prefix="/files", tags=["files"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["alerts"])
