# ptouch

Label designer for Brother P-touch printers, in the terminal. Type up to four lines, add any of 10,764 icons (Nerd Font symbols) and check the label on simulated tape before printing. The preview is the exact image that prints.

![Label editor, options, history and a framed two-line label in the preview](images/main.png)

Built and used with a PT-P700 on Linux. Printing goes through [ptouch-print](https://familie-radermacher.ch/dominic/projekte/ptouch-print/), a separate program you install first. No CUPS and no printer driver needed.

## What it does

- Up to four lines in any font installed on the system. Font size fits the tape automatically, or you set each line's size with `+` / `-`.
- The symbol picker searches by name and shows a large preview of the one under the cursor.

![Symbol picker filtered to "coffee" with a large preview of the selected glyph](images/symbols.png)

- Image mode prints a PNG or JPG in black and white, scaled to fit the tape. Transparent areas print as blank tape and phone photos are turned upright.
- A bigger image can be split over up to 4 strips, stacked into a sign taller than the tape.

![A transparent PNG in image mode, printed on white tape](images/image.png)

- The preview shows the label in the tape and text colors the printer reports.
- Effects: vertical text for cable labels, white-on-black print and a thin or thick frame.
- Numbered copies: each copy gets its own number at `{n}`, or after the last line when the text has no `{n}`.
- Chain printing continues the next label on the same strip and saves about 25 mm of blank tape each time. A dashed cut mark shows where to cut.
- Every print goes into a history with its full styling, and Enter loads an entry back as it was. `H` searches the history by text, month name or `YYYY-MM`.
- The label editor works like vim: `i`, `a` or Enter start typing and `v` opens the four lines in your text editor (`$EDITOR`).
- You can keep editing while a label prints.
- Four panels: label, options, history and preview.
- `?` opens a cheat sheet of all 70 bindings that filters as you type.

![Searchable cheat sheet laid out as cards](images/help.png)

## Try it without a printer

```sh
ptouch --demo
```

The demo starts with sample labels in the history and a pretend 12 mm white tape, so it needs neither a printer nor ptouch-print. A print goes to a PNG in a new temp folder. It never reads or writes your own config or history. The screenshots above are from the demo.

## Run it

Needs Linux, Python 3.11+, fontconfig and [ptouch-print](https://familie-radermacher.ch/dominic/projekte/ptouch-print/) (on Arch, `ptouch-print` in the AUR). Symbols need a Nerd Font (JetBrainsMono Nerd Font by default).

```sh
pipx install git+https://github.com/marek-ryan/ptouch
ptouch          # the TUI
ptouch info     # printer and tape status
```

## Files

- History: SQLite at `~/.local/share/ptouch/ptouch.db`.
- Config: TOML at `~/.config/ptouch/config.toml`, keys under `[general]`: `default_font`, `symbol_font`, `image_dirs` and `fallback_tape_px`.
- Both follow `$XDG_DATA_HOME` and `$XDG_CONFIG_HOME` when set.

## Credits

- Glyph names in `ptouch/data/symbols.json` come from Nerd Fonts' `glyphnames.json`, MIT licensed, Copyright (c) 2014 Ryan L McIntyre. See the [Nerd Fonts license](https://github.com/ryanoasis/nerd-fonts/blob/master/LICENSE).
- ptouch-print (GPL-3.0) does the USB side. ptouch runs it as a separate program.
- Not affiliated with Brother. P-touch is a Brother trademark.
