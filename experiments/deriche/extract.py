"""Recompute the two vertical passes from Config A Cachegrind archives."""
import csv
from pathlib import Path
import sys
import tarfile

HERE = Path(__file__).resolve().parent
COUNTERS = ("D1mr", "D1mw", "DLmr", "DLmw")
SIZES = ((32, 32), (720, 480))
# Source lines in the unchanged kernels from 7a69514. Include state initialization.
BASE = ("deriche_base.c", (123, 133), (136, 148))
TILED = ("deriche.c", (132, 151), (153, 174))


def parse(data, variant):
    source, forward, backward = BASE if variant == "base" else TILED
    rows = {key: [0] * len(COUNTERS) for key in ("forward", "backward", "kernel")}
    geometry = {"D1": "32768 B, 64 B, 8-way", "LL": "8388608 B, 64 B, 16-way"}
    for cache, expected in geometry.items():
        if not any(line.startswith(f"desc: {cache} cache:") and expected in line
                   for line in data.splitlines()):
            raise ValueError(f"Expected Config A: {cache} {expected}")
    active = False
    seen = set()
    for line in data.splitlines():
        if line.startswith("events:"):
            events = line.split()[1:]
        elif line.startswith("fl="):
            file = Path(line[3:]).name
        elif line.startswith("fn="):
            active = line[3:].split(".")[0] == "kernel_deriche"
        elif active and line[:1].isdigit():
            number, *counts = map(int, line.split())
            values = dict(zip(events, counts, strict=True))
            scopes = ["kernel"]
            if file == source:
                if forward[0] <= number <= forward[1]:
                    scopes.append("forward")
                if backward[0] <= number <= backward[1]:
                    scopes.append("backward")
            for key in scopes:
                if values["Dr"] or values["Dw"]:
                    seen.add(key)
                for i, event in enumerate(COUNTERS):
                    rows[key][i] += values[event]
    if seen != set(rows):
        raise ValueError(f"Missing source lines for {source}: {seen}")
    rows["vertical"] = [a + b for a, b in zip(rows["forward"], rows["backward"])]
    return rows


def extract(path, label, variants):
    with tarfile.open(path) as archive:
        for w, h in SIZES:
            for v in variants:
                member = f"profiles/deriche-{w}-{h}-{v}.cg"
                rows = parse(archive.extractfile(member).read().decode(), v)
                for scope in ("forward", "backward", "vertical", "kernel"):
                    counts = rows[scope]
                    yield [label, w, h, v, scope, *counts, sum(counts[:2])]


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["batch", "width", "height", "variant", "scope", *COUNTERS, "D1"])
    if len(sys.argv) == 1:
        with (HERE.parent / "results.csv").open() as f:
            expected = {(r["width"], r["height"], r["variant"]): [int(r[k]) for k in COUNTERS]
                        for r in csv.DictReader(f) if r["module"] == "deriche" and
                        r["config"] == "A" and r["scope"] == "kernel_deriche"}
        for row in extract(HERE.parent / "raw-20261228.tar.gz", "joint", ("base", "tile128")):
            if row[4] == "kernel" and row[5:9] != expected[tuple(map(str, row[1:4]))]:
                raise ValueError(f"Mismatch with joint results: {row}")
            writer.writerow(row)
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "profiles.tar.gz"
    writer.writerows(extract(path, "sweep", ("base", "tile8", "tile16", "tile128")))


if __name__ == "__main__":
    main()
