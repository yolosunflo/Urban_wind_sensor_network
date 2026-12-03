#pragma once
// Copy this file to secrets.h and fill it from the TTN console (End device -> Overview).
// secrets.h is in .gitignore: never commit real keys.
#include <stdint.h>
// Keys of TTN end device node-3 (uwsn-app)

static const uint64_t JOIN_EUI = 0x526973696E674846;   // also called AppEUI
static const uint64_t DEV_EUI  = 0x2CF7F12082600704;   // MSB first, as shown in the console
static const uint8_t  APP_KEY[] = { 0xB4, 0x8A, 0xD5, 0xD0, 0xBD, 0xE5, 0x91, 0x8F,
                                    0xB3, 0x1E, 0xA1, 0x97, 0x3C, 0x5E, 0x71, 0x05 };
static const uint8_t  NWK_KEY[] = { 0xB4, 0x8A, 0xD5, 0xD0, 0xBD, 0xE5, 0x91, 0x8F,
                                    0xB3, 0x1E, 0xA1, 0x97, 0x3C, 0x5E, 0x71, 0x05 };  // same as APP_KEY