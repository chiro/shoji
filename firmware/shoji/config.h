// Copyright 2027 chiro
// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

// Link between the halves, over the D+ and D- wires of a USB-C cable. Both halves
// are wired the same way, so the firmware swaps the two pins on one of them.
#define SERIAL_USART_FULL_DUPLEX
#define SERIAL_USART_TX_PIN GP12
#define SERIAL_USART_RX_PIN GP13
#define SERIAL_USART_PIN_SWAP

// High on the half whose PC port has power
#define USB_VBUS_PIN GP14
