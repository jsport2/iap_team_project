"""Exercise an installed binary without triggering downloads or showing dialogs."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import traceback


def run(report_file):
    report = {"ok": False, "frozen": bool(getattr(sys, "frozen", False))}
    root = None
    try:
        import tkinter as tk
        from .window import build_window, process_request
        from llm.model_setup import is_model_installed
        model_dir = Path(os.environ["KANANA_MODEL_DIR"])
        if not is_model_installed(model_dir):
            raise ValueError("Install check requires a prepared local model.")
        root = tk.Tk()
        root.withdraw()
        build_window(root)
        root.update_idletasks()
        with TemporaryDirectory() as temporary:
            source = Path(temporary) / "notice.txt"
            source.write_text("Only the second-floor reading room closes at 10 p.m.", encoding="utf-8")
            cache = {}
            events = []
            doc, notes = process_request(str(source), "news", model_dir, cache, events.append)
            if not any(e.done > 0 and "max output tokens" in e.detail for e in events):
                raise RuntimeError("No generation progress reported by the installed model")
            if events[-1].percent != 100:
                raise RuntimeError("Generation did not report completion")
            import torch
            model_device = cache[model_dir][1].device
            report.update(device=model_device.type, cuda_build=torch.version.cuda,
                          gpu_name=torch.cuda.get_device_name(model_device) if model_device.type == "cuda" else None)
        if not notes.strip() or not doc.blocks:
            raise RuntimeError("Installed inference returned no text.")
        report.update(ok=True, title=root.title(), summary=notes)
    except Exception:
        report["error"] = traceback.format_exc()
    finally:
        if root is not None:
            root.destroy()
        Path(report_file).write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
    return 0 if report["ok"] else 1
