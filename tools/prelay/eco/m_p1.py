import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
for ref in sys.argv[2:]:
    f=b.FindFootprintByReference(ref); c=f.GetPosition()
    o=[]
    for p in f.Pads():
        if p.GetNumber() in ("1","2","3","4","5","8") :
            d=p.GetPosition()-c; o.append("%s[%s](%+.2f,%+.2f)"%(p.GetNumber(),p.GetNetname(),mm(d.x),-mm(d.y)))
    print(ref,"B" if f.IsFlipped() else "F","at (%.2f,%.2f)"%(mm(c.x)-100,100-mm(c.y))," ".join(o))
