from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Label, Static

HELP_TEXT = """\
[bold #e3c567]Panels[/bold #e3c567]
  1-4        focus Label / Options / History / Preview
  h l        cycle panels
  tab        next widget

[bold #e3c567]Label editor \\[1] — insert mode[/bold #e3c567]
  enter      next line
  up down    move between lines
  ctrl+s     insert symbol at cursor
  ctrl+v     edit lines in nvim
  escape     normal mode

[bold #e3c567]Label editor \\[1] — normal mode (default)[/bold #e3c567]
  i a enter  insert mode (a = end of line)
  j k        select line
  + - 0      selected line font size (0 = back to auto)
  v          edit lines in nvim
  s          insert symbol
  p          print

[bold #e3c567]Options \\[2][/bold #e3c567]
  j k        move
  + - or ← → adjust font / size / lines / pad / copies / split
  enter      toggle mode, cutmark, chain · pick font, image
             size, lines, split back to auto/off
  a          size back to auto

[bold #e3c567]History \\[3][/bold #e3c567]
  j k g G    move
  enter      load entry into editor
  d          delete entry

[bold #e3c567]Global[/bold #e3c567]
  p ctrl+p   print (with confirm) · enter in preview too
  s          insert symbol (outside editor)
  f          font picker
  i          image picker
  r          re-read tape info
  ?          this help
  q          quit\
"""


class HelpModal(ModalScreen):
    BINDINGS = [
        ("escape", "cancel", "Close"),
        ("q", "cancel", "Close"),
        ("question_mark", "cancel", "Close"),
    ]

    def compose(self) -> ComposeResult:
        with Vertical(id="modal-container"):
            yield Label("ptouch keys", id="modal-title")
            yield Static(HELP_TEXT)

    def action_cancel(self) -> None:
        self.dismiss()
