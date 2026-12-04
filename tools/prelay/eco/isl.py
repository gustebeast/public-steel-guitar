import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); M = pcbnew.ToMM
vias = [(t.GetPosition(), t) for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == "GND"]
tht = [(q.GetPosition(), q) for f in b.GetFootprints() for q in f.Pads() if q.GetNetname() == "GND" and q.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
smd = [(q.GetPosition(), f.GetReference() + "." + q.GetNumber(), q) for f in b.GetFootprints() for q in f.Pads() if q.GetNetname() == "GND" and q.GetAttribute() != pcbnew.PAD_ATTRIB_PTH]
ends = [(p, t.GetLayer()) for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == "GND" for p in (t.GetStart(), t.GetEnd())]
for z in b.Zones():
    if z.GetNetname() != "GND": continue
    for lay in z.GetLayerSet().Seq():
        ln = b.GetLayerName(lay)
        if ln not in ("F.Cu", "B.Cu"): continue
        ps = z.GetFilledPolysList(lay)
        n = 0
        for i in range(ps.OutlineCount()):
            o = ps.Outline(i)
            inside = lambda p: o.PointInside(p)
            if any(inside(p) for p, _ in vias) or any(inside(p) for p, _ in tht): continue
            bx = o.BBox()
            pads = [r for p, r, q in smd if q.IsOnLayer(lay) and inside(p)]
            tr = sum(1 for p, l in ends if l == lay and inside(p))
            n += 1
            print("%s island x %.2f..%.2f y %.2f..%.2f area %.2f pads %s track ends %d" % (ln, M(bx.GetLeft()) - 100, M(bx.GetRight()) - 100, 100 - M(bx.GetBottom()), 100 - M(bx.GetTop()), ps.Outline(i).Area() / 1e12, pads, tr))
        print(ln, ps.OutlineCount(), "pieces,", n, "with no via or hole in them")
