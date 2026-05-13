import io
from unittest.mock import AsyncMock, patch

import pytest


@pytest.mark.asyncio
async def test_chat_answer_returns_citations(client, auth_headers):
    extracted = [{"text": "The warranty period is 24 months from purchase.", "page_number": 1, "source_label": "Page 1"}]
    with patch("app.services.pdf_service.pdf_service.extract_text", return_value=extracted), patch(
        "app.services.summary_service.summary_service.summarize",
        new=AsyncMock(return_value=("Warranty summary", "Warranty detail")),
    ):
        upload = await client.post(
            "/api/files/upload",
            headers=auth_headers,
            files={"file": ("warranty.pdf", io.BytesIO(b"fake pdf"), "application/pdf")},
        )

    file_id = upload.json()["id"]
    response = await client.post(
        "/api/chat/ask",
        headers=auth_headers,
        json={"question": "What is the warranty period?", "file_ids": [file_id]},
    )
    assert response.status_code == 200
    payload = response.json()
    assert "24 months" in payload["answer"]
    assert payload["citations"][0]["filename"] == "warranty.pdf"


@pytest.mark.asyncio
async def test_chat_returns_fallback_when_missing(client, auth_headers):
    extracted = [{"text": "This file only covers onboarding steps.", "page_number": 1, "source_label": "Page 1"}]
    with patch("app.services.pdf_service.pdf_service.extract_text", return_value=extracted):
        await client.post(
            "/api/files/upload",
            headers=auth_headers,
            files={"file": ("guide.pdf", io.BytesIO(b"fake pdf"), "application/pdf")},
        )

    response = await client.post("/api/chat/ask", headers=auth_headers, json={"question": "What is the refund policy?"})
    assert response.status_code == 200
    assert response.json()["answer"] == "I could not find this information in the uploaded files."


@pytest.mark.asyncio
async def test_chat_history_includes_user_and_assistant(client, auth_headers):
    extracted = [{"text": "Support is available 24 hours every day.", "page_number": 1, "source_label": "Page 1"}]
    with patch("app.services.pdf_service.pdf_service.extract_text", return_value=extracted):
        await client.post(
            "/api/files/upload",
            headers=auth_headers,
            files={"file": ("support.pdf", io.BytesIO(b"fake pdf"), "application/pdf")},
        )
    await client.post("/api/chat/ask", headers=auth_headers, json={"question": "When is support available?"})
    history = await client.get("/api/chat/history", headers=auth_headers)
    assert history.status_code == 200
    assert [item["role"] for item in history.json()] == ["user", "assistant"]


@pytest.mark.asyncio
async def test_chat_matches_question_with_punctuation_and_sentence_selection(client, auth_headers):
    extracted = [
        {
            "text": "The cancellation period lasts 14 days after signup. Billing resumes after that period ends.",
            "page_number": 3,
            "source_label": "Page 3",
        }
    ]
    with patch("app.services.pdf_service.pdf_service.extract_text", return_value=extracted):
        await client.post(
            "/api/files/upload",
            headers=auth_headers,
            files={"file": ("policy.pdf", io.BytesIO(b"fake pdf"), "application/pdf")},
        )

    response = await client.post(
        "/api/chat/ask",
        headers=auth_headers,
        json={"question": "What's the cancellation period after signup?"},
    )
    assert response.status_code == 200
    assert "14 days after signup" in response.json()["answer"]


@pytest.mark.asyncio
async def test_chat_returns_fallback_for_partial_term_overlap(client, auth_headers):
    extracted = [
        {
            "text": "This project uses React and FastAPI for the user dashboard.",
            "page_number": 1,
            "source_label": "Page 1",
        }
    ]
    with patch("app.services.pdf_service.pdf_service.extract_text", return_value=extracted):
        await client.post(
            "/api/files/upload",
            headers=auth_headers,
            files={"file": ("overview.pdf", io.BytesIO(b"fake pdf"), "application/pdf")},
        )

    response = await client.post(
        "/api/chat/ask",
        headers=auth_headers,
        json={"question": "What is the project timeline?"},
    )
    assert response.status_code == 200
    assert response.json()["answer"] == "I could not find this information in the uploaded files."
