import json
from collections.abc import AsyncGenerator
import re

import faiss
import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.models.chunk import ContentChunk
from app.models.file import FileRecord
from app.schemas.file import Citation
from app.services.embedding_service import embedding_service


NO_ANSWER_TEXT = "I could not find this information in the uploaded files."


class RagService:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def answer_question(
        self,
        db: AsyncSession,
        user_id: int,
        question: str,
        file_ids: list[int] | None = None,
    ) -> tuple[str, list[Citation]]:
        chunks = await self._load_chunks(db, user_id, file_ids)
        if not chunks:
            return NO_ANSWER_TEXT, []

        query_vector = await embedding_service.embed_query(question)
        ranked = self._search(question, query_vector, chunks, limit=4)
        if not ranked:
            return NO_ANSWER_TEXT, []

        context = "\n\n".join(
            f"[{chunk.file.filename} | {chunk.source_label or 'Chunk'}] {chunk.text}" for chunk in ranked
        )
        answer = await self._generate_answer(question, context)
        if answer.strip() == NO_ANSWER_TEXT:
            return answer, []
        citations = [
            Citation(
                file_id=chunk.file_id,
                filename=chunk.file.filename,
                snippet=chunk.text[:240],
                start_seconds=chunk.start_seconds,
                end_seconds=chunk.end_seconds,
                page_number=chunk.page_number,
            )
            for chunk in ranked
        ]
        return answer, citations

    async def stream_answer(
        self,
        db: AsyncSession,
        user_id: int,
        question: str,
        file_ids: list[int] | None = None,
    ) -> AsyncGenerator[str, None]:
        answer, citations = await self.answer_question(db, user_id, question, file_ids)
        payload = {"answer": answer, "citations": [citation.model_dump() for citation in citations]}
        for token in answer.split():
            yield json.dumps({"token": token + " "}) + "\n"
        yield json.dumps({"done": True, "payload": payload}) + "\n"

    async def _load_chunks(
        self,
        db: AsyncSession,
        user_id: int,
        file_ids: list[int] | None,
    ) -> list[ContentChunk]:
        stmt = (
            select(ContentChunk)
            .join(ContentChunk.file)
            .options(selectinload(ContentChunk.file))
            .where(FileRecord.user_id == user_id)
        )
        if file_ids:
            stmt = stmt.where(ContentChunk.file_id.in_(file_ids))
        result = await db.execute(stmt)
        return list(result.scalars().all())

    def _search(self, question: str, query_vector: list[float], chunks: list[ContentChunk], limit: int) -> list[ContentChunk]:
        embeddings = np.array([chunk.embedding for chunk in chunks], dtype="float32")
        query = np.array([query_vector], dtype="float32")
        index = faiss.IndexFlatIP(embeddings.shape[1])
        index.add(embeddings)
        scores, indices = index.search(query, min(limit * 3, len(chunks)))
        ranked_hits: list[tuple[float, ContentChunk]] = []
        query_terms = self._normalize_terms(question)
        for score, chunk_index in zip(scores[0], indices[0], strict=False):
            if chunk_index < 0:
                continue
            chunk = chunks[chunk_index]
            lexical_score = self._lexical_overlap_score(query_terms, self._normalize_terms(chunk.text))
            final_score = float(score) + lexical_score
            if self._looks_relevant(chunk.text, final_score):
                ranked_hits.append((final_score, chunk))
        ranked_hits.sort(key=lambda item: item[0], reverse=True)
        return [chunk for _, chunk in ranked_hits[:limit]]

    def _looks_relevant(self, text: str, score: float) -> bool:
        return len(text.strip()) > 20 and score > 0.05

    async def _generate_answer(self, question: str, context: str) -> str:
        if self.settings.xai_api_key:
            try:
                return await self._generate_with_xai(question, context)
            except Exception:
                pass
        if self.settings.openai_api_key:
            try:
                return await self._generate_with_openai(question, context)
            except Exception:
                pass
        intent_answer = self._answer_by_intent(question, context)
        if intent_answer:
            return intent_answer
        question_terms = self._normalize_terms(question)
        best_segment = self._best_matching_segment(context, question_terms)
        if best_segment:
            return best_segment
        return NO_ANSWER_TEXT

    def _answer_by_intent(self, question: str, context: str) -> str | None:
        lowered = question.lower()
        if any(term in lowered for term in {"summarize", "summary", "overview"}):
            segments = [segment.strip() for segment in re.split(r"(?<=[.!?])\s+|\n{2,}", context) if segment.strip()]
            if segments:
                return " ".join(segments[:3])[:500]

        if any(term in lowered for term in {"phone", "mobile", "contact", "email"}):
            email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", context)
            phone_match = re.search(r"(\+?\d[\d\-\s]{7,}\d)", context)
            if "email" in lowered and email_match:
                return f"The email listed in the uploaded file is {email_match.group(0)}."
            if phone_match:
                return f"The phone number listed in the uploaded file is {phone_match.group(1).strip()}."
            if email_match:
                return f"The email listed in the uploaded file is {email_match.group(0)}."
        return None

    def _best_matching_segment(self, context: str, question_terms: set[str]) -> str | None:
        if not question_terms:
            return None
        segments = [segment.strip() for segment in re.split(r"(?<=[.!?])\s+|\n{2,}", context) if segment.strip()]
        ranked_segments: list[tuple[float, int, set[str], str]] = []
        for segment in segments:
            segment_terms = self._normalize_terms(segment)
            overlap = question_terms & segment_terms
            score = self._lexical_overlap_score(question_terms, segment_terms)
            if score > 0:
                ranked_segments.append((score, len(overlap), overlap, segment))
        if not ranked_segments:
            return None
        ranked_segments.sort(key=lambda item: (item[0], item[1]), reverse=True)
        best_score, overlap_count, _overlap_terms, best_segment = ranked_segments[0]
        if overlap_count >= 2 and best_score >= 0.2:
            return best_segment[:500]
        if len(question_terms) == 1 and overlap_count == 1 and best_score >= 1.0:
            return best_segment[:500]
        return None

    def _normalize_terms(self, text: str) -> set[str]:
        stop_words = {
            "what",
            "when",
            "where",
            "which",
            "who",
            "whom",
            "whose",
            "why",
            "how",
            "does",
            "did",
            "is",
            "are",
            "was",
            "were",
            "the",
            "and",
            "for",
            "from",
            "with",
            "that",
            "this",
            "have",
            "has",
            "had",
            "into",
            "about",
            "your",
            "their",
            "there",
            "then",
            "than",
            "them",
            "listed",
            "included",
            "mentioned",
            "resume",
        }
        raw_terms = re.findall(r"[a-zA-Z0-9]+", text.lower())
        terms = {self._normalize_word(term) for term in raw_terms}
        return {term for term in terms if len(term) > 2 and term not in stop_words}

    def _normalize_word(self, word: str) -> str:
        synonym_map = {
            "internships": "internship",
            "projects": "project",
            "skills": "skill",
            "languages": "language",
            "certifications": "certification",
            "contacts": "contact",
            "numbers": "number",
            "emails": "email",
            "phones": "phone",
            "mobile": "phone",
            "contact": "phone",
        }
        if word in synonym_map:
            return synonym_map[word]
        if word.endswith("ies") and len(word) > 4:
            return word[:-3] + "y"
        if word.endswith("s") and len(word) > 4:
            return word[:-1]
        return word

    def _lexical_overlap_score(self, query_terms: set[str], text_terms: set[str]) -> float:
        if not query_terms or not text_terms:
            return 0.0
        overlap = query_terms & text_terms
        if not overlap:
            return 0.0
        return len(overlap) / len(query_terms)

    async def _generate_with_openai(self, question: str, context: str) -> str:  # pragma: no cover
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=self.settings.openai_api_key)
        prompt = (
            "Answer the user's question using only the supplied context.\n"
            "If the answer is missing, reply exactly with: "
            f"{NO_ANSWER_TEXT}\n\n"
            f"Question: {question}\n\nContext:\n{context}"
        )
        response = await client.responses.create(
            model=self.settings.openai_chat_model,
            input=prompt,
        )
        return response.output_text.strip() or NO_ANSWER_TEXT

    async def _generate_with_xai(self, question: str, context: str) -> str:  # pragma: no cover
        from openai import AsyncOpenAI

        client = AsyncOpenAI(
            api_key=self.settings.xai_api_key,
            base_url=self.settings.xai_base_url,
        )
        prompt = (
            "Answer the user's question using only the supplied context.\n"
            "If the answer is missing, reply exactly with: "
            f"{NO_ANSWER_TEXT}\n\n"
            f"Question: {question}\n\nContext:\n{context}"
        )
        response = await client.responses.create(
            model=self.settings.xai_chat_model,
            input=prompt,
        )
        return response.output_text.strip() or NO_ANSWER_TEXT


rag_service = RagService()
