"""Host-side check of the portable PWM receiver against MATLAB and a direct search."""

import csv
import math
from pathlib import Path
import random
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results" / "receiver"


def build(work):
    exe = work / "replay.exe"
    # Local names also work with toolchains that cannot parse Unicode paths.
    for name in ("replay.c", "pwm_rx.c", "pwm_rx.h"):
        shutil.copyfile(ROOT / "firmware" / name, work / name)
    if shutil.which("cl"):
        args = [
            "cl",
            "/nologo",
            "/std:c11",
            "/W4",
            "/WX",
            "/O2",
            "/D_CRT_SECURE_NO_WARNINGS",
            "/Fe:replay.exe",
        ]
    else:
        compiler = next((cmd for cmd in ("cc", "gcc", "clang") if shutil.which(cmd)), None)
        if not compiler:
            raise SystemExit("Open a Visual Studio Developer shell or install a C99 compiler.")
        args = [compiler, "-std=c99", "-O2", "-Wall", "-Wextra", "-Werror", "-o", "replay.exe"]
    subprocess.run(args + ["replay.c", "pwm_rx.c"], cwd=work, check=True)
    return exe


def replay(exe, text, sf, os, count, status=0):
    (exe.parent / "edges.csv").write_text(text, encoding="ascii")
    result = subprocess.run(
        [str(exe), "edges.csv", str(sf), str(os), str(count)],
        cwd=exe.parent,
        capture_output=True,
        text=True,
    )
    if result.returncode != status:
        raise RuntimeError(f"Status {result.returncode} expected {status}: {result.stderr}")
    return [
        (int(r["index"]), int(r["symbol"]), int(r["mismatch_ticks"]), int(r["candidate"]))
        for r in csv.DictReader(result.stdout.splitlines())
    ]


def edges(bits):
    return (
        "tick,level\n"
        + "".join(f"{i + 73},{b}\n" for i, b in enumerate(bits) if i == 0 or b != bits[i - 1])
        + f"{73 + len(bits)},{bits[-1]}\n"
    )


def reference(row, os):
    # Direct mismatch count for every high-prefix template, including all-low.
    errors = [row[:w].count(0) + row[w:].count(1) for w in range(0, len(row) + 1, os)]
    width = errors.index(min(errors))
    valid_width = errors.index(min(errors[1:]), 1)
    return (len(row) // os - width if width else -1, min(errors), len(row) // os - valid_width)


def verify(exe):
    if all((RESULTS / name).is_file() for name in ("example_edges.csv", "example_decoded.csv")):
        print("Using", RESULTS.relative_to(ROOT))
        with (RESULTS / "example_decoded.csv").open(encoding="utf-8-sig") as f:
            expected = []
            for r in csv.DictReader(f):
                symbol = float(r["symbol"])
                expected.append(
                    (
                        int(r["index"]),
                        -1 if math.isnan(symbol) else int(symbol),
                        int(r["mismatch_ticks"]),
                        int(r["candidate"]),
                    )
                )
        actual = replay(exe, (RESULTS / "example_edges.csv").read_text(encoding="ascii"), 7, 8, 64)
        if len(expected) != 64 or actual != expected:
            raise AssertionError("MATLAB and C disagree on the continuous RC example")
        print("MATLAB and C agree on all 64 symbols and mismatch counts")

    rng = random.Random(38)
    total = 0
    for sf, os in ((7, 4), (7, 8), (8, 5), (9, 11)):
        n = 2**sf
        length = n * os
        anchor = length * 9 // 4 + 32 * os
        for shift in (-5, 0, 5):
            payload, expected = [], []
            for index in range(28):
                k = [n, n, 1, 0][index] if index < 4 else rng.randrange(1, n + 1)
                row = [1] * (k * os) + [0] * ((n - k) * os)
                if index >= 4:
                    for _ in range(30):
                        i = rng.randrange(length)
                        row[i] ^= 1
                if index == 0 and shift > 0:
                    row[:shift] = [0] * shift
                expected.append((index + 1, *reference(row, os)))
                payload.extend(row)
            gap = [0] * anchor
            gap[length : length + 3] = [1] * 3
            if shift < 0:
                gap[shift:] = [1] * -shift
            trace = [0] * length + [1] * length + gap + payload
            if replay(exe, edges(trace), sf, os, 28) != expected:
                raise AssertionError(f"Template search mismatch SF={sf}, OS={os}, shift={shift}")
            total += 28
    replay(exe, "tick,level\n0,1\n0,1\n", 7, 8, 1, 2)
    replay(exe, "tick,level\n0,0\n1024,0\n", 7, 8, 1, 3)
    replay(exe, "tick,level\n0,1\n1000,0\n3560,1\n3600,1\n", 7, 8, 1, 4)
    print(f"{total} independent symbol decisions and 3 failure cases passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="sisyphus-") as temp:
        verify(build(Path(temp)))
