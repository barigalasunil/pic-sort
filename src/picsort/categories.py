#!/usr/bin/env python3
"""PicSort - metadata-based categories (no AI).

Decides which folder a file belongs to using only what is already stored in or
around the file:

  * the file name        (Screenshot_..., IMG-20240101-WA0001, PANO_...)
  * camera EXIF          (Make / Model present  -> shot on a real camera)
  * the lens string      ("... front camera ..." -> a selfie)
  * the Software tag     (Photoshop, Snapseed, ...  -> edited)
  * UserComment          (iOS marks screenshots with "Screenshot")
  * image dimensions     (very wide or tall frames -> panorama)

Nothing is uploaded, no model is downloaded, and the same file always lands in
the same folder. `classify` is a pure function so every rule is unit-tested.
"""

import json
import re
from pathlib import Path

from picsort import core

# Folder name -> (color, one-line description). Order = display order.
CATEGORIES = {
    "Camera":             ("#61AFEF", "shot on a camera (make/model in EXIF)"),
    "Selfies":            ("#C678DD", "front-camera lens recorded in EXIF"),
    "Screenshots":        ("#56B6C2", "Screenshot_* names, iOS screenshot tag"),
    "Screen Recordings":  ("#7FD1C7", "ScreenRecord_* / Screen Recording names"),
    "WhatsApp":           ("#C3E88D", "IMG-YYYYMMDD-WA0001 style names"),
    "Panoramas":          ("#82AAFF", "PANO_* names or very wide/tall frames"),
    "Edited":             ("#F0B27A", "Software tag: Photoshop, Snapseed, ..."),
    "RAW":                ("#89DDFF", ".cr2 .nef .arw .dng .raw"),
    "Videos":             ("#98C379", "all other videos"),
    "Saved and Downloaded": ("#8B93A1", "images with no camera information"),
}

RAW_EXTS = {".raw", ".cr2", ".nef", ".arw", ".dng"}

_WHATSAPP = re.compile(r"^(IMG|VID|PTT|AUD|STK|DOC)-\d{8}-WA\d+", re.I)
_SCREENSHOT = re.compile(r"^(screenshot|screen[ _-]?shot)", re.I)
_SCREEN_REC = re.compile(r"^(screen[ _-]?record|screenrecord|screen[ _-]?capture)", re.I)
_PANORAMA = re.compile(r"(^|[^a-z])pano(rama)?([^a-z]|$)", re.I)
_EDITORS = re.compile(
    r"photoshop|lightroom|snapseed|gimp|canva|picsart|affinity|capture one|"
    r"pixelmator|luminar|facetune|vsco|photoscape|paint\.net|darktable",
    re.I,
)
PANORAMA_RATIO = 3.0     # width:height (or height:width) at or beyond this


# ---------------------------------------------------------------------------
# Your own rules: %LOCALAPPDATA%\\picsort\\categories.json
#
#   {"rules": [
#     {"category": "Telegram",  "name_regex": "^photo_\\d+"},
#     {"category": "Instagram", "software_regex": "Instagram", "color": "#E1306C"},
#     {"category": "Drone",     "make_regex": "DJI"}
#   ]}
#
# Every condition given must match (AND). Custom rules run before the built-in
# ones, top to bottom. Allowed conditions: name_regex, software_regex,
# make_regex, model_regex, ext (list such as [".jpg"]).
# ---------------------------------------------------------------------------

_USER_RULES: list = []
_USER_LOADED = False
USER_RULE_WARNINGS: list = []
_FIELD_REGEX = {"name_regex": None, "software_regex": "Software",
                "make_regex": "Make", "model_regex": "Model"}


def user_rules_path() -> Path:
    import os
    override = os.environ.get("PICSORT_CATEGORIES")
    return Path(override) if override else core.data_dir() / "categories.json"


def set_user_rules(rules: list) -> None:
    """Install already-parsed rules (used by tests and by load_user_rules)."""
    global _USER_RULES, _USER_LOADED
    _USER_RULES = list(rules)
    _USER_LOADED = True


def load_user_rules(path: Path | None = None) -> list:
    """Load custom rules; bad entries are skipped and described in USER_RULE_WARNINGS."""
    USER_RULE_WARNINGS.clear()
    path = Path(path) if path else user_rules_path()
    rules: list = []
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        set_user_rules([])
        return []
    except (OSError, ValueError) as exc:
        USER_RULE_WARNINGS.append(f"{path.name}: could not read ({exc})")
        set_user_rules([])
        return []
    for i, entry in enumerate(raw.get("rules", []) if isinstance(raw, dict) else [], 1):
        try:
            name = str(entry["category"]).strip()
            if not name or any(c in name for c in '\\/:*?"<>|'):
                raise ValueError("category must be a valid folder name")
            rule = {"category": name, "color": str(entry.get("color") or "#E5C07B"), "tests": []}
            for key in _FIELD_REGEX:
                if entry.get(key):
                    rule["tests"].append((key, re.compile(str(entry[key]), re.I)))
            if entry.get("ext"):
                rule["tests"].append(("ext", {str(e).lower() if str(e).startswith(".") else "." + str(e).lower()
                                               for e in entry["ext"]}))
            if not rule["tests"]:
                raise ValueError("needs at least one condition")
            rules.append(rule)
        except (KeyError, TypeError, ValueError, re.error) as exc:
            USER_RULE_WARNINGS.append(f"rule {i}: {exc}")
    set_user_rules(rules)
    return rules


def _user_rules() -> list:
    if not _USER_LOADED:
        load_user_rules()
    return _USER_RULES


def _match_user_rule(path: Path, meta: dict):
    for rule in _user_rules():
        ok = True
        for key, test in rule["tests"]:
            if key == "ext":
                ok = path.suffix.lower() in test
            elif key == "name_regex":
                ok = bool(test.search(path.name))
            else:
                ok = bool(test.search(_text(meta, _FIELD_REGEX[key])))
            if not ok:
                break
        if ok:
            return rule["category"]
    return None


def color_for(category: str) -> str:
    if category in CATEGORIES:
        return CATEGORIES[category][0]
    for rule in _user_rules():
        if rule["category"] == category:
            return rule["color"]
    return "#8B93A1"


def _text(meta: dict, key: str) -> str:
    value = meta.get(key)
    return "" if value is None else str(value).strip()


def _is_panorama(name: str, meta: dict) -> bool:
    if _PANORAMA.search(Path(name).stem):
        return True
    try:
        w = float(meta.get("ImageWidth") or 0)
        h = float(meta.get("ImageHeight") or 0)
    except (TypeError, ValueError):
        return False
    if w <= 0 or h <= 0:
        return False
    return max(w / h, h / w) >= PANORAMA_RATIO


def classify_media(path, meta: dict | None = None) -> str:
    """Return the category folder for a photo or video."""
    meta = meta or {}
    path = Path(path)
    name, ext = path.name, path.suffix.lower()

    custom = _match_user_rule(path, meta)
    if custom:
        return custom

    if _WHATSAPP.match(name):
        return "WhatsApp"

    if ext in core.VIDEO_EXTS:
        return "Screen Recordings" if _SCREEN_REC.match(name) else "Videos"

    if _SCREENSHOT.match(name) or _text(meta, "UserComment").lower() == "screenshot":
        return "Screenshots"
    if _is_panorama(name, meta):
        return "Panoramas"
    if "front" in (_text(meta, "LensModel") + " " + _text(meta, "Lens")).lower():
        return "Selfies"
    if _EDITORS.search(_text(meta, "Software")):
        return "Edited"
    if ext in RAW_EXTS:
        return "RAW"
    if _text(meta, "Make") or _text(meta, "Model"):
        return "Camera"
    return "Saved and Downloaded"


def classify_document(path) -> str:
    """Documents are grouped by type: PDF, Word, Excel, PowerPoint."""
    info = core._TYPE_BY_EXT.get(Path(path).suffix.lower())
    return info[1] if info else "Other"


def classify(path, meta: dict | None, mode: str) -> str:
    if mode == "documents":
        return classify_document(path)
    return classify_media(path, meta)


def categories_for_mode(mode: str) -> dict:
    """Ordered {label: color} of the categories that can appear in `mode`."""
    if mode == "documents":
        return {info["label"]: info["color"]
                for info in core.MODE_CONFIGS["documents"]["types"].values()}
    out = {name: color for name, (color, _d) in CATEGORIES.items()}
    for rule in _user_rules():
        out.setdefault(rule["category"], rule["color"])
    return out
