"""THE LEVER JOINT'S FIT COUPONS (user, 2026-12-17): "a set of short mortise and tenons aimed at narrowing down the
right joint size with minimal plastic. We can use that to inform a long version, then finally a multi joint version."

SET 1, SHORT: one strip of the body's floor with five slots, SLOT_C apart in clearance, and TWO rails that each go in
all five -- lever_v2's rail is fixed and only the slot carries the clearance, so nothing has to be printed per step.

    strip      slots 1-5 = 0.25 0.30 0.35 0.40 0.45 a side; 1 is at the end with the CUT-OFF CORNER, and at +Y on the
               plate (the top of Bambu's view). Built along its slots, as the body is.
    rail K     the knee levers' and pedals': built along itself. The SHORT handle.
    rail V     the vertical lever's: built across itself, its hook ending in one bead. The TALL handle.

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

SLOT_C = (0.25, 0.30, 0.35, 0.40, 0.45)
LEN = 12.0                                   # along the slot
FLOOR = 4.8                                  # the body's floor
PITCH = 10.0
END = 5.4                                    # the strip past its end slots' centres
Y0, Y1 = L.JOINT_MID + L.JOINT_B - 18 * L.JOINT_LAYER, L.JOINT_MID + L.JOINT_B + 4 * L.JOINT_LAYER
#                                              a rail's handle, across: rail V's bed is whole layers under its hook's end
GRIP_K, GRIP_V = 5.6, 8.0                    # the handles, off the rail: how the two are told apart

ALONG = PO(((0, 1, 0), -90), "built along the slot, as the body and the standard housings are")
ACROSS = PO(((1, 0, 0), 90), "built across the rail, ramp first, as the vertical housing is")


def strip() -> cq.Workplane:
    w = 4 * PITCH + 2 * END
    s = box_at(LEN, w, FLOOR, x=LEN / 2, z=FLOOR / 2)
    for i, c in enumerate(SLOT_C):
        y = (2 - i) * PITCH
        s = s.cut(L._joint_half(LEN + 2, True, c=c).translate((-1, y, -c)))
    e = w / 2
    return s.cut(cq.Workplane("YZ").polyline([(e + 1, FLOOR - 1.0), (e + 1, FLOOR + 1), (e - 3.0, FLOOR + 1)]).close().extrude(LEN))


def rail(vert: bool) -> cq.Workplane:
    g = GRIP_V if vert else GRIP_K
    return box_at(LEN, Y1 - Y0, g, x=LEN / 2, y=(Y0 + Y1) / 2, z=-g / 2).union(L._joint_half(LEN, False, not vert))


def plate() -> list:
    return [("joint_strip", strip(), ALONG, "petg-gf"), ("rail_k_short_handle", rail(False), ALONG, "petg-gf"),
            ("rail_v_tall_handle", rail(True), ACROSS, "petg-gf")]


def check() -> bool:
    """Each rail in each slot: nothing shared, and the gap between them on the solids."""
    ok, s = True, strip()
    for n, w, *_x in plate():
        v = w.val()
        ok &= v.isValid() and w.solids().size() == 1
        print("%-20s %5.2f cm3, %d solid, valid %s" % (n, v.Volume() / 1000, w.solids().size(), v.isValid()))
    for kind in (False, True):
        for i, c in enumerate(SLOT_C):
            r = rail(kind).translate((0, (2 - i) * PITCH, -c))
            shared, gap = s.intersect(r).val(), s.val().distance(r.val())
            vol = shared.Volume() if shared else 0.0
            good = vol < 1e-6 and gap > c - 0.12
            ok &= good
            print("  rail %s in slot %d (%.2f): shared %.3f mm3, least gap %.3f%s" % ("KV"[kind], i + 1, c, vol, gap, "" if good else "  <-- "))
    return ok


if __name__ == "__main__":
    good = check()
    if "--queue" in sys.argv:
        assert good
        from cadkit import print_queue as Q
        print(Q.export_plate("lever-joint-1-short", plate(), note="lever joint fit, set 1: slots 1-5 = 0.25-0.45 a side, 1 at the cut corner"))
