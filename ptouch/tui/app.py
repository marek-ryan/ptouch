from __future__ import annotations

import tempfile
from pathlib import Path

from PIL import Image
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import Footer

from ptouch import db
from ptouch.config import Config, load_config
from ptouch.printer import TapeInfo, print_image, query_info
from ptouch.render import LabelSpec, render_spec
from ptouch.tui.panels.editor import EditorPanel, LabelInput
from ptouch.tui.panels.history import HistoryPanel
from ptouch.tui.panels.options import OptionsPanel
from ptouch.tui.panels.preview import PreviewPanel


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
        Binding("question_mark", "toggle_help", "Help"),
        Binding("q", "quit_app", "Quit"),
    ]

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        db.init_db()
        self.cfg: Config = load_config()
        self.spec = LabelSpec(font=self.cfg.default_font)
        self.tape: TapeInfo | None = None
        self._last_input: LabelInput | None = None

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
        self.action_refresh_printer()
        self.set_timer(0.1, lambda: self._focus_panel(0))
        self.refresh_preview()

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

    def render_label(self) -> Image.Image | None:
        return render_spec(self.spec, self.tape_px, self.cfg.symbol_font)

    def refresh_preview(self) -> None:
        preview = self.query_one("#preview-panel", PreviewPanel)
        preview.set_label(self.render_label())

    def refresh_options(self) -> None:
        self.query_one("#options-panel", OptionsPanel).refresh_view()

    def load_entry(self, entry: dict) -> None:
        self.spec = LabelSpec(
            mode=entry["mode"],
            lines=(entry["lines"] + ["", "", "", ""])[:4],
            font=entry["font"] or self.cfg.default_font,
            fontsize=entry["fontsize"],
            force_lines=entry.get("force_lines", 0),
            pad=entry["pad"],
            copies=entry["copies"],
            cutmark=bool(entry["cutmark"]),
            chain=bool(entry["chain"]),
            image_path=entry["image_path"],
        )
        self.query_one("#editor-panel", EditorPanel).load_lines(self.spec.lines)
        self.refresh_options()
        self.refresh_preview()
        self.notify("Loaded from history", timeout=1)

    # ── Printer ───────────────────────────────────────────────────────────

    def action_refresh_printer(self) -> None:
        self.run_worker(self._query_printer, thread=True, exclusive=True)

    def _query_printer(self) -> None:
        info = query_info()
        self.call_from_thread(self._apply_printer_info, info)

    def _apply_printer_info(self, info: TapeInfo | None) -> None:
        self.tape = info
        self.refresh_preview()

    def action_print_label(self) -> None:
        img = self.render_label()
        if img is None:
            self.notify("Nothing to print", severity="warning", timeout=2)
            return
        from ptouch.tui.modals.confirm_print import ConfirmPrintModal

        self.push_screen(ConfirmPrintModal(self.spec, self.tape, img.width), self._on_print_confirmed)

    def _on_print_confirmed(self, confirmed: bool | None) -> None:
        if not confirmed:
            return
        img = self.render_label()
        if img is None:
            return
        fd, path = tempfile.mkstemp(prefix="ptouch-", suffix=".png")
        Path(path).touch()
        img.save(path)
        self.run_worker(lambda: self._print_worker(path), thread=True)

    def _print_worker(self, path: str) -> None:
        ok, msg = print_image(
            path, self.spec.copies, self.spec.cutmark, self.spec.chain
        )
        self.call_from_thread(self._after_print, ok, msg)

    def _after_print(self, ok: bool, msg: str) -> None:
        if ok:
            db.add_entry(
                self.spec.mode,
                self.spec.active_lines(),
                self.spec.font,
                self.spec.fontsize,
                self.spec.force_lines,
                self.spec.pad,
                self.spec.copies,
                self.spec.cutmark,
                self.spec.chain,
                self.spec.image_path,
            )
            self.query_one("#history-panel", HistoryPanel).reload()
            self.notify("Printed", timeout=2)
        else:
            self.notify(f"Print failed: {msg}", severity="error", timeout=4)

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

    # ── Misc ──────────────────────────────────────────────────────────────

    def action_toggle_help(self) -> None:
        from ptouch.tui.modals.help import HelpModal

        self.push_screen(HelpModal())

    def action_quit_app(self) -> None:
        self.exit()
