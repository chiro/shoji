"""Build a board from the netlist that KiCad exports from the schematic:
place every part, draw the outline, leave the copper unrouted.

usage: place.py <left|right> <netlist.xml>
"""
import pathlib
import sys
import xml.etree.ElementTree as ET

import pcbnew

from generate import CFG, HERE, LAYOUT, matrix

side, netlist = sys.argv[1:]
sign = 1 if side == "left" else -1
name = f"shoji-{side}"
out = HERE / name / f"{name}.kicad_pcb"
if out.exists() and any(True for _ in pcbnew.LoadBoard(str(out)).GetTracks()):
    sys.exit(f"{out.name} has tracks on it; refusing to overwrite. Move it away to regenerate.")

P = CFG["placement"]
px, py = LAYOUT["spacing"]["pitch_x"], LAYOUT["spacing"]["pitch_y"]
# First key of the left board, or its mirror image, on the page
ox, oy = (60, 60) if side == "left" else (190, 60)


def at(x, y):
    return pcbnew.VECTOR2I_MM(ox + sign * x, oy + y)


keys = matrix()
pos = {(round(r), round(c)): (c * px, r * py) for c, r, *_ in LAYOUT["layout"]["keys"]}
m = P["margin"]
inner = max(x for x, _ in pos.values()) + px / 2       # inner edge of the key area
edge = inner + P["controller_width"]                   # inner edge of the board
top = -py / 2 - m
ctl_x = (inner + edge) / 2

place = {}  # reference: (x, y, angle, on the back)
for n, (r, c, *_) in enumerate(keys, 1):
    x, y = pos[r, c]
    place[f"SW{n}"] = (x, y, 0, False)
    dx, dy = P["diode_offset"]
    place[f"D{n}"] = (x + dx, y + dy, 0, True)
place["U1"] = (ctl_x, top + 17.76, 0, False)             # USB reaches past the top edge
place["J1"] = (edge, top + 45, 270 if side == "left" else 90, False)
for i in range(3):
    place[f"R{i + 1}"] = (ctl_x + 6 * (i - 1), top + 37, 0, True)
for i, (hx, hy) in enumerate(P["holes"], 1):
    place[f"H{i}"] = (hx * px, hy * py, 0, False)
main_bottom = max(y for (r, _), (_, y) in pos.items() if r < 3) + py / 2 + m
place[f"H{len(P['holes']) + 1}"] = (ctl_x, main_bottom - 4.5, 0, False)

board = pcbnew.CreateEmptyBoard()
root = ET.parse(netlist).getroot()
nets, comps = {}, {}
for net in root.iter("net"):
    item = pcbnew.NETINFO_ITEM(board, net.get("name"))
    board.Add(item)
    for node in net.iter("node"):
        nets[node.get("ref"), node.get("pin")] = item
for comp in root.iter("comp"):
    ref = comp.get("ref")
    nick, fp_name = comp.findtext("footprint").split(":")
    lib = HERE / "lib/shoji.pretty" if nick == "shoji" else pathlib.Path("/usr/share/kicad/footprints") / f"{nick}.pretty"
    fp = pcbnew.FootprintLoad(str(lib), fp_name)
    fp.SetFPID(pcbnew.LIB_ID(nick, fp_name))
    fp.SetReference(ref)
    fp.SetValue(comp.findtext("value"))
    fp.SetPath(pcbnew.KIID_PATH("/" + comp.findtext("tstamps").strip("/")))
    x, y, angle, back = place.pop(ref)
    board.Add(fp)
    fp.SetPosition(at(x, y))
    if back:
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(angle)
    if ref[0] == "D":
        fp.Reference().SetPosition(at(x, y + 2.2))
    if ref[0] == "H":
        fp.Reference().SetVisible(False)
    for pad in fp.Pads():
        if pad.GetNumber():
            pad.SetNet(nets[ref, pad.GetNumber()])
assert not place, f"not in the schematic: {sorted(place)}"

left_edge = -px / 2 - m
last = [(x, y) for (r, _), (x, y) in pos.items() if r == 3]
last_left = min(x for x, _ in last) - px / 2 - m
bottom = max(y for _, y in last) + py / 2 + m
if last_left <= left_edge + 0.01:  # full bottom row: plain rectangle
    main_bottom = bottom
    outline = [(left_edge, top), (edge, top), (edge, bottom), (left_edge, bottom)]
else:
    outline = [(left_edge, top), (edge, top), (edge, main_bottom), (inner + m, main_bottom), (inner + m, bottom),
               (last_left, bottom), (last_left, main_bottom), (left_edge, main_bottom)]
for a, b in zip(outline, outline[1:] + outline[:1]):
    seg = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    seg.SetStart(at(*a))
    seg.SetEnd(at(*b))
    seg.SetLayer(pcbnew.Edge_Cuts)
    seg.SetWidth(pcbnew.FromMM(0.1))
    board.Add(seg)
title = pcbnew.PCB_TEXT(board)
title.SetText(f"shoji {side} 0.1")
title.SetPosition(at(ctl_x, main_bottom - 1.7))
title.SetLayer(pcbnew.F_SilkS)
title.SetTextSize(pcbnew.VECTOR2I_MM(1, 1))
board.Add(title)
pcbnew.SaveBoard(str(out), board, True)  # True: leave the project file alone
w, h = edge - left_edge, bottom - top
print(f"{name}: {len(comps) or len(list(root.iter('comp')))} parts, board {w:.1f} x {h:.1f} mm")
