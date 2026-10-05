from __future__ import annotations

import time

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Label, ListItem, ListView

from ptouch.tui.utils import fuzzy

JJ_WINDOW = 0.35

# display shown in the list, haystack searched, value returned on pick
Item = tuple[str, str, object]


class SearchInput(Input):
    """Search box with vim modes: escape or a quick jj drops to the list/grid."""

    BINDINGS = [
        Binding("escape", "to_normal", "Normal", show=False),
        Binding("down", "to_normal", "Normal", show=False),
        Binding("tab", "to_normal", "Normal", show=False),
    ]

    def __init__(self, **kwargs) -> None:
        super().__init__(select_on_focus=False, **kwargs)
        self._last_j = 0.0

    def action_to_normal(self) -> None:
        self.screen.focus_normal()

    def on_key(self, event) -> None:
        if event.character == "j":
            now = time.monotonic()
            if now - self._last_j < JJ_WINDOW:
                # second j of a quick jj: scrub the typed j and leave insert
                if self.value.endswith("jj"):
                    self.value = self.value[:-2]
                elif self.value.endswith("j"):
                    self.value = self.value[:-1]
                self._last_j = 0.0
                event.prevent_default()
                event.stop()
                self.screen.focus_normal()
                return
            self._last_j = now


class PickerList(ListView):
    """Normal-mode list: j/k move, i/a back to search, escape closes the modal."""

    BINDINGS = [
        Binding("j", "cursor_down", "Down", show=False),
        Binding("k", "cursor_up", "Up", show=False),
        Binding("i", "to_search", "Search", show=False),
        Binding("a", "to_search", "Search", show=False),
        Binding("slash", "to_search", "Search", show=False),
        Binding("escape", "close_picker", "Close", show=False),
    ]

    def action_to_search(self) -> None:
        self.screen.focus_search()

    def action_close_picker(self) -> None:
        self.screen.dismiss(None)


class FuzzyPickerModal(ModalScreen[object]):
    """Input + list picker; subclasses supply title and items."""

    BINDINGS = [("escape", "cancel", "Cancel")]

    def __init__(self, title: str, items: list[Item], placeholder: str = "fuzzy search...", **kwargs) -> None:
        super().__init__(**kwargs)
        self._title = title
        self._items = items
        self._placeholder = placeholder
        self._shown: list[Item] = []

    def compose(self) -> ComposeResult:
        with Vertical(id="modal-container"):
            yield Label(self._title, id="modal-title")
            yield SearchInput(placeholder=self._placeholder, id="search")
            yield PickerList(id="results")

    def on_mount(self) -> None:
        self.focus_search()
        self._refill("")

    def focus_search(self) -> None:
        self.query_one("#search", Input).focus()

    def focus_normal(self) -> None:
        self.query_one("#results", PickerList).focus()

    def _refill(self, query: str) -> None:
        q = query.lower()
        if not q:
            matched = self._items
        else:
            exact = [it for it in self._items if q in it[1].lower()]
            loose = [
                it for it in self._items if q not in it[1].lower() and fuzzy(q, it[1])
            ]
            matched = exact + loose
        self._shown = matched[:50]
        lv = self.query_one("#results", PickerList)
        lv.clear()
        for display, _, _ in self._shown:
            lv.append(ListItem(Label(display, markup=False)))

    def on_input_changed(self, event: Input.Changed) -> None:
        self._refill(event.value)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self._pick()

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        self._pick()

    def _pick(self) -> None:
        if self._shown:
            idx = self.query_one("#results", PickerList).index or 0
            self.dismiss(self._shown[idx][2])

    def action_cancel(self) -> None:
        self.dismiss(None)
