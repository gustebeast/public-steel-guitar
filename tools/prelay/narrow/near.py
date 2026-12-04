"""near.py <cu> REF.PIN [r]: what lies round a pad (offsets from it)"""
import json,sys,math
d=json.load(open(sys.argv[1])); ref,num=sys.argv[2].split('.'); R=float(sys.argv[3]) if len(sys.argv)>3 else 1.3
p=next(p for p in d['pads'] if p[0]==ref and p[1]==num); x,y=p[3]; print(ref,num,p[2],'s %.2f y %.2f'%(x+2.37,y),p[4],p[5],p[6])
for q in d['pads']:
    if q is not p and abs(q[3][0]-x)<R+q[4]/2 and abs(q[3][1]-y)<R+q[5]/2: print('   pad %-5s %-3s %-10s (%5.2f,%5.2f) %.2fx%.2f %s'%(q[0],q[1],q[2],q[3][0]-x,q[3][1]-y,q[4],q[5],q[6][0]))
for v in d['vias']:
    if math.hypot(v[1][0]-x,v[1][1]-y)<R+0.3: print('   via %-10s (%5.2f,%5.2f)'%(v[0],v[1][0]-x,v[1][1]-y))
n={}
for t in d['tracks']:
    if min(math.hypot(t[2][0]-x,t[2][1]-y),math.hypot(t[3][0]-x,t[3][1]-y))<R: n.setdefault((t[0],t[1]),0); n[(t[0],t[1])]+=1
print('   tracks:',' '.join('%s/%s:%d'%(a,b[:3],c) for (a,b),c in sorted(n.items())))
