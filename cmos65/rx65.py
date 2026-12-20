"""Single connectivity table shared by the Virtuoso writer and Spectre decks."""

from dataclasses import dataclass
from math import sqrt
from pathlib import Path
import os

LIB = "Sisyphus65"
MODEL = Path(
    os.environ.get(
        "TSMC65_MODEL", Path(os.environ.get("PDK65", ".")) / "models/spectre/toplevel.scs"
    )
).expanduser()
N, BW, FC = 128, 125000, 433000000
VDD, RREF = 0.60, 29.8
# pin order is explicit, independent of the order returned by OA.
PINS = {"nch": "D G S B", "pch": "D G S B", "RX65": "rf dd vss out", "gnd": "gnd!"}
PORTS = {"rf": "input", "dd": "inputOutput", "vss": "inputOutput", "out": "output"}
PASSIVE = {"res": ("resistor", "r"), "cap": ("capacitor", "c"), "ind": ("inductor", "l")}


@dataclass
class Part:
    name: str
    cell: str
    nets: str
    value: str
    x: float
    y: float
    orient: str = "R0"

    def terminals(self):
        names = PINS.get(self.cell, "PLUS MINUS").split()
        assert len(names) == len(self.nets.split()), self.name
        return dict(zip(names, self.nets.split()))

    def props(self):
        if self.cell in ("nch", "pch"):
            w, l = self.value.split()
            return {"l": l, "w": w}
        if self.cell in PASSIVE:
            return {PASSIVE[self.cell][1]: self.value}
        if self.cell == "vdc":
            return {"vdc": self.value}
        if self.cell == "bsource":
            return {"behav_param": "v", "expr": self.value}
        return {}

    def line(self):
        pins = " ".join("0" if n == "vss" else n for n in self.nets.split())
        if self.cell in PASSIVE:
            model, param = PASSIVE[self.cell]
            spec = f"{model} {param}={self.value}"
        else:
            assert self.cell in ("nch", "pch")
            w, l = self.value.split()
            # Single finger with standard diffusion. Cross-checked by check_oa.py.
            um = scalar(w) * 1e6
            spec = (
                f"{self.cell} w={w} l={l} ad={um * 175:g}f as={um * 175:g}f "
                f"ps={2 * um + 0.35:g}u pd={2 * um + 0.35:g}u nrs={0.1 / um:.10g} "
                f"nrd={0.1 / um:.10g} sa=175n sb=175n"
            )
        return f"{self.name} ({pins}) {spec}"


def scalar(value):
    scale = {"M": 1e6, "K": 1e3, "k": 1e3, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15}
    return float(value[:-1]) * scale[value[-1]] if value[-1] in scale else float(value)


def core(rref=RREF):
    # Coordinates in schematic units. Matched branch columns have common x.
    return [
        Part("CC", "cap", "rf gate", "360f", 1, 3, "R90"),
        Part("RG", "res", "gate det", "1.5M", 1, 4.5, "R90"),
        Part("RD", "res", "dd det", "24M", 2.5, 5.875),
        Part("MD", "nch", "det gate vss vss", "1u 180n", 2.25, 3),
        Part("CD", "cap", "det vss", "550f", 3.75, 3.1875),
        Part("RF", "res", "det flt", "9.1M", 3.75, 4.5, "R90"),
        Part("CF", "cap", "flt vss", "300f", 5.125, 3.1875),
        Part("RREF", "res", "dd ref", f"{rref:g}M", 2.5, 1.5),
        Part("MR", "nch", "ref ref vss vss", "1u 180n", 2.25, 0),
        Part("MT", "nch", "tail ref vss vss", "400n 240n", 7.75, 0),
        Part("MN1", "nch", "a ref tail vss", "4u 360n", 6.75, 3),
        Part("MN2", "nch", "b flt tail vss", "4u 360n", 8.75, 3),
        Part("MP1", "pch", "a a dd dd", "1u 360n", 6.75, 5.5),
        Part("MP2", "pch", "b a dd dd", "1u 360n", 8.75, 5.5),
        Part("MT2", "nch", "t2 ref vss vss", "400n 240n", 12.25, 0),
        Part("MN3", "nch", "c b t2 vss", "1u 360n", 11.25, 3),
        Part("MN4", "nch", "d a t2 vss", "1u 360n", 13.25, 3),
        Part("MP3", "pch", "c c dd dd", "1u 360n", 11.25, 5.5),
        Part("MP4", "pch", "d c dd dd", "1u 360n", 13.25, 5.5),
        Part("MN5", "nch", "x d vss vss", "300n 180n", 15.75, 3),
        Part("MP5", "pch", "x d dd dd", "600n 180n", 15.75, 5.5),
        Part("MN6", "nch", "out x vss vss", "600n 180n", 18, 3),
        Part("MP6", "pch", "out x dd dd", "1.2u 180n", 18, 5.5),
    ]


def external():
    return [
        Part("RS", "res", "src fp", "50", 2, 3, "R90"),
        Part("RL", "res", "fp ln", "6", 3.375, 3, "R90"),
        Part("LL", "ind", "ln rf", "150n", 4.75, 3, "R90"),
        Part("CT", "cap", "rf vss", "880f", 5.875, 2),
        Part("CL", "cap", "out vss", "20f", 10.5, 2),
    ]


def stimulus(symbol, dbm, phase=0.0):
    """Each path has half the specified sum of available powers at 50 ohms."""
    if not 0 <= symbol < N:
        raise ValueError("SF7 symbol must be in [0,127]")
    peak = sqrt(8 * 50 * 1e-3 * 10 ** (dbm / 10) / 2)
    f0, tf = FC + (symbol / N - 0.5) * BW, (N - symbol) / BW
    phi = f"({f0:.12g}*time+{BW * BW / (2 * N):.12g}*time*time)"
    return (
        f"{peak:.12g}*(sin(6.28318530718*({phi}+({phase / 360:.12g})))"
        f"+sin(6.28318530718*({phi}-{BW}*max(time-{tf:.12g},0))))"
    )


def bench():
    return external() + [
        Part("VRF", "bsource", "src vss", stimulus(48, -45), 1, 3),
        Part("VDD", "vdc", "dd vss", str(VDD), 7.75, 5.5),
        Part("G0", "gnd", "vss", "", 7.75, 0),
        Part("I0", "RX65", "rf dd vss out", "", 7.75, 3),
    ]
