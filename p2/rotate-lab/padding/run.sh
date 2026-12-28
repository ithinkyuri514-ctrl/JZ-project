#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")" && pwd)
handout=${HANDOUT:-"$root/../../perflab-handout"}
cpu=${CPU:-0}
if (( $# )); then
    mkdir -- "$1"  # never replace an existing experiment
    out=$(cd "$1" && pwd)
else
    out=$(mktemp -d "$root/replay.XXXXXXXX")
fi
work=$(mktemp -d /tmp/rotate-padding.XXXXXXXX)
echo "Build: $work"
echo "Results: $out"
cp "$handout"/{*.c,*.h} "$work/"
cp "$root"/{padding.c,padding.h,bench.c,experiments.py,predictions.md,run.sh} "$work/"
cp "$root"/../{tiles.h,plans.inc} "$work/"
cd "$work"
{
    date -Is
    uname -sr
    gcc -dumpfullversion
    valgrind --version
    python3 --version
    lscpu | grep -E 'Model name|L1d|L3 cache' || true
    echo "GCC -O2 -g -fno-pie -no-pie; timing CPU $cpu; CLOCK_MONOTONIC_RAW"
} > environment.txt
sha256sum padding.c padding.h bench.c experiments.py predictions.md run.sh tiles.h plans.inc \
    kernels.c driver.c clock.c fcyc.c fcyc.h clock.h config.h defs.h > sources.sha256
gcc -g -O2 -Wall -fno-pie -no-pie bench.c padding.c kernels.c -o bench
objdump -d --disassemble=rotate_pitch32 bench > assembly.txt

# Register two extra functions in a copy. Do not replace rotate() or smooth().
sed -e '/^#include "defs.h"/a #include "padding.h"' \
    -e '/add_rotate_function(&rotate, rotate_descr);/a\    add_rotate_function(rotate_staged, "staged P0");\n    add_rotate_function(rotate_padded, "padded P32");' \
    kernels.c > driver_kernels.c
sed 's/^#ifdef __i386__/#if defined(__i386__) || defined(__x86_64__)/' clock.c > clock64.c
gcc -O2 -fcommon driver.c clock64.c fcyc.c driver_kernels.c padding.c -lm -o driver
printf 'R:staged P0\nR:padded P32\n' > only.txt
./driver -t -f only.txt > driver.txt
grep -q 'Rotate: Version = staged P0' driver.txt
grep -q 'Rotate: Version = padded P32' driver.txt
if grep -Eiq 'error|incorrect|failed' driver.txt; then cat driver.txt; exit 1; fi
python3 experiments.py check > checks.txt 2> memcheck.log
python3 experiments.py profile
taskset -c "$cpu" python3 experiments.py time
python3 experiments.py summary | tee -a checks.txt
tar -czf profiles.tar.gz profiles
cp environment.txt sources.sha256 assembly.txt driver.txt checks.txt memcheck.log \
   profiles.tar.gz results.csv times.csv summary.csv "$out/"
cat driver.txt
echo "Verified: $out"
