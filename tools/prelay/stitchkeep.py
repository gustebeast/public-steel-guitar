"""stitchkeep.py <base cu> <pre in> <pre out> PAD...: copy the base board's stitch stub + via of the named pads into the pre-lay"""
import json, math, sys
d = json.load(open(sys.argv[1])); pre = json.load(open(sys.argv[2]))
for name in sys.argv[4:]:
    ref, num = name.split(".")
    pad = next(p for p in d["pads"] if p[0] == ref and p[1] == num)
    net, (x, y), w, h = pad[2], pad[3], pad[4], pad[5]
    inpad = lambda q: abs(q[0] - x) <= w / 2 + 0.05 and abs(q[1] - y) <= h / 2 + 0.05
    seen, front, found = [], [q for q in [[x, y]]], None
    tr = [t for t in d["tracks"] if t[0] == net]
    # walk tracks from the pad until a via of the net
    pts = [(x, y)]; used = set(); got = []
    for _ in range(8):
        for i, t in enumerate(tr):
            if i in used: continue
            for a, e in ((t[2], t[3]), (t[3], t[2])):
                if any(math.hypot(a[0] - p[0], a[1] - p[1]) < 0.03 for p in pts) or (len(pts) == 1 and inpad(a)):
                    used.add(i); got.append(t); pts.append(tuple(e))
    via = next((v for v in d["vias"] if v[0] == net and (inpad(v[1]) or any(math.hypot(v[1][0] - p[0], v[1][1] - p[1]) < 0.03 for p in pts))), None)
    print(name, net, len(got), "seg", via)
    if via:
        for t in got: pre["tracks"].append([t[0], t[1], min(t[4], 0.15), [t[2], t[3]]])
        pre["vias"].append([via[0], via[1][0], via[1][1]])
json.dump(pre, open(sys.argv[3], "w"))
