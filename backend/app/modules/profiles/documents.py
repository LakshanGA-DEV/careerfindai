"""Safe handling of uploaded resumes: validation, private storage and text extraction.

Files are parsed as data. Nothing inside them is executed, and text inside them is never treated as an instruction.
"""

import io
import logging
import re
import zipfile
from pathlib import Path

from docx import Document
from pypdf import PdfReader
from pypdf.errors import PyPdfError

from app.core.config import get_settings
from app.db.base import new_id

logger = logging.getLogger(__name__)

PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
MAX_UNZIPPED_BYTES = 40 * 1024 * 1024
MAX_TEXT = 60_000


class DocumentError(Exception):
    """A problem with the file. The message is shown to the person who uploaded it."""


def detect_type(data: bytes) -> str:
    """Decide by content, not by file name or the type the browser claims."""
    if data.startswith(b"%PDF-"):
        return PDF
    if data.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                names = archive.namelist()
                if sum(i.file_size for i in archive.infolist()) > MAX_UNZIPPED_BYTES:
                    raise DocumentError("This document is too large once opened.")
        except zipfile.BadZipFile as error:
            raise DocumentError("This Word file is damaged. Try saving it again.") from error
        if "word/document.xml" in names:
            if any(n.lower().endswith("vbaproject.bin") for n in names):
                raise DocumentError("Documents with macros are not accepted. Save it as a normal .docx file.")
            return DOCX
    raise DocumentError("Please upload a PDF or a Word (.docx) file.")


def extract_text(data: bytes, media_type: str) -> str:
    try:
        text = _pdf_text(data) if media_type == PDF else _docx_text(data)
    except DocumentError:
        raise
    except (PyPdfError, ValueError, KeyError, OSError, RecursionError, TypeError, AttributeError) as error:
        logger.info("document could not be parsed", extra={"kind": type(error).__name__})
        raise DocumentError("We could not read this file. It may be damaged or protected.") from error
    text = re.sub(r"[ \t\xa0]+", " ", text.replace("\x00", ""))
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()
    if len(re.findall(r"\w", text)) < 80:
        raise DocumentError("There is almost no readable text in this file. It may be a scan. Upload a text version, or add your skills by hand.")
    return text[:MAX_TEXT]


def _pdf_text(data: bytes) -> str:
    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted and not reader.decrypt(""):
        raise DocumentError("This PDF is password protected. Remove the password and try again.")
    limit = get_settings().max_document_pages
    if len(reader.pages) > limit:
        raise DocumentError(f"Please upload a document with at most {limit} pages.")
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def _docx_text(data: bytes) -> str:
    document = Document(io.BytesIO(data))
    lines = [p.text for p in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            lines.append(" | ".join(dict.fromkeys(c.text.strip() for c in row.cells if c.text.strip())))
    return "\n".join(lines)


def _storage_path(key: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{32}", key):
        raise ValueError("invalid storage key")
    return get_settings().storage_dir / "documents" / key


def store(data: bytes) -> str:
    """Save under a random name outside any served folder, readable by this process only."""
    key = new_id()
    path = _storage_path(key)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    path.write_bytes(data)
    path.chmod(0o600)
    return key


def delete_stored(key: str) -> None:
    _storage_path(key).unlink(missing_ok=True)


def safe_filename(name: str) -> str:
    cleaned = re.sub(r"[^\w .()-]+", "_", Path(name.replace("\\", "/")).name).strip(" .")
    return cleaned[:150] or "document"


def read_stored(key: str) -> bytes | None:
    path = _storage_path(key)
    return path.read_bytes() if path.exists() else None
