"""Scaling and typography for the reader workspace."""
import sys
import tkinter as tk
from tkinter import font, ttk

PAPER = "#f6f6f0"
INK = "#152c2b"
MUTED = "#476560"
ACCENT = "#006556"
WHITE = "#ffffff"


def enable_dpi_awareness():
    if sys.platform == "win32":
        import ctypes
        try:
            ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except (AttributeError, OSError):
            ctypes.windll.user32.SetProcessDPIAware()


def configure(root):
    families = set(font.families(root))
    face = next((f for f in ("Segoe UI", "Helvetica Neue", "Noto Sans", "DejaVu Sans") if f in families),
                font.nametofont("TkDefaultFont").actual("family"))
    body = next((f for f in ("Malgun Gothic", "Apple SD Gothic Neo", "Noto Sans CJK KR") if f in families), face)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=(face, 10), background=PAPER, foreground=INK)
    style.configure("TEntry", fieldbackground=WHITE, padding=(7, 6), bordercolor="#a9bab5")
    style.configure("TCombobox", padding=(7, 5), arrowsize=13)
    style.map("TCombobox", fieldbackground=[("readonly", WHITE)])
    style.configure("TButton", padding=(12, 7), background="#e1eae5", borderwidth=0)
    style.map("TButton", background=[("active", "#c9ddd4")])
    style.configure("Primary.TButton", font=(face, 11, "bold"), background=ACCENT, foreground=WHITE,
                    padding=(16, 10))
    style.map("Primary.TButton", background=[("disabled", "#b8c8c2"), ("active", "#004e43")],
              foreground=[("disabled", "#344f49")])
    style.configure("TNotebook", background=WHITE, borderwidth=0)
    style.configure("TNotebook.Tab", padding=(15, 8), background="#e4ece7", foreground=MUTED)
    style.map("TNotebook.Tab", background=[("selected", WHITE)], foreground=[("selected", INK)])
    style.configure("TProgressbar", troughcolor="#dbe5df", background=ACCENT, borderwidth=0)
    scale = root.winfo_fpixels("1i") / 96
    width, height = root.winfo_screenwidth(), root.winfo_screenheight()
    root.geometry(f"{min(int(1060*scale),int(width*.94))}x{min(int(700*scale),int(height*.88))}")
    root.minsize(min(int(760*scale),int(width*.88)), min(int(565*scale),int(height*.8)))
    root.configure(bg=PAPER)
    return face, body
