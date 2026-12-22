import io

from rich.console import Console

from picsort import splash


def _text(renderable, width=60):
    c = Console(file=io.StringIO(), width=width, force_terminal=False, color_system=None)
    c.print(renderable)
    return c.file.getvalue()


def test_frame_has_three_levels_and_message():
    out = _text(splash.render_frame(0, "Scanning"))
    for label in ("Year", "Month", "Day"):
        assert label in out
    assert "Scanning" in out


def test_frames_animate():
    assert _text(splash.render_frame(0, "x")) != _text(splash.render_frame(5, "x"))


def test_ascii_frame_is_pure_ascii():
    out = _text(splash.render_frame(3, "Working", unicode_ok=False))
    out.encode("ascii")  # must not raise


def test_unicode_frame_encodes_on_utf8_but_not_cp1252():
    out = _text(splash.render_frame(0, "x"))
    out.encode("utf-8")
    try:
        out.encode("cp1252")
    except UnicodeEncodeError:
        pass
    else:
        raise AssertionError("unicode frame unexpectedly cp1252-safe")


def test_loader_is_silent_when_not_a_terminal():
    buf = io.StringIO()
    console = Console(file=buf, force_terminal=False)
    with splash.Loader("Work", console=console) as ld:
        assert ld.enabled is False
    assert buf.getvalue() == ""


def test_loader_respects_env_opt_out(monkeypatch):
    monkeypatch.setenv("PICSORT_NO_ANIM", "1")
    console = Console(file=io.StringIO(), force_terminal=True)
    with splash.Loader("Work", console=console) as ld:
        assert ld.enabled is False


def test_loader_animates_on_a_terminal_and_cleans_up():
    buf = io.StringIO()
    console = Console(file=buf, force_terminal=True, width=60, color_system=None)
    import time
    with splash.Loader("Scanning", delay=0.0, console=console, enabled=True) as ld:
        time.sleep(0.3)
        ld.update("Still scanning")
    assert "Scanning" in buf.getvalue() or "Still scanning" in buf.getvalue()
    assert ld._live is None


def test_loader_propagates_exceptions():
    console = Console(file=io.StringIO(), force_terminal=False)
    try:
        with splash.Loader("Work", console=console):
            raise ValueError("boom")
    except ValueError:
        pass
    else:
        raise AssertionError("exception was swallowed")
