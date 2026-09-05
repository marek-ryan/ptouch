# ptouch — Brother P-touch Label TUI

Terminal UI for the Brother PT-P700 label printer, wrapping `ptouch-print`. Type up to four lines, pick a font, drop in Nerd Font symbols, preview the exact label on simulated tape, print. Labels are rendered in-app with Pillow and sent to the printer as 1-bit PNGs, so the preview is pixel-identical to what prints.

## How it works

Four lazygit-style panels: label editor, options, history, preview. The preview reads live tape info (`ptouch-print --info`) — width, tape and text color — and draws the label on tape-colored half-blocks. Every print is saved to history and can be reloaded with one keypress. Image mode prints any PNG/JPG, thresholded to black/white and scaled to tape height — or split across up to 4 tape strips to stack into a bigger sign. Each text line can carry its own font size (`+`/`-`/`0` in normal mode on the selected line).

Symbols come from the bundled Nerd Font glyph index (10k+ named glyphs, fuzzy-searchable). They print correctly because the label is rasterized with the actual font files — `ptouch-print`'s own text mode is bypassed.

## Keys

The label editor is modal, vim-style: it opens in normal mode (`h`/`l` pass straight through, lazygit-style), `i`/`a`/`enter` start insert mode, `escape` drops back to normal.

| Key | Action |
|-----|--------|
| `1`-`4` | focus Label / Options / History / Preview |
| `h` `l` | cycle panels |
| `p`, `ctrl+p` | print (confirm modal); `enter` in preview too |
| `enter` | editor: next line · normal mode: insert |
| `escape` | editor normal mode |
| `i` `a` | editor normal mode: back to insert |
| `+` `-` `0` | editor normal mode: selected line's font size (0 = auto) |
| `v`, `ctrl+v` | edit label lines in `$EDITOR` (nvim) |
| `ctrl+s` | insert symbol at cursor (insert mode) |
| `s` | symbol picker (normal mode / other panels) |
| `f` | font picker (fuzzy) |
| `i` | image picker (fuzzy, outside editor) |
| `r` | re-read tape info |
| `j` `k` | move within panel (never leaves it) |
| `+` `-`, `←` `→` | adjust font / size / lines / pad / copies |
| `d` | delete history entry |
| `/`, `H` | history fuzzy search (text, month name, YYYY-MM); `H` works anywhere |
| `b` `x` `t` `n` | preview: frame / inverted / vertical / numbering |
| `?` | cheat sheet — type to filter it |
| `tab` | next focusable widget (`shift+tab` goes back) |
| `q`, `ctrl+q` | quit; `ctrl+q` works in insert mode and modals |

`?` opens the cheat sheet full screen: every key in the app as a titled card, dealt into balanced columns so a normal terminal shows the lot without scrolling. The search line filters live — one character is a case-sensitive key lookup (`g` and `G` are different keys), two or more search the descriptions and the prose too. `esc` closes it.

Picker menus (symbol, font, image, history search) are modal too: `escape` or a quick `jj` drops from the search box to the list — `j`/`k`/`h`/`l` navigate, `i`/`a` return to the search, `escape` again closes.

Print effects live on the preview panel: `b` cycles a frame (off/thin/thick), `x` inverts (white-on-black), `t` renders text vertically for hanging labels, `n` numbers copies (`{n}` placeholder in text, or appended to the last line; `+`/`-` set the start). All of it is stored in history, so reloading an entry restores the exact styling.

## Storage

| What | Where |
|------|-------|
| Config | `~/.config/ptouch/config.toml` |
| History | `~/.local/share/ptouch/ptouch.db` |

Config keys: `default_font`, `symbol_font`, `image_dirs`, `fallback_tape_px`.

## Install

```bash
pip install --user -e .
ptouch          # TUI
ptouch info     # tape status
```

Needs `ptouch-print` (AUR) and fontconfig. No CUPS, no driver.
