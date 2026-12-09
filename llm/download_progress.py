"""Byte counts for the selected files of the pinned Hugging Face snapshot."""
from pathlib import Path
from threading import Event, Thread
from contextlib import contextmanager

from progress import emit

# File size and Hub ETag at revision 7df4bc35ccd610e451809d7106e1c3cf82bfd44c.
FILES = {
    "LICENSE": (10494, "d0af96c393902902e151301a3d21ea81abf893af"),
    "README.md": (6067, "ed85a4b0f2af75ba43e8e30936331e9cbdb86e6d"),
    "config.json": (715, "784738a114cde6fe7c6e34393dd7c54190c89aae"),
    "generation_config.json": (147, "df820b27bc03d05e74d287b475909d6e71831cfc"),
    "model.safetensors": (4633683424, "9a9d12e01656388e49114191ab235b8bec3b2214264341732798c698f0dd039f"),
    "special_tokens_map.json": (444, "278b7f0f84be865c4687700ee7b3c63d89a51e18"),
    "tokenizer.json": (17210524, "31d17e500c82ff116fc14d4dd0106a08e49bd3512d8a81473047121ef8ea09f9"),
    "tokenizer_config.json": (66215, "36c19e04d1d497adb217b6481528bdae7cc61151"),
}
TOTAL = sum(size for size, _ in FILES.values())


def downloaded_bytes(root: Path, files=FILES):
    # huggingface_hub 0.30 writes <name hash>.<etag>.incomplete before rename.
    def size(p):
        try:
            return p.stat().st_size
        except FileNotFoundError:
            return 0
    partial = {p.name.split(".")[-2]: size(p)
               for p in (root / ".cache/huggingface/download").glob("*.*.incomplete")}
    return sum(min(expected, max(size(root / name), partial.get(tag, 0)))
               for name, (expected, tag) in files.items())


@contextmanager
def observe_download(root, callback):
    if callback is None:
        yield
        return
    stop = Event()
    def sample():
        amount = downloaded_bytes(root)
        emit(callback, "Downloading Kanana", min(amount, TOTAL - 1), TOTAL,
             f"{amount / 1e9:.2f} / {TOTAL / 1e9:.2f} GB")
    def monitor():
        while not stop.wait(0.25):
            sample()
    sample()
    thread = Thread(target=monitor, daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join()
