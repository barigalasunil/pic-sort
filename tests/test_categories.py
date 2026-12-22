import datetime
import json
import subprocess
from pathlib import Path

from picsort import categories as C
from picsort import core


def P(name):
    return Path(name)


def test_whatsapp_by_name():
    assert C.classify_media(P("IMG-20240102-WA0007.jpg"), {"Make": "Apple"}) == "WhatsApp"
    assert C.classify_media(P("VID-20240102-WA0001.mp4"), {}) == "WhatsApp"


def test_screenshot_and_recording():
    assert C.classify_media(P("Screenshot_2024-01-02.png"), {}) == "Screenshots"
    assert C.classify_media(P("x.png"), {"UserComment": "Screenshot"}) == "Screenshots"
    assert C.classify_media(P("Screenrecord_1.mp4"), {}) == "Screen Recordings"


def test_panorama_by_ratio_and_name():
    assert C.classify_media(P("a.jpg"), {"ImageWidth": 9000, "ImageHeight": 2000}) == "Panoramas"
    assert C.classify_media(P("PANO_1.jpg"), {}) == "Panoramas"
    assert C.classify_media(P("a.jpg"), {"ImageWidth": 4000, "ImageHeight": 3000, "Make": "X"}) == "Camera"


def test_selfie_edited_raw_camera_fallback():
    assert C.classify_media(P("a.jpg"), {"LensModel": "iPhone front camera 2.7mm", "Make": "Apple"}) == "Selfies"
    assert C.classify_media(P("a.jpg"), {"Software": "Adobe Photoshop 25", "Make": "Canon"}) == "Edited"
    assert C.classify_media(P("a.cr2"), {}) == "RAW"
    assert C.classify_media(P("a.jpg"), {"Model": "Pixel 8"}) == "Camera"
    assert C.classify_media(P("a.jpg"), {}) == "Saved and Downloaded"


def test_videos_never_selfie_or_edited():
    assert C.classify_media(P("a.mp4"), {"Make": "Apple"}) == "Videos"
    assert C.classify_media(P("a.mp4"), {}) == "Videos"


def test_every_returned_category_is_known():
    for name, meta in [("a.jpg", {}), ("a.mp4", {}), ("IMG-20240101-WA1.jpg", {})]:
        assert C.classify_media(P(name), meta) in C.CATEGORIES


def test_destination_with_category(tmp_path):
    dt = datetime.datetime(2026, 12, 22, 10, 0)
    assert core.destination_for(tmp_path, dt) == tmp_path / "2026" / "December" / "22"
    assert core.destination_for(tmp_path, dt, "Screenshots") == tmp_path / "Screenshots" / "2026" / "December" / "22"


def test_read_file_info_parses_json(monkeypatch, tmp_path):
    out = json.dumps([{"DateTimeOriginal": "2024:05:06 07:08:09", "Make": "Apple", "ImageWidth": 10}])
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, out, ""))
    dt, meta = core.read_file_info(tmp_path / "x.jpg", ["DateTimeOriginal"])
    assert dt == datetime.datetime(2024, 5, 6, 7, 8, 9)
    assert meta == {"Make": "Apple", "ImageWidth": 10}


def test_read_file_info_survives_garbage(monkeypatch, tmp_path):
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, "not json", ""))
    assert core.read_file_info(tmp_path / "x.jpg", ["DateTimeOriginal"]) == (None, {})

    def boom(*a, **k):
        raise OSError("no exiftool")
    monkeypatch.setattr(subprocess, "run", boom)
    assert core.read_file_info(tmp_path / "x.jpg", ["DateTimeOriginal"]) == (None, {})


def test_place_file_reports_kept_copy(tmp_path):
    day = tmp_path / "d"
    day.mkdir()
    (day / "a.jpg").write_bytes(b"same")
    ident = core.file_identity(day / "a.jpg")
    target, kept = core.place_file(day, "a.jpg", ident)
    assert target is None and kept == day / "a.jpg"
    (day / "b.jpg").write_bytes(b"other")
    target, kept = core.place_file(day, "b.jpg", ident)
    assert kept is None and target is not None and target.name != "b.jpg"


def test_run_report_csvs(tmp_path):
    r = core.RunReport(tmp_path)
    dt = datetime.datetime(2024, 1, 2, 3, 4, 5)
    r.add(tmp_path / "s" / "a.jpg", tmp_path / "2024" / "January" / "02" / "a.jpg", dt, "exif", "Camera", "copied")
    r.add("s/b.jpg", None, dt, "exif", "Camera", "duplicate", kept=tmp_path / "2024" / "January" / "02" / "a.jpg")
    r.close()
    assert len(r.written) == 2
    text = r.sorted_path.read_text(encoding="utf-8-sig")
    assert "copied" in text and "duplicate" in text
    assert "a.jpg" in r.dup_path.read_text(encoding="utf-8-sig")


def test_run_report_no_dup_file_when_none(tmp_path):
    r = core.RunReport(tmp_path)
    r.add("s/a.jpg", tmp_path / "a.jpg", None, "mtime", "", "copied")
    r.close()
    assert len(r.written) == 1 and not r.dup_path.exists()
