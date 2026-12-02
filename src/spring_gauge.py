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
side. Ø GAUGE_OD stays clear of the guide rods (direct_bench.GUIDE_R less the rod's radius). PRINTED
STANDING ON ONE END (+Z = the spring's axis): a straight C prism, nothing overhangs.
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
    ring = (cq.Workplane("XY").circle(GAUGE_OD / 2).circle(GAUGE_ID / 2).extrude(L))
    half = (360.0 - GAUGE_ARC) / 2.0
    r = GAUGE_OD
    mouth_cut = (cq.Workplane("XY")
                 .polyline([(0, 0), (r * math.cos(math.radians(-half)), r * math.sin(math.radians(-half))),
                            (r * 1.5, 0), (r * math.cos(math.radians(half)), r * math.sin(math.radians(half)))])
                 .close().extrude(L + 2).translate((0, 0, -1)))
    return ring.cut(mouth_cut)


if __name__ == "__main__":
    print(f"gauge {gauge_len():.2f} long, ID {GAUGE_ID:.2f}, OD {GAUGE_OD:.2f}, mouth {mouth():.2f}")
