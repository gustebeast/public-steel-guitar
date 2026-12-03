import sys, re, json
sys.path.insert(0, r"C:\Users\gus\Sync\Documents\Archive\3D\public-steel-guitar-bronner\cadkit\pcbflow")
import quality as Q
ctx = Q.Ctx(sys.argv[1])
ok = dict(ctx.q.get("return_slot_ok") or {})
for _ in range(60):
    ctx.q["return_slot_ok"] = ok
    r = Q.RULES["A15"](ctx)
    bad = [x for x in r if x[1] is False]
    if not bad: break
    m = re.search(r"(\S+) straddles a ([\d.]+) mm cut .* at \(([\d.]+), ([\d.]+)\)", bad[0][2])
    if not m: print(bad[0][2]); break
    print(m.group(1), m.group(2), "at (%.2f, %.2f)" % (float(m.group(3)) - 100, 100 - float(m.group(4))))
    ok[m.group(1)] = {"mm": max(float(m.group(2)) + 0.01, (ok.get(m.group(1)) or {}).get("mm", 0)), "why": "x"}
json.dump({k: v["mm"] for k, v in ok.items()}, open("a15.json", "w"))
