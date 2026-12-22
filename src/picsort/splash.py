#!/usr/bin/env python3
"""PicSort - animated logo loader for the terminal.

The mark is the same Year -> Month -> Day tree as the project logo:

    ●━━━━━━━━━━━━━━━━━━  Year
    ┗━●━━━━━━━━━━━━━━━━  Month
      ┗━●━━━━━━━━━━━━━━  Day

A bright segment sweeps each bar while the nodes pulse in turn, with a spinner
and a status message underneath.

Use `Loader` as a context manager around any slow step::

    with splash.Loader("Scanning source folders"):
        files = list(core.scan_sources(...))

It never gets in the way:
  * output that is not a terminal (pipes, CI, redirects)  -> no animation
  * PICSORT_NO_ANIM=1 in the environment                   -> no animation
  * consoles that cannot encode box-drawing characters     -> ASCII variant
  * work that finishes within `delay` seconds              -> nothing is shown
"""

import os
import time
from typing import Optional

from rich.console import Console, Group
from rich.live import Live
from rich.text import Text

from picsort import core

FPS = 12
WIDTH = 28          # bar width, including the node/connector prefix
_LABELS = ("Year", "Month", "Day")
_COLORS = (core.THEME["header"], core.THEME["teal"], core.THEME["success"])
_DIM = core.THEME["dim"]
_BG = "#1e2127"      # what unlit bars fade toward (matches the logo card)
# brightness of the 5 cells in the sweeping highlight, tail -> head
_SWEEP = (0.45, 0.65, 0.85, 1.0, 1.0)
_UNLIT = 0.28


def _mix(fg: str, bg: str, t: float) -> str:
    """Blend fg over bg by t (0..1) and return a #rrggbb string.

    Explicit colours instead of the terminal's `dim` attribute, which some
    terminals ignore - this way every terminal shows the same animation.
    """
    f = [int(fg[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(bg[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(b[k] + (f[k] - b[k]) * t):02x}" for k in range(3))

_UNICODE = {
    "node_on": "\u25cf",   # ●
    "node_off": "\u25cb",  # ○
    "bar": "\u2501",       # ━
    "elbow": "\u2517",     # ┗
    "spinner": "\u280b\u2819\u2839\u2838\u283c\u2834\u2826\u2827\u2807\u280f",
}
_ASCII = {
    "node_on": "O",
    "node_off": "o",
    "bar": "=",
    "elbow": "`",
    "spinner": "|/-\\",
}


def _unicode_ok(console: Console) -> bool:
    enc = (getattr(console, "encoding", None) or "utf-8")
    try:
        "".join(_UNICODE.values()).encode(enc)
        return True
    except (UnicodeEncodeError, LookupError):
        return False


def render_frame(tick: int, message: str = "", unicode_ok: bool = True) -> Group:
    """Return one animation frame. Pure function of (tick, message): easy to test."""
    g = _UNICODE if unicode_ok else _ASCII
    lit = (tick // 4) % 4            # which node is pulsing; 3 = rest beat
    rows = []
    for i in range(3):
        color = _COLORS[i]
        line = Text("  ")
        # connector from the parent node (col 2*(i-1)) down to this row
        if i:
            line.append("  " * (i - 1))
            line.append(g["elbow"] + g["bar"], style=_DIM)
        node = g["node_on"] if lit == i else g["node_off"]
        line.append(node, style=f"bold {color}" if lit == i else color)
        line.append(" ")

        bar_len = WIDTH - 2 * i - 2
        # sweeping highlight: 5 cells wide, each row a little behind the last
        head = (tick * 2 - i * 5) % (bar_len + 8) - 4
        for x in range(bar_len):
            d = x - head
            if 0 <= d < 5:
                style = _mix(color, _BG, _SWEEP[d])
                if d >= 3:
                    style = "bold " + style
            else:
                style = _mix(color, _BG, _UNLIT)
            line.append(g["bar"], style=style)
        line.append("  " + _LABELS[i], style=_DIM)
        rows.append(line)

    spin = g["spinner"][tick % len(g["spinner"])]
    status = Text("  ")
    status.append(spin + " ", style=core.THEME["header"])
    status.append(message, style="bold")
    return Group(Text(""), *rows, Text(""), status, Text(""))


class Loader:
    """Context manager showing the animated mark while a slow step runs."""

    def __init__(self, message: str, *, delay: float = 0.35,
                 console: Optional[Console] = None, enabled: Optional[bool] = None):
        if console is None:
            from picsort import ui
            console = ui.CONSOLE
        self.console = console
        self.message = message
        self.delay = delay
        if enabled is None:
            enabled = (console.is_terminal
                       and not console.is_dumb_terminal
                       and not os.environ.get("PICSORT_NO_ANIM"))
        self.enabled = bool(enabled)
        self._unicode = _unicode_ok(console)
        self._t0 = 0.0
        self._live: Optional[Live] = None

    # rich calls this on every refresh of the Live display
    def __rich__(self):
        elapsed = time.monotonic() - self._t0
        if elapsed < self.delay:
            return Text("")          # quick jobs never flash the animation
        return render_frame(int(elapsed * FPS), self.message, self._unicode)

    def update(self, message: str) -> None:
        self.message = message

    def __enter__(self) -> "Loader":
        self._t0 = time.monotonic()
        if self.enabled:
            self._live = Live(self, console=self.console, refresh_per_second=FPS,
                              transient=True)
            self._live.start()
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        if self._live is not None:
            self._live.stop()
            self._live = None
        return False
