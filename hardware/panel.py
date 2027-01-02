"""Join both routed boards into one panel, so that they are made and assembled as one order.

usage: panel.py <output directory>

The right board is turned upside down, which keeps every USB-C port on an outside
edge. The halves hang together on small tabs with rows of holes (mouse bites):
snap them apart after assembly and file the edges smooth. Reference names get
an L or R in front, because both boards have a D1.
"""
import pathlib
import sys

import pcbnew

from generate import HERE

out = pathlib.Path(sys.argv[1]) / "shoji-panel.kicad_pcb"
GAP, TAB, HOLE, PITCH = 2.0, 5.0, 0.5, 0.8  # mm
TABS = 4
MM = pcbnew.FromMM
panel = pcbnew.CreateEmptyBoard()
LEFT, TOP = 20, 20


def size(board):
    box = board.GetBoardEdgesBoundingBox()
    line = MM(0.1)  # the box includes the width of the outline
    return box.GetLeft() + line // 2, box.GetTop() + line // 2, box.GetWidth() - line, box.GetHeight() - line


def add(side, turn):
    board = pcbnew.LoadBoard(str(HERE / f"shoji-{side}/shoji-{side}.kicad_pcb"))
    x, y, w, h = size(board)
    nets = {}
    for name in board.GetNetsByName().keys():
        if str(name):
            nets[str(name)] = pcbnew.NETINFO_ITEM(panel, f"{side}{name}")
            panel.Add(nets[str(name)])
    move = pcbnew.VECTOR2I(MM(LEFT) - x, MM(TOP) - y + (h + MM(GAP) if turn else 0))
    middle = pcbnew.VECTOR2I(x + w // 2, y + h // 2)

    def place(item):
        if turn:
            item.Rotate(middle, pcbnew.EDA_ANGLE(180, pcbnew.DEGREES_T))
        item.Move(move)
        panel.Add(item)
    for fp in board.GetFootprints():
        copy = pcbnew.FOOTPRINT(fp)
        for pad in copy.Pads():
            net = pad.GetNetname()
            if net:
                pad.SetNet(nets[net])
        copy.SetReference(side[0].upper() + fp.GetReference())
        place(copy)
    for item in list(board.GetTracks()) + list(board.Zones()) + [d for d in board.GetDrawings() if d.GetLayer() != pcbnew.Edge_Cuts]:
        copy = item.Duplicate()
        if hasattr(item, "GetNetname") and item.GetNetname():
            copy.SetNet(nets[item.GetNetname()])
        place(copy)
    return pcbnew.ToMM(w), pcbnew.ToMM(h)


w, h = add("left", False)
w2, h2 = add("right", True)
assert abs(w - w2) < 0.01 and abs(h - h2) < 0.01, f"the halves differ in size: {w} x {h}, {w2} x {h2}"


def outline(*points):
    for a, b in zip(points, points[1:] + points[:1]):
        seg = pcbnew.PCB_SHAPE(panel, pcbnew.SHAPE_T_SEGMENT)
        seg.SetStart(pcbnew.VECTOR2I_MM(*a))
        seg.SetEnd(pcbnew.VECTOR2I_MM(*b))
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(MM(0.1))
        panel.Add(seg)


x0, x1, y0, y1, y2, y3 = LEFT, LEFT + w, TOP, TOP + h, TOP + h + GAP, TOP + 2 * h + GAP
tabs = [x0 + w * (2 * i + 1) / (2 * TABS) for i in range(TABS)]
first, last = tabs[0] - TAB / 2, tabs[-1] + TAB / 2
outline((x0, y0), (x1, y0), (x1, y1), (last, y1), (last, y2), (x1, y2), (x1, y3),
        (x0, y3), (x0, y2), (first, y2), (first, y1), (x0, y1))
for a, b in zip(tabs, tabs[1:]):
    a, b = a + TAB / 2, b - TAB / 2
    outline((a, y1), (b, y1), (b, y2), (a, y2))
number = 0
for x in tabs:
    for y in (y1, y2):
        fp = pcbnew.FOOTPRINT(panel)
        number += 1
        fp.SetReference(f"MB{number}")
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        fp.SetAttributes(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_BOARD_ONLY)
        fp.SetPosition(pcbnew.VECTOR2I_MM(x, y))
        for i in range(-2, 3):
            pad = pcbnew.PAD(fp)
            pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
            pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
            pad.SetSize(pcbnew.VECTOR2I_MM(HOLE, HOLE))
            pad.SetDrillSize(pcbnew.VECTOR2I_MM(HOLE, HOLE))
            pad.SetLayerSet(pcbnew.PAD.UnplatedHoleMask())
            pad.SetPosition(pcbnew.VECTOR2I_MM(x + i * PITCH, y))
            fp.Add(pad)
        panel.Add(fp)
panel.BuildConnectivity()
pcbnew.SaveBoard(str(out), panel)
out.with_suffix(".kicad_pro").write_text((HERE / "shoji-left/shoji-left.kicad_pro").read_text().replace("shoji-left", "shoji-panel"))
(out.parent / "fp-lib-table").write_text((HERE / "shoji-left/fp-lib-table").read_text())
print(f"panel: {w:.1f} x {2 * h + GAP:.1f} mm, {TABS} tabs")
