"""thin.py <cu in> <cu out>: a track wider than 0.15 that still stands under 0.127 from another net's pad after
clrfix is thinned to 0.15 over that one segment (its ends keep their place)"""
import json, sys, math
d = json.load(open(sys.argv[1])); n = 0
def gap(t, p):
    (x1, y1), (x2, y2) = t[2], t[3]; best = 9
    for i in range(41):
        x, y = x1 + (x2 - x1) * i / 40, y1 + (y2 - y1) * i / 40
        dx = max(abs(x - p[3][0]) - p[4] / 2, 0); dy = max(abs(y - p[3][1]) - p[5] / 2, 0); best = min(best, math.hypot(dx, dy))
    return best - t[4] / 2
for t in d["tracks"]:
    if t[4] <= 0.15: continue
    for p in d["pads"]:
        if p[2] != t[0] and p[1] and p[6] in (t[1], "*") and abs(p[3][0] - t[2][0]) < 4 and abs(p[3][1] - t[2][1]) < 4 and gap(t, p) < 0.127:
            t[4] = 0.15; n += 1; break
# two vias of one net standing in each other's hole (a router's plane via beside a hand-laid one): the later one
# goes, and the track ends on it move to the one that stays
keep, drop = [], 0
for v in d["vias"]:
    k = next((u for u in keep if u[0] == v[0] and math.hypot(u[1][0] - v[1][0], u[1][1] - v[1][1]) < 0.46), None)
    if k is None: keep.append(v); continue
    drop += 1
    for t in d["tracks"]:
        for e in (2, 3):
            if t[0] == v[0] and math.hypot(t[e][0] - v[1][0], t[e][1] - v[1][1]) < 0.01: t[e] = list(k[1])
d["vias"] = keep
json.dump(d, open(sys.argv[2], "w")); print(n, "segment(s) thinned,", drop, "doubled via(s) dropped")
