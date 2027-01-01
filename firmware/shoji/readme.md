# shoji

A 42-key split ortholinear keyboard, 3x6 plus three thumb keys per half.

* Keyboard maintainer: [chiro](https://github.com/chiro)
* Hardware: one Adafruit KB2040 per half, TRRS link. First draft, not built yet.

Build: `qmk compile -kb shoji -km default`. Flash both halves with the same file.

Bootloader: hold the outer top key (Tab or Backspace) while plugging that half in, hold the BOOT button while plugging it in, or press Lower + Raise + an outer top key.
