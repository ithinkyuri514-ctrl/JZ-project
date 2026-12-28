# CS2202 P2 — Smooth implementations

## Contents
- `kernels.c`: original-style reference, AoS row-pointer implementation (`smooth`), and SoA experiment (`smooth_soa`).
- `smooth_test.c`: byte-for-byte correctness comparison on several dimensions.
- `smooth_bench.c`: small harness for Cachegrind; it selects one implementation per process.

## Build and correctness test
Run in this directory with the handout's `defs.h` beside the source:

```bash
gcc -O2 -Wall -Wextra -I. kernels.c smooth_test.c -o smooth_test
./smooth_test
```

## Cachegrind comparison
```bash
gcc -O2 -Wall -Wextra -I. kernels.c smooth_bench.c -o smooth_bench
for v in naive aos soa; do
  valgrind --tool=cachegrind --cache-sim=yes \
    --D1=32768,8,64 --LL=8388608,16,64 \
    --cachegrind-out-file=cachegrind_${v}_512.out \
    ./smooth_bench "$v" 512 1
done

for v in naive aos soa; do
  cg_annotate cachegrind_${v}_512.out | head -35
done
```

Repeat with a second dimension (for example `1024`) and keep the same compiler flags and cache configuration. For small-vs-large comparisons, choose dimensions based on the actual cache footprint, and document the input/output arrays and temporary SoA planes.

## Important interpretation
The driver interface accepts interleaved `pixel *` input and output. Therefore `smooth_soa` converts the input to three temporary channel arrays and converts the result back. Allocation and conversion are part of its measured cost. This is a fair end-to-end comparison under the fixed interface, but it is not the same as a pipeline in which the entire application stores images in SoA form. Do not claim SoA is faster unless measurements support it.

The Cachegrind command reports process-level totals. Use identical harnesses and dimensions for each variant; if reporting kernel-only counts, use `cg_annotate` source/function attribution and explain the measurement boundary.
