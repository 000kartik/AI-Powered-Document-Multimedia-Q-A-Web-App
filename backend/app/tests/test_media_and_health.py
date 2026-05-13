import io
from unittest.mock import AsyncMock, patch

import pytest


@pytest.mark.asyncio
async def test_media_endpoint_serves_user_file(client, auth_headers):
    extracted = [{"text": "Launch remarks begin immediately.", "start_seconds": 0.0, "end_seconds": 8.0, "source_label": "Segment 1"}]
    with patch("app.services.transcription_service.transcription_service.transcribe", new=AsyncMock(return_value=extracted)):
        upload = await client.post(
            "/api/files/upload",
            headers=auth_headers,
            files={"file": ("session.mp4", io.BytesIO(b"video-bytes"), "video/mp4")},
        )
    file_id = upload.json()["id"]
    media = await client.get(f"/api/media/{file_id}", headers=auth_headers)
    assert media.status_code == 200


@pytest.mark.asyncio
async def test_health_endpoint(client):
    response = await client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"message": "ok"}
