"""Desktop interface launched by the installed application's shortcut.

A reader selects one file or enters one article URL, chooses a style and
receives Korean notes. Use tkinter/ttk or the team's chosen GUI toolkit.
The installer supplies the model folder. Opening this module must not launch
a window, load a model or start installation during tests.
"""

from pathlib import Path
import re
import os
import gc
from queue import Empty, Queue
from time import monotonic
from progress import Progress, emit
from desktop.theme import PAPER, INK, MUTED, WHITE, configure, enable_dpi_awareness
from threading import Thread
from typing import Any
from urllib.parse import urlsplit

from extractors.readers import Document, extract_document
from llm.summarizer import SummaryStyle, load_local_model, summarize_document
from llm.model_setup import default_model_directory, ensure_model_installed, is_model_installed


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
    emit(on_progress, "Opening source")
    document = extract_document(source, on_progress)
    try:
        if model_directory not in model_cache:
            emit(on_progress, "Loading local Kanana model")
            model_cache[model_directory] = load_local_model(model_directory)
        notes = summarize_document(document, style, *model_cache[model_directory], on_progress=on_progress)
        return document, notes
    except (RuntimeError, NotImplementedError) as error:
        message = str(error).lower()
        if (os.getenv("KANANA_DEVICE", "auto").strip().lower() != "auto" or
                not any(word in message for word in ("cuda", "cublas", "cudnn", "mps", "metal"))):
            raise
    # Leave the exception scope before disposing of GPU tensors and retrying.
    model_cache.pop(model_directory, None)
    gc.collect()
    emit(on_progress, "Retrying on CPU")
    model_cache[model_directory] = load_local_model(model_directory, preference="cpu")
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
    window.tag_add("title", "1.0", "1.end")
    window.tag_add("source", "2.0", "2.end")
    index = len(lines) - 1
    window.tag_add("section", f"{index}.0", f"{index}.end")
    window.configure(state="disabled")


def build_window(root):
    """Attach the desktop controls to a Tk window without starting its event loop."""
    import tkinter as tk
    from tkinter import filedialog, ttk
    from tkinter.scrolledtext import ScrolledText

    root.title("Kanana Document Notes")
    assets = Path(__file__).resolve().parent / "assets"
    if root.tk.call("tk", "windowingsystem") == "win32":
        icon = str(assets / "kanana-notes.ico")
        root.iconbitmap(default=icon)
        root.iconbitmap(icon)
    else:
        root.iconphoto(True, tk.PhotoImage(file=str(assets / "kanana-notes.png")))
    face, body = configure(root)
    header = tk.Frame(root, bg=INK, padx=24, pady=14)
    header.pack(fill="x")
    tk.Label(header, text="Kanana   /   Document Notes", bg=INK, fg=WHITE,
             font=(face, 17, "bold")).pack(side="left")
    device_label = tk.StringVar(value="Local inference")
    tk.Label(header, textvariable=device_label, bg=INK, fg="#b3e4ce",
             font=(face, 10)).pack(side="right")
    form = tk.Frame(root, bg=PAPER, padx=16, pady=16)
    form.pack(fill="both", expand=True)
    form.columnconfigure(1, weight=1)
    form.rowconfigure(0, weight=1)
    left = tk.Frame(form, bg=PAPER, padx=8, pady=8)
    left.grid(row=0, column=0, sticky="nsw", padx=(0, 14))
    file_path, url = tk.StringVar(), tk.StringVar()
    style, status = tk.StringVar(value="general"), tk.StringVar(value="Ready")
    def label(parent, text, size=10, bold=False, color=INK, bg=PAPER):
        return tk.Label(parent, text=text, bg=bg, fg=color, anchor="w",
                        font=(face, size, "bold" if bold else "normal"))

    label(left, "01   /   INPUT", 10, True, MUTED).pack(anchor="w")
    label(left, "Add a source", 19, True).pack(anchor="w", pady=(2, 14))
    def browse():
        chosen = filedialog.askopenfilename(filetypes=[
            ("Documents", "*.pdf *.docx *.hwpx *.txt *.md")])
        if chosen:
            file_path.set(chosen)
            url.set("")

    label(left, "Document file", 10, True).pack(anchor="w")
    file_entry = ttk.Entry(left, textvariable=file_path, width=27)
    file_entry.pack(fill="x", pady=(4, 4))
    ttk.Button(left, text="Browse files…", command=browse).pack(anchor="w")
    label(left, "Or paste an article URL", 10, True).pack(anchor="w", pady=(16, 4))
    url_entry = ttk.Entry(left, textvariable=url, width=27)
    url_entry.pack(fill="x")
    label(left, "Summary style", 10, True).pack(anchor="w", pady=(16, 4))
    ttk.Combobox(left, textvariable=style, values=("general", "news", "paper"),
                 state="readonly", width=22).pack(fill="x")
    actions = tk.Frame(left, bg=PAPER)
    actions.pack(fill="x", pady=(15, 0))
    progress_area = tk.Frame(left, bg=PAPER)
    progress_area.pack(fill="x", pady=(12, 0))
    tk.Label(progress_area, textvariable=status, wraplength=220, bg=PAPER, fg=MUTED,
             font=(face, 10), justify="left", anchor="w").pack(fill="x")
    right = tk.Frame(form, bg=WHITE, padx=18, pady=12, highlightthickness=1, highlightbackground="#d6dfd7")
    right.grid(row=0, column=1, sticky="nsew")
    label(right, "02   /   READING ROOM", 10, True, MUTED, WHITE).pack(anchor="w")
    toolbar = tk.Frame(right, bg=WHITE)
    toolbar.pack(fill="x", pady=(1, 8))
    label(toolbar, "Reading notes", 20, True, INK, WHITE).pack(side="left")
    def copy_notes():
        if last_notes:
            root.clipboard_clear()
            root.clipboard_append(last_notes)
            status.set("Summary copied")
    copy_button = ttk.Button(toolbar, text="Copy notes", state="disabled", command=copy_notes)
    copy_button.pack(side="right")
    tabs = ttk.Notebook(right, name="results")
    tabs.pack(fill="both", expand=True)
    notes_tab, source_tab = ttk.Frame(tabs), ttk.Frame(tabs)
    tabs.add(notes_tab, text="Summary")
    tabs.add(source_tab, text="Extracted source")
    def reading_view(parent):
        view = ScrolledText(parent, wrap="word", state="disabled", width=1, height=1,
                            bg=WHITE, fg=INK, relief="flat", highlightthickness=0,
                            padx=12, pady=12, spacing3=6, font=(body, 12), selectbackground="#bee4d6")
        view.pack(fill="both", expand=True)
        return view
    output, source_text = reading_view(notes_tab), reading_view(source_tab)
    output.tag_configure("title", font=(body, 15, "bold"), spacing3=3)
    output.tag_configure("source", foreground=MUTED, font=(body, 9))
    output.tag_configure("section", foreground=MUTED, font=(face, 10, "bold"))
    last_notes = ""
    def initial_message():
        output.configure(state="normal")
        output.insert("1.0", "Your summary will appear here.\n\nChoose a file or enter a public article URL, then select Summarize.")
        output.configure(state="disabled")
    initial_message()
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
    model_dir = default_model_directory()
    cache, results = {}, Queue()
    model_ready = is_model_installed(model_dir)
    start_time = None
    elapsed = tk.StringVar(value="")
    tk.Label(progress_area, textvariable=elapsed, bg=PAPER, fg=MUTED,
             anchor="w", font=(face, 9)).pack(fill="x")
    meter = ttk.Progressbar(progress_area, name="progressbar", maximum=100, length=140)
    meter_caption = tk.Label(progress_area, name="progresscaption", bg=PAPER, fg=INK, anchor="w",
                             wraplength=220, font=(face, 9, "bold"))
    spinning = False
    def show_progress(event):
        nonlocal spinning
        status.set(event.label)
        meter.pack(fill="x", pady=(4, 2))
        meter_caption.pack(fill="x")
        pct = event.percent
        if pct is None:
            if not spinning:
                meter.configure(mode="indeterminate", value=0)
                meter.start(50)
            spinning = True
            meter_caption.configure(text=event.detail or "Working…")
        else:
            if spinning:
                meter.stop()
            spinning = False
            meter.configure(mode="determinate", value=pct)
            meter_caption.configure(text=f"{pct}%  ·  {event.detail}" if event.detail else f"{pct}%")

    def clear_progress():
        nonlocal spinning
        meter.stop()
        spinning = False
        meter.configure(mode="determinate", value=0)
        meter.pack_forget()
        meter_caption.pack_forget()
    def device_worker():
        try:
            import torch
            from llm.summarizer import select_device, device_label as format_device
            device = select_device(torch)
            name = format_device(torch, device)
            results.put(("device", name))
        except Exception as error:
            results.put(("device", str(error)))
    Thread(target=device_worker, daemon=True).start()

    def model_setup_worker():
        try:
            ensure_model_installed(
                model_dir,
                on_progress=lambda event: results.put(("setup_progress", event)),
            )
            results.put(("setup_done", model_dir))
        except Exception as error:
            results.put(("setup_error", str(error) or type(error).__name__))

    def begin_model_setup():
        nonlocal model_ready
        model_ready = False
        submit.configure(state="disabled")
        retry_setup.pack_forget()
        show_progress(Progress("Preparing the Kanana model"))
        Thread(target=model_setup_worker, daemon=True).start()

    def worker(source, choice):
        try:
            result = process_request(source, choice, model_dir, cache,
                                     on_progress=lambda message: results.put(("progress", message)))
            import torch
            from llm.summarizer import device_label as format_device
            results.put(("active_device", format_device(torch, cache[model_dir][1].device)))
            results.put(("done", result))
        except Exception as error:
            results.put(("error", str(error) or type(error).__name__))

    def poll():
        nonlocal current_doc, model_ready, start_time, last_notes
        if start_time is not None:
            elapsed.set(f"{monotonic() - start_time:.0f} s elapsed")
        try:
            kind, value = results.get_nowait()
        except Empty:
            root.after(100, poll)
            return
        if kind in {"device", "active_device"}:
            if kind == "active_device" or device_label.get() == "Local inference":
                device_label.set(value)
            root.after(50, poll)
            return
        if kind in {"progress", "setup_progress"}:
            show_progress(value)
            root.after(1, poll)
            return
        if kind == "setup_done":
            model_ready = True
            show_progress(Progress("Ready", 1, 1, "Model ready"))
            retry_setup.configure(state="disabled")
            submit.configure(state="normal")
            status.set("Ready")
        elif kind == "setup_error":
            model_ready = False
            clear_progress()
            retry_setup.pack(fill="x", pady=4)
            retry_setup.configure(state="normal")
            submit.configure(state="disabled")
            status.set(value)
        elif kind == "error":
            clear_progress()
            status.set(value)
            if model_ready:
                submit.configure(state="normal")
        else:
            current_doc = value[0]
            last_notes = value[1]
            copy_button.configure(state="normal")
            show_result(output, *value)
            display_source()
            show_progress(Progress("Done", 1, 1, "Summary ready"))
            if model_ready:
                submit.configure(state="normal")
        if kind in {"done", "error"}:
            start_time = None
        root.after(100, poll)

    def start():
        nonlocal current_doc, source_rendered, start_time, last_notes
        try:
            source = select_source(file_path.get(), url.get())
        except ValueError as error:
            clear_progress()
            status.set(str(error))
            return
        submit.configure(state="disabled")
        start_time = monotonic()
        last_notes = ""
        copy_button.configure(state="disabled")
        current_doc, source_rendered = None, False
        for view in (output, source_text):
            view.configure(state="normal")
            view.delete("1.0", "end")
            view.configure(state="disabled")
        tabs.select(notes_tab)
        show_progress(Progress("Opening source"))
        Thread(target=worker, args=(source, style.get()), daemon=True).start()

    submit = ttk.Button(actions, text="Summarize", style="Primary.TButton", command=start)
    submit.pack(fill="x")
    retry_setup = ttk.Button(actions, text="Retry model setup", command=begin_model_setup)
    retry_setup.configure(state="disabled")

    if model_ready:
        status.set("Ready")
    else:
        submit.configure(state="disabled")
        root.after(50, begin_model_setup)
    root.after(100, poll)
    return file_entry, url_entry, style, submit, status, output, tabs, source_text


def main() -> None:
    """Launch the desktop interface."""
    import tkinter as tk

    enable_dpi_awareness()
    root = tk.Tk()
    build_window(root)
    root.mainloop()


if __name__ == "__main__":
    main()
