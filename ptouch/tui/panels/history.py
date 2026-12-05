from __future__ import annotations

from datetime import datetime
from pathlib import Path

from rich.text import Text
from textual.binding import Binding
from textual.widgets import Static

from ptouch import db


class HistoryPanel(Static, can_focus=True):
    BORDER_TITLE = "[3]-History"

    BINDINGS = [
        Binding("k", "cursor_up", "Up", show=False),
        Binding("j", "cursor_down", "Down", show=False),
        Binding("enter", "load", "Load", show=False),
        Binding("d", "delete", "Delete", show=False),
        Binding("g", "top", "Top", show=False),
        Binding("G", "bottom", "Bottom", show=False),
        Binding("slash", "search", "Search", show=False),
    ]

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._entries: list[dict] = []
        self._selected = 0

    def on_mount(self) -> None:
        self.app.theme_changed_signal.subscribe(self, lambda _: self.refresh_view())
        self.reload()

    def reload(self) -> None:
        self._entries = db.recent_entries()
        self._selected = min(self._selected, max(len(self._entries) - 1, 0))
        self.refresh_view()

    def refresh_view(self) -> None:
        if not self._entries:
            self.update(Text(" no prints yet", style="dim"))
            return
        height = max(self.content_size.height, 1)
        start = max(min(self._selected - height // 2, len(self._entries) - height), 0)
        date_w = 13  # " dd mmm hh:mm"
        label_w = max(self.content_size.width - 3 - date_w, 8)
        colors = self.app.theme_variables
        out = Text()
        for i, entry in enumerate(self._entries[start : start + height]):
            idx = start + i
            selected = idx == self._selected
            cursor = "▸" if selected else " "
            style = "bold" if selected else "dim"
            if entry["mode"] == "image":
                label = f" {Path(entry['image_path']).name}"
            else:
                label = " / ".join(entry["lines"])
            if len(label) > label_w:
                label = label[: label_w - 1] + "…"
            when = datetime.fromisoformat(entry["created_at"]).astimezone()
            line = Text()
            line.append(f" {cursor} ", style=style)
            line.append(label.ljust(label_w), style="bold" if selected else "dim")
            line.append(f" {when:%d %b %H:%M}", style=colors["pt-accent"] if selected else "dim")
            if selected:
                fill = self.content_size.width - line.cell_len
                if fill > 0:
                    line.append(" " * fill)
                line.stylize(f"on {colors['pt-selection']}")
            out.append_text(line)
            if i < height - 1 and idx < len(self._entries) - 1:
                out.append("\n")
        self.update(out)

    def on_resize(self) -> None:
        self.refresh_view()

    # ── Actions ───────────────────────────────────────────────────────────

    def action_cursor_up(self) -> None:
        if self._entries:
            self._selected = (self._selected - 1) % len(self._entries)
            self.refresh_view()

    def action_cursor_down(self) -> None:
        if self._entries:
            self._selected = (self._selected + 1) % len(self._entries)
            self.refresh_view()

    def action_top(self) -> None:
        self._selected = 0
        self.refresh_view()

    def action_bottom(self) -> None:
        self._selected = max(len(self._entries) - 1, 0)
        self.refresh_view()

    def action_load(self) -> None:
        if self._entries:
            self.app.load_entry(self._entries[self._selected])

    def action_delete(self) -> None:
        if self._entries:
            db.delete_entry(self._entries[self._selected]["id"])
            self.reload()

    def action_search(self) -> None:
        self.app.action_history_search()
