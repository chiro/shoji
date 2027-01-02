# shoji

A split keyboard with an ortholinear layout: keys sit in a straight grid, with no row or column stagger.

## Design brief (draft 1)

Nothing here is built yet. **Guess** marks a choice made without the owner's input. **Confirmed** marks a choice the owner has made.

| Choice | Recommendation | Why | Status |
| --- | --- | --- | --- |
| Key count | 56 keys, 28 per half | Same count as the owner's current Ergo42. With socketed switches, unused keys can be left off to try a smaller layout. | Confirmed |
| Grid | 4 rows × 7 columns per half, all positions filled | Same arrangement as the Ergo42, so little needs relearning. Numbers and symbols go on layers. | Confirmed |
| Thumb keys | The bottom-row keys nearest the centre, all 1u | Staying on the grid keeps the layout truly ortholinear, and one keycap size fits everywhere. | Guess |
| Meta key | Under the right thumb's resting position | The owner uses a tiling window manager and wants Meta easy to press. | Guess |
| Switches | Full-height MX style | Widest choice of switches and keycaps. | Confirmed |
| Switch mounting | Hot-swap sockets | Switches can be changed without soldering. | Guess |
| Key spacing | 19.05 mm × 19.05 mm | The standard spacing for MX keycaps. It follows from the switch choice. | Guess |
| Connection | Wired, to the computer and between halves | No batteries, charging or pairing to get right in a first version. | Confirmed |
| Cable between halves | TRRS | [The most common choice for split keyboards](https://develop-docs.qmk.fm/features/split_keyboard), and easy to find. | Guess |
| Controller | One RP2040 board per half, in the Pro Micro footprint | Supported by QMK, and several boards share the footprint. | Guess |
| Firmware | QMK | [Fully supports wired split keyboards on the RP2040](https://docs.qmk.fm/platformdev_rp2040). | Guess |
| Case | 3D-printed tray with a switch plate, flat, no tilt | Cheap to revise while the layout is still changing. | Guess |
| Assembly | Hand-soldered, on a factory-made bare circuit board | Few enough parts to solder by hand, with no assembly setup cost for a small run. | Guess |

### Layout

The exact positions are in `layout/layout.toml` (see [Key layout](#key-layout)).

```text
 Left half                 Right half
 [ ][ ][ ][ ][ ][ ][ ]     [ ][ ][ ][ ][ ][ ][ ]
 [ ][ ][ ][ ][ ][ ][ ]     [ ][ ][ ][ ][ ][ ][ ]
 [ ][ ][ ][ ][ ][ ][ ]     [ ][ ][ ][ ][ ][ ][ ]
 [ ][ ][ ][ ][ ][ ][ ]     [ ][ ][ ][ ][ ][ ][ ]
```

### Known risk

The TRRS cable carries power, so plugging or unplugging it while USB is connected [can short the controller](https://develop-docs.qmk.fm/features/split_keyboard). Always disconnect USB first.

### Not in version 1

Displays, lighting, rotary encoders, trackballs and adjustable tilt are left out to keep the first build simple (guess).

## Key layout

- `layout/layout.toml` holds the key positions. Edit this one.
- `layout/print/` holds the full-size PDFs for A4 and US Letter, one page per half.
- `layout/keymap.toml` holds the draft keymap, drawn in `layout/print/shoji-keymap.svg` by `layout/draw_keymap.py`.
- `layout/draw.py` redraws the PDFs from the positions: `pip install reportlab`, then `python3 layout/draw.py`.

Print at 100% / actual size and check that both rulers on the page measure 100 mm.
