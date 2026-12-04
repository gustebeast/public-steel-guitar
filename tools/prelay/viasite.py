"""viasite.py <cu.json> REF.PIN [reach]: via sites beside a pad, fewest soft conflicts first"""
import json, math, sys
d=json.load(open(sys.argv[1])); ref,pin=sys.argv[2].split('.'); R=float(sys.argv[3]) if len(sys.argv)>3 else 1.6
HARD=('GND','LED_ROW','V_LED','+5V','+5V_A')
def seg(p,a,b):
    ax,ay=a;bx,by=b;dx,dy=bx-ax,by-ay;L=dx*dx+dy*dy
    t=0 if L==0 else max(0,min(1,((p[0]-ax)*dx+(p[1]-ay)*dy)/L)); return math.hypot(p[0]-ax-t*dx,p[1]-ay-t*dy)
def padgap(P,p):
    gx=abs(P[0]-p[3][0])-p[4]/2; gy=abs(P[1]-p[3][1])-p[5]/2
    return (math.hypot(max(gx,0),max(gy,0)) if max(gx,gy)>0 else min(0,max(gx,gy)))-0.3
me=[p for p in d['pads'] if p[0]==ref and p[1]==pin][0]; net=me[2]; X,Y=me[3]
c=[]
for i in range(-60,61):
    for j in range(-60,61):
        P=(X+i*0.05,Y+j*0.05)
        if padgap(P,me)<0.0 or padgap(P,me)>R: continue
        if abs(P[0])>10.705-0.63 : continue
        o={}; hard=False
        for t in d['tracks']:
            if t[0]==net: continue
            g=seg(P,t[2],t[3])-t[4]/2-0.3
            if g<0.19:
                o[(t[0],t[1])]=round(g,2); hard|=t[0] in HARD
        for v in d['vias']:
            g=math.hypot(P[0]-v[1][0],P[1]-v[1][1])-0.6
            if g<0.19 and v[0]!=net: hard=True
        for p in d['pads']:
            if p is me: continue
            if padgap(P,p)<0.19 and not (p[2]==net): hard=True
        if not hard: c.append((len(o),round(padgap(P,me),2),(round(P[0],3),round(P[1],3)),o))
import os
if os.environ.get("XMAX"): c=[z for z in c if z[2][0]<float(os.environ["XMAX"])]
c.sort(key=lambda z:(z[0],z[1])); print(len(c)); [print("  ",z) for z in c[:6]]
