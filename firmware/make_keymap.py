#!/usr/bin/env python3
"""Write the QMK keymap from ../layout/keymap.toml. Needs Python 3.11+."""
import pathlib
import tomllib

HERE = pathlib.Path(__file__).resolve().parent
KEYS = {
    "Esc": "KC_ESC", "Tab": "KC_TAB", "Bksp": "KC_BSPC", "Del": "KC_DEL", "Enter": "KC_ENT", "Space": "KC_SPC",
    "GUI": "KC_LGUI", "Alt": "KC_LALT", "META": "MO(META)", "SYMB": "MO(SYMB)", "無変換": "KC_INT5", "変換": "KC_INT4",
    "←": "KC_LEFT", "↓": "KC_DOWN", "↑": "KC_UP", "→": "KC_RGHT", "": "XXXXXXX",
    "[": "KC_LBRC", "]": "KC_RBRC", ";": "KC_SCLN", ",": "KC_COMM", ".": "KC_DOT", "/": "KC_SLSH", "`": "KC_GRV",
    "\\": "KC_BSLS", "'": "KC_QUOT", "-": "KC_MINS", "=": "KC_EQL", "!": "KC_EXLM", "@": "KC_AT", "#": "KC_HASH",
    "$": "KC_DLR", "%": "KC_PERC", "^": "KC_CIRC", "&": "KC_AMPR", "*": "KC_ASTR", "(": "KC_LPRN", ")": "KC_RPRN",
    "{": "KC_LCBR", "}": "KC_RCBR",
}
KEYS |= {c: f"KC_{c}" for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"} | {f"F{n}": f"KC_F{n}" for n in range(1, 13)}


def code(label, col, cols):
    if len(label) > 1 and label[0] == "(":
        return "_______"
    if label in ("Shift", "Ctrl"):  # left or right by position
        side = "L" if col < cols / 2 else "R"
        return f"KC_{side}{'SFT' if label == 'Shift' else 'CTL'}"
    return KEYS[label]


def main():
    layers = tomllib.loads((HERE.parent / "layout/keymap.toml").read_text())["layer"]
    names = [layer["name"] for layer in layers]
    out = ["// Copyright 2027 chiro", "// SPDX-License-Identifier: GPL-2.0-or-later",
           "// Generated from layout/keymap.toml by firmware/make_keymap.py. Edit that file instead.",
           "#include QMK_KEYBOARD_H", "", f"enum layers {{ {', '.join(names)} }};", "",
           "const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {"]
    for layer in layers:
        rows = []
        for row in layer["rows"]:
            cells = [code(label, i, len(row)) for i, label in enumerate(row)]
            half = len(cells) // 2
            rows.append("        " + "    ".join(" ".join(f"{c + ',':<9}" for c in part) for part in (cells[:half], cells[half:])).rstrip())
        rows[-1] = rows[-1].rstrip(",")
        out += [f"    [{layer['name']}] = LAYOUT_ortho_4x14(", *rows, "    ),"]
    out.append("};")
    path = HERE / "shoji/keymaps/default/keymap.c"
    path.write_text("\n".join(out) + "\n")
    print(path)


if __name__ == "__main__":
    main()
