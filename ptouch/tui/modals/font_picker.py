from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Label, ListItem, ListView

from ptouch import fonts
from ptouch.tui.utils import rank_matches


class FontPickerModal(ModalScreen[str | None]):
    BINDINGS = [
        ("escape", "cancel", "Cancel"),
        Binding("down", "list_down", "Down", show=False),
        Binding("up", "list_up", "Up", show=False),
    ]

    def __init__(self, current: str = "", **kwargs) -> None:
        super().__init__(**kwargs)
        self._current = current
        self._families = fonts.list_families()
        self._shown: list[str] = []

    def compose(self) -> ComposeResult:
        with Vertical(id="modal-container"):
            yield Label("Font", id="modal-title")
            yield Input(placeholder="fuzzy search fonts...", id="search")
            yield ListView(id="results")

    def on_mount(self) -> None:
        self.query_one("#search", Input).focus()
        self._refill("")

    def _refill(self, query: str) -> None:
        self._shown = rank_matches(query, self._families)
        lv = self.query_one("#results", ListView)
        lv.clear()
        for family in self._shown:
            marker = " ◄" if family == self._current else ""
            lv.append(ListItem(Label(family + marker)))

    def on_input_changed(self, event: Input.Changed) -> None:
        self._refill(event.value)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self._pick()

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        self._pick()

    def _pick(self) -> None:
        lv = self.query_one("#results", ListView)
        idx = lv.index or 0
        if self._shown:
            self.dismiss(self._shown[idx])

    def action_list_down(self) -> None:
        self.query_one("#results", ListView).action_cursor_down()

    def action_list_up(self) -> None:
        self.query_one("#results", ListView).action_cursor_up()

    def action_cancel(self) -> None:
        self.dismiss(None)
