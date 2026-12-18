"""Parse a PDF file into plain text."""

import io

from pypdf import PdfReader


def parse_pdf(file_bytes: bytes) -> str:
    """Return the text of every page, one page after another. A page with no text gives an empty line."""
    pdf_reader = PdfReader(io.BytesIO(file_bytes))
    return "\n".join(page.extract_text() or "" for page in pdf_reader.pages)
