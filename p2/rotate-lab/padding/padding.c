#define _POSIX_C_SOURCE 200112L
#include "padding.h"
#include <stdint.h>
#include <stdio.h>
#include <string.h>

_Static_assert(sizeof(pixel) == 6, "This experiment assumes 6-byte RGB pixels");

/* Both layouts execute the same 32 x 32 loop. pitch is in pixels, never bytes. */
__attribute__((noinline))
void rotate_pitch32(int n, const pixel *src, pixel *dst, size_t pitch)
{
    size_t side = (size_t)n;
    for (size_t ib = 0; ib < side; ib += 32) {
        size_t end_i = ib + 32 < side ? ib + 32 : side;
        for (size_t jb = 0; jb < side; jb += 32) {
            size_t end_j = jb + 32 < side ? jb + 32 : side;
            for (size_t i = ib; i < end_i; ++i)
                for (size_t j = jb; j < end_j; ++j)
                    dst[(side - 1 - j) * pitch + i] = src[i * side + j];
        }
    }
}

/* Allocate and restore the compact layout inside the measured call.
   Fail loudly on allocation failure so that no fallback contaminates results. */
static void staged(int n, const pixel *src, pixel *dst, size_t pad)
{
    if (n <= 0) return;
    size_t side = (size_t)n, pitch = side + pad;
    void *buffer = NULL;
    if (side > SIZE_MAX / sizeof(pixel) / pitch ||
        posix_memalign(&buffer, 4096, side * pitch * sizeof(pixel)) != 0) {
        fprintf(stderr, "rotate: cannot allocate scratch image for N=%d\n", n);
        exit(EXIT_FAILURE);
    }
    pixel *tmp = buffer;
    rotate_pitch32(n, src, tmp, pitch);
    for (size_t r = 0; r < side; ++r)
        memcpy(dst + r * side, tmp + r * pitch, side * sizeof(pixel));
    free(buffer);
}

void rotate_staged(int n, pixel *src, pixel *dst)
{
    staged(n, src, dst, 0);
}

void rotate_padded(int n, pixel *src, pixel *dst)
{
    staged(n, src, dst, ROTATE_ROW_PAD);
}
