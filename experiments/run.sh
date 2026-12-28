#!/usr/bin/env bash
# Preserve the archived experiments. Only write to new work and replay directories.
set -euo pipefail
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$(dirname "$here")
work=$(mktemp -d /tmp/p2-lab.XXXXXXXX)
out=$(mktemp -d "$here/replay.XXXXXXXX")
export CPU=${CPU:-0}
echo "Output $out"
echo "Build $work"
{
    date -Is
    uname -sr
    gcc --version | head -1
    python3 --version
    valgrind --version
    lscpu | grep -E 'Model name|L1d|L3 cache' || true
    echo "CPU $CPU for timing"
} > "$out/environment.txt"
taskset -c "$CPU" true
cd "$work"
cp -R "$root/p2/perflab-handout" hand
mkdir -p rotate-lab/padding
cp "$root"/p2/rotate-lab/*.{py,sh,h,inc,c,cpp,in} rotate-lab/
cp "$root"/p2/rotate-lab/padding/*.{py,sh,h,c,md} rotate-lab/padding/
cp "$root"/p2/smooth-lab/{smooth_bench.c,kernels.c,defs.h} .
cp "$root"/p2/polybench-c-4.2.1-beta/{deriche_base.c,medley/deriche/deriche.c,medley/deriche/deriche.h,utilities/polybench.c,utilities/polybench.h} .
bash "$root/tests/check.sh" > "$out/checks.txt"
tail -1 "$out/checks.txt"
HANDOUT="$work/hand" bash rotate-lab/run.sh > "$out/rotate.log"
cp -R rotate-lab/replay.* "$out/rotate"
gcc -g -O2 kernels.c smooth_bench.c -o smooth_bench
python3 "$here/measure.py" "$out"
echo "Results $out/results.csv"
