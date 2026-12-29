"""Build in a temporary directory. Compare float dumps before timing the kernel."""
import csv
import math
import os
from pathlib import Path
import platform
import sys
import shutil
import subprocess
from tempfile import TemporaryDirectory, mkdtemp

PB = Path(__file__).resolve().parents[2] / "p2/polybench-c-4.2.1-beta"
CC = os.environ.get("CC", "gcc")
SIZES = ((32, 32), (720, 480))
VERSIONS = ("base", "tile8", "tile16", "tile128")


def run(build, out):
    for file in ("deriche_base.c", "medley/deriche/deriche.c", "utilities/polybench.c",
                 "utilities/polybench.h"):
        shutil.copy(PB / file, build)
    header = (PB / "medley/deriche/deriche.h").read_text()
    if header.count("%0.2f ") != 1:
        raise ValueError("Unexpected float format")
    (build / "deriche.h").write_text(header.replace("%0.2f ", "%.9g "))
    with (out / "native.txt").open("w") as log:
        print(platform.system(), platform.release(), platform.machine(), file=log)
        print(subprocess.check_output([CC, "--version"], text=True).splitlines()[0], file=log)
        print("-O2 -fno-inline, POLYBENCH_TIME, no CPU affinity", file=log)
        print("Correctness: POLYBENCH_DUMP_ARRAYS, %.9g", file=log)
        for w, h in ((1, 1), (1, 129), (17, 1), (33, 131), *SIZES):
            for variant in VERSIONS:
                flags = [CC, "-O2", "-fno-inline", f"-DW={w}", f"-DH={h}", "-I.", "polybench.c"]
                if variant == "base":
                    flags.append("deriche_base.c")
                else:
                    flags.extend(["deriche.c", "-DDERICHE_TILE=" + variant[4:]])
                subprocess.run([*flags, "-DPOLYBENCH_DUMP_ARRAYS", "-lm", "-o", "check"],
                               cwd=build, check=True)
                dump = build / (variant + ".txt")
                with dump.open("w") as f:
                    subprocess.run(["./check"], cwd=build, stderr=f, check=True)
                if variant != "base":
                    result = subprocess.check_output(
                        [sys.executable, PB / "compare_deriche.py", build / "base.txt", dump],
                        text=True).strip()
                    if not result.startswith(f"PASS: values={w*h} mismatches=0 "):
                        raise ValueError(result)
                    print(f"{w}x{h}", variant, result, file=log, flush=True)
                if (w, h) in SIZES:
                    subprocess.run([*flags, "-DPOLYBENCH_TIME", "-lm", "-o", f"{w}-{variant}"],
                                   cwd=build, check=True)

    with (out / "times.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["width", "height", "round", "position", "variant", "us"])
        for w, h in SIZES:
            for turn in range(20):
                offset = turn % len(VERSIONS)
                order = VERSIONS[offset:] + VERSIONS[:offset]
                for pos, variant in enumerate(order, 1):
                    sec = float(subprocess.check_output([build / f"{w}-{variant}"], cwd=build))
                    if not math.isfinite(sec) or sec < 0:
                        raise ValueError(sec)
                    writer.writerow([w, h, turn+1, pos, variant, round(1e6 * sec, 6)])


if __name__ == "__main__":
    output = Path(mkdtemp(prefix="deriche-native-"))
    print("Output", output, flush=True)
    with TemporaryDirectory() as folder:
        run(Path(folder), output)
