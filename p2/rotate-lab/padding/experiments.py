"""Check, profile and time Rotate. Run in the isolated build created by run.sh."""
import csv
import math
import random
import statistics
import subprocess
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

CONFIGS = {"A": (32768, 8, 8388608, 16), "B": (65536, 2, 1048576, 16)}
SIZES = (32, 256, 512, 544, 1024)
VARIANTS = ("naive", "direct16", "direct32", "core0", "core32", "api0", "api32")
CASES = list(product(SIZES, VARIANTS))


def run(*args, stderr=None):
    return subprocess.check_output(list(map(str, args)), text=True, stderr=stderr)


def save(path, rows):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def checks():
    sizes = (1, 2, 3, 7, 15, 16, 17, 31, 32, 33, 63, 64, 65, 96, 127, 257, 511, 513)
    count = 0
    for n, v, offset in product(sizes, VARIANTS, (0, 2)):
        run("./bench", v, n, -1, offset)
        count += 1
    print(count, "cases passed (pixels, source, guards, core32 padding)")
    for n, v in product((33, 511), ("core32", "api0", "api32")):
        run("valgrind", "--tool=memcheck", "--leak-check=full", "--error-exitcode=88",
            "./bench", v, n, -1, 2)
        print("Memcheck passed", v, n, "offset=2")


def profile(case):
    cfg, n, v = case
    d, e, ll, a = CONFIGS[cfg]
    path = Path("profiles") / f"{cfg}-{n}-{v}.cg"
    with path.with_suffix(".log").open("w") as log:
        run("valgrind", "--tool=cachegrind", "--cache-sim=yes", "--instr-at-start=no",
            f"--D1={d},{e},64", f"--LL={ll},{a},64", "--cachegrind-out-file=" + str(path),
            "./bench", v, n, 0, 0, stderr=log)
    return read_profile(cfg, n, v)


def read_profile(cfg, n, v):
    lines = (Path("profiles") / f"{cfg}-{n}-{v}.cg").read_text().splitlines()
    d, e, ll, a = CONFIGS[cfg]
    for level, capacity, ways in (("D1", d, e), ("LL", ll, a)):
        header, = [s for s in lines if s.startswith(f"desc: {level} cache:")]
        if f"{capacity} B, 64 B, {ways}-way associative" not in header:
            raise ValueError(header)
    if f"cmd: ./bench {v} {n} 0 0" not in lines:
        raise ValueError("Wrong benchmark command")
    events, = [s.split()[1:] for s in lines if s.startswith("events:")]
    totals, = [s.split()[1:] for s in lines if s.startswith("summary:")]
    counts = dict(zip(events, map(int, totals), strict=True))
    # Sum the entire instrumented window, including allocation/copy/free in api*.
    # Cross-check against the per-line records reported by Cachegrind.
    accumulated = dict.fromkeys(events, 0)
    for line in lines:
        if line and line[0].isdigit():
            for event, value in zip(events, line.split()[1:], strict=True):
                accumulated[event] += int(value)
    if counts != accumulated or min(counts["Dr"], counts["Dw"]) < n*n:
        raise ValueError((cfg, n, v, counts, accumulated))
    return dict(cfg=cfg, n=n, variant=v, **counts)


def timings():
    rng = random.Random(2202)
    samples = []
    for turn in range(1, 10):
        order = CASES.copy()
        rng.shuffle(order)
        for n, v in order:
            reps = max(3, 2_000_000 // (n*n))
            us = float(run("./bench", v, n, reps, 0))
            if not math.isfinite(us) or us <= 0:
                raise ValueError((v, n, us))
            samples.append(dict(n=n, variant=v, round=turn, repeats=reps, us=us))
    save("times.csv", samples)


def summarize():
    profiles = [read_profile(cfg, n, v) for cfg in CONFIGS for n, v in CASES]
    with open("results.csv") as f:
        if list(csv.DictReader(f)) != [{k: str(v) for k, v in r.items()} for r in profiles]:
            raise ValueError("Raw CSV and Cachegrind files differ")
    samples = defaultdict(dict)
    with open("times.csv") as f:
        for r in csv.DictReader(f):
            key, turn = (int(r["n"]), r["variant"]), int(r["round"])
            if turn in samples[key]:
                raise ValueError(("duplicate timing", key, turn))
            samples[key][turn] = float(r["us"])
    if set(samples) != set(CASES) or any(set(s) != set(range(1, 10)) for s in samples.values()):
        raise ValueError("Incomplete timing sample")
    rows = []
    for r in profiles:
        n, v = r["n"], r["variant"]
        rows.append(dict(cfg=r["cfg"], n=n, variant=v, D1mr=r["D1mr"], D1mw=r["D1mw"],
                         D1=r["D1mr"] + r["D1mw"], LLd=r["DLmr"] + r["DLmw"],
                         local_us=round(statistics.median(samples[n, v].values()), 5)))
    save("summary.csv", rows)
    print(len(rows), "cold profiles checked;", sum(map(len, samples.values())), "timings checked")
    for row in rows:
        if row["n"] == 512 and row["cfg"] == "A":
            print(*row.values())


if __name__ == "__main__":
    match sys.argv[1]:
        case "check":
            checks()
        case "profile":
            Path("profiles").mkdir()
            with ThreadPoolExecutor(max_workers=3) as pool:
                save("results.csv", list(pool.map(profile, product(CONFIGS, SIZES, VARIANTS))))
        case "time":
            timings()
        case "summary":
            summarize()
        case _:
            raise SystemExit("Expected check, profile, time or summary")
