from __future__ import annotations

import copy
import os
import tempfile
from pathlib import Path

from PIL import Image
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import Footer

from ptouch import db, demo
from ptouch.config import Config, load_config
from ptouch.printer import TapeInfo, print_image, query_info
from ptouch.render import LabelSpec, render_strips, stack_strips
from ptouch.tui.panels.editor import EditorPanel, LabelInput
from ptouch.tui.panels.history import HistoryPanel
from ptouch.tui.panels.options import OptionsPanel
from ptouch.tui.panels.preview import PreviewPanel
from ptouch.tui.theme import DEFAULTS, desktop_theme, stamp


class PtouchApp(App):
    CSS_PATH = "styles.tcss"
    ENABLE_COMMAND_PALETTE = False

    _PANEL_IDS = ["editor-panel", "options-panel", "history-panel", "preview-panel"]

    BINDINGS = [
        Binding("1", "focus_panel(0)", "Label", show=False),
        Binding("2", "focus_panel(1)", "Options", show=False),
        Binding("3", "focus_panel(2)", "History", show=False),
        Binding("4", "focus_panel(3)", "Preview", show=False),
        Binding("p", "print_label", "Print"),
        Binding("ctrl+p", "print_label", "Print", show=False, priority=True),
        Binding("s", "insert_symbol", "Symbol"),
        Binding("f", "pick_font", "Font", show=False),
        Binding("i", "pick_image", "Image", show=False),
        Binding("r", "refresh_printer", "Tape", show=False),
        Binding("H", "history_search", "Search history", show=False),
        Binding("question_mark", "toggle_help", "Help"),
        Binding("q", "quit_app", "Quit"),
    ]

    def __init__(self, demo_root: Path | None = None, **kwargs) -> None:
        super().__init__(**kwargs)
        # The demo answers with a pretend tape and saves prints as PNGs, so
        # nothing reaches a printer.
        self._query_tape = (lambda: demo.TAPE) if demo_root else query_info
        self._send = demo.saver(demo_root) if demo_root else print_image
        db.init_db()
        self.cfg: Config = load_config()
        self.spec = LabelSpec(font=self.cfg.default_font)
        self.tape: TapeInfo | None = None
        self._last_input: LabelInput | None = None
        self._theme_stamp: tuple[str, float] | None = None

    # ── Layout ────────────────────────────────────────────────────────────

    def compose(self) -> ComposeResult:
        with Vertical(id="main-layout"):
            yield EditorPanel(id="editor-panel")
            with Horizontal(id="bottom-row"):
                with Vertical(id="left-column"):
                    yield OptionsPanel(id="options-panel")
                    yield HistoryPanel(id="history-panel")
                yield PreviewPanel(id="preview-panel")
        yield Footer()

    def on_mount(self) -> None:
        self._follow_desktop_theme()
        self.set_interval(2, self._follow_desktop_theme)
        self.action_refresh_printer()
        self.set_timer(0.1, lambda: self._focus_panel(0))
        self.refresh_preview()

    # ── Desktop theme ─────────────────────────────────────────────────────

    def get_theme_variable_defaults(self) -> dict[str, str]:
        return DEFAULTS

    def _follow_desktop_theme(self) -> None:
        # A switch flips the symlink, so a cheap stat says when to reread.
        current = stamp()
        if current == self._theme_stamp:
            return
        self._theme_stamp = current
        theme = desktop_theme()
        if theme is None:
            self.theme = "textual-dark"
            return
        self.register_theme(theme)
        if self.theme == theme.name:
            self.mutate_reactive(PtouchApp.theme)   # same theme, new colors
        else:
            self.theme = theme.name

    # ── Focus machinery ───────────────────────────────────────────────────

    def _focused_panel_index(self) -> int:
        node = self.focused
        while node is not None:
            if node.id in self._PANEL_IDS:
                return self._PANEL_IDS.index(node.id)
            node = node.parent
        return -1

    def _focus_panel(self, idx: int) -> None:
        # label panel lands in normal mode; insert only via i/a/enter
        self.query_one(f"#{self._PANEL_IDS[idx]}").focus()

    def action_focus_panel(self, idx: int) -> None:
        self._focus_panel(idx)

    def on_key(self, event) -> None:
        # h/l cycle panels only at app level, panels can override
        if event.key in ("h", "l"):
            idx = self._focused_panel_index()
            if idx < 0:
                return
            step = 1 if event.key == "l" else -1
            self._focus_panel((idx + step) % len(self._PANEL_IDS))
            event.stop()

    # ── State flow ────────────────────────────────────────────────────────

    @property
    def tape_px(self) -> int:
        if self.tape and self.tape.tape_px:
            return self.tape.tape_px
        return self.cfg.fallback_tape_px

    def render_label(self) -> list[Image.Image]:
        return render_strips(self.spec, self.tape_px, self.cfg.symbol_font)

    def refresh_preview(self) -> None:
        preview = self.query_one("#preview-panel", PreviewPanel)
        strips = self.render_label()
        preview.set_label(stack_strips(strips), len(strips))

    def refresh_options(self) -> None:
        self.query_one("#options-panel", OptionsPanel).refresh_view()

    def load_entry(self, entry: dict) -> None:
        self.spec = LabelSpec(
            mode=entry["mode"],
            lines=(entry["lines"] + ["", "", "", ""])[:4],
            font=entry["font"] or self.cfg.default_font,
            fontsize=entry["fontsize"],
            line_sizes=((entry.get("line_sizes") or []) + [0, 0, 0, 0])[:4],
            force_lines=entry.get("force_lines", 0),
            split=entry.get("split", 1),
            pad=entry["pad"],
            copies=entry["copies"],
            cutmark=bool(entry["cutmark"]),
            chain=bool(entry["chain"]),
            image_path=entry["image_path"],
            frame=entry.get("frame", 0),
            invert=bool(entry.get("invert", 0)),
            vertical=bool(entry.get("vertical", 0)),
            numbering=bool(entry.get("numbering", 0)),
            number_start=entry.get("number_start", 1),
        )
        self.query_one("#editor-panel", EditorPanel).load_lines(self.spec.lines)
        self.refresh_options()
        self.refresh_preview()
        self.notify("Loaded from history", timeout=1)

    # ── Printer ───────────────────────────────────────────────────────────

    def action_refresh_printer(self) -> None:
        self.run_worker(self._query_printer, thread=True, exclusive=True)

    def _query_printer(self) -> None:
        info = self._query_tape()
        self.call_from_thread(self._apply_printer_info, info)

    def _apply_printer_info(self, info: TapeInfo | None) -> None:
        self.tape = info
        self.refresh_preview()

    def action_print_label(self) -> None:
        strips = self.render_label()
        if not strips:
            self.notify("Nothing to print", severity="warning", timeout=2)
            return
        from ptouch.tui.modals.confirm_print import ConfirmPrintModal

        self.push_screen(
            ConfirmPrintModal(self.spec, self.tape, strips[0].width, len(strips)),
            self._on_print_confirmed,
        )

    def _on_print_confirmed(self, confirmed: bool | None) -> None:
        if not confirmed:
            return
        # The label stays editable while the printer runs. Print and record
        # the label as it was confirmed, not as it is when the job ends.
        spec = copy.deepcopy(self.spec)
        if spec.numbering and spec.mode == "text":
            # each copy gets its own counter, so render every copy separately
            renders = [
                render_strips(spec, self.tape_px, self.cfg.symbol_font, spec.number_start + c)
                for c in range(spec.copies)
            ]
            images = [img for strips in renders for img in strips]
            cli_copies = 1
        else:
            images = render_strips(spec, self.tape_px, self.cfg.symbol_font)
            cli_copies = spec.copies
        paths = []
        for img in images:
            fd, path = tempfile.mkstemp(prefix="ptouch-", suffix=".png")
            os.close(fd)
            img.save(path)
            paths.append(path)
        if paths:
            self.run_worker(lambda: self._print_worker(spec, paths, cli_copies), thread=True)

    def _print_worker(self, spec: LabelSpec, paths: list[str], copies: int) -> None:
        ok, msg = True, ""
        try:
            for path in paths:
                ok, msg = self._send(path, copies, spec.cutmark, spec.chain)
                if not ok:
                    break
        finally:
            for path in paths:
                Path(path).unlink(missing_ok=True)
        self.call_from_thread(self._after_print, spec, ok, msg)

    def _after_print(self, spec: LabelSpec, ok: bool, msg: str) -> None:
        if ok:
            db.add_entry(spec)
            self.query_one("#history-panel", HistoryPanel).reload()
            self.notify("Printed" if msg == "printed" else msg, timeout=3, markup=False)
        else:
            self.notify(f"Print failed: {msg}", severity="error", timeout=4, markup=False)

    def adjust_line_size(self, idx: int, sign: int) -> None:
        spec = self.spec
        if spec.line_sizes[idx]:
            base = spec.line_sizes[idx]
        else:
            from ptouch import fonts
            from ptouch.render import _fit_size

            n = spec.force_lines or max(len(spec.active_lines()), 1)
            line_h = self.tape_px // n
            path = fonts.resolve(spec.font)
            base = spec.fontsize or (_fit_size(path, line_h) if path else line_h)
        spec.line_sizes[idx] = max(base + 2 * sign, 6)
        self.refresh_preview()

    def reset_line_size(self, idx: int) -> None:
        self.spec.line_sizes[idx] = 0
        self.refresh_preview()

    # ── Pickers ───────────────────────────────────────────────────────────

    def action_insert_symbol(self) -> None:
        from ptouch.tui.modals.symbol_picker import SymbolPickerModal

        self.push_screen(SymbolPickerModal(), self._on_symbol_picked)

    def _on_symbol_picked(self, char: str | None) -> None:
        if not char:
            return
        target = self._last_input or self.query(LabelInput).first()
        target.insert_text_at_cursor(char)
        target.focus()

    def action_pick_font(self) -> None:
        from ptouch.tui.modals.font_picker import FontPickerModal

        self.push_screen(FontPickerModal(self.spec.font), self._on_font_picked)

    def _on_font_picked(self, family: str | None) -> None:
        if not family:
            return
        self.spec.font = family
        self.refresh_options()
        self.refresh_preview()

    def action_pick_image(self) -> None:
        from ptouch.tui.modals.image_picker import ImagePickerModal

        self.push_screen(ImagePickerModal(self.cfg.image_dirs), self._on_image_picked)

    def _on_image_picked(self, path: str | None) -> None:
        if not path:
            return
        self.spec.image_path = path
        self.spec.mode = "image"
        self.refresh_options()
        self.refresh_preview()

    def action_history_search(self) -> None:
        from ptouch.tui.modals.history_search import HistorySearchModal

        self.push_screen(HistorySearchModal(db.recent_entries()), self._on_history_searched)

    def _on_history_searched(self, entry: dict | None) -> None:
        if entry:
            self.load_entry(entry)

    # ── Misc ──────────────────────────────────────────────────────────────

    def action_toggle_help(self) -> None:
        from ptouch.tui.modals.help import HelpModal

        self.push_screen(HelpModal())

    def action_quit_app(self) -> None:
        self.exit()
