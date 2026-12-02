"""carry.py <old base cu> <new base cu> <pre.json> <out pre> REF...: drop from the pre-lay the copper the moved parts invalidate"""
import json,math,sys
b0=json.load(open(sys.argv[1])); b1=json.load(open(sys.argv[2])); p=json.load(open(sys.argv[3])); M=set(sys.argv[5:])
LONG={'GND','+3V3A','+5V','V_LED','+3V3D','+5V_A','MID','LED_ROW'}
def dseg(P,A,B):
    ax,ay=A;bx,by=B;px,py=P;dx,dy=bx-ax,by-ay;L=dx*dx+dy*dy
    t=0 if L==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L)); return math.hypot(px-ax-t*dx,py-ay-t*dy)
kt=json.dumps
old={kt(t) for t in b0['tracks']}; oldv={kt(v) for v in b0['vias']}; oldp={kt(q) for q in b0['pads']}
mp=[q for q in b1['pads'] if kt(q) not in oldp]
print('moved pads on',sorted({q[0] for q in mp}))
rip={q[2] for q in mp}-LONG
obs=[(q[2],q[6],q[3],max(q[4],q[5])/2) for q in mp]
for t in b1['tracks']:
    if kt(t) not in old:
        for k in range(9):
            f=k/8; obs.append((t[0],t[1],[t[2][0]+(t[3][0]-t[2][0])*f,t[2][1]+(t[3][1]-t[2][1])*f],t[4]/2))
for v in b1['vias']:
    if kt(v) not in oldv: obs.append((v[0],None,v[1],v[2]/2))
hit=set()
for n,l,w,pts in p['tracks']:
    for o in obs:
        if o[0]==n or (o[1] and o[1]!=l): continue
        if any(dseg(o[2],A,B)<o[3]+w/2+0.2 for A,B in zip(pts,pts[1:])): hit.add(n)
for n,x,y in p['vias']:
    if any(o[0]!=n and math.hypot(o[2][0]-x,o[2][1]-y)<o[3]+0.5 for o in obs): hit.add(n)
R=rip|(hit-LONG); loc=(LONG&({q[2] for q in mp}|hit))-{'GND'}
nearM=lambda pt,r=4: any(math.hypot(pt[0]-q[3][0],pt[1]-q[3][1])<r for q in mp)
nt=[t for t in p['tracks'] if t[0] not in R and not (t[0] in loc and any(nearM(q,1.5 if t[0]=='+3V3A' else 4) for q in t[3]))]
nv=[v for v in p['vias'] if v[0] not in R and not (v[0] in loc and nearM(v[1:],1.5 if v[0]=='+3V3A' else 4))]
print('ripped whole',sorted(R),'local',sorted(loc),'hit',sorted(hit),len(p['tracks'])-len(nt),'tracks',len(p['vias'])-len(nv),'vias')
p['tracks']=nt; p['vias']=nv; json.dump(p,open(sys.argv[4],'w'))
