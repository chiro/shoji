# Circuit boards

First draft, one board per half. Both boards are fully routed and pass KiCad's electrical and design rule checks. **Nothing has been built or tested yet**, so read "Before ordering" below.

- `shoji-left/` and `shoji-right/` are KiCad 9 projects. Open the `.kicad_pro` file.
- `board.toml` holds the pins and placement. Key positions come from `../layout/layout.toml`.
- `build.sh` runs every check. `build.sh order` also writes the files for JLCPCB to `order/`. Both need Docker.
- `build.sh regenerate` rebuilds and reroutes both boards after a change to either `.toml` file. It overwrites edits made in KiCad, and takes a few minutes.

## What is on each board

The board factory solders everything on the back except the sockets. That side is the only one with solder parts, which keeps JLCPCB's cheaper "Economic" assembly possible.

| Ref | Part | Soldered by |
| --- | --- | --- |
| SW1-SW28 | MX switch in a Kailh CPG151101S11 hot-swap socket | hand |
| D1-D28 | 1N4148W diodes | factory |
| U1, U2, Y1 | RP2040, 16 MB flash, 12 MHz crystal | factory |
| J1 | USB-C to the computer, on the top edge (PC) | factory |
| J2 | USB-C to the other half, on the inner edge (LINK) | factory |
| U3, U5 | USBLC6-2SC6 static protection, one per port | factory |
| F1, D101, U4 | 500 mA resettable fuse, reverse-current diode, 3.3 V regulator | factory |
| SW101, SW102 | BOOT and RESET buttons | factory |
| H1-H5 | M2 screw holes | |

LCSC part numbers are in the schematics and in the exported parts list.

## The link port

LINK looks like USB-C but carries 5 V and serial data, not USB. Use an ordinary USB-C to USB-C cable between the two LINK ports, and only one USB cable to the computer.

**Don't plug LINK into a computer or charger.** Its 5 V pins are live whenever the keyboard has power, and power fed into them skips the fuse. The two halves can't push power back into the computer through the PC port.

## Before ordering

- Compare the socket, USB-C and button footprints with real parts or manufacturer drawings. Print the board at full size and lay the parts on it.
- Check the direction of every part in JLCPCB's preview. It counts some rotations differently from KiCad.
- Have someone review the power supply and the link, which are this project's own design. The chip, flash, crystal and USB follow Raspberry Pi's minimal RP2040 design example.
