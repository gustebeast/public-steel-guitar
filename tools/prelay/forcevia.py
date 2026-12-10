"""forcevia.py <cu in> <cu out> NET padx pady viax viay: stub + via for NET at the given site; nets whose copper the
new via / stub touches are taken up whole and re-laid; then NET's pieces are joined. Prints what happened; writes out only on success."""
import json, math, os, re, subprocess, sys
import maze2 as M, maze3 as Z
src, out, net = sys.argv[1:4]; px, py, vx, vy = map(float, sys.argv[4:8])
def run(*a, **e):
    r = subprocess.run([sys.executable, *a], env=dict(os.environ, **e), capture_output=True, text=True)
    return r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "ERR " + r.stderr[-300:]
d = json.load(open(src)); b = M.Board(d)
LAY = os.environ.get("FV_LAYER", "F.Cu")      # the pad's face; pad = via site: a via in the land, no stub
STUB = math.hypot(px - vx, py - vy) > 0.01
tr = [[net, LAY, 0.15, [[px, py], [vx, vy]]]] if STUB else []; vi = [[net, vx, vy]]
ct, cv, segs = b.conflicts(net, tr, vi)
hits = sorted({b.tracks[q][0] for q in ct} | {b.vias[q][0] for q in cv})
# pads in the way are fatal
for ref, num, n, p, w, h, lay in b.pads:
    if n != net and abs(p[0] - vx) < w / 2 + M.VIA_R + 0.127 and abs(p[1] - vy) < h / 2 + M.VIA_R + 0.127:
        sys.exit("pad %s.%s in the way" % (ref, num))
if any(M.locked(h) for h in hits): sys.exit("locked in the way: %s" % hits)
d["tracks"] = [t for t in d["tracks"] if t[0] not in hits] + ([[net, LAY, [px, py], [vx, vy], 0.15]] if STUB else [])
d["vias"] = [v for v in d["vias"] if v[0] not in hits] + [[net, [vx, vy], 2 * M.VIA_R]]
json.dump(d, open("fv_a.json", "w"))
ok = True; l2 = ""
if hits:
    l2 = run("maze3.py", "fv_a.json", "fv_o.json", "^(%s)$" % "|".join(re.escape(h) for h in hits), "12", MAZE_TRY="8",
             MAZE_LOCK=os.environ.get("MAZE_LOCK", "") + "," + net, MAZE_SKIP="^(GND|\+3V3A)$")
    ok = " 0 left open" in l2
    run("mzmerge.py", "fv_a.json", "fv_o.json", "fv_b.json")
else:
    json.dump(d, open("fv_b.json", "w"))
print("moved", hits, "->", "ok" if ok else "FAILED " + l2)
if ok:
    json.dump(json.load(open("fv_b.json")), open(out, "w"))
