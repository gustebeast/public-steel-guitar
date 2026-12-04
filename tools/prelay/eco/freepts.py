import sys, os, math
os.environ["GVIA_BOARD"] = sys.argv[1]
import pcbnew, gvia as G
b = G.b; M = pcbnew.ToMM
for spec in sys.argv[2:]:
    ref, num = spec.split(".")
    q = [q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == num][0]
    bx = q.GetBoundingBox(); x0, x1, y0, y1 = M(bx.GetLeft()), M(bx.GetRight()), M(bx.GetTop()), M(bx.GetBottom())
    have = [(round(M(t.GetPosition().x) - 100, 2), round(100 - M(t.GetPosition().y), 2)) for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and bx.Contains(t.GetPosition())]
    pts = []
    x = x0 + 0.25
    while x <= x1 - 0.25:
        y = y0 + 0.25
        while y <= y1 - 0.25:
            if not G.why(x, y) and all(math.hypot(x - a, y - c) >= 0.75 for a, c in pts) and all(math.hypot(x - 100 - a, 100 - y - c) >= 0.7 for a, c in have):
                pts.append((x, y))
            y += 0.05
        x += 0.05
    print(spec, q.GetNetname(), "has", have, "free:", [(round(a - 100, 2), round(100 - c, 2)) for a, c in pts])
