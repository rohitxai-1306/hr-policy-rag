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
