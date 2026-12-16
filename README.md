# ptouch

Label designer for Brother P-touch printers, in the terminal. Type up to four lines, drop in any of 10,764 Nerd Font symbols, see the label on simulated tape, print. The label is rasterized in the app and sent to the printer as a 1-bit PNG, so the preview is the exact bitmap that prints.

![Label editor, options, history and a framed two-line label in the preview](images/main.png)

Built and used with a PT-P700 on Linux. It talks to the printer through [ptouch-print](https://familie-radermacher.ch/dominic/projekte/ptouch-print/), no CUPS and no driver.

## What it does

- Four lazygit-style panels: label, options, history and preview. `1` to `4` jump to a panel, `h` / `l` cycle through them.
- Up to four lines in any font fontconfig knows. The font size fits the tape on its own, or each line gets its own size with `+` / `-`.
- 10,764 Nerd Font glyphs, searchable by name, with a large preview of the one under the cursor.

![Symbol picker filtered to "coffee" with a large preview of the selected glyph](images/symbols.png)

- Image mode prints a PNG or JPG thresholded to black and white and scaled to the tape, or sliced across up to 4 strips to stack into a bigger sign. Transparent areas print as blank tape and phone photos come out the right way up.

![A transparent PNG in image mode, printed on white tape](images/image.png)

- Effects on the preview panel: a thin or thick frame, white on black, vertical text for labels that hang off a cable, and numbered copies (`{n}` in the text, or a counter after the last line).
- Every print goes into a history with its full styling. Enter reloads an entry exactly; `H` searches it by text, month name or `YYYY-MM`.
- The label editor is vim-modal: it opens in normal mode; `i`, `a` or Enter start typing and `v` opens the four lines in `$EDITOR`.
- `?` opens a cheat sheet of all 70 bindings as cards in balanced columns. It filters as you type: one character looks up that exact key, two or more search the descriptions.

![Searchable cheat sheet laid out as cards](images/help.png)

## How it works

- Rendering uses Pillow. Each line is split into runs at Private Use Area codepoints, so text uses the label font and symbols the Nerd Font, drawn antialiased in grayscale and thresholded to 1-bit.
- Auto size is the largest size whose ascent plus descent fits the tape height divided by the line count. A frame takes its margin out of that height, so it never lands on the text.
- `ptouch-print --info` gives the model, the printable width in pixels and the tape and text colors. The preview draws the bitmap with `▀` half-blocks in those colors.
- Printing sends that same bitmap with `--image`. ptouch-print's own text mode is never used: its renderer mangles characters outside the Basic Multilingual Plane, which is where the Material Design icons live.
- Printing runs on a worker thread from a copy of the label as it was confirmed, so editing during a print changes neither what prints nor what goes into the history. The temp PNGs are removed afterwards.
- Numbered copies are rendered one image per copy; everything else goes out once with `--copies`.
- History is SQLite at `~/.local/share/ptouch/ptouch.db`, config is TOML at `~/.config/ptouch/config.toml` (both follow the XDG variables). The config keys sit under a `[general]` table: `default_font`, `symbol_font`, `image_dirs` and `fallback_tape_px`.
- 2,625 lines of Python over 23 modules. 31 tests cover the cheat sheet layout and search, that every declared binding is documented, rendering (frame margin, transparency, EXIF rotation), the print flow against a fake printer, following the desktop theme, and the demo staying inside its own folder. CI runs them on Python 3.11 and 3.14.

## Desktop theme

ptouch follows a desktop theme if it finds one: `colors.json` in the folder named by `$THEME_CURRENT`, else `~/.local/state/theme/current/colors.json`. The file holds `"version": 1`, a `name` and a `ui` map of role colors (`accent`, `bg`, `surface`, `text` and so on).

Panels, borders, selection and the pickers take their colors from it. The label preview keeps the real tape and text colors. The app checks the file every 2 seconds, so a switch shows without a restart. With no file, or one it can't read, the built-in look stays.

## Try it without a printer

```sh
ptouch --demo
```

The demo puts its config and history in a new temp folder, fills the history with sample labels and pretends a 12 mm white tape is loaded. Printing saves the label PNG into that folder instead of sending it. It never reads or writes your own config or history. The screenshots above are from the demo.

## Run it

Python 3.11+ on Linux, with fontconfig and [ptouch-print](https://familie-radermacher.ch/dominic/projekte/ptouch-print/) (`ptouch-print` in the AUR). A Nerd Font for symbols; the default is JetBrainsMono Nerd Font.

```sh
pipx install git+https://github.com/marek-ryan/ptouch
ptouch          # the TUI
ptouch info     # printer and tape status
```

Tests: `pip install -e '.[dev]'`, then `pytest`.

## Credits

- Glyph names in `ptouch/data/symbols.json` come from Nerd Fonts' `glyphnames.json`, MIT licensed, Copyright (c) 2014 Ryan L McIntyre. See the [Nerd Fonts license](https://github.com/ryanoasis/nerd-fonts/blob/master/LICENSE).
- ptouch-print (GPL-3.0) does the USB side. ptouch runs it as a separate program.
- Not affiliated with Brother. P-touch is a Brother trademark.
