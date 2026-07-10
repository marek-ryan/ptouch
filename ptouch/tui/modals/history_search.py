from __future__ import annotations

from datetime import datetime
from pathlib import Path

from ptouch.tui.modals.picker import FuzzyPickerModal


class HistorySearchModal(FuzzyPickerModal):
    """Fuzzy search over past prints; month names and YYYY-MM match too."""

    def __init__(self, entries: list[dict], **kwargs) -> None:
        items = []
        for entry in entries:
            if entry["mode"] == "image":
                label = f" {Path(entry['image_path']).name}"
            else:
                label = " / ".join(entry["lines"])
            when = datetime.fromisoformat(entry["created_at"]).astimezone()
            display = f"{label}  · {when:%d %b %Y %H:%M}"
            haystack = f"{label} {when:%B %b %Y %Y-%m}"
            items.append((display, haystack, entry))
        super().__init__(
            "Search history", items, placeholder="text, month, YYYY-MM...", **kwargs
        )
