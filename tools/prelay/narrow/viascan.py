"""viascan.py <cu.json>: vias within 0.127 of another net's track or via (through vias, every signal layer)"""
import json,math,sys
d=json.load(open(sys.argv[1])); n=0
def dseg(P,A,B):
    ax,ay=A;bx,by=B;px,py=P;dx,dy=bx-ax,by-ay;L=dx*dx+dy*dy
    t=0 if L==0 else max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L)); return math.hypot(px-ax-t*dx,py-ay-t*dy)
for i,v in enumerate(d['vias']):
    for t in d['tracks']:
        if t[0]!=v[0] and abs(t[2][0]-v[1][0])<12 and t[1] not in('In1.Cu','In6.Cu') and dseg(v[1],t[2],t[3])-v[2]/2-t[4]/2<0.125: n+=1; print(v,t)
    for u in d['vias'][i+1:]:
        if u[0]!=v[0] and math.hypot(u[1][0]-v[1][0],u[1][1]-v[1][1])-u[2]/2-v[2]/2<0.125: n+=1; print('vv',u,v)
for v in d['vias']:
    for p in d['pads']:
        if p[2]!=v[0] and p[2]!='' and abs(p[3][0]-v[1][0])<4 and abs(p[3][1]-v[1][1])<4:
            dx=max(abs(v[1][0]-p[3][0])-p[4]/2,0); dy=max(abs(v[1][1]-p[3][1])-p[5]/2,0)
            if math.hypot(dx,dy)-v[2]/2<0.125: n+=1; print('vp',v,p[0],p[1],p[2],p[6])
print(n,'via problem(s)')
