from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

from textual.app import ComposeResult, SuspendNotSupported
from textual.binding import Binding
from textual.containers import Vertical
from textual.widgets import Input


class LabelInput(Input):
    """A label line in insert mode. Escape drops to the panel's normal mode."""

    BINDINGS = [
        Binding("ctrl+s", "symbol", "Symbol", show=False),
        Binding("enter", "next_line", "Next line", show=False),
        Binding("down", "line_down", "Next line", show=False),
        Binding("up", "line_up", "Prev line", show=False),
        Binding("escape", "to_normal", "Normal mode", show=False),
        Binding("ctrl+v", "edit_nvim", "Edit in nvim", show=False),
    ]

    def __init__(self, **kwargs) -> None:
        super().__init__(select_on_focus=False, **kwargs)

    def _panel(self) -> EditorPanel:
        return self.app.query_one("#editor-panel", EditorPanel)

    def on_focus(self) -> None:
        self.app._last_input = self
        panel = self._panel()
        panel._current = int(self.id.split("-")[1])
        panel.show_mode("INSERT")

    def action_symbol(self) -> None:
        self.app.action_insert_symbol()

    def _sibling(self, step: int) -> None:
        inputs = list(self._panel().query(LabelInput))
        idx = inputs.index(self)
        inputs[(idx + step) % len(inputs)].focus()

    def action_next_line(self) -> None:
        self._sibling(1)

    def action_line_down(self) -> None:
        self._sibling(1)

    def action_line_up(self) -> None:
        self._sibling(-1)

    def action_to_normal(self) -> None:
        self._panel().focus()

    def action_edit_nvim(self) -> None:
        self._panel().action_edit_nvim()


class EditorPanel(Vertical, can_focus=True):
    """Focused panel = normal mode; focused child input = insert mode."""

    BORDER_TITLE = "[1]-Label"

    BINDINGS = [
        Binding("i", "insert", "Insert"),
        Binding("a", "insert_end", "Append", show=False),
        Binding("enter", "insert", "Insert", show=False),
        Binding("j", "line_select(1)", "Next line", show=False),
        Binding("k", "line_select(-1)", "Prev line", show=False),
        Binding("down", "line_select(1)", "Next line", show=False),
        Binding("up", "line_select(-1)", "Prev line", show=False),
        Binding("v", "edit_nvim", "Nvim"),
        Binding("plus", "line_size(1)", "Line size +", show=False),
        Binding("equal", "line_size(1)", "Line size +", show=False),
        Binding("minus", "line_size(-1)", "Line size -", show=False),
        Binding("0", "line_size_reset", "Line size auto", show=False),
    ]

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self._current = 0

    def compose(self) -> ComposeResult:
        for i in range(4):
            yield LabelInput(
                placeholder=f"line {i + 1}", id=f"line-{i}", classes="label-line"
            )

    def on_focus(self) -> None:
        self.show_mode("NORMAL")

    def show_mode(self, mode: str) -> None:
        size = self.app.spec.line_sizes[self._current]
        suffix = f" · {size}px" if size else ""
        self.border_subtitle = f"line {self._current + 1} · {mode}{suffix}"

    def _inputs(self) -> list[LabelInput]:
        return list(self.query(LabelInput))

    # ── Normal mode actions ───────────────────────────────────────────────

    def action_insert(self) -> None:
        self._inputs()[self._current].focus()

    def action_insert_end(self) -> None:
        inp = self._inputs()[self._current]
        inp.focus()
        inp.action_end()

    def action_line_select(self, step: int) -> None:
        self._current = (self._current + step) % 4
        self.show_mode("NORMAL")

    def action_line_size(self, sign: int) -> None:
        self.app.adjust_line_size(self._current, sign)
        self.show_mode("NORMAL")

    def action_line_size_reset(self) -> None:
        self.app.reset_line_size(self._current)
        self.show_mode("NORMAL")

    def action_edit_nvim(self) -> None:
        lines = [inp.value for inp in self._inputs()]
        while lines and not lines[-1]:
            lines.pop()
        fd, path = tempfile.mkstemp(prefix="ptouch-label-", suffix=".txt")
        os.close(fd)
        Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
        editor = os.environ.get("EDITOR", "nvim")
        try:
            with self.app.suspend():
                subprocess.run([editor, path])
        except SuspendNotSupported:
            self.app.notify("terminal can't suspend", severity="error", timeout=2)
            os.unlink(path)
            return
        edited = Path(path).read_text(encoding="utf-8").splitlines()[:4]
        os.unlink(path)
        self.load_lines(edited + [""] * (4 - len(edited)))
        self.app.spec.lines = [inp.value for inp in self._inputs()]
        self.app.refresh_preview()
        self.focus()

    # ── State sync ────────────────────────────────────────────────────────

    def on_input_changed(self, event: Input.Changed) -> None:
        idx = int(event.input.id.split("-")[1])
        self.app.spec.lines[idx] = event.value
        self.app.refresh_preview()

    def load_lines(self, lines: list[str]) -> None:
        for i, inp in enumerate(self._inputs()):
            inp.value = lines[i] if i < len(lines) else ""
