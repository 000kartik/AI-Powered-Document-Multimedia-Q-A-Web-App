from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.file import Citation


class ChatAskRequest(BaseModel):
    question: str = Field(min_length=1)
    file_ids: list[int] | None = None
    stream: bool = False


class ChatAskResponse(BaseModel):
    answer: str
    citations: list[Citation]


class ChatMessageRead(BaseModel):
    id: int
    role: str
    content: str
    citations: list[dict]
    created_at: datetime

    model_config = {"from_attributes": True}
