"""Read a local file or public article URL and preserve the order of its text.

UI entry point: extract_document(source). Pass its Document directly to
text_processing.summarize_document. Locations refer to the original source.
Readers own parsing and extraction warnings. Model inference belongs downstream.
"""

from dataclasses import dataclass
from pathlib import Path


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


def extract_document(source: str) -> Document:
    """Route one path or URL to a reader and validate the result.

    Use urllib.parse.urlsplit for HTTP(S) and pathlib for local suffixes.
    Include the existing UTF-8 TXT/Markdown path. Add formats to the UI only
    after their reader passes a fixture test. Report unsupported formats
    and empty documents before loading Kanana.
    Check: a Windows path with spaces and an HTTPS article reach different readers.
    """
    raise NotImplementedError


def extract_web(url: str) -> Document:
    """Fetch static HTML with a timeout and byte limit, then isolate the article.

    Reuse the prototype's requests and BeautifulSoup logic or try Trafilatura.
    Retain the title, headings and paragraphs in reading order. Label body
    paragraphs and exclude navigation. Check: a date in the article survives
    while the same fixture's footer text is absent.
    """
    raise NotImplementedError


def extract_pdf(path: Path) -> Document:
    """Use pypdf.PdfReader and page.extract_text() in original page order.

    Use one-based page labels and warn about empty pages. Explain encrypted
    or entirely textless inputs. Check: a scanned page between two readable
    pages produces blocks labeled 'page 1' and 'page 3' and a page 2 warning.
    """
    raise NotImplementedError


def extract_word(path: Path) -> Document:
    """Use python-docx to read DOCX body paragraphs in order.

    Retain nonblank headings and paragraphs with their original paragraph
    numbers. Document table and image limitations. Check a fixture containing
    a heading, an empty paragraph and a final numerical result.
    """
    raise NotImplementedError


def extract_hwpx(path: Path) -> Document:
    """Read HWPX section XML with zipfile and ElementTree.

    Order section files by numeric index. Join text runs within each paragraph,
    preserve paragraph boundaries and label section/paragraph locations.
    Check with Korean text split across two styled runs. Binary .hwp needs
    a separate validated parser before the app can advertise support.
    """
    raise NotImplementedError
