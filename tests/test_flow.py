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
    monkeypatch.setattr(update_check, "check_for_update", lambda *a, **k: None)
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


def test_self_update_flow(monkeypatch):
    calls = []
    monkeypatch.setattr(update_check, "check_for_update", lambda *a, **k: "9.9.9")
    monkeypatch.setattr(update_check, "apply_update", lambda v: calls.append(("apply", v)) or True)
    monkeypatch.setattr(update_check, "relaunch", lambda argv: calls.append(("relaunch", list(argv))) or 0)
    assert cli._self_update(["--x"]) is True
    assert calls == [("apply", "9.9.9"), ("relaunch", ["--x"])]


def test_self_update_failure_continues(monkeypatch):
    monkeypatch.setattr(update_check, "check_for_update", lambda *a, **k: "9.9.9")
    monkeypatch.setattr(update_check, "apply_update", lambda v: False)
    assert cli._self_update([]) is False


def test_self_update_nothing_to_do(monkeypatch):
    monkeypatch.setattr(update_check, "check_for_update", lambda *a, **k: None)
    assert cli._self_update([]) is False


# ---------------------------------------------------------------------------
# flags, dry-run, undo, sidecars, resume, batching
# ---------------------------------------------------------------------------

import pytest


@pytest.fixture
def env(monkeypatch, tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "Screenshot_1.png").write_bytes(b"shot")
    (src / "photo.jpg").write_bytes(b"cam")
    (src / "photo.xmp").write_bytes(b"<xmp/>")
    monkeypatch.setattr(core, "read_file_info",
                        lambda p, tags: (datetime.datetime(2024, 1, 2, 3, 4, 5),
                                         {"Make": "Apple"} if p.name.startswith("photo") else {}))
    monkeypatch.setattr(core, "read_file_infos", lambda paths, tags: {p: core.read_file_info(p, tags) for p in paths})
    monkeypatch.setattr(core, "ensure_exiftool", lambda: None)
    monkeypatch.setattr(core, "data_dir", lambda: tmp_path / "appdata")
    monkeypatch.setattr(update_check, "check_for_update", lambda *a, **k: None)
    monkeypatch.setattr(cli, "print_logo", lambda: None)
    monkeypatch.setattr("builtins.input", lambda *_a: (_ for _ in ()).throw(AssertionError("prompted")))
    from picsort import categories
    categories.set_user_rules([])
    return src, tmp_path / "dest", tmp_path


def test_flags_run_without_any_prompt(env):
    src, dest, _ = env
    cli.main(["--mode", "media", "--layout", "category", "-s", str(src), "-d", str(dest), "--yes"])
    assert (dest / "Screenshots/2024/January/02/Screenshot_1.png").exists()
    assert (dest / "Camera/2024/January/02/photo.jpg").exists()
    assert (dest / "Camera/2024/January/02/photo.xmp").exists()   # sidecar travelled with the photo


def test_dry_run_copies_nothing_but_reports(env):
    src, dest, tmp = env
    cli.main(["-s", str(src), "-d", str(dest), "--yes", "--dry-run"])
    assert not dest.exists()
    csvs = list((tmp / "appdata" / "dry-runs").glob("sorted-*.csv"))
    assert len(csvs) == 1
    text = csvs[0].read_text(encoding="utf-8-sig")
    assert "would-copy" in text and "would-sidecar" in text and ",copied," not in text


def test_missing_args_with_yes_exits_nonzero(env):
    src, dest, _ = env
    with pytest.raises(SystemExit) as e:
        cli.main(["--yes", "-d", str(dest)])
    assert e.value.code == 2


def test_undo_removes_only_what_the_run_created(env):
    src, dest, _ = env
    dest.mkdir()
    (dest / "mine.txt").write_text("keep me")
    cli.main(["-s", str(src), "-d", str(dest), "--yes"])
    report = next((dest / "_PicSort").glob("sorted-*.csv"))
    assert (dest / "2024/January/02/photo.jpg").exists()
    cli.main(["--undo", str(report), "--yes"])
    assert not (dest / "2024").exists()               # emptied folders removed
    assert (dest / "mine.txt").exists()               # unrelated file untouched
    assert (src / "photo.jpg").exists()               # originals untouched


def test_undo_skips_files_changed_since(env):
    src, dest, _ = env
    cli.main(["-s", str(src), "-d", str(dest), "--yes"])
    report = next((dest / "_PicSort").glob("sorted-*.csv"))
    victim = dest / "2024/January/02/photo.jpg"
    victim.write_bytes(b"edited by user, different size")
    result = core.undo_run(report)
    assert result["changed"] == 1 and victim.exists()


def test_rerun_uses_quick_match_and_copies_nothing_new(env, monkeypatch):
    src, dest, _ = env
    cli.main(["-s", str(src), "-d", str(dest), "--yes"])
    calls = []
    real = core.file_identity
    monkeypatch.setattr(core, "file_identity", lambda p: calls.append(p) or real(p))
    cli.main(["-s", str(src), "-d", str(dest), "--yes"])
    assert calls == []                                 # nothing re-hashed on the second run
    rows = max((dest / "_PicSort").glob("sorted-*.csv"), key=lambda f: f.stat().st_mtime_ns).read_text(encoding="utf-8-sig")
    assert rows.count("duplicate") >= 2


def test_read_file_infos_batches_and_falls_back(monkeypatch, tmp_path):
    import json, subprocess
    runs = []

    def fake_run(cmd, **k):
        runs.append(cmd)
        files = [c for c in cmd if str(c).endswith(".jpg")]
        recs = [{"SourceFile": str(f).replace("\\", "/"), "Make": "X"} for f in files if "missing" not in str(f)]
        return subprocess.CompletedProcess(cmd, 0, json.dumps(recs), "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    paths = [tmp_path / f"a{i}.jpg" for i in range(250)] + [tmp_path / "missing.jpg"]
    out = core.read_file_infos(paths, ["DateTimeOriginal"])
    assert set(out) == set(paths)
    assert out[paths[0]][1] == {"Make": "X"}
    assert len(runs) < 12            # ~3 batch launches + 1 fallback, not 251
    assert out[tmp_path / "missing.jpg"] == (None, {})


def test_custom_rules_apply_first(tmp_path):
    import json
    from picsort import categories
    f = tmp_path / "c.json"
    f.write_text(json.dumps({"rules": [{"category": "Telegram", "name_regex": "^photo_\\d+"},
                                       {"category": "Drone", "make_regex": "DJI"},
                                       {"category": "Bad/Name", "name_regex": "x"}]}))
    categories.load_user_rules(f)
    try:
        assert categories.classify_media(Path("photo_12.jpg"), {}) == "Telegram"
        assert categories.classify_media(Path("a.jpg"), {"Make": "DJI"}) == "Drone"
        assert "Drone" in categories.categories_for_mode("media")
        assert len(categories.USER_RULE_WARNINGS) == 1
        assert categories.classify_media(Path("Screenshot_1.png"), {}) == "Screenshots"
    finally:
        categories.set_user_rules([])


def test_python_dash_m_entrypoint():
    import importlib
    assert hasattr(importlib.import_module("picsort.__main__"), "main")


# ---------------------------------------------------------------------------
# security
# ---------------------------------------------------------------------------

def test_undo_refuses_paths_outside_destination(tmp_path):
    dest = tmp_path / "dest"
    (dest / "_PicSort").mkdir(parents=True)
    victim = tmp_path / "precious.txt"
    victim.write_text("do not delete")
    report = dest / "_PicSort" / "sorted-x.csv"
    report.write_text(
        "source,destination,date,date_source,category,status,size,note\n"
        f"a,..\\..\\precious.txt,,,,copied,{victim.stat().st_size},\n"
        f"a,../precious.txt,,,,copied,{victim.stat().st_size},\n"
        f"a,{victim},,,,copied,{victim.stat().st_size},\n", encoding="utf-8")
    result = core.undo_run(report)
    assert victim.exists() and result["removed"] == 0


def test_report_neutralises_spreadsheet_formulas(tmp_path):
    r = core.RunReport(tmp_path)
    r.add("=HYPERLINK(\"http://x\")", tmp_path / "a.jpg", None, "metadata", "", "copied")
    r.close()
    text = r.sorted_path.read_text(encoding="utf-8-sig")
    assert "'=HYPERLINK" in text and "\n=HYPERLINK" not in text


def test_exiftool_download_url_must_be_https_on_known_host():
    assert core._checked_download_url("https://exiftool.org/exiftool-13.0_64.zip").startswith("https://exiftool.org/")
    assert core._checked_download_url("exiftool-13.0_64.zip") == "https://exiftool.org/exiftool-13.0_64.zip"
    for bad in ("http://exiftool.org/x.zip", "https://evil.example/x.zip", "https://exiftool.org.evil.example/x.zip"):
        with pytest.raises(ValueError):
            core._checked_download_url(bad)


def test_apply_update_rejects_odd_version_strings(monkeypatch):
    import subprocess
    called = []
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: called.append(a) or subprocess.CompletedProcess(a, 0, "", ""))
    for bad in ("1.2.3; calc", "--index-url=http://x", "1.2.3 --pre", ""):
        assert update_check.apply_update(bad) is False
    assert called == []
