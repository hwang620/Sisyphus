"""On-chip offset sampling and release timer. Geometry in micrometres."""

from rx65 import Part

AZ = {"RX65_AZ4": (25.6, 2.52, 25.6)}
XY = {"CA": (0, -34), "CK": (41, -32), "CTM": (62, -34)}
GATES = {
    "MS": 42.2,
    "MCH": 51.7,
    "MP7": 54.05,
    "MP8": 56.4,
    "MN7": 60.4,
    "MN8": 62.75,
    "MRESET": 65.10,
}

BLANK = set(AZ)


def gates(cell):
    return dict(GATES, MP9=46.9, MN9=67.45) if cell in BLANK else GATES


def add_devices(parts, cell):
    for p in parts:
        if p.name == "MN2":
            p.nets = "b hold tail vss"
        if cell in BLANK and p.name == "MN5":
            p.nets = "x d ns vss"
    if cell in BLANK:
        parts.extend(
            [
                Part("MP9", "pch", "x run dd dd", "600n 180n", 14.1, 5.5),
                Part("MN9", "nch", "ns run vss vss", "800n 180n", 15.75, 1.5),
            ]
        )
    parts.extend(
        [
            Part("MS", "pch", "hold run d dd", "500n 180n", 8.75, -2.75),
            Part("CA", "cap", "hold flt", "1p", 5, -2.75, "R90"),
            Part("CK", "cap", "hold run", "11f", 5, -4.25, "R90"),
            Part("MCH", "pch", "tim ref dd dd", "400n 540n", 12.0, -2.75),
            Part("MRESET", "nch", "tim cal vss vss", "600n 360n", 12.0, -5.00),
            Part("CTM", "cap", "tim vss", "1p", 10.75, -3.65),
            Part("MP7", "pch", "rb tim dd dd", "800n 360n", 15.75, -2.75),
            Part("MN7", "nch", "rb tim vss vss", "400n 360n", 15.75, -5.00),
            Part("MP8", "pch", "run rb dd dd", "800n 180n", 18, -2.75),
            Part("MN8", "nch", "run rb vss vss", "400n 180n", 18, -5.00),
        ]
    )
