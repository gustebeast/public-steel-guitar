"""cell_pre.py <cu.json> <out.json>: the narrow optical board's designed copper, laid before any routing.

Read off the pads (cudump.py), so it follows tools/prelay/narrow_place.py's placement:
  * each converter's six input-row pins fanned out to their upright capacitors (0.5 pitch -> 0.93), and the two
    corner pins (6, 13) left to the router;
  * a via 0.65 beyond the outer pad of every capacitor in the converters' rows (signal or ground);
  * each emitter's cathode: a via beside its lead pad, under the photodiode's body on top (the only site: the
    converter or the next string's lands take every other one), for the track to its switch."""
import json, sys, re
d = json.load(open(sys.argv[1]))
P = {}
for p in d["pads"]:
    if p[1]: P.setdefault(p[0], {}).setdefault(p[1], p)
T, V = d["tracks"], d["vias"]
W = 0.15
def via(net, x, y): V.append([net, [round(x, 4), round(y, 4)], 0.6])
def trk(net, lay, pts, w=W):
    for a, b in zip(pts, pts[1:]): T.append([net, lay, [round(a[0], 4), round(a[1], 4)], [round(b[0], 4), round(b[1], 4)], w])
n = [0, 0, 0, 0, 0, 0]
ONLY = sys.argv[3].split(",") if len(sys.argv) > 3 else None     # bench: only these converters / emitters
for k in range(1, 6):
    if ONLY and "U%d" % (13 + k) not in ONLY:
        continue
    u = P.get("U%d" % (13 + k), {})
    if len([i for i in range(1, 25) if str(i) in u]) < 24 or any(c not in P or len(P[c]) < 2 for c in ["Cm%d%d" % (k, j) for j in range(1, 5)] + ["Ci%d%d" % (k, j) for j in range(1, 5)] + ["Cs%d%d" % (k, j) for j in (1, 6, 8)]):
        continue                                   # a bench cut: this converter is not all there
    cy = sum(u[str(i)][3][1] for i in range(1, 25)) / 24.0
    sb = 1.0 if u["9"][3][1] > cy else -1.0
    for cap, num, pin in (("Cm%d1" % k, "1", "7"), ("Ci%d2" % k, "2", "8"), ("Cm%d2" % k, "1", "9"), ("Ci%d3" % k, "2", "10"),
                          ("Cm%d3" % k, "1", "11"), ("Ci%d4" % k, "2", "12")):
        a, c = u[pin], P[cap][num]
        (px, py), (cx, cyy) = a[3], c[3]
        y1 = py + sb * 0.62
        trk(a[2], "B.Cu", [(px, py), (px, y1), (cx, y1 + sb * abs(cx - px)), (cx, cyy)]); n[0] += 1
    # (not the two behind the input row, Ci<k>1 and Cm<k>4: the router finds theirs)
    for cap in ["Cm%d%d" % (k, j) for j in range(1, 4)] + ["Ci%d%d" % (k, j) for j in range(2, 5)] + ["Cs%d%d" % (k, j) for j in (1, 6, 8) if k < 5]:    # (converter 5's far row faces the expander's fan)
        a, b = P[cap]["1"], P[cap]["2"]
        inner, outer = (a, b) if abs(a[3][1] - cy) < abs(b[3][1] - cy) else (b, a)
        sg = 1.0 if outer[3][1] > inner[3][1] else -1.0
        trk(outer[2], "B.Cu", [outer[3], (outer[3][0], outer[3][1] + sg * 0.65)], 0.25 if outer[2] == "GND" else W)
        via(outer[2], outer[3][0], outer[3][1] + sg * 0.65); n[1] += 1
    # the three audio-port pins (21 data, 22 bit clock, 23 frame) are 0.5 apart and no three vias fit beside
    # them: a staircase away from the chip, each track clearing the via before it (u along the row toward
    # pin 21, v away from the chip)
    cx = sum(u[str(i)][3][0] for i in range(1, 25)) / 24.0
    o = u["22"][3]; ux, uy = (u["21"][3][0] - o[0]) / 0.5, (u["21"][3][1] - o[1]) / 0.5
    vx, vy = -uy, ux
    if vx * (o[0] - cx) + vy * (o[1] - cy) < 0: vx, vy = -vx, -vy
    L = lambda a, b: (o[0] + a * ux + b * vx, o[1] + a * uy + b * vy)
    for pin, path in (("23", [(-0.5, 0.0), (-0.5, 0.5), (-0.4, 0.6), (-0.4, 1.5), (-0.15, 1.75)]),
                      ("22", [(0.0, 0.0), (0.0, 0.7), (0.45, 1.15), (0.45, 2.55)]),
                      ("21", [(0.5, 0.0), (0.5, 0.7), (1.05, 1.25), (1.05, 3.3)])):
        pts = [L(*q) for q in path]
        trk(u[pin][2], "B.Cu", pts); via(u[pin][2], *pts[-1]); n[3] += 1
for i in range(1, 11):
    dd = P.get("D%d" % i, {})
    if len(dd) < 3 or (ONLY and "D%d" % i not in ONLY):
        continue
    k1 = dd["1"]; y0 = dd["3"][3][1]; x0 = dd["3"][3][0]
    sg = 1.0 if k1[3][1] > y0 else -1.0
    vx, vy = x0 + 0.9, y0 + sg * 3.05
    trk(k1[2], "B.Cu", [k1[3], (x0 + 0.2, vy), (vx, vy)], 0.2); via(k1[2], vx, vy); n[2] += 1
# the expander (24 pins at 0.5): every signal pin a short stub and a via just outside its own row. Left to the
# router the first vias box the later pins in; the unused pins (3, 6, 10, 15, 22) and the ground pins give the
# room to spread them to 0.8 apart. Positions along the side, from its first pin.
FAN = {1: -0.4, 2: 1.1, 4: (1.85, 1.25), 5: 2.7, 7: -0.4, 8: 0.4, 11: (2.3, 1.25), 12: 3.15, 13: 0.1, 14: 0.9, 16: 1.7, 17: 2.5, 19: (-1.0, 0.3), 20: 0.4, 21: 1.2}   # 19 round the corner: 20 passes under it to the outer lane
u3 = P.get("U3", {})
if all(str(i) in u3 for i in range(1, 25)) and (not ONLY or "U3" in ONLY):
    cx = sum(u3[str(i)][3][0] for i in range(1, 25)) / 24.0; cy = sum(u3[str(i)][3][1] for i in range(1, 25)) / 24.0
    for side in range(4):
        a, b = u3[str(side * 6 + 1)][3], u3[str(side * 6 + 6)][3]
        ux, uy = (b[0] - a[0]) / 2.5, (b[1] - a[1]) / 2.5
        nx, ny = -uy, ux
        if nx * (a[0] - cx) + ny * (a[1] - cy) < 0: nx, ny = -nx, -ny
        for pin in range(side * 6 + 1, side * 6 + 7):
            if pin not in FAN or not u3[str(pin)][2]: continue
            q = u3[str(pin)][3]; al, ra = FAN[pin] if isinstance(FAN[pin], tuple) else (FAN[pin], 0.95)
            v = (a[0] + al * ux + ra * nx, a[1] + al * uy + ra * ny)
            trk(u3[str(pin)][2], "B.Cu", [q, (q[0] + 0.5 * nx, q[1] + 0.5 * ny), v] if ra >= 0.5 else [q, v]); via(u3[str(pin)][2], *v); n[5] += 1
# each sunlight-drain transistor's gate straight across to its gate resistor on top (2.3 mm; a plane via's stub
# takes the gap if this is left to the router)
for ref in sorted(P):
    if ref.startswith("Qd") and "Rk" + ref[2:] in P and (not ONLY or abs(P[ref]["1"][3][1] - sum(P[o]["1"][3][1] for o in ONLY if o[0] == "D" and o in P) / max(1, sum(1 for o in ONLY if o[0] == "D" and o in P))) < 9.4):
        trk(P[ref]["1"][2], "F.Cu", [P[ref]["1"][3], P["Rk" + ref[2:]]["1"][3]]); n[4] += 1
json.dump(d, open(sys.argv[2], "w")); print("%d fan track(s), %d capacitor via(s), %d cathode via(s), %d audio-pin via(s), %d gate link(s), %d expander via(s)" % tuple(n))
