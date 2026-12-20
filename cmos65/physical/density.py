"""Floating fill using PDK dummy data types. Keep away from functional routes."""


def fill(il, cap, ymax, xmax, mirror=False, spacing=51):
    az = "CA" in cap
    if az:
        from az_cell import XY

    def grid(layer, dx, dy, pitch, blocks, lo=-45.9, hi=None):
        # One strip at a time to keep the generated expressions small.
        hi = xmax if hi is None else hi
        for k in range(170):
            x = round(lo + 0.05 + k * pitch, 4)
            if x + dx > hi:
                break
            rows = []
            offset = 1.15 if layer == "M6" and hi == -6 and cap["CF"] < 13 else 0
            for j in range(210):
                y = round(-37.3 + offset + j * pitch, 4)
                if y + dy > ymax:
                    break
                if any(x + dx > a and x < b and y + dy > c and y < d for a, b, c, d in blocks):
                    continue
                rows.append(str(y))
            if rows:
                il.append(
                    f'foreach(slrY list({" ".join(rows)}) dbCreateRect(cv list("{layer}" "dummy") list(list({x} slrY) list({x + dx:.4f} slrY+{dy}))))'
                )

    keep = [(-12, -4.8, -3.6, 8.6)] if mirror else []
    if az:
        keep.append((39, 70, -1.45, 3))
    grid("OD", 2.84, 2.84, 3.28, [(-1.1, 43.6, -1.35, 4.9), (49.55, 160, 18.5, ymax)] + keep)
    # Exclude all device and bus keep-outs that touch each metal.
    for k in range(1, 6):
        limits = []
        if k == 1:
            limits.extend(
                [
                    (-11.8 if mirror else -1.5, 43.5, -1.45, 14.7),
                    (39.8, 51.1, 18, ymax),
                    (xmax - 3 if mirror else 141, xmax + 2, 18, ymax),
                ]
            )
        if k == 2:
            limits.extend([(-45, 49.5, 2 if mirror else 5, 14.8), (39.8, 49, 18, ymax)])
        if k == 3:
            limits.extend([(-46, -11, -31, 73), (39.8, 49, 5, ymax)])
        if az:
            if k <= 2:
                limits.append((38, 94 if k == 2 else 71, -1.5, 15))
            if k == 3:
                for xx in [-5.26, 31.86, 35.74, 48.76, 56.74, 92.86]:
                    limits.append((xx - 2, xx + 2, -34, 14.5))
            if k in (4, 5):
                for key, (x, y) in XY.items():
                    w = cap[key]
                    limits.append((x - 7, x + w + 7, y + w / 2 - 2, y + w / 2 + 2))
                    if k == 5:
                        limits.append((x - 2.1, x + w + 2.1, y - 4.05, y + w + 4.05))
        if k in (4, 5):
            for j, w in enumerate(list(cap.values())[:3]):
                y = -35 + spacing * j
                limits.extend([(-46, -11, y + 3, y + 7)])
                if k == 5:
                    limits.append((-40.1, -35.95 + w, y - 4.05, y + w + 4.05))
        grid("M" + str(k), 2.25, 2.25, 4.75, limits)
    caps = []
    for j, w in enumerate(list(cap.values())[:3]):
        y = -35 + spacing * j
        caps.extend([(-40.55, -35.4 + w, y - 3.2, y + w + 3.2), (-47, -10, y + 3.6, y + 6.4)])
    side = 2.995 if cap["CF"] < 13 else 2.98
    grid("M6", side, side, 3.84, caps, hi=-6)
    if az:
        lower = [(-10, 104, 6.0, 90)]
        for key, (x, y) in XY.items():
            w = cap[key]
            lower.extend(
                [
                    (x - 2.55, x + w + 2.6, y - 3.2, y + w + 3.2),
                    (x - 7, x + w + 7, y + w / 2 - 1.5, y + w / 2 + 1.5),
                ]
            )
        grid("M6", side, side, 3.84, lower, lo=-5.45)
        grid("M6", 2.25, 2.25, 4.75, [(-10, 104, -50, 6.9)], lo=-5.45)
    else:
        grid("M6", 2.25, 2.25, 4.75, [], lo=-5.45)
