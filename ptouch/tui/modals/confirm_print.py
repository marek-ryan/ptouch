from __future__ import annotations

from pathlib import Path

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Label

from ptouch.printer import PX_PER_MM, TapeInfo
from ptouch.render import LabelSpec


class ConfirmPrintModal(ModalScreen[bool]):
    BINDINGS = [
        ("escape", "cancel", "Cancel"),
        ("n", "cancel", "Cancel"),
        ("y", "confirm", "Print"),
    ]

    def __init__(
        self, spec: LabelSpec, tape: TapeInfo | None, width_px: int, strips: int = 1, **kwargs
    ) -> None:
        super().__init__(**kwargs)
        self._spec = spec
        self._tape = tape
        self._width_px = width_px
        self._strips = strips

    def compose(self) -> ComposeResult:
        spec = self._spec
        if spec.mode == "image":
            content = Path(spec.image_path).name
        else:
            content = " / ".join(spec.active_lines())
        mm = self._width_px / PX_PER_MM
        details = f"{mm:.0f}mm of tape · {spec.copies} cop{'ies' if spec.copies > 1 else 'y'}"
        if self._strips > 1:
            details += f" · {self._strips} strips to stack"
        if spec.cutmark:
            details += " · cutmark"
        if spec.chain:
            details += " · chain"
        with Vertical(id="modal-container"):
            yield Label("Print label?", id="modal-title")
            yield Label(content, markup=False)
            yield Label(details)
            if self._tape is None:
                yield Label("[red]printer offline — print will fail[/red]")
            with Horizontal(id="confirm-buttons"):
                yield Button("Print", variant="primary", id="btn-print")
                yield Button("Cancel", variant="default", id="btn-cancel")

    def on_mount(self) -> None:
        self.query_one("#btn-print", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "btn-print")

    def action_confirm(self) -> None:
        self.dismiss(True)

    def action_cancel(self) -> None:
        self.dismiss(False)
