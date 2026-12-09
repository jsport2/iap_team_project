"""Launch Kanana Document Notes."""
import os
import sys


def main():
    # pythonw and the windowed installer have no stdout/stderr handles.
    windowed = sys.stderr is None
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if windowed:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "--verify-install":
            from desktop.install_check import run
            return run(sys.argv[2])
        from desktop.window import main as show_window
        show_window()
    except Exception as error:
        if windowed and sys.platform == "win32":
            from ctypes import windll
            windll.user32.MessageBoxW(None, f"Could not start Kanana Document Notes.\n\n{error}",
                                      "Kanana Document Notes", 0x10)
        raise

if __name__ == "__main__":
    sys.exit(main())
