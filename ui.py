"""Desktop interface launched by the installed application's shortcut.

A reader selects one file or enters one article URL, chooses a style and
receives Korean notes. Use tkinter/ttk or the team's chosen GUI toolkit.
The installer supplies the model folder. Opening this module must not launch
a window, load a model or start installation during tests.
"""

from pathlib import Path
from typing import Any

from text_extraction import Document
from text_processing import SummaryStyle


def select_source(file_path: str, url: str) -> str:
    """Validate the two input fields and return exactly one source.

    Use a file picker for local documents and an entry field for URLs. Show
    only verified file formats. Check: empty input or two filled fields show
    a helpful message; a file path containing spaces is accepted intact.
    """
    raise NotImplementedError


def process_request(source: str, style: SummaryStyle,
                    model_directory: Path, model_cache: dict) -> tuple[Document, str]:
    """Run extraction and inference in a background worker.

    Call text_extraction.extract_document first. On success lazily load
    (tokenizer, model) with text_processing.load_local_model and keep the pair
    in model_cache for the window's lifetime. Pass the Document, style and
    pair to summarize_document. Return the Document and generated notes.
    Check: a scanned PDF stops before loading the model, and a second valid
    request reuses the first model. Keep widget access on the UI thread.
    """
    raise NotImplementedError


def show_result(window: Any, document: Document, notes: str) -> None:
    """Display the title, source, extraction warnings and complete notes.

    Use a scrollable text area with selectable or copyable output. Keep
    warnings visible separately from generated claims. Check that users can
    reach and copy the final paragraph of a long result.
    """
    raise NotImplementedError


def main() -> None:
    """Build the window and connect input, progress, results and errors.

    Read the installer-managed model location (see the repository README).
    Keep style independent of file type. Disable duplicate submissions while
    a worker runs; deliver results/errors through a queue polled by after()
    on the main thread. Restore controls after success or failure.
    Check: after an invalid URL, the same window can process a valid PDF.
    When implemented, call main() under an if __name__ guard for the shortcut.
    """
    raise NotImplementedError
