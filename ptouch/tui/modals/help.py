from __future__ import annotations

from rich.cells import cell_len
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Input, Label, Static

# NBSP: textual strips a wrapped line's leading spaces, not these
INDENT = "  "

# (section, [(keys, what it does)]). An empty key makes the line prose:
# either a sentence introducing the section, or the tail of the entry
# above it when a description needs more than one line.
SECTIONS: list[tuple[str, list[tuple[str, str]]]] = [
    ("GLOBAL", [
        ("1 2 3 4", "focus Label / Options / History / Preview"),
        ("h l", "cycle panels · a panel can swallow them"),
        ("p", "print — opens the confirm dialog"),
        ("ctrl+p", "print from anywhere, insert mode included"),
        ("s", "insert a symbol"),
        ("f", "font picker"),
        ("i", "image picker, outside the editor"),
        ("r", "re-read tape info from the printer"),
        ("H", "search print history from anywhere"),
        ("?", "this cheat sheet"),
        ("q", "quit"),
    ]),
    ("LABEL EDITOR [1] · NORMAL MODE", [
        ("", "The panel opens here. h and l leave it, lazygit style."),
        ("i", "insert at the cursor"),
        ("a", "insert at the end of the line"),
        ("enter", "insert at the cursor"),
        ("j k · ↑ ↓", "select the line below / above"),
        ("+ = -", "font size for the selected line"),
        ("0", "that line back to auto size"),
        ("v", "edit all four lines in $EDITOR (nvim)"),
    ]),
    ("LABEL EDITOR [1] · INSERT MODE", [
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
        ("", "Half-blocks coloured from live tape info, so the shape"),
        ("", "on screen is the shape that prints."),
        ("b", "frame — off / thin / thick"),
        ("x", "inverted print, white on black"),
        ("t", "vertical text, for labels that hang"),
        ("n", "number every copy"),
        ("+ = -", "first number, when numbering is on"),
        ("enter", "print"),
    ]),
    ("PICKERS  (symbol, font, image, history)", [
        ("", "Search box on top, list or glyph grid below. Modal too:"),
        ("", "the search box is insert, the list is normal."),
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
        ("", "Type to filter. One character looks up a key, two or"),
        ("", "more search the descriptions as well."),
        ("pageup", "scroll up"),
        ("pagedown", "scroll down"),
        ("esc", "close"),
    ]),
    ("SETTINGS  (what each options row does)", [
        ("mode", "text label or image label"),
        ("font", "label font, any fontconfig family"),
        ("size", "global font px · auto fills the tape height"),
        ("lines", "force a 1-4 line layout · auto drops trailing"),
        ("", "empty lines"),
        ("pad", "blank tape (px) either side of the content"),
        ("copies", "identical prints in one run"),
        ("cutmark", "dashed mark where to cut — only useful with chain,"),
        ("", "which auto-cuts otherwise"),
        ("chain", "no feed-and-cut after the label: the next print"),
        ("", "continues on the same strip, saving the ~25mm blank"),
        ("", "leader every time. The last label stays inside until"),
        ("", "the next print or a feed — cut the strip by hand."),
        ("image", "source picture, thresholded to black and white"),
        ("split", "slice the image across 2-4 strips; stack them for"),
        ("", "a sign taller than the tape"),
    ]),
    ("PRINT EFFECTS  (what each preview toggle does)", [
        ("frame", "box border drawn around the label"),
        ("invert", "the whole label flips to white-on-black"),
        ("vertical", "chars rotated — reads top-to-bottom when the"),
        ("", "label hangs off a cable or a jar"),
        ("number", "per-copy counter for serial labels: put {n} in"),
        ("", "the text, else it is appended to the last line."),
        ("", "5 copies print 1,2,3,4,5 · + and - set the start."),
    ]),
]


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
    Whether an entry survives the filter.

    A single character is a key lookup, so typing "g" finds the jump-to-
    newest binding rather than every line containing the letter g.
    Anything longer is a plain substring search over key and description.
    """
    query = query.strip().lower()
    if not query:
        return True
    if len(query) == 1:
        return any(t.lower() == query for t in tokens(keys))
    return query in keys.lower() or query in description.lower()


def _kept(query: str, entries: list[tuple[str, str]]) -> list[tuple[str, str]]:
    """
    The entries of one section that survive the filter.

    Prose carries no key of its own, so it rides along with the entry
    above it and drops when that entry does. A section intro, which has
    no entry above it, only belongs in an unfiltered sheet.
    """
    if not query.strip():
        return list(entries)
    kept: list[tuple[str, str]] = []
    explaining = False
    for keys, text in entries:
        if keys:
            explaining = matches(query, keys, text)
        if explaining:
            kept.append((keys, text))
    return kept


def render(query: str = "") -> Text:
    """The cheat sheet, filtered to what matches."""
    blocks: list[Text] = []
    for title, entries in SECTIONS:
        kept = _kept(query, entries)
        if not kept:
            continue
        # Aligned per section, not globally: one long entry would
        # otherwise indent every key halfway across the dialog.
        width = max((cell_len(k) for k, _ in kept if k), default=0)
        block = Text(title, style="bold #e5813e")
        for keys, text in kept:
            block.append("\n" + INDENT)
            if keys:
                pad = " " * (width - cell_len(keys))
                block.append(keys + pad, style="#e5813e")
                block.append(f"  {text}")
            else:
                block.append(" " * (width + 2) + text, style="dim")
        blocks.append(block)
    if not blocks:
        return Text(f"nothing matches {query!r}", style="dim")
    return Text("\n\n").join(blocks)


class HelpModal(ModalScreen):
    BINDINGS = [
        Binding("escape", "cancel", "Close", show=False),
        Binding("pageup", "scroll_page(-1)", "Page up", show=False),
        Binding("pagedown", "scroll_page(1)", "Page down", show=False),
    ]

    def compose(self) -> ComposeResult:
        with Vertical(id="help-container"):
            yield Label(
                "ptouch keys · type to filter · esc close",
                id="modal-title",
            )
            yield Input(placeholder="search keys or actions", id="help-search")
            with VerticalScroll(id="help-body"):
                yield Static(render(), id="help-content")

    def on_mount(self) -> None:
        self.query_one("#help-search", Input).focus()

    def on_input_changed(self, event: Input.Changed) -> None:
        self.query_one("#help-content", Static).update(render(event.value))
        self.query_one("#help-body", VerticalScroll).scroll_home(animate=False)

    def action_scroll_page(self, sign: int) -> None:
        body = self.query_one("#help-body", VerticalScroll)
        page = body.container_size.height
        body.scroll_relative(y=sign * page, animate=False)

    def action_cancel(self) -> None:
        self.dismiss()
