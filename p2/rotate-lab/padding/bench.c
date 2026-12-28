#define _POSIX_C_SOURCE 200809L
#include "padding.h"
#include "tiles.h"
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <valgrind/cachegrind.h>

/* Standalone measurements link against the original handout kernels.c. */
void add_rotate_function(lab_test_func f, char *desc) { (void)f; (void)desc; }
void add_smooth_function(lab_test_func f, char *desc) { (void)f; (void)desc; }

static void direct16(int n, pixel *s, pixel *d) { tiled(n, s, d, 16, 32); }
static void direct32(int n, pixel *s, pixel *d) { tiled(n, s, d, 32, 32); }
static void core0(int n, pixel *s, pixel *d) { rotate_pitch32(n, s, d, n); }
static void core32(int n, pixel *s, pixel *d) { rotate_pitch32(n, s, d, n + ROTATE_ROW_PAD); }

static const struct {
    const char *name;
    lab_test_func fn;
    int output_pad;
} cases[] = {
    {"naive", naive_rotate, 0},
    {"direct16", direct16, 0},
    {"direct32", direct32, 0},
    {"core0", core0, 0},
    {"core32", core32, ROTATE_ROW_PAD},
    {"api0", rotate_staged, 0},
    {"api32", rotate_padded, 0}
};

static pixel value(unsigned k)
{
    return (pixel){k, k >> 16, k * 39541u + 53u};
}

static double now(void)
{
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &ts) != 0) exit(3);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

static int intact(const void *p, size_t bytes)
{
    const unsigned char *q = p;
    for (size_t i = 0; i < bytes; ++i)
        if (q[i] != 0xa5) return 0;
    return 1;
}

/* repeats = -1: check only, 0: one cold profile, >0: uninstrumented time. */
int main(int argc, char **argv)
{
    if (argc != 5) return 2;
    int n = atoi(argv[2]), repeats = atoi(argv[3]), offset = atoi(argv[4]);
    if (n < 1 || n > 16384 || repeats < -1 || (offset != 0 && offset != 2)) return 2;
    size_t index = 0;
    while (index < sizeof(cases)/sizeof(*cases) && strcmp(argv[1], cases[index].name))
        ++index;
    if (index == sizeof(cases)/sizeof(*cases)) return 2;
    size_t pitch = n + cases[index].output_pad, count = (size_t)n * n;
    lab_test_func run = cases[index].fn;
    size_t head = 4096 + offset, bytes = (count + n * pitch) * sizeof(pixel);
    void *mem = NULL;
    if (posix_memalign(&mem, 1 << 20, head + bytes + 64)) return 3;
    unsigned char *start = (unsigned char *)mem + head;
    pixel *s = (pixel *)start, *d = s + count;
    memset(start - 64, 0xa5, bytes + 128);
    for (size_t k = 0; k < count; ++k) s[k] = value(k);

    if (!repeats) {
        CACHEGRIND_START_INSTRUMENTATION;
        run(n, s, d);
        CACHEGRIND_STOP_INSTRUMENTATION;
    } else {
        run(n, s, d);
        if (repeats > 0) {
            double t = now();
            for (int i = 0; i < repeats; ++i) run(n, s, d);
            printf("%.8f\n", (now() - t) * 1e6 / repeats);
        }
    }

    for (int r = 0; r < n; ++r) {
        for (int c = 0; c < n; ++c) {
            size_t k = (size_t)c * n + (n - 1 - r);
            pixel expected = value(k);
            if (memcmp(&s[k], &expected, sizeof(pixel)) ||
                memcmp(&d[r * pitch + c], &expected, sizeof(pixel))) {
                fprintf(stderr, "%s N=%d pixel (%d,%d) or source changed\n", argv[1], n, r, c);
                return 4;
            }
        }
        if (!intact(d + r * pitch + n, (pitch - n) * sizeof(pixel))) return 5;
    }
    if (!intact(start - 64, 64) || !intact(start + bytes, 64)) return 6;
    free(mem);
    return 0;
}
