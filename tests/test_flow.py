import datetime
from pathlib import Path

from picsort import cli, core, update_check


def _run(monkeypatch, tmp_path, answers, layout_files=True):
    src = tmp_path / "src"
    src.mkdir()
    (src / "Screenshot_1.png").write_bytes(b"shot")
    (src / "IMG-20240101-WA0001.jpg").write_bytes(b"wa")
    (src / "photo.jpg").write_bytes(b"cam")
    (src / "photo_copy.jpg").write_bytes(b"cam")  # same bytes -> duplicate of photo.jpg
    dest = tmp_path / "dest"

    def fake_info(path, tags):
        meta = {"Make": "Apple"} if path.name.startswith("photo") else {}
        return datetime.datetime(2024, 1, 2, 3, 4, 5), meta

    monkeypatch.setattr(core, "read_file_info", fake_info)
    monkeypatch.setattr(core, "ensure_exiftool", lambda: None)
    monkeypatch.setattr(update_check, "check_for_update", lambda: None)
    monkeypatch.setattr(cli, "print_logo", lambda: None)
    it = iter([a.format(src=src, dest=dest) for a in answers])
    monkeypatch.setattr("builtins.input", lambda *_a: next(it, ""))
    cli.main([])
    return src, dest


def test_category_layout_end_to_end(monkeypatch, tmp_path):
    _src, dest = _run(monkeypatch, tmp_path, ["1", "2", "{src}", "{dest}", "y", ""])
    assert (dest / "Screenshots/2024/January/02/Screenshot_1.png").exists()
    assert (dest / "WhatsApp/2024/January/02/IMG-20240101-WA0001.jpg").exists()
    cam = {f.name for f in (dest / "Camera/2024/January/02").iterdir()}
    assert len(cam) == 1 and cam <= {"photo.jpg", "photo_copy.jpg"}  # scan order varies
    reports = list((dest / "_PicSort").glob("*.csv"))
    names = sorted(p.name.split("-")[0] for p in reports)
    assert names == ["duplicates", "sorted"]
    dup = next(p for p in reports if p.name.startswith("duplicates")).read_text(encoding="utf-8-sig")
    assert "photo" in dup


def test_date_layout_default_on_enter(monkeypatch, tmp_path):
    _src, dest = _run(monkeypatch, tmp_path, ["1", "", "{src}", "{dest}", "", ""])
    assert (dest / "2024/January/02/Screenshot_1.png").exists()
    assert not (dest / "Screenshots").exists()


def test_declining_plan_copies_nothing(monkeypatch, tmp_path):
    _src, dest = _run(monkeypatch, tmp_path, ["1", "1", "{src}", "{dest}", "n", ""])
    assert not dest.exists() or not any(dest.rglob("*.jpg"))


def test_build_layout_renders_both_panels():
    from rich.console import Console
    from rich.panel import Panel
    from picsort import ui
    c = Console(width=70, height=12, force_terminal=False, record=True)
    c.print(ui._build_layout({}, Panel("LEFT-PANEL"), Panel("RIGHT-PANEL")))
    out = c.export_text()
    assert "LEFT-PANEL" in out and "RIGHT-PANEL" in out and "picsort" in out
