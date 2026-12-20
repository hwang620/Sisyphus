"""Create the PDK source counterpart to the GDS. Reuse the checked RX65 drawing."""

from pathlib import Path
import sys
from layout import recipe, devices, MIRRORS, supply, AZ
import make_oa
from rx65 import Part


class Physical(Part):
    def props(self):
        if self.name in resistors:
            count, length = resistors[self.name]
            return dict(w="400n", l=f"{length:g}u", segments=str(count), segSp="400n")
        if self.name in caps:
            side = f"{caps[self.name]:g}u"
            return dict(lt=side, wt=side, lay_m="6")
        return super().props()


def parts():
    items = [Physical(**vars(p)) for p in devices(cell)]
    for p in items:
        if p.name in ("MT", "MT2"):
            p.value = tail + " 240n"
        if p.name == "CC":
            p.nets = "gate rf"
    return items


if __name__ == "__main__":
    cell = sys.argv[1]
    out = Path(cell)
    resistors, caps, tail = recipe(cell)
    make_oa.core = parts
    if cell == "RX65_TRIM":
        from rx65 import PORTS, PINS

        PORTS.update(bref="input", bdet="input")
        PINS["RX65"] += " bref bdet"
    if cell in AZ:
        from rx65 import PORTS, PINS

        PORTS.update(cal="input")
        PINS["RX65"] += " cal"
    original = make_oa.bench

    def bench():
        values = original()
        next(p for p in values if p.name == "VDD").value = str(supply(cell))
        if cell == "RX65_FAST" or cell in MIRRORS:
            next(p for p in values if p.name == "CT").value = "835f"
        if cell == "RX65_TRIM":
            next(p for p in values if p.name == "I0").nets += " bref bdet"
            values.extend(
                [
                    Part("VBR", "vdc", "bref vss", "0.2425", 3, 1.5),
                    Part("VBD", "vdc", "bdet vss", "0.2425", 4.5, 1.5),
                ]
            )
        if cell in AZ:
            next(p for p in values if p.name == "I0").nets += " cal"
            values.append(Part("VCAL", "vdc", "cal vss", "0", 3.5, 1.5))
            dd = next(p for p in values if p.name == "VDD")
            dd.cell = "bsource"
            dd.value = f"{supply(cell):g}*min(time/1e-6,1)"
            rf = next(p for p in values if p.name == "VRF")
            rf.value = rf.value.replace("time", "max(time-360u,0)")
        return values

    make_oa.bench = bench
    for step, body in [
        ("symbol", make_oa.symbol()),
        ("rx", make_oa.sch(False, True)),
        ("tb", make_oa.sch(True, True)),
        ("readback", make_oa.audit()),
    ]:
        body = body.replace("RX65", cell)
        if step == "rx":
            body = body.replace('"analogLib" "cap"', '"tsmcN65" "mimcap_6m_1p5"')
            body = body.replace('"analogLib" "res"', '"tsmcN65" "rppolywo"')
        if step == "readback":
            body = body.replace("oa_readback.txt", cell + "/oa_readback.txt")
            body = body.replace(
                '"behav_param" "model"',
                '"behav_param" "model" "wt" "lt" "segments" "res" "srs" "segSp" "lay_m" "mimflag"',
            )
        # The MIM callback enforces LT >= WT. Set a staging length before WT.
        if step == "rx":
            for width in caps.values():
                val = f"{width:g}u"
                before = f'list("lt" "{val}") list("wt" "{val}")'
                body = body.replace(
                    before, f'list("lt" "30u") list("wt" "{val}") list("lt" "{val}")'
                )
        (out / (step + ".il")).write_text(make_oa.HEADER + body + "\n")
    (out / "export.ocn").write_text(
        (Path(__file__).resolve().parents[1] / "extract.ocn")
        .read_text()
        .replace("tb_RX65", "tb_" + cell)
    )
