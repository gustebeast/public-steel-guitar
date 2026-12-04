"""localeco.py <cu in> <cu out> NET w R: join NET's smallest piece; nets in its way lose their copper within R mm of the
crossing only, and are re-joined afterwards. Writes out only if everything closes."""
import json, math, os, re, subprocess, sys, numpy as np
import maze2 as M, maze3 as Z
src_f, out_f, net = sys.argv[1:4]; w = float(sys.argv[4]); R = float(sys.argv[5])
def run(*a, **e):
    r = subprocess.run([sys.executable, *a], env=dict(os.environ, **e), capture_output=True, text=True)
    return r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "ERR " + r.stderr[-300:]
d = json.load(open(src_f)); b = M.Board(d)
comps = Z.components(b, net); comps.sort(key=lambda ms: sum(int(m.sum()) for m in ms))
n0 = len(comps); src = comps[0]; dst = [np.zeros_like(src[0]) for _ in M.LAYERS]
for c in comps[1:]:
    for k in range(len(M.LAYERS)): dst[k] |= c[k]
r = b.route({"net": net, "src": src, "dst": dst, "w": w})
ct, cv, segs = b.conflicts(net, r[0], r[1])
pts = [(b.tracks[i][0], b.tracks[i][2]) for i in ct] + [(b.tracks[i][0], b.tracks[i][3]) for i in ct] + [(b.vias[i][0], b.vias[i][1]) for i in cv]
hits = sorted({p[0] for p in pts})
if any(M.locked(h) for h in hits): sys.exit("locked in the way %s" % hits)
near = lambda n, q: any(n == hn and math.hypot(q[0] - hp[0], q[1] - hp[1]) <= R for hn, hp in pts)
d["tracks"] = [t for t in d["tracks"] if not (t[0] in hits and (near(t[0], t[2]) or near(t[0], t[3])))]
d["vias"] = [v for v in d["vias"] if not (v[0] in hits and near(v[0], v[1]))]
json.dump(d, open("le_a.json", "w"))
print(run("cleanjoin.py", "le_a.json", "le_b.json", net, str(w)))
l2 = run("maze3.py", "le_b.json", "le_o.json", "^(%s)$" % "|".join(re.escape(h) for h in hits), "6", MAZE_TRY="8",
         MAZE_SKIP="^(GND|\+3V3A)$", MAZE_LOCK=os.environ.get("MAZE_LOCK", "") + "," + net)
run("mzmerge.py", "le_b.json", "le_o.json", "le_c.json")
b2 = M.Board(json.load(open("le_c.json")))
ok = " 0 left open" in l2 and len(Z.components(b2, net)) < n0
print("moved", hits, "|", l2, "|", "ok" if ok else "FAILED")
if ok: json.dump(json.load(open("le_c.json")), open(out_f, "w"))
