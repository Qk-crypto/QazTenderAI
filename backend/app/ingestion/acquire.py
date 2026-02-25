from __future__ import annotations

import mimetypes
import os
from io import BytesIO
from urllib.parse import urlparse, unquote

import requests
from bs4 import BeautifulSoup

from .types import AcquiredDocument, InputMode


class AcquireError(RuntimeError):
    pass


def acquire_from_text(text: str, source: str = "pasted") -> AcquiredDocument:
    return AcquiredDocument(mode=InputMode.TEXT, source=source, raw_text=text or "", content_type="text/plain")


def _extract_text_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript"]):
        tag.extract()
    main = soup.find("main") or soup.find("article") or soup.body
    return (main.get_text("\n") if main else soup.get_text("\n")) or ""


def acquire_from_url(url: str, source: str | None = None, timeout_s: int = 20) -> AcquiredDocument:
    source = source or url
    parsed = urlparse(url)

    if parsed.scheme == "file":
        path = unquote(parsed.path or "")
        if not path or not os.path.isabs(path) or not os.path.exists(path):
            raise AcquireError("Invalid file:// URL")
        data = open(path, "rb").read()
        return acquire_from_file_bytes(os.path.basename(path) or "file", data, content_type=None)

    try:
        resp = requests.get(url, timeout=timeout_s, headers={"User-Agent": "Mozilla/5.0 (QazTenderAI)"})
        resp.raise_for_status()
    except Exception as e:
        raise AcquireError(f"URL fetch failed: {e}") from e

    ct = (resp.headers.get("Content-Type") or "text/html").split(";")[0].strip().lower()
    if "text/html" in ct or resp.text.lstrip().startswith("<"):
        raw_text = _extract_text_from_html(resp.text)
        return AcquiredDocument(mode=InputMode.URL, source=source, raw_text=raw_text, content_type="text/html", url_final=resp.url)

    return AcquiredDocument(mode=InputMode.URL, source=source, raw_text=resp.text or "", content_type=ct, url_final=resp.url)


def _extract_pdf_text(file_bytes: bytes) -> str:
    """
    Robust PDF text extraction using pdfplumber (pdfminer.six under the hood).
    This avoids the broken '%PDF-1.4\\n...' raw-binary decode that causes nonsense text.
    """
    try:
        import pdfplumber  # type: ignore
    except Exception as e:
        raise AcquireError("pdfplumber is required to extract PDF text. Install with: pip install pdfplumber") from e

    text_parts: list[str] = []
    with pdfplumber.open(BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            try:
                t = page.extract_text() or ""
            except Exception:
                t = ""
            if t:
                text_parts.append(t)

    return "\n\n".join(text_parts).strip()


def _extract_docx_text(file_bytes: bytes) -> str:
    try:
        from docx import Document  # type: ignore
    except Exception as e:
        raise AcquireError("python-docx is required to extract DOCX text. Install with: pip install python-docx") from e

    doc = Document(BytesIO(file_bytes))
    parts: list[str] = []
    for p in doc.paragraphs:
        if p.text and p.text.strip():
            parts.append(p.text.strip())
    return "\n".join(parts).strip()


def acquire_from_file_bytes(filename: str, file_bytes: bytes, content_type: str | None = None) -> AcquiredDocument:
    ext = os.path.splitext(filename)[1].lower()
    ct = (content_type or mimetypes.types_map.get(ext) or "application/octet-stream").lower()

    # Prefer extension-based detection (more reliable than ct in many uploads)
    is_pdf = ext == ".pdf" or ct == "application/pdf"
    is_docx = ext == ".docx" or ct in {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
    }

    raw_text = ""

    if is_pdf:
        raw_text = _extract_pdf_text(file_bytes)
        return AcquiredDocument(mode=InputMode.FILE, source=filename, raw_text=raw_text, content_type="application/pdf")

    if is_docx:
        raw_text = _extract_docx_text(file_bytes)
        return AcquiredDocument(mode=InputMode.FILE, source=filename, raw_text=raw_text, content_type=ct)

    # Fallback: try utf-8 decode for plain-text-ish files
    try:
        raw_text = file_bytes.decode("utf-8", errors="ignore")
    except Exception:
        raw_text = ""

    return AcquiredDocument(mode=InputMode.FILE, source=filename, raw_text=raw_text, content_type=ct)