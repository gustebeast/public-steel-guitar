import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); M = pcbnew.ToMM; F = pcbnew.FromMM
zs = [(z, l) for z in b.Zones() for l in z.GetLayerSet().Seq() if b.GetLayerName(l) == "In6.Cu"]
for spec in sys.argv[2:]:
    net, x, y = spec.split(":"); x, y = float(x) + 100, 100 - float(y); best = None
    for t in b.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net:
            a, c = t.GetStart(), t.GetEnd(); x1, y1, x2, y2 = M(a.x), M(a.y), M(c.x), M(c.y); dx, dy = x2 - x1, y2 - y1; L = dx*dx + dy*dy
            u = 0 if L == 0 else max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / L)); d = math.hypot(x - x1 - u * dx, y - y1 - u * dy)
            if best is None or d < best[0]: best = (d, b.GetLayerName(t.GetLayer()))
    # In6 plane under a 12 mm stretch around the point, both axes
    cov = lambda px, py: any(z.GetFilledPolysList(l).Contains(pcbnew.VECTOR2I(F(px), F(py))) for z, l in zs)
    n = [cov(x, y + k * 0.25) for k in range(-24, 25)] ; m = [cov(x + k * 0.25, y) for k in range(-24, 25) if abs(x + k * 0.25 - 100) < 8]
    print(net, best[1], "In6 under it: along y %d/%d, along x %d/%d" % (sum(n), len(n), sum(m), len(m)))
