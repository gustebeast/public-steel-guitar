"""clrfix.py <cu in> <cu out> [min=0.127]: the raster router's rare sub-rule gaps (a track 0.10 from a big pad):
move the track's free corner(s) straight away from the pad / via by the shortfall + 0.015. A corner that sits on
a pad or a via of its own net is not moved (reported instead). Run clrscan.py after."""
import json, sys, math
d = json.load(open(sys.argv[1])); MIN = float(sys.argv[3]) if len(sys.argv) > 3 else 0.127
def near_rect(x, y, c, w, h):
    qx = min(max(x, c[0] - w / 2), c[0] + w / 2); qy = min(max(y, c[1] - h / 2), c[1] + h / 2)
    return math.hypot(x - qx, y - qy), (qx, qy)
anchored = lambda net, p, lay: any(v[0] == net and math.hypot(v[1][0] - p[0], v[1][1] - p[1]) < 0.02 for v in d["vias"]) or \
    any(q[2] == net and q[6] in (lay, "*") and abs(q[3][0] - p[0]) <= q[4] / 2 and abs(q[3][1] - p[1]) <= q[5] / 2 for q in d["pads"])
moved = stuck = 0
for t in list(d["tracks"]):
    if t[0].startswith(("LANE", "GHOST", "FENCE", "EDGE")): continue
    obs = [(p[3], p[4], p[5]) for p in d["pads"] if p[0] not in ("BUS", "LANE") and p[2] != t[0] and p[6] in (t[1], "*") and abs(p[3][0] - t[2][0]) < 3 and abs(p[3][1] - t[2][1]) < 3]
    obs += [(v[1], 0.0, 0.0, v[2] / 2) for v in d["vias"] if v[0] != t[0] and abs(v[1][0] - t[2][0]) < 2 and abs(v[1][1] - t[2][1]) < 2]
    for c, w, h, *rr in [o if len(o) == 4 else o for o in obs]:
        r0 = rr[0] if rr else 0.0
        n = max(2, int(math.hypot(t[3][0] - t[2][0], t[3][1] - t[2][1]) / 0.02)); best = (9, None, None)
        for i in range(n + 1):
            x = t[2][0] + (t[3][0] - t[2][0]) * i / n; y = t[2][1] + (t[3][1] - t[2][1]) * i / n
            g, q = near_rect(x, y, c, w, h)
            if g < best[0]: best = (g, (x, y), q)
        g = best[0] - t[4] / 2 - r0
        if g >= MIN or best[0] < 1e-6: continue
        push = MIN + 0.015 - g; ux, uy = (best[1][0] - best[2][0]) / best[0], (best[1][1] - best[2][1]) / best[0]
        ends = [e for e in (t[2], t[3]) if not anchored(t[0], e, t[1])]
        if not ends: stuck += 1; print("  stuck: %s %s at (%.2f, %.2f), gap %.3f" % (t[0], t[1], best[1][0], best[1][1], g)); continue
        for e in ends:
            old = (e[0], e[1]); new = [round(e[0] + ux * push, 4), round(e[1] + uy * push, 4)]
            for u in d["tracks"]:
                if u[0] == t[0] and u[1] == t[1]:
                    for k in (2, 3):
                        if abs(u[k][0] - old[0]) < 1e-4 and abs(u[k][1] - old[1]) < 1e-4: u[k] = list(new)
        moved += 1
json.dump(d, open(sys.argv[2], "w")); print("%d track(s) nudged, %d stuck" % (moved, stuck))
