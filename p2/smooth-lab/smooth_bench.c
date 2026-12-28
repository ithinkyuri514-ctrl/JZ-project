/* Minimal repeatable benchmark/cachegrind harness.
 * Usage: ./smooth_bench naive|aos|soa DIM [REPEATS]
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "defs.h"

void naive_smooth(int, pixel *, pixel *);
void smooth(int, pixel *, pixel *);
void smooth_soa(int, pixel *, pixel *);
void add_smooth_function(lab_test_func f, char *d) { (void)f; (void)d; }
void add_rotate_function(lab_test_func f, char *d) { (void)f; (void)d; }

int main(int argc, char **argv)
{
    int dim, repeats = 1, r;
    size_t n, i;
    pixel *src, *dst;
    void (*fn)(int, pixel *, pixel *) = NULL;
    volatile unsigned long checksum = 0;
    if (argc < 3) {
        fprintf(stderr, "Usage: %s naive|aos|soa DIM [REPEATS]\n", argv[0]);
        return 2;
    }
    if (!strcmp(argv[1], "naive")) fn = naive_smooth;
    else if (!strcmp(argv[1], "aos")) fn = smooth;
    else if (!strcmp(argv[1], "soa")) fn = smooth_soa;
    else { fprintf(stderr, "unknown version: %s\n", argv[1]); return 2; }
    dim = atoi(argv[2]);
    if (argc > 3) repeats = atoi(argv[3]);
    if (dim <= 0 || repeats <= 0) return 2;
    n = (size_t)dim * (size_t)dim;
    src = (pixel *)malloc(n * sizeof(pixel));
    dst = (pixel *)malloc(n * sizeof(pixel));
    if (!src || !dst) { free(src); free(dst); return 2; }
    for (i = 0; i < n; ++i) {
        src[i].red = (unsigned short)(i * 17u + 3u);
        src[i].green = (unsigned short)(i * 29u + 5u);
        src[i].blue = (unsigned short)(i * 43u + 7u);
    }
    for (r = 0; r < repeats; ++r) fn(dim, src, dst);
    for (i = 0; i < n; ++i)
        checksum += dst[i].red + dst[i].green + dst[i].blue;
    printf("version=%s dim=%d repeats=%d checksum=%lu\n", argv[1], dim, repeats, checksum);
    free(src); free(dst);
    return 0;
}
