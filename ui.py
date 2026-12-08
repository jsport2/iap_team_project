"""Desktop interface launched by the installed application's shortcut.

A reader selects one file or enters one article URL, chooses a style and
receives Korean notes. Use tkinter/ttk or the team's chosen GUI toolkit.
The installer supplies the model folder. Opening this module must not launch
a window, load a model or start installation during tests.
"""

from pathlib import Path
import os
from queue import Empty, Queue
from threading import Thread
from typing import Any
from urllib.parse import urlsplit

from text_extraction import Document, extract_document
from text_processing import SummaryStyle, load_local_model, summarize_document


def select_source(file_path: str, url: str) -> str:
    """Validate the two input fields and return exactly one source.

    Use a file picker for local documents and an entry field for URLs. Show
    only verified file formats. Check: empty input or two filled fields show
    a helpful message; a file path containing spaces is accepted intact.
    """
    file_path, url = file_path.strip(), url.strip()
    if bool(file_path) == bool(url):
        raise ValueError("Choose one file or enter one article URL.")
    if url:
        address = urlsplit(url)
        if address.scheme.lower() not in {"http", "https"} or not address.hostname:
            raise ValueError("Enter a full HTTP or HTTPS article URL.")
    return url or file_path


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
    document = extract_document(source)
    if model_directory not in model_cache:
        model_cache[model_directory] = load_local_model(model_directory)
    notes = summarize_document(document, style, *model_cache[model_directory])
    return document, notes


def show_result(window: Any, document: Document, notes: str) -> None:
    """Display the title, source, extraction warnings and complete notes.

    Use a scrollable text area with selectable or copyable output. Keep
    warnings visible separately from generated claims. Check that users can
    reach and copy the final paragraph of a long result.
    """
    lines = [document.title, document.source]
    if document.warnings:
        lines.extend(["", "Extraction warnings", *document.warnings])
    lines.extend(["", "Summary", notes])
    window.configure(state="normal")
    window.delete("1.0", "end")
    window.insert("1.0", "\n".join(lines))
    window.configure(state="disabled")


def main() -> None:
    """Build the window and connect input, progress, results and errors.

    Read the installer-managed model location (see the repository README).
    Keep style independent of file type. Disable duplicate submissions while
    a worker runs; deliver results/errors through a queue polled by after()
    on the main thread. Restore controls after success or failure.
    Check: after an invalid URL, the same window can process a valid PDF.
    When implemented, call main() under an if __name__ guard for the shortcut.
    """
    import tkinter as tk
    from tkinter import filedialog, ttk
    from tkinter.scrolledtext import ScrolledText

    root = tk.Tk()
    root.title("Kanana Document Notes")
    root.geometry("720x540")
    form = ttk.Frame(root, padding=12)
    form.pack(fill="both", expand=True)
    form.columnconfigure(1, weight=1)
    form.rowconfigure(5, weight=1)
    file_path, url = tk.StringVar(), tk.StringVar()
    style, status = tk.StringVar(value="general"), tk.StringVar(value="Ready")

    def browse():
        chosen = filedialog.askopenfilename(filetypes=[
            ("Documents", "*.pdf *.docx *.hwpx *.txt *.md")])
        if chosen:
            file_path.set(chosen)
            url.set("")

    ttk.Label(form, text="File").grid(row=0, column=0, sticky="w")
    ttk.Entry(form, textvariable=file_path).grid(row=0, column=1, sticky="ew")
    ttk.Button(form, text="Browse", command=browse).grid(row=0, column=2)
    ttk.Label(form, text="Article URL").grid(row=1, column=0, sticky="w")
    ttk.Entry(form, textvariable=url).grid(row=1, column=1, sticky="ew")
    ttk.Label(form, text="Style").grid(row=2, column=0, sticky="w")
    ttk.Combobox(form, textvariable=style, values=("general", "news", "paper"),
                 state="readonly").grid(row=2, column=1, sticky="w")
    output = ScrolledText(form, wrap="word", state="disabled")
    output.grid(row=5, column=0, columnspan=3, sticky="nsew", pady=6)
    ttk.Label(form, textvariable=status, wraplength=620).grid(row=4, column=0, columnspan=3, sticky="w")

    folder = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
    model_dir = Path(os.environ.get("KANANA_MODEL_DIR") or folder / "KananaNotes" / "model")
    cache, results = {}, Queue()

    def worker(source, choice):
        try:
            results.put((process_request(source, choice, model_dir, cache), None))
        except Exception as error:
            results.put((None, str(error) or type(error).__name__))

    def poll():
        try:
            result, error = results.get_nowait()
        except Empty:
            root.after(100, poll)
            return
        if error:
            status.set(error)
        else:
            show_result(output, *result)
            status.set("Done")
        submit.configure(state="normal")

    def start():
        try:
            source = select_source(file_path.get(), url.get())
        except ValueError as error:
            status.set(str(error))
            return
        submit.configure(state="disabled")
        status.set("Reading source and preparing notes...")
        Thread(target=worker, args=(source, style.get()), daemon=True).start()
        root.after(100, poll)

    submit = ttk.Button(form, text="Summarize", command=start)
    submit.grid(row=3, column=1, sticky="w", pady=5)
    root.mainloop()


if __name__ == "__main__":
    main()
