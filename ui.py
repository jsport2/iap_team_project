"""Desktop interface launched by the installed application's shortcut.

A reader selects one file or enters one article URL, chooses a style and
receives Korean notes. Use tkinter/ttk or the team's chosen GUI toolkit.
The installer supplies the model folder. Opening this module must not launch
a window, load a model or start installation during tests.
"""

from pathlib import Path
import re
from queue import Empty, Queue
from threading import Thread
from typing import Any
from urllib.parse import urlsplit

from text_extraction import Document, extract_document
from text_processing import SummaryStyle, load_local_model, summarize_document
from model_setup import default_model_directory, ensure_model_installed, is_model_installed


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
                    model_directory: Path, model_cache: dict, on_progress=None) -> tuple[Document, str]:
    """Run extraction and inference in a background worker.

    Call text_extraction.extract_document first. On success lazily load
    (tokenizer, model) with text_processing.load_local_model and keep the pair
    in model_cache for the window's lifetime. Pass the Document, style and
    pair to summarize_document. Return the Document and generated notes.
    Check: a scanned PDF stops before loading the model, and a second valid
    request reuses the first model. Keep widget access on the UI thread.
    """
    if on_progress:
        on_progress("Reading source...")
    document = extract_document(source)
    if model_directory not in model_cache:
        if on_progress:
            on_progress("Loading local Kanana model...")
        model_cache[model_directory] = load_local_model(model_directory)
    notes = summarize_document(document, style, *model_cache[model_directory], on_progress=on_progress)
    return document, notes


def show_result(window: Any, document: Document, notes: str) -> None:
    """Display the title, source, extraction warnings and complete notes.

    Use a scrollable text area with selectable or copyable output. Keep
    warnings visible separately from generated claims. Check that users can
    reach and copy the final paragraph of a long result.
    """
    lines = [document.title, document.source]
    if not re.search(r"[가-힣]", notes):
        lines.extend(["", "Output language",
                      "Korean was requested, but no Korean syllables were detected. Review the notes."])
    if document.warnings:
        lines.extend(["", "Extraction warnings", *document.warnings])
    lines.extend(["", "Summary", notes])
    window.configure(state="normal")
    window.delete("1.0", "end")
    window.insert("1.0", "\n".join(lines))
    window.configure(state="disabled")


def build_window(root):
    """Attach the desktop controls to a Tk window without starting its event loop."""
    import tkinter as tk
    from tkinter import filedialog, ttk
    from tkinter.scrolledtext import ScrolledText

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
    file_entry = ttk.Entry(form, textvariable=file_path)
    file_entry.grid(row=0, column=1, sticky="ew")
    ttk.Button(form, text="Browse", command=browse).grid(row=0, column=2)
    ttk.Label(form, text="Article URL").grid(row=1, column=0, sticky="w")
    url_entry = ttk.Entry(form, textvariable=url)
    url_entry.grid(row=1, column=1, sticky="ew")
    ttk.Label(form, text="Style").grid(row=2, column=0, sticky="w")
    ttk.Combobox(form, textvariable=style, values=("general", "news", "paper"),
                 state="readonly").grid(row=2, column=1, sticky="w")
    tabs = ttk.Notebook(form, name="results")
    tabs.grid(row=5, column=0, columnspan=3, sticky="nsew", pady=6)
    notes_tab, source_tab = ttk.Frame(tabs), ttk.Frame(tabs)
    tabs.add(notes_tab, text="Notes")
    tabs.add(source_tab, text="Extracted source")
    output = ScrolledText(notes_tab, wrap="word", state="disabled")
    output.pack(fill="both", expand=True)
    source_text = ScrolledText(source_tab, wrap="word", state="disabled")
    source_text.pack(fill="both", expand=True)
    current_doc = None
    source_rendered = False

    def display_source(event=None):
        nonlocal source_rendered
        if current_doc is None or source_rendered or tabs.select() != str(source_tab):
            return
        source_text.configure(state="normal")
        source_text.insert("1.0", "\n\n".join(f"[{b.location}] {b.text}" for b in current_doc.blocks))
        source_text.configure(state="disabled")
        source_rendered = True

    tabs.bind("<<NotebookTabChanged>>", display_source)
    ttk.Label(form, textvariable=status, wraplength=620).grid(row=4, column=0, columnspan=3, sticky="w")

    model_dir = default_model_directory()
    cache, results = {}, Queue()
    model_ready = is_model_installed(model_dir)

    setup_progress = ttk.Progressbar(form, mode="indeterminate")
    setup_progress.grid(row=6, column=0, columnspan=3, sticky="ew", pady=(4, 0))
    setup_progress.grid_remove()

    def model_setup_worker():
        try:
            ensure_model_installed(
                model_dir,
                on_status=lambda message: results.put(("setup_progress", message)),
            )
            results.put(("setup_done", model_dir))
        except Exception as error:
            results.put(("setup_error", str(error) or type(error).__name__))

    def begin_model_setup():
        nonlocal model_ready
        model_ready = False
        submit.configure(state="disabled")
        retry_setup.configure(state="disabled")
        setup_progress.grid()
        setup_progress.start(12)
        status.set("Preparing the Kanana model...")
        Thread(target=model_setup_worker, daemon=True).start()

    def worker(source, choice):
        try:
            result = process_request(source, choice, model_dir, cache,
                                     on_progress=lambda message: results.put(("progress", message)))
            results.put(("done", result))
        except Exception as error:
            results.put(("error", str(error) or type(error).__name__))

    def poll():
        nonlocal current_doc, model_ready
        try:
            kind, value = results.get_nowait()
        except Empty:
            root.after(100, poll)
            return
        if kind in {"progress", "setup_progress"}:
            status.set(value)
            root.after(50, poll)
            return
        if kind == "setup_done":
            model_ready = True
            setup_progress.stop()
            setup_progress.grid_remove()
            retry_setup.configure(state="disabled")
            submit.configure(state="normal")
            status.set("Ready")
        elif kind == "setup_error":
            model_ready = False
            setup_progress.stop()
            setup_progress.grid_remove()
            retry_setup.configure(state="normal")
            submit.configure(state="disabled")
            status.set(value)
        elif kind == "error":
            status.set(value)
            if model_ready:
                submit.configure(state="normal")
        else:
            current_doc = value[0]
            show_result(output, *value)
            display_source()
            status.set("Done")
            if model_ready:
                submit.configure(state="normal")
        root.after(100, poll)

    def start():
        nonlocal current_doc, source_rendered
        try:
            source = select_source(file_path.get(), url.get())
        except ValueError as error:
            status.set(str(error))
            return
        submit.configure(state="disabled")
        current_doc, source_rendered = None, False
        for view in (output, source_text):
            view.configure(state="normal")
            view.delete("1.0", "end")
            view.configure(state="disabled")
        tabs.select(notes_tab)
        status.set("Reading source and preparing notes...")
        Thread(target=worker, args=(source, style.get()), daemon=True).start()
        root.after(100, poll)

    submit = ttk.Button(form, text="Summarize", command=start)
    submit.grid(row=3, column=1, sticky="w", pady=5)
    retry_setup = ttk.Button(form, text="Retry model setup", command=begin_model_setup)
    retry_setup.grid(row=3, column=2, sticky="e", pady=5)
    retry_setup.configure(state="disabled")

    if model_ready:
        status.set("Ready")
    else:
        root.after(50, begin_model_setup)
    root.after(100, poll)
    return file_entry, url_entry, style, submit, status, output


def main() -> None:
    """Launch the desktop interface."""
    import tkinter as tk

    root = tk.Tk()
    build_window(root)
    root.mainloop()


if __name__ == "__main__":
    main()
