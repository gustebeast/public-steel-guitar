# -*- coding: utf-8 -*-
"""SPRING THREAD COUPON (user 2026-11-29, the 9664K27 stock arrived): can the 1.6 mm spring be
threaded on the INSIDE (onto a post) and on the OUTSIDE (into a sleeve), printed with the 0.8 nozzle?

One piece per variant (user 11-29: less waste, faster), each on its own 2 mm round flange, the
instrument's own thread (direct_bench: R_COIL, GRIP_PITCH = the wire, GRIP_TURNS, 45 deg lead-ins,
one-turn groove cuts), in ONE STEP, coupons/spring_thread.step, as separate named pieces:

  post_NNN    a POST, groove = wire + 0.NN   (POST_CLRS: the plug/collar post)
  sleeve_NNN  a SLEEVE, groove = wire + 0.NN (SLEEVE_CLRS: the outer wall)

The ladders straddle the 11-17 bench fits (post +0.2 PCTG / +0.3 PETG-GF, sleeve +0.35 both). Print
the posts in both materials (each was set separately). 0.8 nozzle, flange down, no supports.

WHAT TO DO: screw a cut piece of the spring onto each post and into each sleeve until it bottoms on
the flange. REPORT per variant: went on by hand / took wrist strength / would not start; holds when
pulled hard by hand; comes back off; any crest shaved.
"""
from __future__ import annotations

import pathlib
import sys

import cadquery as cq

from .. import direct_bench as DB

OUT = pathlib.Path(__file__).resolve().parents[2] / "coupons"

POST_CLRS = (0.1, 0.2, 0.3, 0.4)               # PCTG collar +0.2, PETG-GF plug +0.3 (11-17)
SLEEVE_CLRS = (0.25, 0.35, 0.45)
BORE = 6.0                                      # the coupon's hole (no leadscrew): more wall in the posts
SLEEVE_OD = 24.0                                # 3 beads of 0.8 past the groove (the instrument's 22.45
                                                # leaves ~1.5: one 0.8 bead)
Z_FACE = -DB.SPRING_WIRE / 2                    # the flange's top: the spring bottoms here
Z_TOP = DB.SEAT_L - DB.GRIP_PITCH / 2           # the posts' / sleeves' free end (as the instrument's)


def _local(w: cq.Workplane) -> cq.Workplane:
    """Undo direct_bench._in_spring for string 0 at x0 = 0: back to the spring's frame (axis +Z)."""
    return w.translate((0, -DB.y_of(0), -DB.za(0))).rotate((0, 0, 0), (0, 1, 0), -90)


def post(clr: float, out: float = 0.0) -> cq.Workplane:
    """groove Ø wire + clr, its centre `out` outward of R_COIL (the whole post grows by out)."""
    return _local(DB._post(0, 0.0, 0.0, BORE, (DB.SPRING_WIRE + clr, out)))


def sleeve(clr: float) -> cq.Workplane:
    """direct_bench._sleeve_local with its groove clearance swapped in."""
    g = (DB.SPRING_WIRE + clr, 0.0)
    bore_r = DB.R_COIL + DB.groove_cusp(g) + g[1] + DB.CREST_FLAT
    body = DB._ring(bore_r, SLEEVE_OD / 2, Z_FACE, Z_TOP)
    body = DB._groove(body, 0.0, g, 1.0)
    r_c = DB.R_COIL + DB.groove_cusp(g) + g[1]
    r_f = DB.R_COIL + DB.SPRING_WIRE / 2 + DB.LEAD_PAST
    return body.cut(DB._lead_in(Z_TOP, -1.0, r_f, r_c))


POST_FLANGE_D = DB.SPRING_OD + 2 * 1.6          # the spring bottoms on it: 2 beads past its OD


def piece(inside: bool, clr: float, grow: float = 0.0) -> cq.Workplane:
    """One variant on its own round flange, a Ø6 hole through."""
    d = POST_FLANGE_D if inside else SLEEVE_OD
    out = cq.Workplane("XY").add(cq.Solid.makeCylinder(d / 2, DB.STOP_T, cq.Vector(0, 0, Z_FACE - DB.STOP_T)))
    out = out.union(post(clr, grow) if inside else sleeve(clr))
    out = out.cut(cq.Workplane("XY").add(cq.Solid.makeCylinder(BORE / 2, 40, cq.Vector(0, 0, -10))))
    out = out.translate((0, 0, -out.val().BoundingBox().zmin))     # flange on the bed
    assert out.val().isValid() and len(out.solids().vals()) == 1
    return out


def name(inside: bool, clr: float) -> str:
    return f"spring_thread_{'post' if inside else 'sleeve'}_{round(clr * 100):03d}"   # _020 = +0.20


def export():
    """ONE STEP, the pieces SEPARATE (user 11-29: "the single step was convenient", but one piece per
    variant: less waste, faster): an assembly, each piece named by its clearance, posts then sleeves
    in a row, 5 apart."""
    asm = cq.Assembly(name="spring_thread")
    x = 0.0
    for inside, clrs in ((True, POST_CLRS), (False, SLEEVE_CLRS)):
        for clr in clrs:
            w = piece(inside, clr)
            r = w.val().BoundingBox().xlen / 2
            x += r
            nm = name(inside, clr).replace("spring_thread_", "")
            asm.add(w, name=nm, loc=cq.Location(cq.Vector(x, 0, 0)))
            print(nm, f"{w.val().Volume() / 1000:.2f} cm3")
            x += r + 5.0
    out = OUT / "spring_thread.step"
    asm.save(str(out))
    print(out, f"{x - 5:.0f} long")


# ROUND 2 (user 11-29, PETG-GF, 0.8, 0.4 layers): post +0.10 "fit decently", +0.2..0.4 "way too loose";
# sleeve +0.35 "felt good". The groove cannot get narrower than the pitch (+0.0: no cusp left), so the
# post grows by moving the +0.10 groove OUTWARD: root, crests and lead-in all out by POST2_OUT.
POST2_CLR = 0.1
POST2_OUT = (0.05, 0.10, 0.15, 0.20, 0.25, 0.30)     # radius; the post's Ø grows twice that


def export_posts2():
    asm = cq.Assembly(name="spring_thread_posts2")
    x = 0.0
    for o in POST2_OUT:
        w = piece(True, POST2_CLR, o)
        r = w.val().BoundingBox().xlen / 2
        x += r
        nm = f"post_010_up{round(o * 100):02d}"       # up05 = the post +0.05 on its radius (+0.1 on Ø)
        asm.add(w, name=nm, loc=cq.Location(cq.Vector(x, 0, 0)))
        print(nm, f"{w.val().Volume() / 1000:.2f} cm3")
        x += r + 5.0
    out = OUT / "spring_thread_posts2.step"
    asm.save(str(out))
    print(out, f"{x - 5:.0f} long")


# ROUND 3 (user 11-29): post_010_up30 "good, don't want to go any larger" + sleeve_035 "felt good",
# now direct_bench's POST_GROOVE_C/_P and SLEEVE_GROOVE_C/_P. Both threads on ONE part, as the collar
# carries them (its stop flange, lip band, post and outer wall from direct_bench, string 0, t = 0):
#   COMBO SOLID   no cut-outs
#   COMBO COLLAR  the collar's stack channels: each channel, its insert pocket, the screw's hole through
#                 the lip, the post's split wedge + 45 deg edges in the grip, and the bumps outside the
#                 wall (direct_bench._stack_channels and _collar's bumps, as the instrument cuts them)
# Printed as the collar: COLLAR_UP, its +X face (the nut flange's side) on the bed.
def combo(cutouts: bool) -> cq.Workplane:
    i, t = 0, 0.0
    y, z = DB.y_of(i), DB.za(i)
    pb, (f0, f1), _ = DB.x_collar(t)
    x0, x1 = DB.spring_span(t, i)
    out = DB.cyl_x(DB.STOP_D, pb - f0, f0, y=y, z=z)
    out = out.union(DB._post(i, x0, x1 - x0 - DB.SEAT_GRIP, DB.SCREW_CLR))
    out = out.union(DB._wall_collar(i, t))
    x_lo = out.val().BoundingBox().xmin
    if cutouts:
        for a in DB.STACK_ANG:
            dy, dz = DB.at_ang(a, DB.STACK_R)
            bump = DB.cyl_x(DB.CH_D + 2 * DB.CH_SKIN, pb - x_lo, x_lo, y=y + dy, z=z + dz)
            out = out.union(bump.cut(DB.cyl_x(DB.SLEEVE_OD - 0.02, pb - x_lo + 2, x_lo - 1, y=y, z=z)))
    out = out.cut(DB.cyl_x(DB.SCREW_CLR, pb - x_lo + 2, x_lo - 1, y=y, z=z))
    if cutouts:
        out = DB._stack_channels(i, t, out, x_lo)
    # print pose: +X face down (COLLAR_UP), axis on Z at the origin
    out = out.translate((-pb, -y, -z)).rotate((0, 0, 0), (0, 1, 0), 90)
    out = out.translate((0, 0, -out.val().BoundingBox().zmin))
    assert out.val().isValid() and len(out.solids().vals()) == 1
    return out


def export_combo():
    asm = cq.Assembly(name="spring_thread_combo")
    x = 0.0
    for nm, cut in (("combo_solid", False), ("combo_collar", True)):
        w = combo(cut)
        bb = w.val().BoundingBox()
        x += -bb.xmin
        asm.add(w, name=nm, loc=cq.Location(cq.Vector(x, 0, 0)))
        print(nm, f"{w.val().Volume() / 1000:.2f} cm3", f"{bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f}")
        x += bb.xmax + 6.0
    out = OUT / "spring_thread_combo.step"
    asm.save(str(out))
    print(out)


# PCTG LADDERS (user 11-29: "test inner and outer thread for PCTG first based on our PETG-GF"), 0.05
# steps either side of the PETG-GF winners (post +0.1 groove 0.30 out; sleeve +0.35).
PCTG_POST_OUT = (0.20, 0.25, 0.30, 0.35, 0.40)
PCTG_SLEEVE_CLRS = (0.25, 0.30, 0.35, 0.40, 0.45)


def export_pctg():
    asm = cq.Assembly(name="spring_thread_pctg")
    rows = ([(f"post_010_up{round(o * 100):02d}", piece(True, 0.1, o)) for o in PCTG_POST_OUT],
            [(f"sleeve_{round(c * 100):03d}", piece(False, c)) for c in PCTG_SLEEVE_CLRS])
    for row, yr in zip(rows, (0.0, 30.0)):          # two rows: the bed takes ~235 (bambu-usable-bed)
        x = 0.0
        for nm, w in row:
            r = w.val().BoundingBox().xlen / 2
            x += r
            asm.add(w, name=nm, loc=cq.Location(cq.Vector(x, yr, 0)))
            print(nm, f"{w.val().Volume() / 1000:.2f} cm3")
            x += r + 5.0
        print("row", f"{x - 5:.0f} long")
    out = OUT / "spring_thread_pctg.step"
    asm.save(str(out))
    print(out)


if __name__ == "__main__":
    if "--pctg" in sys.argv:
        export_pctg()
    if "--combo" in sys.argv:
        export_combo()
    if "--export" in sys.argv:
        export()
    if "--posts2" in sys.argv:
        export_posts2()
