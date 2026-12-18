# Parser (src/ingestion/parser/)

One small file per format plus a dispatcher. Each format parser takes bytes and returns text and knows nothing about storage. The dispatcher downloads, picks the parser by extension and translates failures.

## pdf_parser.py

```python
"""Parse a PDF file into plain text."""

import io

from pypdf import PdfReader


def parse_pdf(file_bytes: bytes) -> str:
    """Return the text of every page, one page after another. A page with no text gives an empty line."""
    pdf_reader = PdfReader(io.BytesIO(file_bytes))
    return "\n".join(page.extract_text() or "" for page in pdf_reader.pages)
```

## docx_parser.py

```python
"""Parse a Word (.docx) file into plain text."""

import io

from docx import Document as WordDocument


def parse_docx(file_bytes: bytes) -> str:
    """Return the text of every paragraph, one per line."""
    word_document = WordDocument(io.BytesIO(file_bytes))
    return "\n".join(paragraph.text for paragraph in word_document.paragraphs)
```

## pptx_parser.py

```python
"""Parse a PowerPoint (.pptx) file into plain text."""

import io

from pptx import Presentation


def parse_pptx(file_bytes: bytes) -> str:
    """Return the text of every slide: its title first, then its other text boxes."""
    presentation = Presentation(io.BytesIO(file_bytes))

    lines = []
    for slide in presentation.slides:
        title_shape = slide.shapes.title
        if title_shape is not None:
            lines.append(title_shape.text)
        for shape in slide.shapes:
            if shape.has_text_frame and shape != title_shape:
                lines.append(shape.text_frame.text)
    return "\n".join(lines)
```

## blob_parser.py

```python
"""Parse one blob from Azure Blob Storage into plain text, choosing the parser by file extension."""

import logging
from pathlib import PurePosixPath

from azure.storage.blob import ContainerClient

from src.ingestion.loader.document_loader import download_blob_bytes
from src.ingestion.parser.docx_parser import parse_docx
from src.ingestion.parser.pdf_parser import parse_pdf
from src.ingestion.parser.pptx_parser import parse_pptx
from src.utils.exceptions import DocumentLoadError, InvalidInputError

logger = logging.getLogger(__name__)

# File extension -> the function that turns that file's bytes into text.
PARSERS = {".pdf": parse_pdf, ".docx": parse_docx, ".pptx": parse_pptx}


def parse_blob(container: ContainerClient, blob_name: str) -> str:
    """Download a blob and return its plain text.

    .txt is decoded directly. Other formats go through the matching parser.
    Raises InvalidInputError for an unsupported extension and DocumentLoadError
    when the download fails or the file cannot be parsed.
    """
    extension = PurePosixPath(blob_name).suffix.lower()
    file_bytes = download_blob_bytes(container, container.container_name, blob_name)

    if extension == ".txt":
        return file_bytes.decode("utf-8")

    parser = PARSERS.get(extension)
    if parser is None:
        logger.error(
            "No parser for file extension",
            extra={"event": "parser_not_found", "blob_name": blob_name, "extension": extension},
        )
        raise InvalidInputError(f"unsupported file extension {extension!r}: {blob_name}")

    try:
        return parser(file_bytes)
    except Exception as error:  # third-party parsers raise many different errors on a bad file
        logger.error(
            "Could not parse file",
            extra={"event": "parse_failed", "blob_name": blob_name, "extension": extension},
        )
        raise DocumentLoadError(f"could not parse file: {blob_name}") from error
```

## Swap points and rules

- **File naming:** `<format>_parser.py` holding `parse_<format>(file_bytes: bytes) -> str`. Parameter is always `file_bytes`. Wrap bytes with `io.BytesIO`.
- **One-line module docstring** per format file ("Parse a PDF file into plain text."), a one-line function docstring saying what the text looks like.
- **Dispatcher:** `PARSERS = {".pdf": parse_pdf, ...}` dict (extension -> function), `parse_blob(container, blob_name) -> str`. Adding a format = new file + one dict entry.
- **`.txt` is decoded directly** (`file_bytes.decode("utf-8")`) and needs no parser.
- **Extension:** `PurePosixPath(blob_name).suffix.lower()`.
- **Errors:** unsupported extension -> log `parser_not_found` (with `blob_name`, `extension`), raise `InvalidInputError`. Parser exception -> log `parse_failed`, raise `DocumentLoadError(...) from error`. The broad `except Exception` is allowed here only, with the comment `# third-party parsers raise many different errors on a bad file`.
- **Libraries:** pypdf (`PdfReader`), python-docx (`Document as WordDocument`), python-pptx (`Presentation`). Name the docx import `WordDocument` so it never clashes with LangChain's `Document`.
- Never log file text.
