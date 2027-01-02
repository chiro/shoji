"""Write JLCPCB's parts list and placement list for one board.

usage: order.py <left|right> <output directory>

Only parts with an LCSC number are listed, so the sockets and screw holes are
left out. JLCPCB counts some rotations differently from KiCad: compare every
part with the board in its preview before paying.
"""
import csv
import pathlib
import sys

import pcbnew

from generate import HERE

side, out = sys.argv[1], pathlib.Path(sys.argv[2])
board = pcbnew.LoadBoard(str(HERE / f"shoji-{side}/shoji-{side}.kicad_pcb"))
groups, rows = {}, []
for fp in sorted(board.GetFootprints(), key=lambda f: (f.GetReference()[0], int("".join(filter(str.isdigit, f.GetReference()))))):
    if not fp.HasField("LCSC"):
        continue
    assert fp.IsFlipped(), f"{fp.GetReference()} is on the front, which Economic assembly can't do together with the back"
    ref, at = fp.GetReference(), fp.GetPosition()
    groups.setdefault((fp.GetValue(), str(fp.GetFPID().GetLibItemName()), fp.GetFieldText("LCSC")), []).append(ref)
    rows.append([ref, f"{pcbnew.ToMM(at.x):.3f}mm", f"{-pcbnew.ToMM(at.y):.3f}mm", "Bottom", f"{fp.GetOrientationDegrees() % 360:g}"])
with open(out / f"shoji-{side}-parts.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    w.writerows([value, ",".join(refs), package, lcsc] for (value, package, lcsc), refs in groups.items())
with open(out / f"shoji-{side}-placement.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    w.writerows(rows)
print(f"shoji-{side}: {len(rows)} parts to assemble, {len(groups)} kinds")
