# -*- coding: utf-8 -*-
"""SPRING THREAD COUPON (user 2026-11-29, the 9664K27 stock arrived): can the 1.6 mm spring be
threaded on the INSIDE (onto a post) and on the OUTSIDE (into a sleeve), printed with the 0.8 nozzle?

One piece per variant (user 11-29: less waste, faster), each on its own 2 mm round flange, the
instrument's own thread (direct_bench: R_COIL, GRIP_PITCH = the wire, GRIP_TURNS, 45 deg lead-ins,
one-turn groove cuts), queued as ONE PLATE in step_files/ (cadkit.print_queue), as separate named pieces:

  post_NNN    a POST, groove = wire + 0.NN   (POST_CLRS: the plug/collar post)
  sleeve_NNN  a SLEEVE, groove = wire + 0.NN (SLEEVE_CLRS: the outer wall)

The ladders straddle the 11-17 bench fits (post +0.2 PCTG / +0.3 PETG-GF, sleeve +0.35 both). Print
the posts in both materials (each was set separately). 0.8 nozzle, flange down, no supports.

WHAT TO DO: screw a cut piece of the spring onto each post and into each sleeve until it bottoms on
the flange. REPORT per variant: went on by hand / took wrist strength / would not start; holds when
pulled hard by hand; comes back off; any crest shaved.
"""
from __future__ import annotations

import sys

import cadquery as cq

from .. import direct_bench as DB
from cadkit.threads import helical_body, no_clean



def _queue(plate: str, items, mat: str) -> None:
    """Queue the pieces as ONE plate in step_files/ (cadkit.print_queue; the one folder for print STEPs), each
    its own named object. They are drawn in their print pose already: flange / mouth on the bed, the axis up."""
    from cadkit import print_queue as pq
    from cadkit.orientation import PrintOrientation as PO
    for nm, w in items:
        assert mesh_open_edges(w) == 0, f"{nm}: its mesh is not closed (a slicer would report open edges)"
    up = PO.from_build_dir((0.0, 0.0, 1.0), "src.test.spring_thread_coupon: drawn on the bed, the axis up")
    print("queued", pq.export_plate(plate, [(nm, w, up, mat) for nm, w in items], note="spring thread coupon",
                                    by="branner"))

POST_CLRS = (0.1, 0.2, 0.3, 0.4)               # PCTG collar +0.2, PETG-GF plug +0.3 (11-17)
SLEEVE_CLRS = (0.25, 0.35, 0.45)
BORE = 6.0                                      # the coupon's hole (no leadscrew): more wall in the posts
SLEEVE_OD = 24.0                                # 3 beads of 0.8 past the groove (the instrument's 22.45
                                                # leaves ~1.5: one 0.8 bead)
Z_FACE = -DB.SPRING_WIRE / 2                    # the flange's top: the spring bottoms here
Z_TOP = DB.SEAT_L - DB.GRIP_PITCH / 2           # the posts' / sleeves' free end (as the instrument's)
# THE SLEEVE'S FLANGE IS ONE BEAD WIDER EACH SIDE than the sleeve (2026-12-13): at the sleeve's own OD the
# spiral's outer face met the flange's on one cylinder and the union left zero-area slivers on the flange's
# top that no mesher can triangulate (Bambu: 3024 open edges). Sinking the spiral into the flange instead
# gave an invalid solid.
SLEEVE_FLANGE_D = SLEEVE_OD + 2 * DB.D.BEAD


def mesh_open_edges(w: cq.Workplane, lin: float = 0.003, ang: float = 0.5) -> int:
    """Mesh the shape as a slicer does (OCCT BRepMesh, fine) and count triangle edges used once, plus 3 per
    face that failed to mesh: 0 = a closed mesh. A valid B-rep can still fail here (zero-area sliver faces)."""
    import collections
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRep import BRep_Tool
    from OCP.TopLoc import TopLoc_Location
    n = 0
    for so in w.solids().vals():
        BRepMesh_IncrementalMesh(so.wrapped, lin, False, ang, True)
        ids, edges = {}, collections.Counter()
        for f in so.Faces():
            loc = TopLoc_Location()
            t = BRep_Tool.Triangulation_s(f.wrapped, loc)
            if t is None:
                n += 3
                continue
            tr = loc.Transformation()
            v = [ids.setdefault(tuple(round(c, 5) for c in t.Node(i).Transformed(tr).Coord()), len(ids))
                 for i in range(1, t.NbNodes() + 1)]
            for i in range(1, t.NbTriangles() + 1):
                a, b, c = t.Triangle(i).Get()
                for x, y in ((a, b), (b, c), (c, a)):
                    edges[tuple(sorted((v[x - 1], v[y - 1])))] += 1
        n += sum(1 for k in edges.values() if k == 1)
    return n


def _local(w: cq.Workplane) -> cq.Workplane:
    """Undo direct_bench._in_spring for string 0 at x0 = 0: back to the spring's frame (axis +Z)."""
    return w.translate((0, -DB.y_of(0), -DB.za(0))).rotate((0, 0, 0), (0, 1, 0), -90)


def post(clr: float, out: float = 0.0) -> cq.Workplane:
    """groove Ø wire + clr, its centre `out` outward of R_COIL (the whole post grows by out)."""
    return _local(DB._post(0, 0.0, 0.0, BORE, (DB.SPRING_WIRE + clr, out)))


def sleeve(clr: float) -> cq.Workplane:
    """direct_bench._sleeve_local with its groove clearance swapped in."""
    g = (DB.SPRING_WIRE + clr, 0.0)
    body = helical_body(DB._grip_section(g, 1.0, SLEEVE_OD / 2), DB.GRIP_PITCH, Z_FACE, Z_TOP, 0.0)
    r_c = DB.R_COIL + DB.groove_cusp(g) + g[1]
    r_f = DB.R_COIL + DB.SPRING_WIRE / 2 + DB.LEAD_PAST
    return body.cut(DB._lead_in(Z_TOP, -1.0, r_f, r_c))


POST_FLANGE_D = DB.SPRING_OD + 2 * 1.6          # the spring bottoms on it: 2 beads past its OD


def piece(inside: bool, clr: float, grow: float = 0.0) -> cq.Workplane:
    with no_clean():                  # threads are in it: no face-unify after them (cadkit.threads)
        return _piece(inside, clr, grow)


def _piece(inside: bool, clr: float, grow: float = 0.0) -> cq.Workplane:
    """One variant on its own round flange, a Ø6 hole through."""
    d = POST_FLANGE_D if inside else SLEEVE_FLANGE_D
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
    items = []
    for inside, clrs in ((True, POST_CLRS), (False, SLEEVE_CLRS)):
        for clr in clrs:
            w = piece(inside, clr)
            nm = name(inside, clr).replace("spring_thread_", "")
            items.append((nm, w))
            print(nm, f"{w.val().Volume() / 1000:.2f} cm3")
    _queue("spring_thread", items, "petg-gf")


# ROUND 2 (user 11-29, PETG-GF, 0.8, 0.4 layers): post +0.10 "fit decently", +0.2..0.4 "way too loose";
# sleeve +0.35 "felt good". The groove cannot get narrower than the pitch (+0.0: no cusp left), so the
# post grows by moving the +0.10 groove OUTWARD: root, crests and lead-in all out by POST2_OUT.
POST2_CLR = 0.1
POST2_OUT = (0.05, 0.10, 0.15, 0.20, 0.25, 0.30)     # radius; the post's Ø grows twice that


def export_posts2():
    items = []
    for o in POST2_OUT:
        w = piece(True, POST2_CLR, o)
        nm = f"post_010_up{round(o * 100):02d}"       # up05 = the post +0.05 on its radius (+0.1 on Ø)
        items.append((nm, w))
        print(nm, f"{w.val().Volume() / 1000:.2f} cm3")
    _queue("spring_thread_posts2", items, "petg-gf")


# ROUND 3 (user 11-29): post_010_up30 "good, don't want to go any larger" + sleeve_035 "felt good",
# now direct_bench's POST_GROOVE_C/_P and SLEEVE_GROOVE_C/_P. Both threads on ONE part, as the collar
# carries them (its stop flange, lip band, post and outer wall from direct_bench, string 0, t = 0):
#   COMBO SOLID   no cut-outs
#   COMBO COLLAR  the collar's stack channels: each channel, its insert pocket, the screw's hole through
#                 the lip, the post's split wedge + 45 deg edges in the grip, and the bumps outside the
#                 wall (direct_bench._stack_channels and _collar's bumps, as the instrument cuts them)
# Printed as the collar: COLLAR_UP, its +X face (the nut flange's side) on the bed.
def combo(cutouts: bool) -> cq.Workplane:
    with no_clean():                  # threads are in it: no face-unify after them (cadkit.threads)
        return _combo(cutouts)


def _combo(cutouts: bool) -> cq.Workplane:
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
    items = []
    for nm, cut in (("combo_solid", False), ("combo_collar", True)):
        w = combo(cut)
        bb = w.val().BoundingBox()
        items.append((nm, w))
        print(nm, f"{w.val().Volume() / 1000:.2f} cm3", f"{bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f}")
    _queue("spring_thread_combo", items, "pctg")


# PCTG LADDERS (user 11-29: "test inner and outer thread for PCTG first based on our PETG-GF"), 0.05
# steps either side of the PETG-GF winners (post +0.1 groove 0.30 out; sleeve +0.35).
PCTG_POST_OUT = (0.20, 0.25, 0.30, 0.35, 0.40)
PCTG_SLEEVE_CLRS = (0.25, 0.30, 0.35, 0.40, 0.45)


def export_pctg():
    items = ([(f"post_010_up{round(o * 100):02d}", piece(True, 0.1, o)) for o in PCTG_POST_OUT]
             + [(f"sleeve_{round(c * 100):03d}", piece(False, c)) for c in PCTG_SLEEVE_CLRS])
    for nm, w in items:
        print(nm, f"{w.val().Volume() / 1000:.2f} cm3")
    _queue("spring_thread_pctg", items, "pctg")


# ROUND 4, THE STIFF SPRING (user 2026-12-11: thread tests for the new spring, McMaster 9664K28,
# 2.03 wire, 0.625 OD; direct_bench since 12-08). Its grips are the 1.6 wire's fits carried over,
# untested: the plug's (PETG-GF) post +0.1 groove 0.25 out, sleeve +0.40. Ladders either side, every
# piece from direct_bench as it is now (the new wire, R_COIL, GRIP_PITCH, 6 grip turns).
K28_POST_OUT = (0.15, 0.25, 0.35, 0.45)
K28_SLEEVE_CLRS = (0.30, 0.40, 0.50)


def export_k28():
    assert abs(DB.SPRING_WIRE - 2.032) < 1e-6, "direct_bench is not on the 9664K28 wire"
    items = ([(f"post_010_up{round(o * 100):02d}", piece(True, 0.1, o)) for o in K28_POST_OUT]
             + [(f"sleeve_{round(c * 100):03d}", piece(False, c)) for c in K28_SLEEVE_CLRS])
    for nm, w in items:
        print(nm, f"{w.val().Volume() / 1000:.2f} cm3")
    _queue("spring_thread_k28", items, "petg-gf")


# ROUND 5, TWO BENCH PLUGS (user 2026-12-13): round 4's sleeve +0.50 won (direct_bench.SLEEVE_GROOVE_P
# now); the post with the most clearance (up15) "may still be too tight". The wood bench's plug
# (string 6, as src.wood_bench prints it) with the winning outer thread and the post at up15, and
# one step smaller (up05). Built uncached, POST_GROOVE_P swapped in for the call only.
BENCH_POST_OUT = (0.15, 0.05)


def bench_plug(out: float) -> cq.Workplane:
    from .. import wood_bench as WB
    keep = DB.POST_GROOVE_P
    DB.POST_GROOVE_P = (DB.SPRING_WIRE + 0.1, out)
    try:
        return DB._anchor_plug_raw(WB.I)
    finally:
        DB.POST_GROOVE_P = keep


def export_bench_plugs():
    from cadkit import print_queue as pq
    from cadkit.orientation import PrintOrientation as PO
    up = PO.from_build_dir(DB.PLUG_UP, "direct_bench.PLUG_UP (the plug, as the instrument prints it)")
    items = []
    for o in BENCH_POST_OUT:
        w = bench_plug(o)
        assert w.val().isValid() and len(w.solids().vals()) == 1
        nm = f"plug_post_up{round(o * 100):02d}_sleeve050"
        print(nm, f"{w.val().Volume() / 1000:.2f} cm3")
        items.append((nm, w, up, "petg-gf"))
    print("queued", pq.export_plate("bench_plug_k28", items, note="wood bench plug, 9664K28 post trial",
                                    by="branner"))


# ROUND 6, THE COLLAR'S PCTG ON THE 9664K28 WIRE (user 2026-12-13: the up05 bench plug "fits perfect",
# "now ready for pctg plate"). PETG-GF settled at post up05, sleeve +0.50 (direct_bench's _P fits).
# On the 1.6 wire PCTG wanted the post one step bigger and the sleeve one step tighter than PETG-GF;
# ladders cover both ways, the sleeve one step past the PETG-GF winner since the largest won there.
K28_PCTG_POST_OUT = (0.05, 0.15, 0.25, 0.35)
K28_PCTG_SLEEVE_CLRS = (0.40, 0.50, 0.60)


def export_k28_pctg():
    assert abs(DB.SPRING_WIRE - 2.032) < 1e-6, "direct_bench is not on the 9664K28 wire"
    items = ([(f"post_010_up{round(o * 100):02d}", piece(True, 0.1, o)) for o in K28_PCTG_POST_OUT]
             + [(f"sleeve_{round(c * 100):03d}", piece(False, c)) for c in K28_PCTG_SLEEVE_CLRS])
    for nm, w in items:
        print(nm, f"{w.val().Volume() / 1000:.2f} cm3")
    _queue("spring_thread_k28", items, "pctg")


if __name__ == "__main__":
    if "--k28-pctg" in sys.argv:
        export_k28_pctg()
    if "--bench-plugs" in sys.argv:
        export_bench_plugs()
    if "--k28" in sys.argv:
        export_k28()
    if "--pctg" in sys.argv:
        export_pctg()
    if "--combo" in sys.argv:
        export_combo()
    if "--export" in sys.argv:
        export()
    if "--posts2" in sys.argv:
        export_posts2()
