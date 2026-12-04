import sys, pcbnew, math
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
def xy(p): return (round(mm(p.x)-100,2), round(100-mm(p.y),2))
vias = [t for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T]
print("zones:")
for z in b.Zones():
    print("  ", z.GetNetname(), z.GetLayerSet().FmtHex()[-12:], "padconn", z.GetPadConnection(), "minw", mm(z.GetMinThickness()), "clr", mm(z.GetLocalClearance().value() if hasattr(z.GetLocalClearance(),'value') else 0) if 0 else "")
def near_vias(pad, net, r):
    c = pad.GetPosition(); return [v for v in vias if v.GetNetname()==net and math.hypot(mm(v.GetPosition().x-c.x), mm(v.GetPosition().y-c.y))<=r]
def inpad(pad):
    return [v for v in vias if v.GetNetname()==pad.GetNetname() and pad.HitTest(v.GetPosition())]
for ref in ["Q1","J4","U4","U14","U3","D1","TP21","TP22","TP23","TP24","TP25","C9","R64"]:
    f = b.FindFootprintByReference(ref)
    if not f: print(ref,"missing"); continue
    print(ref, f.GetFPID().GetLibItemName().wx_str() if hasattr(f.GetFPID().GetLibItemName(),'wx_str') else str(f.GetFPID().GetLibItemName()), xy(f.GetPosition()), "back" if f.IsFlipped() else "front", f.GetOrientationDegrees())
    for p in f.Pads():
        if ref in("J4","U14","U3") and p.GetNetname() not in ("GND","+5V") : continue
        ls = p.GetLayerSet()
        paste = ls.Contains(pcbnew.F_Paste) or ls.Contains(pcbnew.B_Paste)
        cu = ls.Contains(pcbnew.F_Cu) or ls.Contains(pcbnew.B_Cu)
        print("   pad", repr(p.GetNumber()), p.GetNetname(), xy(p.GetPosition()), "%.2fx%.2f"%(mm(p.GetSize().x),mm(p.GetSize().y)), "cu" if cu else "", "paste" if paste else "", "vias in pad", len(inpad(p)) if cu else "-", "within 1.5mm", len(near_vias(p,p.GetNetname(),1.5)))
holes=[(f.GetReference(),p.GetNumber(),mm(p.GetDrillSize().x),p.GetAttribute()) for f in b.GetFootprints() for p in f.Pads() if p.GetDrillSize().x>0]
print("drilled pads:", holes[:30], len(holes))
# silk text
ts=[]
for f in b.GetFootprints():
    for t in [f.Reference(), f.Value()]+[g for g in f.GraphicalItems() if g.GetClass() in("PCB_TEXT",)]:
        if t.IsVisible() and t.GetLayer() in (pcbnew.F_SilkS,pcbnew.B_SilkS):
            ts.append((t.GetText(), mm(t.GetTextHeight()), mm(t.GetTextThickness()), b.GetLayerName(t.GetLayer())))
for d in b.GetDrawings():
    if d.GetClass()=="PCB_TEXT" and d.GetLayer() in (pcbnew.F_SilkS,pcbnew.B_SilkS):
        ts.append((d.GetText(), mm(d.GetTextHeight()), mm(d.GetTextThickness()), b.GetLayerName(d.GetLayer())))
print("silk text:", ts)
