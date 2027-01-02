# Circuit board

First draft. One board serves both hands: **the right half is the same board turned 180 degrees**, with its parts still on the back. It is fully routed and passes KiCad's electrical and design rule checks. **Nothing has been built or tested yet**, so read "Before ordering" below.

- `shoji/` is the KiCad 9 project. Open `shoji.kicad_pro`.
- `board.toml` holds the pins and placement. Key positions come from `../layout/layout.toml`.
- `build.sh` runs every check. `build.sh order` also writes the files for JLCPCB to `order/`. Both need Docker.
- `copper.py`, part of those checks, measures the connections that must be short: each supply pin to its own capacitor, the flash, the crystal and the USB resistors. It also checks that the two USB lines run side by side without changing layer. KiCad's rules don't notice when these take a long way round.
- `build.sh regenerate` rebuilds and reroutes the board after a change to either `.toml` file. It overwrites edits made in KiCad, and takes a few minutes.

## Left or right

On the right half, close the solder jumper JP1, marked RIGHT. Leave it open on the left half. Both halves take the same firmware, which reads the jumper and turns the rows around.

Turning the board has two effects on the right half:

- Its PC port faces you instead of away from you. Plug the computer into the left half, and use the right half's port for flashing.
- Its switches are turned too. Uniform keycaps such as DSA should be fine, but Cherry-profile caps can touch the switch housing on one row.

## What is on the board

The board factory solders everything on the back except the sockets. That side is the only one with solder parts, which keeps JLCPCB's cheaper "Economic" assembly possible.

| Ref | Part | Soldered by |
| --- | --- | --- |
| SW1-SW28 | MX switch in a Kailh CPG151101S11 hot-swap socket | hand |
| D1-D28 | 1N4148W diodes | factory |
| U1, U2, Y1 | RP2040, 16 MB flash, 12 MHz crystal | factory |
| J1 | USB-C to the computer, on the far edge of the left half (PC) | factory |
| J2 | USB-C to the other half, in the middle of the inner edge (LINK) | factory |
| U3, U5 | USBLC6-2SC6 static protection, one per port | factory |
| F1, D101, U4 | 500 mA resettable fuse, reverse-current diode, 3.3 V regulator | factory |
| SW101, SW102 | BOOT and RESET buttons | factory |
| JP1 | Solder jumper, closed on the right half | hand |
| H1-H5 | M2 screw holes | |

LCSC part numbers are in the schematic and in the exported parts list.

## The link port

LINK looks like USB-C but carries 5 V and serial data, not USB. Use an ordinary USB-C to USB-C cable between the two LINK ports, and only one USB cable to the computer.

**Don't plug LINK into a computer or charger.** Its 5 V pins are live whenever the keyboard has power, and power fed into them skips the fuse. The two halves can't push power back into the computer through the PC port.

## Ordering

One set needs two boards. JLCPCB makes at least 5 and assembles at least 2. Choose "Economic" assembly on the bottom side.

## Before ordering

- Print the board at full size and lay a real socket and USB-C connector on it. How far each was checked without real parts:

| Part | Checked against |
| --- | --- |
| BOOT and RESET buttons (TS-1187A) | The manufacturer's drawing: pads span 5 to 7 mm and 3 to 4.5 mm, the same as here |
| Hot-swap socket (CPG151101S11) | Pad size, hole size and hole spacing from a transcription of the datasheet. The distance from the holes to the pads only matches community footprints |
| USB-C (TYPE-C-31-M-12) | Two other published footprints, Keebio's and QEDA's. The manufacturer's drawing could not be read |

- Check the direction of every part in JLCPCB's preview. It counts some rotations differently from KiCad.
- Have someone review the power supply and the link, which are this project's own design. The chip, flash, crystal and USB follow Raspberry Pi's minimal RP2040 design example.
