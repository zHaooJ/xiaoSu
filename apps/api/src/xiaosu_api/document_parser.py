from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET

from pypdf import PdfReader

SUPPORTED_EXTENSIONS = {".md", ".markdown", ".txt", ".docx", ".pdf"}


def parse_document(path: Path) -> str:
    extension = path.suffix.lower()
    if extension in {".md", ".markdown", ".txt"}:
        return path.read_text(encoding="utf-8")
    if extension == ".docx":
        return _parse_docx(path)
    if extension == ".pdf":
        return _parse_pdf(path)
    raise ValueError(f"Unsupported document type: {extension}")


def _parse_docx(path: Path) -> str:
    paragraphs: list[str] = []
    with ZipFile(path) as archive:
        with archive.open("word/document.xml") as document_xml:
            root = ET.fromstring(document_xml.read())

    namespace = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    for paragraph in root.findall(".//w:p", namespace):
        texts = [node.text or "" for node in paragraph.findall(".//w:t", namespace)]
        text = "".join(texts).strip()
        if text:
            paragraphs.append(text)
    return "\n".join(paragraphs)


def _parse_pdf(path: Path) -> str:
    reader = PdfReader(str(path))
    pages: list[str] = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append(f"第 {page_number} 页\n{text}")
    if not pages:
        raise ValueError("PDF 中未提取到文本")
    return "\n\n".join(pages)
