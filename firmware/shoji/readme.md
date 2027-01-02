# shoji

A 56-key split ortholinear keyboard, 4 rows by 7 columns per half.

* Keyboard maintainer: [chiro](https://github.com/chiro)
* Hardware: one Adafruit KB2040 per half, TRRS link. First draft, not built yet.

Build: `qmk compile -kb shoji -km default`. Flash both halves with the same file.

Bootloader: hold the outer top key (Esc or Bksp) while plugging that half in, or hold the BOOT button while plugging it in.

`keymaps/default/keymap.c` is generated: edit `layout/keymap.toml` in the shoji repository and run `python3 firmware/make_keymap.py`.
