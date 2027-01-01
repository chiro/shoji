"""Check the netlists KiCad exported against the intended circuit, and against
the firmware's own pin list. usage: check.py <left.xml> <right.xml>
"""
import json
import sys
import xml.etree.ElementTree as ET

from generate import CFG, HERE, MODULE, matrix

fw = json.loads((HERE.parent / "firmware/shoji/keyboard.json").read_text())
keys = matrix()
errors = []


def expect(what, got, want):
    if got != want:
        errors.append(f"{what}: got {got}, want {want}")


for side, path in zip(("left", "right"), sys.argv[1:]):
    where, members = {}, {}
    for net in ET.parse(path).getroot().iter("net"):
        nodes = {(n.get("ref"), n.get("pin")) for n in net.iter("node")}
        for node in nodes:
            where[node] = nodes
    gpio = {name: where["U1", str(i + 1)] for i, name in enumerate(MODULE) if name not in ("GND",)}
    gnd = where["U1", "3"]

    # Walk controller pin -> switch -> diode -> controller pin for every key,
    # starting from the pins the firmware will use.
    found = {}
    for c, pin in enumerate(fw["matrix_pins"]["cols"]):
        for ref, p in gpio[pin]:
            if ref.startswith("SW") and p == "1":
                beyond = where[ref, "2"] - {(ref, "2")}
                expect(f"{side} {ref} pin 2", len(beyond), 1)
                diode, anode = next(iter(beyond))
                expect(f"{side} {diode} anode pad", anode, "2")
                row = [r for r, q in enumerate(fw["matrix_pins"]["rows"]) if (diode, "1") in gpio[q]]
                expect(f"{side} {diode} cathode", len(row), 1)
                found[ref] = (row[0], c)
    expect(f"{side} key positions", found, {f"SW{n}": k[:2] for n, k in enumerate(keys, 1)})

    for pin, r, contact in ((fw["split"]["serial"]["pin"], "R1", "R1"), (CFG["link"]["spare"], "R2", "R2")):
        expect(f"{side} {pin}", gpio[pin], {("U1", str(MODULE.index(pin) + 1)), (r, "1")})
        expect(f"{side} jack {contact}", where["J1", contact], {(r, "2"), ("J1", contact)})
    expect(f"{side} jack tip", where["J1", "T"], {("U1", "24"), ("J1", "T")})
    hand = fw["split"]["handedness"]["pin"]
    expect(f"{side} hand pin", gpio[hand], {("U1", str(MODULE.index(hand) + 1)), ("R3", "1")})
    want_gnd = {("U1", "3"), ("U1", "4"), ("U1", "23"), ("J1", "S")} | ({("R3", "2")} if side == "right" else set())
    expect(f"{side} ground", gnd, want_gnd)
    if side == "left":
        expect("left hand pull-up", gpio["3V3"], {("U1", "21"), ("R3", "2")})

expect("diode direction", fw["diode_direction"], "COL2ROW")
(layout,) = fw["layouts"].values()
fw_keys = sorted(tuple(k["matrix"]) for k in layout["layout"])
rows = len(fw["matrix_pins"]["rows"])
expect("firmware layout", fw_keys, sorted([k[:2] for k in keys] + [(k[0] + rows, k[1]) for k in keys]))
if errors:
    sys.exit("PIN CHECK FAILED\n" + "\n".join(errors))
print(f"Pin check passed: {2 * len(keys)} keys, link and left/right pin agree between schematics and firmware")
