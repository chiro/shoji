# shoji

A split keyboard with a straight-grid (ortholinear) key layout.

## Key layout

- `layout/layout.toml` holds the key positions. Edit this one.
- `layout/print/` holds the full-size PDFs for A4 and US Letter, one page per half.
- `layout/keymap.toml` holds the draft keymap, drawn in `layout/print/shoji-keymap.svg` by `layout/draw_keymap.py`.
- `layout/draw.py` redraws the PDFs from the positions: `pip install reportlab`, then `python3 layout/draw.py`.

Print at 100% / actual size and check that both rulers on the page measure 100 mm.
