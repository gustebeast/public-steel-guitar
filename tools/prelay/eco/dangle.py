"""dangle.py <board.kicad_pcb> <finish.drc.json>: what each dangling track / via warning is.
For a track: its layer, length, and for each end what copper of its net lies there (pad / via / track / nothing).
For a via: the layers on which a track or pad of its net touches it."""
import sys, json, re, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
d = json.load(open(sys.argv[2], encoding="utf-8"))
tr = [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T]
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
pads = [p for f in b.GetFootprints() for p in f.Pads()]
zones = list(b.Zones())
def xy(p): return (round(mm(p.x) - 100, 2), round(100 - mm(p.y), 2))
def at(pt, net, layer, skip=None):
    out = []
    for p in pads:
        if p.GetNetname() == net and p.IsOnLayer(layer) and p.HitTest(pt): out.append("pad %s.%s" % (p.GetParentFootprint().GetReference(), p.GetNumber()))
    for v in vias:
        if v.GetNetname() == net and v.HitTest(pt): out.append("via")
    n = sum(1 for t in tr if t is not skip and t.GetNetname() == net and t.GetLayer() == layer and t.HitTest(pt))
    if n: out.append("%d track(s)" % n)
    if any(z.GetNetname() == net and z.IsOnLayer(layer) and z.HitTestFilledArea(layer, pt) for z in zones): out.append("pour")
    return out
res = []
for x in d["violations"]:
    if x["type"] not in ("track_dangling", "via_dangling"): continue
    it = x["items"][0]; P = pcbnew.VECTOR2I(pcbnew.FromMM(it["pos"]["x"]), pcbnew.FromMM(it["pos"]["y"]))
    net = re.search(r"\[(.*?)\]", it["description"]).group(1)
    if x["type"] == "via_dangling":
        v = min((v for v in vias if v.GetNetname() == net), key=lambda v: (v.GetPosition() - P).EuclideanNorm())
        ls = []
        for L in b.GetEnabledLayers().CuStack():
            a = at(v.GetPosition(), net, L)
            a = [q for q in a if q != "via"]
            if a: ls.append("%s: %s" % (b.GetLayerName(L), ", ".join(a)))
        res.append(("VIA", net, xy(v.GetPosition()), "; ".join(ls) or "NOTHING"))
    else:
        cand = [t for t in tr if t.GetNetname() == net and t.HitTest(P)]
        t = min(cand, key=lambda t: t.GetLength()) if cand else None
        if t is None: res.append(("TRACK", net, xy(P), "not found")); continue
        ends = []
        for e in (t.GetStart(), t.GetEnd()):
            a = at(e, net, t.GetLayer(), skip=t)
            ends.append("%s %s" % (xy(e), "+".join(a) if a else "FREE"))
        res.append(("TRACK", net, b.GetLayerName(t.GetLayer()), "%.2f mm" % mm(t.GetLength()), " | ".join(ends)))
for r in sorted(res, key=str): print(*r)
