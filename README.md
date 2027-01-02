# shoji

A split keyboard with an ortholinear layout: keys sit in a straight grid, with no row or column stagger.

## Design brief (draft 2)

Nothing here is built yet. **Guess** marks a choice made without the owner's input. **Confirmed** marks a choice the owner has made.

| Choice | Recommendation | Why | Status |
| --- | --- | --- | --- |
| Key count | 56 keys, 28 per half | Same count as the owner's current Ergo42. With socketed switches, unused keys can be left off to try a smaller layout. | Confirmed |
| Grid | 4 rows × 7 columns per half, all positions filled | Same arrangement as the Ergo42, so little needs relearning. Numbers and symbols go on layers. | Confirmed |
| Thumb keys | The bottom-row keys nearest the centre, all 1u | Staying on the grid keeps the layout truly ortholinear, and one keycap size fits everywhere. | Guess |
| Meta key | Under the right thumb's resting position | The owner uses a tiling window manager and wants Meta easy to press. | Guess |
| Switches | Full-height MX style, Gateron Smoothie | A light linear switch, which the owner prefers. | Confirmed |
| Switch mounting | Hot-swap sockets, soldered by hand | Switches can be changed without soldering. Having the sockets fitted by the factory needs a dearer service. | Confirmed |
| Key spacing | 19.05 mm × 19.05 mm | The standard spacing for MX keycaps. | Confirmed |
| Connection | Wired, to the computer and between halves | No batteries, charging or pairing to get right in a first version. | Confirmed |
| Cable between halves | USB-C, carrying power and serial data but not USB | The factory can fit the connector, and its contacts don't short each other while it is being plugged in, as TRRS contacts can. | Confirmed |
| Circuit board | One design for both halves. The right half is the same board turned 180 degrees, with a solder jumper closed | Only one board to make, and the parts stay on the back of both halves. | Confirmed |
| Controller | An RP2040 chip on each board | The factory can fit it along with the other small parts. | Confirmed |
| Firmware | QMK | [Fully supports wired split keyboards on the RP2040](https://docs.qmk.fm/platformdev_rp2040). | Guess |
| Case | 3D-printed tray with a switch plate, flat, no tilt | Cheap to revise. One shape can probably fit both halves. | Not decided |
| Assembly | JLCPCB fits everything except the sockets, all on the back | One-sided assembly is the cheaper kind, and leaves only large parts to solder by hand. | Confirmed |

### Layout

The exact positions are in `layout/layout.toml` (see [Key layout](#key-layout)).

```text
 Left half                 Right half
 [ ][ ][ ][ ][ ][ ][ ]     [ ][ ][ ][ ][ ][ ][ ]
 [ ][ ][ ][ ][ ][ ][ ]     [ ][ ][ ][ ][ ][ ][ ]
 [ ][ ][ ][ ][ ][ ][ ]     [ ][ ][ ][ ][ ][ ][ ]
 [ ][ ][ ][ ][ ][ ][ ]     [ ][ ][ ][ ][ ][ ][ ]
```

### Known risks

- The port between the halves (LINK) looks like USB-C but is not USB. Don't plug it into a computer or charger. See [the circuit board notes](hardware/README.md#the-link-port).
- The power supply and the link are this project's own design, and nothing has been tested yet.

### Not in version 1

Displays, lighting, rotary encoders, trackballs and adjustable tilt are left out to keep the first build simple (guess).

## Key layout

- `layout/layout.toml` holds the key positions. Edit this one.
- `layout/print/` holds the full-size PDFs for A4 and US Letter, one page per half.
- `layout/keymap.toml` holds the draft keymap, drawn in `layout/print/shoji-keymap.svg` by `layout/draw_keymap.py`.
- `layout/draw.py` redraws the PDFs from the positions: `pip install reportlab`, then `python3 layout/draw.py`.

Print at 100% / actual size and check that both rulers on the page measure 100 mm.

## Circuit board and firmware

- `hardware/` holds the KiCad project, its checks and the script that writes the order files. See [hardware/README.md](hardware/README.md).
- `firmware/` holds the QMK keyboard definition. `firmware/build.sh` checks and builds it.
