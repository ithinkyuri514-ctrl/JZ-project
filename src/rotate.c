/* Joint perflab build. The Smooth handoff also supplies naive_rotate(). */
#include "tiles.h"
#include "padding.h"

void rotate(int dim, pixel *src, pixel *dst)
{
    adaptive(dim, src, dst, 0);
}

static void fixed_16x32(int dim, pixel *src, pixel *dst)
{
    tiled(dim, src, dst, 16, 32);
}

void register_rotate_functions(void)
{
    add_rotate_function(naive_rotate, "naive_rotate");
    add_rotate_function(rotate, "adaptive A");
    add_rotate_function(fixed_16x32, "fixed 16x32");
    add_rotate_function(rotate_staged, "staged P0");
    add_rotate_function(rotate_padded, "padded P32");
}
