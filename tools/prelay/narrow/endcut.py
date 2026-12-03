"""endcut.py <full cu> <ylo> <yhi> <out>: a board end as a bench: pads and copper in the window (tracks clipped,
only axis-parallel-in-Y or wholly inside), re-centred on the window's middle. Prints the centre."""
import json, sys
d = json.load(open(sys.argv[1])); lo, hi = float(sys.argv[2]), float(sys.argv[3]); yc = float(sys.argv[5]) if len(sys.argv) > 5 else round((lo + hi) / 2, 4)
ins = lambda y: lo <= y <= hi
T = []; extra = []
for t in d["tracks"]:
    (x0, y0), (x1, y1) = t[2], t[3]
    cut = False
    if ins(y0) and ins(y1): pass
    elif max(y0, y1) > lo and min(y0, y1) < hi:      # crosses the window's edge: clipped there
        vert = abs(x0 - x1) < 1e-6
        def clip(xa, ya, xb, yb):
            yl = min(hi, max(lo, ya))
            return (xa if ya == yb else xa + (xb - xa) * (yl - ya) / (yb - ya)), yl
        (x0, y0), (x1, y1) = clip(x0, y0, x1, y1), clip(x1, y1, x0, y0)
        cut = vert
    else: continue
    if cut: extra.append(["LANE", str(len(extra) + 1), t[0], [x0, round((y1 if y1 == hi else y0) - yc, 4)], 0.15, 0.15, t[1]])
    T.append([t[0], t[1], [x0, round(y0 - yc, 4)], [x1, round(y1 - yc, 4)], t[4]])
out = {"pads": [[p[0], p[1], p[2], [p[3][0], round(p[3][1] - yc, 4)]] + p[4:] for p in d["pads"] if ins(p[3][1])], "tracks": T + [["EDGE", l, [-9, round(e - yc, 4)], [9, round(e - yc, 4)], 0.1] for l in ("F.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu", "B.Cu") for e in (-56.75, 56.75) if ins(e)],
       "vias": [[v[0], [v[1][0], round(v[1][1] - yc, 4)]] + v[2:] for v in d["vias"] if ins(v[1][1])]}
out["pads"] += extra
json.dump(out, open(sys.argv[4], "w")); print("%d pads, %d tracks, %d vias; centre %.4f" % (len(out["pads"]), len(T), len(out["vias"]), yc))
