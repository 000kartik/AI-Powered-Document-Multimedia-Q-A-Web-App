import io
from unittest.mock import AsyncMock, patch

import pytest


@pytest.mark.asyncio
async def test_upload_pdf_and_list_files(client, auth_headers):
    extracted = [{"text": "Revenue increased in Q4 by 18 percent.", "page_number": 1, "source_label": "Page 1"}]
    with patch("app.services.pdf_service.pdf_service.extract_text", return_value=extracted), patch(
        "app.services.summary_service.summary_service.summarize",
        new=AsyncMock(return_value=("Short summary", "Detailed summary")),
    ):
        response = await client.post(
            "/api/files/upload",
            headers=auth_headers,
            files={"file": ("report.pdf", io.BytesIO(b"fake pdf"), "application/pdf")},
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["file_type"] == "pdf"
    assert payload["short_summary"] == "Short summary"

    list_response = await client.get("/api/files", headers=auth_headers)
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1


@pytest.mark.asyncio
async def test_upload_audio_and_fetch_summary(client, auth_headers):
    transcript = [
        {
            "text": "The product launch starts at minute one and pricing is discussed later.",
            "start_seconds": 10.0,
            "end_seconds": 24.0,
            "source_label": "Segment 1",
        }
    ]
    with patch("app.services.transcription_service.transcription_service.transcribe", new=AsyncMock(return_value=transcript)):
        upload = await client.post(
            "/api/files/upload",
            headers=auth_headers,
            files={"file": ("briefing.mp3", io.BytesIO(b"audio-bytes"), "audio/mpeg")},
        )

    file_id = upload.json()["id"]
    summary = await client.get(f"/api/files/{file_id}/summary", headers=auth_headers)
    assert summary.status_code == 200
    assert "short_summary" in summary.json()


@pytest.mark.asyncio
async def test_upload_rejects_bad_type(client, auth_headers):
    response = await client.post(
        "/api/files/upload",
        headers=auth_headers,
        files={"file": ("notes.txt", io.BytesIO(b"text"), "text/plain")},
    )
    assert response.status_code == 400
