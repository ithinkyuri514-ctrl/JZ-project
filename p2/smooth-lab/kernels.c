/* CS2202 P2: Smooth kernel implementations.
 * Keep the public interface required by the Performance Lab driver.
 */
#include <stddef.h>
#include <stdlib.h>
#include "defs.h"

team_t team = {
    "P2-Smooth",
    "Member 1", "member1@example.com",
    "", ""
};

/* The driver requires rotate symbols even when this submission focuses on smooth. */
char naive_rotate_descr[] = "naive_rotate (not optimized in this submission)";
void naive_rotate(int dim, pixel *src, pixel *dst)
{
    int i, j;
    for (i = 0; i < dim; ++i)
        for (j = 0; j < dim; ++j)
            dst[(dim - 1 - j) * dim + i] = src[i * dim + j];
}
char rotate_descr[] = "rotate (not optimized in this submission)";
void rotate(int dim, pixel *src, pixel *dst)
{
    naive_rotate(dim, src, dst);
}

/* Reference implementation supplied by the handout. */
static pixel average_pixel(int dim, int i, int j, const pixel *src)
{
    int ii, jj, r = 0, g = 0, b = 0, count = 0;
    pixel result;
    int i0 = (i > 0) ? i - 1 : 0;
    int i1 = (i + 1 < dim) ? i + 1 : dim - 1;
    int j0 = (j > 0) ? j - 1 : 0;
    int j1 = (j + 1 < dim) ? j + 1 : dim - 1;

    for (ii = i0; ii <= i1; ++ii) {
        for (jj = j0; jj <= j1; ++jj) {
            const pixel *p = &src[(size_t)ii * (size_t)dim + (size_t)jj];
            r += p->red;
            g += p->green;
            b += p->blue;
            ++count;
        }
    }
    result.red = (unsigned short)(r / count);
    result.green = (unsigned short)(g / count);
    result.blue = (unsigned short)(b / count);
    return result;
}

char naive_smooth_descr[] = "naive_smooth: reference implementation";
void naive_smooth(int dim, pixel *src, pixel *dst)
{
    int i, j;
    if (dim <= 0) return;
    for (i = 0; i < dim; ++i)
        for (j = 0; j < dim; ++j)
            dst[(size_t)i * (size_t)dim + (size_t)j] = average_pixel(dim, i, j, src);
}

/* Version 1: AoS layout, cache-friendly row pointers, no helper call per pixel. */
char smooth_descr[] = "smooth_aos: row-pointer optimized";
void smooth(int dim, pixel *src, pixel *dst)
{
    int i, j;
    if (dim <= 0 || src == NULL || dst == NULL) return;

    for (i = 0; i < dim; ++i) {
        const int top = (i > 0) ? i - 1 : i;
        const int bottom = (i + 1 < dim) ? i + 1 : i;
        const pixel *row_top = src + (size_t)top * (size_t)dim;
        const pixel *row_mid = src + (size_t)i * (size_t)dim;
        const pixel *row_bot = src + (size_t)bottom * (size_t)dim;
        pixel *out = dst + (size_t)i * (size_t)dim;

        for (j = 0; j < dim; ++j) {
            const int left = (j > 0) ? j - 1 : j;
            const int right = (j + 1 < dim) ? j + 1 : j;
            unsigned int r = 0, g = 0, b = 0;
            unsigned int count = (unsigned int)(bottom - top + 1) *
                                 (unsigned int)(right - left + 1);
            int k;
            for (k = left; k <= right; ++k) {
                r += row_top[k].red; g += row_top[k].green; b += row_top[k].blue;
                if (i != top) {
                    r += row_mid[k].red; g += row_mid[k].green; b += row_mid[k].blue;
                }
                if (bottom != i) {
                    r += row_bot[k].red; g += row_bot[k].green; b += row_bot[k].blue;
                }
            }
            out[j].red = (unsigned short)(r / count);
            out[j].green = (unsigned short)(g / count);
            out[j].blue = (unsigned short)(b / count);
        }
    }
}

/* Version 2: convert AoS input into three SoA planes, filter the planes,
 * then pack the result back into the driver's required AoS output format.
 * Conversion/allocation costs are intentionally included in this function.
 */
char smooth_soa_descr[] = "smooth_soa: planar RGB experiment";
void smooth_soa(int dim, pixel *src, pixel *dst)
{
    size_t n, bytes, q;
    unsigned short *red, *green, *blue;
    int i, j;
    if (dim <= 0 || src == NULL || dst == NULL) return;

    n = (size_t)dim * (size_t)dim;
    if (n / (size_t)dim != (size_t)dim || n > ((size_t)-1) / sizeof(unsigned short))
        return;
    bytes = n * sizeof(unsigned short);
    red = (unsigned short *)malloc(bytes);
    green = (unsigned short *)malloc(bytes);
    blue = (unsigned short *)malloc(bytes);
    if (red == NULL || green == NULL || blue == NULL) {
        free(red); free(green); free(blue);
        /* Preserve functionality if temporary storage cannot be allocated. */
        smooth(dim, src, dst);
        return;
    }

    for (q = 0; q < n; ++q) {
        red[q] = src[q].red;
        green[q] = src[q].green;
        blue[q] = src[q].blue;
    }

    for (i = 0; i < dim; ++i) {
        const int top = (i > 0) ? i - 1 : i;
        const int bottom = (i + 1 < dim) ? i + 1 : i;
        for (j = 0; j < dim; ++j) {
            const int left = (j > 0) ? j - 1 : j;
            const int right = (j + 1 < dim) ? j + 1 : j;
            unsigned int sr = 0, sg = 0, sb = 0;
            unsigned int count = (unsigned int)(bottom - top + 1) *
                                 (unsigned int)(right - left + 1);
            int y, x;
            for (y = top; y <= bottom; ++y) {
                const size_t base = (size_t)y * (size_t)dim;
                for (x = left; x <= right; ++x) {
                    const size_t idx = base + (size_t)x;
                    sr += red[idx]; sg += green[idx]; sb += blue[idx];
                }
            }
            q = (size_t)i * (size_t)dim + (size_t)j;
            dst[q].red = (unsigned short)(sr / count);
            dst[q].green = (unsigned short)(sg / count);
            dst[q].blue = (unsigned short)(sb / count);
        }
    }

    free(red); free(green); free(blue);
}

void register_rotate_functions(void)
{
    add_rotate_function(&naive_rotate, naive_rotate_descr);
    add_rotate_function(&rotate, rotate_descr);
}

void register_smooth_functions(void)
{
    add_smooth_function(&naive_smooth, naive_smooth_descr);
    add_smooth_function(&smooth, smooth_descr);
    add_smooth_function(&smooth_soa, smooth_soa_descr);
}
