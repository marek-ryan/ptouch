from __future__ import annotations

from ptouch import fonts
from ptouch.tui.modals.picker import FuzzyPickerModal


class FontPickerModal(FuzzyPickerModal):
    def __init__(self, current: str = "", **kwargs) -> None:
        items = [
            (family + (" ◄" if family == current else ""), family, family)
            for family in fonts.list_families()
        ]
        super().__init__("Font", items, placeholder="fuzzy search fonts...", **kwargs)
