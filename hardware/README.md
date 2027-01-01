# Circuit boards

First draft, one board per half. **Every part is placed, but no copper is routed yet**, so these boards can't be ordered.

- `shoji-left/` and `shoji-right/` are KiCad 9 projects. Open the `.kicad_pro` file.
- `board.toml` holds the pins, resistor values and placement. Key positions come from `../layout/layout.toml`.
- `build.sh` regenerates both projects and runs every check. It needs Docker. It overwrites edits made in KiCad, except that it won't replace a board that has tracks.

To move keys, edit `../layout/layout.toml` and run `build.sh`. Do this before routing.

## What is on each board

| Ref | Part | Side |
| --- | --- | --- |
| SW1-SW21 | MX switch in a Kailh CPG151101S11 hot-swap socket | switch on top, socket on the back |
| D1-D21 | 1N4148W, SOD-123 | back |
| U1 | Adafruit KB2040 on pin headers, parts side up | top |
| J1 | PJ-320A 4-pole jack | top |
| R1, R2 | 470 ohm, 0805, in series with the link wires | back |
| R3 | 10k, 0805, to 3V3 on the left board and GND on the right | back |
| H1-H5 | M2 screw holes | |

Unplug USB before plugging or unplugging the cable between the halves.

## Check against real parts before ordering

The socket and jack footprints were compared with published community footprints, and the controller's pin order with QMK. None was checked against a manufacturer drawing or a real part. Print the board at full size and lay the parts on it.
