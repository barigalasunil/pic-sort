#!/usr/bin/env python3
"""PicSort - Rich console primitives and renderables (no data logic)."""

from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path

from rich import box
from rich.console import Console, Group
from rich.layout import Layout
from rich.panel import Panel
from rich.progress import BarColumn, Progress
from rich.table import Table
from rich.text import Text

from picsort import core

GREEN = core.GREEN
YELLOW = core.YELLOW
RED = core.RED
DIM = core.DIM
FALLBACK = core.FALLBACK

CONSOLE = Console()

_ACTIVITY_MAX = 8

LAYOUT_NAMES = {"date": "Date", "category": "Category, then date"}


def console_print(text="", style="", **kwargs):
    """Print a plain (non-live) line, optionally styled with a rich color."""
    if isinstance(text, Text):
        CONSOLE.print(text, **kwargs)
    elif style:
        CONSOLE.print(Text(str(text), style=style), **kwargs)
    else:
        CONSOLE.print(str(text), **kwargs)


def _render_text(renderable) -> str:
    """Render a rich renderable to plain text via a throwaway Console."""
    from rich.console import Console as _Console
    tmp = _Console(width=max(80, CONSOLE.width), force_terminal=False, record=True)
    tmp.print(renderable, end="")
    return tmp.export_text()


def _render_ansi(renderable, height: int = 34) -> Text:
    """Render to a colored Text (ANSI preserved) so a finished screen keeps its colors."""
    from rich.console import Console as _Console
    tmp = _Console(width=max(80, CONSOLE.width), height=height, force_terminal=True,
                   color_system=CONSOLE.color_system or "truecolor", record=True)
    tmp.print(renderable, end="")
    return Text.from_ansi(tmp.export_text(styles=True))


def _human_bytes(n: int) -> str:
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{int(n)} B"
        n /= 1024
    return str(n)


def _fmt_elapsed(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    if h:
        return f"{h}h {m:02d}m {s:02d}s"
    return f"{m:02d}m {s:02d}s"


def _drive_free(path: Path):
    """Return (free, total) bytes for the disk holding `path`, or None."""
    try:
        root = path if path.is_dir() else path.parent
        u = shutil.disk_usage(root)
        return u.free, u.total
    except OSError:
        return None


def _type_lookup(ext: str):
    info = core._TYPE_BY_EXT.get(ext.lower())
    if info:
        return info
    return None


def _activity_list(activity_lines: list, accent: str, max_lines: int | None = None) -> Group:
    limit = max_lines or _ACTIVITY_MAX
    lines = activity_lines[-limit:] if len(activity_lines) > limit else activity_lines
    return Group(*lines) if lines else Group(Text("Scanning ...", style="dim"))


def _current_file_line(file_path: Path, day_rel: str, status: str,
                       is_fallback: bool, color: str, mode_cfg) -> Text:
    name = file_path.name
    base = Text()
    if is_fallback:
        base.append(name, style=f"{FALLBACK}")
        base.append(f"  (fallback date)", style=FALLBACK)
    else:
        base.append(name, style=color)
    base.append(f"  ->  {day_rel}", style="dim")
    if status == "dup":
        base.append("  (dup)", style=YELLOW)
    return base


def _per_type_table(type_counts: dict, mode_cfg) -> Table:
    table = Table(show_header=False, box=box.SIMPLE, pad_edge=False, expand=True)
    table.add_column("type")
    table.add_column("count", justify="right")
    for kind, info in mode_cfg["types"].items():
        n = type_counts.get(kind, 0)
        tbl_label = Text(f" {info['label']}", style=info["color"])
        table.add_row(tbl_label, Text(str(n), style=info["color"]))
    return table


def _categories_table(cat_counts: dict, categories: dict) -> Table:
    """Compact two-column table of category -> count (category colors)."""
    table = Table.grid(padding=(0, 2), expand=True)
    for _ in range(2):
        table.add_column(ratio=1, no_wrap=True, overflow="ellipsis")
        table.add_column(justify="right", no_wrap=True)
    items = list(categories.items())
    half = (len(items) + 1) // 2
    left, right = items[:half], items[half:]
    for i in range(half):
        row = []
        for col in (left, right):
            if i < len(col):
                name, color = col[i]
                n = cat_counts.get(name, 0)
                dim = DIM if n == 0 else color
                row += [Text(f"# {name}", style=dim), Text(str(n), style=dim)]
            else:
                row += [Text(""), Text("")]
        table.add_row(*row)
    return table


def _stats_table(cfg, counts: dict, total_files: int, processed: int,
                 elapsed: float, drive_src, drive_dest, drives: bool = True) -> Table:
    grid = Table.grid(padding=(0, 2))
    grid.add_column(justify="left")
    grid.add_column(justify="right")

    pct = (processed / total_files) if total_files else 0.0
    grid.add_row(
        Text("Processed", style="bold"),
        Text(f"{processed} / {total_files}   ({pct*100:.1f}%)", style="bold"),
    )
    grid.add_row(Text("Copied", style=GREEN), Text(str(counts["copied"]), style=GREEN))
    grid.add_row(Text("Duplicates", style=YELLOW), Text(str(counts["duplicates"]), style=YELLOW))
    grid.add_row(Text("Fallback date", style=FALLBACK), Text(str(counts["fallback"]), style=FALLBACK))
    grid.add_row(Text("Errors", style=RED), Text(str(counts["errors"]), style=RED))
    grid.add_row(Text("Elapsed", style=DIM), Text(_fmt_elapsed(elapsed), style=DIM))

    if drives and drive_src:
        free_src = _human_bytes(drive_src[0])
        grid.add_row(Text("Source free", style="dim"), Text(free_src, style="dim"))
    if drives and drive_dest:
        free_dest = _human_bytes(drive_dest[0])
        grid.add_row(Text("Dest free", style="dim"), Text(free_dest, style="dim"))

    return grid


def _progress_renderable(processed: int, total: int, style: str) -> Progress:
    progress = Progress(
        BarColumn(bar_width=None, style=style),
        "[progress.percentage]{task.percentage:>3.0f}%",
        console=CONSOLE,
        expand=True,
    )
    task = progress.add_task("", total=total)
    progress.update(task, completed=processed)
    return progress


def _right_panel(cfg, counts, type_counts, activity_lines, total, processed,
                 start, drive_src, drive_dest, cat_counts=None, layout="date",
                 compact=False, dry_run=False) -> Panel:
    elapsed = time.time() - start
    if layout == "category":
        from picsort import categories as _cats
        middle = [Text("Categories:", style="bold"),
                  _categories_table(cat_counts or {}, _cats.categories_for_mode(cfg.get("key", "media")))]
    else:
        middle = [Text("Per type:", style="bold"), _per_type_table(type_counts, cfg)]
    body = Group(
        _stats_table(cfg, counts, total, processed, elapsed, drive_src, drive_dest,
                     drives=not compact),
        *middle,
        *([] if compact else [Text()]),
        _activity_list(activity_lines, cfg["accent"], 3 if compact else None),
        _progress_renderable(processed, total, cfg["accent"]),
    )
    return Panel(
        body,
        title=f"[{cfg['accent']}] {'DRY RUN - nothing is copied - ' if dry_run else ''}Session - {cfg['label']}",
        border_style=cfg["accent"],
        box=box.ROUNDED,
        expand=True,
    )


def _left_panel(cfg, body: Text) -> Panel:
    return Panel(
        body,
        title=f"[{cfg['accent']}] {cfg['label'].split('(')[0].strip()}",
        border_style=cfg["accent"],
        box=box.ROUNDED,
        expand=True,
    )


def _title_bar() -> Panel:
    """macOS-style window title bar: traffic-light dots + centered app name."""
    t = Text()
    _dot = "●"
    try:
        _dot.encode(sys.stdout.encoding or "utf-8")
    except (UnicodeEncodeError, LookupError):
        _dot = "o"
    for dot in ("#FF5F56", "#FFBD2E", "#27C93F"):
        t.append(f" {_dot}", style=dot)
    t.append("   ")
    t.append("picsort", style=core.THEME["header"])
    return Panel(t, box=box.ROUNDED, padding=(0, 1), expand=True,
                 border_style=core.THEME["header"])


def _build_layout(cfg, left: Panel, right: Panel) -> Layout:
    body = Layout(name="body")
    body.split_row(
        Layout(left, name="left", ratio=2),
        Layout(right, name="right", ratio=3),
    )
    layout = Layout(name="root")
    layout.split_column(
        Layout(_title_bar(), name="title", size=3),
        body,
    )
    return layout


def _legend(mode_cfg) -> Text:
    t = Text("Legend:  ")
    first = True
    for kind, info in mode_cfg["types"].items():
        if not first:
            t.append("   ")
        first = False
        t.append(f"# {info['label']}", style=info["color"])
    t.append("   ")
    t.append("# fallback", style=FALLBACK)
    t.append("   ")
    t.append("# error", style=RED)
    return t


def _legend_text(cfg, layout="date") -> Text:
    t = Text()
    if layout == "category":
        from picsort import categories as _cats
        for name, color in _cats.categories_for_mode(cfg.get("key", "media")).items():
            t.append(f"# {name}", style=color)
            t.append("\n")
    else:
        for kind, info in cfg["types"].items():
            t.append(f"# {info['label']}", style=info["color"])
            t.append("\n")
    t.append("# fallback", style=FALLBACK)
    t.append("\n")
    t.append("# error", style=RED)
    return t


def _summary_panel(cfg, panel: dict, type_counts: dict, elapsed,
                   layout="date", reports=None, dry_run=False) -> Panel:
    table = Table(show_header=False, box=box.SIMPLE, padding=(0, 2), expand=True)
    table.add_column("key")
    table.add_column("value", justify="right")

    rows = [
        ("Mode", f"{cfg['label']}"),
        ("Source folders scanned", str(panel["sources"])),
        ("Files scanned", str(panel["scanned"])),
        ("Would copy" if dry_run else "Files copied", str(panel["copied"])),
        ("Skipped (duplicates)", str(panel["duplicates"])),
        ("Fallback date used", str(panel["fallback"])),
        ("Errors", str(panel["errors"])),
        ("Elapsed", _fmt_elapsed(elapsed)),
    ]
    rows.insert(1, ("Organized by", LAYOUT_NAMES.get(layout, layout)))
    if reports:
        rows.append(("Reports", f"{Path(reports[0]).parent.name}/  ({len(reports)} CSV)"))
    for label, value in rows:
        color = RED if label.startswith("Errors") else (GREEN if label == "Mode" else DIM)
        table.add_row(
            Text(label, style="bold" if label == "Mode" else None),
            Text(str(value), style=color),
        )

    return Panel(table, title=f"[{GREEN}] {'DRY RUN ' if dry_run else ''}Summary - {cfg['label']}",
                 border_style=GREEN, box=box.ROUNDED, expand=True)


def print_summary(panel, cfg, type_counts, elapsed, layout="date",
                  cat_counts=None, reports=None, dry_run=False) -> None:
    CONSOLE.print()
    CONSOLE.print(_summary_panel(cfg, panel, type_counts, elapsed, layout=layout,
                                 reports=reports, dry_run=dry_run))

    line = Text()
    if layout == "category" and cat_counts:
        from picsort import categories as _cats
        colors = _cats.categories_for_mode(cfg.get("key", "media"))
        items = [(n, c) for n, c in cat_counts.items() if c]
        for i, (name, n) in enumerate(items):
            if i:
                line.append("    ")
            line.append(f"{name}: {n}", style=colors.get(name, DIM))
    else:
        for i, (kind, info) in enumerate(cfg["types"].items()):
            if i:
                line.append("    ")
            line.append(f"{info['label']}: {type_counts.get(kind, 0)}", style=info["color"])
    CONSOLE.print(line)
    if reports:
        CONSOLE.print(Text(f"Reports saved in {Path(reports[0]).parent}", style=DIM))
    CONSOLE.print()


def _center_block(text: str) -> str:
    """Horizontally center each line of a multi-line string for the console."""
    width = CONSOLE.width
    lines = text.rstrip("\n").split("\n")
    return "\n".join(
        "".ljust(max(0, (width - len(l)) // 2)) + l for l in lines
    )


# ---------------------------------------------------------------------------
# Guided-flow panels (reused by the CLI and by the README screenshots)
# ---------------------------------------------------------------------------

def _step_header(n: int, total: int, title: str) -> Text:
    t = Text()
    t.append(f"  Step {n}/{total}", style=f"bold {core.THEME['header']}")
    t.append("  ·  ", style=DIM)
    t.append(title, style="bold")
    return t


def _menu_panel(title: str, options: list, width=None) -> Panel:
    """options: [(label, description, example|None)] -> numbered menu panel."""
    body = Text()
    for i, (label, desc, example) in enumerate(options, 1):
        body.append(f"[{i}] ", style=f"bold {GREEN}")
        body.append(f"{label}\n", style="bold")
        body.append(f"     {desc}\n", style=DIM)
        if example:
            body.append(f"     {example}\n", style=core.THEME["teal"])
        if i != len(options):
            body.append("\n")
    return Panel(body, title=f"[{core.THEME['header']}] {title}", title_align="left",
                 border_style=core.THEME["header"], box=box.ROUNDED, padding=(1, 2),
                 width=width or max(40, min(72, CONSOLE.width - 4)))


def _plan_panel(cfg, layout: str, sources, dest, kind_counts: dict, total: int,
                width=None, dry_run=False) -> Panel:
    grid = Table.grid(padding=(0, 2))
    grid.add_column(style=DIM)
    grid.add_column()
    grid.add_row("Mode", Text(cfg["label"], style="bold"))
    grid.add_row("Organize by", Text(LAYOUT_NAMES.get(layout, layout), style=GREEN))
    pattern = ("<dest>/<Category>/YYYY/Month/DD/" if layout == "category"
               else "<dest>/YYYY/Month/DD/")
    grid.add_row("Folders", Text(pattern, style=core.THEME["teal"]))
    for i, sp in enumerate(sources):
        grid.add_row("Sources" if i == 0 else "", Text(str(sp)))
    grid.add_row("Destination", Text(str(dest)))
    grid.add_row("Found", Text(f"{total} file(s)", style="bold"))
    for kind, n in kind_counts.items():
        info = cfg["types"].get(kind)
        if info and n:
            grid.add_row("", Text(f"{info['label']}: {n}", style=info["color"]))
    grid.add_row("Reports", Text("kept with the run (sorted-*.csv, duplicates-*.csv)" if dry_run
                                 else f"<dest>/{core.REPORT_DIR_NAME}/sorted-*.csv, duplicates-*.csv", style=DIM))
    grid.add_row("Originals", Text("never moved or changed - copy only", style=DIM))
    if dry_run:
        grid.add_row("DRY RUN", Text("preview only - nothing will be copied", style=YELLOW))
    return Panel(grid, title=f"[{GREEN}] PLAN", title_align="left", border_style=GREEN,
                 box=box.ROUNDED, padding=(1, 2),
                 width=width or max(40, min(88, CONSOLE.width - 4)))
