"""Build the recommended 0.50 V testbench next to the 0.48 V reference."""

from pathlib import Path
import os, subprocess


def elevated(s):
    return s.replace("tb_RX65_AZ4", "tb_RX65_AZ4_50").replace(
        "0.48*min(time/1e-6,1)", "0.5*min(time/1e-6,1)"
    )


def build():
    os.chdir(Path(__file__).resolve().parent / "RX65_AZ4")
    orig = "tb_RX65_AZ4"
    bench = orig + "_50"
    il = Path("tb.il").read_text()
    assert il.count("0.48*min(time/1e-6,1)") == 1
    # Keep the same DUT, signal, ramp duration, load and CAL connection.
    fn = Path("tb50.il").resolve()
    fn.write_text(elevated(il))
    ret = subprocess.run(
        ["vb", "eval", f'load("{fn}")'], stdout=subprocess.PIPE, text=True, check=True
    )
    Path("tb50.txt").write_text(ret.stdout)
    assert '"status": "success"' in ret.stdout, ret.stdout
    ocean = Path("export.ocn").read_text().replace(orig, bench)
    Path("export50.ocn").write_text(
        ocean.replace("oa_project", "oa_project50").replace("ocean_psf", "ocean_psf50")
    )
    with Path("export50.log").open("w") as log:
        subprocess.run(
            ["xvfb-run", "-a", "ocean", "-nograph", "-nocdsinit", "-restore", "export50.ocn"],
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    net = (Path("oa_project50") / bench / "spectre/schematic/netlist/netlist").read_text()
    Path("oa50.scs").write_text(net)
    assert net == elevated(Path("oa.scs").read_text()), (
        "Unexpected differences in exported testbench"
    )
    print(bench, "verified against the 0.48 V reference")


if __name__ == "__main__":
    build()
