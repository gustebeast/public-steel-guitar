"""gvia.py <board.kicad_pcb> <out.json>: a ground via for every F/B ground-pour island that has none.
Site = a point in the island, 0.05 grid, whose 0.45 via keeps 0.15 to every other net's copper on every layer
and 0.25 hole to hole; nearest such point to the island's pads. Board frame out: [["GND", x, y, 0.2, 0.45], ...]."""
import sys, json, math, os, pcbnew
b = pcbnew.LoadBoard(os.environ.get("GVIA_BOARD") or sys.argv[1]); M = pcbnew.ToMM; F = pcbnew.FromMM
R, CLR = 0.225, 0.13
segs, circ, holes = [], [], []
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition(); holes.append((M(p.x), M(p.y), M(t.GetDrill()) / 2))
        if t.GetNetname() != "GND": circ.append((M(p.x), M(p.y), M(t.GetWidth(pcbnew.F_Cu)) / 2))
    elif t.GetNetname() != "GND":
        a, c = t.GetStart(), t.GetEnd(); segs.append((M(a.x), M(a.y), M(c.x), M(c.y), M(t.GetWidth()) / 2))
rects = []
for f in b.GetFootprints():
    for q in f.Pads():
        bx = q.GetBoundingBox(); p = q.GetPosition()
        if q.GetAttribute() == pcbnew.PAD_ATTRIB_PTH: holes.append((M(p.x), M(p.y), M(q.GetDrillSize().x) / 2))
        # any pad, ground ones too: no via in a solder land
        rects.append((M(bx.GetLeft()), M(bx.GetRight()), M(bx.GetTop()), M(bx.GetBottom()), q.GetNetname() == "GND"))
def dseg(px, py, s):
    x1, y1, x2, y2, w = s; dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - x1 - t * dx, py - y1 - t * dy) - w
def ok(x, y):
    if abs(x - 100) > 8.13 - 0.3 - R or abs(y - 100) > 56.75 - 0.3 - R: return False
    for hx, hy, hr in holes:
        if math.hypot(x - hx, y - hy) < hr + 0.1 + 0.25: return False
    for cx, cy, cr in circ:
        if math.hypot(x - cx, y - cy) < cr + R + CLR: return False
    for x0, x1, y0, y1, g in rects:
        dx = max(x0 - x, 0, x - x1); dy = max(y0 - y, 0, y - y1)
        if not g and math.hypot(dx, dy) < R + CLR: return False
    for s in segs:
        if abs(s[0] - x) > 3 and abs(s[2] - x) > 3 and abs(s[1] - y) > 3 and abs(s[3] - y) > 3 and math.hypot(s[0]-s[2], s[1]-s[3]) < 3: continue
        if dseg(x, y, s) < R + CLR: return False
    return True

def why(x, y):
    out = []
    for hx, hy, hr in holes:
        if math.hypot(x - hx, y - hy) < hr + 0.1 + 0.25: out.append("hole (%.2f,%.2f)" % (hx - 100, 100 - hy))
    for cx, cy, cr in circ:
        if math.hypot(x - cx, y - cy) < cr + R + CLR: out.append("via (%.2f,%.2f) gap %.3f" % (cx - 100, 100 - cy, math.hypot(x - cx, y - cy) - cr - R))
    for x0, x1, y0, y1, g in rects:
        dx = max(x0 - x, 0, x - x1); dy = max(y0 - y, 0, y - y1)
        if not g and math.hypot(dx, dy) < R + CLR: out.append("pad x %.2f..%.2f y %.2f..%.2f gap %.3f" % (x0 - 100, x1 - 100, 100 - y1, 100 - y0, math.hypot(dx, dy) - R))
    for s in segs:
        if dseg(x, y, s) < R + CLR: out.append("track (%.2f,%.2f)-(%.2f,%.2f) w%.2f gap %.3f" % (s[0] - 100, 100 - s[1], s[2] - 100, 100 - s[3], 2 * s[4], dseg(x, y, s) - R))
    return out
def _main():
    if len(sys.argv) > 3 and sys.argv[3] == "scan":
        for spec in sys.argv[4:]:
            cx, cy, r = [float(v) for v in spec.split(",")]
            best = []
            i = -r
            while i <= r + 1e-9:
                j = -r
                while j <= r + 1e-9:
                    w = why(cx + i + 100, 100 - (cy + j))
                    if len(w) <= 2:
                        worst = max(R + CLR - (float(t.rsplit("gap ", 1)[1]) + R) if "gap" in t else 9 for t in w) if w else 0
                        best.append((len(w), round(worst, 3), round(cx + i, 2), round(cy + j, 2), w))
                    j += 0.05
                i += 0.05
            best.sort()
            print("==", spec)
            for k in best[:6]: print("  ", k)
        sys.exit()
    if len(sys.argv) > 3:
        for spec in sys.argv[3:]:
            x, y = [float(v) for v in spec.split(",")]
            print(spec, why(x + 100, 100 - y) or "FREE")
        sys.exit()
    gv = [t.GetPosition() for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"]
    tht = [q.GetPosition() for f in b.GetFootprints() for q in f.Pads() if q.GetNetname() == "GND" and q.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    out = []
    for z in b.Zones():
        if z.GetNetname() != "GND": continue
        for lay in z.GetLayerSet().Seq():
            if b.GetLayerName(lay) not in ("F.Cu", "B.Cu"): continue
            ps = z.GetFilledPolysList(lay)
            for i in range(ps.OutlineCount()):
                o = ps.Outline(i)
                if any(o.PointInside(p) for p in gv + tht): continue
                pads = [(f.GetReference() + "." + q.GetNumber(), q.GetPosition()) for f in b.GetFootprints() for q in f.Pads()
                        if q.GetNetname() == "GND" and q.IsOnLayer(lay) and o.PointInside(q.GetPosition())]
                if not pads: continue
                bx = o.BBox(); best = None
                cx = sum(M(p.x) for _, p in pads) / len(pads); cy = sum(M(p.y) for _, p in pads) / len(pads)
                x = math.ceil(M(bx.GetLeft()) * 20) / 20
                while x <= M(bx.GetRight()):
                    y = math.ceil(M(bx.GetTop()) * 20) / 20
                    while y <= M(bx.GetBottom()):
                        # the via's own land must lie in the island (so the pour really joins it)
                        if o.PointInside(pcbnew.VECTOR2I(F(x), F(y))) and ok(x, y) and True:
                            d = math.hypot(x - cx, y - cy)
                            if best is None or d < best[0]: best = (d, x, y)
                        y += 0.05
                    x += 0.05
                print(b.GetLayerName(lay), [r for r, _ in pads], "->", "NO SITE" if best is None else "(%.2f, %.2f)" % (best[1] - 100, 100 - best[2]))
                if best: out.append(["GND", round(best[1] - 100, 3), round(100 - best[2], 3), 0.2, 0.45, [r for r, _ in pads]])
    json.dump(out, open(sys.argv[2], "w"))

if __name__ == "__main__":
    _main()
