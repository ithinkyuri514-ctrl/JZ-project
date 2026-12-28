"""Reproduce the Smooth and Deriche comparisons, then retain individual samples."""
import csv
import math
import os
from pathlib import Path
import subprocess
import sys
import time

OUT = Path(sys.argv[1])
CG = OUT / "profiles"
COUNTERS = ("D1mr", "D1mw", "DLmr", "DLmw")
PIN = ["taskset", "-c", os.environ.get("CPU", "0")]


def profile(label, command, function=None):
    path = CG / f"{label}.cg"
    with path.with_suffix(".log").open("w") as log:
        subprocess.run(["valgrind", "--tool=cachegrind", "--cache-sim=yes",
                        "--D1=32768,8,64", "--LL=8388608,16,64",
                        f"--cachegrind-out-file={path}", *command],
                       stderr=log, stdout=log, check=True)
    text = path.read_text()
    for expected in ("32768 B, 64 B, 8-way", "8388608 B, 64 B, 16-way"):
        if expected not in text:
            raise ValueError(f"Invalid cache geometry in {path}")
    active = False
    counts = dict.fromkeys(COUNTERS, 0)
    for line in text.splitlines():
        if line.startswith("events:"):
            events = line.split()[1:]
        elif line.startswith("fn="):
            active = function is not None and line[3:].split(".")[0] == function
        elif (active and line[:1].isdigit()) or (not function and line.startswith("summary:")):
            values = dict(zip(events, map(int, line.split()[1:]), strict=True))
            for key in counts:
                counts[key] += values[key]
    if counts["D1mr"] + counts["D1mw"] == 0:
        raise ValueError(f"Missing counters in {path}")
    return counts


def rotate():
    for part, folder in (("rotate", OUT/"rotate"), ("padding", OUT/"rotate"/"padding")):
        for file in ("results.csv", "times.csv"):
            with (folder/file).open() as f:
                for r in csv.DictReader(f):
                    variant = r.get("variant")
                    if not variant:
                        h, w = r["h"], r["w"]
                        variant = {"0": "naive", "-1": "adaptive-A", "-2": "adaptive-B"}.get(h, f"{h}x{w}")
                    timed = file == "times.csv"
                    scope = "function" if part == "rotate" and not timed else "call"
                    yield dict(module=part, variant=variant, width=r["n"], height=r["n"],
                               shift=r.get("shift", 0), scope=scope, config=r.get("cfg", ""),
                               repeats=r.get("repeats", 1), round=r.get("round", ""),
                               us_per_call=r.get("us", ""), **{k: r.get(k, "") for k in COUNTERS})


def smooth():
    variants = ["naive", "aos", "soa"]
    for v in variants:
        counts = profile(f"smooth-{v}", ["./smooth_bench", v, "512", "10"])
        yield dict(module="smooth", variant=v, width=512, height=512, scope="process",
                   config="A", repeats=10, **counts)
    checksums = set()
    for turn, order in enumerate((variants, variants[::-1]), 1):
        for v in order:
            start = time.perf_counter_ns()
            result = subprocess.check_output([*PIN, "./smooth_bench", v, "2048", "100"], text=True)
            elapsed = time.perf_counter_ns() - start
            checksums.add(result.strip().split("checksum=")[1])
            yield dict(module="smooth", variant=v, width=2048, height=2048, scope="process",
                       repeats=100, round=turn, us_per_call=elapsed/1000/100)
    if len(checksums) != 1:
        raise ValueError("Smooth checksums differ")


def deriche():
    versions = {"base": "deriche_base.c", "tile128": "deriche.c"}
    for w, h in ((32, 32), (720, 480)):
        for variant, source in versions.items():
            build = ["gcc", "-O2", "-g", "-fno-inline", "-I.", f"-DW={w}", f"-DH={h}",
                     "polybench.c", source, "-lm", "-o", variant]
            subprocess.run(build, check=True)
            counts = profile(f"deriche-{w}-{h}-{variant}", [f"./{variant}"], "kernel_deriche")
            yield dict(module="deriche", variant=variant, width=w, height=h,
                       scope="kernel_deriche", repeats=1, config="A", **counts)
            subprocess.run([*build, "-DPOLYBENCH_TIME"], check=True)
        for turn in range(1, 22):
            for variant in (list(versions) if turn%2 else list(reversed(versions))):
                seconds = float(subprocess.check_output([*PIN, f"./{variant}"], text=True))
                if not math.isfinite(seconds) or seconds < 0:
                    raise ValueError("Invalid kernel time")
                yield dict(module="deriche", variant=variant, width=w, height=h,
                           scope="kernel_deriche", repeats=1, round=turn,
                           us_per_call=round(seconds * 1e6, 6))


if __name__ == "__main__":
    CG.mkdir()
    fields = ["module", "variant", "width", "height", "shift", "scope", "config",
              "repeats", "round", *COUNTERS, "us_per_call"]
    with (OUT/"results.csv").open("x", newline="") as f:
        writer = csv.DictWriter(f, fields, lineterminator="\n")
        writer.writeheader()
        for experiment in (rotate, smooth, deriche):
            writer.writerows(experiment())
