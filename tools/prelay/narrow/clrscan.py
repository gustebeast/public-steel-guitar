"""clrscan.py <cu> [min=0.127] [ylo yhi]: copper of different nets closer than min (track-track, track-pad, track-via)"""
import json, sys, math
d = json.load(open(sys.argv[1])); MIN = float(sys.argv[2]) if len(sys.argv) > 2 else 0.127
ylo, yhi = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) > 4 else (-1e9, 1e9)
def pt_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2)) if L2 > 0 else 0.0
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
def ccw(a, b, c): return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])
def seg_seg(a, b, c, e):
    if ccw(a, b, c) * ccw(a, b, e) < 0 and ccw(c, e, a) * ccw(c, e, b) < 0: return 0.0
    return min(pt_seg(a, c, e), pt_seg(b, c, e), pt_seg(c, a, b), pt_seg(e, a, b))
def seg_rect(a, b, c, w, h):
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.02)); m = 9
    for i in range(n + 1):
        x = a[0] + (b[0] - a[0]) * i / n; y = a[1] + (b[1] - a[1]) * i / n
        m = min(m, math.hypot(max(abs(x - c[0]) - w / 2, 0), max(abs(y - c[1]) - h / 2, 0)))
    return m
T = [t for t in d["tracks"] if ylo <= t[2][1] <= yhi and not t[0].startswith(("LANE", "FENCE", "EDGE") + (() if __import__("os").environ.get("WITH_GHOST") else ("GHOST",)))]
G = {}
for i, t in enumerate(T):
    for gx in range(int(min(t[2][0], t[3][0]) - 0.5) , int(max(t[2][0], t[3][0]) + 0.5) + 1):
        for gy in range(int(min(t[2][1], t[3][1]) - 0.5), int(max(t[2][1], t[3][1]) + 0.5) + 1): G.setdefault((gx, gy), []).append(i)
out = set()
for cell in G.values():
    for a in range(len(cell)):
        for b in range(a):
            t, u = T[cell[a]], T[cell[b]]
            if t[0] != u[0] and t[1] == u[1]:
                g = seg_seg(t[2], t[3], u[2], u[3]) - t[4] / 2 - u[4] / 2
                if g < MIN: out.add((round(g, 3), "trk %s / trk %s %s near (%.2f, %.2f)" % (t[0], u[0], t[1], t[2][0], t[2][1])))
for t in T:
    for p in d["pads"]:
        if p[2] != t[0] and p[6] in (t[1], "*") and abs(p[3][0] - (t[2][0] + t[3][0]) / 2) < 3 and abs(p[3][1] - (t[2][1] + t[3][1]) / 2) < 3 and p[0] not in ("BUS", "LANE"):
            g = seg_rect(t[2], t[3], p[3], p[4], p[5]) - t[4] / 2
            if g < MIN: out.add((round(g, 3), "trk %s / pad %s.%s %s" % (t[0], p[0], p[1], t[1])))
    for v in d["vias"]:
        if v[0] != t[0] and abs(v[1][0] - t[2][0]) < 3 and abs(v[1][1] - t[2][1]) < 3:
            g = pt_seg(v[1], t[2], t[3]) - v[2] / 2 - t[4] / 2
            if g < MIN: out.add((round(g, 3), "trk %s %s / via %s (%.2f, %.2f)" % (t[0], t[1], v[0], v[1][0], v[1][1])))
for g, s in sorted(out)[:(9999 if __import__("os").environ.get("ALL") else 25)]: print(g, s)
print(len(out), "gap(s) under", MIN)
