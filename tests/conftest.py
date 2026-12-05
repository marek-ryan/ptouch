from __future__ import annotations

from pathlib import Path

import pytest

from ptouch.tui import app as app_module


def _never_print(*args, **kwargs):
    raise AssertionError("a test tried to reach the printer")


@pytest.fixture
def app(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> app_module.PtouchApp:
    """A PtouchApp with a throwaway config and history, no desktop theme and no printer."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setenv("THEME_CURRENT", str(tmp_path / "theme"))
    monkeypatch.setattr(app_module, "query_info", lambda: None)
    monkeypatch.setattr(app_module, "print_image", _never_print)
    return app_module.PtouchApp()
