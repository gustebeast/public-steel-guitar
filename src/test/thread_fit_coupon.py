# -*- coding: utf-8 -*-
"""THREAD FIT COUPON, PETG-GF (user 2026-12-11: "a plate of petg-gf inner and outer thread tests").

cadkit's self-supporting 45 deg thread (cadkit.threads, THREADS_README) in the two sizes its
clearance table has rows for, so the PETG-GF / 0.8 nozzle result can go in that table:

  size A   Ø13 / Ø11, pitch 4   (the table: 0.8 diametral "fast and easy, a bit loose")
  size B   Ø6 / Ø4.4, pitch 3.5 (the table: PETG, 0.4 "on the loose side")

Per size, the INNER threads at the nominal size (cutter = the nominal rod), printed both ways:
  nut_v   axis vertical (the self-supporting round bore)
  nut_h   axis horizontal, the teardrop_thread_cutter's hexagon peak up
and the OUTER threads, the clearance taken off the screw (the README's tip: reprint only screws):
  screw_NN  major and minor both NN/100 under nominal (diametral), printed on its side on a
            milled flat. Notches round the head's rim: 1, 2, 3 = the smallest to the largest
            clearance, so they can be told apart off the plate.

WHAT TO DO: each screw into each nut of its size. REPORT per pair: starts by hand / needs a
wrench / won't start; runs smooth or binds; wobble when fully in (none / slight / loose).
"""
from __future__ import annotations

import cadquery as cq

from cadkit.threads import cut_thread, no_clean, teardrop_thread_cutter, threaded_rod
from .. import dimensions as D

SIZES = {                                   # name: (major, minor, pitch, screw clearances)
    "a13": (13.0, 11.0, 4.0, (0.3, 0.5, 0.7)),
    "b6": (6.0, 4.4, 3.5, (0.2, 0.3, 0.4)),
}
WALL = 3 * D.BEAD                           # the nuts' wall past the major Ø (2.4)
TURNS = 3                                   # the nuts' length, in pitches
HEAD_T = 4.0
HEAD_OVER = 6.0                             # the head's Ø past the screw's major
FLAT = 0.5                                  # the screw's flat, under its crest
NOTCH = 2 * D.BEAD                          # a head notch: width and depth (1.6)


def _box(x0, x1, y0, y1, z0, z1) -> cq.Workplane:
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def _mouths(w: cq.Workplane, major: float, z0: float, z1: float) -> cq.Workplane:
    """A 45 deg chamfer into each end of a bore: a screw's crest finds the thread."""
    r0, r1 = major / 2 + 0.6, major / 2 - 0.2
    h = r0 - r1
    for z, up in ((z0, True), (z1, False)):
        c = cq.Solid.makeCone(r0, r1, h, cq.Vector(0, 0, z - 0.01 if up else z + 0.01),
                              cq.Vector(0, 0, 1 if up else -1))
        w = w.cut(cq.Workplane("XY").add(c), clean=False)
    return w


def nut_v(size: str) -> cq.Workplane:
    """Axis vertical, a square block, the nominal cutter through it."""
    major, minor, p, _ = SIZES[size]
    s, L = major + 2 * WALL, TURNS * p
    with no_clean():
        w = _box(-s / 2, s / 2, -s / 2, s / 2, 0, L)
        w = w.cut(threaded_rod(minor, major, p, L + 2 * p, z=-p, bevel_ends=False), clean=False)
        return _mouths(w, major, 0.0, L)


def nut_h(size: str) -> cq.Workplane:
    """Axis horizontal: drawn along Z, print-up +Y, the hexagon peak in the wall above."""
    major, minor, p, _ = SIZES[size]
    L = TURNS * p
    R = major / 2
    top = R * 2 ** 0.5 + WALL
    with no_clean():
        w = _box(-R - WALL, R + WALL, -R - WALL, top, 0, L)
        w = w.cut(teardrop_thread_cutter(minor, major, p, L + 2 * p, z=-p), clean=False)
        return _mouths(w, major, 0.0, L)


def screw(size: str, clr: float) -> cq.Workplane:
    """The male thread clr under nominal, a round head, milled flat on -Y (the bed side)."""
    major, minor, p, clrs = SIZES[size]
    M, m = major - clr, minor - clr
    L = (TURNS + 1) * p
    hd = major + HEAD_OVER
    blank = (cq.Workplane("XY").circle(hd / 2).extrude(HEAD_T).translate((0, 0, -HEAD_T))
             .union(cq.Workplane("XY").circle(M / 2).extrude(L)))
    with no_clean():
        w = cut_thread(blank, m, M, p, L, z=0.0)
        zc = L - (M - m) / 2 - 0.2                  # the cone: Ø M+2 here, 45 deg in to under the root at L
        tip = cq.Solid.makeCone(M / 2 + 1.0, m / 2 - 0.2, (M - m) / 2 + 1.2, cq.Vector(0, 0, zc))
        ring = (cq.Workplane("XY").circle(M / 2 + 2).extrude(L + 1 - zc).translate((0, 0, zc))
                .cut(cq.Workplane("XY").add(tip)))
        w = w.cut(ring, clean=False)                # the tip's 45 deg lead-in
        k = clrs.index(clr) + 1
        for j in range(k):                          # the head's notches, on the +Y half (off the bed)
            x = (j - (k - 1) / 2) * 2 * NOTCH
            w = w.cut(_box(x - NOTCH / 2, x + NOTCH / 2, hd / 2 - NOTCH, hd / 2 + 1, -HEAD_T - 1, 0.01), clean=False)
        y0 = -(M / 2 - FLAT)
        return w.cut(_box(-hd, hd, -hd, y0, -HEAD_T - 1, L + 1), clean=False)


def items() -> list:
    from cadkit.orientation import PrintOrientation as PO
    up_z = PO.from_build_dir((0.0, 0.0, 1.0), "src.test.thread_fit_coupon: the nut's axis vertical")
    up_y = PO.from_build_dir((0.0, 1.0, 0.0), "src.test.thread_fit_coupon: on its side, the flat / the bore's peak")
    out = []
    for sz, (_M, _m, _p, clrs) in SIZES.items():
        out.append((f"{sz}_nut_v", nut_v(sz), up_z, "petg-gf"))
        out.append((f"{sz}_nut_h", nut_h(sz), up_y, "petg-gf"))
        for c in clrs:
            out.append((f"{sz}_screw_{round(c * 100):02d}", screw(sz, c), up_y, "petg-gf"))
    return out


def export():
    from cadkit import print_queue as pq
    its = items()
    for nm, w, *_ in its:
        v = w.val()
        assert v.isValid() and len(w.solids().vals()) == 1, nm
        print(nm, f"{v.Volume() / 1000:.2f} cm3")
    print("queued", pq.export_plate("thread_fit", its, note="PETG-GF thread fit coupon", by="branner"))


if __name__ == "__main__":
    export()
