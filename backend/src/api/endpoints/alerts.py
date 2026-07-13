from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.database import get_db
from src.repositories.alert import AlertRepository
from src.schemas import AlertItem

router = APIRouter()

@router.get("", response_model=list[AlertItem])
async def list_alerts_view(session: AsyncSession = Depends(get_db)):
    repository = AlertRepository(session)
    return await repository.list_all()
