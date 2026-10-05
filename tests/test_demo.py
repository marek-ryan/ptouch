from __future__ import annotations

import asyncio
import shutil

from ptouch import config, db, demo
from ptouch.tui import app as app_module


def test_the_demo_stays_inside_its_own_folder(monkeypatch, tmp_path):
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    # Registered so monkeypatch puts back whatever prepare() overwrites.
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home / ".config"))
    monkeypatch.setenv("XDG_DATA_HOME", str(home / ".local" / "share"))
    monkeypatch.setattr(app_module, "print_image", _never_print)
    monkeypatch.setattr(app_module, "query_info", _never_print)

    root = demo.prepare()
    try:
        assert config.get_config_path().is_relative_to(root)
        assert db.get_db_path().is_relative_to(root)
        assert config.load_config().image_dirs == [str(root / "images")]
        assert len(db.recent_entries()) == 7

        app = app_module.PtouchApp(demo_root=root)

        async def run():
            async with app.run_test() as pilot:
                await pilot.pause(0.3)
                assert app.tape == demo.TAPE
                app.spec.lines = ["Batteries", "", "", ""]
                app._on_print_confirmed(True)
                await pilot.pause(0.5)

        asyncio.run(run())
        assert [p.name for p in (root / "prints").iterdir()] == ["label-1.png"]
        assert not home.exists()   # nothing written to the real config or data dirs
    finally:
        shutil.rmtree(root)


def _never_print(*args, **kwargs):
    raise AssertionError("the demo reached for the printer")
