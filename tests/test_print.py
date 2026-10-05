from __future__ import annotations

import asyncio
import os
import time
from pathlib import Path

from PIL import Image

from ptouch import db
from ptouch.tui.modals.confirm_print import ConfirmPrintModal


def recorder(sent: list, delay: float = 0.0):
    """A printer stand-in that notes what it got and whether the file was there."""

    def send(path, copies=1, cutmark=False, chain=False):
        if delay:
            time.sleep(delay)
        sent.append((path, Path(path).exists(), Image.open(path).size))
        return True, "printed"

    return send


def test_markup_in_a_label_reaches_the_dialog_as_plain_text(app):
    async def run():
        async with app.run_test() as pilot:
            app.spec.lines = ["[/b] shelf [2]", "", "", ""]
            app.action_print_label()
            await pilot.pause()
            assert isinstance(app.screen, ConfirmPrintModal)
            shown = [str(label.render()) for label in app.screen.query("Label")]
            assert "[/b] shelf [2]" in shown

    asyncio.run(run())


def test_the_label_is_recorded_as_confirmed_even_if_edited_mid_print(app):
    sent: list = []
    app._send = recorder(sent, delay=0.3)

    async def run():
        async with app.run_test() as pilot:
            app.spec.lines = ["Pantry", "", "", ""]
            app._on_print_confirmed(True)
            app.spec.lines = ["typed while printing", "", "", ""]
            await pilot.pause(0.8)

    asyncio.run(run())
    assert len(sent) == 1
    assert db.recent_entries()[0]["lines"] == ["Pantry"]


def test_the_temp_png_is_gone_after_printing(app):
    sent: list = []
    app._send = recorder(sent)

    async def run():
        async with app.run_test() as pilot:
            app.spec.lines = ["Spices", "", "", ""]
            app._on_print_confirmed(True)
            await pilot.pause(0.5)

    asyncio.run(run())
    path, existed, _ = sent[0]
    assert existed and not os.path.exists(path)
