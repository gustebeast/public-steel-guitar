import sys, math, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); M = pcbnew.ToMM; F = pcbnew.FromMM
fps = {f.GetReference(): f for f in b.GetFootprints()}
tr = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]; vi = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]
print("tracks", len(tr), "min width %.3f" % min(M(t.GetWidth()) for t in tr), "vias", len(vi), collections.Counter((round(M(v.GetDrill()), 2), round(M(v.GetWidth(pcbnew.F_Cu)), 2)) for v in vi))
print("vias by net", collections.Counter(v.GetNetname() for v in vi).most_common(4))
zl = {}
for z in b.Zones():
    for l in z.GetLayerSet().Seq():
        ps = z.GetFilledPolysList(l)
        ar = sorted((ps.Outline(i).Area() / 1e12 for i in range(ps.OutlineCount())), reverse=True)
        holes = sum(ps.HoleCount(i) for i in range(ps.OutlineCount()))
        zl[(z.GetNetname(), b.GetLayerName(l))] = ps
        print("zone", z.GetNetname(), b.GetLayerName(l), "pieces", len(ar), "largest %.0f mm2 of %.0f" % (ar[0], sum(ar)), "holes", holes, "board 1845")
def cover(ps, box, n=12):
    x0, x1, y0, y1 = box; k = 0
    for i in range(n):
        for j in range(n):
            k += ps.Contains(pcbnew.VECTOR2I(int(x0 + (x1 - x0) * (i + .5) / n), int(y0 + (y1 - y0) * (j + .5) / n)))
    return 100.0 * k / n / n
g1 = zl[("GND", "In1.Cu")]
for r in ["U14", "U15", "U16", "U17", "U18", "U3", "U4", "U8", "U9", "U5", "U11", "Q1"]:
    f = fps[r]; bx = f.GetBoundingBox(False, False)
    box = (bx.GetLeft(), bx.GetRight(), bx.GetTop(), bx.GetBottom())
    pads = collections.Counter(q.GetNetname() for q in f.Pads())
    inv = [v for v in vi if box[0] <= v.GetPosition().x <= box[1] and box[2] <= v.GetPosition().y <= box[3]]
    ep = [q for q in f.Pads() if q.GetBoundingBox().GetWidth() > F(1.2) and q.GetBoundingBox().GetHeight() > F(0.9)]
    epi = []
    for q in ep:
        e = q.GetBoundingBox()
        epi.append((q.GetNumber(), q.GetNetname(), "%.2fx%.2f" % (M(e.GetWidth()), M(e.GetHeight())), sum(1 for v in vi if e.Contains(v.GetPosition()) and v.GetNetname() == q.GetNetname())))
    print(r, f.GetFPIDAsString().split(":")[-1][:28], "side", "B" if f.IsFlipped() else "F", "In1 GND under body %.0f%%" % cover(g1, box), "vias in body", len(inv), "big pads (num, net, size, own vias)", epi)
# edges and big ceramics
E = (100 - 8.13, 100 + 8.13, 100 - 56.75, 100 + 56.75)
near = []
for r, f in fps.items():
    p = f.GetPosition(); x, y = M(p.x), M(p.y)
    d = min(x - E[0], E[1] - x, y - E[2], E[3] - y)
    name = f.GetFPIDAsString().split(":")[-1]
    if name.startswith("C_") and any(s in name for s in ("0805", "1206", "1210")): near.append((round(d, 2), r, name[:12], round(f.GetOrientationDegrees())))
print("ceramics 0805+ nearest an edge:", sorted(near)[:6], "count", len(near))
allp = sorted((round(min(M(q.GetBoundingBox().GetLeft()) - E[0], E[1] - M(q.GetBoundingBox().GetRight()), M(q.GetBoundingBox().GetTop()) - E[2], E[3] - M(q.GetBoundingBox().GetBottom())), 2), f.GetReference() + "." + q.GetNumber()) for f in b.GetFootprints() for q in f.Pads())
print("pads nearest an edge:", allp[:5])
cu = min(min(M(t.GetStart().x), M(t.GetEnd().x)) - M(t.GetWidth()) / 2 - E[0] for t in tr), min(E[1] - max(M(t.GetStart().x), M(t.GetEnd().x)) - M(t.GetWidth()) / 2 for t in tr)
print("track copper to -X edge %.3f, to +X edge %.3f" % cu)
# silk
sk = collections.Counter(); txt = []
for d in b.GetDrawings():
    ln = b.GetLayerName(d.GetLayer())
    if "Silk" in ln:
        sk[(ln, d.GetClass())] += 1
        if d.GetClass() in ("PCB_TEXT",): txt.append((ln[0], d.GetText(), round(M(d.GetTextHeight()), 2), round(M(d.GetPosition().x) - 100, 1), round(100 - M(d.GetPosition().y), 1)))
for f in b.GetFootprints():
    for g in list(f.GraphicalItems()) + [f.Reference(), f.Value()]:
        if "Silk" in b.GetLayerName(g.GetLayer()) and (g.GetClass() != "PCB_FIELD" or g.IsVisible()):
            sk[(b.GetLayerName(g.GetLayer()), "fp " + g.GetClass())] += 1
            if g.GetClass() in ("PCB_FIELD", "PCB_TEXT"): txt.append((b.GetLayerName(g.GetLayer())[0], f.GetReference() + ":" + g.GetText(), round(M(g.GetTextHeight()), 2)))
print("silk", dict(sk)); print("silk text", txt[:60])
# heights unknown; J4
j = fps["J4"]; print("J4", j.GetFPIDAsString(), "side", "B" if j.IsFlipped() else "F", "pos (%.2f, %.2f)" % (M(j.GetPosition().x) - 100, 100 - M(j.GetPosition().y)), "rot", j.GetOrientationDegrees(), "pad1 (%.2f, %.2f)" % (M(j.FindPadByNumber("1").GetPosition().x) - 100, 100 - M(j.FindPadByNumber("1").GetPosition().y)), "pad2 (%.2f, %.2f)" % (M(j.FindPadByNumber("2").GetPosition().x) - 100, 100 - M(j.FindPadByNumber("2").GetPosition().y)), "pad20 (%.2f, %.2f)" % (M(j.FindPadByNumber("20").GetPosition().x) - 100, 100 - M(j.FindPadByNumber("20").GetPosition().y)))
for r in ("D1", "PD1A", "PD1B", "Qd1A", "Q1", "Q11"):
    f = fps[r]; print(r, "side", "B" if f.IsFlipped() else "F", "rot", f.GetOrientationDegrees(), [(q.GetNumber(), q.GetNetname(), round(M(q.GetPosition().x) - 100, 2), round(100 - M(q.GetPosition().y), 2)) for q in f.Pads()][:9])
