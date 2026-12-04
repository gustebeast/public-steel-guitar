"""cudump.py <pcb> <out.json>: every pad, track and via in board frame (x - 100, 100 - y)."""
import json, sys
try:
    import wx as _wx
    _wx.DisableAsserts()
except Exception:
    pass
import pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
mm = pcbnew.ToMM
def bf(p): return [round(mm(p.x) - 100, 3), round(100 - mm(p.y), 3)]
out = {"pads": [], "tracks": [], "vias": []}
for fp in b.GetFootprints():
    for pad in fp.Pads():
        bb = pad.GetBoundingBox()
        ls = pad.GetLayerSet()
        lay = "*" if (ls.Contains(pcbnew.F_Cu) and ls.Contains(pcbnew.B_Cu)) else ("F.Cu" if ls.Contains(pcbnew.F_Cu) else "B.Cu")
        out["pads"].append([fp.GetReference(), pad.GetNumber(), pad.GetNetname(), bf(pad.GetPosition()),
                            round(mm(bb.GetWidth()), 3), round(mm(bb.GetHeight()), 3), lay])
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        out["vias"].append([t.GetNetname(), bf(t.GetPosition()), round(mm(t.GetWidth(pcbnew.F_Cu)), 3)])
    else:
        out["tracks"].append([t.GetNetname(), b.GetLayerName(t.GetLayer()), bf(t.GetStart()), bf(t.GetEnd()), round(mm(t.GetWidth()), 3)])
json.dump(out, open(sys.argv[2], "w"))
print(len(out["pads"]), len(out["tracks"]), len(out["vias"]))
