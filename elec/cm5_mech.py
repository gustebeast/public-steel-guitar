"""THE CM5 ON THE OUTPUT (BRAIN) BOARD -- its mechanical reference, and the check that the
routed board still matches it.

    python3.12 elec/cm5_mech.py        # checks elec/geom/brain_board.geom.json

SOURCES. Raspberry Pi's own carrier, CM5IO (RP-008099-DD-1, CM5IO.kicad_pcb, footprint
`Raspberry-Pi-5-Compute-Module`), and the CM5 datasheet RP-008180-DS-7 section 4.1.1 / Fig. 4.
In the CM5IO footprint's frame (KiCad, y DOWN, origin on the pin-1-side hole):

    pins   1-100 (our J201): odd column x -2.04, even +1.04; pin 1 y -31.3 .. pin 99 y -11.7
    pins 101-200 (our J202): odd column x 31.96, even 35.04; same y range
    NPTH 2.7 (M2.5) holes at (0, 0), (33, 0), (0, -48), (33, -48)
    module 40 x 55, PCB 1.24 thick, holes 3.5 in from its edges; 1.5 mm DF40 stack

⚠ WHY THIS FILE EXISTS (2026-11-14). The merged board had both DF40s placed at 90 degrees from
numbers SCALED OFF FIG. 4 (34.4 apart): each connector's pin 1 sat at the wrong end with the
odd column on the wrong side -- every CM5 pin landed on a different net, and the module could
not have been fitted. Nothing checked it, because the placement was the only copy of the
geometry. The reference is now read off Raspberry Pi's own carrier, the board's placement
and its holes both come from here, and check() reads the ROUTED board back (geom.json pads by
number) so a later re-placement cannot regress it.

OUR FRAME: the brain board's board-centre frame (geom.json, y UP), component side up. The
CM5IO frame maps in with a y flip only (same component side -- a y flip is KiCad's y-down to
our y-up, not a mirror): ours = (HOLE0.x + x, HOLE0.y - y).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# the module's pin-1-side hole in the brain board's frame: the module sits 40 (x) by 55 (y)
# in the top-right corner, centre (67.0, 21.5).
# MOVED +12 IN X (user, 2026-11-29): the board was widened 16.9 toward +X on 11-19 and the module
# stayed at centre 55.0, leaving a 17 x 55 strip east of it with no part and no copper while the
# column between the H743 and the module was the board's tightest (router hot spot, no seat for
# the M18 pass gates). Its +X edge is now board x 87.0 = instrument -162.0: 4.5 clear of the UI
# clamp's -Y bar (ends at instrument -166.55), under the same ui_pcb edge it already sat under.
# ⚠ IN THE GEOM FRAME, which is the board's CENTRE (cadkit/kicad_geom.py), not the sheet's
# (KiCad - 100): the 11-19 widening moved the centre 8.45 toward +X, so the sheet's 50.5 is
# 42.05 here. (Until 2026-11-30 this held the sheet figure and check() failed by 8.45 mm on
# every pad while check_fit(), which measures from the holes, passed. The "board x" figures in
# the note above are sheet x.)
HOLE0 = (44.40, -2.5)          # 42.05 until the board's far end was trimmed 1.3 + 3.4 (2026-12-10): the frame's centre moved 2.35
HOLE_D = 2.7                    # CM5IO: MountingHole_2.7mm_M2.5_DIN965, NPTH
STANDOFF_H = 1.5                # the DF40 stack height: the module's underside above our top
STANDOFF_OD = 5.0               # M2.5 x 1.5 spacer (round, 5 OD); keep copper out from under it
HEAD_D = 4.5                    # the M2.5 screw's head: a SLOTTED cheese head (DIN 84) on the MODULE's side since 2026-12-10,
                                # its nut (5.0 across flats) behind the board: src/new_boards_view._cm5_hardware
MODULE = (40.0, 55.0)
MODULE_PCB_T = 1.24
TOL = 0.02

_REF_HOLES = ((0.0, 0.0), (33.0, 0.0), (0.0, -48.0), (33.0, -48.0))
# (ref, CM5 pin offset, odd-column x, even-column x) in the CM5IO frame
_COLS = (("J201", 0, -2.04, 1.04), ("J202", 100, 31.96, 35.04))
_Y1, _Y99 = -31.3, -11.7


def _ours(x, y, h0=None):
    h0 = h0 or HOLE0
    return (round(h0[0] + x, 4), round(h0[1] - y, 4))


def holes(h0=None):
    """The four module holes in our frame (h0: the pin-1-side hole, default HOLE0)."""
    return [_ours(x, y, h0) for x, y in _REF_HOLES]


def outline(h0=None):
    """The module's outline in our frame (x0, y0, x1, y1): the holes are 3.5 in from it."""
    xs = [h[0] for h in holes(h0)]
    ys = [h[1] for h in holes(h0)]
    return (min(xs) - 3.5, min(ys) - 3.5, max(xs) + 3.5, max(ys) + 3.5)


def pad_ref(ref, pad, h0=None):
    """Where pad `pad` (1..100) of J201 / J202 must be, in our frame."""
    _, _, xo, xe = next(c for c in _COLS if c[0] == ref)
    k = (pad - 1) // 2                                   # 0..49 along the row
    y = _Y1 + k * (_Y99 - _Y1) / 49.0
    return _ours(xo if pad % 2 else xe, y, h0)


def _geom_holes(geom):
    """[(cx, cy, d)] of geom.json's hole polygons."""
    out = []
    for poly in geom.get("holes", ()):
        cx = sum(p[0] for p in poly) / len(poly)
        cy = sum(p[1] for p in poly) / len(poly)
        out.append((cx, cy, 2.0 * sum(math.hypot(p[0] - cx, p[1] - cy) for p in poly) / len(poly)))
    return out


def measured_hole0(geom):
    """The pin-1-side hole AS THE BOARD HAS IT: the corner of the one set of four HOLE_D holes
    that forms CM5IO's 33 x 48 rectangle, or None. The module sits on these holes and these
    pads, whatever HOLE0 says -- the view poses the CM5 from here (see check_fit)."""
    hs = [(x, y) for x, y, d in _geom_holes(geom) if abs(d - HOLE_D) < 0.1]
    for hx, hy in hs:
        want = holes((hx, hy))
        if all(any(math.hypot(x - wx, y - wy) < 0.1 for x, y in hs) for wx, wy in want):
            return (hx, hy)
    return None


def check_fit(geom, tol=0.1):
    """(h0, [problems]): does a CM5 FIT this board -- the four holes as one CM5IO rectangle, and
    every DF40 pad on its CM5IO position RELATIVE TO THOSE HOLES (tol mm). This is the module's
    real seat whatever HOLE0 says; check() is the stricter one that also pins it to HOLE0."""
    h0 = measured_hole0(geom)
    if h0 is None:
        return None, ["no 33 x 48 mm rectangle of %.1f mm holes: the module has no seat" % HOLE_D]
    bad = []
    fps = {f["ref"]: f for f in geom["footprints"]}
    for ref, off, _, _ in _COLS:
        f = fps.get(ref)
        if f is None or f.get("side", "F") != "F":
            bad.append("%s %s" % (ref, "missing" if f is None else "on the back"))
            continue
        worst = max((math.hypot(f["pads"][str(n)][0] - pad_ref(ref, n, h0)[0],
                                f["pads"][str(n)][1] - pad_ref(ref, n, h0)[1]), n)
                    if str(n) in f["pads"] else (float("inf"), n) for n in range(1, 101))
        if worst[0] > tol:
            bad.append("%s pad %d (CM5 pin %d) is %.3f mm off its seat on the holes at (%.2f, %.2f)"
                       % (ref, worst[1], worst[1] + off, worst[0], h0[0], h0[1]))
    return h0, bad


def placement(ref):
    """(x, y, rot) for the intent: the connector's centre and KiCad rotation that put its
    pads on pad_ref() -- the DF40 footprint at 270 has pad 1 at (-1.54, +9.8) of its centre."""
    p1 = pad_ref(ref, 1)
    return (round(p1[0] + 1.54, 4), round(p1[1] - 9.8, 4), 270.0)


def cutouts():
    """BOARD_NOTES cutouts: the four NPTH holes, copper kept out from under the spacer (front)
    and the screw head (back)."""
    return [{"xy": list(h), "d": HOLE_D, "keepout_d": STANDOFF_OD, "head_d": STANDOFF_OD,
             "head_side": "both", "what": "CM5 M2.5 mount (CM5IO; %.1f mm spacer)" % STANDOFF_H}
            for h in holes()]


def check(geom):
    """[problems] for a geom.json dict: every DF40 pad on its CM5IO position, the four holes
    cut, and no other part's body under the module (the 1.5 mm stack leaves no room)."""
    bad = []
    fps = {f["ref"]: f for f in geom["footprints"]}
    for ref, off, _, _ in _COLS:
        f = fps.get(ref)
        if f is None:
            bad.append("%s missing" % ref)
            continue
        if f.get("side", "F") != "F":
            bad.append("%s on the back" % ref)
        for n in range(1, 101):
            got = f["pads"].get(str(n))
            want = pad_ref(ref, n)
            if got is None or math.hypot(got[0] - want[0], got[1] - want[1]) > TOL:
                bad.append("%s pad %d (CM5 pin %d) at %s, CM5IO puts it at %s"
                           % (ref, n, n + off, got, want))
                if len(bad) > 6:
                    return bad
    # geom.json holes are polygons: compare each one's centre and mean diameter
    have = []
    for poly in geom.get("holes", ()):
        cx = sum(p[0] for p in poly) / len(poly)
        cy = sum(p[1] for p in poly) / len(poly)
        have.append((cx, cy, 2.0 * sum(math.hypot(p[0] - cx, p[1] - cy) for p in poly) / len(poly)))
    for hx, hy in holes():
        if not any(math.hypot(cx - hx, cy - hy) < 0.05 and abs(d - HOLE_D) < 0.1
                   for cx, cy, d in have):
            bad.append("no %.1f hole at (%.2f, %.2f)" % (HOLE_D, hx, hy))
    x0, y0, x1, y1 = outline()
    for r, f in fps.items():
        if r in ("J201", "J202") or not f.get("fab") or f.get("side", "F") != "F":
            continue
        fx0, fx1, fy0, fy1 = f["fab"]
        if fx0 < x1 and fx1 > x0 and fy0 < y1 and fy1 > y0:
            bad.append("%s's body is under the CM5 (%.1f..%.1f, %.1f..%.1f)" % (r, fx0, fx1, fy0, fy1))
    return bad


def main(argv):
    p = argv[1] if len(argv) > 1 else os.path.join(HERE, "geom", "brain_board.geom.json")
    bad = check(json.load(open(p)))
    for b in bad:
        print("  CM5: " + b)
    print("cm5_mech: %s (%s)" % ("FAIL, %d" % len(bad) if bad else "ok", p))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
