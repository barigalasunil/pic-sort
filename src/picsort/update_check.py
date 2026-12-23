#!/usr/bin/env python3
"""PicSort - PyPI update check (24h cache) and self-update on launch.

Never blocks startup for long and never crashes it: every failure just means
"carry on with the version you have".
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

try:
    import requests
except ImportError:
    requests = None

from picsort import __version__, core

PYPI_JSON_URL = "https://pypi.org/pypi/picsort-cli/json"
CACHE_TTL = 24 * 3600  # seconds


def _cache_path() -> Path:
    return core.data_dir() / "update_check.json"


def _read_cache(path: Path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _write_cache(path: Path, data: dict, checked: float) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = dict(data)
        payload["checked_at"] = checked
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f)
    except OSError:
        pass


def _cache_fresh(cache) -> bool:
    if not isinstance(cache, dict):
        return False
    ts = cache.get("checked_at")
    if not isinstance(ts, (int, float)):
        return False
    return (time.time() - ts) < CACHE_TTL


def _compare_versions(newer: str, older: str) -> bool:
    """True if `newer` is strictly a higher M.m.p version than `older`."""
    def parts(v):
        return [int(x) for x in v.strip().lstrip("v").split(".") if x.isdigit()]
    a, b = parts(newer), parts(older)
    for x, y in zip(a, b):
        if x != y:
            return x > y
    return len(a) > len(b)


def _fetch_latest(fetch=None) -> str | None:
    if fetch is not None:
        return fetch().get("info", {}).get("version")
    if requests is None:
        return None
    try:
        resp = requests.get(PYPI_JSON_URL, timeout=(2, 3))
        resp.raise_for_status()
        return resp.json().get("info", {}).get("version")
    except (OSError, ValueError, requests.RequestException):
        return None


def check_for_update(print_if_newer=True, fetch=None) -> str | None:
    """Return the newer remote version string if an update is available.

    A successful check is cached for 24h (including "already up to date", so
    current users don't hit PyPI on every launch). Fails silently (returns
    None) on any error.
    """
    path = _cache_path()
    cache = _read_cache(path)
    latest = None
    if cache and _cache_fresh(cache):
        latest = cache.get("latest")
    else:
        try:
            latest = _fetch_latest(fetch=fetch)
        except Exception:
            return None
        if latest:
            _write_cache(path, {"latest": latest}, time.time())
    if not latest or not _compare_versions(latest, __version__):
        return None
    if print_if_newer:
        from picsort import ui
        ui.console_print(
            f"Update available: v{latest} (you have v{__version__}) \u2014 run: pipx upgrade picsort-cli",
            "yellow",
        )
    return latest


def apply_update(latest: str) -> bool:
    """pip-install picsort-cli==latest into the environment PicSort runs from.

    Uses this interpreter's own pip, so it works for pipx installs (pipx venvs
    ship pip) without depending on pipx's metadata. Returns True on success.
    """
    import re
    if not re.fullmatch(r"\d+(\.\d+){1,3}", str(latest)):   # only a plain version number reaches pip
        return False
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--disable-pip-version-check",
             "--quiet", f"picsort-cli=={latest}"],
            capture_output=True, text=True, timeout=180,
        )
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def relaunch(argv) -> int:
    """Run the freshly installed PicSort with the same arguments; return its exit code."""
    env = dict(os.environ, PICSORT_UPDATED="1")
    cmd = [sys.executable, "-c", "from picsort.cli import main; main()"] + list(argv)
    try:
        return subprocess.call(cmd, env=env)
    except OSError:
        return 1


def update_disabled(argv) -> bool:
    return (
        "--no-update" in argv
        or bool(os.environ.get("PICSORT_NO_UPDATE"))
        or bool(os.environ.get("PICSORT_UPDATED"))  # we were just relaunched: no loops
    )
