"""Write JLCPCB's parts list and placement list for the panel.

usage: order.py <directory with shoji-panel.kicad_pcb>

Only parts with an LCSC number are listed, so the sockets and screw holes are
left out. JLCPCB counts some rotations differently from KiCad: compare every
part with the board in its preview before paying.
"""
import csv
import pathlib
import re
import sys

import pcbnew

out = pathlib.Path(sys.argv[1])
board = pcbnew.LoadBoard(str(out / "shoji-panel.kicad_pcb"))
groups, rows = {}, []


def number(fp):
    """LD12 sorts after RD2 and before RD12."""
    half, kind, n = re.fullmatch(r"(.)(\D+)(\d+)", fp.GetReference()).groups()
    return kind, int(n), half


for fp in sorted(board.GetFootprints(), key=number):
    if not fp.HasField("LCSC"):
        continue
    assert fp.IsFlipped(), f"{fp.GetReference()} is on the front, which Economic assembly can't do together with the back"
    ref, at = fp.GetReference(), fp.GetPosition()
    groups.setdefault((fp.GetValue(), str(fp.GetFPID().GetLibItemName()), fp.GetFieldText("LCSC")), []).append(ref)
    rows.append([ref, f"{pcbnew.ToMM(at.x):.3f}mm", f"{-pcbnew.ToMM(at.y):.3f}mm", "Bottom", f"{fp.GetOrientationDegrees() % 360:g}"])
with open(out / "shoji-panel-parts.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    w.writerows([value, ",".join(refs), package, lcsc] for (value, package, lcsc), refs in groups.items())
with open(out / "shoji-panel-placement.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    w.writerows(rows)
print(f"panel: {len(rows)} parts to assemble, {len(groups)} kinds")
