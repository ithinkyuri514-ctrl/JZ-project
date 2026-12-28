#ifndef ROTATE_PADDING_H
#define ROTATE_PADDING_H

#include "defs.h"
#include <stddef.h>

enum { ROTATE_ROW_PAD = 32 };

/* Driver entry points. The caller always supplies exactly n*n pixels. */
void rotate_padded(int n, pixel *src, pixel *dst);
void rotate_staged(int n, pixel *src, pixel *dst);

/* Benchmark entry point. dst must have n rows of pitch pixels each.
   Only the first n pixels of each row are written. */
void rotate_pitch32(int n, const pixel *src, pixel *dst, size_t pitch);

#endif
