"""THE LEVER JOINT'S FIT COUPONS (user, 2026-12-17): "a set of short mortise and tenons aimed at narrowing down the
right joint size with minimal plastic. We can use that to inform a long version, then finally a multi joint version."

SET 5, FULL NUMBER AND FULL LENGTH (user, 2026-12-17: "a new plate with the full number and full length joints. We can
just test the chassis size of the largest clearance from the previous plate"). lever_v2's joint as it stands: 0.40 a
side, the comb 12 apart with its lands' grooves, every rail each unit carries, at its own length.

    chassis    ONE piece of the body's floor, six slots: the comb is the same everywhere, so both plates go in it
    plate K    the knee levers' and pedals': four rails, 59 long (housing and cap), the board-side one 76.8
    plate V    the vertical lever's: across the unit, the cap's and three whole ones, then one in two cheek-long
               pieces and one in one. ONE CORNER CUT OFF.

Plate K goes in any four slots next to each other, plate V in all six. Each is as its real part prints (the chassis
and plate K along the slots, plate V across its rails), 0.8 nozzle, 0.4 layers, and stands on FINS off its back.
(Sets 1-4, the short ones, are in this file's history: single rails tilted; set 4 picked the clearance.)

    python3.12 -m src.test.lever_joint_coupon            check it
    python3.12 -m src.test.lever_joint_coupon --queue    .. and put the plate in step_files/
"""
import sys

import cadquery as cq

from cadkit.orientation import PrintOrientation as PO
from src import lever_v2 as L
from src.helpers import box_at

C = L.JOINT_C
PITCH = L.JOINT_PITCH
BASE = 2 * L.B                               # the rails' plates, and the floor over the slots: two beads
FLOOR = L.JOINT_H + BASE                     # 5.6: the body's floor
UNIT = L.X_FRONT - L.X_END                   # 76.8: a unit, end to front
N = len(L.JOINT_VERT_X) + 3                  # six: the vertical lever's places
LEN = UNIT + 1.2                             # the chassis, along its slots
SIDE = 2.4                                   # .. and past its end slots
FIN = (16.0, 1.6, 1.6)                       # a fin: off the back at the bed, at the top; thick

ALONG = PO(((0, 1, 0), -90), "built along the slot, as the body and the standard housings are")
ACROSS = PO(((1, 0, 0), 90), "built across the rails, ramp first, as the vertical housing is")


def _fins(w, ys, top: float, back: float, away: int, bed_x: bool = True, at=None) -> cq.Workplane:
    """Fins off the face z = `back`, toward `away` (+1/-1): for a part standing on x = 0 (ALONG), at each y of `ys`;
    or standing on y = `at[0]` up to `at[1]` (ACROSS), at each x of `ys`."""
    for q in ys:
        if bed_x:
            f = cq.Workplane("XZ", origin=(0, q + FIN[2] / 2, 0)).polyline(
                [(0, back - away * 0.1), (0, back + away * FIN[0]), (top, back + away * FIN[1]), (top, back - away * 0.1)]).close().extrude(FIN[2])
        else:
            f = cq.Workplane("YZ", origin=(q - FIN[2] / 2, 0, 0)).polyline(
                [(at[0], back - away * 0.1), (at[0], back + away * FIN[0]), (at[1], back + away * FIN[1]), (at[1], back - away * 0.1)]).close().extrude(FIN[2])
        w = w.union(f)
    return w


def chassis() -> cq.Workplane:
    """Slot i at y = -i PITCH, the hooks toward +Y."""
    top = L.JOINT_MID + L.JOINT_B + C + SIDE
    bot = L.JOINT_MID - L.JOINT_TOP_IN - L.JOINT_H - 2 * C - SIDE - (N - 1) * PITCH
    s = box_at(LEN, top - bot, FLOOR - C, x=LEN / 2, y=(top + bot) / 2, z=(FLOOR + C) / 2)
    for i in range(N):
        s = s.cut(L._joint_half(LEN + 2, True).translate((-1, -i * PITCH, 0)))
        if i:                                # its land's groove; the first's is off the piece
            s = s.cut(box_at(LEN + 2, L.LAND_W, 2 * (C + L.LAND_D), x=LEN / 2, y=-i * PITCH + L.LAND_Y))
    return _fins(s, (top - 12.0, bot + 12.0), LEN, FLOOR, 1)


def rails_k() -> cq.Workplane:
    """The standard unit's four, every one from the bed (x = 0, the unit's -X end), as on the cap and the housing."""
    n = len(L.JOINT_Y)
    y1, y0 = L.JOINT_MID + L.JOINT_B + 1.6, L.JOINT_MID - L.JOINT_H - 1.6 - (n - 1) * PITCH
    w = box_at(UNIT, y1 - y0, BASE, x=UNIT / 2, y=(y0 + y1) / 2, z=-BASE / 2)
    short = L.JOINT_X1 - L.X_END
    for i in range(n):
        ln = UNIT if i == n - 1 else short
        w = w.union(L._joint_half(ln, False).translate((0, -i * PITCH, 0)))
    return _fins(w, (y1 - 10.0, y0 + 10.0), UNIT, -BASE, -1)


def rails_v() -> cq.Workplane:
    """The vertical unit's, its front toward +Y: place 0 is the front cheek's one piece, 1 the two cheeks', 2-4 whole,
    5 the cap's."""
    wide, cheek = 2 * L.HOUS_HW, L.HOUS_HW - L.BAY_HW
    y1 = L.JOINT_MID + L.JOINT_B + (L.X_FRONT - (L.JOINT_VERT_X[-1] + 2 * PITCH + L.JOINT_MID + L.JOINT_B))
    y0 = y1 - UNIT
    w = box_at(wide, UNIT, BASE, x=wide / 2, y=(y0 + y1) / 2, z=-BASE / 2)
    r = lambda ln, x, i: L._joint_half(ln, False, False).translate((x, -i * PITCH, 0))
    for q in [r(cheek, 0, 0), r(cheek, 0, 1), r(cheek, wide - cheek, 1)] + [r(wide, 0, i) for i in (2, 3, 4, 5)]:
        w = w.union(q)
    w = w.cut(cq.Workplane("XY").polyline([(wide - 5, y1), (wide, y1), (wide, y1 - 5)]).close().extrude(-BASE))
    return _fins(w, (12.0, wide - 12.0), 0, -BASE, -1, bed_x=False, at=(y0, y1))


def plate() -> list:
    return [("joint_chassis_c40", chassis(), ALONG, "petg-gf"), ("rails_k_full", rails_k(), ALONG, "petg-gf"),
            ("rails_v_full_cut_corner", rails_v(), ACROSS, "petg-gf")]


def check() -> bool:
    """Each plate in the chassis, in each of its places: nothing shared, the gap, and caught when pulled off."""
    ok, parts = True, plate()
    for n, w, *_x in parts:
        v, b = w.val(), w.val().BoundingBox()
        ok &= v.isValid() and w.solids().size() == 1
        print("%-24s %5.2f cm3, %d solid, valid %s, %.1f x %.1f x %.1f" % (n, v.Volume() / 1000, w.solids().size(), v.isValid(), b.xlen, b.ylen, b.zlen))
    s = parts[0][1]
    vol = lambda q: sum(x.Volume() for x in s.intersect(q).vals() if hasattr(x, "Volume"))
    for name, w, places in ((parts[1][0], parts[1][1], range(N - len(L.JOINT_Y) + 1)), (parts[2][0], parts[2][1], (0,))):
        for k in places:
            r = w.translate((0.6, -k * PITCH, 0))
            shared, gap, held = vol(r), s.val().distance(r.val()), vol(r.translate((0, 0, -1.0)))
            good = shared < 1e-6 and gap > C - 0.12 and held > 0.5
            ok &= good
            print("  %s from slot %d: shared %.3f mm3, least gap %.3f, pulled 1 off %.1f mm3%s" % (name, k + 1, shared, gap, held, "" if good else "  <-- "))
    return ok


if __name__ == "__main__":
    good = check()
    if "--queue" in sys.argv:
        assert good
        from cadkit import print_queue as Q
        print(Q.export_plate("lever-joint-5-full", plate(), note="lever joint, full number and length at 0.40 a side: one chassis piece, plate K (four rails), plate V (cut corner)"))
