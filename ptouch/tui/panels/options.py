from __future__ import annotations

from pathlib import Path

from rich.text import Text
from textual.binding import Binding
from textual.widgets import Static

ROWS = ["mode", "font", "size", "lines", "pad", "copies", "cutmark", "chain", "image", "split"]


class OptionsPanel(Static, can_focus=True):
    BORDER_TITLE = "[2]-Options"

    BINDINGS = [
        Binding("k", "cursor_up", "Up", show=False),
        Binding("j", "cursor_down", "Down", show=False),
        Binding("up", "cursor_up", "Up", show=False),
        Binding("down", "cursor_down", "Down", show=False),
        Binding("plus", "increase", "+", show=False),
        Binding("equal", "increase", "+", show=False),
        Binding("minus", "decrease", "-", show=False),
        Binding("right", "increase", "+", show=False),
        Binding("left", "decrease", "-", show=False),
        Binding("enter", "activate", "Change", show=False),
        Binding("space", "activate", "Change", show=False),
        Binding("a", "auto_size", "Auto size", show=False),
    ]

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._selected = 0

    def on_mount(self) -> None:
        self.app.theme_changed_signal.subscribe(self, lambda _: self.refresh_view())
        self.refresh_view()

    def on_resize(self) -> None:
        self.refresh_view()

    # ── Rendering ─────────────────────────────────────────────────────────

    def refresh_view(self) -> None:
        spec = self.app.spec
        values = {
            "mode": spec.mode,
            "font": spec.font,
            "size": f"{spec.fontsize}px" if spec.fontsize else "auto",
            "lines": str(spec.force_lines) if spec.force_lines else "auto",
            "pad": f"{spec.pad}px",
            "copies": str(spec.copies),
            "cutmark": "on" if spec.cutmark else "off",
            "chain": "on" if spec.chain else "off",
            "image": Path(spec.image_path).name if spec.image_path else "-",
            "split": f"{spec.split} tapes" if spec.split > 1 else "off",
        }
        out = Text()
        for i, row in enumerate(ROWS):
            selected = i == self._selected
            cursor = "▸" if selected else " "
            style = "bold" if selected else "dim"
            dimmed = (row in ("image", "split") and spec.mode == "text") or (
                row in ("font", "size", "lines") and spec.mode == "image"
            )
            value = str(values[row])
            max_w = max(self.content_size.width - 13, 8)
            if len(value) > max_w:
                value = value[: max_w - 1] + "…"
            out.append(f" {cursor} ", style=style)
            out.append(f"{row:<9}", style="dim" if dimmed else style)
            out.append(value, style="dim" if dimmed else self.app.theme_variables["pt-accent"])
            if i < len(ROWS) - 1:
                out.append("\n")
        self.update(out)

    # ── Actions ───────────────────────────────────────────────────────────

    def action_cursor_up(self) -> None:
        self._selected = (self._selected - 1) % len(ROWS)
        self.refresh_view()

    def action_cursor_down(self) -> None:
        self._selected = (self._selected + 1) % len(ROWS)
        self.refresh_view()

    def action_activate(self) -> None:
        spec = self.app.spec
        row = ROWS[self._selected]
        if row == "mode":
            spec.mode = "image" if spec.mode == "text" else "text"
        elif row == "font":
            self.app.action_pick_font()
            return
        elif row == "size":
            spec.fontsize = 0
        elif row == "lines":
            spec.force_lines = 0
        elif row == "split":
            spec.split = 1
        elif row == "cutmark":
            spec.cutmark = not spec.cutmark
        elif row == "chain":
            spec.chain = not spec.chain
        elif row == "image":
            self.app.action_pick_image()
            return
        self._sync()

    def action_increase(self) -> None:
        self._step(1)

    def action_decrease(self) -> None:
        self._step(-1)

    def action_auto_size(self) -> None:
        self.app.spec.fontsize = 0
        self._sync()

    def _step(self, sign: int) -> None:
        spec = self.app.spec
        row = ROWS[self._selected]
        if row == "size":
            base = spec.fontsize or self.app.tape_px // max(len(spec.active_lines()), 1)
            spec.fontsize = max(base + 2 * sign, 6)
        elif row == "font":
            from ptouch import fonts

            families = fonts.list_families()
            if families:
                try:
                    idx = families.index(spec.font)
                except ValueError:
                    idx = 0
                spec.font = families[(idx + sign) % len(families)]
        elif row == "lines":
            spec.force_lines = (spec.force_lines + sign) % 5
        elif row == "split":
            spec.split = min(max(spec.split + sign, 1), 4)
        elif row == "pad":
            spec.pad = max(spec.pad + 4 * sign, 0)
        elif row == "copies":
            spec.copies = min(max(spec.copies + sign, 1), 99)
        else:
            return
        self._sync()

    def _sync(self) -> None:
        self.refresh_view()
        self.app.refresh_preview()
