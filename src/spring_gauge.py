# -*- coding: utf-8 -*-
"""THE SPRING JIG (file and part name: spring gauge): a printed saddle that sets each string's screw tip at assembly.

SHOP TOOL, not a part of the instrument. The frugal spring (user, 2026-11-24: McMaster 9664K27, 29
soft coils; direct_bench, THE FRUGAL SPRING) does not close solid anywhere near the travel, so the old
way of setting the screw's tip -- let the spring pull the nut until its coils close, then thread the
screw to the keyplate -- would put every nut ~45 past full raise. The gauge stands in for the closed
coils: a saddle on the spring from the plug's grip to the collar's, as long as that span is with
the nut at direct_bench.T_TIP (where the old stainless spring closed, so every screw length is kept).

USE (no string on): pull the collar back, push it straight DOWN (-Z) over the bare coils, open side down, until it
clicks; let the spring pull the collar onto it, thread the screw in until its tip touches the keyplate's back
face, back it off SCREW_BACKOFF turns, clamp the collars, pull it off upward. One serves every string.
IN THE INSTRUMENT the row above blocks the way down: fit the bottom row first (strings 3 6 9), then 2 5 8, then
1 4 7 10 (every string's parts checked against the way up, 2026-12-17).

A SADDLE BETWEEN THE GRIPS (user, 2026-12-17: "would it work to install it from +z ... easier to get into place").
It bears on the ENDS OF THE TWO GRIP WALLS and reaches no further: the collar's grip has the stack screws' bumps at
+-Y, which stopped every jig that came down over it (12-04, and the one on from -Y earlier the same day). Its
contact runs from its back to past the axis, so the spring cannot tip it off as it did the 12-04 crown (check()).
The grip ends are the same on parts from before and after the single OD: it fits both.

PRINTED ON ITS BACK, the open side up: the legs are upright.
"""
from __future__ import annotations

import math

import cadquery as cq

from . import dimensions as D
from . import direct_bench as DB

GAUGE_ID = 16.4                                    # 0.26 clear of the coils (15.88); the grips' ends run 16.5 to 19.3
GAUGE_WALL = 2 * D.BEAD                            # 1.6: covers the grip's end, and springs open for the snap
GAUGE_OD = GAUGE_ID + 2 * GAUGE_WALL               # 19.6
LEG = 4.8                                          # the legs run this far past the axis
# A LIGHT SNAP (user, 2026-12-17: "giving it a very light snap"): a lip inside each leg's end, SNAP a side narrower
# than the coils it passes; seated, it stands clear under their widest line
SNAP = 0.15
LIP_Y0 = 2.4                                       # where the lip starts, past the axis; 45 deg both ways
FLOOR_HW = 5.0                                     # the back's flat, on the bed; 45 deg flats up to the round
GAUGE_UP = (1.0, 0.0, 0.0)                         # builds -X -> +X: the floor (-X) on the bed, the open side up


def gauge_len() -> float:
    """The plug's grip's end to the collar's, the nut at T_TIP."""
    return DB.x_collar(DB.T_TIP)[1][0] - DB.x_plug(0)[1][1] - 2 * DB.SEAT_L


assert GAUGE_OD >= DB.SLEEVE_OD and (DB.SLEEVE_OD - GAUGE_ID) / 2 >= 1.2, "the grips' ends are not covered"
assert len({round(DB.x_plug(i)[1][1], 4) for i in range(DB.N)}) == 1, "the plugs differ: a gauge per string"


def body() -> cq.Workplane:
    """The saddle, the spring's axis along +Z from z 0 to gauge_len(), its back at -X and its open side at +X."""
    L, R, r = gauge_len(), GAUGE_OD / 2, GAUGE_ID / 2
    c = R / math.sqrt(2.0)                           # the round's 45 deg points; flats from there to the back
    w = (cq.Workplane("XY").polyline([(-R, -FLOOR_HW), (-R, FLOOR_HW), (-R + (c - FLOOR_HW), c), (-c, c), (0, 0), (-c, -c),
                                      (-R + (c - FLOOR_HW), -c)]).close().extrude(L))
    w = w.union(cq.Workplane("XY").circle(R).extrude(L).intersect(
        cq.Workplane("XY").box(R, 2 * R, L, centered=(False, True, False)).translate((-R, 0, 0))))
    w = w.union(cq.Workplane("XY").box(LEG, 2 * R, L, centered=(False, True, False)))
    w = w.cut(cq.Workplane("XY").moveTo(LEG + 1, -r).lineTo(0, -r).threePointArc((-r, 0), (0, r)).lineTo(LEG + 1, r)
              .close().extrude(L))
    h = DB.SPRING_OD / 2 - SNAP                      # the lip's inner face, off the axis
    d = r - h
    for s in (1, -1):
        w = w.union(cq.Workplane("XY").polyline([
            (LIP_Y0, s * (r + 0.5)), (LIP_Y0, s * r), (LIP_Y0 + d, s * h), (LEG - d, s * h), (LEG, s * r),
            (LEG, s * (r + 0.5))]).close().extrude(L))
    return w


def placed(i: int, up: float = 0.0) -> cq.Workplane:
    """Where it is used on string i: between the two grips, open side down; `up` lifted off it."""
    return (body().rotate((0, 0, 0), (0, 1, 0), 90.0)
            .translate((DB.x_plug(i)[2][1], DB.y_of(i), DB.za(i) + up)))


def _vol(w) -> float:
    return sum(v.Volume() for v in w.vals() if hasattr(v, "Volume"))


def check(i: int = 5) -> bool:
    """On string i, the nut at T_TIP: it seats, it lifts straight off, and it bears all round the axis. (The spring
    is a tube in the model: the lips pass it with SNAP a side to spare short of the click.)"""
    ps = {n: w for n, w in DB.string_parts(i, DB.T_TIP, raw=True) if not n.startswith(("motor", "string"))}
    ok = True
    for up in (0.0, 4.0, 8.0, 14.0, 20.0, 26.0):
        g = placed(i, up)
        hit = {n: round(v, 2) for n, v in ((n, _vol(g.intersect(w))) for n, w in ps.items()) if v > 1e-3}
        ok &= not hit or (0.0 < up < 10.0 and set(hit) == {"spring_%d" % i})
        print("  up %4.1f: %s" % (up, hit or "clear"))
    y, z = DB.y_of(i), DB.za(i)
    for n, side in (("plug_%d" % i, -1), ("collar_%d" % i, 1)):
        q = placed(i).translate((0.05 * side, 0, 0)).intersect(ps[n])
        bb = [v.BoundingBox() for v in q.solids().vals()]
        good = bool(bb) and min(b.ymin for b in bb) < y - 1 and max(b.ymax for b in bb) > y + 1 and \
            min(b.zmin for b in bb) < z - 1 and max(b.zmax for b in bb) > z + 1
        ok &= good
        print("  bears on %s: %s%s" % (n, "%.1f mm2, y %.1f..%.1f z %.1f..%.1f off the axis" % (
            _vol(q) / 0.05, min(b.ymin for b in bb) - y, max(b.ymax for b in bb) - y,
            min(b.zmin for b in bb) - z, max(b.zmax for b in bb) - z) if bb else "no contact", "" if good else "  <-- tips"))
    return ok


if __name__ == "__main__":
    b = body()
    print(f"{gauge_len():.2f} long, ID {GAUGE_ID:.2f}, {b.solids().size()} solid, valid {b.val().isValid()}")
    print("string 6:", "ok" if check() else "FAILS")
