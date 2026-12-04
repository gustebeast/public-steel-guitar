import sys, pcbnew, math
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
zn={z.GetNetname() for z in b.Zones()}
one=0; two=0; n=0
for f in b.GetFootprints():
    name=str(f.GetFPID().GetLibItemName())
    if ('0402' in name or '0603' in name) and len(list(f.Pads()))==2:
        n+=1
        k=sum(1 for p in f.Pads() if p.GetNetname()=='GND')
        one+= k==1; two+= k==2
print("small two-pad parts",n,"one GND land",one,"both",two)
# vref cap distance for converters, tp nearest
def d(a,b_): return math.hypot(mm(a.x-b_.x),mm(a.y-b_.y))
pads=[(f.GetReference(),p) for f in b.GetFootprints() for p in f.Pads()]
for u in ("U14","U15","U16","U17","U18"):
    f=b.FindFootprintByReference(u)
    for p in f.Pads():
        if p.GetNetname().endswith(("_VREF","_AREG","_DREG")):
            best=min(((d(p.GetPosition(),q.GetPosition()),r) for r,q in pads if q.GetNetname()==p.GetNetname() and r!=u), default=None)
            print(u,p.GetNumber(),p.GetNetname(),"cap pad at %.2f mm (%s)"%best)
for t in ("TP21","TP22","TP23","TP24","TP25"):
    f=b.FindFootprintByReference(t); p=list(f.Pads())[0]
    best=min((d(p.GetPosition(),q.GetPosition()),r+"."+q.GetNumber()) for r,q in pads if r!=t and q.IsOnLayer(pcbnew.F_Cu) and q.GetNumber())
    print(t,p.GetNetname(),"nearest other pad centre %.2f mm %s"%best)
