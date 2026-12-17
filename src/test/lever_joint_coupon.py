"""THE LEVER JOINT'S FIT COUPONS (user, 2026-12-17): "a set of short mortise and tenons aimed at narrowing down the
right joint size with minimal plastic. We can use that to inform a long version, then finally a multi joint version."

SET 3, THE LONG HOOK (lever_v2.JOINT_B 3.2, was 2.0), on set 2's pieces: TWO JOINTS AT ONCE. Set 1's single rails could not be judged: "they tilt too easily as a single" (user,
2026-12-17), "also there is unnecessary plastic on the base of the tenon. Just need 1.6mm". So each tenon part is a
1.6 plate with TWO rails SPAN apart, the standard lever's own spacing, and the strip of the body's floor has its
clearances TWICE, SPAN apart: wherever the plate goes in, both its rails are in slots of one clearance.

    strip      six slots, 1 2 3 1 2 3 = 0.25 0.35 0.45 a side; 1 is at the end with the CUT-OFF CORNER, and at +Y on
               the plate (the top of Bambu's view). Built along its slots, as the body is.
    plate K    the knee levers' and pedals' rails: built along them. SQUARE corners.
    plate V    the vertical lever's: built across them, each hook ending in one bead. One CORNER CUT OFF. (Its real
               rails stand 22 apart; here SPAN, so that one strip serves both.)

Each is as its real part prints, 0.8 nozzle, 0.4 layers. No relief for an elephant's foot:
the slicer takes the first layer in by itself, and a relief on top of that left the lips too thin to be laid.

    python3.12 -m src.test.lever_joint_coupon            check it
    python3.12 -m src.test.lever_joint_coupon --queue    .. and put the plate in step_files/
"""
import sys

import cadquery as cq

from cadkit.orientation import PrintOrientation as PO
from src import lever_v2 as L
from src.helpers import box_at

SLOT_C = (0.25, 0.35, 0.45)
LEN = 20.0                                   # along the slot: the other way a short joint tips
FLOOR = 4.8                                  # the body's floor
SPAN = 2 * L.JOINT_Y                         # 30: the standard lever's two rails
PITCH = SPAN / len(SLOT_C)
END = 6.0                                    # the strip past its end slots' centres
BASE = 1.6                                   # the tenons' plate: two beads
Y0, Y1 = L.JOINT_MID + L.JOINT_B - 21 * L.JOINT_LAYER, L.JOINT_MID + L.JOINT_B + 4 * L.JOINT_LAYER
#                                              the plate past its rails: plate V's bed is whole layers under its hooks' ends
CUT = 4.0                                    # plate V's corner

ALONG = PO(((0, 1, 0), -90), "built along the slot, as the body and the standard housings are")
ACROSS = PO(((1, 0, 0), 90), "built across the rails, ramp first, as the vertical housing is")


def _slot_y(i: int) -> float:
    return SPAN / 2 + PITCH - i * PITCH      # slot i of six, from +Y


def strip() -> cq.Workplane:
    n = 2 * len(SLOT_C)
    top, bot = _slot_y(0) + END, _slot_y(n - 1) - END
    s = box_at(LEN, top - bot, FLOOR, x=LEN / 2, y=(top + bot) / 2, z=FLOOR / 2)
    for i in range(n):
        c = SLOT_C[i % len(SLOT_C)]
        s = s.cut(L._joint_half(LEN + 2, True, c=c).translate((-1, _slot_y(i), -c)))
    return s.cut(cq.Workplane("YZ").polyline([(top + 1, FLOOR - 1.0), (top + 1, FLOOR + 1), (top - 3.0, FLOOR + 1)]).close().extrude(LEN))


def rails(vert: bool) -> cq.Workplane:
    """The plate with its two rails, the first at y = 0 and the second SPAN toward -Y."""
    w = box_at(LEN, Y1 - Y0 + SPAN, BASE, x=LEN / 2, y=(Y0 + Y1 - SPAN) / 2, z=-BASE / 2)
    if vert:                                 # at its top as it prints
        w = w.cut(cq.Workplane("XY").polyline([(LEN - CUT, Y1), (LEN, Y1), (LEN, Y1 - CUT)]).close().extrude(-BASE))
    r = L._joint_half(LEN, False, not vert)
    return w.union(r).union(r.translate((0, -SPAN, 0)))


def plate() -> list:
    return [("joint_strip_3", strip(), ALONG, "petg-gf"), ("rails_k_square_long_hook", rails(False), ALONG, "petg-gf"),
            ("rails_v_cut_corner_long_hook", rails(True), ACROSS, "petg-gf")]


def check() -> bool:
    """Each plate in each place: nothing shared, and the gap between them on the solids; caught when pulled off."""
    ok, s = True, strip()
    for n, w, *_x in plate():
        v = w.val()
        ok &= v.isValid() and w.solids().size() == 1
        print("%-20s %5.2f cm3, %d solid, valid %s" % (n, v.Volume() / 1000, w.solids().size(), v.isValid()))
    for kind in (False, True):
        for i, c in enumerate(SLOT_C):
            r = rails(kind).translate((0, _slot_y(i), -c))
            vol = lambda q: sum(x.Volume() for x in s.intersect(q).vals() if hasattr(x, "Volume"))
            shared, gap, held = vol(r), s.val().distance(r.val()), vol(r.translate((0, 0, -1.0)))
            good = shared < 1e-6 and gap > c - 0.12 and held > 0.5
            ok &= good
            print("  plate %s in %d (%.2f): shared %.3f mm3, least gap %.3f, pulled 1 off %.1f mm3%s"
                  % ("KV"[kind], i + 1, c, shared, gap, held, "" if good else "  <-- "))
    return ok


if __name__ == "__main__":
    good = check()
    if "--queue" in sys.argv:
        assert good
        from cadkit import print_queue as Q
        print(Q.export_plate("lever-joint-3-long-hook", plate(), note="lever joint fit, set 3: 3.2 hook, two rails at once; slots 1 2 3 1 2 3 = 0.25 0.35 0.45 a side, 1 at the cut corner"))
