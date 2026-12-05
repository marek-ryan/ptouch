from __future__ import annotations

import asyncio
import json
from pathlib import Path

from ptouch.tui.theme import DEFAULTS, desktop_theme

ROLES = [
    "bg", "shade", "surface", "surface_alt", "raised", "tile", "hover",
    "selection", "frame", "border", "border_inactive", "text", "text_bright",
    "dim", "muted", "subtle", "accent", "accent_deep", "accent_dark",
    "on_accent", "highlight", "secondary", "error",
]


def write_theme(folder: Path, name: str, accent: str = "#FF5FD7", **top) -> Path:
    folder.mkdir(parents=True)
    ui = {role: "#140D22" for role in ROLES} | {"accent": accent}
    data = {"version": 1, "name": name, "mode": "dark", "ui": ui} | top
    (folder / "colors.json").write_text(json.dumps(data))
    return folder


def test_own_look_unless_a_real_theme_is_set(monkeypatch, tmp_path):
    cases = {
        "missing": tmp_path / "nowhere",
        "genfukei": write_theme(tmp_path / "genfukei", "genfukei"),
        "future": write_theme(tmp_path / "future", "okibi", version=2),
        "broken": write_theme(tmp_path / "broken", "okibi", accent="ember"),
    }
    for folder in cases.values():
        monkeypatch.setenv("THEME_CURRENT", str(folder))
        assert desktop_theme() is None


def test_a_theme_swaps_the_palette_and_follows_a_switch(app, tmp_path):
    themes = tmp_path / "themes"
    link = tmp_path / "theme"   # THEME_CURRENT in the app fixture
    write_theme(themes / "genfukei", "genfukei")
    write_theme(themes / "tsuki-no-yume", "tsuki-no-yume", accent="#FF5FD7")

    def switch(name: str) -> None:
        link.unlink(missing_ok=True)
        link.symlink_to(themes / name)
        app._follow_desktop_theme()

    async def run():
        async with app.run_test() as pilot:
            assert app.theme == "textual-dark"
            switch("tsuki-no-yume")
            await pilot.pause()
            assert app.theme == "desktop-tsuki-no-yume"
            assert app.theme_variables["pt-accent"] == "#FF5FD7"
            switch("genfukei")
            await pilot.pause()
            assert app.theme == "textual-dark"
            assert app.theme_variables["pt-accent"] == DEFAULTS["pt-accent"]

    asyncio.run(run())
