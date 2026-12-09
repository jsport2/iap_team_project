"""Measured progress for one named phase. A missing total means it is unknown."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Progress:
    label: str
    done: int = 0
    total: int | None = None
    detail: str = ""

    @property
    def percent(self):
        if not self.total or self.total < 0:
            return None
        return max(0, min(100, 100 * self.done // self.total))


def emit(callback, label, done=0, total=None, detail=""):
    if callback:
        callback(Progress(label, done, total, detail))
