// Copyright 2027 chiro
// SPDX-License-Identifier: GPL-2.0-or-later
// Generated from layout/keymap.toml by firmware/make_keymap.py. Edit that file instead.
#include QMK_KEYBOARD_H

enum layers { BASE, META, SYMB };

const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [BASE] = LAYOUT_ortho_4x14(
        KC_ESC,   KC_TAB,   KC_Q,     KC_W,     KC_E,     KC_R,     KC_T,        KC_Y,     KC_U,     KC_I,     KC_O,     KC_P,     KC_LBRC,  KC_BSPC,
        KC_DEL,   KC_LCTL,  KC_A,     KC_S,     KC_D,     KC_F,     KC_G,        KC_H,     KC_J,     KC_K,     KC_L,     KC_SCLN,  KC_RBRC,  KC_ENT,
        MO(SYMB), KC_LSFT,  KC_Z,     KC_X,     KC_C,     KC_V,     KC_B,        KC_N,     KC_M,     KC_COMM,  KC_DOT,   KC_SLSH,  KC_UP,    KC_RSFT,
        KC_LGUI,  KC_LCTL,  KC_GRV,   KC_BSLS,  KC_LALT,  MO(META), KC_SPC,      KC_LGUI,  KC_QUOT,  KC_MINS,  KC_EQL,   KC_LEFT,  KC_DOWN,  KC_RGHT
    ),
    [META] = LAYOUT_ortho_4x14(
        _______,  KC_1,     KC_2,     KC_3,     KC_4,     KC_5,     KC_LBRC,     KC_RBRC,  KC_6,     KC_7,     KC_8,     KC_9,     KC_0,     _______,
        _______,  _______,  XXXXXXX,  KC_INT5,  KC_INT4,  KC_F11,   KC_F12,      KC_LEFT,  KC_DOWN,  KC_UP,    KC_RGHT,  XXXXXXX,  XXXXXXX,  _______,
        _______,  _______,  KC_F1,    KC_F2,    KC_F3,    KC_F4,    KC_F5,       KC_F6,    KC_F7,    KC_F8,    KC_F9,    KC_F10,   _______,  _______,
        _______,  _______,  _______,  _______,  _______,  MO(META), _______,     _______,  _______,  _______,  _______,  _______,  _______,  _______
    ),
    [SYMB] = LAYOUT_ortho_4x14(
        _______,  KC_EXLM,  KC_AT,    KC_HASH,  KC_DLR,   KC_PERC,  KC_LBRC,     KC_RBRC,  KC_CIRC,  KC_AMPR,  KC_ASTR,  KC_LPRN,  KC_RPRN,  _______,
        _______,  _______,  XXXXXXX,  XXXXXXX,  XXXXXXX,  XXXXXXX,  KC_LPRN,     KC_RPRN,  XXXXXXX,  XXXXXXX,  XXXXXXX,  XXXXXXX,  XXXXXXX,  _______,
        MO(SYMB), _______,  XXXXXXX,  XXXXXXX,  XXXXXXX,  XXXXXXX,  KC_LCBR,     KC_RCBR,  XXXXXXX,  XXXXXXX,  XXXXXXX,  XXXXXXX,  _______,  _______,
        _______,  _______,  _______,  _______,  _______,  _______,  _______,     _______,  _______,  _______,  _______,  _______,  _______,  _______
    ),
};
