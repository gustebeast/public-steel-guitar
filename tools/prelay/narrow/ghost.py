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
            a, b = [t[2][0], t[2][1] + dy], [t[3][0], t[3][1] + dy]
            if min(abs(a[1]), abs(b[1])) >= 14.5 and a[1] * b[1] > 0: continue
            for p, q in ((a, b), (b, a)):          # clip a long run to the window
                if abs(p[1]) > 14.5:
                    yl = 14.5 if p[1] > 0 else -14.5; f = (yl - q[1]) / (p[1] - q[1]); p[0] = q[0] + (p[0] - q[0]) * f; p[1] = yl
            d["tracks"].append(["GHOST_" + t[0], t[1], [round(a[0], 4), round(a[1], 4)], [round(b[0], 4), round(b[1], 4)], t[4]])
        for v in V:
            if abs(v[1][1] + dy) < 14.5: d["vias"].append(["GHOST_" + v[0], [v[1][0], round(v[1][1] + dy, 4)]] + v[2:])
json.dump(d, open(sys.argv[3], "w")); print(sum(1 for t in d["tracks"] if t[0].startswith("GHOST_")), "ghost tracks")
