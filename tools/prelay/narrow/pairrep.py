"""pairrep.py <full cu.json> <bench start cu> <bench routed cu> <out cu.json>: copy the middle pair's routed copper
(bench frame: y from that pair's middle) to all five converter pairs, nets renamed. A connected piece is left out
for a pair where it would touch or crowd a pad of another net there (the address straps differ per converter, the
ends of the board differ), and reported."""
import json, sys, re, math
full = json.load(open(sys.argv[1])); b0 = json.load(open(sys.argv[2])); b1 = json.load(open(sys.argv[3]))
PITCH = 9.3635 * 2; HOME = 2; CL = 0.09
P = {}
for p in full["pads"]: P.setdefault(p[0], {})[p[1]] = p
sy = [P["D%d" % i]["3"][3][1] for i in range(1, 11)]
YC = [(sy[2 * k] + sy[2 * k + 1]) / 2.0 for k in range(5)]
key = lambda t: json.dumps(t)
old = {key(t) for t in b0["tracks"]} | {key(v) for v in b0["vias"]}
tr = [t for t in b1["tracks"] if key(t) not in old]; vs = [v for v in b1["vias"] if key(v) not in old]
LOCAL = re.compile(r"^(TIA_(IN|OUT)_[56][AB]|DRAIN_[SG]_[56][AB]|LED_[KA][56]|ADC3_.*)$")
# connected pieces of the new copper, per net
items = [("t", t) for t in tr] + [("v", v) for v in vs]
par = list(range(len(items)))
def f(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
def pts(it): return [(it[1][2], it[1][1]), (it[1][3], it[1][1])] if it[0] == "t" else [(it[1][1], "*")]
for i, a in enumerate(items):
    for j in range(i):
        c = items[j]
        if a[1][0] != c[1][0]: continue
        if any((la == lb or "*" in (la, lb)) and math.hypot(pa[0] - pb[0], pa[1] - pb[1]) < (0.31 if "*" in (la, lb) else 0.02)
               for pa, la in pts(a) for pb, lb in pts(c)): par[f(i)] = f(j)
groups = {}
for i, it in enumerate(items): groups.setdefault(f(i), []).append(it)
def home(g):       # is the piece this pair's own? a local net, or lying in the pair's own pitch
    net = g[0][1][0]
    if LOCAL.match(net): return True
    ys = [p[0][1] for it in g for p in pts(it)]
    return -PITCH / 2 <= sum(ys) / len(ys) < PITCH / 2
def rename(net, k):
    m = re.match(r"^(TIA_IN_|TIA_OUT_|DRAIN_S_|DRAIN_G_|LED_K|LED_A|EMIT_EN)([56])([AB]?)$", net)
    if m: return "%s%d%s" % (m.group(1), 2 * k + (1 if m.group(2) == "5" else 2), m.group(3))
    if net.startswith("STRAP"): return P["U%d" % (14 + k)][net[5:]][2]
    if net.startswith("ADC3_"): return "ADC%d_%s" % (k + 1, net[5:])
    if net == "SAI_SD3": return "SAI_SD%d" % (k + 1)
    m = re.match(r"^ADC_(SCL|SDA)0$", net)
    if m: return "ADC_%s%d" % (m.group(1), 1 if k == 0 else 0)
    return net
out = {"pads": full["pads"], "tracks": list(full["tracks"]), "vias": list(full["vias"])}
def clash(net, lay, x, y, r):
    for p in full["pads"]:
        if p[2] == net or (not p[1] and net == "GND") or (lay != "*" and p[6] not in (lay, "*")): continue   # (a chip's unnumbered paste lands are its ground pad)
        dx = max(abs(p[3][0] - x) - p[4] / 2, 0.0); dy = max(abs(p[3][1] - y) - p[5] / 2, 0.0)
        if math.hypot(dx, dy) < r: return "%s.%s" % (p[0], p[1])
    return None
kept = dropped = 0
import os
for k in range(5):
    if str(k + 1) in os.environ.get('SKIP_PAIRS', '').split(','): continue
    dy = YC[k]
    for g in groups.values():
        if not home(g): continue
        net = rename(g[0][1][0], k); bad = None
        for it in g:
            if it[0] == "v":
                bad = bad or clash(net, "*", it[1][1][0], it[1][1][1] + dy, it[1][2] / 2 + CL)
            else:
                (x0, y0), (x1, y1) = it[1][2], it[1][3]; n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 0.1))
                for i in range(n + 1):
                    bad = bad or clash(net, it[1][1], x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n + dy, it[1][4] / 2 + CL)
            if bad: break
        if bad:
            dropped += 1; print("  pair %d: left out a %s piece (%d items): %s" % (k + 1, net, len(g), bad)); continue
        kept += 1
        for it in g:
            # pair 1's converter is on the other bus branch: its lane must not reach pair 2's at the shared edge
            if k == 0 and net.startswith("ADC_S") and min(p[0][1] for p in pts(it)) < -PITCH / 2 + 0.7: continue
            if it[0] == "v": out["vias"].append([net, [it[1][1][0], round(it[1][1][1] + dy, 4)]] + it[1][2:])
            else: out["tracks"].append([net, it[1][1], [it[1][2][0], round(it[1][2][1] + dy, 4)], [it[1][3][0], round(it[1][3][1] + dy, 4)], it[1][4]])
json.dump(out, open(sys.argv[4], "w")); print("%d pieces copied, %d left out; %d tracks, %d vias" % (kept, dropped, len(out["tracks"]), len(out["vias"])))
