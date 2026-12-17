"""narrow_place.py <flow dir>: the optical board R2's placement table, written from a column plan.

    python3.12 tools/prelay/narrow_place.py <dir>     # reads <dir>/optical_board.{parts,board}.json (a fresh
                                                    # place_geom output: every part still side "F"),
                                                    # writes elec/optical_board_placement.json

The board is 16.26 wide (owner 2026-12-02: 1.6 over the top panel at -X, 3.25 over the endplate at +X) and
every courtyard has to clear its neighbours, so nothing is placed free: this file IS the placement. All x
below is s = x - sensor line; y is from the part's own string (ry) or pair of strings. Faces:

  UNDERSIDE  s -5.46..-1.98  amplifier, pin rows along Y (pins 1-4 = channel B toward +Y); its bypass below it
             s -1.65..1.65   the emitter (courtyard), leads along Y. Between two emitters of a converter's pair
                             a pocket 2.16 tall: the converter's AREG and VREF capacitors, at their pins
             s  1.67..6.91   one converter per two strings, analogue side (pins 1-6) toward -X at the pocket,
                             inputs (7-12) and the far side (19-24) facing rows of six upright capacitors
             s  2.94..7.50   between two converters' cells: the two ballast resistors (they were on top)
             nothing +X of s 7.5: the board lies on the endplate from s 7.8
  TOP        s -4.25..-2.41  feedback capacitor (ry 1.91) and resistor (ry 2.85) at the photodiode's own lands
             s -2.39..2.89   the photodiodes (courtyards nearly touch along Y)
             s  2.91..8.94   per channel one row at ry 1.93: drain resistor, drain transistor, gate resistor
                             and capacitor upright; on the string's line the two gate series resistors
             s  2.93..6.78   between two strings: the emitter's switch, its pull-down beside it
  +Y END     regulators, DAC, bus switch, reference: by hand (NORTH below); ribbon header underneath (lead)
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "cadkit", "pcbflow"))
import numpy as np  # noqa: E402
import place_intent as pi  # noqa: E402

d = os.path.abspath(sys.argv[1])
parts = json.load(open(os.path.join(d, "optical_board.parts.json")))["parts"]
notes = json.load(open(os.path.join(d, "optical_board.board.json")))
assert all(p.get("side", "F") == "F" for p in parts.values()), "needs a fresh place_geom output (no part turned over yet)"
SX, SY = notes["sensor_x"], notes["string_y"]
HX, HY = notes["outline_mm"][0] / 2.0, notes["outline_mm"][1] / 2.0
SL, SR = -HX - SX, HX - SX                       # the board's edges in s
UR = 7.5                                         # underside parts end here (the endplate's face is at s 7.8)
WALL = 0.8                                       # the lid's perimeter wall, on top
G = 0.02                                         # courtyard to courtyard
T = {}                                           # ref -> [x, y, rot, side]


def _loc(ref, side, rot):
    """the part's pads {num: (x, y)} and courtyard points about its origin, turned (and turned over) as placed"""
    p = parts[ref]
    a = math.radians(rot)
    c, s_ = math.cos(a), math.sin(a)
    m = -1.0 if side == "B" else 1.0
    tr = lambda x, y: (c * x - s_ * m * y, s_ * x + c * m * y)
    pads = {}
    for q in p["pads"]:
        pads.setdefault(q["num"], tr(*q["xy"]))
    pts = np.array([tr(x, y) for sh in pi._shapes(p) for x, y in sh])
    return pads, pts


def rot_for(ref, side, num, want):
    """the quarter turn that points pad `num` (from the pads' middle) most nearly along `want`"""
    best = None
    for rot in (0.0, 90.0, 180.0, 270.0):
        pads, _ = _loc(ref, side, rot)
        mx = sum(v[0] for v in pads.values()) / len(pads)
        my = sum(v[1] for v in pads.values()) / len(pads)
        sc = (pads[num][0] - mx) * want[0] + (pads[num][1] - my) * want[1]
        if best is None or sc > best[0] + 1e-9:
            best = (sc, rot)
    return best[1]


def seat(ref, side, rot, s=None, y=None, s0=None, s1=None, y0=None, y1=None):
    """seat ref: s / y is its courtyard's middle, s0 / s1 / y0 / y1 one edge of the courtyard"""
    assert ref in parts and ref not in T, ref
    _, pts = _loc(ref, side, rot)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    ox = (s - (lo[0] + hi[0]) / 2) if s is not None else (s0 - lo[0]) if s0 is not None else (s1 - hi[0])
    oy = (y - (lo[1] + hi[1]) / 2) if y is not None else (y0 - lo[1]) if y0 is not None else (y1 - hi[1])
    T[ref] = [round(ox + SX, 4), round(oy, 4), rot, side]
    return ox + lo[0], ox + hi[0], oy + lo[1], oy + hi[1]


def pad(ref, num):
    x, y, rot, side = T[ref]
    px, py = _loc(ref, side, rot)[0][num]
    return x - SX + px, y + py


H2, V2 = 0.92, 0.46                               # an 0402's courtyard, half length and half width

# ------------------------------------------------------------------ per string
for i, y0 in enumerate(SY, 1):
    # the instrument's own: emitter on the string's line, a photodiode either side (elec/optical_board.py)
    seat("D%d" % i, "B", 90.0, s=0.0, y=y0)
    amp = "U%d" % (20 + i)
    seat(amp, "B", rot_for(amp, "B", "1", (-0.4, 1.0)), s0=SL + 0.30, y=y0)
    seat("Cd%d" % i, "B", rot_for("Cd%d" % i, "B", "1", (-1, 0)), s0=SL + 0.32, y=y0 - 3.66)
    for ch, sg in (("A", -1.0), ("B", 1.0)):
        n = "%d%s" % (i, ch)
        seat("PD" + n, "F", 0.0, s=notes["pd_optical_dx"] * -1.0, y=y0 + sg * notes["pd_offset"])
        seat("Cf" + n, "F", rot_for("Cf" + n, "F", "1", (1, 0)), s1=-2.41, y=y0 + sg * 1.91)
        seat("Rf" + n, "F", rot_for("Rf" + n, "F", "1", (1, 0)), s1=-2.41, y=y0 + sg * 2.85)
        yr = y0 + sg * 1.93
        _, e, _, _ = seat("Rd" + n, "F", rot_for("Rd" + n, "F", "2", (-1, 0)), s0=2.91, y=yr)
        _, e, _, _ = seat("Qd" + n, "F", rot_for("Qd" + n, "F", "3", (1, 0)), s0=e + G, y=yr)
        up = (0, 1.0 if pad("Qd" + n, "1")[1] > yr else -1.0)
        _, e, _, _ = seat("Rk" + n, "F", rot_for("Rk" + n, "F", "1", up), s0=e + G, y=yr)
        seat("Cg" + n, "F", rot_for("Cg" + n, "F", "1", up), s0=e + G, y=yr)
        # the gate's series resistor on top beside the gate capacitor it feeds (2026-12-03): the gate node is then
        # 1 mm long and the run across the board is the amplifier's driven output, which goes that way to its
        # converter capacitor anyway. Underneath beside the amplifier, the four gate nets of a pair each crossed
        # the whole cell and the cell would not route with the converter buses in it.
        seat("Rg" + n, "F", rot_for("Rg" + n, "F", "2", (1, 0)), s=7.99, y=y0 + sg * 0.5)
    q = "Q%d" % (10 + i)
    _, e, _, _ = seat(q, "F", rot_for(q, "F", "3", (-1, 0)), s0=2.93, y=y0 + 4.682)
    seat("R%d" % (10 + i), "F", rot_for("R%d" % (10 + i), "F", "1", (-1, 0)), s0=e + G, y=y0 + 4.682)

# ------------------------------------------------------------------ per converter (two strings)
ROW1 = 4.28                                       # the outer pads' vias then come up on the string's line, clear on top
SLOT_S = [1.67 + V2 + 0.93 * j for j in range(6)]
PIN = {"1": "1", "3": "2", "5": "3", "6": "24", "8": "19"}     # Cs<k><n> stands at this pin of its converter
for k in range(5):
    u = "U%d" % (14 + k)
    yc = (SY[2 * k] + SY[2 * k + 1]) / 2.0
    seat(u, "B", rot_for(u, "B", "2", (-1, 0)), s0=1.67, y=yc)
    kk = k + 1
    # the pocket between the pair's two emitters, at the analogue side: AREG and VREF, lying toward their pins
    for c, pin in (("Cs%d3" % kk, "2"), ("Cs%d5" % kk, "3")):
        other = "3" if pin == "2" else "2"
        seat(c, "B", rot_for(c, "B", "1", (1, 0)), s1=1.67 - G, y=yc + (0.47 if pad(u, pin)[1] > pad(u, other)[1] else -0.47))
    sb = 1.0 if pad(u, "9")[1] > yc else -1.0     # the input side (pins 7-12) faces this way
    # the input row stands ROW1 out from the chip (the eight pin tracks fan out to the 0.93 pitch in between),
    # the two behind it another 1.0 out (a row of via sites for the first row's outer pads)
    row = lambda sg, n: yc + sg * (ROW1 + n * (2 * H2 + 1.0))
    # the input side: six capacitors upright in pin order, the two corner pins' (6, 13) behind the row's ends
    six = sorted([("Cm%d1" % kk, "1", "7"), ("Ci%d2" % kk, "2", "8"), ("Cm%d2" % kk, "1", "9"), ("Ci%d3" % kk, "2", "10"),
                  ("Cm%d3" % kk, "1", "11"), ("Ci%d4" % kk, "2", "12")], key=lambda c: pad(u, c[2])[0])
    for (c, num, pin), s_ in zip(six, SLOT_S):
        seat(c, "B", rot_for(c, "B", num, (0, -sb)), s=s_, y=row(sb, 0))
    for c, num, pin in (("Ci%d1" % kk, "2", "6"), ("Cm%d4" % kk, "1", "13")):
        seat(c, "B", rot_for(c, "B", num, (0, -sb)), s=SLOT_S[0] if pad(u, pin)[0] < 4.29 else SLOT_S[5], y=row(sb, 1))
    # the far side (pins 19-24): AVDD and DREG at the analogue corner, IOVDD at the other end, and the middle
    # left open: the three audio-bus pins (21-23) get their vias there
    far = yc - sb * (2.62 + 0.03 + H2)
    seat("Cs%d1" % kk, "B", rot_for("Cs%d1" % kk, "B", "1", (0, sb)), s=SLOT_S[0], y=far)
    seat("Cs%d6" % kk, "B", rot_for("Cs%d6" % kk, "B", "1", (0, sb)), s=SLOT_S[1], y=far)
    seat("Cs%d8" % kk, "B", rot_for("Cs%d8" % kk, "B", "1", (0, sb)), s=SLOT_S[5], y=far)
    if k == 4:
        SB5 = sb

# the ballasts, underneath between the converters' cells (strings 2-9), and at the two ends
J = notes["j4_xy"]
BAL = 1.96
for k in range(4):
    yb = (SY[2 * k + 1] + SY[2 * k + 2]) / 2.0
    for ref, dy in (("R%d" % (2 * k + 2), 1.13), ("R%d" % (2 * k + 3), -1.13)):
        seat(ref, "B", rot_for(ref, "B", "2", (-1, 0)), s1=UR, y=yb + BAL + dy)     # off the input rows below them
# (string 1's ballast R1 is in the +Y end table, NORTH)
# (string 10's ballast R10 is seated after the expander, below: underneath beside it since 2026-12-09)
# the emitter rail's bulk, between two emitters where no converter's pocket is, level with the ballasts
seat("C11", "B", rot_for("C11", "B", "1", (1, 0)), s=0.0, y=(SY[1] + SY[2]) / 2.0)
seat("C12", "B", rot_for("C12", "B", "1", (1, 0)), s=0.0, y=(SY[5] + SY[6]) / 2.0)
# the expander, at the -Y end under the last converter (1.0 below its capacitors: a row of via sites for both),
# its three small parts upright beside it under the last emitter
assert SB5 > 0, "converter 5's input side faces the expander: its second row is in the way"
_, u3r, eb, _ = seat("U3", "B", 0.0, s0=2.3, y1=SY[9] + 4.682 - (2.62 + 0.03 + 2 * H2) - 1.0)
# (the expander's bypass C14 stays 5 mm from its supply pin: right under pin 21 it would stand on the strip the
# board's -Y end rests on, tried 2026-12-03; a port expander switching at audio-frame rates does not need better)
for ref, num, s_ in (("Rs11", "1", -0.92), ("C14", "1", 0.0), ("Cs19", "1", 0.92)):
    seat(ref, "B", rot_for(ref, "B", num, (0, 1)), s=s_, y1=SY[9] - 3.62)
# string 10's ballast: underneath, upright, +X of the expander in the lane the endplate's pocket opened (owner
# 2026-12-09: the endplate may be cut for underside parts). It was on top at the board's -Y end, where the lid's
# nut column now stands.
# string 10's ballast: in the -X / -Y corner beside the screw's slot (2026-12-09: beside the expander's +X pins it
# fenced in their escapes -- the ten enables leave that side for the +X strip)
seat("R10", "B", rot_for("R10", "B", "2", (0, 1)), s=-2.5, y=SY[9] - 7.9)
# rail probe pads on top, -X of the photodiodes between two strings
# (between two converters' pairs: at a pair's middle the pocket capacitors' ground via comes up there)
for ref, i in (("TP21", 1), ("TP22", 3), ("TP23", 5), ("TP24", 7), ("TP25", 9)):
    seat(ref, "F", 0.0, s=-3.67, y=SY[i - 1] + 4.682)

# ------------------------------------------------------------------ the +Y end, by hand
seat("J4", "B", 90.0, s=J[0] - SX, y=J[1])
NY = SY[0]
NORTH = json.load(open(os.path.join(HERE, os.environ.get("NORTH", "narrow_north.json")))) if os.path.exists(os.path.join(HERE, os.environ.get("NORTH", "narrow_north.json"))) else {}
for ref, (side, num, want, s_, dy) in NORTH.items():
    seat(ref, side, rot_for(ref, side, num, want), s=s_, y=NY + dy)

# SNAP (2026-12-09): the routed 8-layer board's own table (tools/prelay/narrow_snap.json, its frame) holds the
# cells' hand-nudged seats (0.03-0.06 mm off this plan). A part this plan puts within 0.1 mm of its seat there,
# same turn and face, takes that seat exactly, so that board's copper carries over to this outline unchanged.
_snap = os.path.join(HERE, "narrow_snap.json")
if os.path.exists(_snap) and not os.environ.get("NOSNAP"):
    SN = json.load(open(_snap))
    ddx, ddy = T["PD1A"][0] - SN["PD1A"][0], T["PD1A"][1] - SN["PD1A"][1]
    nsn = 0
    for r_, v in T.items():
        o = SN.get(r_)
        if o and o[2] == v[2] and o[3] == v[3] and abs(o[0] + ddx - v[0]) < 0.1 and abs(o[1] + ddy - v[1]) < 0.1:
            T[r_] = [round(o[0] + ddx, 4), round(o[1] + ddy, 4), v[2], v[3]]
            nsn += 1
    print("snapped %d parts to the routed board's seats (offset %.3f, %.3f); %d placed anew: %s" % (
        nsn, ddx, ddy, len(T) - nsn, " ".join(sorted(r_ for r_ in T if r_ not in SN or T[r_][:2] != [round(SN[r_][0] + ddx, 4), round(SN[r_][1] + ddy, 4)]))))

missing = sorted(set(parts) - set(T))
rules = [{"kind": "fixed", "ref": r_, "xy": v[:2], "rot": v[2], "hold": "physical"} for r_, v in T.items()]
turned = pi.mirror_back(parts, [r_ for r_, v in T.items() if v[3] == "B"])
hov = pi.hold_overlaps(rules, turned)
out = []
for r_, (x, y, rot, side) in T.items():
    _, pts = _loc(r_, side, rot)
    lo, hi = pts.min(axis=0) + (x, y), pts.max(axis=0) + (x, y)
    lim = (-HX + 0.3, (UR + SX) if side == "B" else HX - 0.3)
    if r_ == "J4":                                # its pads stay 0.6 inside the +X edge; the socket overhangs it
        lim = (-HX + 0.3, HX + 2.0)
    elif r_ in ("R10", "R1", "C10", "C9"):                                # the header is past the bearings: the endplate is cut for it (owner 2026-12-09)
        lim = (-HX + 0.3, HX - 0.3)
    if lo[0] < lim[0] - 1e-6 or hi[0] > lim[1] + 1e-6 or lo[1] < -HY + 0.3 or hi[1] > HY - 0.3:
        out.append("%s off its face: x %.2f..%.2f y %.2f..%.2f" % (r_, lo[0] - SX, hi[0] - SX, lo[1], hi[1]))
print("%d of %d parts seated; %d courtyard overlap(s); %d off the face" % (len(T), len(parts), len(hov), len(out)))
for l in (hov + out)[:int(os.environ.get("SHOW", 30))]:
    print("  ", l)
if missing:
    print("   not seated:", " ".join(missing))
if "--write" in sys.argv:
    assert not missing and not hov and not out, "the table is not clean: not written"
    json.dump(T, open(os.path.join(ROOT, "elec", "optical_board_placement.json"), "w"), indent=0, sort_keys=True)
    print("wrote elec/optical_board_placement.json")
if "--dump" in sys.argv:
    json.dump(T, open(sys.argv[sys.argv.index("--dump") + 1], "w"), indent=0, sort_keys=True)
