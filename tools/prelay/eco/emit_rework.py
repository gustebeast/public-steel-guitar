"""emit_rework.py <prelaid in> <prelaid out> [delta.json]: the emitter copper off the photodiode summing nodes (2026-12-08).

Quality A36 (coupling) on the kept board: LED_ROW 8.2 mm, LED_K / LED_A 12.7 mm inside 0.6 mm of TIA_IN copper.
  * LED_ROW: every enable FET's source already reaches the In2 trunk at x 6.5 by its own top-face stub and via. Strings
    3 / 4, 5 / 6 and 7 / 8 also had a second join, top face -> via under the photodiode -> In5 round the -X side -> via
    -> top face: a loop of the 48 kHz row current through the analog side. Taken out whole.
  * LED_K of strings 2, 4, 6, 8: the converter under the FET leaves no via site beside its drain, so the link ran on
    the top face between two photodiode pad rows (0.15 mm from a pad). Now: the cathode via takes the pocket at the
    converter's corner (where the bias via stood), the link to the FET runs on the top face EAST of the photodiode
    (0.67 mm or more from any summing-node copper) and from the pocket to the emitter on In2 under the In1 ground
    plane. The bias (MID) via moves 1.3 mm toward -X with its top-face link and its In3 feed; the cathode's via at the
    emitter moves 0.58 mm toward -X to make room for it.
Coordinates below are string 4's; the other three are a whole pair pitch away. Run once on the pre-rework file."""
import json, sys
pre = json.load(open(sys.argv[1])); near = lambda a, b: abs(a - b) < 0.02
T, V = pre["tracks"], pre["vias"]; rt, rv, at, av = [], [], [], []
def cut_t(f):
    for t in [t for t in T if f(t)]: T.remove(t); rt.append(t)
def cut_v(f):
    for v in [v for v in V if f(v)]: V.remove(v); rv.append(v)
def add_t(net, lay, w, pts):
    for a, b in zip(pts, pts[1:]):
        t = [net, lay, w, [[round(a[0], 4), round(a[1], 4)], [round(b[0], 4), round(b[1], 4)]]]; T.append(t); at.append(t)
def add_v(net, x, y):
    v = [net, round(x, 4), round(y, 4), 0.2, 0.45]; V.append(v); av.append(v)
# the row loop
cut_t(lambda t: t[0] == "LED_ROW" and t[1] == "In5.Cu")
cut_t(lambda t: t[0] == "LED_ROW" and t[1] == "F.Cu" and (all(p[0] <= 3.03 for p in t[3]) or all(near(p[0], 4.37) for p in t[3])))
cut_v(lambda v: v[0] == "LED_ROW" and (near(v[1], -0.98) or near(v[1], 4.37)))
assert len(rv) == 6, len(rv)
# the even strings' cathode links. The inner layers differ from cell to cell (a different bus crosses each), so each has
# its own via sites: kv = the cathode's via at the emitter (None: it stays), mv = the bias via, lay = the link's layer
Y4 = 10.3453
CELL = {2: dict(kv=(-2.75, 10.30), mv=(-1.40, 10.33), lay="In2.Cu"),     # ADC_SDA0 crosses on In5 at x + y = 8.2
        4: dict(kv=(-2.05, 10.35), mv=(-1.40, 10.33), lay="In2.Cu"),
        6: dict(kv=(-2.05, 10.35), mv=(-1.40, 10.33), lay="In2.Cu"),     # SAI_SD3 on In2 along y 10.8
        8: dict(kv=(-2.05, 10.35), mv=(-1.40, 10.33), lay="In2.Cu")}     # LED_A7 on In2 moved aside first (below)
for k in (2, 4, 6, 8):
    c = CELL[k]; n = "LED_K%d" % k; old = [v for v in V if v[0] == n]; assert len(old) == 1 and near(old[0][1], -1.47), old
    dy = old[0][2] - Y4; P = lambda x, y: (x, y + dy)
    mid = [v for v in V if v[0] == "MID" and near(v[1], -0.08) and near(v[2], 10.1772 + dy)]; assert len(mid) == 1, (k, mid)
    cut_t(lambda t: t[0] == n and t[1] == "F.Cu"); cut_v(lambda v: v is mid[0])
    if c["kv"]:
        cut_t(lambda t: t[0] == n and t[1] == "B.Cu"); cut_v(lambda v: v[0] == n)
        add_v(n, *P(*c["kv"])); add_t(n, "B.Cu", 0.2, [P(-2.37, 9.80), P(*c["kv"])])
    kx, ky = c["kv"] or (-1.47, Y4); mx, my = c["mv"]
    if k == 8:        # string 7's anode line on In2 ran x + y = 8.17 through the new cathode via: 0.5 further toward -X / -Y
        nA = len(rt); cut_t(lambda t: t[0] == "LED_A7" and t[1] == "In2.Cu" and all(-2.64 < p[0] < 1.13 and 7.55 + dy < p[1] < 10.82 + dy for p in t[3]))
        assert len(rt) - nA == 5, len(rt) - nA
        add_t("LED_A7", "In2.Cu", 0.15, [P(-2.63, 10.805), P(-2.63, 9.90), P(-2.13, 9.40), P(-0.725, 9.40), P(1.12, 7.555)])
    cut_t(lambda t: t[0] == "MID" and t[1] == "F.Cu" and all(-0.3 < p[0] < 0.1 and 10.1 + dy < p[1] < 11.6 + dy for p in t[3]))
    # the bias feed: inner tracks that ended on the pocket via. The one from +Y is cut back to y 11.25 and led to the new
    # via; one that went on toward -Y (string 8) starts from the new via instead
    p0 = (-0.08, 10.1772 + dy); at0 = lambda q: near(q[0], p0[0]) and near(q[1], p0[1])
    for t0 in [t for t in T if t[0] == "MID" and t[1].startswith("In") and (at0(t[3][0]) or at0(t[3][1]))]:
        L = t0[1]; chain = [t0]; end = t0[3][1] if at0(t0[3][0]) else t0[3][0]
        up = None
        while True:
            if end[1] >= 11.25 + dy - 1e-6: up = True; break
            nxt = [t for t in T if t[0] == "MID" and t[1] == L and t not in chain and any(near(q[0], end[0]) and near(q[1], end[1]) for q in t[3])]
            if end[1] < p0[1] - 0.9 or len(nxt) != 1: up = False; break
            t = nxt[0]; chain.append(t); end = t[3][1] if (near(t[3][0][0], end[0]) and near(t[3][0][1], end[1])) else t[3][0]
        for t in chain: T.remove(t); rt.append(t)
        if up:
            last = chain[-1]; far = last[3][0] if last[3][0][1] > last[3][1][1] else last[3][1]; assert near(far[0], end[0]) and near(far[1], end[1])
            lo = last[3][1] if far is last[3][0] else last[3][0]; assert near(lo[0], far[0]), (k, last)      # the long piece runs along Y
            xs = far[0]
            add_t("MID", L, 0.2, [tuple(far), (xs, 11.25 + dy), (xs - 0.42, 10.83 + dy), (-1.00, 10.83 + dy), P(mx, my)])
        else:
            add_t("MID", L, 0.2, [P(mx, my), (mx, end[1] + 0.22), tuple(end)])
    # cathode: emitter via -> pocket via (inner), pocket via -> FET drain (F)
    add_v(n, *P(-0.08, 10.1772))
    add_t(n, c["lay"], 0.15, [P(kx, ky), P(kx + 0.5, 9.78), P(-0.48, 9.78), P(-0.08, 10.1772)])
    add_t(n, "F.Cu", 0.15, [P(-0.08, 10.1772), P(0.12, 10.37), P(1.05, 10.37), P(1.55, 10.87), P(1.55, 11.85)])
    # bias: pad 5 -> via (F)
    add_v("MID", *P(mx, my))
    add_t("MID", "F.Cu", 0.15, [P(-0.13, 11.4772), P(-0.60, 11.00), P(-0.95, 10.78), P(-1.20, 10.60), P(mx, my)])
# string 10's cathode link passed 0.53 mm under photodiode 10B's +Y pad row. The converter's supply via beside it goes
# 0.1 toward -Y (it stays on its own bottom-face track) and the link runs straight from its via: 0.63 mm from the row
n0 = len(rt); cut_t(lambda t: t[0] == "LED_K10" and t[1] == "F.Cu" and all(-1.48 < p[0] < -0.07 and -45.85 < p[1] < -45.20 for p in t[3]))
assert len(rt) - n0 == 6, len(rt) - n0
add_t("LED_K10", "F.Cu", 0.15, [(-1.47, -45.8361), (-0.08, -45.2042)])
sv = [v for v in V if v[0] == "+3V3A" and near(v[1], -0.7475) and abs(v[2] + 45.90) < 0.03]; assert len(sv) == 1, sv
cut_v(lambda v: v is sv[0]); add_v("+3V3A", sv[0][1], sv[0][2] - 0.10)
# SAI_SD3 on In5 jogged past photodiode 1A's via at 0.40 mm for 2.5 mm: round the -X side of the amplifier's vias instead
# (maze2 with a 0.6 mm keep-out on every summing-node via, the kept copper held)
n0 = len(rt); cut_t(lambda t: t[0] == "SAI_SD3" and t[1] == "In5.Cu" and all(-6 < p[0] < -5 and 31.0 < p[1] < 38.2 for p in t[3]))
assert len(rt) - n0 == 11, len(rt) - n0
add_t("SAI_SD3", "In5.Cu", 0.15, [[-5.93, 31.05], [-5.93, 31.4], [-6.83, 32.3], [-6.83, 33.85], [-6.88, 33.9], [-6.88, 34.2], [-6.93, 34.25], [-6.93, 34.55], [-5.38, 36.1], [-5.38, 36.15], [-5.33, 36.2], [-5.33, 36.25], [-5.28, 36.3], [-5.28, 38.15]])
json.dump(pre, open(sys.argv[2], "w"), separators=(",", ":"))
print("tracks -%d +%d, vias -%d +%d" % (len(rt), len(at), len(rv), len(av)))
if len(sys.argv) > 3: json.dump({"rt": rt, "rv": rv, "at": at, "av": av}, open(sys.argv[3], "w"))
