from pathlib import Path

import httpx

from app.config import get_settings


class TranscriptionService:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def transcribe(self, file_path: Path) -> list[dict]:
        if self.settings.xai_api_key:
            try:
                return await self._transcribe_with_xai(file_path)
            except Exception:
                pass
        if self.settings.openai_api_key:
            try:
                return await self._transcribe_with_openai(file_path)
            except Exception:
                pass
        return self._mock_transcript(file_path)

    async def _transcribe_with_xai(self, file_path: Path) -> list[dict]:  # pragma: no cover
        content_type = self._guess_content_type(file_path)
        async with httpx.AsyncClient(timeout=120.0) as client:
            with file_path.open("rb") as media_file:
                response = await client.post(
                    f"{self.settings.xai_base_url}/stt",
                    headers={"Authorization": f"Bearer {self.settings.xai_api_key}"},
                    files={"file": (file_path.name, media_file, content_type)},
                )
        response.raise_for_status()
        payload = response.json()
        segments = payload.get("segments") or []
        if not segments and payload.get("text"):
            return [
                {
                    "text": payload["text"].strip(),
                    "start_seconds": 0.0,
                    "end_seconds": 15.0,
                    "source_label": "Segment 1",
                }
            ]
        normalized_segments = []
        for index, segment in enumerate(segments):
            normalized_segments.append(
                {
                    "text": str(segment.get("text", "")).strip(),
                    "start_seconds": float(segment.get("start", 0.0) or 0.0),
                    "end_seconds": float(segment.get("end", 0.0) or 0.0),
                    "source_label": f"Segment {index + 1}",
                }
            )
        return normalized_segments

    async def _transcribe_with_openai(self, file_path: Path) -> list[dict]:  # pragma: no cover
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=self.settings.openai_api_key)
        with file_path.open("rb") as media_file:
            transcript = await client.audio.transcriptions.create(
                model="gpt-4o-mini-transcribe",
                file=media_file,
                response_format="verbose_json",
                timestamp_granularities=["segment"],
            )
        segments = []
        for index, segment in enumerate(transcript.segments or []):
            segments.append(
                {
                    "text": segment["text"].strip(),
                    "start_seconds": float(segment["start"]),
                    "end_seconds": float(segment["end"]),
                    "source_label": f"Segment {index + 1}",
                }
            )
        return segments

    def _mock_transcript(self, file_path: Path) -> list[dict]:
        stem_text = file_path.stem.replace("-", " ").replace("_", " ")
        return [
            {
                "text": f"Transcript placeholder for {stem_text}. Add an OpenAI API key for real transcription.",
                "start_seconds": 0.0,
                "end_seconds": 15.0,
                "source_label": "Segment 1",
            }
        ]

    def _guess_content_type(self, file_path: Path) -> str:
        suffix = file_path.suffix.lower()
        return {
            ".mp3": "audio/mpeg",
            ".wav": "audio/wav",
            ".m4a": "audio/mp4",
            ".mp4": "video/mp4",
            ".mov": "video/quicktime",
            ".avi": "video/x-msvideo",
            ".webm": "video/webm",
            ".ogg": "audio/ogg",
        }.get(suffix, "application/octet-stream")


transcription_service = TranscriptionService()
