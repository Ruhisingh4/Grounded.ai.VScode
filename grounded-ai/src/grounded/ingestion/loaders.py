"""Extract text from uploaded files (PDF, DOCX, TXT, MD) and read licence manifests."""

import csv
import io
import zipfile
from pathlib import Path
from xml.etree import ElementTree
from typing import Dict, List, Optional, Tuple

Pages = List[Tuple[Optional[int], str]]

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


class UnsupportedFileType(ValueError):
    pass


_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def docx_text(data: bytes) -> str:
    """Paragraph text of a .docx file, using only the standard library.

    A .docx is a zip archive; the body lives in word/document.xml as <w:p>
    paragraphs containing <w:t> text runs.
    """
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            root = ElementTree.fromstring(archive.read("word/document.xml"))
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError) as exc:
        raise ValueError("Could not read the .docx file") from exc
    paragraphs = []
    for paragraph in root.iter(f"{_W}p"):
        parts = []
        for node in paragraph.iter():
            if node.tag == f"{_W}t" and node.text:
                parts.append(node.text)
            elif node.tag == f"{_W}tab":
                parts.append("\t")
            elif node.tag in (f"{_W}br", f"{_W}cr"):
                parts.append("\n")
        paragraphs.append("".join(parts))
    return "\n".join(paragraphs)


def extract_pages(filename: str, data: bytes) -> Pages:
    """Return ``[(page_number_or_None, text), ...]`` for the given file contents."""
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        return [(i, page.extract_text() or "") for i, page in enumerate(reader.pages, start=1)]
    if suffix == ".docx":
        return [(None, docx_text(data))]
    if suffix in {".txt", ".md"}:
        return [(None, data.decode("utf-8", errors="replace"))]
    raise UnsupportedFileType(
        f"Unsupported file type '{suffix or filename}'. Use one of: "
        + ", ".join(sorted(SUPPORTED_EXTENSIONS))
    )


def load_document(path: Path) -> Pages:
    path = Path(path)
    return extract_pages(path.name, path.read_bytes())


def load_licences(csv_path: Path) -> Dict[str, Dict[str, str]]:
    """Read a licence manifest CSV keyed by its ``filename`` column."""
    with open(csv_path, newline="", encoding="utf-8") as fh:
        return {row["filename"]: row for row in csv.DictReader(fh)}
