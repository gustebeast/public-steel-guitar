# -*- coding: utf-8 -*-
"""THE SPRING JIG (file and part name: spring gauge): a printed U that sets each string's screw tip at assembly.

SHOP TOOL, not a part of the instrument. The frugal spring (user, 2026-11-24: McMaster 9664K27, 29
soft coils; direct_bench, THE FRUGAL SPRING) does not close solid anywhere near the travel, so the old
way of setting the screw's tip -- let the spring pull the nut until its coils close, then thread the
screw to the keyplate -- would put every nut ~45 past full raise. The gauge stands in for the closed
coils: a U round the spring from the plug's stop flange to the collar's, as long as that span is with
the nut at direct_bench.T_TIP (where the old stainless spring closed, so every screw length is kept).

USE (no string on): slide it over the spring FROM THE -Y SIDE, its open side toward +Y (the guide rod is on
+Y), let the spring pull the collar onto it, thread the screw in until its tip touches the keyplate's back
face, back it off SCREW_BACKOFF turns, clamp the collars, slide it off toward -Y. One serves every string.
IN THE INSTRUMENT the side is blocked by the next string or, on strings 8-10, a second rod: with the nut at
T_OPEN lower it open side down over the bare coils, turn it 90 deg, slide it along onto the plug.

A U, NOT A SADDLE (user, 2026-12-17: "it slips out of position"). Until then only a crown over the spring
reached the stop flanges: every contact was over 4.7 off the axis to ONE side, so the spring's pull, on the axis,
tipped it off. Now each end is two prongs, one over the axis and one under it, and their contact runs from the U's
back to past the axis (check(): the axis is inside it). The collar's grip wall carries the stack screws'
channel BUMPS at +-Y, outside the bore: one stands in the U's open side, the other in a NOTCH between the prongs.
The notch's floor stands 1.0 off the grip wall's end: ONLY THE PRONGS' ENDS TOUCH, on the two flanges.

PRINTED ON ITS BACK, the open side up: the legs are upright, the notch open to the bed.
"""
from __future__ import annotations

import cadquery as cq

from . import dimensions as D
from . import direct_bench as DB

GAUGE_CLR = 0.35                                   # round the grip walls
GAUGE_ID = DB.SLEEVE_OD + 2 * GAUGE_CLR            # ~19.98
GAUGE_WALL = 2.4                                   # three beads
GAUGE_OD = GAUGE_ID + 2 * GAUGE_WALL               # ~24.8
LEG = 4.8                                          # the legs run this far past the axis
# A LIGHT SNAP (user, 2026-12-17: "going a bit beyond 90 degrees and giving it a very light snap"): a lip inside
# each prong's end, SNAP a side narrower than the grip wall it passes; seated, it stands clear behind the wall's
# widest line. Only on the prongs (24 of the 90.7 long): along the whole leg it would be ~4x as stiff.
SNAP = 0.20
LIP_Y0 = 2.4                                       # where the lip starts, past the axis; 45 deg both ways
RELIEF_L = DB.SEAT_L + 1.0                         # the notch: a grip wall and a little
RELIEF_H = 4.7                                     # the bumps reach 4.2 either side of the axis (measured on collar_5)
BACK_CH = 3.4                                      # the back's corners, 45 deg
GAUGE_UP = (1.0, 0.0, 0.0)                         # builds -X -> +X: the floor (-X) on the bed, the open side up


def gauge_len() -> float:
    """Plug stop flange's +X face to the collar stop flange's -X face, the nut at T_TIP."""
    return DB.x_collar(DB.T_TIP)[1][0] - DB.x_plug(0)[1][1]


assert DB.STOP_D / 2 - GAUGE_ID / 2 >= 1.0, "under 1 mm of the stop flanges to bear on (~43 N: ~1 MPa)"
assert GAUGE_OD / 2 <= DB.GUIDE_R - DB.GUIDE_D / 2 - 0.5, "the U runs into a guide rod"
assert len({round(DB.x_plug(i)[1][1], 4) for i in range(DB.N)}) == 1, "the plugs differ: a gauge per string"


def body() -> cq.Workplane:
    """The U, the spring's axis along +Z from z 0 to gauge_len(), its back at -X and its open side at +X."""
    L, R, r = gauge_len(), GAUGE_OD / 2, GAUGE_ID / 2
    w = (cq.Workplane("XY").polyline([(-R, -R + BACK_CH), (-R + BACK_CH, -R), (LEG, -R), (LEG, R), (-R + BACK_CH, R),
                                      (-R, R - BACK_CH)]).close().extrude(L))
    w = w.cut(cq.Workplane("XY").moveTo(LEG + 1, -r).lineTo(0, -r).threePointArc((-r, 0), (0, r)).lineTo(LEG + 1, r)
              .close().extrude(L))
    for z0 in (-1.0, L - RELIEF_L):                 # the notch between the prongs, both ends
        w = w.cut(cq.Workplane("XY").box(R + 1, 2 * RELIEF_H, RELIEF_L + 1.0, centered=(False, True, False))
                  .translate((-R - 1, 0, z0)))
    h = DB.SLEEVE_OD / 2 - SNAP                     # the lip's inner face, off the axis
    d = r - h
    for z0 in (0.0, L - RELIEF_L):
        for s in (1, -1):
            w = w.union(cq.Workplane("XY", origin=(0, 0, z0)).polyline([
                (LIP_Y0, s * (r + 0.5)), (LIP_Y0, s * r), (LIP_Y0 + d, s * h), (LEG - d, s * h), (LEG, s * r),
                (LEG, s * (r + 0.5))]).close().extrude(RELIEF_L))
    return w


def placed(i: int, out: float = 0.0) -> cq.Workplane:
    """Where it is used on string i: plug's stop flange to collar's, on from the -Y side; `out` pulled off it."""
    return (body().rotate((0, 0, 0), (0, 1, 0), 90.0).rotate((0, 0, 0), (1, 0, 0), 90.0)
            .translate((DB.x_plug(i)[1][1], DB.y_of(i) - out, DB.za(i))))


def _vol(w) -> float:
    return sum(v.Volume() for v in w.vals() if hasattr(v, "Volume"))


def check(i: int = 5) -> bool:
    """On string i, the nut at T_TIP: it seats, it slides off toward -Y, and it bears all round the axis."""
    ps = {n: w for n, w in DB.string_parts(i, DB.T_TIP, raw=True) if not n.startswith(("motor", "string"))}
    ok = True
    for out in (0.0, 3.0, 8.0, 14.0, 20.0, 26.0):
        g = placed(i, out)
        hit = {n: round(v, 2) for n, v in ((n, _vol(g.intersect(w))) for n, w in ps.items()) if v > 1e-3}
        snap = 0.0 < out < 10.0                     # the lips ride over the grip walls here, SNAP a side
        ok &= not hit or (snap and all(n.startswith(("plug", "collar_%d" % i)) for n in hit))
        print("  pulled %4.1f: %s" % (out, hit or "clear"))
    for n, w in ps.items():
        if n.startswith(("plug", "collar_%d" % i)):
            q = placed(i).translate((-0.05 if n.startswith("plug") else 0.05, 0, 0)).intersect(w)
            bb = [v.BoundingBox() for v in q.solids().vals()]
            y, z = DB.y_of(i), DB.za(i)
            good = min(b.ymin for b in bb) < y - 1 and max(b.ymax for b in bb) > y + 1 and \
                min(b.zmin for b in bb) < z - 1 and max(b.zmax for b in bb) > z + 1
            ok &= good
            print("  bears on %s: %.1f mm2, y %.1f..%.1f z %.1f..%.1f off the axis%s" % (
                n, _vol(q) / 0.05, min(b.ymin for b in bb) - y, max(b.ymax for b in bb) - y,
                min(b.zmin for b in bb) - z, max(b.zmax for b in bb) - z, "" if good else "  <-- tips"))
    return ok


if __name__ == "__main__":
    b = body()
    print(f"{gauge_len():.2f} long, ID {GAUGE_ID:.2f}, {b.solids().size()} solid, valid {b.val().isValid()}")
    print("string 6:", "ok" if check() else "FAILS")
