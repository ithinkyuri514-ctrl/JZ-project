#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d /tmp/p2-check.XXXXXXXX)
echo "Build directory $work"
cd "$work"
hand="$root/p2/perflab-handout"
rot="$root/p2/rotate-lab"
sm="$root/p2/smooth-lab"
pb="$root/p2/polybench-c-4.2.1-beta"
cmp "$hand/defs.h" "$sm/defs.h"

# The supplied Smooth code contains two standalone Rotate stubs.
# Rename only those symbols in this object, leaving the archived sources intact.
gcc -O2 -I"$hand" -Drotate=unused_rotate -Dregister_rotate_functions=unused_register \
    -c "$sm/kernels.c" -o smooth.o
sed 's/^#ifdef __i386__/#if defined(__i386__) || defined(__x86_64__)/' "$hand/clock.c" > clock64.c
gcc -O2 -fcommon -I"$hand" -I"$rot" -I"$rot/padding" \
    "$hand/driver.c" clock64.c "$hand/fcyc.c" "$root/src/rotate.c" \
    "$rot/padding/padding.c" smooth.o -lm -o driver
./driver -t | tee driver.log
if grep -Eiq 'error|incorrect|failed' driver.log; then exit 1; fi
test "$(grep -c '^Rotate: Version' driver.log)" -eq 5
test "$(grep -c '^Smooth: Version' driver.log)" -eq 3
gcc -O2 "$sm/kernels.c" "$sm/smooth_test.c" -o smooth_test
./smooth_test

# Use 9 significant digits for float instead of the stock two decimals.
sed 's/%0\.2f /%.9g /' "$pb/medley/deriche/deriche.h" > deriche.h
grep -q '%.9g ' deriche.h
cp "$pb/deriche_base.c" base.c
cp "$pb/medley/deriche/deriche.c" blocked.c
for wh in '32 32' '720 480'; do
    read -r w h <<< "$wh"
    for v in base blocked; do
        gcc -O2 -fno-inline -DW="$w" -DH="$h" -DPOLYBENCH_DUMP_ARRAYS \
            -I"$pb/utilities" "$pb/utilities/polybench.c" "$v.c" -lm -o "$v"
        "./$v" 2> "$v.txt"
    done
    echo "Deriche $w x $h"
    python3 "$pb/compare_deriche.py" base.txt blocked.txt | tee compared.txt
    grep -q "^PASS: values=$((w*h)) mismatches=0 " compared.txt
done
echo 'PASS: joint Driver, Smooth edge cases, Deriche high-precision output'
