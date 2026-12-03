"""endmerge.py <full cu> <bench start> <bench routed> <yc> <out>: the bench's new copper back onto the board"""
import json, sys
full = json.load(open(sys.argv[1])); b0 = json.load(open(sys.argv[2])); b1 = json.load(open(sys.argv[3])); yc = float(sys.argv[4])
key = lambda t: json.dumps(t); old = {key(t) for t in b0["tracks"]} | {key(v) for v in b0["vias"]}; n = 0
for t in b1["tracks"]:
    if key(t) not in old: full["tracks"].append([t[0], t[1], [t[2][0], round(t[2][1] + yc, 4)], [t[3][0], round(t[3][1] + yc, 4)], t[4]]); n += 1
for v in b1["vias"]:
    if key(v) not in old: full["vias"].append([v[0], [v[1][0], round(v[1][1] + yc, 4)]] + v[2:]); n += 1
json.dump(full, open(sys.argv[5], "w")); print(n, "items merged")
