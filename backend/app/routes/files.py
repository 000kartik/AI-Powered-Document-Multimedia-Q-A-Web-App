from fastapi import APIRouter, Depends, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db_session
from app.schemas.file import FileRead, FileSummary
from app.services.file_service import file_service
from app.utils.dependencies import get_current_user


router = APIRouter(prefix="/files", tags=["files"])
media_router = APIRouter(prefix="/media", tags=["media"])


@router.post("/upload", response_model=FileRead)
async def upload_file(
    file: UploadFile,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
) -> FileRead:
    record = await file_service.upload_file(db, current_user, file)
    return FileRead.model_validate(record)


@router.get("", response_model=list[FileRead])
async def list_files(
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
) -> list[FileRead]:
    files = await file_service.list_files(db, current_user.id)
    return [FileRead.model_validate(item) for item in files]


@router.get("/{file_id}/summary", response_model=FileSummary)
async def get_summary(
    file_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
) -> FileSummary:
    record = await file_service.get_file_or_404(db, current_user.id, file_id)
    return FileSummary(short_summary=record.short_summary, detailed_summary=record.detailed_summary)


@media_router.get("/{file_id}")
async def get_media(
    file_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
) -> FileResponse:
    record = await file_service.get_file_or_404(db, current_user.id, file_id)
    return FileResponse(record.stored_path, media_type=record.content_type, filename=record.filename)
