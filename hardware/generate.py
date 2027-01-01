"""Write the symbol and footprint libraries and both schematics.

Run through build.sh: it needs KiCad's stock symbols.
"""
import json
import pathlib
import tomllib
import uuid

HERE = pathlib.Path(__file__).resolve().parent
STOCK = pathlib.Path("/usr/share/kicad/symbols")
CFG = tomllib.loads((HERE / "board.toml").read_text())
LAYOUT = tomllib.loads((HERE.parent / "layout/layout.toml").read_text())

# Adafruit KB2040, USB at the top, parts side up. Pads 1-12 run down the left
# side and 13-24 up the right side.
MODULE = ["GP0", "GP1", "GND", "GND", "GP2", "GP3", "GP4", "GP5", "GP6", "GP7", "GP8", "GP9",
          "GP10", "GP19", "GP20", "GP18", "GP26", "GP27", "GP28", "GP29", "3V3", "RST", "GND", "RAW"]
# These three positions carry other GPIOs on other Pro Micro sized RP2040 boards.
AVOID = {"GP10", "GP18", "GP19"}


def uid(*parts):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "shoji/" + "/".join(map(str, parts))))


def matrix():
    """[(row, col, label left, label right)] in switch-number order."""
    keys = sorted((round(r), round(c), a, b) for c, r, a, b in LAYOUT["layout"]["keys"])
    assert len({k[:2] for k in keys}) == len(keys), "two keys share a matrix position"
    assert max(k[0] for k in keys) < len(CFG["matrix"]["rows"])
    assert max(k[1] for k in keys) < len(CFG["matrix"]["cols"])
    return keys


# ---------------------------------------------------------------- libraries

FONT = "(effects (font (size 1.27 1.27)){})"


def module_symbol():
    def kind(name):
        return {"GND": "power_in", "3V3": "power_out", "RAW": "passive", "RST": "input"}.get(name, "bidirectional")
    pins = []
    for i, name in enumerate(MODULE):
        left = i < 12
        y = 13.97 - 2.54 * (i if left else 23 - i)
        x, a = (-15.24, 0) if left else (15.24, 180)
        pins.append(f'(pin {kind(name)} line (at {x} {y:.2f} {a}) (length 2.54) '
                    f'(name "{name}" {FONT.format("")}) (number "{i + 1}" {FONT.format("")}))')
    return f'''(symbol "KB2040" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
  (property "Reference" "U" (at 0 17.78 0) {FONT.format("")})
  (property "Value" "KB2040" (at 0 -17.78 0) {FONT.format("")})
  (property "Footprint" "shoji:ProMicro_RP2040" (at 0 0 0) {FONT.format(" (hide yes)")})
  (property "Datasheet" "https://learn.adafruit.com/adafruit-kb2040" (at 0 0 0) {FONT.format(" (hide yes)")})
  (property "Description" "Adafruit KB2040, RP2040 board in the Pro Micro footprint" (at 0 0 0) {FONT.format(" (hide yes)")})
  (symbol "KB2040_0_1" (rectangle (start -12.7 16.51) (end 12.7 -16.51)
    (stroke (width 0.254) (type default)) (fill (type background))))
  (symbol "KB2040_1_1" {" ".join(pins)}))'''


def footprint(name, descr, attr, body, ref_at, val_at):
    def text(kind, value, at, layer):
        return (f'(property "{kind}" "{value}" (at {at[0]} {at[1]} 0) (layer "{layer}") '
                f'(effects (font (size 1 1) (thickness 0.15))))')
    return (f'(footprint "{name}" (version 20241229) (generator "shoji") (layer "F.Cu")\n'
            f'(descr "{descr}") (attr {attr})\n{text("Reference", "REF**", ref_at, "F.SilkS")}\n'
            f'{text("Value", name, val_at, "F.Fab")}\n' + "\n".join(body) + "\n)\n")


def line(layer, w, *pts):
    return [f'(fp_line (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (stroke (width {w}) (type solid)) (layer "{layer}"))'
            for a, b in zip(pts, pts[1:])]


def box(layer, w, x0, y0, x1, y1):
    return line(layer, w, (x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0))


def hole(x, y, d):
    return f'(pad "" np_thru_hole circle (at {x} {y}) (size {d} {d}) (drill {d}) (layers "*.Cu" "*.Mask"))'


def socket_footprint():
    # Dimensions compared with the kiswitch library's Kailh MX hot-swap footprint.
    body = [hole(0, 0, 4), hole(-5.08, 0, 1.75), hole(5.08, 0, 1.75), hole(-3.81, -2.54, 3.05), hole(2.54, -5.08, 3.05)]
    for n, x, y in ((1, -7.085, -2.54), (2, 5.842, -5.08)):
        body.append(f'(pad "{n}" smd roundrect (at {x} {y}) (size 2.55 2.5) (layers "B.Cu" "B.Mask" "B.Paste") (roundrect_rratio 0.1))')
    body += box("F.SilkS", 0.12, -7.1, -7.1, 7.1, 7.1) + box("F.Fab", 0.1, -7, -7, 7, 7)
    body += box("F.CrtYd", 0.05, -7.25, -7.25, 7.25, 7.25)
    outline = [(-8.6, -4.8), (-4, -6.9), (7.4, -6.9), (7.4, -2.8), (-0.3, -2.8), (-2.3, -0.8), (-8.6, -0.8), (-8.6, -4.8)]
    body += line("B.CrtYd", 0.05, *outline) + line("B.Fab", 0.1, *outline)
    return footprint("SW_Kailh_Hotswap_MX_1u", "MX switch in a Kailh CPG151101S11 socket on the back, 5-pin", "smd", body, (0, -8.2), (0, 8.2))


def module_footprint():
    body = []
    for i in range(24):
        x = -7.62 if i < 12 else 7.62
        y = 2.54 * (i if i < 12 else 23 - i) - 13.97
        shape = "rect" if i == 0 else "circle"
        body.append(f'(pad "{i + 1}" thru_hole {shape} (at {x} {y:.2f}) (size 1.7 1.7) (drill 1) (layers "*.Cu" "*.Mask"))')
    # Board body 17.8 x 33 mm; the last pads sit 1.27 mm from the lower edge.
    top, bottom = -17.76, 15.24
    body += box("F.Fab", 0.1, -8.9, top, 8.9, bottom) + box("F.Fab", 0.1, -4.5, top - 1.3, 4.5, top + 6)
    body += line("F.SilkS", 0.12, (-9.02, top + 1), (-9.02, bottom + 0.12), (9.02, bottom + 0.12), (9.02, top + 1))
    body += box("F.CrtYd", 0.05, -9.15, top - 1.55, 9.15, bottom + 0.25)
    return footprint("ProMicro_RP2040", "RP2040 board in the 2x12 Pro Micro footprint, USB at the top, parts side up", "through_hole", body, (0, 3), (0, 5))


def jack_footprint():
    # Dimensions compared with Keebio's TRRS-PJ-320A. The contact names follow
    # KiCad's stock PJ320D footprint, which has the same contact spacing.
    body = [hole(0, 1.6, 1.5), hole(0, 8.6, 1.5)]
    for n, x, y in (("S", -2.3, 11.3), ("T", 2.3, 10.2), ("R1", 2.3, 6.2), ("R2", 2.3, 3.2)):
        body.append(f'(pad "{n}" thru_hole oval (at {x} {y}) (size 1.6 2) (drill oval 0.9 1.3) (layers "*.Cu" "*.Mask"))')
    body += box("F.Fab", 0.1, -3.05, 0, 3.05, 12.1) + box("F.Fab", 0.1, -2.5, -2, 2.5, 0)
    body += line("F.SilkS", 0.12, (-3.17, 1), (-3.17, 9.8)) + line("F.SilkS", 0.12, (-1, 12.22), (3.17, 12.22), (3.17, 11.6))
    body += box("F.CrtYd", 0.05, -3.5, -2.25, 3.5, 12.6)
    return footprint("Jack_3.5mm_PJ-320A", "PJ-320A 4-pole 3.5 mm jack, opening at y=0", "through_hole", body, (0, 14), (0, 5))


# ---------------------------------------------------------------- schematic

def stock(lib, name):
    text = (STOCK / f"{lib}.kicad_sym").read_text()
    start = text.index(f'\t(symbol "{name}"\n') + 1
    depth = 0
    quoted = False
    for i in range(start, len(text)):
        c = text[i]
        if c == '"' and text[i - 1] != "\\":
            quoted = not quoted
        if not quoted:
            depth += (c == "(") - (c == ")")
            if depth == 0:
                return text[start:i + 1].replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)
    raise ValueError(name)


class Sheet:
    def __init__(self, project):
        self.project, self.items, self.root = project, [], uid(project, "root")

    def symbol(self, lib, ref, value, x, y, angle, footprint, pins, ref_at, val_at, bom=True, board=True, hide_value=False):
        hide = " (hide yes)"
        virtual = ref.startswith("#")
        yes = {True: "yes", False: "no"}

        def prop(k, v, at, hidden):
            return (f'(property "{k}" "{v}" (at {x + at[0]:.2f} {y + at[1]:.2f} {angle % 180}) '
                    f'(effects (font (size 1.27 1.27)){hide if hidden else ""}))')
        self.items.append(
            f'(symbol (lib_id "{lib}") (at {x:.2f} {y:.2f} {angle}) (unit 1) (exclude_from_sim no) '
            f'(in_bom {yes[bom]}) (on_board {yes[board]}) (dnp no) (uuid "{uid(self.project, ref)}")\n'
            + prop("Reference", ref, ref_at, virtual) + prop("Value", value, val_at, virtual or hide_value)
            + prop("Footprint", footprint, (0, 0), True) + prop("Datasheet", "", (0, 0), True)
            + "".join(f'(pin "{p}" (uuid "{uid(self.project, ref, p)}"))' for p in pins)
            + f'(instances (project "{self.project}" (path "/{self.root}" (reference "{ref}") (unit 1)))))')

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            self.items.append(f'(wire (pts (xy {a[0]:.2f} {a[1]:.2f}) (xy {b[0]:.2f} {b[1]:.2f})) '
                              f'(stroke (width 0) (type default)) (uuid "{uid(self.project, "w", a, b)}"))')

    def dot(self, x, y):
        self.items.append(f'(junction (at {x:.2f} {y:.2f}) (diameter 0) (color 0 0 0 0) (uuid "{uid(self.project, "j", x, y)}"))')

    def label(self, name, x, y, angle=0):
        just = "right bottom" if angle == 180 else "left bottom"
        self.items.append(f'(label "{name}" (at {x:.2f} {y:.2f} {angle}) (effects (font (size 1.27 1.27)) '
                          f'(justify {just})) (uuid "{uid(self.project, "l", name, x, y)}"))')

    def nc(self, x, y):
        self.items.append(f'(no_connect (at {x:.2f} {y:.2f}) (uuid "{uid(self.project, "n", x, y)}"))')

    def text(self, s, x, y, size=1.5):
        self.items.append(f'(text "{s}" (exclude_from_sim no) (at {x:.2f} {y:.2f} 0) (effects (font (size {size} {size})) '
                          f'(justify left bottom)) (uuid "{uid(self.project, "t", s)}"))')


def schematic(side):
    left = side == "left"
    s = Sheet(f"shoji-{side}")
    keys = matrix()
    dx, dy, x0, y0 = 30.48, 27.94, 50.8, 50.8
    s.text(f"shoji, {side} half: key matrix (diodes conduct from column to row)", x0 - 20.32, 27.94, 2.5)

    def sw(c, r):
        return x0 + dx * c, y0 + dy * r
    for n, (r, c, *names) in enumerate(keys, 1):
        x, y = sw(c, r)
        s.symbol("Switch:SW_Push", f"SW{n}", "MX hot-swap", x + 5.08, y, 0, "shoji:SW_Kailh_Hotswap_MX_1u", "12", (0, -5.08), (0, 2.54), hide_value=True)
        s.symbol("Device:D", f"D{n}", "1N4148W", x + 10.16, y + 3.81, 90, "Diode_SMD:D_SOD-123", "12", (3.81, -1.27), (6.35, 1.27))
        label = names[0 if left else 1].replace("\\", "\\\\").replace('"', '\\"')
        s.text(f"{label}  r{r + 1}c{c + 1}", x + 0.9, y - 7.62, 1.27)
    for c in range(len(CFG["matrix"]["cols"])):
        ys = [sw(c, r)[1] for r, cc, *_ in keys if cc == c]
        x = sw(c, 0)[0]
        s.label(f"COL{c + 1}", x, ys[0] - 10.16)
        s.wire((x, ys[0] - 10.16), *[(x, y) for y in ys])
        for y in ys[:-1]:
            s.dot(x, y)
    for r in range(len(CFG["matrix"]["rows"])):
        xs = [sw(c, r)[0] + 10.16 for rr, c, *_ in keys if rr == r]
        y = sw(0, r)[1] + 7.62
        start = xs[0] - 22.86
        s.label(f"ROW{r + 1}", start, y)
        s.wire((start, y), *[(x, y) for x in xs])
        for x in xs[:-1]:
            s.dot(x, y)

    nets = {"GND": "GND", "RAW": "RAW"}
    if left:
        nets["3V3"] = "3V3"  # only the left board's R3 uses it
    use = {CFG["link"]["data"]: "DATA_MCU", CFG["link"]["spare"]: "SPARE_MCU", CFG["hand"]["pin"]: "HAND"}
    use |= {p: f"ROW{i + 1}" for i, p in enumerate(CFG["matrix"]["rows"])}
    use |= {p: f"COL{i + 1}" for i, p in enumerate(CFG["matrix"]["cols"])}
    assert len(use) == 3 + sum(len(CFG["matrix"][k]) for k in ("rows", "cols")), "a pin is used twice"
    assert set(use) <= set(MODULE) - AVOID, "pin missing from the controller, or not the same on other boards"
    nets |= use
    ux, uy = 302.26, 80.01
    s.text("Controller, USB at the top", ux - 20.32, uy - 25.4, 2.5)
    s.symbol("shoji:KB2040", "U1", "KB2040", ux, uy, 0, "shoji:ProMicro_RP2040", range(1, 25), (0, -18.5), (0, 18.5))
    for i, pin in enumerate(MODULE):
        lhs = i < 12
        x = ux + (-15.24 if lhs else 15.24)
        y = uy - 13.97 + 2.54 * (i if lhs else 23 - i)
        if pin in nets:
            end = x + (-10.16 if lhs else 10.16)
            s.wire((x, y), (end, y))
            s.label(nets[pin], end, y, 0 if lhs else 180)
        else:
            s.nc(x, y)

    jx, jy = 355.6, 147.32
    s.text("Link to the other half. Unplug USB before touching this cable.", 251.46, 127, 2)
    s.symbol("Connector_Audio:AudioJack4", "J1", "PJ-320A", jx, jy, 180, "shoji:Jack_3.5mm_PJ-320A", ["S", "R2", "R1", "T"], (0, -10.16), (0, 7.62))
    # Turned 180 degrees: contacts leave to the left, sleeve at the bottom.
    for pin, net, off in (("T", "RAW", -5.08), ("R1", "LINK_DATA", -2.54), ("R2", "LINK_SPARE", 0), ("S", "GND", 2.54)):
        s.wire((jx - 5.08, jy + off), (jx - 25.4, jy + off))
        s.label(net, jx - 25.4, jy + off)
    ry = 142.24
    for ref, a, b, y, val in (("R1", "DATA_MCU", "LINK_DATA", ry, CFG["link"]["series_resistor"]),
                              ("R2", "SPARE_MCU", "LINK_SPARE", ry + 10.16, CFG["link"]["series_resistor"]),
                              ("R3", "HAND", "3V3" if left else "GND", ry + 30.48, CFG["hand"]["resistor"])):
        x = 287.02
        s.symbol("Device:R", ref, val, x, y, 90, "Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder", "12", (0, -2.54), (0, 2.54))
        s.wire((x - 17.78, y), (x - 3.81, y))
        s.label(a, x - 17.78, y)
        s.wire((x + 3.81, y), (x + 19.05, y))
        s.label(b, x + 19.05, y, 180)
    s.text(f"Tells the firmware this is the {side} half", 251.46, ry + 24, 2)
    s.symbol("power:PWR_FLAG", "#FLG1", "PWR_FLAG", 355.6, 177.8, 0, "", "1", (0, -2.54), (0, -5.08))
    s.wire((355.6, 177.8), (355.6, 182.88), (365.76, 182.88))
    s.label("GND", 365.76, 182.88)
    for i in range(len(CFG["placement"]["holes"]) + 1):
        s.symbol("Mechanical:MountingHole", f"H{i + 1}", "M2", 50.8 + 15.24 * i, 190.5, 0, "MountingHole:MountingHole_2.2mm_M2", [], (0, -5.08), (0, 5.08), bom=False)

    libs = [stock("Switch", "SW_Push"), stock("Device", "D"), stock("Device", "R"), stock("Connector_Audio", "AudioJack4"),
            stock("power", "PWR_FLAG"), stock("Mechanical", "MountingHole"), module_symbol().replace('"KB2040"', '"shoji:KB2040"', 1)]
    return (f'(kicad_sch (version 20250114) (generator "shoji") (uuid "{s.root}") (paper "A3")\n'
            f'(title_block (title "shoji {side} half") (rev "0.1") (comment 1 "First draft, not reviewed"))\n'
            "(lib_symbols\n" + "\n".join(libs) + ")\n" + "\n".join(s.items)
            + '\n(sheet_instances (path "/" (page "1"))))\n')


def project(name):
    net_class = {"name": "Default", "clearance": 0.2, "track_width": 0.25, "via_diameter": 0.6, "via_drill": 0.3,
                 "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_gap": 0.25, "diff_pair_width": 0.2,
                 "diff_pair_via_gap": 0.25, "bus_width": 12, "wire_width": 6, "line_style": 0,
                 "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "priority": 2147483647}
    return json.dumps({"board": {"design_settings": {"rules": {"min_clearance": 0.2, "min_track_width": 0.2, "min_copper_edge_clearance": 0.5,
                                                               "min_hole_to_hole": 0.25, "min_through_hole_diameter": 0.3}}},
                       "meta": {"filename": f"{name}.kicad_pro", "version": 3},
                       "net_settings": {"classes": [net_class], "meta": {"version": 4}}}, indent=2) + "\n"


def main():
    lib = HERE / "lib"
    pretty = lib / "shoji.pretty"
    pretty.mkdir(parents=True, exist_ok=True)
    (lib / "shoji.kicad_sym").write_text(f'(kicad_symbol_lib (version 20241209) (generator "shoji")\n{module_symbol()})\n')
    (pretty / "SW_Kailh_Hotswap_MX_1u.kicad_mod").write_text(socket_footprint())
    (pretty / "ProMicro_RP2040.kicad_mod").write_text(module_footprint())
    (pretty / "Jack_3.5mm_PJ-320A.kicad_mod").write_text(jack_footprint())
    for side in ("left", "right"):
        name = f"shoji-{side}"
        d = HERE / name
        d.mkdir(exist_ok=True)
        (d / f"{name}.kicad_sch").write_text(schematic(side))
        (d / f"{name}.kicad_pro").write_text(project(name))
        for table, kind, path in (("sym", "sym_lib_table", "shoji.kicad_sym"), ("fp", "fp_lib_table", "shoji.pretty")):
            (d / f"{table}-lib-table").write_text(f'({kind}\n  (version 7)\n  (lib (name "shoji")(type "KiCad")(uri "${{KIPRJMOD}}/../lib/{path}")(options "")(descr "Parts for shoji"))\n)\n')


if __name__ == "__main__":
    main()
