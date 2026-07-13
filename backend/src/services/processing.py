import logging
from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.config import STORAGE_DIR
from src.models import Alert, StoredFile
from src.repositories.file import FileRepository
from src.repositories.alert import AlertRepository

logger = logging.getLogger(__name__)

class ProcessingService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.file_repo = FileRepository(session)
        self.alert_repo = AlertRepository(session)

    async def process_file(self, file_id: str) -> None:
        file_item = await self.file_repo.get_by_id(file_id)
        if not file_item:
            logger.error(f"File {file_id} not found in database.")
            return

        try:
            # 1. Update status to processing
            file_item.processing_status = "processing"
            await self.session.commit()

            # 2. Scan for threats
            reasons = []
            extension = Path(file_item.original_name).suffix.lower()

            if extension in {".exe", ".bat", ".cmd", ".sh", ".js"}:
                reasons.append(f"suspicious extension {extension}")

            if file_item.size > 10 * 1024 * 1024:
                reasons.append("file is larger than 10 MB")

            if extension == ".pdf" and file_item.mime_type not in {"application/pdf", "application/octet-stream"}:
                reasons.append("pdf extension does not match mime type")

            file_item.scan_status = "suspicious" if reasons else "clean"
            file_item.scan_details = ", ".join(reasons) if reasons else "no threats found"
            file_item.requires_attention = bool(reasons)

            # 3. Extract metadata
            stored_path = STORAGE_DIR / file_item.stored_name
            if not stored_path.exists():
                file_item.processing_status = "failed"
                file_item.scan_status = file_item.scan_status or "failed"
                file_item.scan_details = "stored file not found during metadata extraction"
                
                alert = Alert(
                    file_id=file_id,
                    level="critical",
                    message="File processing failed: stored file not found"
                )
                await self.alert_repo.create(alert)
                await self.session.commit()
                return

            metadata = {
                "extension": extension,
                "size_bytes": file_item.size,
                "mime_type": file_item.mime_type,
            }

            # Optimized file scanning (streaming / chunk-based)
            if file_item.mime_type.startswith("text/"):
                line_count = 0
                char_count = 0
                with open(stored_path, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        line_count += 1
                        char_count += len(line)
                metadata["line_count"] = line_count
                metadata["char_count"] = char_count

            elif file_item.mime_type == "application/pdf":
                pattern = b"/Type /Page"
                approx_page_count = 0
                chunk_size = 65536
                overlap = len(pattern) - 1
                buffer = b""
                with open(stored_path, "rb") as f:
                    while True:
                        chunk = f.read(chunk_size)
                        if not chunk:
                            break
                        search_data = buffer + chunk
                        approx_page_count += search_data.count(pattern)
                        buffer = chunk[-overlap:] if len(chunk) >= overlap else search_data[-overlap:]
                metadata["approx_page_count"] = max(approx_page_count, 1)

            file_item.metadata_json = metadata
            file_item.processing_status = "processed"

            # 4. Create Alert
            if file_item.requires_attention:
                alert = Alert(
                    file_id=file_id,
                    level="warning",
                    message=f"File requires attention: {file_item.scan_details}",
                )
            else:
                alert = Alert(
                    file_id=file_id,
                    level="info",
                    message="File processed successfully",
                )

            await self.alert_repo.create(alert)
            await self.session.commit()

        except Exception as e:
            logger.exception(f"Error processing file {file_id}")
            try:
                # Mark as failed in DB
                file_item.processing_status = "failed"
                file_item.scan_status = "failed"
                file_item.scan_details = f"Processing error: {str(e)}"
                
                alert = Alert(
                    file_id=file_id,
                    level="critical",
                    message=f"File processing failed: {str(e)}"
                )
                await self.alert_repo.create(alert)
                await self.session.commit()
            except Exception as inner_e:
                logger.error(f"Failed to record processing failure for file {file_id}: {inner_e}")
