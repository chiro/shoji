"""Build the board from the netlist that KiCad exports from the schematic:
place every part and draw the outline. route.py adds the copper.

usage: place.py <netlist.xml>
"""
import pathlib
import sys
import xml.etree.ElementTree as ET

import pcbnew

from generate import CFG, HERE, LAYOUT, matrix

netlist = sys.argv[1]
out = HERE / "shoji/shoji.kicad_pcb"

P = CFG["placement"]
px, py = LAYOUT["spacing"]["pitch_x"], LAYOUT["spacing"]["pitch_y"]
ox, oy = 60, 60  # first key on the page


def at(x, y):
    return pcbnew.VECTOR2I_MM(ox + x, oy + y)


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
# Everything is on the back, seen here from the front.
middle = (max(y for _, y in pos.values()) + py + 2 * m) / 2  # of the board's height
STRIP = {
    "J1": (0, 3.65, 0), "U3": (0, 12.2, 270), "R5": (-6.9, 9.6, 90), "R6": (6.9, 9.6, 90),
    "F1": (-5.6, 14.6, 90), "D101": (-5.6, 20.4, 90), "U4": (-5.2, 26.2, 0), "C3": (-1.9, 23.6, 90), "C4": (-5.2, 29.2, 0),
    "SW101": (4, 17.3, 0), "R9": (-2.9, 16, 90), "R10": (-1.6, 16, 90), "SW102": (4, 25.6, 0),
    # The link port sits at mid-height, so that it faces its twin when the other half is turned
    "J2": (4.85, middle, 270), "U5": (-2.2, 32.4, 0), "R12": (-5.2, 32.6, 90), "R13": (-6.3, 32.6, 90),
}
CHIP = {  # the same, but from the chip's centre
    # Each supply pin has its own capacitor right outside it, supply side first
    "C10": (5.4, -2.6, 0), "C11": (5.4, 1, 0), "C8": (-5.4, -2.6, 180), "C9": (-5.4, 1, 180),
    "C6": (-4.05, -6.1, 90), "C15": (-3, -6.1, 90), "C16": (-2, -6.1, 90), "C7": (-0.3, -6.1, 90), "C13": (0.65, -6.1, 90),
    "C14": (-1.5, 6.1, 270), "C12": (-0.45, 6.1, 270), "U1": (0, 0, 180),
    # The flash sits astride its six pins, so no line has to cross another
    "U2": (1.6, -11.1, 180), "C5": (-4.2, -13, 180), "R1": (7.6, -5.6, 90), "R2": (6.5, -5.6, 90),
    "R7": (-5.3, -8.7, 270), "R8": (-4.3, -8.7, 270),
    "R4": (0.6, 6.1, 270), "Y1": (1.6, 8.95, 180), "C1": (4.4, 9.3, 90), "C2": (-1.35, 8.6, 270),
    "R11": (3.4, 6.1, 90), "R3": (-4.9, 6, 90), "TP1": (-4.6, 8.6, 0), "TP2": (-6.6, 8.6, 0), "JP1": (6, 12.5, 0),
}
STRIP |= {ref: (x, y + 60.6, angle) for ref, (x, y, angle) in CHIP.items()}
for ref, (x, y, angle) in STRIP.items():
    place[ref] = (ctl_x + x, top + y, angle, True)
for i, (hx, hy) in enumerate(P["holes"], 1):
    place[f"H{i}"] = (hx * px, hy * py, 0, False)
main_bottom = max(y for (r, _), (_, y) in pos.items() if r < 3) + py / 2 + m
place[f"H{len(P['holes']) + 1}"] = (ctl_x, top + 76, 0, False)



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
    if ref[0] == "D" and ref not in STRIP:
        fp.Reference().SetPosition(at(x, y + 2.2))
    if ref[0] == "H":
        fp.Reference().SetVisible(False)
    if ref in STRIP:  # too dense for printed references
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
    for words, x, y in (("shoji 0.2", 2.5 * px, top + 77.4), ("PC", ctl_x - 7, top + 2), ("LINK", ctl_x + 5.5, top + 32.6),
                        ("BOOT", ctl_x + 4, top + 17.3), ("RESET", ctl_x + 4, top + 25.6), ("RIGHT", ctl_x + 5.3, top + 75.4)):
        if words == "RIGHT" and layer == pcbnew.F_SilkS:
            continue  # names the jumper on the back, and would look like a label for the half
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
print(f"{len(comps) or len(list(root.iter('comp')))} parts, board {w:.1f} x {h:.1f} mm")
