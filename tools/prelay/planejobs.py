"""planejobs.py <cu.json> <jobs.json> NET [ref regex]: one plane-via job for every piece of NET that has no via
(with a regex: only the pieces that hold a pad of a matching part)"""
import json, sys, re
RR = re.compile(sys.argv[4]) if len(sys.argv) > 4 else None
import os
import maze2 as M, maze3 as Z
YMAX = float(os.environ.get('PLANE_YMAX', '0'))
d = json.load(open(sys.argv[1])); net = sys.argv[3]; b = M.Board(d)
comps = Z.components(b, net); jobs = []
vias = [v for v in d["vias"] if v[0] == net]
for ms in comps:
    def inside(x, y, k=None):
        i, j = M.ij(x, y)
        return any(ms[kk][j, i] for kk in (range(len(M.LAYERS)) if k is None else [k]))
    if any(inside(*v[1]) for v in vias):
        continue
    pads = [p for p in d["pads"] if p[2] == net and p[6] in M.LAYERS and inside(p[3][0], p[3][1], M.LAYERS.index(p[6]))]
    pads = [q for q in pads if abs(q[3][1]) <= YMAX] if YMAX else pads
    if pads and (RR is None or any(RR.match(q[0]) for q in pads)):
        p = pads[0]; jobs.append({"net": net, "a": [p[3][0], p[3][1], p[6]], "b": "plane", "w": 0.2})
        print("no via:", " ".join("%s.%s" % (q[0], q[1]) for q in pads))
json.dump(jobs, open(sys.argv[2], "w")); print(len(comps), "pieces,", len(jobs), "job(s)")
