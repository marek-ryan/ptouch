from __future__ import annotations

import asyncio

from textual.binding import Binding
from textual.widgets import Static

from ptouch.tui.app import PtouchApp
from ptouch.tui.modals.confirm_print import ConfirmPrintModal
from ptouch.tui.modals.help import SECTIONS, HelpModal, render, tokens
from ptouch.tui.modals.picker import FuzzyPickerModal, PickerList, SearchInput
from ptouch.tui.modals.symbol_picker import SymbolGrid, SymbolPickerModal
from ptouch.tui.panels.editor import EditorPanel, LabelInput
from ptouch.tui.panels.history import HistoryPanel
from ptouch.tui.panels.options import OptionsPanel
from ptouch.tui.panels.preview import PreviewPanel

WIDGETS = [
    PtouchApp, EditorPanel, LabelInput, OptionsPanel, HistoryPanel,
    PreviewPanel, FuzzyPickerModal, SearchInput, PickerList,
    SymbolPickerModal, SymbolGrid, ConfirmPrintModal, HelpModal,
]

# textual's key names against the way the sheet writes them
PRETTY = {
    "question_mark": "?", "slash": "/", "plus": "+", "equal": "=",
    "minus": "-", "escape": "esc", "up": "↑", "down": "↓",
    "left": "←", "right": "→",
}


def declared_keys(widget) -> list[str]:
    """Every key a widget binds, whether declared as Binding or tuple."""
    keys = []
    for binding in widget.BINDINGS:
        key = binding.key if isinstance(binding, Binding) else binding[0]
        keys.extend(part.strip() for part in key.split(","))
    return keys


def section(plain: str, title: str) -> list[str]:
    """The entry lines of one section of a rendered sheet."""
    for block in plain.split("\n\n"):
        if block.startswith(title):
            return block.splitlines()[1:]
    raise AssertionError(f"no section titled {title!r}")


def column(lines: list[str], needle: str) -> int:
    for line in lines:
        if needle in line:
            return line.index(needle)
    raise AssertionError(f"{needle!r} is not in that section")


def sheet(app: PtouchApp) -> str:
    return str(app.screen.query_one("#help-content", Static).content)


def test_the_sheet_documents_every_declared_binding():
    # A key that exists but is undocumented is a key nobody finds.
    documented = {
        t.lower()
        for _, entries in SECTIONS
        for keys, _ in entries
        for t in tokens(keys)
    }
    for widget in WIDGETS:
        for key in declared_keys(widget):
            shown = PRETTY.get(key, key)
            assert shown.lower() in documented, (
                f"{widget.__name__} binds {key} but the cheat sheet "
                "never mentions it"
            )
    # These three are handled in on_key, so they are in no BINDINGS list.
    assert {"h", "l", "jj"} <= documented


def test_a_single_character_search_looks_up_a_key():
    out = render("g").plain
    assert "jump to the newest" in out
    # and not every description that merely contains the letter g
    assert "toggle a row" not in out


def test_a_longer_search_matches_words_too():
    out = render("symbol").plain
    assert "insert a symbol" in out
    assert "quit" not in out


def test_a_bare_slash_stays_its_own_key():
    # Splitting keys on a bare "/" left the search key with no tokens.
    out = render("/").plain
    assert "fuzzy search" in out
    assert "back to the search box" in out


def test_an_unfiltered_sheet_keeps_the_prose():
    out = render().plain
    assert "lazygit style" in out
    assert "GLOBAL" in out and "PRINT EFFECTS" in out


def test_prose_drops_with_the_entry_it_explains():
    out = render("split").plain
    assert "a sign taller than the tape" in out
    assert "which auto-cuts otherwise" not in out


def test_a_search_with_no_hits_says_so():
    assert "nothing matches" in render("zzzzzz").plain


def test_key_columns_align_per_section():
    plain = render().plain
    options = section(plain, "OPTIONS")
    preview = section(plain, "PREVIEW")
    assert column(options, "move down / up") == column(
        options, "font size back to auto"
    )
    # the widest key in one section must not indent another
    assert column(preview, "number every copy") < column(
        options, "move down / up"
    )


def test_the_sheet_opens_and_closes(app: PtouchApp):
    async def scenario() -> None:
        async with app.run_test(size=(120, 44)) as pilot:
            await pilot.pause()
            await pilot.press("question_mark")
            await pilot.pause()
            assert isinstance(app.screen, HelpModal)
            assert "GLOBAL" in sheet(app)
            await pilot.press("escape")
            await pilot.pause()
            assert not isinstance(app.screen, HelpModal)

    asyncio.run(scenario())


def test_typing_filters_the_sheet_live(app: PtouchApp):
    async def scenario() -> None:
        async with app.run_test(size=(120, 44)) as pilot:
            await pilot.pause()
            await pilot.press("question_mark")
            await pilot.pause()
            # one keystroke, no submit — and q no longer closes the sheet
            await pilot.press("q")
            await pilot.pause()
            assert isinstance(app.screen, HelpModal)
            assert "quit" in sheet(app)
            assert "font picker" not in sheet(app)
            await pilot.press("backspace")
            for char in "invert":
                await pilot.press(char)
            await pilot.pause()
            shown = sheet(app)
            assert "white-on-black" in shown
            assert "GLOBAL" not in shown

    asyncio.run(scenario())
