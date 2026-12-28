#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "defs.h"

void naive_smooth(int, pixel *, pixel *);
void smooth(int, pixel *, pixel *);
void smooth_soa(int, pixel *, pixel *);
void add_smooth_function(lab_test_func f, char *d) { (void)f; (void)d; }
void add_rotate_function(lab_test_func f, char *d) { (void)f; (void)d; }

static unsigned int rng_state = 0x12345678u;
static unsigned int next_random(void)
{
    rng_state = rng_state * 1664525u + 1013904223u;
    return rng_state;
}

int main(void)
{
    const int dims[] = {1,2,3,4,5,7,8,16,31,32,63,64,127,128,255,256};
    size_t t;
    for (t = 0; t < sizeof(dims)/sizeof(dims[0]); ++t) {
        int dim = dims[t];
        size_t n = (size_t)dim * (size_t)dim, i;
        pixel *src = (pixel *)malloc(n * sizeof(pixel));
        pixel *ref = (pixel *)malloc(n * sizeof(pixel));
        pixel *aos = (pixel *)malloc(n * sizeof(pixel));
        pixel *soa = (pixel *)malloc(n * sizeof(pixel));
        if (!src || !ref || !aos || !soa) {
            fprintf(stderr, "allocation failed at dim=%d\n", dim);
            free(src); free(ref); free(aos); free(soa);
            return 2;
        }
        for (i = 0; i < n; ++i) {
            src[i].red = (unsigned short)next_random();
            src[i].green = (unsigned short)next_random();
            src[i].blue = (unsigned short)next_random();
        }
        naive_smooth(dim, src, ref);
        smooth(dim, src, aos);
        smooth_soa(dim, src, soa);
        if (memcmp(ref, aos, n * sizeof(pixel)) != 0) {
            fprintf(stderr, "FAIL AoS dim=%d\n", dim); return 1;
        }
        if (memcmp(ref, soa, n * sizeof(pixel)) != 0) {
            fprintf(stderr, "FAIL SoA dim=%d\n", dim); return 1;
        }
        printf("PASS dim=%d\n", dim);
        free(src); free(ref); free(aos); free(soa);
    }
    puts("ALL TESTS PASSED: naive, AoS and SoA outputs are byte-identical.");
    return 0;
}
