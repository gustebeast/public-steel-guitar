"""preapply.py <pre.json> <prelaid.json>: apply a bench pre-lay (mzdiff's output: tracks, vias, remove_tracks,
remove_vias) to the generator's pre-laid copper file in place. Removals match within 0.002 mm, either way
round; a polyline is split where a segment goes. Vias are written at the narrow board's 0.2 / 0.45."""
import json, sys, collections
pre = json.load(open(sys.argv[1])); p = sys.argv[2]; d = json.load(open(p))
near = lambda a, b: abs(a[0] - b[0]) < 0.0021 and abs(a[1] - b[1]) < 0.0021
rm = collections.defaultdict(list)
for n, L, a, e in pre["remove_tracks"]: rm[(n, L)].append([a, e, False])
out = []
for n, L, w, pts in d["tracks"]:
    cand = rm.get((n, L))
    if not cand: out.append([n, L, w, pts]); continue
    run = [pts[0]]
    for a, e in zip(pts, pts[1:]):
        m = [c for c in cand if not c[2] and ((near(c[0], a) and near(c[1], e)) or (near(c[0], e) and near(c[1], a)))]
        if m:
            m[0][2] = True
            if len(run) > 1: out.append([n, L, w, run])
            run = [e]
        else: run.append(e)
    if len(run) > 1: out.append([n, L, w, run])
un = [(k, c[:2]) for k, v in rm.items() for c in v if not c[2]]
assert not un, ("not in the file:", un[:5])
rvs = [[n, q, False] for n, q in pre["remove_vias"]]; nv = []
for v in d["vias"]:
    m = [r for r in rvs if not r[2] and r[0] == v[0] and near(r[1], (v[1], v[2]))]
    if m: m[0][2] = True
    else: nv.append(v)
assert all(r[2] for r in rvs), ("via not in the file:", [r[:2] for r in rvs if not r[2]][:5])
out += [[n, L, w, pts] for n, L, w, pts in pre["tracks"]]; nv += [[n, x, y, 0.2, 0.45] for n, x, y in pre["vias"]]
print("tracks", len(d["tracks"]), "->", len(out), "vias", len(d["vias"]), "->", len(nv))
d["tracks"] = out; d["vias"] = nv
json.dump(d, open(p, "w", newline="\n"), indent=0)
