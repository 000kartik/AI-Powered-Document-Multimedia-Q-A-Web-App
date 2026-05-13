import io
from unittest.mock import patch

import pytest


@pytest.mark.asyncio
async def test_chat_streaming_route_returns_ndjson(client, auth_headers):
    extracted = [{"text": "The kickoff begins at minute two.", "page_number": 1, "source_label": "Page 1"}]
    with patch("app.services.pdf_service.pdf_service.extract_text", return_value=extracted):
        await client.post(
            "/api/files/upload",
            headers=auth_headers,
            files={"file": ("agenda.pdf", io.BytesIO(b"pdf"), "application/pdf")},
        )

    response = await client.post(
        "/api/chat/ask",
        headers=auth_headers,
        json={"question": "When does the kickoff begin?", "stream": True},
    )
    assert response.status_code == 200
    assert '"done": true' in response.text.lower()
