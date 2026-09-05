from __future__ import annotations

import asyncio

from textual.binding import Binding
from textual.content import Content
from textual.widgets import Input, Static

from ptouch.tui import app as app_module
from ptouch.tui.app import PtouchApp
from ptouch.tui.modals.confirm_print import ConfirmPrintModal
from ptouch.tui.modals.help import (
    SECTIONS,
    Card,
    HelpModal,
    binding_count,
    card,
    card_height,
    card_width,
    columns_for,
    distribute,
    filtered,
    render,
    tokens,
)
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


def cards(screen) -> dict[str, str]:
    """The rendered cards of an open sheet, by section title."""
    return {
        c.border_title: str(c.content)
        for c in screen.query(Card).results(Static)
    }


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
    # And these come from textual itself, which makes them no less real.
    assert {"tab", "ctrl+q"} <= documented


def test_a_single_character_search_looks_up_a_key():
    out = render("g")
    assert "jump to the newest" in out
    # and not every description that merely contains the letter g
    assert "toggle a row" not in out


def test_a_single_character_search_tells_upper_from_lower():
    # g jumps to the newest print and G to the oldest. A case blind
    # lookup returned both whichever one you pressed.
    assert "jump to the oldest" not in render("g")
    assert "jump to the oldest" in render("G")
    assert "jump to the newest" not in render("G")


def test_a_longer_search_matches_words_too():
    out = render("symbol")
    assert "insert a symbol" in out
    assert "quit" not in out


def test_a_bare_slash_stays_its_own_key():
    # Splitting keys on a bare "/" left the search key with no tokens.
    out = render("/")
    assert "fuzzy search" in out
    assert "back to the search box" in out


def test_an_unfiltered_sheet_keeps_the_prose():
    out = render()
    assert "lazygit style" in out
    assert "GLOBAL" in out and "PRINT EFFECTS" in out


def test_prose_is_searchable_too():
    # The prose paragraphs used to be invisible to the filter.
    assert "Half-blocks coloured" in render("half-blocks")
    assert "lazygit style" in render("lazygit")


def test_searching_a_section_name_keeps_the_whole_section():
    found = dict(filtered("settings"))
    section = next(v for k, v in found.items() if k.startswith("SETTINGS"))
    assert len(section) == 10


def test_a_search_with_no_hits_says_so():
    assert "nothing matches" in render("zzzzzz")
    # one character that hits nothing gets told why
    assert "looked up as a key" in render("Z")
    assert "looked up as a key" not in render("zzzzzz")


def test_a_bracket_in_the_query_does_not_break_the_markup():
    # The query is user input interpolated into a markup string. Typing
    # "a[/b]" raised MarkupError and took the whole app down.
    for query in ("a[/b]", "[/]", "[bold]x", "[", "]["):
        Content.from_markup(render(query))


def test_a_description_wraps_under_itself():
    entries = [("ctrl+p", "print from anywhere, insert mode included")]
    lines = card(entries, 30).splitlines()
    assert len(lines) > 1
    # keys_width + 4: one space either side of the chip, two after it
    assert all(line.startswith(" " * 10) for line in lines[1:])
    assert not lines[1].startswith(" " * 11)


def test_key_columns_align_per_section():
    # The settings rows are wide keys; they must not indent the panels.
    narrow = card(dict(SECTIONS)["HISTORY [3]"], 60).splitlines()
    wide = card(dict(SECTIONS)["SETTINGS  (the options rows)"], 60)
    assert narrow[0].index("move down / up") < wide.index("text label")


def test_a_card_gets_taller_as_its_column_narrows():
    entries = dict(SECTIONS)["GLOBAL"]
    assert card_height(entries, 20) > card_height(entries, 60)
    # border, title and margin on top of the wrapped body
    assert card_height(entries, 200) == len(entries) + 3


def test_the_sheet_deals_into_balanced_columns():
    assert columns_for(200) == 4
    assert columns_for(138) == 3
    assert columns_for(100) == 2
    assert columns_for(40) == 1
    for screen, count in ((200, 4), (160, 3), (138, 3), (100, 2)):
        width = card_width(screen, count)
        columns = distribute(SECTIONS, count, width)
        assert sum(len(c) for c in columns) == len(SECTIONS)
        # Weighing a card by its wrapped height, not its entry count,
        # is what keeps the deal level in a narrow column where nearly
        # every description runs onto a second line.
        heights = [sum(card_height(e, width) for _, e in c) for c in columns]
        tallest = max(card_height(e, width) for _, e in SECTIONS)
        assert max(heights) - min(heights) <= tallest


def test_the_first_column_starts_with_the_first_section():
    for count in (1, 2, 3, 4):
        columns = distribute(SECTIONS, count)
        assert columns[0][0][0] == SECTIONS[0][0]


def test_filtering_leaves_the_cards_the_width_they_were():
    # One match should not stretch across the screen, so the empty
    # columns stay in the layout holding their share of it.
    columns = distribute(filtered("cycle"), 4)
    assert len(columns) == 4
    assert sum(len(c) for c in columns) == 1


def test_the_count_follows_the_filter():
    assert binding_count("settings") == 10
    assert binding_count("cycle") == 1
    assert binding_count() > binding_count("settings")


def test_the_sheet_opens_and_closes(app: PtouchApp):
    async def scenario() -> None:
        async with app.run_test(size=(200, 48)) as pilot:
            await pilot.pause()
            await pilot.press("question_mark")
            await pilot.pause()
            assert isinstance(app.screen, HelpModal)
            assert "GLOBAL" in cards(app.screen)
            await pilot.press("escape")
            await pilot.pause()
            assert not isinstance(app.screen, HelpModal)

    asyncio.run(scenario())


def test_the_sheet_lays_out_as_cards(app: PtouchApp):
    async def scenario() -> None:
        async with app.run_test(size=(200, 48)) as pilot:
            await pilot.pause()
            await pilot.press("question_mark")
            await pilot.pause()
            screen = app.screen
            assert len(screen.query(".help-col")) == 4
            assert set(cards(screen)) == {t for t, _ in SECTIONS}
            # Nothing is hidden behind a scrollbar at this size.
            for column in screen.query(".help-col"):
                assert column.virtual_size.height <= column.size.height
            # The dealt width has to track the stylesheet, or the deal
            # is done against a card of the wrong size.
            guess = card_width(200, 4)
            for c in screen.query(Card):
                assert abs(c.content_size.width - guess) <= 1
            count = screen.query_one("#help-count", Static)
            assert str(count.content) == f"{binding_count()} bindings"

            screen.query_one("#help-search", Input).value = "zzzzzz"
            await pilot.pause()
            assert not screen.query(Card)
            assert screen.query("#help-empty")

    asyncio.run(scenario())


def test_the_columns_stay_level_on_a_screen_too_small_for_the_sheet(
    app: PtouchApp,
):
    # 70 bindings do not fit three columns of 41 rows however they are
    # dealt, so the promise here is a level deal and per-column scroll,
    # not a sheet that fits. Lopsided columns were the real bug: one
    # scrolled for 23 rows while its neighbour sat empty.
    async def scenario() -> None:
        sizes = ((160, 44), (138, 40))
        # a fresh app per size: run_test does not take a second run
        for instance, size in zip((app, app_module.PtouchApp()), sizes):
            async with instance.run_test(size=size) as pilot:
                await pilot.pause()
                await pilot.press("question_mark")
                await pilot.pause()
                screen = instance.screen
                columns = list(screen.query(".help-col"))
                heights = [c.virtual_size.height for c in columns]
                width = card_width(size[0], len(columns))
                tallest = max(card_height(e, width) for _, e in SECTIONS)
                assert max(heights) - min(heights) <= tallest

    asyncio.run(scenario())


def test_typing_filters_the_sheet_live(app: PtouchApp):
    async def scenario() -> None:
        async with app.run_test(size=(200, 48)) as pilot:
            await pilot.pause()
            await pilot.press("question_mark")
            await pilot.pause()
            screen = app.screen
            # one keystroke, no submit — and q no longer closes the sheet
            await pilot.press("q")
            await pilot.pause()
            assert isinstance(app.screen, HelpModal)
            shown = cards(screen)
            assert set(shown) == {"GLOBAL"}
            assert "quit" in shown["GLOBAL"]
            assert "font picker" not in shown["GLOBAL"]
            count = screen.query_one("#help-count", Static)
            assert str(count.content) == f"1 of {binding_count()} bindings"

            await pilot.press("backspace")
            for char in "invert":
                await pilot.press(char)
            await pilot.pause()
            shown = cards(screen)
            effects = next(t for t in shown if t.startswith("PRINT EFFECTS"))
            assert "the whole label flips" in shown[effects]
            assert "GLOBAL" not in shown

    asyncio.run(scenario())


def test_a_bracket_typed_into_the_search_box_does_not_crash(app: PtouchApp):
    async def scenario() -> None:
        async with app.run_test(size=(200, 48)) as pilot:
            await pilot.pause()
            await pilot.press("question_mark")
            await pilot.pause()
            screen = app.screen
            for query in ("a[/b]", "[/]", "[bold]x", "["):
                screen.query_one("#help-search", Input).value = query
                await pilot.pause()
            assert isinstance(app.screen, HelpModal)

    asyncio.run(scenario())
