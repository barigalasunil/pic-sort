#!/usr/bin/env python3
"""PicSort - CLI entry point, prompts, and interactive flow."""

from __future__ import annotations

import datetime
import shutil
import sys
import time
from pathlib import Path

from rich import box
from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.text import Text

from picsort import __version__, categories, core, splash, ui
from picsort import update_check

GREEN = core.GREEN
YELLOW = core.YELLOW
RED = core.RED

DIM = core.DIM

CONSOLE = ui.CONSOLE

PICSORT_BANNER_RAW = """\
\x1b[0;37m█▀▀▀▀▀▄  █▀▀▀▀▀█  ▄▀▀▀▀▀█         ▄▀▀▀▀▀█  ▄▀▀▀▀▄  █▀▀▀▀▀▄  █▀▀▀▀▀▀▀█\x1b[0m
\x1b[0;37m▓ █▀▀▄ █ ▀▀█ █▀▀ ▓ ▄▀▀█ █         ▓ █▀▀▀▀ ▓ ▄▀▀▄ █ ▓ █▀▀▄ █ ▀▀▀█ █▀▀▀\x1b[0m
\x1b[0;94m▒\x1b[0;37m \x1b[0;94m█▄▄▀\x1b[0;37m \x1b[0;94m█\x1b[0;37m   \x1b[0;94m▓\x1b[0;37m \x1b[0;94m▒\x1b[0;37m   \x1b[0;94m▒\x1b[0;37m \x1b[0;94m█\x1b[0;37m  \x1b[0;94m█\x1b[0;37m \x1b[0;94m█\x1b[0;37m         \x1b[0;94m▒\x1b[0;37m \x1b[0;94m▀▄\x1b[0;37m    \x1b[0;94m▒\x1b[0;37m \x1b[0;94m█\x1b[0;37m  \x1b[0;94m▓\x1b[0;37m \x1b[0;94m█\x1b[0;37m \x1b[0;94m▒\x1b[0;37m \x1b[0;94m█▄▄▀\x1b[0;37m \x1b[0;94m█\x1b[0;37m    \x1b[0;94m▓\x1b[0;37m \x1b[0;94m█\x1b[0;37m   \x1b[0m
\x1b[0;94m░\x1b[0;37m \x1b[0;94m▄▄▄▄▀\x1b[0;37m    \x1b[0;94m▒\x1b[0;37m \x1b[0;94m░\x1b[0;37m   \x1b[0;94m░\x1b[0;37m \x1b[0;94m█\x1b[0;37m  \x1b[0;94m▀▀▀\x1b[0;37m \x1b[0;94m▒▀▀▀▀▀▓\x1b[0;37m  \x1b[0;94m▀▄\x1b[0;37m \x1b[0;94m▀▄\x1b[0;37m  \x1b[0;94m░\x1b[0;37m \x1b[0;94m█\x1b[0;37m  \x1b[0;94m░\x1b[0;37m \x1b[0;94m█\x1b[0;37m \x1b[0;94m░\x1b[0;37m \x1b[0;94m▄▄▄\x1b[0;37m \x1b[0;94m▀▄\x1b[0;37m    \x1b[0;94m▒\x1b[0;37m \x1b[0;94m█\x1b[0;37m   \x1b[0m
\x1b[0;94m▒\x1b[0;37m \x1b[0;94m█\x1b[0;37m        \x1b[0;94m░\x1b[0;37m \x1b[0;94m▒\x1b[0;37m   \x1b[0;94m▒\x1b[0;37m \x1b[0;94m█\x1b[0;37m \x1b[0;34m─\x1b[0;94m█▀█\x1b[0;37m \x1b[0;34m▀▀▀▀▀▀▀\x1b[0;37m    \x1b[0;94m▀▄\x1b[0;37m \x1b[0;94m▓\x1b[0;37m \x1b[0;94m▒\x1b[0;37m \x1b[0;94m█\x1b[0;37m  \x1b[0;94m▒\x1b[0;37m \x1b[0;94m█\x1b[0;37m \x1b[0;94m▒\x1b[0;37m \x1b[0;94m█\x1b[0;37m  \x1b[0;94m█\x1b[0;37m \x1b[0;94m▓\x1b[0;37m    \x1b[0;94m░\x1b[0;37m \x1b[0;94m█\x1b[0;37m   \x1b[0m
\x1b[0;34m▓\x1b[0;37m \x1b[0;34m█\x1b[0;37m        \x1b[0;34m▒\x1b[0;37m \x1b[0;34m▓\x1b[0;37m   \x1b[0;34m▓\x1b[0;37m \x1b[0;34m█\x1b[0;37m \x1b[0;34m─█\x1b[0;37m \x1b[0;34m█\x1b[0;37m             \x1b[0;34m█\x1b[0;37m \x1b[0;34m▒\x1b[0;37m \x1b[0;34m▓\x1b[0;37m \x1b[0;34m█\x1b[0;37m  \x1b[0;34m▓\x1b[0;37m \x1b[0;34m█\x1b[0;37m \x1b[0;34m▓\x1b[0;37m \x1b[0;34m█\x1b[0;37m  \x1b[0;34m█\x1b[0;37m \x1b[0;34m▒\x1b[0;37m    \x1b[0;34m▒\x1b[0;37m \x1b[0;34m█\x1b[0;37m   \x1b[0m
\x1b[0;34m█\x1b[0;37m \x1b[0;34m█\x1b[0;37m      \x1b[0;34m█▀▀\x1b[0;37m \x1b[0;34m▀▀█\x1b[0;37m \x1b[0;34m▀▄\x1b[0;37m \x1b[0;34m▀▀▀\x1b[0;37m \x1b[0;34m█\x1b[0;37m         \x1b[0;34m█▀▀▀▀\x1b[0;37m \x1b[0;34m▓\x1b[0;37m \x1b[0;34m▀▄\x1b[0;37m \x1b[0;34m▀▀\x1b[0;37m \x1b[0;34m▄▀\x1b[0;37m \x1b[0;34m█\x1b[0;37m \x1b[0;34m█\x1b[0;37m  \x1b[0;34m█\x1b[0;37m \x1b[0;34m▓\x1b[0;37m    \x1b[0;34m▓\x1b[0;37m \x1b[0;34m█\x1b[0;37m   \x1b[0m
\x1b[0;34m▀▀▀\x1b[0;37m      \x1b[0;34m▀▀▀▀▀▀▀\x1b[0;37m   \x1b[0;34m▀▀▀▀▀▀\x1b[0;37m         \x1b[0;34m▀▀▀▀▀▀\x1b[0;37m    \x1b[0;34m▀▀▀▀\x1b[0;37m   \x1b[0;34m▀▀▀\x1b[0;37m  \x1b[0;34m▀▀▀\x1b[0;37m    \x1b[0;34m▀▀▀\x1b[0;37m   \x1b[0m
"""


def _banner_supported() -> bool:
    encoding = sys.stdout.encoding or "utf-8"
    try:
        "█▀▄■▐▌".encode(encoding)
        return True
    except (UnicodeEncodeError, LookupError):
        return False


def _print_version() -> None:
    print(f"picsort {__version__}")


_STEPS = 4

_LAYOUT_OPTIONS = [
    ("date", "Date only",
     "One folder per day. Simple and chronological.",
     "Destination/2026/December/22/"),
    ("category", "Category, then date",
     "Screenshots, WhatsApp, Selfies, Camera - from metadata.",
     "Destination/Screenshots/2026/December/22/"),
]


def main(argv=None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "-V" in argv or "--version" in argv:
        _print_version()
        return

    print_logo()
    with splash.Loader("Checking for updates"):
        update_check.check_for_update()

    # Step 1 - mode
    CONSOLE.print(ui._step_header(1, _STEPS, "What are you sorting?"))
    mode = select_mode()
    cfg = core.MODE_CONFIGS[mode]

    with splash.Loader("Setting up ExifTool"):
        core.ensure_exiftool()

    # Step 2 - layout
    CONSOLE.print(ui._step_header(2, _STEPS, "How should it be organized?"))
    layout = select_layout(mode)

    # Step 3 - sources
    CONSOLE.print(ui._step_header(3, _STEPS, "Where are your files?"))
    raw = prompt_input("  Source folder path(s) (separate multiple with commas): ").strip()
    candidates = [x.strip().strip('"').strip("'") for x in raw.split(",")]
    sources = []
    for sp in candidates:
        if not sp:
            continue
        pth = Path(sp)
        if pth.is_dir():
            sources.append(pth)
        else:
            console_print(f"  [!] Warning: source folder not found, skipping: {sp}", YELLOW)

    if not sources:
        console_print("  No valid source folders provided. Exiting.", RED)
        _exit_prompt()
        return

    # Step 4 - destination
    CONSOLE.print(ui._step_header(4, _STEPS, "Where should the sorted copies go?"))
    raw_dst = prompt_input("  Destination folder path: ").strip().strip('"').strip("'")
    dest = Path(raw_dst).expanduser()
    if not raw_dst:
        console_print("  No destination provided. Exiting.", RED)
        _exit_prompt()
        return

    with splash.Loader(f"Scanning {len(sources)} source folder(s)"):
        all_files = list(core.scan_sources(sources, cfg["extensions"]))
    total = len(all_files)
    if total == 0:
        console_print(f"  No {cfg['label']} files found in the given source folder(s).", YELLOW)
        console_print(f"  (Active extensions: {', '.join(sorted(e for e in cfg['extensions']))})", "dim")
        _exit_prompt()
        return

    # Plan + confirm
    kind_counts: dict = {k: 0 for k in cfg["types"]}
    for fp in all_files:
        core._bump_type_counts(kind_counts, fp.suffix, cfg)
    CONSOLE.print()
    CONSOLE.print(ui._plan_panel(cfg, layout, sources, dest, kind_counts, total))
    if not _confirm("  Start sorting? [Y/n] "):
        console_print("  Nothing was copied. Bye!", YELLOW)
        _exit_prompt()
        return
    CONSOLE.print()

    panel = {"sources": len(sources), "scanned": total,
             "copied": 0, "duplicates": 0, "fallback": 0, "errors": 0}
    type_counts: dict = {k: 0 for k in cfg["types"]}
    cat_counts: dict = {}
    start = time.time()
    report = core.RunReport(dest)
    seen: dict = {}

    drive_src = ui._drive_free(sources[0])
    drive_dest = ui._drive_free(dest)
    is_tty = sys.stdout.isatty()
    activity_lines: list = []

    def right(processed):
        return ui._right_panel(cfg, panel, type_counts, activity_lines, total, processed,
                               start, drive_src, drive_dest,
                               cat_counts=cat_counts, layout=layout)

    try:
        if not is_tty:
            for i, file_path in enumerate(all_files, 1):
                line = _process_one(file_path, cfg, mode, layout, dest, panel,
                                    type_counts, cat_counts, report, seen)
                prefix = Text(f"[{i}/{total}] ", style=GREEN)
                prefix.append_text(line)
                CONSOLE.print(prefix)
        else:
            left_body = Text()
            left_body.append(cfg["icon"], style=cfg["accent"])
            left_body.append("\n\n")
            left_body.append_text(ui._legend_text(cfg, layout))
            left = ui._left_panel(cfg, left_body)
            with Live(ui._build_layout(cfg, left, right(0)), console=CONSOLE,
                      refresh_per_second=10, screen=False, redirect_stdout=False,
                      get_renderable=None) as live:
                for i, file_path in enumerate(all_files, 1):
                    line = _process_one(file_path, cfg, mode, layout, dest, panel,
                                        type_counts, cat_counts, report, seen)
                    prog = Text("-> ", style=cfg["accent"])
                    prog.append_text(line)
                    activity_lines.append(prog)
                    if i % 50 == 0:
                        drive_src = ui._drive_free(sources[0])
                        drive_dest = ui._drive_free(dest)
                    live.update(ui._build_layout(cfg, left, right(i)))
    except KeyboardInterrupt:
        report.close()
        CONSOLE.print(Text("\n  Cancelled by user.", style=RED))
        _exit_prompt()
        return
    finally:
        report.close()

    elapsed = time.time() - start
    reports = report.written
    if is_tty:
        left2 = ui._left_panel(cfg, ui._summary_panel(cfg, panel, type_counts, elapsed,
                                                      layout=layout, reports=reports))
        final_layout = ui._build_layout(cfg, left2, right(total))
        CONSOLE.print()
        CONSOLE.print(ui._render_ansi(final_layout))
        CONSOLE.print()

    ui.print_summary(panel, cfg, type_counts, elapsed, layout=layout,
                     cat_counts=cat_counts, reports=reports)
    _exit_prompt()


def _confirm(prompt: str) -> bool:
    """Y/n confirm; Enter (or closed stdin) means yes."""
    try:
        ans = input(prompt).strip().lower()
    except EOFError:
        return True
    return ans in ("", "y", "yes")


def _process_one(file_path: Path, cfg, mode: str, layout: str, dest: Path,
                 panel: dict, type_counts: dict, cat_counts: dict, report,
                 seen: dict | None = None) -> Text:
    """Read metadata, pick the folder, copy, record. Returns the activity line."""
    try:
        dt, meta = core.read_file_info(file_path, cfg["date_tags"])
        date_source = "metadata"
        is_fallback = False
        if dt is None:
            dt = datetime.datetime.fromtimestamp(file_path.stat().st_mtime)
            panel["fallback"] += 1
            core.log_fallback(file_path, dt)
            is_fallback = True
            date_source = "file-modified"

        category = categories.classify(file_path, meta, mode)
        folder_cat = category if layout == "category" else None
        day_dir = core.destination_for(dest, dt, folder_cat)
        status, day_dir, err_msg, kept = _copy_one(file_path, day_dir, seen)
        core._bump_type_counts(type_counts, file_path.suffix, cfg)
        cat_counts[category] = cat_counts.get(category, 0) + 1

        if status == "copied":
            panel["copied"] += 1
        elif status == "dup":
            panel["duplicates"] += 1
        elif status == "err":
            panel["errors"] += 1
        report.add(file_path, day_dir, dt, date_source, category,
                   "duplicate" if status == "dup" else ("error" if status == "err" else "copied"),
                   kept=kept, note=str(err_msg) if err_msg else "")

        color = YELLOW if is_fallback else categories.color_for(category) if layout == "category" else cfg["accent"]
        line = ui._current_file_line(file_path, _rel(dest, day_dir), status, is_fallback, color, cfg)
        if status == "err":
            line.append(f"  (ERROR {err_msg})", style=RED)
        return line
    except Exception as exc:  # noqa: BLE001
        panel["errors"] += 1
        core._bump_type_counts(type_counts, file_path.suffix, cfg)
        report.add(file_path, None, None, "", "", "error", note=str(exc))
        return Text(f"ERROR {file_path}: {exc}", style=RED)


# ---------------------------------------------------------------------------
# Prompts & helpers
# ---------------------------------------------------------------------------

def prompt_input(prompt: str, default: str = "") -> str:
    if default:
        prompt = f"{prompt} [{default}] "
    return input(prompt).strip()


def console_print(text="", style="", **kwargs):
    return ui.console_print(text, style, **kwargs)


def _center_block(text: str) -> str:
    return ui._center_block(text)


_MODE_SUBTITLES = {
    "media": "Sort photos & videos by capture date",
    "documents": "Sort PDF, Word, Excel & PowerPoint by creation date",
}


def select_mode() -> str:
    keys = list(core.MODE_CONFIGS)
    options = [(core.MODE_CONFIGS[k]["label"], _MODE_SUBTITLES.get(k, ""), None) for k in keys]
    CONSOLE.print(ui._menu_panel("PIC-SORT MODE", options, width=max(0, min(70, CONSOLE.width - 4))))
    while True:
        choice = input(f"  Mode [1-{len(keys)}]: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(keys):
            return keys[int(choice) - 1]
        CONSOLE.print(Text("  Invalid choice. Please try again.", style=YELLOW))


def select_layout(mode: str) -> str:
    """Date-only (default) or Category-then-date. Enter picks the default."""
    if mode == "documents":
        options = [(_LAYOUT_OPTIONS[0][1], _LAYOUT_OPTIONS[0][2], _LAYOUT_OPTIONS[0][3]),
                   ("Document type, then date", "PDF, Word, Excel, PowerPoint folders.",
                    "Destination/PDF/2026/December/22/")]
    else:
        options = [(l, d, e) for _k, l, d, e in _LAYOUT_OPTIONS]
    CONSOLE.print(ui._menu_panel("ORGANIZE BY", options, width=max(0, min(70, CONSOLE.width - 4))))
    while True:
        try:
            choice = input("  Layout [1-2, Enter = 1]: ").strip()
        except EOFError:
            return "date"
        if choice == "":
            return "date"
        if choice in ("1", "2"):
            return _LAYOUT_OPTIONS[int(choice) - 1][0]
        CONSOLE.print(Text("  Invalid choice. Please try again.", style=YELLOW))


def _exit_prompt() -> None:
    try:
        input(f"\x1b[32mPress Enter to exit...\x1b[0m")
    except EOFError:
        pass


def _rel(dest: Path, day_dir: Path) -> str:
    try:
        return str(day_dir.relative_to(dest)).replace("\\", "/")
    except ValueError:
        return str(day_dir)


def _copy_one(file_path: Path, day_dir: Path, seen: dict | None = None):
    """Returns (status, day_dir, error, kept_copy).

    `seen` maps content identity -> the copy already made earlier in this run,
    so identical files are caught even when their names differ.
    """
    try:
        src_identity = core.file_identity(file_path)
        if seen is not None and src_identity in seen:
            return "dup", day_dir, None, seen[src_identity]
        target, kept = core.place_file(day_dir, file_path.name, src_identity)
        if target is None:
            if seen is not None and kept is not None:
                seen[src_identity] = kept
            return "dup", day_dir, None, kept
        shutil.copy2(file_path, target)
        if seen is not None:
            seen[src_identity] = target
        return "copied", day_dir, None, None
    except OSError as exc:
        return "err", day_dir, exc, None


def print_logo() -> None:
    CONSOLE.print()
    if _banner_supported():
        sys.stdout.write(PICSORT_BANNER_RAW)
        sys.stdout.flush()
    else:
        CONSOLE.print(Text(ui._center_block(core.LOGO_ART), style=core.THEME["header"]))
    sub = Text()
    padding = " " * max(0, (CONSOLE.width - len(core.TAGLINE)) // 2)
    sub.append(padding + core.TAGLINE, style=f"bold {core.THEME['header']}")
    CONSOLE.print(sub)
    CONSOLE.print(Text(" " * max(0, (CONSOLE.width - 62) // 2) + "=" * 62, style=DIM))
    CONSOLE.print()
