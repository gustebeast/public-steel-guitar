"""ghost.py <bench start> <bench routed> <out> add|drop: the routed cell plus what its two neighbours' copies will
lay inside it (the cell's own new copper shifted by +-one pitch, as nets GHOST_*), so that what is routed next
tiles; drop removes them."""
import json, sys
b0 = json.load(open(sys.argv[1])); d = json.load(open(sys.argv[2])); PITCH = 9.3635 * 2
d["tracks"] = [t for t in d["tracks"] if not t[0].startswith("GHOST_")]; d["vias"] = [v for v in d["vias"] if not v[0].startswith("GHOST_")]
if sys.argv[4] == "add":
    key = lambda t: json.dumps(t); old = {key(t) for t in b0["tracks"]} | {key(v) for v in b0["vias"]}
    T = [t for t in d["tracks"] if key(t) not in old and t[0] != "FENCE"]; V = [v for v in d["vias"] if key(v) not in old]
    for dy in (-PITCH, PITCH):
        for t in T:
            if max(abs(t[2][1] + dy), abs(t[3][1] + dy)) < 15 and min(abs(t[2][1] + dy), abs(t[3][1] + dy)) < 10.5:
                d["tracks"].append(["GHOST_" + t[0], t[1], [t[2][0], round(t[2][1] + dy, 4)], [t[3][0], round(t[3][1] + dy, 4)], t[4]])
        for v in V:
            if abs(v[1][1] + dy) < 10.5: d["vias"].append(["GHOST_" + v[0], [v[1][0], round(v[1][1] + dy, 4)]] + v[2:])
json.dump(d, open(sys.argv[3], "w")); print(sum(1 for t in d["tracks"] if t[0].startswith("GHOST_")), "ghost tracks")
