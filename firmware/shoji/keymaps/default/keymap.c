// Copyright 2027 chiro
// SPDX-License-Identifier: GPL-2.0-or-later
#include QMK_KEYBOARD_H

enum layers { BASE, LOWER, RAISE, ADJUST };

// GUESS: BASE follows layout/layout.toml. The other layers are a starting point.
const uint16_t PROGMEM keymaps[][MATRIX_ROWS][MATRIX_COLS] = {
    [BASE] = LAYOUT_split_3x6_3(
        KC_TAB,  KC_Q,    KC_W,    KC_E,    KC_R,       KC_T,         KC_Y,    KC_U,       KC_I,    KC_O,    KC_P,    KC_BSPC,
        KC_LCTL, KC_A,    KC_S,    KC_D,    KC_F,       KC_G,         KC_H,    KC_J,       KC_K,    KC_L,    KC_SCLN, KC_QUOT,
        KC_LSFT, KC_Z,    KC_X,    KC_C,    KC_V,       KC_B,         KC_N,    KC_M,       KC_COMM, KC_DOT,  KC_SLSH, KC_RSFT,
                                   KC_LGUI, MO(LOWER),  KC_SPC,       KC_ENT,  MO(RAISE),  KC_LALT
    ),
    // Numbers and arrows
    [LOWER] = LAYOUT_split_3x6_3(
        KC_ESC,  KC_1,    KC_2,    KC_3,    KC_4,       KC_5,         KC_6,    KC_7,       KC_8,    KC_9,    KC_0,    KC_DEL,
        _______, XXXXXXX, XXXXXXX, XXXXXXX, XXXXXXX,    XXXXXXX,      KC_LEFT, KC_DOWN,    KC_UP,   KC_RGHT, XXXXXXX, XXXXXXX,
        _______, XXXXXXX, XXXXXXX, XXXXXXX, XXXXXXX,    XXXXXXX,      KC_HOME, KC_PGDN,    KC_PGUP, KC_END,  XXXXXXX, _______,
                                   _______, _______,    _______,      _______, _______,    _______
    ),
    // Symbols
    [RAISE] = LAYOUT_split_3x6_3(
        KC_ESC,  KC_EXLM, KC_AT,   KC_HASH, KC_DLR,     KC_PERC,      KC_CIRC, KC_AMPR,    KC_ASTR, KC_LPRN, KC_RPRN, KC_DEL,
        _______, XXXXXXX, XXXXXXX, XXXXXXX, XXXXXXX,    XXXXXXX,      KC_MINS, KC_EQL,     KC_LBRC, KC_RBRC, KC_BSLS, KC_GRV,
        _______, XXXXXXX, XXXXXXX, XXXXXXX, XXXXXXX,    XXXXXXX,      KC_UNDS, KC_PLUS,    KC_LCBR, KC_RCBR, KC_PIPE, KC_TILD,
                                   _______, _______,    _______,      _______, _______,    _______
    ),
    // Lower and Raise together: function keys, media, and the bootloader
    [ADJUST] = LAYOUT_split_3x6_3(
        QK_BOOT, KC_F1,   KC_F2,   KC_F3,   KC_F4,      KC_F5,        KC_F6,   KC_F7,      KC_F8,   KC_F9,   KC_F10,  QK_BOOT,
        _______, XXXXXXX, XXXXXXX, XXXXXXX, XXXXXXX,    XXXXXXX,      KC_MPLY, KC_VOLD,    KC_VOLU, KC_MUTE, KC_F11,  KC_F12,
        _______, XXXXXXX, XXXXXXX, XXXXXXX, XXXXXXX,    XXXXXXX,      XXXXXXX, XXXXXXX,    XXXXXXX, XXXXXXX, XXXXXXX, _______,
                                   _______, _______,    _______,      _______, _______,    _______
    ),
};

layer_state_t layer_state_set_user(layer_state_t state) {
    return update_tri_layer_state(state, LOWER, RAISE, ADJUST);
}
