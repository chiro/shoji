#!/usr/bin/env python3
"""Draw keymap.toml as print/shoji-keymap.svg. Needs Python 3.11+."""
import tomllib
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
COLS, THUMBS = 7, 3  # per half
U, GAP, EDGE = 72, 50, 30  # key pitch, gap between halves, page margin
LAYER_H = 4 * U + 75
COLOURS = {"GUI": "#ffc078", "META": "#a5d8ff", "SYMB": "#b2f2bb"}


def key(x, y, label):
    same = label.startswith("(") and len(label) > 1
    text = label[1:-1] if same else label
    fill = "#f1f3f5" if same or not text else COLOURS.get(text, "#ffffff")
    colour = "#868e96" if same else "#212529"
    size = 26 if len(text) == 1 else 18
    return (f'<rect x="{x + 2}" y="{y + 2}" width="{U - 4}" height="{U - 4}" rx="7" fill="{fill}" stroke="#868e96"/>'
            f'<text x="{x + U / 2}" y="{y + U / 2 + size * .35}" font-size="{size}" fill="{colour}" '
            f'text-anchor="middle">{escape(text)}</text>')


def main():
    layers = tomllib.loads((HERE / "keymap.toml").read_text())["layer"]
    width = 2 * COLS * U + GAP + 2 * EDGE
    height = len(layers) * LAYER_H + EDGE
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" font-family="Helvetica, Arial, \'Noto Sans CJK JP\', sans-serif">',
           '<rect width="100%" height="100%" fill="#fff"/>']
    for n, layer in enumerate(layers):
        top = EDGE + n * LAYER_H
        out.append(f'<text x="{EDGE}" y="{top + 18}" font-size="22"><tspan font-weight="bold">{layer["name"]}</tspan>'
                   f'<tspan dx="14" font-size="17">{escape(layer["note"])}</tspan></text>')
        for r, row in enumerate([*layer["rows"], layer["thumbs"]]):
            assert len(row) == 2 * (THUMBS if r == 3 else COLS), (layer["name"], r)
            for c, label in enumerate(row):
                col = c + COLS - THUMBS if r == 3 else c
                x = EDGE + col * U + (GAP if col >= COLS else 0)
                out.append(key(x, top + 32 + r * U, label))
    out.append("</svg>")
    path = HERE / "print" / "shoji-keymap.svg"
    path.write_text("\n".join(out) + "\n")
    print(path)


if __name__ == "__main__":
    main()
