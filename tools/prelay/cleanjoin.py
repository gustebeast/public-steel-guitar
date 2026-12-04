"""cleanjoin.py <cu in> <cu out> NET [w]: join NET's pieces only by paths that cross nothing (any length)."""
import json, sys, numpy as np
import maze2 as M, maze3 as Z
M.PEN = M.PEN_M = 5000.0; M.PEN_V = 50000.0
net = sys.argv[3]; w = float(sys.argv[4]) if len(sys.argv) > 4 else 0.15
d = json.load(open(sys.argv[1])); b = M.Board(d); n = 0
while True:
    comps = Z.components(b, net); comps.sort(key=lambda ms: sum(int(m.sum()) for m in ms))
    if len(comps) <= 1: break
    done = False
    for src in comps[:-1]:
        dst = [np.zeros_like(src[0]) for _ in M.LAYERS]
        for c in comps:
            if c is not src:
                for k in range(len(M.LAYERS)): dst[k] |= c[k]
        r = b.route({"net": net, "src": src, "dst": dst, "w": w})
        if r is None: continue
        tracks, vias, cost = r
        ct, cv, segs = b.conflicts(net, tracks, vias)
        if ct or cv: continue
        t0, t1 = tracks[0], tracks[-1]
        s0 = Z.snap(b, net, t0[1], t0[3][0]); s1 = Z.snap(b, net, t1[1], t1[3][-1])
        if s0 and s0 != t0[3][0]: t0[3].insert(0, s0)
        if s1 and s1 != t1[3][-1]: t1[3].append(s1)
        Z.lay(b, net, tracks, vias); n += 1; done = True; break
    if not done: break
print(net, n, "clean join(s),", len(Z.components(b, net)), "piece(s)")
d["tracks"] = [t[:5] for t in b.tracks]; d["vias"] = [v[:3] for v in b.vias]
json.dump(d, open(sys.argv[2], "w"))
