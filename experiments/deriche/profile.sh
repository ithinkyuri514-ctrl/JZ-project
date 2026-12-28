#!/bin/sh
# Linux. Keep correctness checks and Cachegrind in separate builds.
set -eu
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
pb="$here/../../p2/polybench-c-4.2.1-beta"
out=$(mktemp -d /tmp/deriche.XXXXXXXX)
echo "Output $out"
cd "$out"
mkdir profiles
cp "$pb"/utilities/polybench.[ch] "$pb"/deriche_base.c "$pb"/medley/deriche/deriche.[ch] .
sed -i 's/%0\.2f /%.9g /' deriche.h
grep -q '%.9g ' deriche.h
{
    uname -srm
    gcc --version | head -1
    valgrind --version
} > profiles/environment.txt
for w in 32 720; do
    h=32
    if [ "$w" = 720 ]; then h=480; fi
    for v in base 8 16 128; do
        src=deriche.c
        name=tile$v
        if [ "$v" = base ]; then src=deriche_base.c; name=base; fi
        key=deriche-$w-$h-$name
        echo "$key"
        set -- gcc -O2 -g -fno-inline -I. -DW="$w" -DH="$h"
        if [ "$v" != base ]; then set -- "$@" -DDERICHE_TILE="$v"; fi
        "$@" -DPOLYBENCH_DUMP_ARRAYS polybench.c "$src" -lm -o check
        ./check 2> "$name.txt"
        # Check the complete numeric payload and require identical printed values.
        awk -v n="$((w*h))" '
            /^begin dump: imgOut/ {inside=1; next}
            /^end +dump: imgOut/ {inside=0; next}
            inside {for (i=1; i<=NF; i++) {
                if ($i !~ /^-?[0-9]+([.][0-9]+)?([eE][+-]?[0-9]+)?$/) exit 1
                count++
            }}
            END {if (inside || count != n) exit 1}
        ' "$name.txt"
        cmp base.txt "$name.txt"
        sha256sum "$name.txt" >> profiles/checksums.txt
        "$@" polybench.c "$src" -lm -o "$name"
        valgrind --tool=cachegrind --cache-sim=yes --D1=32768,8,64 --LL=8388608,16,64 \
            --cachegrind-out-file="profiles/$key.cg" "./$name" 2> "profiles/$key.log" ||
            { cat "profiles/$key.log"; exit 1; }
    done
done
tar -czf profiles.tar.gz profiles
echo "Archive $out/profiles.tar.gz"
