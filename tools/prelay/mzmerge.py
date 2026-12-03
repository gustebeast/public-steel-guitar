"""mzmerge.py <cu.json> <pre.json> <out.json>: the copper dump with a pre-lay applied"""
import json, sys
d=json.load(open(sys.argv[1])); pre=json.load(open(sys.argv[2]))
near=lambda p,q: abs(p[0]-q[0])<0.002 and abs(p[1]-q[1])<0.002
d['tracks']=[t for t in d['tracks'] if not any(t[0]==n and t[1]==L and near(t[2],a) and near(t[3],e) for n,L,a,e in pre.get('remove_tracks',[]))]
d['vias']=[v for v in d['vias'] if not any(v[0]==n and near(v[1],p) for n,p in pre.get('remove_vias',[]))]
for n,L,w,pts in pre['tracks']:
    for a,e in zip(pts,pts[1:]): d['tracks'].append([n,L,a,e,w])
for n,x,y in pre['vias']: d['vias'].append([n,[x,y],float(__import__('os').environ.get('MAZE_VIA','0.6'))])
json.dump(d,open(sys.argv[3],'w'))
