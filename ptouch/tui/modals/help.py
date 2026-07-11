from __future__ import annotations

import re

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Label, Static

RULE = "[dim]" + "─" * 46 + "[/dim]"

KEYS_LEFT = f"""\
[bold #e5813e]Global[/bold #e5813e]
  p ctrl+p   print (confirm modal)
  s          insert symbol (outside editor)
  f          font picker
  i          image picker (outside editor)
  H          search history from anywhere
  r          re-read tape info
  ?          this help
  q          quit

{RULE}

[bold #e5813e]Panels[/bold #e5813e]
  1-4        focus Label/Options/History/Preview
  h l        cycle panels
  tab        next widget

{RULE}

[bold #e5813e]Label editor \\[1] — normal mode (default)[/bold #e5813e]
  i a enter  insert mode (a = end of line)
  j k        select line
  + - 0      selected line size · 0 = auto
  v          edit lines in nvim
  s          insert symbol
  p          print

[bold #e5813e]Label editor \\[1] — insert mode[/bold #e5813e]
  enter      next line
  up down    move between lines
  ctrl+s     insert symbol at cursor
  ctrl+v     edit lines in nvim
  escape     normal mode\
"""

KEYS_RIGHT = f"""\
[bold #e5813e]Options \\[2][/bold #e5813e]
  j k        move
  + - ← →    adjust the selected value
  enter      toggle on/off rows · open pickers
             · size, lines, split back to auto/off
  a          size back to auto

{RULE}

[bold #e5813e]History \\[3][/bold #e5813e]
  j k g G    move
  enter      load entry (styling included)
  d          delete entry
  /          fuzzy search · text, month, YYYY-MM

{RULE}

[bold #e5813e]Preview \\[4] — print effects[/bold #e5813e]
  b          frame: off / thin / thick
  x          inverted print (white on black)
  t          vertical text (for hanging labels)
  n          numbering per copy (+ - set start)
  enter      print

{RULE}

[bold #e5813e]Picker menus (symbol, font, image, history)[/bold #e5813e]
  esc or jj  normal mode — j k h l navigate
  i a        back to search
  esc again  close
  enter      pick\
"""

MANUAL_SETTINGS = f"""\
[bold #e5813e]What the settings do (man page)[/bold #e5813e]
  [#e5813e]mode      [/#e5813e]text label or image label
  [#e5813e]font      [/#e5813e]label font (any fontconfig family)
  [#e5813e]size      [/#e5813e]global font px · auto fills tape height
  [#e5813e]lines     [/#e5813e]force a 1-4 line layout · auto drops
            trailing empty lines
  [#e5813e]pad       [/#e5813e]blank tape (px) either side of content
  [#e5813e]copies    [/#e5813e]identical prints in one run
  [#e5813e]cutmark   [/#e5813e]dashed mark where to cut — only
            useful with chain (auto-cuts otherwise)
  [#e5813e]chain     [/#e5813e]no feed-and-cut after the label:
            the next print continues on the same
            strip, saving the ~25mm blank leader
            each print. Last label stays inside
            until the next print or feed — cut
            the strip manually
  [#e5813e]image     [/#e5813e]source picture, threshold black/white
  [#e5813e]split     [/#e5813e]slice the image across 2-4 strips;
            stack them for a sign taller than
            the tape\
"""

MANUAL_EFFECTS = f"""\
[bold #e5813e]What the effects do (man page)[/bold #e5813e]
  [#e5813e]frame     [/#e5813e]box border drawn around the label
  [#e5813e]invert    [/#e5813e]whole label flips to white-on-black
  [#e5813e]vertical  [/#e5813e]chars rotated — reads top-to-bottom
            when the label hangs (cables, jars)
  [#e5813e]number    [/#e5813e]per-copy counter for serial labels:
            put {{n}} in the text (else appended
            to the last line); 5 copies print
            1,2,3,4,5 · + - sets the start\
"""


def _nbsp(text: str) -> str:
    # textual's wrapper strips leading spaces per line; NBSP survives it
    return "\n".join(
        re.sub(r"^ +", lambda m: " " * len(m.group()), line)
        for line in text.split("\n")
    )


# keyboard shortcuts on top of both columns, man pages below
HELP_LEFT = _nbsp(f"{KEYS_LEFT}\n\n{RULE}\n\n{MANUAL_SETTINGS}")
HELP_RIGHT = _nbsp(f"{KEYS_RIGHT}\n\n{RULE}\n\n{MANUAL_EFFECTS}")


class HelpModal(ModalScreen):
    BINDINGS = [
        ("escape", "cancel", "Close"),
        ("q", "cancel", "Close"),
        ("question_mark", "cancel", "Close"),
        ("j", "scroll(3)", "Down"),
        ("k", "scroll(-3)", "Up"),
        ("g", "scroll_home", "Top"),
        ("G", "scroll_end", "Bottom"),
    ]

    def compose(self) -> ComposeResult:
        with Vertical(id="help-container"):
            yield Label("ptouch keys · j k scroll · esc close", id="modal-title")
            with Horizontal(id="help-columns"):
                yield Static(Text.from_markup(HELP_LEFT), classes="help-col")
                yield Static(Text.from_markup(HELP_RIGHT), classes="help-col")

    def action_scroll(self, dy: int) -> None:
        self.query_one("#help-container").scroll_relative(y=dy, animate=False)

    def action_scroll_home(self) -> None:
        self.query_one("#help-container").scroll_home(animate=False)

    def action_scroll_end(self) -> None:
        self.query_one("#help-container").scroll_end(animate=False)

    def action_cancel(self) -> None:
        self.dismiss()
