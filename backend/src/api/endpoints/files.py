from fastapi import APIRouter, Depends, File, Form, UploadFile, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.database import get_db
from src.core.config import STORAGE_DIR
from src.repositories.file import FileRepository
from src.services.file import FileService
from src.schemas import FileItem, FileUpdate
from src.tasks import process_file_pipeline

router = APIRouter()

async def get_file_service(session: AsyncSession = Depends(get_db)) -> FileService:
    repository = FileRepository(session)
    return FileService(repository)

@router.get("", response_model=list[FileItem])
async def list_files_view(service: FileService = Depends(get_file_service)):
    return await service.list_files()

@router.post("", response_model=FileItem, status_code=201)
async def create_file_view(
    title: str = Form(...),
    file: UploadFile = File(...),
    service: FileService = Depends(get_file_service),
):
    file_item = await service.create_file(title=title, upload_file=file)
    process_file_pipeline.delay(file_item.id)
    return file_item

@router.get("/{file_id}", response_model=FileItem)
async def get_file_view(file_id: str, service: FileService = Depends(get_file_service)):
    return await service.get_file(file_id)

@router.patch("/{file_id}", response_model=FileItem)
async def update_file_view(
    file_id: str,
    payload: FileUpdate,
    service: FileService = Depends(get_file_service),
):
    return await service.update_file(file_id=file_id, title=payload.title)

@router.get("/{file_id}/download")
async def download_file(file_id: str, service: FileService = Depends(get_file_service)):
    file_item = await service.get_file(file_id)
    stored_path = STORAGE_DIR / file_item.stored_name
    if not stored_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found")
    return FileResponse(
        path=stored_path,
        media_type=file_item.mime_type,
        filename=file_item.original_name,
    )

@router.delete("/{file_id}", status_code=204)
async def delete_file_view(file_id: str, service: FileService = Depends(get_file_service)):
    await service.delete_file(file_id)
