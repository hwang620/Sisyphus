"""Generate the source views for inspection. No EDA tools are invoked."""

from pathlib import Path
import hashlib
import json
import subprocess
import sys

from az_bench import elevated
from layout import generate

HERE = Path(__file__).resolve().parent
CELL = "RX65_AZ4"


def main():
    work = HERE.parents[1] / "results" / "cmos65" / "source"
    top = work / CELL
    top.mkdir(parents=True, exist_ok=True)
    generate(CELL, top)
    frozen = json.loads((HERE.parent / "reference" / "design_sha256.json").read_text())
    for name, digest in frozen.items():
        raw = (top / name).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"{name} differs from the design used for extraction")
    subprocess.run([sys.executable, str(HERE / "schematic.py"), CELL], cwd=work, check=True)
    high = elevated((top / "tb.il").read_text())
    assert "0.5*min(time/1e-6,1)" in high and "tb_RX65_AZ4_50" in high
    (top / "tb50.il").write_text(high)
    print("Source views and CDL written to", top)


if __name__ == "__main__":
    main()
