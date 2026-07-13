import mimetypes
from pathlib import Path
from uuid import uuid4
from fastapi import HTTPException, UploadFile, status
from src.core.config import STORAGE_DIR
from src.models import StoredFile
from src.repositories.file import FileRepository

class FileService:
    def __init__(self, repository: FileRepository):
        self.repository = repository

    async def list_files(self) -> list[StoredFile]:
        return await self.repository.list_all()

    async def get_file(self, file_id: str) -> StoredFile:
        file_item = await self.repository.get_by_id(file_id)
        if not file_item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        return file_item

    async def create_file(self, title: str, upload_file: UploadFile) -> StoredFile:
        file_id = str(uuid4())
        suffix = Path(upload_file.filename or "").suffix
        stored_name = f"{file_id}{suffix}"
        stored_path = STORAGE_DIR / stored_name

        # Memory optimization: read and write file in 64KB chunks
        size = 0
        try:
            with open(stored_path, "wb") as buffer:
                while True:
                    chunk = await upload_file.read(65536)
                    if not chunk:
                        break
                    buffer.write(chunk)
                    size += len(chunk)
        except Exception as e:
            if stored_path.exists():
                stored_path.unlink()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to write file: {str(e)}"
            )

        if size == 0:
            if stored_path.exists():
                stored_path.unlink()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File is empty")

        file_item = StoredFile(
            id=file_id,
            title=title,
            original_name=upload_file.filename or stored_name,
            stored_name=stored_name,
            mime_type=upload_file.content_type or mimetypes.guess_type(stored_name)[0] or "application/octet-stream",
            size=size,
            processing_status="uploaded",
        )
        
        await self.repository.create(file_item)
        await self.repository.session.commit()
        await self.repository.session.refresh(file_item)
        return file_item

    async def update_file(self, file_id: str, title: str) -> StoredFile:
        file_item = await self.get_file(file_id)
        file_item.title = title
        await self.repository.session.commit()
        await self.repository.session.refresh(file_item)
        return file_item

    async def delete_file(self, file_id: str) -> None:
        file_item = await self.get_file(file_id)
        
        # Delete associated alerts first to avoid ForeignKeyViolationError
        from sqlalchemy import delete
        from src.models import Alert
        await self.repository.session.execute(
            delete(Alert).where(Alert.file_id == file_id)
        )

        stored_path = STORAGE_DIR / file_item.stored_name
        if stored_path.exists():
            try:
                stored_path.unlink()
            except FileNotFoundError:
                pass
        await self.repository.delete(file_item)
        await self.repository.session.commit()
