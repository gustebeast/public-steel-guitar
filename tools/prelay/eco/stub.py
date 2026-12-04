"""stub.py <board> <finish.drc.json>: for each track KiCad calls dangling (longer than 0.3 mm), walk it from
each end in 0.05 mm steps and report how far the first other copper of its net is (track on the layer, via, pad):
that distance is the real stub."""
import sys, json, re, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; MM = pcbnew.FromMM
d = json.load(open(sys.argv[2], encoding="utf-8"))
tr = [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T]
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
pads = [p for f in b.GetFootprints() for p in f.Pads()]
def other(t, pt):
    net, L = t.GetNetname(), t.GetLayer()
    for o in tr:
        if o is not t and o.GetNetname() == net and o.GetLayer() == L and o.HitTest(pt): return "track"
    for v in vias:
        if v.GetNetname() == net and v.HitTest(pt): return "via"
    for p in pads:
        if p.GetNetname() == net and p.IsOnLayer(L) and p.HitTest(pt): return "pad %s.%s" % (p.GetParentFootprint().GetReference(), p.GetNumber())
    return None
seen = set()
for x in d["violations"]:
    if x["type"] != "track_dangling": continue
    it = x["items"][0]; P = pcbnew.VECTOR2I(MM(it["pos"]["x"]), MM(it["pos"]["y"]))
    net = re.search(r"\[(.*?)\]", it["description"]).group(1)
    cand = [t for t in tr if t.GetNetname() == net and t.HitTest(P)]
    if not cand: continue
    t = min(cand, key=lambda t: t.GetLength())
    if id(t) in seen or mm(t.GetLength()) < 0.3: continue
    seen.add(id(t))
    s, e = t.GetStart(), t.GetEnd(); n = max(1, int(mm(t.GetLength()) / 0.05)); res = []
    for a, c in ((s, e), (e, s)):
        hit = None
        for i in range(n + 1):
            pt = pcbnew.VECTOR2I(int(a.x + (c.x - a.x) * i / n), int(a.y + (c.y - a.y) * i / n))
            o = other(t, pt)
            if o: hit = (round(i * mm(t.GetLength()) / n, 2), o); break
        res.append("end (%.2f, %.2f): %s" % (mm(a.x) - 100, 100 - mm(a.y), "first copper %s mm in (%s)" % hit if hit else "NONE"))
    print(net, b.GetLayerName(t.GetLayer()), "%.1f mm w %.2f |" % (mm(t.GetLength()), mm(t.GetWidth())), " | ".join(res))
