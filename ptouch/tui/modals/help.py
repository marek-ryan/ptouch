"""
The cheat sheet: every binding as a titled card, with a search line
that filters them live.

Structured data rather than a block of prose. It can be filtered, a
test can assert that every binding the app declares actually appears
here, and the cards are dealt into balanced columns so a normal
terminal shows the whole sheet without scrolling.
"""

from __future__ import annotations

import textwrap

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Static

# (section, [(keys, what it does)]). An empty key makes the line prose,
# held as one paragraph so the card wraps it to whatever width its
# column ends up with.
SECTIONS: list[tuple[str, list[tuple[str, str]]]] = [
    ("GLOBAL", [
        ("1 2 3 4", "focus Label / Options / History / Preview"),
        ("h l", "cycle panels · a panel can swallow them"),
        ("tab", "next focusable widget · shift+tab goes back"),
        ("p", "print — opens the confirm dialog"),
        ("ctrl+p", "print from anywhere, insert mode included"),
        ("s", "insert a symbol"),
        ("f", "font picker"),
        ("i", "image picker, outside the editor"),
        ("r", "re-read tape info from the printer"),
        ("H", "search print history from anywhere"),
        ("?", "this cheat sheet"),
        ("q", "quit"),
        ("ctrl+q", "quit from anywhere, insert mode and modals too"),
    ]),
    ("LABEL [1] · NORMAL MODE", [
        ("", "The panel opens here. h and l leave it, lazygit style."),
        ("i", "insert at the cursor"),
        ("a", "insert at the end of the line"),
        ("enter", "insert at the cursor"),
        ("j k · ↑ ↓", "select the line below / above"),
        ("+ = -", "font size for the selected line"),
        ("0", "that line back to auto size"),
        ("v", "edit all four lines in $EDITOR (nvim)"),
    ]),
    ("LABEL [1] · INSERT MODE", [
        ("enter", "next line"),
        ("↑ ↓", "move between lines"),
        ("ctrl+s", "insert a symbol at the cursor"),
        ("ctrl+v", "edit all four lines in $EDITOR (nvim)"),
        ("esc", "back to normal mode"),
    ]),
    ("OPTIONS [2]", [
        ("j k · ↑ ↓", "move down / up"),
        ("+ = - · ← →", "adjust the selected value"),
        ("enter · space", "toggle a row, open a picker, reset it to auto"),
        ("a", "font size back to auto"),
    ]),
    ("HISTORY [3]", [
        ("j k", "move down / up"),
        ("g", "jump to the newest"),
        ("G", "jump to the oldest"),
        ("enter", "load the history entry, styling included"),
        ("d", "delete the history entry"),
        ("/", "fuzzy search the history — text, month, YYYY-MM"),
    ]),
    ("PREVIEW [4]", [
        ("", ("Half-blocks colored from live tape info, so the shape "
              "on screen is the shape that prints.")),
        ("b", "frame — off / thin / thick"),
        ("x", "inverted print, white on black"),
        ("t", "vertical text, for labels that hang"),
        ("n", "number every copy"),
        ("+ = -", "first number, when numbering is on"),
        ("enter", "print"),
    ]),
    ("PICKERS  (symbol, font, image, history)", [
        ("", ("Search box on top, list or glyph grid below. Modal too: "
              "the search box is insert, the list is normal.")),
        ("esc · jj", "search box → list"),
        ("tab · ↓", "search box → list"),
        ("i a · /", "back to the search box"),
        ("j k", "move down / up"),
        ("h l · ← →", "left / right in the symbol grid"),
        ("↑ ↓", "up / down in the symbol grid"),
        ("g G", "first / last glyph"),
        ("enter", "pick"),
        ("esc", "close the picker, from the list"),
    ]),
    ("PRINT CONFIRMATION", [
        ("y", "print it"),
        ("n", "cancel"),
        ("esc", "cancel"),
    ]),
    ("THIS CHEAT SHEET", [
        ("", ("Type to filter. One character looks up that key, two or "
              "more search the descriptions and the prose as well.")),
        ("pageup", "scroll the columns up"),
        ("pagedown", "scroll the columns down"),
        ("esc", "close"),
    ]),
    ("SETTINGS  (the options rows)", [
        ("mode", "text label or image label"),
        ("font", "label font, any fontconfig family"),
        ("size", "global font px · auto fills the tape height"),
        ("lines", ("force a 1-4 line layout · auto drops trailing "
                   "empty lines")),
        ("pad", "blank tape (px) either side of the content"),
        ("copies", "identical prints in one run"),
        ("cutmark", ("dashed mark where to cut — only useful with "
                     "chain, which auto-cuts otherwise")),
        ("chain", ("no feed-and-cut after the label: the next print "
                   "continues on the same strip, saving the ~25mm "
                   "blank leader every time. The last label stays "
                   "inside until the next print or a feed — cut the "
                   "strip by hand.")),
        ("image", "source picture, thresholded to black and white"),
        ("split", ("slice the image across 2-4 strips; stack them for "
                   "a sign taller than the tape")),
    ]),
    ("PRINT EFFECTS  (the preview toggles)", [
        ("frame", "box border drawn around the label"),
        ("invert", "the whole label flips to white-on-black"),
        ("vertical", ("chars rotated — reads top-to-bottom when the "
                      "label hangs off a cable or a jar")),
        ("number", ("per-copy counter for serial labels: put {n} in "
                    "the text, else it is appended to the last line. "
                    "5 copies print 1,2,3,4,5 · + and - set the "
                    "start.")),
    ]),
]

# A key should read as a physical key: light text on a raised block.
KEY_STYLE = "$pt-key on $pt-surface-alt"

# Narrowest a card can get before descriptions start wrapping badly.
CARD_WIDTH = 46
MAX_COLUMNS = 4


def tokens(keys: str) -> list[str]:
    """
    Split a key string into the individual keys it names.

    Separators only count when spaced, so "j k · ↑ ↓" is four keys while
    a bare "/" is the history search key and "ctrl+s" is one chord.
    Splitting on the bare characters documented "/" out of existence.
    """
    for separator in (" / ", " + ", " · "):
        keys = keys.replace(separator, " ")
    return [t for t in keys.split() if t]


def matches(query: str, keys: str, description: str) -> bool:
    """
    Whether a keyed entry survives the filter.

    A single character is a key lookup, and a case sensitive one: g
    jumps to the newest print and G to the oldest, and a case blind
    lookup returned both whichever you pressed. Anything longer is a
    plain substring search over the key and what it does.
    """
    query = query.strip()
    if not query:
        return True
    if len(query) == 1:
        return any(t == query for t in tokens(keys))
    query = query.lower()
    return query in keys.lower() or query in description.lower()


def matches_prose(query: str, text: str) -> bool:
    """
    Whether a prose line survives the filter.

    Prose has no key to look up, so a single character never keeps it.
    """
    query = query.strip()
    return len(query) > 1 and query.lower() in text.lower()


def filtered(query: str = "") -> list[tuple[str, list[tuple[str, str]]]]:
    """Sections and entries that survive the query, in order."""
    query = query.strip()
    if not query:
        return SECTIONS
    kept_sections = []
    for title, entries in SECTIONS:
        # Naming a section keeps all of it: "history" should show the
        # panel, not the three lines that happen to say the word.
        if len(query) > 1 and query.lower() in title.lower():
            kept_sections.append((title, entries))
            continue
        kept = [
            (keys, text) for keys, text in entries
            if (matches(query, keys, text) if keys
                else matches_prose(query, text))
        ]
        if kept:
            kept_sections.append((title, kept))
    return kept_sections


def card(entries: list[tuple[str, str]], width: int = 76) -> str:
    """
    One card's body: a key block, then what the key does.

    Wrapped here rather than left to the widget so that a description
    too long for the column continues under itself instead of falling
    back to the left edge and colliding with the next key.
    """
    # Keys align per card, not globally: the settings rows would
    # otherwise indent every keybinding halfway across the screen.
    keys_width = max((len(keys) for keys, _ in entries if keys), default=0)
    indent = keys_width + 4
    lines = []
    for keys, text in entries:
        if not keys:
            lines += [f"[dim]{line}[/dim]" for line in
                      textwrap.wrap(text, max(8, width))]
            continue
        body = textwrap.wrap(text, max(8, width - indent)) or [""]
        lines.append(f"[{KEY_STYLE}] {keys:<{keys_width}} [/]  {body[0]}")
        lines += [" " * indent + line for line in body[1:]]
    return "\n".join(lines)


def safe(query: str) -> str:
    """
    A query is user input going into markup.

    A stray bracket would be read as a tag: typing "a[/b]" raised
    MarkupError and took the whole app down.
    """
    return query.strip().replace("[", "\\[")


def empty(query: str) -> str:
    """What to show when the filter matches nothing."""
    line = f'[dim]nothing matches "{safe(query)}"[/dim]'
    if len(query.strip()) == 1:
        line += (
            "\n[dim]a single character is looked up as a key; "
            "type a word to search what keys do[/dim]"
        )
    return line


def render(query: str = "") -> str:
    """The whole sheet as one markup block."""
    sections = filtered(query)
    if not sections:
        return empty(query)
    return "\n\n".join(
        f"[bold]{title}[/bold]\n{card(entries)}"
        for title, entries in sections
    )


def binding_count(query: str = "") -> int:
    """How many keys the sheet documents, or how many the query keeps."""
    return sum(
        1 for _, entries in filtered(query) for keys, _ in entries if keys
    )


def columns_for(width: int) -> int:
    """How many card columns fit across a terminal this wide."""
    return max(1, min(MAX_COLUMNS, width // CARD_WIDTH))


def card_height(entries: list[tuple[str, str]], width: int) -> int:
    """
    How many rows a card takes at this width, border and margin in.

    Counting entries instead undercounts badly in a narrow column,
    where nearly every description wraps, and the deal comes out
    lopsided just where the space is tightest.
    """
    return card(entries, width).count("\n") + 4


def card_width(screen: int, count: int) -> int:
    """
    The text width inside a card, given the screen and column count.

    The dialog's own padding, then per column: its padding, the card
    border and the card padding. Close enough to deal by; each card
    re-wraps itself to its real width once the layout has run.
    """
    return max(8, (screen - 2) // max(1, count) - 5)


def distribute(
    sections: list[tuple[str, list[tuple[str, str]]]],
    count: int,
    width: int = 44,
) -> list[list[tuple[str, list[tuple[str, str]]]]]:
    """
    Deal the cards into columns, tallest first, each to the shortest
    column so far, then put each column back into reading order.

    Keeps the columns level, which is what removes the scrolling: a
    strict grid would size every row to its tallest card and push the
    bottom row off the screen. Dealing in section order instead leaves
    whichever column drew the long cards overflowing while its
    neighbour sits half empty.
    """
    columns: list[list] = [[] for _ in range(count)]
    heights = [0] * count
    ordered = sorted(
        enumerate(sections), key=lambda s: -card_height(s[1][1], width)
    )
    for index, (title, entries) in ordered:
        shortest = heights.index(min(heights))
        columns[shortest].append((index, title, entries))
        heights[shortest] += card_height(entries, width)
    # Columns come back in section order too, so GLOBAL stays top left
    # however the dealing worked out. Empty ones are kept: they hold
    # their width, so filtering down to one card leaves it the size it
    # was rather than stretching it across the screen.
    columns = [sorted(column) for column in columns]
    columns.sort(key=lambda column: column[0][0] if column else len(sections))
    return [
        [(title, entries) for _, title, entries in column]
        for column in columns
    ]


class Card(Static):
    """
    One section of the sheet.

    Re-wraps itself once it knows how wide it ended up. Guessing the
    width from the screen ahead of layout was always a column or two
    out, and Textual then wrapped the wrapped text back to the left
    edge, which is exactly the collision the hanging indent avoids.
    """

    def __init__(self, title: str, entries: list[tuple[str, str]]) -> None:
        super().__init__()
        self.entries = entries
        self.border_title = title

    def on_mount(self) -> None:
        self.refit()

    def on_resize(self) -> None:
        self.refit()

    def refit(self) -> None:
        self.update(card(self.entries, max(8, self.content_size.width)))


class HelpModal(ModalScreen):
    BINDINGS = [
        Binding("escape", "cancel", "Close", show=False),
        Binding("pageup", "scroll_page(-1)", "Page up", show=False),
        Binding("pagedown", "scroll_page(1)", "Page down", show=False),
    ]

    def __init__(self) -> None:
        super().__init__()
        self._columns = 0

    def compose(self) -> ComposeResult:
        with Vertical(id="help-dialog"):
            with Horizontal(id="help-head"):
                yield Static("KEYBOARD SHORTCUTS", id="help-title")
                yield Static("esc — close", id="help-close")
            with Horizontal(id="help-searchrow"):
                yield Input(
                    placeholder="search a key or a word, e.g. j, ctrl, tape",
                    id="help-search",
                )
                yield Static(f"{binding_count()} bindings", id="help-count")
            yield Horizontal(id="help-grid")

    async def on_mount(self) -> None:
        await self.draw("")
        self.query_one("#help-search", Input).focus()

    async def on_resize(self) -> None:
        # Only when the column count actually changes: every other
        # resize leaves the same layout and redrawing would flicker.
        if self.is_mounted and columns_for(self.size.width) != self._columns:
            await self.draw(self.query_one("#help-search", Input).value)

    async def on_input_changed(self, event: Input.Changed) -> None:
        await self.draw(event.value)

    async def draw(self, query: str) -> None:
        total = binding_count()
        shown = binding_count(query)
        self.query_one("#help-count", Static).update(
            f"{shown} bindings" if shown == total
            else f"{shown} of {total} bindings"
        )
        grid = self.query_one("#help-grid", Horizontal)
        # Awaited: mounting before the old cards are gone collides on
        # the ids and raises.
        await grid.remove_children()
        sections = filtered(query)
        if not sections:
            grid.mount(Static(empty(query), id="help-empty"))
            return
        self._columns = columns_for(self.size.width)
        width = card_width(self.size.width, self._columns)
        for group in distribute(sections, self._columns, width):
            grid.mount(Vertical(
                *(Card(title, entries) for title, entries in group),
                classes="help-col",
            ))

    def action_scroll_page(self, sign: int) -> None:
        # Every column together: they are separate scrollables, and the
        # search box holds focus, so there is no "current" one.
        for column in self.query(".help-col"):
            column.scroll_relative(
                y=sign * column.container_size.height, animate=False
            )

    def action_cancel(self) -> None:
        self.dismiss()
