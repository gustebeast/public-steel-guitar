"""comp.py <cu> NET...: connected copper pieces of a net with their extent and pads"""
import json, sys, math
d = json.load(open(sys.argv[1])); C = 2.37
def dps(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]; L = vx * vx + vy * vy
    t = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / L))
    return math.hypot(p[0] - a[0] - t * vx, p[1] - a[1] - t * vy)
for net in sys.argv[2:]:
    pads = [p for p in d["pads"] if p[2] == net]; tr = [t for t in d["tracks"] if t[0] == net]; vs = [v for v in d["vias"] if v[0] == net]
    pts = [(p[3], p[6], max(p[4], p[5]) / 2 + 0.05) for p in pads] + [(v[1], "*", 0.31) for v in vs]
    n = len(pts) + len(tr); par = list(range(n))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    lay = lambda a, b: a == b or a[0] == "*" or b[0] == "*"
    for i, (p, l, r) in enumerate(pts):
        for j, (q, m, s) in enumerate(pts[:i]):
            if lay(l, m) and math.hypot(p[0] - q[0], p[1] - q[1]) <= max(r, s): par[f(i)] = f(j)
        for j, t in enumerate(tr):
            if lay(l, t[1]) and dps(p, t[2], t[3]) <= r + t[4] / 2 - 0.05: par[f(i)] = f(len(pts) + j)
    for i, t in enumerate(tr):
        for j, u in enumerate(tr[:i]):
            if t[1] == u[1] and min(dps(t[2], u[2], u[3]), dps(t[3], u[2], u[3]), dps(u[2], t[2], t[3]), dps(u[3], t[2], t[3])) <= max(t[4], u[4]) / 2: par[f(len(pts) + i)] = f(len(pts) + j)
    g = {}
    for i in range(n):
        e = g.setdefault(f(i), {"pads": [], "x": [], "y": [], "lay": set()})
        if i < len(pads): e["pads"].append(pads[i][0] + "." + pads[i][1])
        if i < len(pts): e["x"].append(pts[i][0][0]); e["y"].append(pts[i][0][1])
        else:
            t = tr[i - len(pts)]; e["x"] += [t[2][0], t[3][0]]; e["y"] += [t[2][1], t[3][1]]; e["lay"].add(t[1][:3])
    print(net)
    for e in g.values(): print("   s %.2f..%.2f y %.2f..%.2f %s %s" % (min(e["x"]) + C, max(e["x"]) + C, min(e["y"]), max(e["y"]), ",".join(sorted(e["lay"])), " ".join(e["pads"])[:150]))
