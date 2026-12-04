import sys, pcbnew, math
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; MM=pcbnew.FromMM
conn = b.GetConnectivity()
zs=[z for z in b.Zones() if z.GetNetname()=="GND"]
def pour(pad, layer):
    c=pad.GetPosition(); sx,sy=pad.GetSize().x//2+MM(0.08), pad.GetSize().y//2+MM(0.08)
    if pad.GetOrientationDegrees()%180: sx,sy=sy,sx
    n=0;tot=0
    for i in range(40):
        for (dx,dy) in ((-sx+2*sx*i/39,-sy),(-sx+2*sx*i/39,sy),(-sx,-sy+2*sy*i/39),(sx,-sy+2*sy*i/39)):
            tot+=1
            p=pcbnew.VECTOR2I(int(c.x+dx),int(c.y+dy))
            if any(z.IsOnLayer(layer) and z.HitTestFilledArea(layer,p) for z in zs): n+=1
    return n/tot
for ref,nums in (("Q1",["2"]),("J4",["3","5","7","10","13","15","17","20"]),("U4",["2"]),("C9",["2"]),("D1",["3"])):
    f=b.FindFootprintByReference(ref); L=pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu
    for p in f.Pads():
        if p.GetNumber() in nums and p.GetNetname()=="GND":
            trk=[t for t in conn.GetConnectedTracks(p)]
            print(ref,p.GetNumber(),"pour round %.0f%% of perimeter"%(100*pour(p,L)),"tracks/vias on pad:",[(t.GetClass()[4:8], round(mm(t.GetWidth()),2)) for t in trk][:6])
