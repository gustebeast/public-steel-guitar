"""mazeapply.py <pcb> <routes.json>: lay maze.py's tracks and vias (board frame) on the board; refill; save."""
import json, sys
try:
    import wx as _wx
    _wx.DisableAsserts()
except Exception:
    pass
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
r = json.load(open(sys.argv[2]))
K = lambda p: pcbnew.VECTOR2I(pcbnew.FromMM(p[0] + 100.0), pcbnew.FromMM(100.0 - p[1]))
n = 0
_keep = []
import os as _os
_VW = float(_os.environ.get('MAZE_VIA', '0.6')); _VD = 0.2 if _VW < 0.5 else 0.3    # the narrow board's 0.2 / 0.45 filled vias
B = lambda p: (round(pcbnew.ToMM(p.x) - 100.0, 3), round(100.0 - pcbnew.ToMM(p.y), 3))
near = lambda p, q: abs(p[0] - q[0]) < 0.002 and abs(p[1] - q[1]) < 0.002
rt = [(t[0], t[1], tuple(t[2]), tuple(t[3])) for t in r.get("remove_tracks", [])]
rv = [(v[0], tuple(v[1])) for v in r.get("remove_vias", [])]
gone = 0
for t in list(b.GetTracks()):
    if t.GetClass() == "PCB_VIA":
        hit = any(t.GetNetname() == nn and near(B(t.GetPosition()), p) for nn, p in rv)
    else:
        s_, e_ = B(t.GetStart()), B(t.GetEnd())
        ln = b.GetLayerName(t.GetLayer())
        hit = any(t.GetNetname() == nn and ln == L and near(s_, a_) and near(e_, b_) for nn, L, a_, b_ in rt)
    if hit:
        b.Remove(t); _keep.append(t); gone += 1
assert gone == len(rt) + len(rv), (gone, len(rt), len(rv))
for net, layer, w, pts in r["tracks"]:
    ni = b.FindNet(net)
    assert ni is not None, net
    for a, e in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(K(a)); t.SetEnd(K(e)); t.SetWidth(pcbnew.FromMM(w)); t.SetLayer(b.GetLayerID(layer)); t.SetNet(ni)
        b.Add(t); n += 1
for net, x, y in r["vias"]:
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(K((x, y))); v.SetDrill(pcbnew.FromMM(_VD)); v.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(_VW))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(b.FindNet(net))
    b.Add(v); n += 1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[1])
print("laid", n, "took up", gone)
