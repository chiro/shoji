#!/bin/sh
# Regenerate the schematics and boards, then run every check. Needs Docker.
# It overwrites edits made by hand in KiCad, except on a board that has tracks.
set -e
cd "$(dirname "$0")/.."
docker run --rm -u 0 -e PYTHONDONTWRITEBYTECODE=1 -v "$PWD:/work" -w /work/hardware "${KICAD_IMAGE:-kicad/kicad:9.0}" sh -ec '
python3 generate.py
mkdir -p /tmp/out reports ~/.config/kicad/9.0
cp /usr/share/kicad/template/*-lib-table ~/.config/kicad/9.0/
for s in left right; do
  kicad-cli sch export netlist --format kicadxml -o /tmp/out/$s.xml shoji-$s/shoji-$s.kicad_sch >/dev/null
  python3 place.py $s /tmp/out/$s.xml
done
python3 check.py /tmp/out/left.xml /tmp/out/right.xml
for s in left right; do
  kicad-cli sch erc --severity-all -o reports/$s-erc.rpt shoji-$s/shoji-$s.kicad_sch
  kicad-cli pcb drc --severity-all --schematic-parity -o reports/$s-drc.rpt shoji-$s/shoji-$s.kicad_pcb
done'
