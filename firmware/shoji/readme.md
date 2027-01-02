# shoji

A 56-key split ortholinear keyboard, 4 rows by 7 columns per half.

* Keyboard maintainer: [chiro](https://github.com/chiro)
* Hardware: the same RP2040 board for each half, turned 180 degrees and with its RIGHT jumper soldered on the right half, joined by a USB-C cable that carries 5 V and serial. First draft, not built yet.

Build: `qmk compile -kb shoji -km default`. Flash both halves with the same file.

Bootloader: hold the outer top key (Esc or Bksp) while plugging that half in, or hold the BOOT button while plugging it in or pressing RESET.

`keymaps/default/keymap.c` is generated: edit `layout/keymap.toml` in the shoji repository and run `python3 firmware/make_keymap.py`.
