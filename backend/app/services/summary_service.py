from app.config import get_settings


class SummaryService:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def summarize(self, filename: str, content: str) -> tuple[str, str]:
        excerpt = content[:5000]
        if self.settings.xai_api_key:
            try:
                return await self._summarize_with_xai(filename, excerpt)
            except Exception:
                pass
        if self.settings.openai_api_key:
            try:
                return await self._summarize_with_openai(filename, excerpt)
            except Exception:
                pass
        return self._fallback_summary(filename, excerpt)

    async def _summarize_with_openai(self, filename: str, content: str) -> tuple[str, str]:  # pragma: no cover
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=self.settings.openai_api_key)
        prompt = (
            "You are summarizing uploaded files for a retrieval app.\n"
            f"Filename: {filename}\n"
            "Return a concise one paragraph short summary and a more detailed summary separated by <DETAIL>.\n"
            f"Content:\n{content}"
        )
        response = await client.responses.create(
            model=self.settings.openai_chat_model,
            input=prompt,
        )
        text = response.output_text
        short, _, detail = text.partition("<DETAIL>")
        return short.strip(), (detail or short).strip()

    async def _summarize_with_xai(self, filename: str, content: str) -> tuple[str, str]:  # pragma: no cover
        from openai import AsyncOpenAI

        client = AsyncOpenAI(
            api_key=self.settings.xai_api_key,
            base_url=self.settings.xai_base_url,
        )
        prompt = (
            "You are summarizing uploaded files for a retrieval app.\n"
            f"Filename: {filename}\n"
            "Return a concise one paragraph short summary and a more detailed summary separated by <DETAIL>.\n"
            f"Content:\n{content}"
        )
        response = await client.responses.create(
            model=self.settings.xai_chat_model,
            input=prompt,
        )
        text = response.output_text
        short, _, detail = text.partition("<DETAIL>")
        return short.strip(), (detail or short).strip()

    def _fallback_summary(self, filename: str, content: str) -> tuple[str, str]:
        preview = " ".join(content.split())[:280]
        short = f"{filename} summary: {preview}" if preview else f"{filename} was uploaded successfully."
        detail = (
            f"This file contains extracted content that can be used for question answering. "
            f"Preview: {preview or 'No text could be extracted.'}"
        )
        return short, detail


summary_service = SummaryService()
