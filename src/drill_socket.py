"""CONCEPT (2026-12-01, not print-ready): the drill press's sled carrying the DRILL'S OWN CHUCK in ball bearings.

The hex-shank chuck wobbles on its own shank (user 12-01), and the bit runs true in the drill's chuck. So the
drill's keyless SLEEVE (42.5 tapering to 40.0 over 35, measured) sits in a printed tapered SOCKET that turns in
two 6810 bearings (50 x 65 x 7) in the sled's plate. The sleeve turns with the bit: the socket turns with it.

  SOCKET   one rigid piece. Its front 17 is a journal for the two bearings, with a tapered bore the sleeve
           wedges into (2.05 deg a side: a self-holding taper, feed pressure seats it). Its rear is six
           FINGERS round the sleeve's big end.
  RING     a pinch ring round the fingers: one M4, the drill cannot pull out of the taper on the way back.
  SPACER   a loose ring between the bearings' INNER races (so their outer races do not touch).
  RETAINER a ring screwed to the plate's rear face (3 x M4 x 10), a TPU ring under it on the rear bearing's
           OUTER race: squeezed 0.2, it pushes the outer races together and takes the play out of the pair.
  SLED     the plate (a pocket for the two bearings, a lip under the front one's outer race) and the two
           bushing housings as before. No rollers, no arm.

FRAME and the base: src.drill_press's. The base is NOT redrawn: with this sled the bit's tip sits 4.1
short of where the base expects it (the jaws' 28.7 of bit assumed), so the base's shelf moves back once the idea is accepted.

  python3.12 -m src.drill_socket          sizes and checks
"""
from __future__ import annotations

import cadquery as cq

from . import chuck as CH
from . import drill_press as P
from cadkit.bearings import PRINTED_PIN_OVER, ball_bearing
from cadkit.fasteners import HEAT_SET, M4 as _M4, clearance_cutter, counterbore_cutter, fitted_insert, fitted_insert_cutter

B, LAYER, AXIS_Z = P.B, P.LAYER, P.AXIS_Z
UP = P.UP_FRONT                              # the sled, the rings: print on their +X face
SOCKET_UP = (1.0, 0.0, 0.0)                  # the socket stands on its FINGERS (builds -X -> +X): printed 12-05 on its
                                             # +X face the shoulder was a flat 1.7 overhang and the journal's bed end
                                             # would not enter a bearing; this way up the journal's entry is the top

# ── the drill (user's calipers, 12-01) ──────────────────────────────────────────────────────
SLEEVE = (42.5, 40.0, 35.0)                  # the sleeve: big end, small end, length
JAW_TIP = 64.0                               # the closed jaws' tips in front of the sleeve's big end
NOSE = (22.0, 20.0)                          # GUESSED, drawn only: the nose's small end, its length
BODY_D, BODY_L = 55.0, 40.0                  # GUESSED, drawn only: the drill behind the sleeve

# ── the bearings ────────────────────────────────────────────────────────────────────────────
BRG = (65.0, 50.0, 7.0)                      # 6810-2RS: od, bore, width (x2)
RACE = 1.9                                   # a race's radial thickness (6810: about 1.9), what a face may bear on
SPACER_L = 3.0                               # between the inner races
JOURNAL_D = BRG[1] + 0.1                     # 50.1, GAUGED 12-05 (user): 50.1 an easy snug fit, 50.2 wants some force,
                                             # and the socket's own 17 long journal at 50.2 would not go on at all
POCKET_D = BRG[0] + 0.1                      # 65.1, GAUGED 12-05/07 (user): of 65.4 .. 65.0, 65.1 fits best; 65.5 and
                                             # up slide free. (An upright 65 hole prints near its drawn size, not 0.6 under)
LIP = 4 * LAYER                              # 1.6: the plate's lip under the front bearing's outer race
PLATE_T = LIP + 2 * BRG[2] + SPACER_L        # 18.6
SEAT0 = 2.0                                  # the socket's rear end in front of the sleeve's big end: 0.1 of
                                             # printed diameter moves the seat 1.4 along the taper
SHOULDER_D, SHOULDER_L = BRG[1] + 2 * RACE - 0.2, 4 * LAYER   # 53.6 x 1.6: on the rear inner race
FINGER_D, FINGERS, FINGER_SLIT = 48.0, 6, 2 * B
BORE_FIT = P.BORE_SHRINK                     # the taper's bore drawn this much over the sleeve: line to line printed

# ── the retainer, the pinch ring ────────────────────────────────────────────────────────────
RET_T, RET_CBORE = 10 * LAYER, 6 * LAYER     # 4.0 thick; the screws' heads sunk 2.4 (the pinch ring's lug passes)
RET_ID = SHOULDER_D + 2.4                    # 56.0
RET_R = POCKET_D / 2 + 2 * B + _M4.insert_pilot_d / 2   # the three screws off the axis
RET_DEG = (90.0, 210.0, 330.0)
PLATE_R = RET_R + _M4.insert_pilot_d / 2 + 2 * B
RET_OR = (BRG[0] + 0.6) / 2 + 2 * B          # 34.45: two beads outside the TPU's recess
RET_BOSS_D = P.STOP_HEAD_D + 0.8 + 4 * B     # 11.6: a round boss at each screw, two beads outside its head's recess (user, 12-07)
TPU = (BRG[0] - 0.2, BRG[0] - 2 * RACE, 1.6)         # the TPU ring: od, id, thick (eight 0.2 layers)
TPU_SQUEEZE = 0.4                            # its recess in the retainer is 1.2, three layers. Was 0.6 in 0.4, squeezed
                                             # 0.2: a first layer 0.1 off halved or lost the squeeze (user, 12-07)
RING_T = P.REAR_T                            # 8.8, the rear clamp's
RING_OD = FINGER_D + 2 * 5 * B               # 56
RING_LUG = (RING_OD / 2 - 1.0, RING_OD / 2 + 11.0)      # the lug, off the axis (the screw midway)


def xf(f: float = 0.0) -> float:
    return P.sled_front_retracted() + f


def sleeve_d(u: float) -> float:
    """The sleeve's diameter u in front of its big end."""
    return SLEEVE[0] - (SLEEVE[0] - SLEEVE[1]) * u / SLEEVE[2]


def drill(f: float = 0.0) -> list:
    xa = xf(f) - SLEEVE[2]
    s = P._cone_x(SLEEVE[0] / 2, SLEEVE[1] / 2, xa, xa + SLEEVE[2])
    x1 = xa + SLEEVE[2] + NOSE[1]
    s = s.union(P._cone_x(SLEEVE[1] / 2, NOSE[0] / 2, xa + SLEEVE[2], x1))
    s = s.union(P._cone_x(NOSE[0] / 2, 5.0, x1, xa + JAW_TIP))
    bit = P._cyl_x(CH.BIT_D, xa + JAW_TIP - 5, xa + JAW_TIP + CH.BIT_OUT)
    return [("drill_chuck", s), ("drill_bit", bit), ("drill_body", P._cyl_x(BODY_D, xa - BODY_L, xa - 1.0))]


def socket(f: float = 0.0) -> cq.Workplane:
    x1 = xf(f); xs = x1 - PLATE_T + LIP * 0          # the journal's front end: the plate's front face
    xs = x1 - LIP - 2 * BRG[2] - SPACER_L            # the rear bearing's rear face = the plate's rear face
    xa = x1 - SLEEVE[2]
    x0 = xa + SEAT0
    s = P._cyl_x(JOURNAL_D, xs, x1)
    s = s.union(P._cyl_x(SHOULDER_D, xs - SHOULDER_L, xs))
    s = s.union(P._cyl_x(FINGER_D, x0, xs - SHOULDER_L + 0.01))
    rise = (SHOULDER_D - FINGER_D) / 2                # under the shoulder as it prints: 45 degrees, not a flat ledge
    s = s.union(P._cone_x(FINGER_D / 2, SHOULDER_D / 2, xs - SHOULDER_L - rise, xs - SHOULDER_L + 0.01))
    s = s.cut(P._cyl_x(JOURNAL_D + 2, x1 - 2 * LAYER, x1 + 1).cut(                    # the journal's entry: a lead-in
        P._cone_x(JOURNAL_D / 2, JOURNAL_D / 2 - 2 * LAYER, x1 - 2 * LAYER, x1)))
    r = lambda x: (sleeve_d(x - xa) + BORE_FIT) / 2
    s = s.cut(P._cone_x(r(x0 - 1), r(x1 + 1), x0 - 1, x1 + 1))
    for k in range(FINGERS):                          # the slits: from the rear end to the shoulder
        s = s.cut(P._about_axis(P._box(x0 - 1, xs - SHOULDER_L, FINGER_D / 2 - 6, SHOULDER_D / 2 + 1,
                                       AXIS_Z - FINGER_SLIT / 2, AXIS_Z + FINGER_SLIT / 2), 30.0 + k * 360.0 / FINGERS))
    return s


def bearings(f: float = 0.0) -> list:
    x1 = xf(f) - LIP
    return [("dp_big_brg_0", ball_bearing(BRG, (x1 - BRG[2], 0, AXIS_Z), (1, 0, 0))),
            ("dp_big_brg_1", ball_bearing(BRG, (x1 - 2 * BRG[2] - SPACER_L, 0, AXIS_Z), (1, 0, 0)))]


def spacer(f: float = 0.0) -> cq.Workplane:
    x1 = xf(f) - LIP - BRG[2]
    return P._cyl_x(BRG[1] + 2 * RACE - 0.2, x1 - SPACER_L, x1).cut(P._cyl_x(JOURNAL_D + 0.4, x1 - SPACER_L - 1, x1 + 1))


def ret_sites(f: float = 0.0) -> list:
    return [P._polar(RET_R, d) for d in RET_DEG]


RET_UP = (1.0, 0.0, 0.0)     # the retainer prints on its REAR face, the heads' recesses on the bed (user, 12-07: on its
                             # front face the TPU ring's recess left a 4.8 wide ring hanging one layer over the bed)


def retainer(f: float = 0.0) -> cq.Workplane:
    xs = xf(f) - PLATE_T
    r = P._cyl_x(2 * RET_OR, xs - RET_T, xs)
    for y, z in ret_sites(f):
        r = r.union(P._cyl_x(RET_BOSS_D, xs - RET_T, xs, y, z))
    r = r.cut(P._cyl_x(RET_ID, xs - RET_T - 1, xs + 1))
    r = r.cut(P._cyl_x(BRG[0] + 0.6, xs - (TPU[2] - TPU_SQUEEZE), xs + 1))          # the TPU ring's recess
    for y, z in ret_sites(f):
        r = r.cut(counterbore_cutter(P.STOP_HEAD_D + 0.8, RET_CBORE, _M4.clr_d((1, 0, 0), RET_UP), RET_T,
                                     (xs - RET_T, y, z), (1, 0, 0), print_up=RET_UP, overshoot=1.0))
    return r


def tpu_ring(f: float = 0.0) -> cq.Workplane:
    """The ring as it sits, squeezed: tpu_print() with its pads pressed down to the recess's depth, the web on the
    bearing's race and the pads toward the retainer."""
    xs, h = xf(f) - PLATE_T, TPU[2] - TPU_SQUEEZE
    w = tpu_print().intersect(cq.Workplane("XY").circle(TPU[0]).extrude(h))
    return w.rotate((0, 0, 0), (0, 1, 0), -90).translate((xs, 0, P.AXIS_Z))


TPU_PADS, TPU_PAD_L, TPU_WEB = 6, 3.0, 0.8                 # the printed ring: a one-layer web carrying six short pads


def tpu_print() -> cq.Workplane:
    """The TPU ring AS PRINTED (flat, the bed at z = 0, 0.2 layers): a full ring one layer thick with six pads
    3 long standing to TPU[2] on it. A solid 0.6 ring squeezed 0.2 would take kilonewtons (356 mm2 at a third
    strain); six pads are 32 mm2, a few hundred newtons, and a print 0.05 thick or thin changes that little."""
    import math
    ro, ri = TPU[0] / 2, TPU[1] / 2
    ring = lambda h: cq.Workplane("XY").circle(ro).circle(ri).extrude(h)
    w, rm = ring(TPU_WEB), (ro + ri) / 2
    for k in range(TPU_PADS):
        a = 360.0 * k / TPU_PADS
        pad = (cq.Workplane("XY").box(ro - ri + 2, TPU_PAD_L, TPU[2], centered=(True, True, False))
               .translate((rm, 0, 0)).rotate((0, 0, 0), (0, 0, 1), a))
        w = w.union(pad.intersect(ring(TPU[2])))
    return w


def ring_pinch(f: float = 0.0) -> tuple:
    x0 = xf(f) - SLEEVE[2] + SEAT0
    return (x0 + RING_T / 2, 0.0, AXIS_Z + sum(RING_LUG) / 2), (0.0, -1.0, 0.0)


def pinch_ring(f: float = 0.0) -> cq.Workplane:
    """Drawn SHUT on the fingers (round); it prints open like the sled's other clamps (not drawn yet)."""
    x0 = xf(f) - SLEEVE[2] + SEAT0
    r = P._cyl_x(RING_OD, x0, x0 + RING_T)
    r = r.union(P._box(x0, x0 + RING_T, -P.PINCH_L / 2, P.PINCH_L / 2, AXIS_Z + RING_LUG[0], AXIS_Z + RING_LUG[1]))
    r = r.cut(P._cyl_x(FINGER_D, x0 - 1, x0 + RING_T + 1))
    r = r.cut(P._box(x0 - 1, x0 + RING_T + 1, -B, B, AXIS_Z + FINGER_D / 2 - 1, AXIS_Z + RING_LUG[1] + 1))
    c, shank = ring_pinch(f)
    cut = P._pinch_cut(c, shank, (1.0, 0.0, 0.0)).intersect(
        P._box(x0 + 2 * LAYER, x0 + RING_T - 2 * LAYER, -200, 200, -200, 400))
    return r.cut(cut)


def sled(f: float = 0.0) -> cq.Workplane:
    x1 = xf(f); xs = x1 - PLATE_T; xr = x1 - P.HOUSE_L
    zs = AXIS_Z - P.STOP_D
    s = P._cyl_x(2 * PLATE_R, xs, x1)
    s = s.union(P._box(xs, x1, -P.YR, P.YR, AXIS_Z - P.ARM_H, AXIS_Z + P.ARM_H))
    for sy in (1, -1):
        s = s.union(P._cyl_x(P.HOUSE_D, xr, x1, sy * P.YR))
        s = s.union(P._box(xr, x1, *sorted((sy * P.YR, sy * (P.YR + P.HOUSE_LUG_W))),
                           AXIS_Z - P.PINCH_L / 2, AXIS_Z + P.PINCH_L / 2))
    s = s.union(P._cyl_x(2 * P.STOP_PAD_R, x1 - P.STOP_PAD_L, x1, P.STOP_Y, zs))
    s = s.cut(P._cyl_x(POCKET_D, xs - 1, x1 - LIP))                                   # the bearings' pocket
    s = s.cut(P._cyl_x(BRG[0] - 2 * RACE - 0.6, xs, x1 + 1))                          # the lip: under the outer race only
    for y, z in ret_sites(f):
        s = s.cut(fitted_insert_cutter(_M4, (xs, y, z), (1, 0, 0), HEAT_SET, overshoot=1.0, print_up=UP))
        s = s.cut(clearance_cutter(_M4, (xs, y, z), (1, 0, 0), 10.0, print_up=UP))        # the screw's end past the insert
    for sy in (1, -1):
        s = s.cut(P._cyl_x(P.LM_BORE, xr - 1, x1 - P.LM_LIP, sy * P.YR))
        s = s.cut(P._cone_x(P.LM_BORE / 2 + P.LM_LEAD, P.LM_BORE / 2, xr - 0.01, xr + P.LM_LEAD, sy * P.YR))
        s = s.cut(P._cyl_x(P.ROD_D + 2.0, xr - 1, x1 + 1, sy * P.YR))
        s = s.cut(P._box(xr - 1, x1 + 1, *sorted((sy * P.YR, sy * (P.YR + P.HOUSE_LUG_W + 1))),
                         AXIS_Z - P.PINCH_W / 2, AXIS_Z + P.PINCH_W / 2))
    for _name, c, shank in P.pinch_sites(f):
        s = s.cut(P._pinch_cut(c, shank, UP))
    return s


PRINTED = ("dp_sled", "dp_socket", "dp_socket_ring", "dp_brg_spacer", "dp_retainer", "dp_tpu_ring", "dp_base")


def assembly(f: float = 0.0, setup: str = "end0") -> list:
    xs = xf(f) - PLATE_T
    out = [("dp_base", P.base()), ("dp_sled", sled(f)), ("dp_socket", socket(f)), ("dp_socket_ring", pinch_ring(f)),
           ("dp_brg_spacer", spacer(f)), ("dp_retainer", retainer(f)), ("dp_tpu_ring", tpu_ring(f))]
    out += bearings(f) + drill(f)
    out += [(f"dp_rod_{k}", r) for k, r in enumerate(P.rods())]
    out += [(f"dp_lm8uu_{k}", b) for k, b in enumerate(P.bushings(f))]
    for name, c, shank in P.pinch_sites(f):
        out += P._pinch_parts(name, c, shank)
    out += P._pinch_parts("ring", *ring_pinch(f))
    for k, (y, z) in enumerate(ret_sites(f)):
        out.append((f"dp_screw_ret_{k}", P._screw(10.0, (xs - RET_T + RET_CBORE, y, z), (1, 0, 0))))
        out.append((f"dp_insert_ret_{k}", fitted_insert(_M4, (xs, y, z), (1, 0, 0))))
    out += P.stop_parts(f) + P.base_hardware() + P.fixture(setup)
    return out


def print_plate(f: float = 0.0) -> list:
    """What is left to print in PETG-GF once the socket and its pinch ring are proven (user, 12-07): the sled, the
    retainer, the spacer. (name, solid, build direction, material). The base is the 608 build's, unchanged."""
    return [("dp_sled", sled(f), UP, "petg-gf"), ("dp_retainer", retainer(f), RET_UP, "petg-gf"),
            ("dp_brg_spacer", spacer(f), UP, "petg-gf")]


if __name__ == "__main__":
    import sys
    if "--queue" in sys.argv:
        from cadkit import print_queue as pq
        from cadkit.orientation import PrintOrientation as PO
        items = [(n, w, PO.from_build_dir(up, "src.drill_socket.UP"), m) for n, w, up, m in print_plate()]
        print("queued", pq.export_plate("dp_bearing_sled", items, by="branner",
                                        note="drill press, 6810 bearing sled: sled + retainer + spacer (pocket 65.1, journal 50.1)"))
        sys.exit(0)
    if "--queue-tpu" in sys.argv:
        from cadkit import print_queue as pq
        from cadkit.orientation import PrintOrientation as PO
        print("queued", pq.export_plate("dp_tpu_ring", [("dp_tpu_ring", tpu_print(), PO.from_build_dir((0, 0, 1), "src.drill_socket.tpu_print"), "tpu")],
                                        by="branner", note="drill press: the bearing's TPU ring, 0.2 layers, pads UP: a 0.8 web + six pads to 1.6"))
        sys.exit(0)
    parts = dict(assembly(0.0))
    for n in PRINTED[:-1]:
        bb = parts[n].val().BoundingBox()
        print(f"{n:16s} {parts[n].val().Volume() / 1000:6.1f} cm3  {len(parts[n].solids().vals())} solid  "
              f"{bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f}")
    xa = xf() - SLEEVE[2]
    print(f"plate {PLATE_T:.1f} thick, ring r {PLATE_R:.1f}; journal {JOURNAL_D}, pocket {POCKET_D}; "
          f"socket wall {(JOURNAL_D - sleeve_d(SLEEVE[2] - PLATE_T + LIP) - BORE_FIT) / 2:.2f} .. "
          f"{(JOURNAL_D - SLEEVE[1] - BORE_FIT) / 2:.2f}, fingers {(FINGER_D - sleeve_d(SEAT0) - BORE_FIT) / 2:.2f}")
    print(f"bit tip {xa + JAW_TIP + CH.BIT_OUT - P.X_METAL + P.BIT_GAP:+.1f} against where the base expects it")
    names = [n for n in parts if n.startswith(("dp_s", "dp_b", "dp_r", "dp_t", "dp_i", "dp_lm", "drill"))
             and not n.startswith("dp_base")]
    bad = 0
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = P._vol(parts[a], parts[b])
            if v > 0.05:
                bad += 1
                print(f"  OVERLAP {a} / {b}: {v:.1f} mm3")
    print("overlaps:", bad)
