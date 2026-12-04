import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); F = pcbnew.FromMM
x = float(sys.argv[2]); ys = [float(v) for v in sys.argv[3:]]
for z in b.Zones():
    for lay in z.GetLayerSet().Seq():
        ps = z.GetFilledPolysList(lay)
        print(z.GetNetname(), b.GetLayerName(lay), "".join("#" if ps.Contains(pcbnew.VECTOR2I(F(x + 100), F(100 - y))) else "." for y in ys))
