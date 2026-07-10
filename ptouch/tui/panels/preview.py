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

    BINDINGS = [Binding("enter", "print", "Print", show=False)]

    def action_print(self) -> None:
        self.app.action_print_label()

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._image: Image.Image | None = None
        self._strips = 1

    def set_label(self, img: Image.Image | None, strips: int = 1) -> None:
        self._image = img
        self._strips = strips
        self.refresh()

    def on_resize(self) -> None:
        self.refresh()

    def _status_line(self) -> Text:
        tape = self.app.tape
        if tape is None:
            return Text.assemble(
                ("printer offline", "red"),
                (f" · assuming {self.app.tape_px}px tape · ", "dim"),
                ("r", "bold #e3c567"),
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
        return Text(parts, style="dim")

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
                    max(self.content_size.height - 4, 2),
                    tape_hex,
                    text_hex,
                )
            )
            rows.append(Text())
        rows.append(self._meta_line())
        return Group(*rows)
