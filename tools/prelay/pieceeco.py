"""pieceeco.py <cu in> <cu out> NET[=w] ...: for each open piece of NET: find what its join must cross, take those nets up
whole, lay the join, re-lay the nets taken up. All or nothing per piece."""
import json, os, re, subprocess, sys, numpy as np
import maze2 as M, maze3 as Z
LOCKED = set(os.environ.get("MAZE_LOCK", "").split(","))
POWER = {"MID": 0.2, "+3V3D": 0.2, "V_LED": 0.45, "LED_ROW": 0.4, "+5V": 0.4, "+5V_A": 0.3}
LATERAL = bool(os.environ.get("PE_LATERAL"))   # keep the join even when a net taken up for it does not go back whole (the caller chases that one next)   # the widths the power gate passes on inner foil
def run(*a, **e):
    r = subprocess.run([sys.executable, *a], env=dict(os.environ, **e), capture_output=True, text=True)
    return r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "ERR " + r.stderr[-300:]
def ncomp(path, net):
    b = M.Board(json.load(open(path))); return len(Z.components(b, net))
cur = sys.argv[1]
for arg in sys.argv[3:]:
    net, w = (arg.split("=") + ["0.15"])[:2]
    tried = set()
    while True:
        d = json.load(open(cur)); b = M.Board(d)
        comps = Z.components(b, net); comps.sort(key=lambda ms: sum(int(m.sum()) for m in ms))
        if len(comps) <= 1: break
        done = False
        for src in comps[:-1]:
            k0 = next(k for k in range(len(M.LAYERS)) if src[k].any()); j, i = np.argwhere(src[k0])[0]
            key = (k0, int(j), int(i))
            if key in tried: continue
            tried.add(key)
            dst = [np.zeros_like(src[0]) for _ in range(len(M.LAYERS))]
            for c in comps:
                if c is not src:
                    for k in range(len(M.LAYERS)): dst[k] |= c[k]
            r = b.route({"net": net, "src": src, "dst": dst, "w": float(w)})
            if r is None: print(net, key, "no path"); continue
            ct, cv, segs = b.conflicts(net, r[0], r[1])
            hits = sorted({b.tracks[q][0] for q in ct} | {b.vias[q][0] for q in cv})
            if any(h in LOCKED or M.locked(h) for h in hits): print(net, key, "locked in the way", hits); continue
            d2 = json.loads(json.dumps(d))
            d2["tracks"] = [t for t in d2["tracks"] if t[0] not in hits]; d2["vias"] = [v for v in d2["vias"] if v[0] not in hits]
            json.dump(d2, open("pe_a.json", "w"))
            n0 = len(comps)
            l1 = run("mzpow.py", "pe_a.json", "pe_o1.json", "0", "%s=%s" % (net, w), MAZE_TRY="1", MAZE_ONE="1")
            run("mzmerge.py", "pe_a.json", "pe_o1.json", "pe_b.json")
            if ncomp("pe_b.json", net) >= n0: print(net, key, "join did not lay clean", hits); continue
            sig = [h for h in hits if h not in POWER]; pw = [h for h in hits if h in POWER]
            ok = True
            if sig:
                l2 = run("maze3.py", "pe_b.json", "pe_o2.json", "^(%s)$" % "|".join(re.escape(h) for h in sig), os.environ.get("PE_RIPS", "4"), MAZE_TRY="8")
                ok = " 0 left open" in l2
                run("mzmerge.py", "pe_b.json", "pe_o2.json", "pe_c.json")
            else:
                json.dump(json.load(open("pe_b.json")), open("pe_c.json", "w"))
            if (ok or LATERAL) and pw:
                l3 = run("mzpow.py", "pe_c.json", "pe_o3.json", os.environ.get("PE_RIPS", "4"), *["%s=%s" % (h, POWER[h]) for h in pw])
                ok = ok and " 0 left open" in l3
                run("mzmerge.py", "pe_c.json", "pe_o3.json", "pe_c.json")
            if not ok:
                print(net, key, "re-lay failed for", hits, "(kept)" if LATERAL else "")
                if not LATERAL: continue
            cur = "pe_ok_%s_%d.json" % (re.sub(r"\W", "", net), len(tried))
            json.dump(json.load(open("pe_c.json")), open(cur, "w"))
            print(net, key, "ok, moved", hits, "->", ncomp(cur, net), "piece(s)"); done = True; break
        if not done: break
json.dump(json.load(open(cur)), open(sys.argv[2], "w"))
