import mimetypes
import uuid
from pathlib import Path

import aiofiles
from fastapi import HTTPException, UploadFile, status
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf.errors import PdfReadError, PdfStreamError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models.chunk import ContentChunk
from app.models.file import FileRecord
from app.models.user import User
from app.services.embedding_service import embedding_service
from app.services.pdf_service import pdf_service
from app.services.summary_service import summary_service
from app.services.transcription_service import transcription_service


ALLOWED_TYPES = {
    "application/pdf": "pdf",
    "audio/mpeg": "audio",
    "audio/wav": "audio",
    "audio/x-wav": "audio",
    "audio/mp4": "audio",
    "audio/webm": "audio",
    "audio/ogg": "audio",
    "audio/m4a": "audio",
    "audio/aac": "audio",
    "video/mp4": "video",
    "video/quicktime": "video",
    "video/x-msvideo": "video",
    "video/mpeg": "video",
    "video/webm": "video",
    "video/ogg": "video",
}

EXTENSION_TYPES = {
    ".pdf": "pdf",
    ".mp3": "audio",
    ".wav": "audio",
    ".m4a": "audio",
    ".aac": "audio",
    ".ogg": "audio",
    ".webm": "audio",
    ".mp4": "video",
    ".mov": "video",
    ".avi": "video",
    ".mpeg": "video",
    ".mpg": "video",
}


class FileService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.splitter = RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=120)

    async def upload_file(self, db: AsyncSession, user: User, uploaded_file: UploadFile) -> FileRecord:
        file_type = self._validate_file(uploaded_file)
        stored_path = await self._save_upload(user.id, uploaded_file)
        file_size = Path(stored_path).stat().st_size
        record = FileRecord(
            user_id=user.id,
            filename=uploaded_file.filename or Path(stored_path).name,
            stored_path=stored_path,
            file_type=file_type,
            content_type=uploaded_file.content_type or mimetypes.guess_type(stored_path)[0] or "",
            size_bytes=file_size,
        )
        db.add(record)
        await db.flush()

        extracted_units = await self._extract_units(Path(stored_path), file_type)
        chunks = await self._build_chunks(record.id, extracted_units)
        if chunks:
            db.add_all(chunks)
        combined_text = "\n".join(unit["text"] for unit in extracted_units)
        short_summary, detailed_summary = await summary_service.summarize(record.filename, combined_text)
        record.short_summary = short_summary
        record.detailed_summary = detailed_summary
        await db.commit()
        await db.refresh(record)
        return record

    async def list_files(self, db: AsyncSession, user_id: int) -> list[FileRecord]:
        result = await db.execute(select(FileRecord).where(FileRecord.user_id == user_id).order_by(FileRecord.created_at.desc()))
        return list(result.scalars().all())

    async def get_file_or_404(self, db: AsyncSession, user_id: int, file_id: int) -> FileRecord:
        result = await db.execute(select(FileRecord).where(FileRecord.id == file_id, FileRecord.user_id == user_id))
        record = result.scalar_one_or_none()
        if not record:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        return record

    def _validate_file(self, uploaded_file: UploadFile) -> str:
        if uploaded_file.content_type in ALLOWED_TYPES:
            return ALLOWED_TYPES[uploaded_file.content_type]
        suffix = Path(uploaded_file.filename or "").suffix.lower()
        if suffix in EXTENSION_TYPES:
            return EXTENSION_TYPES[suffix]
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported file type")

    async def _save_upload(self, user_id: int, uploaded_file: UploadFile) -> str:
        suffix = Path(uploaded_file.filename or "").suffix or ".bin"
        filename = f"{uuid.uuid4().hex}{suffix}"
        user_dir = self.settings.uploads_dir / str(user_id)
        user_dir.mkdir(parents=True, exist_ok=True)
        destination = user_dir / filename

        size_limit = self.settings.max_upload_size_mb * 1024 * 1024
        written = 0
        async with aiofiles.open(destination, "wb") as output:
            while chunk := await uploaded_file.read(1024 * 1024):
                written += len(chunk)
                if written > size_limit:
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File exceeds upload limit")
                await output.write(chunk)
        await uploaded_file.close()
        return str(destination)

    async def _extract_units(self, file_path: Path, file_type: str) -> list[dict]:
        if file_type == "pdf":
            try:
                return pdf_service.extract_text(file_path)
            except (PdfReadError, PdfStreamError) as exc:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or unreadable PDF file") from exc
        return await transcription_service.transcribe(file_path)

    async def _build_chunks(self, file_id: int, extracted_units: list[dict]) -> list[ContentChunk]:
        chunk_payloads: list[dict] = []
        for unit in extracted_units:
            texts = self.splitter.split_text(unit["text"])
            for local_index, text in enumerate(texts):
                chunk_payloads.append(
                    {
                        "text": text,
                        "page_number": unit.get("page_number"),
                        "start_seconds": unit.get("start_seconds"),
                        "end_seconds": unit.get("end_seconds"),
                        "source_label": unit.get("source_label") or f"Chunk {local_index + 1}",
                    }
                )
        if not chunk_payloads:
            return []
        embeddings = await embedding_service.embed_texts([payload["text"] for payload in chunk_payloads])
        return [
            ContentChunk(
                file_id=file_id,
                chunk_index=index,
                text=payload["text"],
                embedding=embeddings[index],
                page_number=payload["page_number"],
                start_seconds=payload["start_seconds"],
                end_seconds=payload["end_seconds"],
                source_label=payload["source_label"],
            )
            for index, payload in enumerate(chunk_payloads)
        ]


file_service = FileService()
