#!/bin/bash
set -eu
# The lab runs in a private build directory with a copy of the course handout.
gcc -g -O2 -Wall -fno-pie -no-pie measure.c kernels.c -o measure
objdump -d --disassemble=naive_rotate measure > assembly.txt
objdump -d --disassemble=tiled measure >> assembly.txt
sed -e '/^#include "defs.h"/a #include "tiles.h"' -e 's/    naive_rotate(dim, src, dst);/    adaptive(dim, src, dst, 0);/' -e 's/rotate: Current working version/rotate: adaptive A/' kernels.c > kernels_adaptive.c
sed 's/^#ifdef __i386__/#if defined(__i386__) || defined(__x86_64__)/' clock.c > clock64.c
gcc -O2 -fcommon driver.c clock64.c fcyc.c kernels_adaptive.c -lm -o driver
printf 'R:rotate: adaptive A\n' > only.txt
./driver -t -f only.txt > driver.txt
grep -q 'rotate: adaptive A' driver.txt
! grep -Ei 'error|incorrect|failed' driver.txt
