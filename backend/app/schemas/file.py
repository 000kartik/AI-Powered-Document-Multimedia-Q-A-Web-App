from datetime import datetime

from pydantic import BaseModel


class Citation(BaseModel):
    file_id: int
    filename: str
    snippet: str
    start_seconds: float | None = None
    end_seconds: float | None = None
    page_number: int | None = None


class FileSummary(BaseModel):
    short_summary: str | None
    detailed_summary: str | None


class FileRead(BaseModel):
    id: int
    filename: str
    file_type: str
    content_type: str
    size_bytes: int
    short_summary: str | None
    detailed_summary: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
