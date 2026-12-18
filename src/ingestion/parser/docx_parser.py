"""Parse a Word (.docx) file into plain text."""

import io

from docx import Document as WordDocument


def parse_docx(file_bytes: bytes) -> str:
    """Return the text of every paragraph, one per line."""
    word_document = WordDocument(io.BytesIO(file_bytes))
    return "\n".join(paragraph.text for paragraph in word_document.paragraphs)
