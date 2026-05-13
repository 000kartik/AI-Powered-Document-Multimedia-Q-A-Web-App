import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db_session
from app.models.chat import ChatMessage
from app.schemas.chat import ChatAskRequest, ChatAskResponse, ChatMessageRead
from app.services.rag_service import rag_service
from app.utils.dependencies import get_current_user


router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/ask", response_model=ChatAskResponse)
async def ask_question(
    payload: ChatAskRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
):
    user_message = ChatMessage(user_id=current_user.id, role="user", content=payload.question, citations=[])
    db.add(user_message)
    await db.flush()

    if payload.stream:
        async def event_stream():
            async for item in rag_service.stream_answer(db, current_user.id, payload.question, payload.file_ids):
                yield item

        return StreamingResponse(event_stream(), media_type="application/x-ndjson")

    answer, citations = await rag_service.answer_question(db, current_user.id, payload.question, payload.file_ids)
    assistant_message = ChatMessage(
        user_id=current_user.id,
        role="assistant",
        content=answer,
        citations=[citation.model_dump() for citation in citations],
    )
    db.add(assistant_message)
    await db.commit()
    return ChatAskResponse(answer=answer, citations=citations)


@router.get("/history", response_model=list[ChatMessageRead])
async def get_history(
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_user),
) -> list[ChatMessageRead]:
    result = await db.execute(
        select(ChatMessage).where(ChatMessage.user_id == current_user.id).order_by(ChatMessage.created_at.asc())
    )
    return [ChatMessageRead.model_validate(item) for item in result.scalars().all()]
