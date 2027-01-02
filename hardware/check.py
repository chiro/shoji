"""Check the netlists KiCad exported against the intended circuit, and against
the firmware's own pin list. usage: check.py <netlist.xml>
"""
import json
import re
import sys
import xml.etree.ElementTree as ET

from generate import CFG, GPIO, HERE, matrix

fw = json.loads((HERE.parent / "firmware/shoji/keyboard.json").read_text())
keys = matrix()
errors = []


def expect(what, got, want):
    if got != want:
        errors.append(f"{what}: got {got}, want {want}")


# The same board is checked as a left half and, turned 180 degrees, as a right half.
last_row = len(CFG["matrix"]["rows"]) - 1
for side, fw_pins in (("left", fw["matrix_pins"]), ("right", fw["split"]["matrix_pins"]["right"])):
    where = {}
    for net in ET.parse(sys.argv[1]).getroot().iter("net"):
        nodes = frozenset((n.get("ref"), n.get("pin")) for n in net.iter("node"))
        for node in nodes:
            where[node] = nodes

    def chip(gpio):
        return where["U1", GPIO[gpio]]

    def same(what, *pins):
        """All the pins share one net, and nothing else is on it."""
        expect(f"{side} {what}", sorted(where[pins[0]]), sorted(pins))

    def through(ref, a="1", b="2"):
        return where[ref, a], where[ref, b]

    # Walk controller pin -> switch -> diode -> controller pin for every key,
    # starting from the pins the firmware will use.
    found = {}
    for c, pin in enumerate(fw_pins["cols"]):
        for ref, p in chip(pin):
            if ref.startswith("SW") and p == "1":
                beyond = where[ref, "2"] - {(ref, "2")}
                expect(f"{side} {ref} pin 2", len(beyond), 1)
                diode, anode = next(iter(beyond))
                expect(f"{side} {diode} anode pad", anode, "2")
                row = [r for r, q in enumerate(fw_pins["rows"]) if (diode, "1") in chip(q)]
                expect(f"{side} {diode} cathode", len(row), 1)
                found[ref] = (row[0], c)
    expect(f"{side} key positions", found, {f"SW{n}": (r if side == "left" else last_row - r, c) for n, (r, c, *_) in enumerate(keys, 1)})

    # Supply pins, from the RP2040 datasheet's pin table
    v33, v11, gnd = where["U1", "1"], where["U1", "45"], where["U1", "57"]
    expect(f"{side} 3V3 chip pins", {p for r, p in v33 if r == "U1"}, {"1", "10", "22", "33", "42", "49", "43", "44", "48"})
    expect(f"{side} 1V1 chip pins", {p for r, p in v11 if r == "U1"}, {"23", "45", "50"})
    expect(f"{side} ground chip pins", {p for r, p in gnd if r == "U1"}, {"19", "57"})
    expect(f"{side} 1V1 only feeds the chip", {r[0] for r, _ in v11}, {"U", "C"})
    expect(f"{side} flash supply", (("U2", "8") in v33, ("U2", "4") in gnd), (True, True))
    expect(f"{side} regulator", [n in s for n, s in ((("U4", "5"), v33), (("U4", "2"), gnd), (("U4", "3"), where["U4", "1"]))], [True] * 3)
    for what, chip_pin, flash in (("clock", "52", "6"), ("D0", "53", "5"), ("D1", "55", "2"), ("D2", "54", "3"), ("D3", "51", "7")):
        same(f"flash {what}", ("U1", chip_pin), ("U2", flash))
    same("flash select", ("U1", "56"), ("U2", "1"), ("R1", "1"), ("R2", "2"))
    same("boot button", ("R1", "2"), ("SW101", "1"))
    same("reset", ("U1", "26"), ("SW102", "1"), ("R3", "2"))
    same("crystal in", ("U1", "20"), ("Y1", "1"), ("C1", "1"))
    same("crystal out", ("U1", "21"), ("R4", "1"))
    same("crystal drive", ("R4", "2"), ("Y1", "3"), ("C2", "1"))
    same("USB D- chip side", ("U1", "46"), ("R7", "2"))
    same("USB D+ chip side", ("U1", "47"), ("R8", "2"))
    same("USB D- plug side", ("R7", "1"), ("J1", "A7"), ("J1", "B7"), ("U3", "1"), ("U3", "6"))
    same("USB D+ plug side", ("R8", "1"), ("J1", "A6"), ("J1", "B6"), ("U3", "3"), ("U3", "4"))
    for cc, r in (("A5", "R5"), ("B5", "R6")):
        same(f"USB {cc}", ("J1", cc), (r, "1"))
        expect(f"{side} {r} to ground", (r, "2") in gnd, True)
    vbus = where["J1", "A4"]
    expect(f"{side} VBUS", vbus, {("J1", p) for p in ("A4", "A9", "B4", "B9")} | {("U3", "5"), ("F1", "1"), ("R9", "1")})
    same("fuse to diode", ("F1", "2"), ("D101", "2"))
    expect(f"{side} 5V", {("D101", "1"), ("U4", "1"), ("C3", "1")} <= where["U4", "1"], True)
    same("link TX", ("U1", GPIO[CFG["pins"]["link_tx"]]), ("R12", "1"))
    same("link RX", ("U1", GPIO[CFG["pins"]["link_rx"]]), ("R13", "1"))
    same("link D+", ("R12", "2"), ("J2", "A6"), ("J2", "B6"), ("U5", "1"), ("U5", "6"))
    same("link D-", ("R13", "2"), ("J2", "A7"), ("J2", "B7"), ("U5", "3"), ("U5", "4"))
    expect(f"{side} link 5V", {("J2", p) for p in ("A4", "A9", "B4", "B9")} <= where["U4", "1"], True)
    for cc in ("A5", "B5"):
        same(f"link {cc} open", ("J2", cc))
    config = (HERE.parent / "firmware/shoji/config.h").read_text()
    defined = dict(re.findall(r"#define (\w+) (GP\d+)", config))
    expect("firmware link pins", (defined.get("SERIAL_USART_TX_PIN"), defined.get("SERIAL_USART_RX_PIN")), (CFG["pins"]["link_tx"], CFG["pins"]["link_rx"]))
    detect = defined.get("USB_VBUS_PIN")
    same("USB sense", ("U1", GPIO[detect]), ("R9", "2"), ("R10", "1"))
    hand = fw["split"]["handedness"]["pin"]
    same("hand pin", ("U1", GPIO[hand]), ("R11", "2"), ("JP1", "1"))
    expect("hand levels", (("R11", "1") in v33, ("JP1", "2") in gnd), (True, True))

expect("diode direction", fw["diode_direction"], "COL2ROW")
(layout,) = fw["layouts"].values()
fw_keys = sorted(tuple(k["matrix"]) for k in layout["layout"])
rows = len(fw["matrix_pins"]["rows"])
expect("firmware layout", fw_keys, sorted([k[:2] for k in keys] + [(k[0] + rows, k[1]) for k in keys]))
if errors:
    sys.exit("CIRCUIT CHECK FAILED\n" + "\n".join(errors))
print(f"Circuit check passed: {2 * len(keys)} keys, supply, flash, clock, USB, link and left/right jumper")
