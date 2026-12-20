"""Generate a new OA layout using native tsmcN65 PCells. Distances in microns."""

from pathlib import Path
import sys
import json
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rx65 import core, scalar, Part
from az_cell import AZ, XY, gates, add_devices

# PMOS reference width, detector width and both comparator tail widths
# in nm, followed by CD/CF side in um, number of RF strips and supply.
MIRRORS = {
    "RX65_M5": (4000, 4815, 750, 15.34, 13.98, 48, 0.50),
    "RX65_M7": (4000, 4840, 1100, 13.98, 13.98, 36, 0.49),
    "RX65_M11": (4000, 4865, 1150, 11.60, 11.60, 42, 0.48),
    "RX65_TRIM": (4000, 4865, 1150, 11.60, 11.60, 42, 0.48),
}

MIRRORS.update({k: MIRRORS["RX65_M11"] for k in AZ})


def supply(cell):
    return MIRRORS[cell][-1] if cell in MIRRORS else 0.50


def devices(cell):
    items = core()
    if cell in MIRRORS:
        wr, wd = MIRRORS[cell][:2]
        items = [p for p in items if p.name not in ("RD", "RREF")]
        items.extend(
            [
                Part("MPR", "pch", "ref ref dd dd", f"{wr}n 180n", 2.25, 1.5),
                Part("MPD", "pch", "det ref dd dd", f"{wd}n 180n", 2.25, 5.5),
            ]
        )
        if cell == "RX65_TRIM":
            items[-2].nets = "ref bref dd dd"
            items[-1].nets = "det bdet dd dd"
        for p in items:
            if p.name in ("MN1", "MN2"):
                p.value = "1.6u 360n"
            if p.name in ("MP1", "MP2", "MP3", "MP4", "MN3", "MN4"):
                p.value = "500n 360n"
    if cell in AZ:
        add_devices(items, cell)
    return items


# Each resistor uses an even number of folded series strips.
RES = {"RG": (8, 98.68), "RF": (48, 99.77), "RD": (128, 98.68), "RREF": (156, 99.35)}
CAP = {"CC": 15.34, "CD": 19.02, "CF": 13.98}
TRACES = "vss dd gate det flt ref tail a b t2 c d x out".split()
RY = {n: 6 + 0.60 * i for i, n in enumerate(TRACES)}
ORDER = "MD MR MT MN1 MN2 MT2 MN3 MN4 MN5 MN6 MP5 MP3 MP1 MP2 MP4 MP6".split()


def recipe(cell):
    if cell in MIRRORS:
        _, _, tail, cd, cf, count, _ = MIRRORS[cell]
        caps = dict(CAP, CD=cd, CF=cf)
        if cell in AZ:
            caps.update(zip(XY, AZ[cell]))
        return {"RG": (16, 49.26), "RF": (count, 49.805)}, caps, f"{tail}n"
    if cell == "RX65_FAST":
        return (
            {"RG": (8, 98.68), "RF": (30, 99.77), "RD": (96, 98.68), "RREF": (114, 98.68)},
            CAP,
            "900n",
        )
    if cell == "RX65_XRC":
        return RES, CAP, "400n"
    raise ValueError(f"Unknown layout recipe {cell}")


def pt(x, y):
    return f"list({x:.4f} {y:.4f})"


def generate(cell, folder):
    res, cap, tail = recipe(cell)
    compact = cell in MIRRORS
    trim = cell == "RX65_TRIM"
    az = cell in AZ
    square = cell in ("RX65_M7", "RX65_M11") or trim or az
    ry = RY.copy()
    if trim:
        ry.update(bref=10.8, bdet=11.4)
    GATES = gates(cell)
    if az:
        ry.update(hold=11, rb=11.6, cal=12.2, tim=12.8, run=13.4, ns=10.25)
    if compact:
        ry.update({n: 2.4 + i * 0.5 for i, n in enumerate("b d a c x t2 tail".split())})
        ry["out"] = 9.6
    parts = {p.name: p for p in devices(cell)}
    for name in ("MT", "MT2"):
        parts[name].value = tail + " 240n"
    pins = defaultdict(list)
    il = [
        f'''when(ddGetObj("Sisyphus65" "{cell}" "layout") error("Existing layout left untouched"))
let((cv m i n term sh)
cv=dbOpenCellViewByType("Sisyphus65" "{cell}" "layout" "maskLayout" "w")
unless(cv error("No layout"))'''
    ]
    cdl = [
        ".include ./source.added",
        f".subckt {cell} dd out rf vss" + (" bref bdet" if trim else ""),
    ]
    if az:
        cdl[1] += " cal"

    def rect(layer, x, y, u, v):
        assert x < u and y < v
        il.append(f'dbCreateRect(cv list("{layer}" "drawing") list({pt(x, y)} {pt(u, v)}))')

    def box(layer, x, y, w, h=None):
        h = h or w
        rect(layer, x - w / 2, y - h / 2, x + w / 2, y + h / 2)

    def wire(k, x, y, u, v, w=0.16):
        assert x == u or y == v
        rect(
            "M" + str(k), min(x, u) - w / 2, min(y, v) - w / 2, max(x, u) + w / 2, max(y, v) + w / 2
        )

    def via(k, x, y):
        box("VIA" + str(k), x, y, 0.1)
        for metal in (k, k + 1):
            box("M" + str(metal), x, y, 0.24)

    def inst(c, name, x, y, params):
        param = " ".join(
            f'list("{k}" "string" "{v}")' if isinstance(v, str) else f'list("{k}" "boolean" t)'
            for k, v in params.items()
        )
        il.extend(
            [
                f'm=dbOpenCellViewByType("tsmcN65" "{c}" "layout" "" "r")',
                f'i=dbCreateParamInst(cv m "{name}" {pt(x, y)} "R0" 1 list({param}))',
                f'unless(i && i~>bBox error("Failed {name}"))',
            ]
        )

    def port(n, x, y, k=2):
        direction = {"rf": "input", "out": "output", "bref": "input", "bdet": "input"}.get(
            n, "inputOutput"
        )
        if n == "cal":
            direction = "input"
        il.extend([f'n=dbCreateNet(cv "{n}")', f'term=dbCreateTerm(n "{n}" "{direction}")'])
        box("M" + str(k), x, y, 0.4 if k == 2 else 0.24, 0.32 if k == 2 else 0.24)
        il[-1] = "sh=" + il[-1]
        il.append(f'dbCreatePin(n sh "{n}" term)')
        il.append(
            f'dbCreateLabel(cv list("M{k}" "pin") {pt(x, y)} "{n}" "centerCenter" "R0" "roman" 0.18)'
        )

    def bus(n, k, x, y):
        pins[n].append(x)
        wire(k, x, y, x, ry[n])
        via(min(2, k), x, ry[n])

    extra = ["MPR", "MPD"] if cell in MIRRORS else []
    for j, name in enumerate(ORDER + extra + (list(GATES) if az else [])):
        p = parts[name]
        d, g, s, b = p.nets.split()
        w, l = p.value.split()
        x = (2.35 if compact else 2.6) * j + (2 if j >= 10 else 0)
        if name in extra:
            x = {"MPR": -9.8, "MPD": -7.2}[name]
        if az and name in GATES:
            x = GATES[name]
        length = scalar(l) * 1e6
        inst(p.cell, name, x, 0, dict(w=w, l=l, polyContacts=True, routePolydir="Bottom"))
        cdl.append(f"{name} {p.nets} {p.cell} w={w} l={l} m=1")
        # Source and drain landed at +/- 0.10 beyond the channel, gate below OD.
        for net, xx in ((d, x + length + 0.1), (s, x - 0.1)):
            wire(1, xx, 0.15, xx, 1.45, 0.10)
            bus(net, 1, xx, 1.45)
        wire(1, x + length / 2, -0.195, x + length / 2, -0.72, 0.09)
        wire(1, x + length / 2, -0.72, x - 0.70, -0.72, 0.14)
        bus(g, 1, x - 0.70, -0.72)
        tx = x + 1.27
        box("OD", tx, 0.55, 0.5, 0.82)
        box("NP" if b == "dd" else "PP", tx, 0.55, 0.8, 1.12)
        for cy in (0.31, 0.55, 0.79):
            box("CO", tx, cy, 0.09)
        box("M1", tx, 0.55, 0.22, 0.76)
        bus(b, 1, tx, 0.55)
    if compact:
        rect("NW", 24.05, -0.65, 39.06, 1.9)
    else:
        rect("NW", 26.26, -0.65, 43.10, 1.9)
    if extra:
        rect("NW", -11.5, -3, -5.32, 8)
    if az:
        rect("NW", 40.8, -0.65, 58.5, 1.9)
    y = 19
    for j, (name, (count, length)) in enumerate(res.items()):
        assert count % 2 == 0
        # Folded PCell starts with MINUS. PLUS returns at upper left.
        plus, minus = parts[name].nets.split()
        inst(
            "rppolywo",
            name,
            50,
            y,
            dict(
                w="400n", l=f"{length:g}u", segments=str(count), segSp="400n", connection="Series"
            ),
        )
        for ni, (net, yy) in enumerate(((minus, y + 0.2), (plus, y + 0.2 + 0.80 * (count - 1)))):
            xx = 48 - 1.0 * (j * 2 + ni)
            wire(1, 50.075, yy, xx, yy)
            via(1, xx, yy)
            via(2, xx, yy)
            bus(net, 3, xx, yy)
        old = minus
        for q in range(count):
            new = plus if q + 1 == count else f"{name}_{q}"
            cdl.append(f"X{name}_{q} {new} {old} rppolywo w=400n l={length:g}u m=1")
            old = new
        y += 0.8 * count + 2

    spacing = 41 if square else 51
    ymax = max(y - 2.3, 64 if square else 84)
    # MIM top plate on the sensitive node. Leave space around MIM perimeter.
    for j, (name, width) in enumerate(cap.items()):
        x, y = XY.get(name, (-38, -35 + spacing * j))
        inst("mimcap_6m_1p5", name, x, y, dict(wt=f"{width:g}u", lt=f"{width:g}u", lay_m="6"))
        plus, minus = ("gate", "rf") if name == "CC" else parts[name].nets.split()
        cdl.append(f"X{name} {plus} {minus} mimcap_sin wt={width:g}u lt={width:g}u mimflag=2 m=1")
        for ii, (net, xx) in enumerate(((plus, x + width + 1.26), (minus, x - 1.26))):
            yy = y + (width / 2 if name in XY else 5)
            reach = 4 if name in XY else 4 + j
            vx = xx + (reach if ii == 0 else -reach)
            if extra and ii == 0 and j == 1:
                vx = -13.5
            if width < 13 or name in XY:
                xx += 0.08 if ii == 0 else -0.08
            wire(6, xx, yy, vx, yy, 0.94)
            for off in (-0.40, 0.40):
                box("VIA5", vx + off, yy, 0.36)
            box("M6", vx, yy, 1.4, 0.94)
            box("M5", vx, yy, 1.38, 0.58)
            for k in (3, 4):
                box("M" + str(k), vx, yy, 0.52, 0.24)
                for off in (-0.13, 0.13):
                    box("VIA" + str(k), vx + off, yy, 0.10)
            if net == "rf":
                port(net, vx, yy, 3)
            else:
                bus(net, 3, vx, yy)
    supply_x = -12.5 if extra else -6
    terminals = [("out", 43), ("dd", supply_x), ("vss", supply_x)]
    if trim:
        terminals.extend([("bref", supply_x), ("bdet", supply_x)])
    if az:
        terminals.append(("cal", 70))
    for net, xx in terminals:
        pins[net].append(xx)
        port(net, xx, ry[net])
    for n, xs in pins.items():
        wire(2, min(xs), ry[n], max(xs), ry[n], 0.24 if n in ("dd", "vss") else 0.16)
    from density import fill

    fill(il, cap, ymax, max(l for m, l in res.values()) + 50.68, bool(extra), spacing)
    il += ['unless(dbSave(cv) error("Save failed"))', "dbClose(cv)", ")"]
    cdl.append(".ends " + cell)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "layout.il").write_text("\n".join(il) + "\n")
    (folder / "lvs_top.cdl").write_text("\n".join(cdl) + "\n")
    (folder / "design.json").write_text(json.dumps(dict(cell=cell, res=res, cap=cap), indent=2))


if __name__ == "__main__":
    generate(sys.argv[1], Path(sys.argv[1]))
