"""mzcomp.py <cu.json> NET...: pads per connected piece"""
import json, sys
import maze2 as M, maze3 as Z
d=json.load(open(sys.argv[1])); b=M.Board(d)
for net in sys.argv[2:]:
    comps=Z.components(b,net); out=[]
    for ms in comps:
        ps=[]
        for ref,num,n,p,w,h,l in b.pads:
            if n!=net: continue
            i,j=M.ij(*p)
            ks=range(len(M.LAYERS)) if l=="*" else [M.LAYERS.index(l)]
            if any(ms[k][j,i] for k in ks): ps.append("%s.%s(%.1f,%.1f)"%(ref,num,p[0],p[1]))
        out.append(ps)
    out.sort(key=len)
    print(net,len(out)); [print("  ",len(o),' '.join(o[:6])) for o in out]
