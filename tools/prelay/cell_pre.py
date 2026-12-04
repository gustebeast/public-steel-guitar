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
def via(net, x, y, d=None): V.append([net, [round(x, 4), round(y, 4)], d or float(__import__("os").environ.get("MAZE_VIA", "0.6"))])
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
    # the converter's own planes, before any signal takes the sites: two ground vias in the exposed pad (clear
    # of the emitter switch's lands on top and of the bus lanes under the chip), ground pin 4 straight into the
    # pad, and supply pin 1 round to its capacitor with one via below the photodiode's row
    ep = u.get("25")
    if ep and "Cs%d1" % k in P and u["1"][3][0] < cx and sb > 0:
        ex, ey = ep[3]
        for s2 in (1.0, -1.0): via("GND", ex - 1.0, ey + s2 * 1.0)
        trk("GND", "B.Cu", [u["4"][3], (ex - 1.0, u["4"][3][1])], 0.2)
        p1 = u["1"][3]; c1 = P["Cs%d1" % k]["1"][3]
        if abs(c1[1] - (p1[1] - 1.84)) < 0.05 and abs(c1[0] - (p1[0] - 0.2)) < 0.05:
            trk("+3V3A", "B.Cu", [p1, (p1[0] - 0.71, p1[1]), (p1[0] - 0.71, c1[1] + 0.5), (c1[0], c1[1])], 0.2)
            via("+3V3A", p1[0] - 0.71, p1[1] - 0.45); n[1] += 3      # between the photodiode's two rows on top
    # the emitter switch over the converter: its row-supply land straight out to a via short of the edge
    # corridor and on to the strip on In2 (left to the router, the converter's own escapes box it in)
    qs = [pp for r2, pp in P.items() if r2.startswith("Q") and r2[1:].isdigit() and "2" in pp and pp["2"][2] == "LED_ROW"
          and ep and abs(pp["2"][3][0] - (ep[3][0] + 1.5)) < 0.05 and abs(pp["2"][3][1] - (ep[3][1] + 0.95)) < 0.05]
    for pp in qs:
        qx, qy = pp["2"][3]
        trk("LED_ROW", "F.Cu", [(qx, qy), (qx + 0.41, qy), (qx + 0.81, qy + 0.4), (qx + 2.26, qy + 0.4)], 0.3); via("LED_ROW", qx + 2.26, qy + 0.4)
        trk("LED_ROW", "In2.Cu", [(qx + 2.26, qy + 0.4), (8.875 - 2.37, qy + 0.4)], 0.3); n[1] += 1
    # the +X pin column (14 shutdown, 15 / 16 address straps, 17 / 18 I2C): five vias staggered either side of
    # the pull-down resistor's lands on top (left to the router, the first via stands in front of the next pin)
    if sb > 0 and u["14"][3][0] > cx:
        for pin, path in (("14", [(0.74, 0.0), (0.79, 0.05)]), ("15", [(1.11, 0.0), (1.46, 0.35), (1.46, 0.55)]),
                          ("16", [(1.11, 0.0), (1.46, -0.35), (1.46, -0.55)]), ("17", [(0.59, 0.0), (0.69, -0.1), (0.79, -0.1)]),
                          ("18", [(0.54, 0.0), (0.79, -0.25)])):
            px, py = u[pin][3]; pts = [(px, py)] + [(px + a_, py + b_) for a_, b_ in path]
            trk(u[pin][2], "B.Cu", pts); via(u[pin][2], *pts[-1]); n[3] += 1
    # the two input capacitors behind the input row (Ci<k>1, Cm<k>4): round the outside of their columns
    if sb > 0 and u["6"][2] == P["Ci%d1" % k]["2"][2] and u["13"][2] == P["Cm%d4" % k]["1"][2]:
        p, c = u["6"][3], P["Ci%d1" % k]["2"][3]
        trk(u["6"][2], "B.Cu", [p, (c[0] - 0.52, p[1]), (c[0] - 0.52, c[1]), c])
        p, c = u["13"][3], P["Cm%d4" % k]["1"][3]
        trk(u["13"][2], "B.Cu", [p, (c[0] + 0.27, p[1]), (c[0] + 0.52, p[1] + 0.25), (c[0] + 0.52, c[1] - 0.25), (c[0] + 0.27, c[1]), c]); n[0] += 2
    # the two ballasts south of the converter: their supply lands joined underneath, one via between the top
    # parts' lands and the next emitter switch, and on to the supply strip on In3
    bl = sorted([pp["1"][3] for r2, pp in P.items() if r2.startswith("R") and r2[1:].isdigit() and "1" in pp
                 and pp["1"][2] == "V_LED" and pp["1"][6] == "B.Cu" and ep and -9.36 < pp["1"][3][1] - ep[3][1] < 0],
                key=lambda q: q[1])
    if len(bl) == 2 and abs(bl[1][1] - bl[0][1] - 2.26) < 0.05:
        (bx, by), hi = bl[0], bl[1]
        trk("V_LED", "B.Cu", [hi, (bx, by + 0.63), (bx + 1.46, by + 0.68)], 0.3); via("V_LED", bx + 1.46, by + 0.68, 0.6)
        trk("V_LED", "In3.Cu", [(bx + 1.46, by + 0.68), (8.875 - 2.37, by + 0.68)], 0.3); n[1] += 1
        # ... and the emitter switch on the cell's south edge, its row-supply via beside that one
        for r2, pp in P.items():
            if r2.startswith("Q") and r2[1:].isdigit() and "2" in pp and pp["2"][2] == "LED_ROW"                     and abs(pp["2"][3][0] - (bx - 0.9)) < 0.05 and abs(pp["2"][3][1] - (by + 0.12)) < 0.05:
                qx, qy = pp["2"][3]
                trk("LED_ROW", "F.Cu", [(qx, qy), (qx + 1.71, qy), (qx + 1.91, qy - 0.19)], 0.3); via("LED_ROW", qx + 1.91, qy - 0.19, 0.6)
                trk("LED_ROW", "In2.Cu", [(qx + 1.91, qy - 0.19), (8.875 - 2.37, qy - 0.19)], 0.3); n[1] += 1
    # the two sunlight-drain transistors beside the converter: their supply pad stands over the converter's
    # fan (+Y one: a via in the pad, 0.06 off the gate link) or its far capacitor (-Y one: a via 0.55 toward -X)
    if ep:
        for r2, pp in P.items():
            if r2.startswith("Qd") and "3" in pp and pp["3"][2] == "+3V3A" and abs(pp["3"][3][0] - (ep[3][0] + 2.28)) < 0.05:
                qx, qy = pp["3"][3]
                if abs(qy - ep[3][1] - 2.75) < 0.05:
                    via("+3V3A", qx, qy - 0.06); n[1] += 1
                elif abs(qy - ep[3][1] + 2.75) < 0.05:
                    trk("+3V3A", "F.Cu", [(qx, qy), (qx - 0.55, qy - 0.05)], 0.2); via("+3V3A", qx - 0.55, qy - 0.05); n[1] += 1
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
# (a list: the whole path as (along, out) points -- the -X and +X sides, whose vias must miss the lands on top:
# the photodiode's rows beside the -X side, the gate parts and the ballast beside the +X side)
FAN = {1: -0.4, 2: [(0.5, 0.5), (1.04, 1.04), (1.04, 1.36)], 4: [(1.5, 1.52), (1.69, 1.71)], 5: [(2.0, 0.95)],
       7: -0.4, 8: 0.4, 11: (2.3, 1.25), 12: (2.85, 0.75),    # 12: 0.45 clear of the gate divider's land on top
      
       13: [(0.0, 1.12), (0.2, 1.32), (1.06, 1.37)], 14: [(0.5, 0.5), (0.77, 0.77), (1.01, 0.77)], 16: [(1.5, 0.74), (1.71, 0.95)],
       17: [(2.0, 0.5), (2.45, 0.95), (2.56, 0.95)], 19: (-1.0, 0.3), 20: 0.4, 21: 1.2}   # 19 round the corner: 20 passes under it to the outer lane
u3 = P.get("U3", {})
if all(str(i) in u3 for i in range(1, 25)) and (not ONLY or "U3" in ONLY):
    cx = sum(u3[str(i)][3][0] for i in range(1, 25)) / 24.0; cy = sum(u3[str(i)][3][1] for i in range(1, 25)) / 24.0
    e3 = u3.get("25")              # its ground: two vias in the exposed pad (clear of the lands on top), pins 9, 18 into it
    if e3:
        for s2 in (0.35, -0.35): via("GND", e3[3][0] - 0.5, e3[3][1] + s2)
        trk("GND", "B.Cu", [u3["9"][3], (u3["9"][3][0], e3[3][1] + 1.0)], 0.2); trk("GND", "B.Cu", [u3["18"][3], (e3[3][0] + 1.0, u3["18"][3][1])], 0.2)
    rg = P.get("Rg10A", {}).get("1")          # the last string's gate divider stands over the fan: its amplifier-output
    if rg and e3 and abs(rg[3][1] - (e3[3][1] + 2.9)) < 0.1:       # land gets its via at its own -X edge, the one site
        via(rg[2], rg[3][0] - 0.38, rg[3][1])
    for side in range(4):
        a, b = u3[str(side * 6 + 1)][3], u3[str(side * 6 + 6)][3]
        ux, uy = (b[0] - a[0]) / 2.5, (b[1] - a[1]) / 2.5
        nx, ny = -uy, ux
        if nx * (a[0] - cx) + ny * (a[1] - cy) < 0: nx, ny = -nx, -ny
        for pin in range(side * 6 + 1, side * 6 + 7):
            if pin not in FAN or not u3[str(pin)][2]: continue
            q = u3[str(pin)][3]
            if isinstance(FAN[pin], list):
                pts = [q] + [(a[0] + al * ux + ra * nx, a[1] + al * uy + ra * ny) for al, ra in FAN[pin]]
                trk(u3[str(pin)][2], "B.Cu", pts); via(u3[str(pin)][2], *pts[-1]); n[5] += 1
                continue
            al, ra = FAN[pin] if isinstance(FAN[pin], tuple) else (FAN[pin], 0.95)
            v = (a[0] + al * ux + ra * nx, a[1] + al * uy + ra * ny)
            trk(u3[str(pin)][2], "B.Cu", [q, (q[0] + 0.5 * nx, q[1] + 0.5 * ny), v] if ra >= 0.5 else [q, v]); via(u3[str(pin)][2], *v); n[5] += 1
# each sunlight-drain transistor's gate straight across to its gate resistor on top (2.3 mm; a plane via's stub
# takes the gap if this is left to the router)
for ref in sorted(P):
    if ref.startswith("Qd") and "Rk" + ref[2:] in P and (not ONLY or abs(P[ref]["1"][3][1] - sum(P[o]["1"][3][1] for o in ONLY if o[0] == "D" and o in P) / max(1, sum(1 for o in ONLY if o[0] == "D" and o in P))) < 9.4):
        trk(P[ref]["1"][2], "F.Cu", [P[ref]["1"][3], P["Rk" + ref[2:]]["1"][3]]); n[4] += 1
        cg = P.get("Cg" + ref[2:], {}).get("1")          # ... and on to the gate capacitor's land beside it
        if cg and cg[2] == P[ref]["1"][2] and abs(cg[3][1] - P["Rk" + ref[2:]]["1"][3][1]) < 0.1:
            trk(cg[2], "F.Cu", [P["Rk" + ref[2:]]["1"][3], cg[3]])
            rg = P.get("Rg" + ref[2:], {}).get("2")      # ... and the divider's top resistor: beside that land,
            if rg and rg[2] == cg[2] and abs(rg[3][0] - cg[3][0]) < 0.05:     # or one land further (round the
                (rx, ry), (cx, cy) = rg[3], cg[3]; sg = 1.0 if cy > ry else -1.0    # capacitor's ground land, +X side)
                if abs(abs(cy - ry) - 0.95) < 0.06:
                    trk(cg[2], "F.Cu", [(rx, ry), (cx, cy)])
                elif abs(abs(cy - ry) - 1.91) < 0.06:
                    trk(cg[2], "F.Cu", [(rx, ry), (rx + 0.52, ry + sg * 0.52), (cx + 0.52, cy - sg * 0.52), (cx, cy)])
json.dump(d, open(sys.argv[2], "w")); print("%d fan track(s), %d capacitor via(s), %d cathode via(s), %d audio-pin via(s), %d gate link(s), %d expander via(s)" % tuple(n))
