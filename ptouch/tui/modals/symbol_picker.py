from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Label, Static

from ptouch import fonts
from ptouch.symbols import load_symbols
from ptouch.tui.modals.picker import SearchInput
from ptouch.tui.panels.preview import halfblocks
from ptouch.tui.utils import fuzzy

MAX_GLYPHS = 1000
CELL_W = 6
PREVIEW_PX = 24


def render_glyph(char: str, font_family: str) -> Image.Image | None:
    """Rasterize one glyph for the large half-block preview."""
    path = fonts.resolve(font_family)
    if not path:
        return None
    font = ImageFont.truetype(path, PREVIEW_PX)
    left, top, right, bottom = font.getbbox(char)
    if right <= left or bottom <= top:
        return None
    img = Image.new("L", (right - left + 4, bottom - top + 4), 255)
    ImageDraw.Draw(img).text((2 - left, 2 - top), char, font=font, fill=0)
    return img


class SymbolGrid(Static, can_focus=True):
    BINDINGS = [
        Binding("k", "move(0, -1)", "Up", show=False),
        Binding("j", "move(0, 1)", "Down", show=False),
        Binding("h", "move(-1, 0)", "Left", show=False),
        Binding("l", "move(1, 0)", "Right", show=False),
        Binding("up", "move(0, -1)", "Up", show=False),
        Binding("down", "move(0, 1)", "Down", show=False),
        Binding("left", "move(-1, 0)", "Left", show=False),
        Binding("right", "move(1, 0)", "Right", show=False),
        Binding("g", "jump(0)", "Top", show=False),
        Binding("G", "jump(-1)", "Bottom", show=False),
        Binding("enter", "pick", "Insert", show=False),
        Binding("slash", "to_search", "Search", show=False),
        Binding("i", "to_search", "Search", show=False),
        Binding("a", "to_search", "Search", show=False),
    ]

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._all = load_symbols()
        self._filtered: list[tuple[str, str]] = self._all[:MAX_GLYPHS]
        self._cursor = 0

    # ── Filtering ─────────────────────────────────────────────────────────

    def set_filter(self, query: str) -> None:
        if not query:
            self._filtered = self._all[:MAX_GLYPHS]
        else:
            q = query.lower()
            exact = [(n, c) for n, c in self._all if q in n]
            loose = [(n, c) for n, c in self._all if q not in n and fuzzy(q, n)]
            self._filtered = (exact + loose)[:MAX_GLYPHS]
        self._cursor = 0
        self.refresh_view()

    def selected(self) -> tuple[str, str] | None:
        if not self._filtered:
            return None
        return self._filtered[self._cursor]

    # ── Rendering ─────────────────────────────────────────────────────────

    def _cols(self) -> int:
        return max(self.content_size.width // CELL_W, 1)

    def refresh_view(self) -> None:
        if not self._filtered:
            self.update(Text(" no matches", style="dim"))
            self._name_line()
            return
        cols = self._cols()
        rows_visible = max(self.content_size.height, 1)
        cursor_row = self._cursor // cols
        total_rows = (len(self._filtered) + cols - 1) // cols
        start_row = max(min(cursor_row - rows_visible // 2, total_rows - rows_visible), 0)
        colors = self.app.theme_variables
        cursor = f"bold {colors['pt-cursor-text']} on {colors['pt-accent']}"
        out = Text()
        for row in range(start_row, min(start_row + rows_visible, total_rows)):
            for col in range(cols):
                idx = row * cols + col
                if idx >= len(self._filtered):
                    break
                _, char = self._filtered[idx]
                if idx == self._cursor:
                    out.append(f"  {char}   ", style=cursor)
                else:
                    out.append(f"  {char}   ")
            if row < min(start_row + rows_visible, total_rows) - 1:
                out.append("\n")
        self.update(out)
        self._name_line()

    def _name_line(self) -> None:
        label = self.screen.query_one("#symbol-name", Static)
        big = self.screen.query_one("#symbol-preview", Static)
        sel = self.selected()
        if sel is None:
            label.update(Text("", style="dim"))
            big.update("")
            return
        name, char = sel
        colors = self.app.theme_variables
        label.update(
            Text.assemble(
                (name, colors["pt-accent"]),
                (f" · U+{ord(char):04X} · {len(self._filtered)} matches", "dim"),
            )
        )
        img = render_glyph(char, self.app.cfg.symbol_font)
        if img is None:
            big.update("")
        else:
            big.update(
                halfblocks(img, 48, PREVIEW_PX // 2 + 2, colors["pt-surface"], colors["pt-accent"])
            )

    def on_resize(self) -> None:
        self.refresh_view()

    # ── Actions ───────────────────────────────────────────────────────────

    def action_move(self, dx: int, dy: int) -> None:
        if not self._filtered:
            return
        idx = self._cursor + dx + dy * self._cols()
        self._cursor = min(max(idx, 0), len(self._filtered) - 1)
        self.refresh_view()

    def action_jump(self, idx: int) -> None:
        self._cursor = idx % len(self._filtered) if self._filtered else 0
        self.refresh_view()

    def action_pick(self) -> None:
        sel = self.selected()
        if sel is not None:
            self.screen.dismiss(sel[1])

    def action_to_search(self) -> None:
        self.screen.focus_search()


class SymbolPickerModal(ModalScreen[str | None]):
    BINDINGS = [("escape", "cancel", "Cancel")]

    def compose(self) -> ComposeResult:
        with Vertical(id="symbol-container"):
            yield Label("Insert symbol", id="modal-title")
            yield SearchInput(placeholder="search glyphs · esc or jj for grid...", id="search")
            yield SymbolGrid(id="symbol-grid")
            yield Static(id="symbol-preview")
            yield Static(id="symbol-name")

    def on_mount(self) -> None:
        grid = self.query_one("#symbol-grid", SymbolGrid)
        self.app.theme_changed_signal.subscribe(self, lambda _: grid.refresh_view())
        self.focus_search()
        grid.refresh_view()

    def focus_search(self) -> None:
        self.query_one("#search", Input).focus()

    def focus_normal(self) -> None:
        self.query_one("#symbol-grid", SymbolGrid).focus()

    def on_input_changed(self, event: Input.Changed) -> None:
        self.query_one("#symbol-grid", SymbolGrid).set_filter(event.value)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        grid = self.query_one("#symbol-grid", SymbolGrid)
        sel = grid.selected()
        if sel is not None:
            self.dismiss(sel[1])

    def action_cancel(self) -> None:
        self.dismiss(None)
