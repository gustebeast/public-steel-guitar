"""lanes.py <cu> [ylo yhi]: x positions where a straight 0.15 track along Y clears everything, per inner layer"""
import json,sys,math
d=json.load(open(sys.argv[1])); C=2.37; ylo,yhi=(float(sys.argv[2]),float(sys.argv[3])) if len(sys.argv)>3 else (-9.4,9.4)
CL=0.2; W=0.15
def free(lay,x):
    for v in d['vias']:
        if ylo-0.5<v[1][1]<yhi+0.5 and abs(v[1][0]-x)<0.3+CL+W/2: return False
    for p in d['pads']:
        if p[6] in('*',lay) and ylo-1<p[3][1]<yhi+1 and abs(p[3][0]-x)<p[4]/2+CL+W/2: return False
    for t in d['tracks']:
        if t[1]==lay and max(t[2][1],t[3][1])>ylo and min(t[2][1],t[3][1])<yhi and min(t[2][0],t[3][0])-t[4]/2-CL-W/2<x<max(t[2][0],t[3][0])+t[4]/2+CL+W/2: return False
    return True
for lay in ('In2.Cu','In3.Cu','In4.Cu','In5.Cu'):
    xs=[i*0.05-8.13+0.35 for i in range(int((16.26-0.7)/0.05)+1)]; ok=[free(lay,x) for x in xs]; out=[]; i=0
    while i<len(xs):
        if ok[i]:
            j=i
            while j+1<len(xs) and ok[j+1]: j+=1
            out.append('%.2f..%.2f'%(xs[i]+C,xs[j]+C)); i=j+1
        else: i+=1
    print(lay,' '.join(out))
