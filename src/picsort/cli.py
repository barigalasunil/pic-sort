#!/usr/bin/env python3
"""PicSort - CLI entry point, prompts, and interactive flow."""

from __future__ import annotations

import argparse
import datetime
import os
import re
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


_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _centered_banner(width: int) -> str:
    """The ANSI banner with each line padded so the art sits mid-terminal."""
    lines = PICSORT_BANNER_RAW.rstrip("\n").split("\n")
    art_w = max(len(_ANSI_RE.sub("", ln)) for ln in lines)
    pad = " " * max(0, (width - art_w) // 2)
    return "\n".join(pad + ln for ln in lines) + "\n"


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


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="picsort",
        description="Sort photos, videos & documents by date or category using file "
                    "metadata (no AI). Run with no options for the guided flow.",
        epilog='Example: picsort --mode media --layout category -s "D:\\Phone" -d "E:\\Photos" --yes',
    )
    p.add_argument("-V", "--version", action="store_true", help="show the version and exit")
    p.add_argument("--mode", choices=list(core.MODE_CONFIGS), help="what to sort")
    p.add_argument("--layout", choices=["date", "category"], help="Year/Month/Day, or Category/Year/Month/Day")
    p.add_argument("-s", "--source", action="append", metavar="PATH",
                   help="source folder (repeat the option, or separate with commas)")
    p.add_argument("-d", "--dest", metavar="PATH", help="destination folder")
    p.add_argument("-y", "--yes", action="store_true",
                   help="never ask questions (uses media + date layout unless set); for scripts")
    p.add_argument("-n", "--dry-run", action="store_true",
                   help="show where everything would go and write the report, but copy nothing")
    p.add_argument("--undo", metavar="SORTED_CSV",
                   help="delete the files a previous run copied (use its sorted-*.csv)")
    p.add_argument("--no-update", action="store_true", help="skip the automatic update check")
    return p


def _parse_sources(values):
    """Split comma-separated values, drop quotes, keep only folders that exist."""
    sources, skipped = [], []
    for value in values:
        for part in str(value).split(","):
            part = part.strip().strip('"').strip("'")
            if not part:
                continue
            (sources if Path(part).is_dir() else skipped).append(Path(part) if Path(part).is_dir() else part)
    return sources, skipped


def _fail(message: str, interactive: bool) -> None:
    console_print(f"  {message}", RED)
    if interactive:
        _exit_prompt()
    else:
        sys.exit(2)


def main(argv=None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "-V" in argv or "--version" in argv:
        _print_version()
        return
    args = _build_parser().parse_args(argv)
    interactive = not args.yes
    if args.no_update:
        os.environ["PICSORT_NO_UPDATE"] = "1"

    print_logo()
    if args.undo:
        _run_undo(args, interactive)
        return
    if not update_check.update_disabled(argv) and _self_update(argv):
        return

    # Step 1 - mode
    if args.mode:
        mode = args.mode
    elif interactive:
        CONSOLE.print(ui._step_header(1, _STEPS, "What are you sorting?"))
        mode = select_mode()
    else:
        mode = "media"
    cfg = core.MODE_CONFIGS[mode]

    with splash.Loader("Setting up ExifTool"):
        core.ensure_exiftool()

    # Step 2 - layout
    if args.layout:
        layout = args.layout
    elif interactive:
        CONSOLE.print(ui._step_header(2, _STEPS, "How should it be organized?"))
        layout = select_layout(mode)
    else:
        layout = "date"

    # Step 3 - sources
    if args.source:
        raw_sources = args.source
    elif interactive:
        CONSOLE.print(ui._step_header(3, _STEPS, "Where are your files?"))
        raw_sources = [prompt_input("  Source folder path(s) (separate multiple with commas): ")]
    else:
        raw_sources = []
    sources, skipped = _parse_sources(raw_sources)
    for sk in skipped:
        console_print(f"  [!] Warning: source folder not found, skipping: {sk}", YELLOW)
    if not sources:
        _fail("No valid source folders provided. Exiting.", interactive)
        return

    # Step 4 - destination
    if args.dest:
        raw_dst = args.dest.strip().strip('"').strip("'")
    elif interactive:
        CONSOLE.print(ui._step_header(4, _STEPS, "Where should the sorted copies go?"))
        raw_dst = prompt_input("  Destination folder path: ").strip().strip('"').strip("'")
    else:
        raw_dst = ""
    if not raw_dst:
        _fail("No destination provided. Exiting.", interactive)
        return
    dest = Path(raw_dst).expanduser()

    rules = categories.load_user_rules() if layout == "category" else []
    for w in categories.USER_RULE_WARNINGS:
        console_print(f"  [!] categories.json: {w}", YELLOW)
    if rules:
        console_print(f"  Using {len(rules)} custom category rule(s) from {categories.user_rules_path()}", DIM)

    with splash.Loader(f"Scanning {len(sources)} source folder(s)"):
        all_files = list(core.scan_sources(sources, cfg["extensions"]))
    total = len(all_files)
    if total == 0:
        console_print(f"  No {cfg['label']} files found in the given source folder(s).", YELLOW)
        console_print(f"  (Active extensions: {', '.join(sorted(e for e in cfg['extensions']))})", "dim")
        if interactive:
            _exit_prompt()
        return

    # Plan + confirm
    kind_counts: dict = {k: 0 for k in cfg["types"]}
    for fp in all_files:
        core._bump_type_counts(kind_counts, fp.suffix, cfg)
    CONSOLE.print()
    CONSOLE.print(ui._plan_panel(cfg, layout, sources, dest, kind_counts, total, dry_run=args.dry_run))
    if interactive and not _confirm("  Start sorting? [Y/n] "):
        console_print("  Nothing was copied. Bye!", YELLOW)
        _exit_prompt()
        return
    CONSOLE.print()

    panel = {"sources": len(sources), "scanned": total,
             "copied": 0, "duplicates": 0, "fallback": 0, "errors": 0}
    type_counts: dict = {k: 0 for k in cfg["types"]}
    cat_counts: dict = {}
    start = time.time()
    dry_dir = (core.data_dir() / "dry-runs") if args.dry_run else None
    report = core.RunReport(dest, out_dir=dry_dir)
    seen: dict = {}
    planned: set = set()
    infos: dict = {}

    drive_src = ui._drive_free(sources[0])
    drive_dest = ui._drive_free(dest)
    is_tty = sys.stdout.isatty()
    compact = is_tty and (CONSOLE.width < 100 or CONSOLE.height < 30)
    activity_lines: list = []

    def right(processed):
        return ui._right_panel(cfg, panel, type_counts, activity_lines, total, processed,
                               start, drive_src, drive_dest, cat_counts=cat_counts,
                               layout=layout, compact=compact, dry_run=args.dry_run)

    def step(i, file_path):
        if file_path not in infos:   # read metadata for the next chunk in one ExifTool launch
            infos.update(core.read_file_infos(all_files[i - 1:i - 1 + core.BATCH_FILES], cfg["date_tags"]))
        return _process_one(file_path, cfg, mode, layout, dest, panel, type_counts,
                            cat_counts, report, seen, infos.pop(file_path, (None, {})),
                            dry_run=args.dry_run, planned=planned)

    try:
        if not is_tty:
            for i, file_path in enumerate(all_files, 1):
                prefix = Text(f"[{i}/{total}] ", style=GREEN)
                prefix.append_text(step(i, file_path))
                CONSOLE.print(prefix)
        else:
            left = None
            if not compact:
                left_body = Text()
                left_body.append("Legend\n\n", style="bold")
                left_body.append_text(ui._legend_text(cfg, layout))
                left = ui._left_panel(cfg, left_body)

            def frame(i, lft=None):
                return right(i) if compact else ui._build_layout(cfg, lft or left, right(i))

            with Live(frame(0), console=CONSOLE, refresh_per_second=10, screen=False,
                      redirect_stdout=False, get_renderable=None) as live:
                for i, file_path in enumerate(all_files, 1):
                    line = step(i, file_path)
                    prog = Text("-> ", style=cfg["accent"])
                    prog.append_text(line)
                    activity_lines.append(prog)
                    if i % 50 == 0:
                        drive_src = ui._drive_free(sources[0])
                        drive_dest = ui._drive_free(dest)
                    live.update(frame(i))
    except KeyboardInterrupt:
        report.close()
        CONSOLE.print(Text("\n  Cancelled by user. Files already copied are kept "
                           "(run again to continue, or use --undo).", style=RED))
        if interactive:
            _exit_prompt()
        return
    finally:
        report.close()

    elapsed = time.time() - start
    reports = report.written
    if is_tty and not compact:
        left2 = ui._left_panel(cfg, ui._summary_panel(cfg, panel, type_counts, elapsed,
                                                      layout=layout, reports=reports,
                                                      dry_run=args.dry_run))
        final_layout = ui._build_layout(cfg, left2, right(total))
        CONSOLE.print()
        CONSOLE.print(ui._render_ansi(final_layout))
        CONSOLE.print()

    ui.print_summary(panel, cfg, type_counts, elapsed, layout=layout,
                     cat_counts=cat_counts, reports=reports, dry_run=args.dry_run)

    if interactive:
        if (not args.dry_run and panel["copied"] and is_tty and os.name == "nt"
                and _confirm("  Open the destination folder in Explorer? [Y/n] ")):
            try:
                os.startfile(str(dest))  # noqa: S606 - user-confirmed, Windows only
            except OSError:
                pass
        _exit_prompt()


def _run_undo(args, interactive: bool) -> None:
    report_csv = Path(str(args.undo).strip().strip('"'))
    if not report_csv.is_file():
        _fail(f"Report not found: {report_csv}", interactive)
        return
    try:
        preview = core.undo_run(report_csv, dry_run=True)
    except (OSError, KeyError, ValueError) as exc:
        _fail(f"Could not read that report: {exc}", interactive)
        return
    console_print(f"  Undo: {report_csv.name}", core.THEME["header"])
    console_print(f"  Will delete {preview['removed']} copied file(s) under {preview['dest_root']}", YELLOW)
    console_print(f"  ({preview['missing']} already gone, {preview['changed']} changed since the run and will be left alone)", DIM)
    console_print("  Your original source files are not touched.", DIM)
    if preview["removed"] == 0:
        if interactive:
            _exit_prompt()
        return
    if interactive and not _confirm("  Delete them? [y/N] ", default=False):
        console_print("  Nothing was deleted.", YELLOW)
        _exit_prompt()
        return
    done = core.undo_run(report_csv)
    console_print(f"  Removed {done['removed']} file(s) and any empty folders.", GREEN)
    if interactive:
        _exit_prompt()


def _self_update(argv) -> bool:
    """Update first if a newer version exists, then run the new version.

    Returns True when the new version has already run (the caller should just
    exit). Returns False to carry on with the current version.
    """
    with splash.Loader("Checking for updates"):
        latest = update_check.check_for_update(print_if_newer=False)
    if not latest:
        return False
    console_print(f"  Update found: v{__version__} -> v{latest}. Updating ...", core.THEME["header"])
    with splash.Loader(f"Installing PicSort v{latest}"):
        ok = update_check.apply_update(latest)
    if not ok:
        console_print("  Could not update automatically; continuing with "
                      f"v{__version__}. Try: pipx install --force picsort-cli", YELLOW)
        return False
    console_print(f"  Updated to v{latest}. Restarting ...", GREEN)
    rc = update_check.relaunch(argv)
    if rc:
        sys.exit(rc)
    return True


def _confirm(prompt: str, default: bool = True) -> bool:
    """Y/n confirm; Enter (or closed stdin) picks `default`."""
    try:
        ans = input(prompt).strip().lower()
    except EOFError:
        return default
    if not ans:
        return default
    return ans in ("y", "yes")


def _process_one(file_path: Path, cfg, mode: str, layout: str, dest: Path,
                 panel: dict, type_counts: dict, cat_counts: dict, report,
                 seen: dict | None = None, info=None, dry_run: bool = False,
                 planned: set | None = None) -> Text:
    """Pick the folder from metadata, copy (or just plan), record. Returns the activity line."""
    try:
        if info is None:
            info = core.read_file_info(file_path, cfg["date_tags"])
        dt, meta = info
        date_source = "metadata"
        is_fallback = False
        if dt is None:
            dt = datetime.datetime.fromtimestamp(file_path.stat().st_mtime)
            panel["fallback"] += 1
            if not dry_run:
                core.log_fallback(file_path, dt)
            is_fallback = True
            date_source = "file-modified"

        category = categories.classify(file_path, meta, mode)
        folder_cat = category if layout == "category" else None
        day_dir = core.destination_for(dest, dt, folder_cat)
        status, day_dir, err_msg, kept, target = _copy_one(file_path, day_dir, seen, dry_run, planned)
        core._bump_type_counts(type_counts, file_path.suffix, cfg)
        cat_counts[category] = cat_counts.get(category, 0) + 1

        size = ""
        if status == "copied":
            panel["copied"] += 1
            try:
                size = file_path.stat().st_size
            except OSError:
                pass
        elif status == "dup":
            panel["duplicates"] += 1
        elif status == "err":
            panel["errors"] += 1
        csv_status = {"copied": "would-copy" if dry_run else "copied",
                      "dup": "duplicate", "err": "error"}[status]
        report.add(file_path, target if status == "copied" else None, dt, date_source,
                   category, csv_status, kept=kept, size=size,
                   note=str(err_msg) if err_msg else "")

        if status == "copied" and mode == "media":
            for side in _copy_sidecars(file_path, target, dry_run):
                report.add(side[0], side[1], dt, date_source, category,
                           "would-sidecar" if dry_run else "sidecar", size=side[2])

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


SIDECAR_EXTS = (".xmp", ".aae")


def _copy_sidecars(file_path: Path, target: Path, dry_run: bool):
    """Copy IMG_1234.xmp / .aae next to the photo so edits and adjustments stay paired.

    Returns [(source, destination, size)]. The sidecar takes the photo's final
    name (so it stays paired even if the photo got a _1 suffix).
    """
    out = []
    for ext in SIDECAR_EXTS:
        for cand in (file_path.with_suffix(ext), file_path.with_suffix(ext.upper())):
            if not cand.is_file():
                continue
            dst = target.with_name(target.stem + cand.suffix)
            if dst.exists():
                break
            try:
                size = cand.stat().st_size
                if not dry_run:
                    shutil.copy2(cand, dst)
                out.append((cand, dst, size))
            except OSError:
                pass
            break
    return out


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


def _same_file_quick(src: Path, dst: Path) -> bool:
    """Cheap re-run check: same name, same size, same modified time (copy2 keeps mtime)."""
    try:
        a, b = src.stat(), dst.stat()
    except OSError:
        return False
    return a.st_size == b.st_size and abs(a.st_mtime - b.st_mtime) < 2


def _copy_one(file_path: Path, day_dir: Path, seen: dict | None = None,
              dry_run: bool = False, planned: set | None = None):
    """Returns (status, day_dir, error, kept_copy, target).

    `seen` maps content identity -> the copy already made earlier in this run,
    so identical files are caught even when their names differ. On re-runs a
    same-name/size/mtime file is recognised without hashing, which makes
    resuming an interrupted run fast.
    """
    try:
        same_name = day_dir / file_path.name
        if same_name.exists() and _same_file_quick(file_path, same_name):
            return "dup", day_dir, None, same_name, None
        src_identity = core.file_identity(file_path)
        if seen is not None and src_identity in seen:
            return "dup", day_dir, None, seen[src_identity], None
        target, kept = core.place_file(day_dir, file_path.name, src_identity, create=not dry_run)
        if target is None:
            if seen is not None and kept is not None:
                seen[src_identity] = kept
            return "dup", day_dir, None, kept, None
        if dry_run:
            n = 0
            base = target
            while planned is not None and target in planned:
                n += 1
                target = base.with_name(f"{base.stem}_{n}{base.suffix}")
            if planned is not None:
                planned.add(target)
        else:
            shutil.copy2(file_path, target)
        if seen is not None:
            seen[src_identity] = target
        return "copied", day_dir, None, None, target
    except OSError as exc:
        return "err", day_dir, exc, None, None


def print_logo() -> None:
    CONSOLE.print()
    if _banner_supported():
        sys.stdout.write(_centered_banner(CONSOLE.width))
        sys.stdout.flush()
    else:
        CONSOLE.print(Text(ui._center_block(core.LOGO_ART), style=core.THEME["header"]))
    sub = Text()
    padding = " " * max(0, (CONSOLE.width - len(core.TAGLINE)) // 2)
    sub.append(padding + core.TAGLINE, style=f"bold {core.THEME['header']}")
    CONSOLE.print(sub)
    CONSOLE.print(Text(" " * max(0, (CONSOLE.width - 62) // 2) + "=" * 62, style=DIM))
    CONSOLE.print()
