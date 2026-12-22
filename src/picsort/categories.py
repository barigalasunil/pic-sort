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


def color_for(category: str) -> str:
    return CATEGORIES.get(category, ("#8B93A1", ""))[0]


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
    return {name: color for name, (color, _d) in CATEGORIES.items()}
