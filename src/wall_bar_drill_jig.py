# -*- coding: utf-8 -*-
"""THE WALL BAR DRILL JIGS: the holes in the hot-rolled wall bars, set off the bar's own edges.

SHOP TOOLS, not parts of the instrument. The wall bars are bought cut to length (user, 2026-11-24:
Metals Depot 1/4 x 3-1/2 A-36 at direct_bench.bar_order_l, +-1/16), so every hole is ours, and
the clamp plan (direct_bench.kh_x) needs them set off two datums:

  the +X END     the anchor's holes are measured from it, so the bar sits in the body with its
                 +X gap exactly EP_GAP and the nut end takes the cut's whole +-1/16;
  the BOTTOM     the bar sits on its channel's floor (a wide bar's extra rises), so every height is
  EDGE           measured up from it.

Two parts, each with its guide bores printed along the build (round, not teardrops):

  PLATE    lies on a face of the bar, its STOP on the +X end face and its LIP under the bottom
           edge; four Ø3.3 bores (the M4 tap drill) 10 long at the anchor's screws
           (direct_bench._anchor_screw_z). PRINTS FACE DOWN, the stop and lip standing up.
  END CAP  slides over a bar end: a slot round the bar's thickness, its floor under the bottom
           edge, its back on the end face; two Ø2.5 bores (the M3 tap drill) 20 long, centred
           on the bar's thickness when the MARKED wall of the slot is held on the bar's face.
           The same cap does both ends (the end holes are at the same heights). PRINTS STANDING
           ON ITS BACK (the face the bores enter), slot up.

USE: mark each bar's +X END and BOTTOM edge before drilling, and keep them that way into the
body. Plate: bar flat on the drill press table, plate on it pushed onto the end and the edge,
clamped; drill 3.3 through, tap M4. End cap: bar in the vise, cap on, marked wall held to the
face; drill 2.5 to the depth (direct_bench._wall_bar), tap M3. Oil, slow, clear chips.
"""
from __future__ import annotations

import cadquery as cq

from . import dimensions as D
from . import direct_bench as DB

B = D.BEAD
BIT_ANCHOR, BIT_END = 3.3, 2.5                   # the M4 and M3 tap drills
# drawn bore - bit, on the diameter: pin_drill_jig's measured +0.6 on the 1/8 bit (PETG-GF, 0.8
# nozzle, printed along the bore) carried to the 3.3; the 2.5 a little looser, since small holes
# lose more of themselves (its 1/16 at +0.6 was too tight)
BORE_EXTRA = {BIT_ANCHOR: 0.6, BIT_END: 0.8}

PLATE_T = 10.0                                   # the anchor bores' guide length
LIP = 4.0                                        # stop and lip stand this far past the face: under
                                                 # the bar's thickness, so they clear the table
assert LIP < DB.BAR_T - 1.0
MARGIN = 12.0                                    # plate past the last hole, -X
STOP_T = 4 * B

CAP_GUIDE = 20.0                                 # the end bores' guide length
CAP_SLEEVE = 30.0                                # the slot runs this far along the bar: square on it
CAP_WALL = 4 * B
CAP_SLOT = DB.BAR_T + DB.BAR_T_OVER + 0.4        # round the thickest bar, loose
CAP_TOP = 4.0                                    # over the highest end hole's bore


def _box(x0, x1, y0, y1, z0, z1) -> cq.Workplane:
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def anchor_holes() -> tuple:
    """(x from the +X end, negative; z up from the bottom edge) of each anchor screw."""
    dx = DB.ANCHOR[1] + DB.ANCHOR_SCREW_DX - DB.ep_x()["bar_end"]
    return tuple((dx, z - DB.BAR_Z[0]) for z in DB._anchor_screw_z())


def end_holes() -> tuple:
    """z up from the bottom edge of each end hole."""
    return tuple(z - DB.BAR_Z[0] for z in DB.EP_SCREW_Z)


# The bar's frame for both: its +X end face at x = 0 (the bar runs -X), the face the plate lies
# on at y = 0 (the bar is y >= 0), its bottom edge at z = 0.

def plate() -> cq.Workplane:
    hs = anchor_holes()
    x0 = min(x for x, _ in hs) - MARGIN
    z1 = max(z for _, z in hs) + MARGIN
    p = _box(x0, STOP_T, -PLATE_T, 0.0, -STOP_T, z1)
    p = p.union(_box(0.0, STOP_T, -PLATE_T, LIP, -STOP_T, z1))          # the stop, on the end face
    p = p.union(_box(x0, STOP_T, -PLATE_T, LIP, -STOP_T, 0.0))          # the lip, under the edge
    for x, z in hs:
        p = p.cut(cq.Workplane("XZ").circle((BIT_ANCHOR + BORE_EXTRA[BIT_ANCHOR]) / 2)
                  .extrude(-(PLATE_T + LIP + 2)).translate((x, -PLATE_T - 1, z)))
    return p


def end_cap() -> cq.Workplane:
    zs = end_holes()
    z1 = max(zs) + CAP_TOP + (BIT_END + BORE_EXTRA[BIT_END]) / 2
    y0, y1 = -CAP_WALL, CAP_SLOT + CAP_WALL
    c = _box(-CAP_SLEEVE, CAP_GUIDE, y0, y1, -CAP_WALL, z1)
    c = c.cut(_box(-CAP_SLEEVE - 1, 0.0, 0.0, CAP_SLOT, 0.0, z1 + 1))   # the slot: floor at z 0
    for z in zs:                                                         # bores centred on the
        c = c.cut(cq.Workplane("YZ").circle((BIT_END + BORE_EXTRA[BIT_END]) / 2)   # nominal bar
                  .extrude(CAP_GUIDE + 2).translate((-1, DB.BAR_T / 2, z)))      # off the y = 0 wall
    # the MARK: a groove down the outside of the reference wall (y = 0's), hold it to the bar's face
    c = c.cut(_box(-CAP_SLEEVE - 1, CAP_GUIDE + 1, y0 - 1, y0 + B, z1 - 6.0, z1 + 1))
    return c


def print_pose(nm: str) -> cq.Workplane:
    """+Z up as printed: the plate face down (y -> -z), the cap on its back (+x -> -z)."""
    if nm == "plate":
        w = plate().rotate((0, 0, 0), (1, 0, 0), 90)       # y -> z: the y = -PLATE_T face lowest
    else:
        w = end_cap().rotate((0, 0, 0), (0, 1, 0), 90)     # x -> -z: the bores' entry face lowest
    return w.translate((0, 0, -w.val().BoundingBox().zmin))


_bb = plate().val().BoundingBox()
assert max(_bb.xlen, _bb.zlen) <= 230.0, "the plate is past the usable bed"


if __name__ == "__main__":
    print("anchor holes (x off +X end, z off bottom):", [(round(x, 2), round(z, 2)) for x, z in anchor_holes()])
    print("end holes z:", [round(z, 2) for z in end_holes()])
    for nm in ("plate", "cap"):
        b = print_pose(nm).val().BoundingBox()
        print(nm, f"{b.xlen:.1f} x {b.ylen:.1f} x {b.zlen:.1f}", f"zmin {b.zmin:.2f}")
