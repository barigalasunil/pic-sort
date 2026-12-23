#!/usr/bin/env python3
"""PicSort - core scanning, hashing, date-reading, and copy logic.

This module holds all non-UI behavior and deliberately imports nothing from
the UI layer. It does not create a module-level Console.
"""

from __future__ import annotations

import csv
import json
import datetime
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

try:
    import requests  # only needed for first-run ExifTool download
except ImportError:
    requests = None

PARTIAL_HASH_THRESHOLD = 100 * 1024 * 1024   # 100 MB
PARTIAL_HASH_CHUNK = 1024 * 1024             # 1 MB each end

EXIFTOOL_PAGE_URL = "https://exiftool.org/"

IMAGE_EXTS = {
    ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff",
    ".webp", ".heic", ".heif", ".avif", ".raw", ".cr2", ".nef",
    ".arw", ".dng", ".insv", ".insp",   # Insta360
}

VIDEO_EXTS = {
    ".mp4", ".mov", ".avi", ".mkv", ".wmv", ".flv", ".m4v",
    ".3gp", ".webm", ".mts", ".m2ts",   # camcorder / GoPro AVCHD
}

DOCUMENT_EXTS = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
}

MEDIA_DATE_TAGS = [
    "DateTimeOriginal",
    "CreateDate",
    "MediaCreateDate",
    "TrackCreateDate",
    "CreationDate",
]

DOCS_DATE_TAGS = [
    "CreateDate",
    "CreateTime",
    "CreationDate",
    "DateCreated",
]

THEME = {
    "header":   "#61AFEF",
    "success":  "#98C379",
    "warning":  "#E5C07B",
    "fallback": "#D19A66",
    "error":    "#E06C75",
    "dim":      "#5C6370",
    # Defined for completeness/back-compat; intentionally not applied
    # (the app uses the terminal's own background).
    "panel_bg": "#282828",
    "teal":     "#56B6C2",
    "purple":   "#C678DD",
}

GREEN = THEME["success"]
YELLOW = THEME["warning"]
RED = THEME["error"]
DIM = THEME["dim"]
FALLBACK = THEME["fallback"]

LOGO_ART = r"""
  ____ ___ ____     ____   ___  ____ _____
 |  _ \_ _/ ___|   / ___| / _ \|  _ \_   _|
 | |_) | | |   ____\___ \| | | | |_) || |
 |  __/| | |__|_____|__) | |_| |  _ < | |
 |_|  |___\____|   |____/ \___/|_| \_\|_|
"""

CAMERA_ICON = r"""
     _____________
    /             \
   |  __    ___   |
   | |  |  |   |  |
   | |__|  |___|  |
   |    ______    |
   |   |  ()  |   |
   |   |______|   |
    \_____________/
"""

FOLDER_ICON = r"""
 .--------------------.
 |  .----------------. |
 |  |                | |
 |  |                | |
 |  |                | |
 |  |________________| |
  \__________________/
"""

TAGLINE = "Sort your photos, videos & documents by date, automatically."

MODE_CONFIGS = {
    "media": {
        "label": "Media (Photos & Videos)",
        "extensions": IMAGE_EXTS | VIDEO_EXTS,
        "date_tags": MEDIA_DATE_TAGS,
        "icon": CAMERA_ICON,
        "accent": THEME["teal"],
        "dim": THEME["dim"],
        "types": {
            "photo": {"exts": IMAGE_EXTS,  "color": THEME["success"], "label": "Photos"},
            "video": {"exts": VIDEO_EXTS,  "color": THEME["header"],  "label": "Videos"},
        },
    },
    "documents": {
        "label": "Documents (PDF, Word, Excel, PowerPoint)",
        "extensions": DOCUMENT_EXTS,
        "date_tags": DOCS_DATE_TAGS,
        "icon": FOLDER_ICON,
        "accent": THEME["purple"],
        "dim": THEME["dim"],
        "types": {
            "pdf":     {"exts": {".pdf"},             "color": THEME["error"],   "label": "PDF"},
            "word":    {"exts": {".doc", ".docx"},    "color": THEME["header"],  "label": "Word"},
            "excel":   {"exts": {".xls", ".xlsx"},    "color": THEME["success"], "label": "Excel"},
            "ppt":     {"exts": {".ppt", ".pptx"},    "color": THEME["purple"],  "label": "PowerPoint"},
        },
    },
}

for _key, _cfg_ in MODE_CONFIGS.items():
    _cfg_["key"] = _key

_TYPE_BY_EXT: dict = {}
for _cfg in MODE_CONFIGS.values():
    for _kind, _info in _cfg["types"].items():
        for _ext in _info["exts"]:
            _TYPE_BY_EXT.setdefault(_ext, (_kind, _info["label"], _info["color"]))


# ---------------------------------------------------------------------------
# Per-user app data directory (retargeted from exe-relative to per-user)
# ---------------------------------------------------------------------------

def data_dir() -> Path:
    """Per-user app-data dir hosting tools/, logs, and caches.

    Prefers %LOCALAPPDATA%\\picsort on Windows; falls back to
    ~/.picsort when the env var is missing. Never tied to an exe location.
    """
    local = os.environ.get("LOCALAPPDATA")
    base = Path(local) if local else Path.home() / ".picsort"
    return base / "picsort"


def tools_exiftool() -> Path:
    """Absolute path to the per-user tools\\exiftool.exe."""
    return data_dir() / "tools" / "exiftool.exe"


def fallback_log_path() -> Path:
    return data_dir() / "fallback_used.log"


# ---------------------------------------------------------------------------
# First-run ExifTool auto-download (logic unchanged, destination retargeted)
# ---------------------------------------------------------------------------

def ensure_exiftool() -> Path:
    exe = tools_exiftool()
    if exe.exists():
        return exe

    from picsort.ui import console_print
    console_print(f"First-time setup: downloading ExifTool...", GREEN)
    if requests is None:
        _manual_fallback("requests module not available (re-install with: pip install requests)")
        sys.exit(1)

    tmp = Path(tempfile.mkdtemp(prefix="picsort_"))
    try:
        url = _discover_exiftool_url()
        zip_path = tmp / "exiftool.zip"
        console_print(f"  Downloading from {url} ...", GREEN)
        resp = requests.get(url, stream=True, timeout=120)
        resp.raise_for_status()
        with open(zip_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=65536):
                f.write(chunk)

        extract_dir = tmp / "exiftool"
        extract_dir.mkdir()
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(extract_dir)

        candidates = list(extract_dir.rglob("exiftool*.exe"))
        if not candidates:
            _manual_fallback("downloaded zip did not contain an exe")
            sys.exit(1)
        src = candidates[0]

        src_root = src.parent
        tools_dir = data_dir() / "tools"
        tools_dir.mkdir(parents=True, exist_ok=True)
        for item in src_root.iterdir():
            dst = tools_dir / item.name
            if item.is_dir():
                shutil.copytree(item, dst, dirs_exist_ok=True)
            else:
                shutil.copy2(item, dst)

        e = tools_dir / "exiftool.exe"
        shutil.move(tools_dir / src.name, e)
        console_print(f"  Installed ExifTool -> {e}", GREEN)
        return e
    except (OSError, requests.RequestException, ValueError) as exc:
        _manual_fallback(str(exc))
        sys.exit(1)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _discover_exiftool_url() -> str:
    from picsort.ui import console_print
    console_print(f"  Fetching {EXIFTOOL_PAGE_URL} to find current version ...", GREEN)
    resp = requests.get(EXIFTOOL_PAGE_URL, timeout=60)
    resp.raise_for_status()
    html = resp.text
    match = re.search(r'href="([^"]*exiftool-\d+(?:\.\d+)+_64\.zip[^"]*)"', html, re.IGNORECASE)
    if not match:
        raise ValueError("could not find the Windows 64-bit ExifTool download link on the page")
    return _checked_download_url(match.group(1))


_ALLOWED_DOWNLOAD_HOSTS = ("exiftool.org", "sourceforge.net")


def _checked_download_url(href: str) -> str:
    """Accept only https links on the ExifTool site (or its SourceForge mirror)."""
    from urllib.parse import urljoin, urlparse
    url = urljoin(EXIFTOOL_PAGE_URL, href)
    parts = urlparse(url)
    host = (parts.hostname or "").lower()
    ok_host = any(host == h or host.endswith("." + h) for h in _ALLOWED_DOWNLOAD_HOSTS)
    if parts.scheme != "https" or not ok_host:
        raise ValueError(f"refusing to download from unexpected address: {url}")
    return url


def _manual_fallback(reason: str) -> None:
    from picsort.ui import console_print
    console_print(f"\n  [!] ExifTool download failed: {reason}", RED)
    console_print("  Manual setup required. Please:", YELLOW)
    console_print("    1. Download the 'Windows Executable' zip from:  https://exiftool.org/", YELLOW)
    console_print("       (use the 64-bit one, e.g. exiftool-<version>_64.zip)", YELLOW)
    console_print("    2. Extract the whole ZIP (keep the 'exiftool_files' folder!)", YELLOW)
    console_print("    3. Copy the exe AND its 'exiftool_files' folder into a 'tools' dir", YELLOW)
    console_print("       in your per-user app-data folder, renaming exiftool(-k).exe -> exiftool.exe:", YELLOW)
    console_print(f"       -> {tools_exiftool()}", YELLOW)
    console_print("       -> exiftool_files\\  (must sit right beside exiftool.exe)", YELLOW)
    console_print("  Then re-run picsort.", YELLOW)


# ---------------------------------------------------------------------------
# ExifTool metadata reading
# ---------------------------------------------------------------------------

def read_capture_date(file_path: Path, tags) -> datetime.datetime | None:
    exe = tools_exiftool()
    tag_args = []
    for t in tags:
        tag_args += ["-" + t]
    try:
        proc = subprocess.run(
            [str(exe), "-s", "-s", "-s"] + tag_args + ["-q", "-q", str(file_path)],
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None

    lines = proc.stdout.splitlines()
    for tag, val in zip(tags, lines):
        val = val.strip()
        if not val:
            continue
        dt = _parse_exif_datetime(val)
        if dt is not None:
            return dt
    return None


# Extra tags read (in the same ExifTool call as the dates) to pick a category.
META_TAGS = ["Make", "Model", "LensModel", "Lens", "Software", "UserComment",
             "ImageWidth", "ImageHeight"]


def _info_from_record(data: dict, date_tags):
    dt = None
    for tag in date_tags:
        val = data.get(tag)
        if val:
            dt = _parse_exif_datetime(str(val))
            if dt is not None:
                break
    meta = {t: data[t] for t in META_TAGS if t in data}
    return dt, meta


def _run_exiftool_json(paths, date_tags):
    """Run ExifTool once over `paths`; return the list of JSON records ([] on failure)."""
    exe = tools_exiftool()
    tags = list(date_tags) + META_TAGS
    try:
        proc = subprocess.run(
            [str(exe), "-json", "-q", "-q"] + ["-" + t for t in tags] + [str(p) for p in paths],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60 + 2 * len(paths),
        )
        data = json.loads(proc.stdout) if proc.stdout.strip() else []
        return data if isinstance(data, list) else []
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return []


def read_file_info(file_path: Path, date_tags):
    """One ExifTool call returning (capture_date | None, metadata dict).

    The metadata dict holds the `META_TAGS` that exist in the file and is what
    `categories.classify` works from.
    """
    records = _run_exiftool_json([file_path], date_tags)
    if not records:
        return None, {}
    return _info_from_record(records[0], date_tags)


BATCH_FILES = 100
BATCH_CHARS = 6000   # stay far below the Windows command-line limit


def _norm(p) -> str:
    return os.path.normcase(os.path.normpath(str(p)))


def read_file_infos(paths, date_tags) -> dict:
    """Read many files with few ExifTool launches.

    Returns {path: (dt | None, meta)} for every path given. Files ExifTool
    returns nothing for (or any failed batch) fall back to one call per file,
    so the result is always complete.
    """
    paths = list(paths)
    out: dict = {}
    i = 0
    while i < len(paths):
        batch, chars = [], 0
        while i < len(paths) and len(batch) < BATCH_FILES and (not batch or chars + len(str(paths[i])) < BATCH_CHARS):
            batch.append(paths[i]); chars += len(str(paths[i])) + 1; i += 1
        by_name = {}
        for rec in _run_exiftool_json(batch, date_tags):
            src = rec.get("SourceFile")
            if src:
                by_name[_norm(src)] = rec
        for pth in batch:
            rec = by_name.get(_norm(pth))
            out[pth] = _info_from_record(rec, date_tags) if rec is not None else read_file_info(pth, date_tags)
    return out


def _parse_exif_datetime(value: str) -> datetime.datetime | None:
    text = value.strip()
    text = re.sub(r"^(\d{4}):(\d{2}):(\d{2})", r"\1-\2-\3", text)
    text = re.sub(r"^(\d{4})/(\d{2})/(\d{2})", r"\1-\2-\3", text)
    text = re.sub(r"[Tt]+", " ", text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\.\d+", "", text)
    text = text.split("+", 1)[0].split("Z", 1)[0].strip()
    for fmt in (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
    ):
        try:
            return datetime.datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


# ---------------------------------------------------------------------------
# Hashing / dedup
# ---------------------------------------------------------------------------

def file_identity(path: Path) -> tuple:
    size = path.stat().st_size
    if size <= PARTIAL_HASH_THRESHOLD:
        return ("full", hashlib.sha256(path.read_bytes()).hexdigest())

    with path.open("rb") as f:
        head_hash = hashlib.sha256()
        head = f.read(PARTIAL_HASH_CHUNK)
        head_hash.update(head)
        f.seek(max(0, size - PARTIAL_HASH_CHUNK))
        tail = f.read(PARTIAL_HASH_CHUNK)
    tail_hash = hashlib.sha256(tail).hexdigest()
    return ("partial", size, hashlib.sha256(head).hexdigest(), tail_hash)


# ---------------------------------------------------------------------------
# Destination folder + copy logic
# ---------------------------------------------------------------------------

def destination_for(dest_root: Path, dt: datetime.datetime,
                    category: str | None = None) -> Path:
    """Year/Month/Day, optionally nested under a category folder."""
    month_name = dt.strftime("%B")
    base = dest_root / category if category else dest_root
    return base / str(dt.year) / month_name / f"{dt.day:02d}"


def place_file(dest_day_dir: Path, filename: str, src_identity, create: bool = True):
    """Pick where a file should be copied.

    Returns (target, kept):
      * (path, None)      - a free name was found; copy to `path`
      * (None, existing)  - an identical file is already at `existing`; skip
    """
    if create:
        dest_day_dir.mkdir(parents=True, exist_ok=True)
    for candidate in _candidate_names(dest_day_dir, filename):
        verdict = _probe(dest_day_dir, candidate, src_identity)
        if verdict == "same":
            return None, candidate
        if verdict == "free":
            if create:
                cache_put(dest_day_dir, candidate, src_identity)
            return candidate, None
    return None, None


def unique_copy_path(dest_day_dir: Path, filename: str, src_identity) -> Path | None:
    return place_file(dest_day_dir, filename, src_identity)[0]


def _candidate_names(dest_day_dir: Path, filename: str):
    p = Path(filename)
    stem, ext = p.stem, p.suffix
    yield dest_day_dir / filename
    for counter in range(1, 10000):
        yield dest_day_dir / f"{stem}_{counter}{ext}"


_IDENTITY_CACHE: dict = {}


def _probe(day_dir: Path, filename: Path, identity) -> str:
    if not filename.exists():
        return "free"
    key = str(filename)
    if key in _IDENTITY_CACHE:
        return "same" if _IDENTITY_CACHE[key] == identity else "diff"
    try:
        existing_id = file_identity(filename)
    except OSError:
        return "diff"
    _IDENTITY_CACHE[key] = existing_id
    return "same" if existing_id == identity else "diff"


def cache_put(day_dir: Path, filename: Path, identity) -> None:
    _IDENTITY_CACHE[str(filename)] = identity


# ---------------------------------------------------------------------------
# Source scanning
# ---------------------------------------------------------------------------

def scan_sources(sources, extensions):
    for src in sources:
        for root, _dirs, files in os.walk(src):
            for name in files:
                if Path(name).suffix.lower() in extensions:
                    yield Path(root) / name


# ---------------------------------------------------------------------------
# Fallback logging
# ---------------------------------------------------------------------------

def log_fallback(path, dt) -> None:
    try:
        with open(fallback_log_path(), "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now().isoformat()} | {path} | used mtime {dt}\n")
    except OSError:
        pass


# ---------------------------------------------------------------------------
# Run report (CSV): what happened to every file
# ---------------------------------------------------------------------------

REPORT_DIR_NAME = "_PicSort"


class RunReport:
    """Writes sorted-<stamp>.csv and duplicates-<stamp>.csv under <dest>/_PicSort.

    sorted.csv     one row per file: source, destination, date, where the date
                   came from, category, status.
    duplicates.csv one row per skipped duplicate: the source and the copy that
                   was kept, so nothing is silently dropped.
    Files are created lazily (no duplicates.csv unless there are duplicates).
    """

    SORTED_COLS = ["source", "destination", "date", "date_source", "category", "status", "size", "note"]
    DUP_COLS = ["duplicate_source", "kept_copy"]

    def __init__(self, dest_root: Path, out_dir: Path | None = None):
        self.dest_root = Path(dest_root)
        self.dir = Path(out_dir) if out_dir else self.dest_root / REPORT_DIR_NAME
        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        self.sorted_path = self.dir / f"sorted-{stamp}.csv"
        n = 1
        while self.sorted_path.exists():   # two runs in the same second must not overwrite
            n += 1
            self.sorted_path = self.dir / f"sorted-{stamp}-{n}.csv"
        self.dup_path = self.dir / f"duplicates-{stamp}{'' if n == 1 else f'-{n}'}.csv"
        self._files: dict = {}
        self._writers: dict = {}
        self._created: list = []

    def _writer(self, path: Path, cols):
        if path not in self._writers:
            self.dir.mkdir(parents=True, exist_ok=True)
            fh = open(path, "w", newline="", encoding="utf-8-sig")  # opens cleanly in Excel
            w = csv.writer(fh)
            w.writerow(cols)
            self._files[path] = fh
            self._created.append(path)
            self._writers[path] = w
        return self._writers[path]

    @staticmethod
    def _safe(value):
        """Stop spreadsheet apps from running a file name like =HYPERLINK(...) as a formula."""
        if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
            return "'" + value
        return value

    def _rel(self, p) -> str:
        try:
            return str(Path(p).relative_to(self.dest_root))
        except ValueError:
            return str(p)

    def add(self, source, destination, dt, date_source, category, status,
            kept=None, note="", size=""):
        try:
            self._writer(self.sorted_path, self.SORTED_COLS).writerow([self._safe(v) for v in [
                str(source), self._rel(destination) if destination else "",
                dt.strftime("%Y-%m-%d %H:%M:%S") if dt else "",
                date_source, category or "", status, size, note,
            ]])
            if status == "duplicate" and kept is not None:
                self._writer(self.dup_path, self.DUP_COLS).writerow(
                    [self._safe(str(source)), self._safe(self._rel(kept))])
        except OSError:
            pass

    @property
    def written(self) -> list:
        return list(self._created)

    def close(self) -> None:
        for fh in self._files.values():
            try:
                fh.close()
            except OSError:
                pass
        self._files.clear()
        self._writers.clear()


# ---------------------------------------------------------------------------
# Undo: remove exactly what a run created
# ---------------------------------------------------------------------------

def undo_plan(report_csv: Path):
    """Read a sorted-*.csv. Returns (dest_root, [(path, expected_size)]).

    Only rows PicSort actually copied (`copied`, `sidecar`) are listed.
    """
    report_csv = Path(report_csv)
    dest_root = report_csv.parent.parent
    root_resolved = dest_root.resolve()
    items = []
    with open(report_csv, "r", newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row.get("status") in ("copied", "sidecar") and row.get("destination"):
                rel = row["destination"].lstrip("'")  # undo the formula guard
                target = (dest_root / rel)
                try:   # a hand-edited report must not be able to point outside the destination
                    inside = (not Path(rel).is_absolute()
                              and root_resolved in target.resolve().parents)
                except OSError:
                    inside = False
                if not inside:
                    continue
                size = row.get("size") or ""
                items.append((target, int(size) if size.isdigit() else None))
    return dest_root, items


def undo_run(report_csv: Path, dry_run: bool = False) -> dict:
    """Delete the files a run copied, then any folders that became empty.

    A file is only deleted if it still exists and still has the size PicSort
    recorded, so anything you have edited since is left alone.
    """
    dest_root, items = undo_plan(report_csv)
    result = {"removed": 0, "missing": 0, "changed": 0, "dest_root": dest_root}
    dirs = set()
    for path, size in items:
        if not path.is_file():
            result["missing"] += 1
            continue
        try:
            if size is not None and path.stat().st_size != size:
                result["changed"] += 1
                continue
            if not dry_run:
                path.unlink()
            result["removed"] += 1
            dirs.add(path.parent)
        except OSError:
            result["changed"] += 1
    if not dry_run:
        for d in sorted(dirs, key=lambda x: len(x.parts), reverse=True):
            cur = d
            while cur != dest_root and dest_root in cur.parents:
                try:
                    cur.rmdir()
                except OSError:
                    break
                cur = cur.parent
    return result


# ---------------------------------------------------------------------------
# Type counting
# ---------------------------------------------------------------------------

def _bump_type_counts(type_counts: dict, ext: str, cfg: dict) -> None:
    for kind, info in cfg["types"].items():
        if ext.lower() in info["exts"]:
            type_counts[kind] = type_counts.get(kind, 0) + 1
            return
