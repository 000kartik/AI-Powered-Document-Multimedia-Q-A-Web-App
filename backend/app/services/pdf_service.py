from pathlib import Path

from pypdf import PdfReader


class PdfService:
    def extract_text(self, file_path: Path) -> list[dict]:
        reader = PdfReader(str(file_path))
        pages: list[dict] = []
        for index, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            if text.strip():
                pages.append(
                    {
                        "text": text.strip(),
                        "page_number": index + 1,
                        "source_label": f"Page {index + 1}",
                    }
                )
        return pages


pdf_service = PdfService()
