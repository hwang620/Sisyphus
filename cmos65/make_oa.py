"""Generate SKILL for new, owned cellviews only. Run in the Virtuoso project."""

from pathlib import Path
import json
import argparse
from rx65 import LIB, core, bench, PORTS


def quote(s):
    return json.dumps(str(s))


def pt(x, y):
    return f"list({x:g} {y:g})"


HEADER = r"""
procedure(slrInst(cv lib cell name xy orient props)
  let((master inst cdfgData p)
    master=dbOpenCellViewByType(lib cell "symbol" "" "r")
    unless(master error("Missing symbol %s %s" lib cell))
    inst=schCreateInst(cv master name xy orient)
    unless(inst error("Instance %s failed" name))
    foreach(kv props
      dbReplaceProp(inst car(kv) "string" cadr(kv))
      cdfgData=cdfGetInstCDF(inst)
      p=cdfFindParamByName(cdfgData car(kv))
      unless(p error("Missing CDF field on %s" name))
      when(p~>callback && p~>callback!="" evalstring(p~>callback))
    )
    inst
  )
)
procedure(slrWire(cv net a b)
  let((wire p horizontal)
    wire=car(schCreateWire(cv "draw" "full" list(a b) 0.0625 0.0625 0))
    unless(wire error("Wire %s failed" net))
    horizontal=(cadr(a)==cadr(b))
    p=list((car(a)+car(b))/2.0 (cadr(a)+cadr(b))/2.0)
    unless(schCreateWireLabel(cv wire p net "lowerCenter" if(horizontal then "R0" else "R90") "stick" 0.055 nil)
      error("Label %s failed" net))
  )
)
procedure(slrText(cv xy label size)
  dbCreateLabel(cv list("text" "drawing") xy label "centerCenter" "R0" "stick" size)
)
"""


def symbol():
    s = [
        """unless(ddGetObj("Sisyphus65")
  unless(techBindTechFile(ddCreateLib("Sisyphus65" "./Sisyphus65") "tsmcN65") error("Tech bind failed")))
unless(techGetTechLibName(ddGetObj("Sisyphus65"))=="tsmcN65" error("Check tech library"))
when(ddGetObj("Sisyphus65" "RX65" "symbol") error("Existing RX65 symbol left untouched"))
let((cv m)
  cv=dbOpenCellViewByType("Sisyphus65" "RX65" "symbol" "schematicSymbol" "w")
  m=dbOpenCellViewByType("basic" "sympin" "symbol" "" "r")
  dbCreateRect(cv list("device" "drawing") list(list(-1 -0.75) list(1 0.75)))
  slrText(cv list(0 0.125) "RX65" 0.15)
  slrText(cv list(0 -0.125) "433 MHz" 0.09)"""
    ]
    ports = [("rf", -1.25, 0), ("out", 1.25, 0), ("dd", 0, 1), ("vss", 0, -1)]
    if "bref" in PORTS:
        ports.extend([("bref", -1.25, -0.5), ("bdet", -1.25, 0.5)])
    if "cal" in PORTS:
        ports.append(("cal", -1.25, -0.5))
    for net, x, y in ports:
        x1 = x * 0.8
        y1 = y if x else y * 0.75
        s.append(f'  dbCreateLine(cv list("device" "drawing") list({pt(x, y)} {pt(x1, y1)}))')
        s.append(f'  schCreateSymbolPin(cv m "{net}" "{PORTS[net]}" {pt(x, y)} "R0")')
    s += ['  unless(dbSave(cv) error("symbol save failed"))', "  dbClose(cv)", ")"]
    return "\n".join(s)


def ends(p):
    if p.cell in ("nch", "pch"):
        sy = 1 if p.cell == "nch" else -1
        pins = {
            "D": (0.25, sy * 0.1875, 0, sy),
            "S": (0.25, -sy * 0.1875, 0, -sy),
            "G": (0, 0, -1, 0),
            "B": (0.25, 0, 1, 0),
        }
    elif p.cell == "RX65":
        pins = {
            "rf": (-1.25, 0, -1, 0),
            "out": (1.25, 0, 1, 0),
            "dd": (0, 1, 0, 1),
            "vss": (0, -1, 0, -1),
            "bref": (-1.25, -0.5, -1, 0),
            "bdet": (-1.25, 0.5, -1, 0),
            "cal": (-1.25, -0.5, -1, 0),
        }
    elif p.cell == "gnd":
        pins = {"gnd!": (0, 0, 0, 1)}
    elif p.orient == "R90":
        pins = {"PLUS": (0, 0, -1, 0), "MINUS": (0.375, 0, 1, 0)}
    else:
        pins = {"PLUS": (0, 0, 0, 1), "MINUS": (0, -0.375, 0, -1)}
    for k, net in p.terminals().items():
        x, y, dx, dy = pins[k]
        yield (net, x + p.x, y + p.y, dx, dy)


def connect(points, top):
    while points:
        n, x, y, dx, dy = points.pop(0)
        b = pt(x + 0.25 * dx, y + 0.25 * dy)
        # Pair nearest facing terminals on an unobstructed row/column.
        candidates = []
        for p in points:
            m, u, v, h, k = p
            d = (u - x) * dx + (v - y) * dy
            if n == m and (dx, dy) == (-h, -k) and (u - x) * dy == (v - y) * dx and 0 < d < 3:
                candidates.append((d, p))
        if candidates:
            _, p = min(candidates)
            points.remove(p)
            b = pt(p[1], p[2])
        if top and n == "vss":
            n = "gnd!"
        yield f'  slrWire(cv "{n}" {pt(x, y)} {b})'


def sch(top, save):
    cell = "tb_RX65" if top else "RX65"
    parts = bench() if top else core()
    s = [
        f'when(ddGetObj("{LIB}" "{cell}" "schematic") error("Existing {cell} left untouched"))',
        "let((cv inst result m)",
        f'  cv=dbOpenCellViewByType("{LIB}" "{cell}" "schematic" "schematic" "w")',
    ]
    points = []
    for p in parts:
        lib = LIB if p.cell == "RX65" else ("tsmcN65" if p.cell in ("nch", "pch") else "analogLib")
        props = " ".join(f'list("{k}" {quote(v)})' for k, v in p.props().items())
        s.append(
            f'  slrInst(cv "{lib}" "{p.cell}" "{p.name}" {pt(p.x, p.y)} "{p.orient}" list({props}))'
        )
        points.extend(ends(p))
    if not top:
        ports = [("rf", 0.25, 3), ("dd", 0.25, 6), ("vss", 0.25, 0), ("out", 19.25, 4.25)]
        if "bref" in PORTS:
            ports.extend([("bref", 0.25, 1.5), ("bdet", 0.25, 5.5)])
        if "cal" in PORTS:
            ports.append(("cal", 0.25, -5))
        for n, x, y in ports:
            master = {"input": "ipin", "output": "opin", "inputOutput": "iopin"}[PORTS[n]]
            s.append(f'  m=dbOpenCellViewByType("basic" "{master}" "symbol" "" "r")')
            s.append(f'  schCreatePin(cv m "{n}" "{PORTS[n]}" nil {pt(x, y)} "R0")')
            off = {"ipin": -0.0625, "iopin": 0, "opin": 0.0625}[master]
            points.append((n, x + off, y, -1 if n == "out" else 1, 0))
        for x, label in [
            (3, "1   RF detector / LPF"),
            (8, "2   Differential input"),
            (12.5, "3   Gain"),
            (17, "4   PWM buffer"),
        ]:
            s.append(f'  slrText(cv {pt(x, 7)} "{label}" 0.15)')
        if "cal" in PORTS:
            s.append('  slrText(cv list(6.5 -1.5) "5   Offset sampling" 0.15)')
            s.append('  slrText(cv list(14.5 -1.5) "6   Release timer and reset" 0.15)')
        else:
            s.append('  slrText(cv list(3.75 0.625) "Trim" 0.1)')
    else:
        s.extend(
            [
                '  slrText(cv list(3.875 4.5) "50 ohm source / external tuning" 0.12)',
                '  slrText(cv list(7.5 6.5) "SF7   125 kHz   symbol 48   -45 dBm sum" 0.15)',
            ]
        )
    s.extend(connect(points, top))
    s += ["  result=schCheck(cv)"]
    if save:
        s += ['  unless(dbSave(cv) error("schematic save failed"))']
    s += ["  dbClose(cv)", "  result", ")"]
    return "\n".join(s)


def audit():
    out = quote(Path("oa_readback.txt").resolve())
    s = ["let((fp cv cdfgData p)", "  fp=outfile(" + out + ")"]
    for cell, view in [("RX65", "symbol"), ("RX65", "schematic"), ("tb_RX65", "schematic")]:
        s += [
            f'  cv=dbOpenCellViewByType("{LIB}" "{cell}" "{view}" "" "r")',
            '  unless(cv error("Missing view"))',
            '  fprintf(fp "view %s %s\\n" cv~>cellName cv~>viewName)',
            '  foreach(term cv~>terminals fprintf(fp "port %s %s\\n" term~>name term~>direction))',
        ]
        if view == "schematic":
            s += [
                """  foreach(i cv~>instances
    unless(i~>libName=="basic"
      fprintf(fp "inst %s %s %s\\n" i~>name i~>libName i~>cellName)
      foreach(ti i~>instTerms fprintf(fp "pin %s %s\\n" ti~>name ti~>net~>name))
      cdfgData=cdfGetInstCDF(i)
      when(cdfgData
        foreach(k list("w" "l" "wf" "fingers" "simM" "nf" "ad" "as" "pd" "ps" "sa" "sb" "nrd" "nrs" "r" "c" "vdc" "expr" "behav_param" "model")
          p=cdfFindParamByName(cdfgData k)
          when(p && p~>value fprintf(fp "prop %s %L\\n" k p~>value))
        )
      )
    )
  )"""
            ]
        s += ["  dbClose(cv)"]
    s += ["  close(fp)", ")"]
    return "\n".join(s)


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--eco", action="store_true", help="create the 0.50 V RX65_LP variant")
    lp = args.parse_args().eco
    prefix = "lp_" if lp else ""
    for step, body in [
        ("symbol", symbol()),
        ("rx", sch(False, True)),
        ("tb", sch(True, True)),
        ("readback", audit()),
    ]:
        if lp:
            body = body.replace("RX65", "RX65_LP").replace("oa_readback.txt", "lp_oa_readback.txt")
            body = body.replace('"29.8M"', '"29.45M"').replace(
                'list("vdc" "0.6")', 'list("vdc" "0.5")'
            )
        Path(prefix + step + ".il").write_text(HEADER + body + "\n")
