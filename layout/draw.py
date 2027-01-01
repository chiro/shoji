#!/usr/bin/env python3
"""Draw layout.toml as full-size PDFs, one page per half.

Needs Python 3.11+ and reportlab (pip install reportlab).
"""
import tomllib
from pathlib import Path

from reportlab.lib.pagesizes import A4, LETTER
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

HERE = Path(__file__).parent
MARGIN = 15  # mm, from the inner page edge to the nearest key
TOP = 45  # mm, from the top page edge to the top row
RULER = 100  # mm


def place(layout, side):
    """Return [(centre_x, centre_y, label, is_home)] in mm, y pointing down."""
    px, py = layout["spacing"]["pitch_x"], layout["spacing"]["pitch_y"]
    keys = layout["layout"]["keys"]
    last = max(k[0] for k in keys)
    first = min(k[0] for k in keys)
    top = min(k[1] for k in keys)
    home = layout["layout"]["home"]
    out = []
    for col, row, left, right in keys:
        x = (col - first if side == "left" else last - col) * px + px / 2
        out.append((x, (row - top) * py + py / 2, left if side == "left" else right, left in home))
    return out


def ruler(c, x, y, vertical=False):
    """Draw a 100 mm ruler starting at x, y (mm from the bottom-left corner)."""
    c.saveState()
    c.translate(x * mm, y * mm)
    if vertical:
        c.rotate(90)
    c.setLineWidth(0.2 * mm)
    c.line(0, 0, RULER * mm, 0)
    c.setFont("Helvetica", 7)
    for i in range(RULER + 1):
        c.line(i * mm, 0, i * mm, (5 if i % 10 == 0 else 3.5 if i % 5 == 0 else 2) * mm)
        if i % 10 == 0:
            c.drawCentredString(i * mm, 6 * mm, str(i))
    c.restoreState()


def page(c, layout, side, size):
    w, h = size[0] / mm, size[1] / mm
    px, py = layout["spacing"]["pitch_x"], layout["spacing"]["pitch_y"]
    gap = layout["spacing"]["gap"]
    keys = place(layout, side)
    width = max(k[0] for k in keys) + px / 2
    height = max(k[1] for k in keys) + py / 2
    # Keys sit near the inner edge so that the two pages can be brought together.
    x0 = w - MARGIN - width if side == "left" else MARGIN
    ruler_y = h - TOP - height - 25
    if width > w - 2 * MARGIN or ruler_y < 25:
        raise SystemExit(f"The {side} half does not fit on this paper at full size.")

    c.setFont("Helvetica-Bold", 14)
    c.drawString(MARGIN * mm, (h - 20) * mm, f"shoji: {side} half")
    c.setFont("Helvetica", 9)
    c.drawString(MARGIN * mm, (h - 26) * mm,
                 f"{len(keys)} keys, {px:g} x {py:g} mm between key centres. Shaded keys are resting positions.")
    c.drawString(MARGIN * mm, (h - 31) * mm, "Print at 100% / actual size, with no fit-to-page scaling.")

    for x, y, label, is_home in keys:
        cx, cy = x0 + x, h - TOP - y
        kw, kh = px - gap, py - gap
        c.setLineWidth(0.25 * mm)
        c.setFillGray(0.86 if is_home else 1)
        c.roundRect((cx - kw / 2) * mm, (cy - kh / 2) * mm, kw * mm, kh * mm, 1.5 * mm, fill=1)
        c.setFillGray(0)
        c.setLineWidth(0.1 * mm)
        c.line((cx - 1.5) * mm, cy * mm, (cx + 1.5) * mm, cy * mm)
        c.line(cx * mm, (cy - 1.5) * mm, cx * mm, (cy + 1.5) * mm)
        c.setFont("Helvetica", 9)
        c.drawString((cx - kw / 2 + 2) * mm, (cy + kh / 2 - 4.5) * mm, label)

    ruler(c, MARGIN, ruler_y)
    ruler(c, w - MARGIN, 25, vertical=True)
    c.setFont("Helvetica", 9)
    c.drawString(MARGIN * mm, (ruler_y - 6) * mm,
                 "Scale check: both rulers must measure exactly 100 mm.")
    c.drawString(MARGIN * mm, (ruler_y - 11) * mm, "If either does not, turn off scaling and print again.")
    c.showPage()


def main():
    layout = tomllib.loads((HERE / "layout.toml").read_text())
    (HERE / "print").mkdir(exist_ok=True)
    for name, size in (("a4", A4), ("letter", LETTER)):
        path = HERE / "print" / f"shoji-layout-{name}.pdf"
        c = Canvas(str(path), pagesize=size, invariant=1)
        c.setTitle("shoji key layout, full size")
        c.setViewerPreference("PrintScaling", "None")
        for side in ("left", "right"):
            page(c, layout, side, size)
        c.save()
        print(path)


if __name__ == "__main__":
    main()
