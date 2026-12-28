#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")" && pwd)
handout=$(cd "${HANDOUT:-$root/../perflab-handout}" && pwd)
tmp=$(mktemp -d /tmp/rotate-p2.XXXXXXXX)
echo "Linux build dir $tmp"
cp "$handout"/{*.h,*.c} "$tmp/"
cp "$root"/{measure.c,model.cpp,tiles.h,*.py,build.sh} "$tmp/"
cd "$tmp"
{
    uname -sr
    gcc --version | head -1
    valgrind --version
    lscpu | grep -E 'Model name|L1d|L3 cache' || true
    echo "taskset CPU ${CPU:-0}"
} > environment.txt
g++ -O3 -std=c++17 model.cpp -o model
python3 predict.py > pred.log
bash build.sh
python3 experiments.py test > checks.txt
python3 experiments.py profile >> checks.txt 2> profiles.log || { tail -30 profiles.log; exit 1; }
tar czf profiles.tar.gz profiles
taskset -c "${CPU:-0}" python3 experiments.py time
python3 "$root/chart.py" | tee accuracy.txt
out=$(mktemp -d "$root/replay.XXXXXXXX")
cp *.csv *.txt *.html profiles.tar.gz plans.inc kernels_adaptive.c "$out/"
HANDOUT="$handout" bash "$root/padding/run.sh" "$out/padding"
echo "Results in $out"
cat checks.txt
