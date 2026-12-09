"""Read a local file or public article URL and preserve the order of its text.

UI entry point: extract_document(source). Pass its Document directly to
text_processing.summarize_document. Locations refer to the original source.
Readers own parsing and extraction warnings. Model inference belongs downstream.
"""

from dataclasses import dataclass
from progress import emit
from pathlib import Path
import re
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile


@dataclass
class TextBlock:
    """One readable passage and a human-readable location such as 'page 3'."""

    text: str
    location: str


@dataclass
class Document:
    """Common reader output. A successful read has at least one nonblank block."""

    title: str
    source: str
    blocks: list[TextBlock]
    warnings: list[str]

    def __post_init__(self):
        if not self.blocks or not any(block.text.strip() for block in self.blocks):
            raise ValueError("No readable text was found in this source.")


def measured(items, total, label, callback):
    if not callback:
        yield from items
        return
    emit(callback, label, 0, total)
    last = 0
    for i, item in enumerate(items, 1):
        yield item
        pct = i * 100 // max(1, total)
        if pct != last:
            emit(callback, label, i, total)
            last = pct


def extract_document(source: str, on_progress=None) -> Document:
    """Route one path or URL to a reader and validate the result.

    Use urllib.parse.urlsplit for HTTP(S) and pathlib for local suffixes.
    Include the existing UTF-8 TXT/Markdown path. Add formats to the UI only
    after their reader passes a fixture test. Report unsupported formats
    and empty documents before loading Kanana.
    Check: a Windows path with spaces and an HTTPS article reach different readers.
    """
    source = source.strip()
    if urlsplit(source).scheme.lower() in {"http", "https"}:
        return extract_web(source, on_progress)
    path = Path(source.strip('"'))
    readers = {".pdf": extract_pdf, ".docx": extract_word, ".hwpx": extract_hwpx}
    suffix = path.suffix.lower()
    if suffix in readers:
        return readers[suffix](path, on_progress)
    if suffix in {".txt", ".md"}:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        blocks = [TextBlock(s.strip(), f"line {i}") for i, s in enumerate(measured(lines, len(lines), "Reading lines", on_progress), 1) if s.strip()]
        return Document(path.name, str(path), blocks, [])
    raise ValueError("Choose PDF, DOCX, HWPX, TXT, Markdown, or an article URL.")


def extract_web(url: str, on_progress=None) -> Document:
    """Fetch static HTML with a timeout and byte limit, then isolate the article.

    Reuse the prototype's requests and BeautifulSoup logic or try Trafilatura.
    Retain the title, headings and paragraphs in reading order. Label body
    paragraphs and exclude navigation. Check: a date in the article survives
    while the same fixture's footer text is absent.
    """
    import requests
    from bs4 import BeautifulSoup, Comment, NavigableString

    with requests.get(url, timeout=(5, 20), stream=True) as response:
        response.raise_for_status()
        mime = response.headers.get("Content-Type", "").split(";")[0].lower()
        if mime and mime not in {"text/html", "application/xhtml+xml"}:
            raise ValueError("Provide the URL of an HTML article.")
        length = response.headers.get("Content-Length", "")
        total = int(length) if length.isdigit() and not response.headers.get("Content-Encoding") else None
        data = bytearray()
        emit(on_progress, "Downloading article", 0, total)
        for part in response.iter_content(65536):
            data.extend(part)
            if len(data) > 8 * 1024 * 1024:
                raise ValueError("Article exceeds the 8 MiB download limit.")
            emit(on_progress, "Downloading article", len(data), total, f"{len(data) // 1024} KiB")
        emit(on_progress, "Parsing article")
        # Respect explicit HTTP encodings and otherwise let the parser inspect the HTML.
        encoding = response.encoding if "charset=" in response.headers.get("Content-Type", "").lower() else None
    page = BeautifulSoup(bytes(data), "html.parser", from_encoding=encoding)
    for tag in page.select("script, style, nav, footer, aside, noscript, template, [hidden], [aria-hidden=true]"):
        tag.decompose()
    body = page.find("article") or page.find("main") or page.body or page
    heading = body.find("h1") or page.title
    # Keep inline runs together. Articles using divs, lists or line breaks
    # still need paragraph boundaries even if they have no <p> elements.
    paragraphs, fragments = [], []
    def flush():
        text = " ".join("".join(fragments).split())
        if text:
            paragraphs.append(text)
        fragments.clear()

    boundaries = {"p", "div", "section", "article", "li", "blockquote", "br",
                  "h1", "h2", "h3", "h4", "h5", "h6", "tr", "td", "th"}
    # Explicit enter/leave events also work for deeply nested page markup.
    stack = [(body, False)]
    while stack:
        node, leaving = stack.pop()
        if leaving:
            flush()
            continue
        if isinstance(node, Comment):
            continue
        if isinstance(node, NavigableString):
            fragments.append(str(node))
            continue
        if node.name in boundaries:
            flush()
            stack.append((node, True))
        stack.extend((child, False) for child in reversed(node.contents))
    flush()
    blocks = [TextBlock(text, f"paragraph {i}") for i, text in enumerate(paragraphs, 1)]
    return Document(heading.get_text(" ", strip=True) if heading else url, url, blocks, [])


def extract_pdf(path: Path, on_progress=None) -> Document:
    """Use pypdf.PdfReader and page.extract_text() in original page order.

    Use one-based page labels and warn about empty pages. Explain encrypted
    or entirely textless inputs. Check: a scanned page between two readable
    pages produces blocks labeled 'page 1' and 'page 3' and a page 2 warning.
    """
    from pypdf import PdfReader

    blocks, warnings = [], []
    with path.open("rb") as stream:
        reader = PdfReader(stream)
        if reader.is_encrypted:
            raise ValueError("Encrypted PDFs are not supported.")
        for number, page in enumerate(measured(reader.pages, len(reader.pages), "Reading PDF pages", on_progress), 1):
            location = f"page {number}"
            text = (page.extract_text() or "").strip()
            if text:
                blocks.append(TextBlock(text, location))
            else:
                warnings.append(f"No readable text on {location}. This page was skipped. Use external OCR if it contains a scan.")
    if not blocks:
        raise ValueError("No readable PDF text. Scanned PDFs need external OCR. Import the searchable PDF after OCR.")
    return Document(path.name, str(path), blocks, warnings)


def extract_word(path: Path, on_progress=None) -> Document:
    """Read body paragraphs and top-level table rows in document order."""
    from docx import Document as WordDocument
    from docx.text.paragraph import Paragraph

    word = WordDocument(path)
    warnings = []
    if word.element.body.xpath(".//w:drawing | .//w:pict"):
        warnings.append("DOCX images and charts are not included in the extracted text.")
    if word.element.body.xpath(".//w:tbl//w:tbl"):
        warnings.append("Nested DOCX tables are not included in the extracted text.")
    blocks = []
    paragraph = table = 0
    for item in measured(word.iter_inner_content(), len(word.element.body.inner_content_elements), "Reading Word blocks", on_progress):
        if isinstance(item, Paragraph):
            paragraph += 1
            if text := item.text.strip():
                blocks.append(TextBlock(text, f"paragraph {paragraph}"))
        else:
            table += 1
            for number, row in enumerate(item.rows, 1):
                # A horizontally merged cell occurs at multiple grid positions.
                cells, previous = [], None
                for cell in row.cells:
                    if cell._tc is not previous:
                        cells.append(cell.text.strip())
                    previous = cell._tc
                if any(cells):
                    blocks.append(TextBlock(" | ".join(cells), f"table {table}, row {number}"))
    return Document(path.name, str(path), blocks, warnings)


def extract_hwpx(path: Path, on_progress=None) -> Document:
    """Read HWPX section XML with zipfile and ElementTree.

    Order section files by numeric index. Join text runs within each paragraph,
    preserve paragraph boundaries and label section/paragraph locations.
    Check with Korean text split across two styled runs. Binary .hwp needs
    a separate validated parser before the app can advertise support.
    """
    blocks, warnings = [], []
    with ZipFile(path) as archive:
        names = archive.namelist()
        if any(name.lower().startswith("bindata/") for name in names):
            warnings.append("HWPX embedded images and charts are not included in the extracted text.")
        sections = []
        for name in names:
            match = re.fullmatch(r"Contents/section(\d+)\.xml", name, re.I)
            if match:
                sections.append((int(match[1]), name))
        for section, name in measured(sorted(sections), len(sections), "Reading HWPX sections", on_progress):
            with archive.open(name) as stream:
                root = ET.parse(stream).getroot()
            for i, paragraph in enumerate(root.iterfind(".//{*}p"), 1):
                runs = paragraph.findall("./{*}run/{*}t")
                text = "".join("".join(run.itertext()) for run in runs).strip()
                if text:
                    blocks.append(TextBlock(text, f"section {section}, paragraph {i}"))
    return Document(path.name, str(path), blocks, warnings)
