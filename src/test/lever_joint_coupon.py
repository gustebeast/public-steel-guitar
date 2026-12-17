"""THE LEVER JOINT'S FIT COUPONS (user, 2026-12-17): "a set of short mortise and tenons aimed at narrowing down the
right joint size with minimal plastic. We can use that to inform a long version, then finally a multi joint version."

SET 4, THE MULTI JOINT: every wall two beads, the rails 8 apart, all that fitted: the standard lever's
six and the vertical lever's four, on 1.6 plates. Three pieces of the body's floor, six slots each, one clearance
each; every rails plate goes in every one. (Set 1 was one rail, which tilted; sets 2 and 3 were pairs, not printed.)

    strip 1    0.30 a side, NO corner cut off
    strip 2    0.35, ONE corner cut off
    strip 3    0.40, TWO corners cut off
    plate K    the knee levers' and pedals' six rails, built along them
    plate V    the vertical lever's four, built across them, each hook ending in one bead. It stands 32 tall on a 1.6
               edge, so a FIN off its back holds it up (user, 2026-12-17: Bambu gave it a large brim); a handle too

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

SLOT_C = (0.30, 0.35, 0.40)
LEN = 20.0                                   # along the slot
BASE = 1.6                                   # the rails' plate, and the floor over the slots: two beads
FLOOR = L.JOINT_H + BASE                     # 5.4: the body's floor
PITCH, N, N_VERT = 8.0, 6, 4                 # AS PRINTED. The lever's are 12 apart since (four and three): the same section
Y1 = L.JOINT_MID + L.JOINT_B + 2 * L.JOINT_LAYER    # the plates past their end rails, and the strips past their end slots:
Y0 = Y1 - 21 * L.JOINT_LAYER                        # whole layers under plate V's hooks' ends
SIDE = 2.4
FIN = (14.0, 1.6)                            # plate V's fin, off its back: at the bed, at the top. Two beads thick

ALONG = PO(((0, 1, 0), -90), "built along the slot, as the body and the standard housings are")
ACROSS = PO(((1, 0, 0), 90), "built across the rails, ramp first, as the vertical housing is")


def strip(c: float, corners: int) -> cq.Workplane:
    """Slot i at y = -i PITCH."""
    top, bot = L.JOINT_MID + L.JOINT_B + SIDE, L.JOINT_MID - L.JOINT_TOP_IN - L.JOINT_H - SIDE - (N - 1) * PITCH
    s = box_at(LEN, top - bot, FLOOR, x=LEN / 2, y=(top + bot) / 2, z=FLOOR / 2)
    for i in range(N):
        s = s.cut(L._joint_half(LEN + 2, True, c=c).translate((-1, -i * PITCH, -c)))
    for e, d in ((top, 1), (bot, -1))[:corners]:
        s = s.cut(cq.Workplane("YZ").polyline([(e, FLOOR - 2.4), (e + d, FLOOR - 2.4), (e + d, FLOOR + 1), (e - 2.4 * d, FLOOR + 1),
                                               (e - 2.4 * d, FLOOR)]).close().extrude(LEN))
    return s


def rails(vert: bool) -> cq.Workplane:
    n = N_VERT if vert else N
    w = box_at(LEN, Y1 - Y0 + (n - 1) * PITCH, BASE, x=LEN / 2, y=(Y0 + Y1 - (n - 1) * PITCH) / 2, z=-BASE / 2)
    for i in range(n):
        w = w.union(L._joint_half(LEN, False, not vert).translate((0, -i * PITCH, 0)))
    if vert:
        bed = Y0 - (n - 1) * PITCH
        w = w.union(cq.Workplane("YZ", origin=(LEN / 2 - 0.8, 0, 0)).polyline(
            [(bed, -BASE + 0.1), (bed, -BASE - FIN[0]), (Y1, -BASE - FIN[1]), (Y1, -BASE + 0.1)]).close().extrude(1.6))
    return w


def plate() -> list:
    return ([("joint_strip_%d_c%02d" % (i + 1, round(100 * c)), strip(c, i), ALONG, "petg-gf") for i, c in enumerate(SLOT_C)]
            + [("rails_k_six", rails(False), ALONG, "petg-gf"), ("rails_v_four", rails(True), ACROSS, "petg-gf")])


def check() -> bool:
    """Each rails plate in each strip: nothing shared, and the gap between them on the solids; caught when pulled off."""
    ok, parts = True, plate()
    for n, w, *_x in parts:
        v = w.val()
        ok &= v.isValid() and w.solids().size() == 1
        print("%-20s %5.2f cm3, %d solid, valid %s" % (n, v.Volume() / 1000, w.solids().size(), v.isValid()))
    for kind in (3, 4):
        for (n, s, *_x), c in zip(parts, SLOT_C):
            r = parts[kind][1].translate((0, 0, -c))
            vol = lambda q: sum(x.Volume() for x in s.intersect(q).vals() if hasattr(x, "Volume"))
            shared, gap, held = vol(r), s.val().distance(r.val()), vol(r.translate((0, 0, -1.0)))
            good = shared < 1e-6 and gap > c - 0.12 and held > 0.5
            ok &= good
            print("  %s in %s: shared %.3f mm3, least gap %.3f, pulled 1 off %.1f mm3%s"
                  % (parts[kind][0], n, shared, gap, held, "" if good else "  <-- "))
    return ok


if __name__ == "__main__":
    good = check()
    if "--queue" in sys.argv:
        assert good
        from cadkit import print_queue as Q
        print(Q.export_plate("lever-joint-4-multi", plate(), note="lever multi joint: strips 0.30 / 0.35 / 0.40 a side = 0 / 1 / 2 corners cut off"))
