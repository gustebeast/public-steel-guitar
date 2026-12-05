# -*- coding: utf-8 -*-
"""THE SPRING GAUGE: a printed C that sets each string's screw tip at assembly.

SHOP TOOL, not a part of the instrument. The frugal spring (user, 2026-11-24: McMaster 9664K27, 29
soft coils; direct_bench, THE FRUGAL SPRING) does not close solid anywhere near the travel, so the old
way of setting the screw's tip -- let the spring pull the nut until its coils close, then thread the
screw to the keyplate -- would put every nut ~45 past full raise. The gauge stands in for the closed
coils: a C round the spring from the plug's stop flange to the collar's, as long as that span is with
the nut at direct_bench.T_TIP (where the old stainless spring closed, so every screw length is kept).

USE (no string on): slip the C over the spring sideways, let the spring pull the collar onto it,
thread the screw in until its tip touches the keyplate's back face, back it off SCREW_BACKOFF turns,
clamp the collars, slide the gauge off. One gauge serves every string (the plugs are all alike).

The C: GAUGE_ARC of a ring GAUGE_ID / GAUGE_OD, bearing on the two stop flanges' faces (Ø22.45) outside
the grip walls (direct_bench.SLEEVE_OD); its mouth is wider than those walls so it goes on from the
side. Ø GAUGE_OD stays clear of the guide rods (direct_bench.GUIDE_R less the rod's radius).

PRINTED ON ITS SIDE, MOUTH UP (user, 2026-12-03: standing on its end it is a 110 tall, 25 wide
tower that will not print reliably). Lying down, the C's outer round below its 45 deg points would
be an overhang: from those points it runs on as two 45 deg flats to a flat FLOOR at the round's
bottom (R_o (sqrt2 - 1) each side of the middle, ~10.3 wide), the floor on the bed. The bore's
lower half faces up; above the axis it is within 10 deg of vertical up to the C's tips.
"""
from __future__ import annotations

import math

import cadquery as cq

from . import dimensions as D
from . import direct_bench as DB

GAUGE_CLR = 0.35                                   # round the grip walls
GAUGE_ID = DB.SLEEVE_OD + 2 * GAUGE_CLR            # ~19.98
GAUGE_WALL = 2.4                                   # three beads
GAUGE_OD = GAUGE_ID + 2 * GAUGE_WALL               # ~24.8
GAUGE_ARC = 200.0                                  # deg of ring: the mouth's chord past the grip walls
# THE ENDS ARE RELIEVED AT THE SIDES (2026-12-04, found on the user's bench: the keyplate stopped ~10 from the
# endplate, not 16.5). The collar's grip wall carries the stack screws' two channel BUMPS at +-Y, its whole
# length, and they stand outside the gauge's bore: no C of more than half a turn can pass them, so the gauge
# stopped on their ends, a grip wall's length (9.6) short of the collar's stop flange. Over RELIEF_L at each end
# (both, so it cannot go on backwards) only the CROWN is left -- what is more than RELIEF_H over the axis, ~120
# deg of arc -- and that passes between the bumps onto the flange. USE IT MOUTH DOWN, saddled on the spring from
# above (toward the instrument's +Z), so the crown is between the bumps.
RELIEF_L = DB.SEAT_L + 1.0                         # 10.6: a grip wall and a little
RELIEF_H = 4.7                                     # the bumps reach 4.2 either side of the axis (measured on collar_5)
GAUGE_UP = (1.0, 0.0, 0.0)                         # builds -X -> +X: the floor (-X) on the bed, the mouth up


def gauge_len() -> float:
    """Plug stop flange's +X face to the collar stop flange's -X face, the nut at T_TIP."""
    return DB.x_collar(DB.T_TIP)[1][0] - DB.x_plug(0)[1][1]


def mouth() -> float:
    """The C's mouth, the chord across its open side."""
    return GAUGE_ID * math.sin(math.radians((360.0 - GAUGE_ARC) / 2.0))


assert mouth() >= DB.SLEEVE_OD + 0.2 or GAUGE_ARC <= 180.0, "the C will not go over the grip walls"
assert DB.STOP_D / 2 - GAUGE_ID / 2 >= 1.0, "under 1 mm of the stop flanges to bear on (~43 N: ~1 MPa)"
assert GAUGE_OD / 2 <= DB.GUIDE_R - DB.GUIDE_D / 2 - 0.5, "the C runs into a guide rod"
assert len({round(DB.x_plug(i)[1][1], 4) for i in range(DB.N)}) == 1, "the plugs differ: a gauge per string"


def body() -> cq.Workplane:
    """The C, its axis along +Z from z 0 to gauge_len()."""
    L = gauge_len()
    R = GAUGE_OD / 2
    c45 = R / math.sqrt(2.0)
    # the round, plus the 45 deg flats off its 45 deg points (toward -X) to the floor at x = -R
    flats = (cq.Workplane("XY").polyline([(0, 0), (-c45, c45), (-R * math.sqrt(2.0), 0), (-c45, -c45)])
             .close().extrude(L))
    floor = cq.Workplane("XY").box(2 * R + 2, 2 * R + 2, L + 2, centered=(False, True, False)).translate((-R, 0, -1))
    ring = (cq.Workplane("XY").circle(R).extrude(L).union(flats).intersect(floor)
            .cut(cq.Workplane("XY").circle(GAUGE_ID / 2).extrude(L + 2).translate((0, 0, -1))))
    half = (360.0 - GAUGE_ARC) / 2.0
    r = GAUGE_OD
    mouth_cut = (cq.Workplane("XY")
                 .polyline([(0, 0), (r * math.cos(math.radians(-half)), r * math.sin(math.radians(-half))),
                            (r * 1.5, 0), (r * math.cos(math.radians(half)), r * math.sin(math.radians(half)))])
                 .close().extrude(L + 2).translate((0, 0, -1)))
    w = ring.cut(mouth_cut)
    for z0 in (-1.0, L - RELIEF_L):                 # the relieved ends: everything but the crown (the floor's side)
        w = w.cut(cq.Workplane("XY").box(2 * R + 2, 2 * R + 2, RELIEF_L + 1.0, centered=(False, True, False))
                  .translate((-RELIEF_H, 0, z0)))
    return w


def placed(i: int) -> cq.Workplane:
    """The gauge where it is used on string i: plug's stop flange to collar's, mouth down (-Z)."""
    return (body().rotate((0, 0, 0), (0, 1, 0), 90.0)
            .translate((DB.x_plug(i)[1][1], DB.y_of(i), DB.za(i))))


def check(i: int = 5) -> float:
    """mm3 of the placed gauge inside string i's collar and plug, the nut at T_TIP: 0 or it does not seat."""
    v = 0.0
    g = placed(i)
    for nm, w in DB.string_parts(i, DB.T_TIP, raw=True):
        if nm.startswith(("collar", "plug")):
            v += sum(q.Volume() for q in g.intersect(w).vals() if hasattr(q, "Volume"))
    return v


if __name__ == "__main__":
    print(f"gauge {gauge_len():.2f} long, ID {GAUGE_ID:.2f}, OD {GAUGE_OD:.2f}, mouth {mouth():.2f}")
    print(f"placed on string 6: {check():.2f} mm3 inside the collar and plug (0 = it seats)")
