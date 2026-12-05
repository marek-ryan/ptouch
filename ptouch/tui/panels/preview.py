from __future__ import annotations

from PIL import Image
from rich.console import Group
from rich.style import Style
from rich.text import Text
from textual.binding import Binding
from textual.widget import Widget

from ptouch.printer import PX_PER_MM


def halfblocks(img: Image.Image, max_cols: int, max_rows: int, tape_hex: str, text_hex: str) -> Text:
    """Draw a 1-bit label image with ▀ half-blocks, two pixel rows per cell."""
    scale = min(max_cols / img.width, (max_rows * 2) / img.height, 1.0)
    w = max(int(img.width * scale), 1)
    h = max(int(img.height * scale), 1)
    small = img.convert("L").resize((w, h), Image.NEAREST)
    px = small.load()
    out = Text()
    for y in range(0, h, 2):
        for x in range(w):
            top = text_hex if px[x, y] < 128 else tape_hex
            if y + 1 < h:
                bottom = text_hex if px[x, y + 1] < 128 else tape_hex
            else:
                bottom = tape_hex
            out.append("▀", style=Style(color=top, bgcolor=bottom))
        if y + 2 < h:
            out.append("\n")
    return out


class PreviewPanel(Widget, can_focus=True):
    BORDER_TITLE = "[4]-Preview"

    BINDINGS = [
        Binding("enter", "print", "Print", show=False),
        Binding("b", "cycle_frame", "Frame", show=False),
        Binding("x", "toggle_invert", "Invert", show=False),
        Binding("t", "toggle_vertical", "Vertical", show=False),
        Binding("n", "toggle_numbering", "Numbering", show=False),
        Binding("plus", "number_start(1)", "Start +", show=False),
        Binding("equal", "number_start(1)", "Start +", show=False),
        Binding("minus", "number_start(-1)", "Start -", show=False),
    ]

    def action_print(self) -> None:
        self.app.action_print_label()

    def action_cycle_frame(self) -> None:
        self.app.spec.frame = (self.app.spec.frame + 1) % 3
        self.app.refresh_preview()

    def action_toggle_invert(self) -> None:
        self.app.spec.invert = not self.app.spec.invert
        self.app.refresh_preview()

    def action_toggle_vertical(self) -> None:
        self.app.spec.vertical = not self.app.spec.vertical
        self.app.refresh_preview()

    def action_toggle_numbering(self) -> None:
        self.app.spec.numbering = not self.app.spec.numbering
        self.app.refresh_preview()

    def action_number_start(self, sign: int) -> None:
        spec = self.app.spec
        if spec.numbering:
            spec.number_start = max(spec.number_start + sign, 0)
            self.app.refresh_preview()

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._image: Image.Image | None = None
        self._strips = 1

    def set_label(self, img: Image.Image | None, strips: int = 1) -> None:
        self._image = img
        self._strips = strips
        self.refresh()

    def on_mount(self) -> None:
        self.app.theme_changed_signal.subscribe(self, lambda _: self.refresh())

    def on_resize(self) -> None:
        self.refresh()

    def _status_line(self) -> Text:
        tape = self.app.tape
        if tape is None:
            colors = self.app.theme_variables
            return Text.assemble(
                ("printer offline", colors["pt-error"]),
                (f" · assuming {self.app.tape_px}px tape · ", "dim"),
                ("r", f"bold {colors['pt-accent']}"),
                (" to retry", "dim"),
            )
        return Text.assemble(
            (tape.model, "bold"),
            (
                f" · {tape.media_mm}mm {tape.tape_color}/{tape.text_color}"
                f" {tape.media_type} · {tape.tape_px}px",
                "dim",
            ),
        )

    def _meta_line(self) -> Text:
        img = self._image
        spec = self.app.spec
        if img is None:
            return Text("empty label", style="dim")
        mm = img.width / PX_PER_MM
        parts = f"{img.width}px ≈ {mm:.0f}mm long · copies: {spec.copies}"
        if self._strips > 1:
            parts += f" · {self._strips} tape strips"
        if spec.cutmark:
            parts += " · cutmark"
        if spec.chain:
            parts += " · chain"
        if spec.numbering:
            parts += f" · numbered from {spec.number_start}"
        return Text(parts, style="dim")

    def _effects_line(self) -> Text:
        spec = self.app.spec
        accent = self.app.theme_variables["pt-accent"]
        out = Text()
        states = [
            ("b", "frame", ("off", "thin", "thick")[spec.frame], spec.frame > 0),
            ("x", "invert", "on" if spec.invert else "off", spec.invert),
            ("t", "vertical", "on" if spec.vertical else "off", spec.vertical),
            ("n", "number", "on" if spec.numbering else "off", spec.numbering),
        ]
        for i, (key, name, state, active) in enumerate(states):
            if i:
                out.append("  ", style="dim")
            out.append(key, style=f"bold {accent}")
            out.append(f" {name}:", style="dim")
            out.append(state, style=accent if active else "dim")
        return out

    def render(self) -> Group:
        rows = [self._status_line(), Text()]
        if self._image is not None and self.content_size.width > 2:
            tape = self.app.tape
            tape_hex = tape.tape_hex if tape else "#f2f2f2"
            text_hex = tape.text_hex if tape else "#111111"
            rows.append(
                halfblocks(
                    self._image,
                    self.content_size.width,
                    max(self.content_size.height - 5, 2),
                    tape_hex,
                    text_hex,
                )
            )
            rows.append(Text())
        rows.append(self._meta_line())
        rows.append(self._effects_line())
        return Group(*rows)
