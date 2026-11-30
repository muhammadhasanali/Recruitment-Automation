"""Step 1 of the pipeline: turn a CV file (PDF / DOCX / TXT) into plain text."""
import io
from pathlib import Path

import pdfplumber
from docx import Document


def extract_text(data: bytes, filename: str) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            return "\n".join((p.extract_text() or "") for p in pdf.pages).strip()
    if ext == ".docx":
        doc = Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(parts).strip()
    if ext == ".txt":
        return data.decode("utf-8", errors="ignore").strip()
    raise ValueError(f"Unsupported file type: {ext or 'unknown'}")
