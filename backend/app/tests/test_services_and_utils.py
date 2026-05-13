from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi import HTTPException

from app.config import get_settings
from app.models.chat import ChatMessage
from app.models.file import FileRecord
from app.models.user import User
from app.schemas.auth import UserCreate
from app.services.auth_service import AuthService
from app.services.embedding_service import embedding_service
from app.services.file_service import file_service
from app.services.pdf_service import pdf_service
from app.services.rag_service import NO_ANSWER_TEXT, rag_service
from app.services.summary_service import summary_service
from app.services.transcription_service import transcription_service
from app.utils.dependencies import get_current_user
from app.utils.security import create_access_token, decode_access_token, hash_password, verify_password


@pytest.mark.asyncio
async def test_auth_service_duplicate_and_invalid_login(session):
    service = AuthService()
    payload = UserCreate(email="duplicate@example.com", password="secret123")
    await service.register(session, payload)

    with pytest.raises(HTTPException):
        await service.register(session, payload)

    with pytest.raises(HTTPException):
        await service.login(session, UserCreate(email="duplicate@example.com", password="bad-pass"))


def test_security_helpers_round_trip():
    password_hash = hash_password("secret123")
    assert verify_password("secret123", password_hash)
    assert not verify_password("wrong", password_hash)

    token = create_access_token("person@example.com")
    payload = decode_access_token(token)
    assert payload["sub"] == "person@example.com"
    assert decode_access_token("not-a-token") is None


def test_pdf_service_extracts_page_content(tmp_path):
    fake_page = SimpleNamespace(extract_text=lambda: "Important policy details")
    fake_reader = SimpleNamespace(pages=[fake_page])
    with patch("app.services.pdf_service.PdfReader", return_value=fake_reader):
        result = pdf_service.extract_text(tmp_path / "sample.pdf")
    assert result == [{"text": "Important policy details", "page_number": 1, "source_label": "Page 1"}]


@pytest.mark.asyncio
async def test_embedding_summary_and_transcription_fallbacks(tmp_path):
    get_settings().openai_api_key = None
    vectors = await embedding_service.embed_texts(["hello world", "pricing details"])
    assert len(vectors) == 2
    assert len(vectors[0]) == embedding_service.dimensions

    short, detailed = await summary_service.summarize("deck.pdf", "Pricing details and launch notes")
    assert "deck.pdf" in short
    assert "Preview" in detailed

    transcript = await transcription_service.transcribe(tmp_path / "meeting.mp3")
    assert transcript[0]["start_seconds"] == 0.0


@pytest.mark.asyncio
async def test_get_current_user_rejects_invalid_token(session):
    with pytest.raises(HTTPException):
        await get_current_user(token="bad-token", db=session)


@pytest.mark.asyncio
async def test_get_current_user_loads_user(session):
    user = User(email="member@example.com", password_hash=hash_password("secret123"))
    session.add(user)
    await session.commit()
    token = create_access_token(user.email)
    current = await get_current_user(token=token, db=session)
    assert current.email == "member@example.com"


@pytest.mark.asyncio
async def test_file_service_lookup_and_listing(session):
    user = User(email="owner@example.com", password_hash=hash_password("secret123"))
    session.add(user)
    await session.flush()
    record = FileRecord(
        user_id=user.id,
        filename="notes.pdf",
        stored_path="storage/uploads/notes.pdf",
        file_type="pdf",
        content_type="application/pdf",
        size_bytes=42,
    )
    session.add(record)
    await session.commit()

    files = await file_service.list_files(session, user.id)
    assert len(files) == 1
    loaded = await file_service.get_file_or_404(session, user.id, record.id)
    assert loaded.filename == "notes.pdf"

    with pytest.raises(HTTPException):
        await file_service.get_file_or_404(session, user.id, 999)


@pytest.mark.asyncio
async def test_rag_service_stream_and_history_storage(session):
    user = User(email="rag@example.com", password_hash=hash_password("secret123"))
    session.add(user)
    await session.flush()
    file_record = FileRecord(
        user_id=user.id,
        filename="briefing.pdf",
        stored_path="briefing.pdf",
        file_type="pdf",
        content_type="application/pdf",
        size_bytes=10,
    )
    session.add(file_record)
    await session.flush()
    await file_service._build_chunks(
        file_record.id,
        [{"text": "The renewal window lasts thirty days after expiration.", "page_number": 2, "source_label": "Page 2"}],
    )
    chunks = await file_service._build_chunks(
        file_record.id,
        [{"text": "The renewal window lasts thirty days after expiration.", "page_number": 2, "source_label": "Page 2"}],
    )
    session.add_all(chunks)
    session.add(ChatMessage(user_id=user.id, role="assistant", content="Saved", citations=[]))
    await session.commit()

    answer, citations = await rag_service.answer_question(session, user.id, "How long is the renewal window?")
    assert "renewal window" in answer.lower()
    assert citations[0].page_number == 2

    streamed = [item async for item in rag_service.stream_answer(session, user.id, "How long is the renewal window?")]
    assert any('"done": true' in item.lower() for item in streamed)

    empty_answer, empty_citations = await rag_service.answer_question(session, user.id, "Unknown topic", [999])
    assert empty_answer == NO_ANSWER_TEXT
    assert empty_citations == []


@pytest.mark.asyncio
async def test_database_generator_yields_session():
    from app.database import get_db_session

    generator = get_db_session()
    session = await anext(generator)
    assert session is not None
    await generator.aclose()
