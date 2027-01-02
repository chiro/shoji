"""Build a board from the netlist that KiCad exports from the schematic:
place every part and draw the outline. route.py adds the copper.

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
# Controller strip: mm from its centre line and from the top edge, then angle.
# Everything is on the back, seen here from the front. It is shifted, not
# mirrored, between the halves, because the chips can't be mirrored.
STRIP = {
    "J1": (0, 3.65, 0), "U3": (0, 12.2, 90), "R5": (-6.9, 9.6, 90), "R6": (6.9, 9.6, 90),
    "F1": (-5.6, 14.6, 90), "D101": (-5.6, 20.4, 90), "U4": (-5.2, 26.2, 0), "C3": (-1.9, 23.6, 90), "C4": (-5.2, 29.2, 0),
    "SW101": (4, 17.3, 0), "R9": (-2.2, 16, 90), "R10": (-0.9, 16, 90),
    "U2": (3, 27.6, 180), "C5": (0.9, 24.2, 0), "R1": (7.6, 31.9, 90), "R2": (6.5, 31.9, 90),
    "R7": (-1.5, 31.6, 90), "R8": (-0.5, 31.6, 90),
    "U1": (0, 40, 180),
    "C6": (-4.2, 34.1, 90), "C15": (-3.15, 34.1, 90), "C16": (-2.1, 34.1, 90), "C7": (-0.4, 34.1, 90), "C13": (0.65, 34.1, 90),
    "C8": (-5.9, 36.4, 0), "C9": (-6.3, 41, 0), "C10": (5.9, 36.4, 0), "C11": (6.3, 41, 0),
    "C12": (-0.45, 45.9, 90), "C14": (-1.5, 45.9, 90), "R4": (0.6, 46.1, 90),
    "Y1": (0.9, 49.6, 0), "C1": (4.2, 49.6, 90), "C2": (-2.4, 49.6, 90), "R11": (3.1, 46, 90),
    "R3": (-4.9, 46, 90), "TP1": (-4.6, 48.6, 0), "TP2": (-6.6, 48.6, 0),
}
for ref, (x, y, angle) in STRIP.items():
    place[ref] = (ctl_x + sign * x, top + y, angle, True)
# Mirrored between the halves, because the link port faces the other half
MIRRORED = {"SW102": (-4.5, 54.8, 0), "J2": (4.85, 60.5, 270), "U5": (-3.2, 61.5, 0), "R12": (-6.6, 60.5, 90), "R13": (-6.6, 63, 90)}
for ref, (x, y, angle) in MIRRORED.items():
    place[ref] = (ctl_x + x, top + y, angle if side == "left" else -angle % 360, True)
for i, (hx, hy) in enumerate(P["holes"], 1):
    place[f"H{i}"] = (hx * px, hy * py, 0, False)
main_bottom = max(y for (r, _), (_, y) in pos.items() if r < 3) + py / 2 + m
place[f"H{len(P['holes']) + 1}"] = (ctl_x, top + 73, 0, False)



def net_name(name):
    """KiCad escapes the slash in the names of open pins like GPIO29/ADC3."""
    return name.replace("/", "{slash}") if name.startswith("unconnected") else name


board = pcbnew.CreateEmptyBoard()
root = ET.parse(netlist).getroot()
nets, comps = {}, {}
for net in root.iter("net"):
    item = pcbnew.NETINFO_ITEM(board, net_name(net.get("name")))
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
    if ref in STRIP or ref in MIRRORED:  # too dense for printed references
        fp.Reference().SetLayer(pcbnew.B_Fab)
    for field in comp.iter("field"):
        if field.get("name") == "LCSC":
            fp.SetField("LCSC", field.text)
            fp.GetFieldByName("LCSC").SetVisible(False)
            fp.GetFieldByName("LCSC").SetLayer(pcbnew.B_Fab)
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
for layer in (pcbnew.F_SilkS, pcbnew.B_SilkS):
    for words, x, y in ((f"shoji {side} 0.1", ctl_x, top + 76.5), ("PC", ctl_x - sign * 7, top + 2), ("LINK", ctl_x + 5.5, top + 67.2),
                        ("BOOT", ctl_x + sign * 4, top + 17.3), ("RESET", ctl_x - 4.5, top + 54.8)):
        item = pcbnew.PCB_TEXT(board)
        item.SetText(words)
        item.SetPosition(at(x, y))
        item.SetLayer(layer)
        item.SetMirrored(layer == pcbnew.B_SilkS)
        item.SetTextSize(pcbnew.VECTOR2I_MM(1, 1))
        item.SetTextThickness(pcbnew.FromMM(0.15))
        board.Add(item)
pcbnew.SaveBoard(str(out), board, True)  # True: leave the project file alone
w, h = edge - left_edge, bottom - top
print(f"{name}: {len(comps) or len(list(root.iter('comp')))} parts, board {w:.1f} x {h:.1f} mm")
