// qr.h - a QR code (ISO/IEC 18004) of a short upper-case link: alphanumeric mode, error
// correction level L, versions 1 to 5 (up to 154 characters), the smallest that holds
// the text. The mask is the standard's own choice, so the code is module for module the
// one that the website's lobby draws (qrcode.react).
#ifndef FOOLISH_QR_H
#define FOOLISH_QR_H

#include <stdint.h>

#define QR_SIZE_MAX 37   // version 5

// Fills `out` row by row, 1 for a black module. The side in modules, or -1 for text that
// is empty, too long, or has a character that the alphanumeric mode does not.
int qr_encode(const char *text, uint8_t out[QR_SIZE_MAX * QR_SIZE_MAX]);

#endif
