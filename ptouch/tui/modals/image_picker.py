from __future__ import annotations

from pathlib import Path

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Label, ListItem, ListView

from ptouch.tui.utils import rank_matches

EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}
MAX_FILES = 5000


def scan_images(dirs: list[str]) -> list[str]:
    found: list[str] = []
    for d in dirs:
        root = Path(d).expanduser()
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if path.suffix.lower() in EXTENSIONS and path.is_file():
                found.append(str(path))
                if len(found) >= MAX_FILES:
                    return sorted(found)
    return sorted(found)


class ImagePickerModal(ModalScreen[str | None]):
    BINDINGS = [
        ("escape", "cancel", "Cancel"),
        Binding("down", "list_down", "Down", show=False),
        Binding("up", "list_up", "Up", show=False),
    ]

    def __init__(self, image_dirs: list[str], **kwargs) -> None:
        super().__init__(**kwargs)
        self._files = scan_images(image_dirs)
        self._shown: list[str] = []

    def compose(self) -> ComposeResult:
        with Vertical(id="modal-container"):
            yield Label("Image", id="modal-title")
            yield Input(placeholder="fuzzy search images...", id="search")
            yield ListView(id="results")

    def on_mount(self) -> None:
        self.query_one("#search", Input).focus()
        self._refill("")

    def _display(self, path: str) -> str:
        home = str(Path.home())
        return path.replace(home, "~", 1)

    def _refill(self, query: str) -> None:
        self._shown = rank_matches(query, self._files)
        lv = self.query_one("#results", ListView)
        lv.clear()
        for path in self._shown:
            lv.append(ListItem(Label(self._display(path))))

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
