"""eco.py <finished board.kicad_pcb> <nudges.json> <worktree>: move parts a little and their copper with them.

Reads elec/optical_board_placement.json and elec/optical_board_prelaid.json, writes both back.
  * a part in nudges ({ref regex: [dx, dy]}, board frame) moves in the table; every prelaid track end and via on
    one of its pads' nets that lies in that pad moves with it, and so do track ends that sat on a moved via
  * tracks with no net (escape stubs on unused pins) are dropped
  * x in [6.9, 7.9] is squeezed toward 6.9 so the outermost trunk lanes keep 0.30 to the board's +X edge
  * the two emitter trunks on In2 / In3 go 0.30 -> 0.39 wide, their 0.15 pieces on the faces 0.20
"""
import sys, json, re, os, pcbnew
brd, nudf, W = sys.argv[1:4]
b = pcbnew.LoadBoard(brd); M = pcbnew.ToMM
nud = json.load(open(nudf)); REG = nud.pop("@regions", []); 
tp, pp = os.path.join(W, "elec", "optical_board_placement.json"), os.path.join(W, "elec", "optical_board_prelaid.json")
T, P = json.load(open(tp)), json.load(open(pp))
moves = {}
for r in T:
    for k, d in nud.items():
        if re.fullmatch(k, r):
            assert r not in moves, r
            moves[r] = d
pts = {}                                            # (net, round xy) -> (dx, dy) for points that move
def key(n, x, y): return (n, round(x, 3), round(y, 3))
pads = []
for r, (dx, dy) in moves.items():
    f = b.FindFootprintByReference(r)
    for q in f.Pads():
        if not q.GetNetname():
            continue
        bx = q.GetBoundingBox()
        lay = "*" if q.GetAttribute() == pcbnew.PAD_ATTRIB_PTH else ("B.Cu" if f.IsFlipped() else "F.Cu")
        pads.append((q.GetNetname(), lay, M(bx.GetLeft()) - 100, M(bx.GetRight()) - 100, 100 - M(bx.GetBottom()), 100 - M(bx.GetTop()), dx, dy, r))
def pad_move(n, lay, x, y):
    for pn, pl, x0, x1, y0, y1, dx, dy, r in pads:
        if pn == n and (lay is None or pl in ("*", lay)) and x0 - 0.01 <= x <= x1 + 0.01 and y0 - 0.01 <= y <= y1 + 0.01:
            return dx, dy
# a net whose every pad is on parts moved by one and the same amount moves whole, on every layer
on = {}
for f in b.GetFootprints():
    for q in f.Pads():
        if q.GetNetname():
            on.setdefault(q.GetNetname(), set()).add(f.GetReference())
private = {n: tuple(moves[next(iter(rs))]) for n, rs in on.items()
           if all(r in moves for r in rs) and len({tuple(moves[r]) for r in rs}) == 1}
regions = REG                  # [net, layer or None, x0, x1, y0, y1, dx, dy]: copper moved by hand
def region_move(n, lay, x, y):
    for rn, rl, x0, x1, y0, y1, dx, dy in regions:
        if rn == n and (rl is None or lay is None or rl == lay) and x0 <= x <= x1 and y0 <= y <= y1:
            return dx, dy
_pm = pad_move
def pad_move(n, lay, x, y):
    return private.get(n) or region_move(n, lay, x, y) or _pm(n, lay, x, y)
nv = 0
for v in P["vias"]:
    m = pad_move(v[0], None, v[1], v[2])
    if m:
        pts[key(v[0], v[1], v[2])] = m; nv += 1
nt = 0
out = []
for n, lay, w, (a, c) in P["tracks"]:
    if not n:
        continue
    e = []
    for x, y in (a, c):
        m = pts.get(key(n, x, y)) or pad_move(n, lay, x, y)
        if m:
            nt += 1; x, y = round(x + m[0], 4), round(y + m[1], 4)
        e.append([x, y])
    out.append([n, lay, w, e])
for v in P["vias"]:
    m = pts.get(key(v[0], v[1], v[2]))
    if m:
        v[1], v[2] = round(v[1] + m[0], 4), round(v[2] + m[1], 4)
P["vias"] = [v for v in P["vias"] if v[0]]
PLAIN = bool(os.environ.get("ECO_PLAIN"))
sq = (lambda x: x) if PLAIN else lambda x: round(6.9 + (x - 6.9) * (7.755 - 6.9) / (7.83 - 6.9), 4) if 6.9 < x < 7.9 else x
for t in out:
    t[3] = [[sq(x), y] for x, y in t[3]]
    if t[0] in ("V_LED", "LED_ROW"):
        if t[1] in ("In2.Cu", "In3.Cu") and abs(t[2] - 0.3) < 1e-6: t[2] = 0.39
        if t[1] in ("F.Cu", "B.Cu") and t[2] < 0.2: t[2] = 0.2
for v in P["vias"]:
    v[1] = sq(v[1])
    if v[0] == "LED_ROW" and abs(v[1] - sq(7.22)) < 0.01 and abs(v[2] - 54.0) < 0.05: v[3], v[4] = 0.3, 0.6
    if v[0] == "GND" and abs(v[1] + 7.63) < 0.01 and abs(v[2] - 51.05) < 0.05:
        for t in out:
            t[3] = [[-7.6, y] if t[0] == "GND" and abs(x + 7.63) < 0.002 and abs(y - v[2]) < 0.002 else [x, y] for x, y in t[3]]
        v[1] = -7.6
print("%d private net(s);" % len(private), "%d part(s) moved, %d via(s) and %d track end(s) with them; %d no-net track(s) dropped" % (len(moves), nv, nt, len(P["tracks"]) - len(out)))
P["tracks"] = out
for r, (dx, dy) in moves.items():
    T[r][0], T[r][1] = round(T[r][0] + dx, 4), round(T[r][1] + dy, 4)
json.dump(T, open(tp, "w"), indent=0); json.dump(P, open(pp, "w"), indent=0)
