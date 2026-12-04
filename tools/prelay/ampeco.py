"""ampeco.py <cu in> <cu out>: per amplifier, take up TIA_IN_kA, join MID pin 3 to pin 5, re-lay TIA_IN_kA. All or nothing per amp."""
import json, os, subprocess, sys
cur = sys.argv[1]
env = dict(os.environ, MAZE_CS="0.18", MAZE_LOCK="+5V,+5V_A,GND,+3V3A,MID", MAZE_TRY="6")
def run(*a):
    r = subprocess.run([sys.executable, *a], env=env, capture_output=True, text=True)
    return r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-300:]
for k in range(1, 11):
    d = json.load(open(cur)); P = {(p[0], p[1]): p for p in d["pads"]}
    u = "U%d" % (20 + k); net = "TIA_IN_%dA" % k
    assert P[(u, "2")][2] == net, (u, P[(u, "2")][2])
    d["tracks"] = [t for t in d["tracks"] if t[0] != net]; d["vias"] = [v for v in d["vias"] if v[0] != net]
    json.dump(d, open("ae_a.json", "w"))
    a, b = P[(u, "3")][3], P[(u, "5")][3]
    json.dump([{"net": "MID", "a": [a[0], a[1], "F.Cu"], "b": [b[0], b[1], "F.Cu"], "w": 0.15}], open("ae_job.json", "w"))
    l1 = run("maze2.py", "ae_a.json", "ae_job.json", "ae_o1.json", "4")
    if not l1.startswith("1 closed"):
        print(u, "MID link failed:", l1); continue
    run("mzmerge.py", "ae_a.json", "ae_o1.json", "ae_b.json")
    l2 = run("maze3.py", "ae_b.json", "ae_o2.json", "^%s$" % net, "8")
    if " 0 left open" not in l2:
        print(u, "TIA_IN re-lay failed:", l2); continue
    out = "ae_ok%d.json" % k
    run("mzmerge.py", "ae_b.json", "ae_o2.json", out); cur = out
    print(u, "ok;", l1, "|", l2)
json.dump(json.load(open(cur)), open(sys.argv[2], "w"))
