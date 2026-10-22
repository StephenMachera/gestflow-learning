# ==========================================
# GESTFLOW INSTALLER ENGINE — logger.py
# ==========================================
# Single responsibility:
#   → Provide one place to emit progress events
#   → CLI prints them as text
#   → GUI subscribes and updates a progress bar
# ==========================================

from enum import Enum
from dataclasses import dataclass
from typing import Callable, Optional


class Level(Enum):
    INFO = "info"
    OK   = "ok"
    WARN = "warn"
    FAIL = "fail"
    STEP = "step"


@dataclass
class Event:
    level: Level
    message: str
    step: Optional[int] = None
    total_steps: Optional[int] = None


class InstallerLogger:
    """
    Every engine function reports through this.
    A listener can be attached — CLI attaches a print listener,
    GUI attaches a listener that updates a progress bar/label.
    If no listener is attached, events are silently collected
    (useful for tests or headless runs).
    """

    def __init__(self):
        self._listener: Optional[Callable[[Event], None]] = None
        self.history: list[Event] = []

    def attach(self, listener: Callable[[Event], None]):
        self._listener = listener

    def _emit(self, event: Event):
        self.history.append(event)
        if self._listener:
            self._listener(event)

    def info(self, msg): self._emit(Event(Level.INFO, msg))
    def ok(self, msg):   self._emit(Event(Level.OK, msg))
    def warn(self, msg): self._emit(Event(Level.WARN, msg))
    def fail(self, msg): self._emit(Event(Level.FAIL, msg))

    def step(self, number, total, title):
        self._emit(Event(Level.STEP, title, step=number, total_steps=total))


def cli_listener(event: Event):
    """Default CLI renderer — plain terminal output."""
    icons = {
        Level.INFO: "  ℹ️ ",
        Level.OK:   "  ✅",
        Level.WARN: "  ⚠️ ",
        Level.FAIL: "  ❌",
    }
    if event.level == Level.STEP:
        print(f"\n{'─' * 55}")
        print(f"  Step {event.step}/{event.total_steps} — {event.message}")
        print(f"{'─' * 55}")
    else:
        print(f"{icons[event.level]} {event.message}")