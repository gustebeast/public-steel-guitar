import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); M = pcbnew.ToMM
for spec in sys.argv[2:]:
    ref, num, rad = spec.split(":"); rad = float(rad)
    q = [q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == num][0]
    p = q.GetPosition(); px, py = M(p.x), M(p.y); bx = q.GetBoundingBox()
    print("== %s.%s at (%.2f, %.2f) pad %.2f x %.2f" % (ref, num, px - 100, 100 - py, M(bx.GetWidth()), M(bx.GetHeight())))
    for t in b.GetTracks():
        if t.GetClass() == "PCB_VIA":
            v = t.GetPosition(); d = math.hypot(M(v.x) - px, M(v.y) - py)
            if d < rad + 0.6: print("   via %-10s (%.2f, %.2f) d %.2f" % (t.GetNetname(), M(v.x) - 100, 100 - M(v.y), d))
        else:
            a, c = t.GetStart(), t.GetEnd()
            x1, y1, x2, y2 = M(a.x), M(a.y), M(c.x), M(c.y); dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
            u = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
            d = math.hypot(px - x1 - u * dx, py - y1 - u * dy)
            if d < rad: print("   trk %-10s %-6s w%.2f (%.2f,%.2f)-(%.2f,%.2f) d %.2f" % (t.GetNetname(), b.GetLayerName(t.GetLayer()), M(t.GetWidth()), x1 - 100, 100 - y1, x2 - 100, 100 - y2, d))
    for f in b.GetFootprints():
        for o in f.Pads():
            op = o.GetPosition(); d = math.hypot(M(op.x) - px, M(op.y) - py)
            if 0 < d < rad + 0.5: print("   pad %s.%s %-10s %s (%.2f, %.2f) d %.2f" % (f.GetReference(), o.GetNumber(), o.GetNetname(), "B" if f.IsFlipped() else "F", M(op.x) - 100, 100 - M(op.y), d))
