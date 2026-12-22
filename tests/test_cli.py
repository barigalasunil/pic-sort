import io
import sys
from contextlib import redirect_stdout

import pytest

from picsort import __version__, cli


def test_version_flag_short_circuits_no_network(capsys):
    cli.main(["--version"])
    out = capsys.readouterr().out
    assert "picsort" in out
    assert __version__ in out


def test_version_short_flag(capsys):
    cli.main(["-V"])
    out = capsys.readouterr().out
    assert __version__ in out


def test_select_mode_returns_valid_key(monkeypatch):
    for choice, expect in (("1", "media"), ("2", "documents")):
        monkeypatch.setattr("builtins.input", lambda *a, **k: choice)
        assert cli.select_mode() == expect


ESC = "\x1b"


class _FakeOut:
    def __init__(self, encoding, isatty=True):
        self.encoding = encoding
        self._isatty = isatty
        self.text = ""

    def write(self, s):
        self.text += s

    def flush(self):
        pass

    def isatty(self):
        return self._isatty


def test_banner_constant_is_the_new_art():
    raw = cli.PICSORT_BANNER_RAW
    lines = raw.rstrip("\n").split("\n")
    assert len(lines) == 8
    for line in lines:
        assert line.startswith((f"{ESC}[0;37m", f"{ESC}[0;94m", f"{ESC}[0;34m"))
        assert line.endswith(f"{ESC}[0m")
    assert f"{ESC}[0;94m" in raw
    assert f"{ESC}[0;34m" in raw
    assert r"\x1b" not in raw
    assert "93;44" not in raw
    assert "91;41" not in raw


def test_print_logo_writes_raw_ansi_on_supported_console(monkeypatch):
    fake = _FakeOut("utf-8")
    monkeypatch.setattr("picsort.cli.sys.stdout", fake)
    cli.print_logo()
    assert ESC in fake.text
    assert "█" in fake.text
    assert r"\x1b" not in fake.text


def test_print_logo_falls_back_gracefully_on_cp1252(monkeypatch):
    fake = _FakeOut("cp1252")
    monkeypatch.setattr("picsort.cli.sys.stdout", fake)
    seen = []
    orig_print = cli.CONSOLE.print

    def spy(renderable=None, **kw):
        if renderable is not None:
            seen.append(getattr(renderable, "plain", str(renderable)))
        return orig_print(renderable, **kw)

    monkeypatch.setattr(cli.CONSOLE, "print", spy)
    cli.print_logo()
    joined = "\n".join(seen)
    assert ESC not in joined
    assert "____" in joined
    assert "█" not in joined


def test_banner_support_detection(monkeypatch):
    fake = _FakeOut("cp1252")
    monkeypatch.setattr("picsort.cli.sys.stdout", fake)
    assert cli._banner_supported() is False
    fake2 = _FakeOut("utf-8")
    monkeypatch.setattr("picsort.cli.sys.stdout", fake2)
    assert cli._banner_supported() is True


def test_banner_is_centered():
    import re
    out = cli._centered_banner(120)
    first = out.split("\n")[0]
    visible = re.sub(r"\x1b\[[0-9;]*m", "", first)
    lead = len(visible) - len(visible.lstrip(" "))
    art_w = max(len(re.sub(r"\x1b\[[0-9;]*m", "", l)) for l in cli.PICSORT_BANNER_RAW.split("\n"))
    assert lead == (120 - art_w) // 2 and lead > 0
    assert cli._centered_banner(10).split("\n")[0].startswith("\x1b")  # no negative pad
