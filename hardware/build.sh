#!/bin/sh
# usage: hardware/build.sh [check|order|regenerate]     Needs Docker.
#
# check       (default) run every check on the schematics and boards as they are
# order       check, then join both halves into one panel and write the files
#             JLCPCB needs to hardware/order/
# regenerate  rebuild and reroute everything from board.toml and layout.toml, then
#             check. This throws away edits made by hand in KiCad.
set -e
cd "$(dirname "$0")/.."
mode="${1:-check}"
case "$mode" in check | order | regenerate) ;; *) sed -n '2,8p' "hardware/build.sh"; exit 2 ;; esac
docker run --rm -u 0 -e PYTHONDONTWRITEBYTECODE=1 -e MODE="$mode" -v "$PWD:/work" -w /work/hardware "${KICAD_IMAGE:-kicad/kicad:9.0}" sh -ec '
mkdir -p /tmp/out reports ~/.config/kicad/9.0
cp /usr/share/kicad/template/*-lib-table ~/.config/kicad/9.0/
[ "$MODE" != regenerate ] || python3 generate.py
for s in left right; do
  kicad-cli sch export netlist --format kicadxml -o /tmp/out/$s.xml shoji-$s/shoji-$s.kicad_sch >/dev/null
done
python3 check.py /tmp/out/left.xml /tmp/out/right.xml
if [ "$MODE" = regenerate ]; then
  for s in left right; do python3 place.py $s /tmp/out/$s.xml; done
  python3 route.py left & left=$!
  python3 route.py right
  wait $left
fi
bad=0
for s in left right; do
  kicad-cli sch erc --severity-all --exit-code-violations -o reports/$s-erc.rpt shoji-$s/shoji-$s.kicad_sch || bad=1
  kicad-cli pcb drc --severity-all --schematic-parity --exit-code-violations -o reports/$s-drc.rpt shoji-$s/shoji-$s.kicad_pcb || bad=1
done
[ $bad = 0 ] || { echo "Problems found: see hardware/reports/"; exit 1; }
if [ "$MODE" = order ]; then
  rm -rf order; mkdir -p order /tmp/out/gerber
  python3 panel.py order
  kicad-cli pcb drc --severity-all --exit-code-violations -o reports/panel-drc.rpt order/shoji-panel.kicad_pcb
  kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.SilkS,B.SilkS,Edge.Cuts --subtract-soldermask -o /tmp/out/gerber/ order/shoji-panel.kicad_pcb >/dev/null
  kicad-cli pcb export drill --excellon-separate-th -o /tmp/out/gerber/ order/shoji-panel.kicad_pcb >/dev/null
  python3 -c "import shutil; shutil.make_archive(\"order/shoji-panel-gerber\", \"zip\", \"/tmp/out/gerber\")"
  python3 order.py order
  rm -f order/fp-lib-table order/*.kicad_prl order/*.kicad_pro
fi'
