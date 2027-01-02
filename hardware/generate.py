"""Write the socket footprint and the schematic.

Run through build.sh: it needs KiCad's stock symbols.
"""
import json
import pathlib
import re
import tomllib
import uuid

HERE = pathlib.Path(__file__).resolve().parent
STOCK = pathlib.Path("/usr/share/kicad/symbols")
CFG = tomllib.loads((HERE / "board.toml").read_text())
LAYOUT = tomllib.loads((HERE.parent / "layout/layout.toml").read_text())

# RP2040 package pin of each GPIO
GPIO = {f"GP{n}": str(n + 2 + (n > 7) ) for n in range(12)}
GPIO |= {f"GP{n}": str(n + 3) for n in range(12, 16)} | {"GP16": "27", "GP17": "28"}
GPIO |= {f"GP{n}": str(n + 11) for n in range(18, 22)} | {f"GP{n}": str(n + 12) for n in range(22, 30)}


def uid(*parts):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "shoji/" + "/".join(map(str, parts))))


def matrix():
    """[(row, col, label as left half, label as right half)] in switch-number order."""
    spots = {(round(r), round(c)): (a, b) for c, r, a, b in LAYOUT["layout"]["keys"]}
    last = max(r for r, _ in spots)
    assert all((last - r, c) in spots for r, c in spots), "the keys must fit the same board turned 180 degrees"
    keys = sorted((r, c, spots[r, c][0], spots[last - r, c][1]) for r, c in spots)
    assert len(spots) == len(LAYOUT["layout"]["keys"]), "two keys share a matrix position"
    assert max(k[0] for k in keys) < len(CFG["matrix"]["rows"])
    assert max(k[1] for k in keys) < len(CFG["matrix"]["cols"])
    return keys


# ---------------------------------------------------------------- libraries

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
        self.project, self.items, self.root, self.used = project, [], uid(project, "root"), set()

    def symbol(self, lib, ref, value, x, y, angle, footprint, pins, ref_at, val_at, bom=True, board=True, hide_value=False, lcsc=""):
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
            + prop("Footprint", footprint, (0, 0), True) + prop("Datasheet", "", (0, 0), True) + (prop("LCSC", lcsc, (0, 0), True) if lcsc else "")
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


def pins_of(lib, name):
    """{number: (x, y, angle)} in library coordinates (y up)."""
    return {n: (float(x), float(y), int(a)) for x, y, a, n in re.findall(
        r'\(pin \w+ \w+\s+\(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(number "(\w+)"', stock(lib, name), re.S)}


def put(s, lib, name, ref, value, footprint, x, y, nets, angle=0, lcsc="", ref_at=(0, -3), val_at=(0, 3), stub=2.54, bom=True):
    """Place a stock symbol and give each pin a short wire with its net name; None leaves it open."""
    pins = pins_of(lib, name)
    assert set(nets) == set(pins), (ref, set(pins) ^ set(nets))
    s.symbol(f"{lib}:{name}", ref, value, x, y, angle, footprint, pins, ref_at, val_at, lcsc=lcsc, bom=bom)
    s.used.add((lib, name))
    seen = {}
    turn = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}
    c, sn = turn[angle]
    for number, (px, py, a) in pins.items():
        at = (round(x + px * c - py * sn, 2), round(y - (px * sn + py * c), 2))
        net = nets[number]
        if at in seen:
            assert seen[at] == net, (ref, number)
            continue
        seen[at] = net
        if net is None:
            s.nc(*at)
            continue
        ox, oy = turn[(a + angle + 180) % 360]
        end = (at[0] + ox * stub, at[1] - oy * stub)
        s.wire(at, end)
        s.label(net, *end, {(1, 0): 0, (-1, 0): 180, (0, 1): 90, (0, -1): 270}[ox, oy])


R0402, C0402 = "Resistor_SMD:R_0402_1005Metric", "Capacitor_SMD:C_0402_1005Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
# LCSC numbers of the small parts
CHIP = {"100n": "C1525", "1u": "C52923", "15p": "C1548", "10u": "C19702", "4.7u": "C19666",
        "27": "C25100", "1k": "C11702", "5.1k": "C25905", "10k": "C25744", "470": "C25117", "15k": "C25756"}


def controller(s):
    """RP2040 with its supply, clock, flash, USB and buttons, after Raspberry Pi's minimal design example."""
    pins = CFG["matrix"]
    use = {p: f"ROW{i + 1}" for i, p in enumerate(pins["rows"])} | {p: f"COL{i + 1}" for i, p in enumerate(pins["cols"])}
    use |= {CFG["pins"]["usb_detect"]: "VBUS_DET", CFG["pins"]["hand"]: "HAND", CFG["pins"]["link_tx"]: "LINK_TX", CFG["pins"]["link_rx"]: "LINK_RX"}
    assert len(use) == 4 + len(pins["rows"]) + len(pins["cols"]), "a pin is used twice"
    u1 = {n: None for n in pins_of("MCU_RaspberryPi", "RP2040")}
    u1 |= {GPIO[p]: net for p, net in use.items()}
    u1 |= {n: "3V3" for n in "1 10 22 33 42 49 48 43 44".split()} | {n: "1V1" for n in "45 23 50".split()}
    u1 |= {"57": "GND", "19": "GND", "46": "USB_DM", "47": "USB_DP", "26": "RUN", "20": "XIN", "21": "XOUT", "24": "SWCLK", "25": "SWDIO",
           "56": "FLASH_CS", "52": "FLASH_CLK", "53": "FLASH_D0", "55": "FLASH_D1", "54": "FLASH_D2", "51": "FLASH_D3"}
    put(s, "MCU_RaspberryPi", "RP2040", "U1", "RP2040", "Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm", 320.04, 88.9, u1,
        lcsc="C2040", ref_at=(-22, -44), val_at=(22, -44))
    s.text("Flash and BOOT button", 251.46, 177.8, 2)
    put(s, "Memory_Flash", "W25Q32JVSS", "U2", "W25Q128JVSIQ", "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm", 271.78, 195.58,
        dict(zip("12345678", ("FLASH_CS", "FLASH_D1", "FLASH_D2", "GND", "FLASH_D0", "FLASH_CLK", "FLASH_D3", "3V3"))), lcsc="C97521", ref_at=(-8, -9), val_at=(10, 9))

    def rc(kind, ref, value, x, y, a, b, fp=None):
        put(s, "Device", kind, ref, value, fp or (R0402 if kind == "R" else C0402), x, y, {"1": a, "2": b}, lcsc=CHIP[value], ref_at=(3, -1.27), val_at=(3, 1.27))
    rc("R", "R1", "1k", 302.26, 195.58, "FLASH_CS", "BOOT")
    rc("R", "R2", "10k", 312.42, 195.58, "3V3", "FLASH_CS")
    button = "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A"
    put(s, "Switch", "SW_Push", "SW101", "BOOT", button, 332.74, 190.5, {"1": "BOOT", "2": "GND"}, lcsc="C318884")
    put(s, "Switch", "SW_Push", "SW102", "RESET", button, 332.74, 203.2, {"1": "RUN", "2": "GND"}, lcsc="C318884")
    rc("R", "R3", "10k", 355.6, 195.58, "3V3", "RUN")
    for i, net in enumerate(("SWCLK", "SWDIO")):
        put(s, "Connector", "TestPoint", f"TP{i + 1}", net, "TestPoint:TestPoint_Pad_D1.0mm", 370.84 + 12.7 * i, 195.58, {"1": net}, ref_at=(0, -5), val_at=(0, -7.5), bom=False)

    s.text("Clock", 251.46, 226.06, 2)
    put(s, "Device", "Crystal_GND24", "Y1", "12MHz 10pF", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", 274.32, 241.3,
        {"1": "XIN", "3": "XTAL", "2": "GND", "4": "GND"}, lcsc="C20625731", ref_at=(0, -5), val_at=(0, -3))
    rc("C", "C1", "15p", 256.54, 241.3, "XIN", "GND")
    rc("C", "C2", "15p", 292.1, 241.3, "XTAL", "GND")
    rc("R", "R4", "1k", 304.8, 241.3, "XOUT", "XTAL")

    s.text("USB to the computer, and 3.3 V supply", 30.48, 177.8, 2)
    usb = {n: "GND" for n in ("S1", "A1", "A12", "B1", "B12")} | {n: "VBUS" for n in ("A4", "A9", "B4", "B9")}
    usb |= {"A5": "CC1", "B5": "CC2", "A7": "USBC_DM", "B7": "USBC_DM", "A6": "USBC_DP", "B6": "USBC_DP", "A8": None, "B8": None}
    put(s, "Connector", "USB_C_Receptacle_USB2.0_16P", "J1", "TYPE-C-31-M-12", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", 45.72, 210.82, usb,
        lcsc="C165948", ref_at=(0, -19), val_at=(0, 26))
    rc("R", "R5", "5.1k", 78.74, 236.22, "CC1", "GND")
    rc("R", "R6", "5.1k", 91.44, 236.22, "CC2", "GND")
    put(s, "Power_Protection", "USBLC6-2P6", "U3", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", 88.9, 203.2,
        {"1": "USBC_DM", "6": "USBC_DM", "3": "USBC_DP", "4": "USBC_DP", "2": "GND", "5": "VBUS"}, lcsc="C7519", ref_at=(8, -8), val_at=(10, 8))
    rc("R", "R7", "27", 111.76, 203.2, "USBC_DM", "USB_DM")
    rc("R", "R8", "27", 121.92, 203.2, "USBC_DP", "USB_DP")
    put(s, "Device", "Polyfuse", "F1", "500mA", "Fuse:Fuse_1206_3216Metric", 137.16, 203.2, {"1": "VBUS", "2": "VBUS_FUSED"}, lcsc=CFG["parts"]["fuse"], ref_at=(4, -1.27), val_at=(5, 1.27))
    put(s, "Device", "D_Schottky", "D101", "B5819W", "Diode_SMD:D_SOD-123", 154.94, 203.2, {"1": "5V", "2": "VBUS_FUSED"}, angle=90, lcsc="C8598", ref_at=(5, -1.27), val_at=(6, 1.27))
    put(s, "Regulator_Linear", "AP2204K-1.5", "U4", "AP2112K-3.3", "Package_TO_SOT_SMD:SOT-23-5", 187.96, 203.2,
        {"1": "5V", "3": "5V", "2": "GND", "4": None, "5": "3V3"}, lcsc="C51118", ref_at=(0, -7), val_at=(0, 10))
    rc("C", "C3", "4.7u", 170.18, 218.44, "5V", "GND", C0603)
    rc("C", "C4", "10u", 205.74, 218.44, "3V3", "GND", C0603)
    rc("R", "R9", "10k", 104.14, 236.22, "VBUS", "VBUS_DET")
    rc("R", "R10", "15k", 116.84, 236.22, "VBUS_DET", "GND")
    rc("R", "R11", "10k", 139.7, 236.22, "3V3", "HAND")
    put(s, "Jumper", "SolderJumper_2_Open", "JP1", "RIGHT", "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm", 154.94, 236.22, {"1": "HAND", "2": "GND"}, ref_at=(0, -4), val_at=(0, 4), bom=False)
    s.text("Senses USB power", 99.06, 226.06, 1.5)
    s.text("Open: left half. Soldered: right half.", 134.62, 226.06, 1.5)
    for i, (value, net) in enumerate([("100n", "3V3")] * 8 + [("100n", "1V1")] * 2 + [("1u", "3V3"), ("1u", "1V1")]):
        rc("C", f"C{i + 5}", value, 30.48 + 12.7 * i, 261.62, net, "GND")
    s.text("Link to the other half: 5 V and serial, not USB.", 347.98, 147.32, 1.5)
    s.text("CC stays open so neither end asks for power.", 347.98, 151.13, 1.5)
    link = {n: "GND" for n in ("S1", "A1", "A12", "B1", "B12")} | {n: "5V" for n in ("A4", "A9", "B4", "B9")}
    link |= {"A6": "LINK_DP", "B6": "LINK_DP", "A7": "LINK_DM", "B7": "LINK_DM"} | {n: None for n in ("A5", "B5", "A8", "B8")}
    put(s, "Connector", "USB_C_Receptacle_USB2.0_16P", "J2", "TYPE-C-31-M-12", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12", 394.97 - 1.27, 109.22 - 35.56, link,
        lcsc="C165948", ref_at=(-8, -19), val_at=(0, 26), angle=180)
    put(s, "Power_Protection", "USBLC6-2P6", "U5", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", 378.46, 124.46,
        {"1": "LINK_DP", "6": "LINK_DP", "3": "LINK_DM", "4": "LINK_DM", "2": "GND", "5": "5V"}, lcsc="C7519", ref_at=(6, -8), val_at=(8, 9))
    rc("R", "R12", "470", 393.7, 127, "LINK_TX", "LINK_DP")
    rc("R", "R13", "470", 403.86, 127, "LINK_RX", "LINK_DM")
    s.text("Decoupling", 27.94, 251.46, 2)
    for i, net in enumerate(("GND", "VBUS", "5V")):
        put(s, "power", "PWR_FLAG", f"#FLG{i + 1}", "PWR_FLAG", "", 223.52 + 10.16 * i, 261.62, {"1": net}, ref_at=(0, -2), val_at=(0, -4))


def schematic():
    s = Sheet("shoji")
    keys = matrix()
    dx, dy, x0, y0 = 27.94, 27.94, 50.8, 50.8
    s.text("Key matrix. Diodes conduct from column to row. Each key shows its label on the left / right half.", x0 - 20.32, 27.94, 2.5)

    def sw(c, r):
        return x0 + dx * c, y0 + dy * r
    for n, (r, c, *names) in enumerate(keys, 1):
        x, y = sw(c, r)
        s.symbol("Switch:SW_Push", f"SW{n}", "MX hot-swap", x + 5.08, y, 0, "shoji:SW_Kailh_Hotswap_MX_1u", "12", (0, -5.08), (0, 2.54), hide_value=True)
        s.symbol("Device:D", f"D{n}", "1N4148W", x + 10.16, y + 3.81, 90, "Diode_SMD:D_SOD-123", "12", (3.81, -1.27), (6.35, 1.27), lcsc="C81598")
        label = " / ".join(names).replace("\\", "\\\\").replace('"', '\\"')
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

    controller(s)
    for i in range(len(CFG["placement"]["holes"]) + 1):
        s.symbol("Mechanical:MountingHole", f"H{i + 1}", "M2", 325.12 + 12.7 * i, 241.3, 0, "MountingHole:MountingHole_2.2mm_M2", [], (0, -5.08), (0, 5.08), bom=False)

    s.used |= {("Switch", "SW_Push"), ("Device", "D"), ("Mechanical", "MountingHole")}
    libs = [stock(*u) for u in sorted(s.used)]
    return (f'(kicad_sch (version 20250114) (generator "shoji") (uuid "{s.root}") (paper "A3")\n'
            f'(title_block (title "shoji, both halves") (rev "0.2") (comment 1 "First draft, not reviewed"))\n'
            "(lib_symbols\n" + "\n".join(libs) + ")\n" + "\n".join(s.items)
            + '\n(sheet_instances (path "/" (page "1"))))\n')


def project(name):
    net_class = {"name": "Default", "clearance": 0.15, "track_width": 0.2, "via_diameter": 0.6, "via_drill": 0.3,
                 "microvia_diameter": 0.3, "microvia_drill": 0.1, "diff_pair_gap": 0.25, "diff_pair_width": 0.2,
                 "diff_pair_via_gap": 0.25, "bus_width": 12, "wire_width": 6, "line_style": 0,
                 "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)", "priority": 2147483647}
    return json.dumps({"board": {"design_settings": {"rule_severities": {"silk_edge_clearance": "ignore"}, "rules": {"min_clearance": 0.15, "min_track_width": 0.2, "min_copper_edge_clearance": 0.5,
                                                               "min_hole_to_hole": 0.25, "min_through_hole_diameter": 0.3}}},
                       "meta": {"filename": f"{name}.kicad_pro", "version": 3},
                       "net_settings": {"classes": [net_class], "meta": {"version": 4}}}, indent=2) + "\n"


def main():
    lib = HERE / "lib"
    pretty = lib / "shoji.pretty"
    pretty.mkdir(parents=True, exist_ok=True)
    (pretty / "SW_Kailh_Hotswap_MX_1u.kicad_mod").write_text(socket_footprint())
    d = HERE / "shoji"
    d.mkdir(exist_ok=True)
    (d / "shoji.kicad_sch").write_text(schematic())
    (d / "shoji.kicad_pro").write_text(project("shoji"))
    (d / "fp-lib-table").write_text('(fp_lib_table\n  (version 7)\n  (lib (name "shoji")(type "KiCad")(uri "${KIPRJMOD}/../lib/shoji.pretty")(options "")(descr "Parts for shoji"))\n)\n')


if __name__ == "__main__":
    main()
