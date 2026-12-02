"""mzdiff.py <base cu.json> <final cu.json> <out pre.json>: the pre-lay that turns base into final"""
import json, sys
a=json.load(open(sys.argv[1])); b=json.load(open(sys.argv[2]))
kt=lambda t:(t[0],t[1],round(t[2][0],3),round(t[2][1],3),round(t[3][0],3),round(t[3][1],3))
kv=lambda v:(v[0],round(v[1][0],3),round(v[1][1],3))
at={kt(t) for t in a['tracks']}; bt={kt(t) for t in b['tracks']}
av={kv(v) for v in a['vias']}; bv={kv(v) for v in b['vias']}
out={"tracks":[[t[0],t[1],t[4],[t[2],t[3]]] for t in b['tracks'] if kt(t) not in at],
     "vias":[[v[0],v[1][0],v[1][1]] for v in b['vias'] if kv(v) not in av],
     "remove_tracks":[[t[0],t[1],t[2],t[3]] for t in a['tracks'] if kt(t) not in bt],
     "remove_vias":[[v[0],v[1]] for v in a['vias'] if kv(v) not in bv]}
json.dump(out,open(sys.argv[3],'w')); print({k:len(v) for k,v in out.items()})
