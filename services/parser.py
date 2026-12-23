"""Extract text without saving the original document or following external links."""

import re
from io import BytesIO
from pathlib import Path
from unicodedata import normalize
from zipfile import ZipFile

from docx import Document
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml.ns import qn
from pypdf import PdfReader

MAX_BYTES = 5 * 1024 * 1024
MAX_PAGES = 12
MAX_TEXT = 100000


class DocumentError(ValueError):
    """Errors with safe messages suitable for the upload dialog."""


def read_pdf(raw):
    if not raw.startswith(b"%PDF-"):
        raise DocumentError("This file is not a valid PDF. Check its extension.")
    reader = PdfReader(BytesIO(raw), strict=False)
    if reader.is_encrypted:
        raise DocumentError("Export an unlocked PDF before uploading.")
    count = len(reader.pages)
    if not 1 <= count <= MAX_PAGES:
        raise DocumentError(f"Choose a PDF with 1 to {MAX_PAGES} pages.")
    text, links = [], []
    for page in reader.pages:
        text.append(page.extract_text() or "")
        for ref in page.get("/Annots", []) or []:
            annotation = ref.get_object()
            action = annotation.get("/A")
            if action:
                uri = action.get_object().get("/URI")
                if isinstance(uri, str):
                    links.append(uri)
    issues = []
    if any(not page.strip() for page in text):
        issues.append("A page has no extractable text. Remove blank pages or run OCR on scans.")
    return "\n".join(text), count, links, issues


def read_docx(raw):
    if not raw.startswith(b"PK\x03\x04"):
        raise DocumentError("This file is not a valid DOCX. Save it as a Word document.")
    with ZipFile(BytesIO(raw)) as archive:
        members = archive.infolist()
        if len(members) > 1200 or sum(m.file_size for m in members) > 30 * 1024 * 1024:
            raise DocumentError("This Word file is too large when unpacked. Remove embedded media.")
        if not {"[Content_Types].xml", "word/document.xml"} <= set(archive.namelist()):
            raise DocumentError("The uploaded archive is not a Word document.")
        if any(m.flag_bits & 1 or m.filename.lower().endswith("vbaproject.bin") for m in members):
            raise DocumentError("Upload an unlocked, macro-free DOCX.")
    doc = Document(BytesIO(raw))
    parts = [
        r.target_part
        for r in doc.part.rels.values()
        if not r.is_external and r.reltype in (RT.HEADER, RT.FOOTER)
    ]
    parts.insert(0, doc.part)
    parts.sort(key=lambda p: 0 if "/header" in str(p.partname) else 1)
    lines, links = [], []
    for part in parts:
        # Paragraphs in table cells, text boxes and hyperlinks are included in document order.
        for para in part.element.iter(qn("w:p")):
            fragments = []
            for node in para.iter():
                if node.tag == qn("w:t") and node.text:
                    fragments.append(node.text)
                elif node.tag in (qn("w:br"), qn("w:cr")):
                    fragments.append("\n")
                elif node.tag == qn("w:tab"):
                    fragments.append(" ")
            lines.append("".join(fragments))
        links.extend(
            r.target_ref for r in part.rels.values() if r.is_external and r.reltype == RT.HYPERLINK
        )
    # Word pagination depends on the rendering engine and installed fonts.
    issues = []
    if doc.tables:
        issues.append(
            "A Word table was found. Move critical details into single-column paragraphs."
        )
    if doc.inline_shapes:
        issues.append("Embedded graphics detected. Repeat any important information in plain text.")
    if any(part.element.xpath(".//w:txbxContent") for part in parts):
        issues.append("Text boxes can disrupt reading order. Use ordinary paragraphs.")
    return "\n".join(lines), None, links, issues


def extract(filename, raw):
    suffix = Path(filename).suffix.lower()
    if suffix not in (".pdf", ".docx"):
        raise DocumentError("Choose a PDF or DOCX file.")
    if not raw or len(raw) > MAX_BYTES:
        raise DocumentError("The file must be nonempty and no larger than 5 MB.")
    try:
        text, pages, links, issues = (read_pdf if suffix == ".pdf" else read_docx)(raw)
    except DocumentError:
        raise
    except Exception as exc:
        raise DocumentError(
            "This document could not be opened. Re-export it as PDF or DOCX."
        ) from exc
    text = normalize("NFKC", text).replace("\u200b", "").replace("\x00", "")
    text = "\n".join(" ".join(line.split()) for line in text.splitlines() if line.strip())
    if len(text) > MAX_TEXT:
        raise DocumentError("This document is too long. Upload a shorter resume.")
    if len(re.findall(r"[^\W_]", text)) < 12:
        raise DocumentError(
            "No readable text found. Use a text-based PDF or DOCX. Scans need OCR first."
        )
    extras = [
        s.removeprefix("mailto:")
        for s in dict.fromkeys(links)
        if len(s) < 400 and s.startswith(("https://", "http://", "mailto:")) and s not in text
    ]
    return text, pages, extras[:20], issues


def upload(file):
    name = file.filename if file else ""
    if not name or len(name) > 180 or any(c in name for c in ("/", "\\", "\x00", ":", "..")):
        raise DocumentError("Choose a PDF or DOCX with a simple filename and no path.")
    expected = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    }
    suffix = Path(name).suffix.lower()
    if suffix not in expected or file.mimetype != expected[suffix]:
        raise DocumentError("File type mismatch. Upload a PDF or DOCX with its correct MIME type.")
    return name, extract(name, file.read(MAX_BYTES + 1))
