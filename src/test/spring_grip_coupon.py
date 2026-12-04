# -*- coding: utf-8 -*-
"""SPRING GRIP COUPON: does the frugal 1.6 mm spring hold in the printed grip?

The frugal spring (user, 2026-11-24: McMaster 9664K27, 0.625 in OD x 0.063 in music wire; direct_bench,
THE FRUGAL SPRING) screws onto the same kind of threaded post and outer wall as the 0.091 stainless
did, at its own pitch, 6 turns (direct_bench.GRIP_TURNS). The thread was bench-proven on the 2.31 wire
only. Two ends, each the instrument's own geometry (direct_bench._post and _sleeve_local) on a stop
flange, the Ø10 screw hole through:

  spring_grip_plug.step    the PLUG's groove (POST_GROOVE_P), PETG-GF, as the anchor plug
  spring_grip_collar.step  the COLLAR's groove (POST_GROOVE_C), PCTG, as the collar

Each prints FLANGE DOWN (the plug prints so, -X -> +X).

WHAT TO DO: cut one 41-coil piece (spring_saw_jig), screw one end onto each coupon until it bottoms
(6 turns), put a rope or an M8 bolt with a washer through each Ø10 hole and hang ~6 kg (59 N: the
spring's peak is 56 N) for a day. REPORT: did it go on by hand, did it hold, did the coils walk or
pull out, any crest shaved off.
"""
from __future__ import annotations

import sys

import cadquery as cq

from .. import direct_bench as DB
from cadkit.threads import no_clean



def _local(w: cq.Workplane, x0: float) -> cq.Workplane:
    """Undo direct_bench._in_spring for string 0 at x0: back to the spring's frame (axis +Z)."""
    return w.translate((-x0, -DB.y_of(0), -DB.za(0))).rotate((0, 0, 0), (0, 1, 0), -90)


def end(groove) -> cq.Workplane:
    with no_clean():                  # threads are in it: no face-unify after them (cadkit.threads)
        return _end(groove)


def _end(groove) -> cq.Workplane:
    """Stop flange + post (groove) + the outer wall, spring frame, flange face at z = -wire/2."""
    x0 = 0.0
    post = _local(DB._post(0, x0, 0.0, DB.SCREW_CLR, groove), x0)
    wall = DB._sleeve_local(-DB.SPRING_WIRE / 2, DB.SEAT_L - DB.GRIP_PITCH / 2, 0.0)
    zf = -DB.SPRING_WIRE / 2
    flange = cq.Workplane("XY").add(cq.Solid.makeCylinder(DB.STOP_D / 2, DB.STOP_T,
                                                          cq.Vector(0, 0, zf - DB.STOP_T)))
    out = flange.union(post).union(wall)
    hole = cq.Workplane("XY").add(cq.Solid.makeCylinder(DB.SCREW_CLR / 2, 50, cq.Vector(0, 0, zf - DB.STOP_T - 1)))
    out = out.cut(hole)
    b = out.val().BoundingBox()
    return out.translate((0, 0, -b.zmin))          # flange on the bed


def export():
    """Queue both coupons in step_files/ (cadkit.print_queue; the one folder for print STEPs)."""
    from cadkit import print_queue as pq
    from cadkit.orientation import PrintOrientation as PO
    up = PO.from_build_dir((0.0, 0.0, 1.0), "src.test.spring_grip_coupon: the stop flange on the bed, the axis up")
    for nm, g, mat in (("spring_grip_plug", DB.POST_GROOVE_P, "petg-gf"),
                       ("spring_grip_collar", DB.POST_GROOVE_C, "pctg")):
        w = end(g)
        assert w.val().isValid() and len(w.solids().vals()) == 1, nm
        print("queued", pq.export_part(nm, w, up, mat, note="spring grip coupon", by="branner"),
              f"{w.val().Volume() / 1000:.2f} cm3")


if __name__ == "__main__":
    if "--export" in sys.argv:
        export()
