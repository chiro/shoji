#!/bin/sh
# usage: hardware/build.sh [check|order|regenerate]     Needs Docker.
#
# check       (default) run every check on the schematic and board as they are
# order       check, then write the files JLCPCB needs to hardware/order/
# regenerate  rebuild and reroute everything from board.toml and layout.toml, then
#             check. This throws away edits made by hand in KiCad.
set -e
cd "$(dirname "$0")/.."
mode="${1:-check}"
case "$mode" in check | order | regenerate) ;; *) sed -n '2,7p' "hardware/build.sh"; exit 2 ;; esac
docker run --rm -u 0 -e PYTHONDONTWRITEBYTECODE=1 -e MODE="$mode" -v "$PWD:/work" -w /work/hardware "${KICAD_IMAGE:-kicad/kicad:9.0}" sh -ec '
mkdir -p reports ~/.config/kicad/9.0
cp /usr/share/kicad/template/*-lib-table ~/.config/kicad/9.0/
[ "$MODE" != regenerate ] || python3 generate.py
kicad-cli sch export netlist --format kicadxml -o /tmp/shoji.xml shoji/shoji.kicad_sch >/dev/null
python3 check.py /tmp/shoji.xml
if [ "$MODE" = regenerate ]; then
  python3 place.py /tmp/shoji.xml
  python3 route.py
fi
bad=0
kicad-cli sch erc --severity-all --exit-code-violations -o reports/erc.rpt shoji/shoji.kicad_sch || bad=1
kicad-cli pcb drc --severity-all --schematic-parity --exit-code-violations -o reports/drc.rpt shoji/shoji.kicad_pcb || bad=1
python3 copper.py 2>&1 | grep -v Debug > reports/copper.txt; tail -n 1 reports/copper.txt
grep -q "^Copper check passed" reports/copper.txt || bad=1
[ $bad = 0 ] || { echo "Problems found: see hardware/reports/"; exit 1; }
if [ "$MODE" = order ]; then
  rm -rf order; mkdir -p order /tmp/gerber
  kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.SilkS,B.SilkS,Edge.Cuts --subtract-soldermask -o /tmp/gerber/ shoji/shoji.kicad_pcb >/dev/null
  kicad-cli pcb export drill --excellon-separate-th -o /tmp/gerber/ shoji/shoji.kicad_pcb >/dev/null
  python3 -c "import shutil; shutil.make_archive(\"order/shoji-gerber\", \"zip\", \"/tmp/gerber\")"
  python3 order.py order
fi'
