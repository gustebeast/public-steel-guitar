"""The hex-shank keyless chuck (McMaster 28055A72, Jacobs 31248), drawn as the bought part.

FRAME: its axis along X at y = z = 0, the bit toward +X; x = 0 is the SILVER RING's rear face
(the face the hex shank comes out of).

MEASURED (user's calipers and a photo beside a tape, 2026-11-30; the photo scaled by the silver
ring's 45 mm):
  silver ring   Ø45 x 18, knurled, FIXED to the body and the shank (hold it to tighten)
  black sleeve  Ø42.6 at the ring tapering to Ø41.6, 24 long, ribbed plastic; turns to move the jaws
  its nose      a cone on from the sleeve, ~9.7 long, to ~Ø24               (photo)
  jaws          ~8.4 out of the nose, closed on a small bit                  (photo)
  bit tip       90 from the silver ring's rear face (the user's Ø2.5 bit)
  shank         1/4" hex, its end 29 behind the ring; a Ø12.5 collar and a bright washer on the
                ring's face                                                  (photo)
EVERYTHING HERE TURNS WITH THE HEX: ring, sleeve, jaws. Nothing on it can be clamped still.
"""
import math

import cadquery as cq

RING_D, RING_L = 45.0, 18.0
RING_EDGE = (2.5, 2.0)                       # the ring's rounded rear / front edges, as chamfers
KNURL_N, KNURL_DEPTH = 64, 0.45
SLEEVE_D, SLEEVE_L, SLEEVE_GAP = (42.6, 41.6), 24.0, 0.6
RIB_N, RIB_DEPTH, RIB_GAP_W = 12, 1.0, 5.2   # the sleeve's grip: grooves between twelve ribs
NOSE_L, NOSE_D = 9.7, 24.0
CAP_D, CAP_L = 17.0, 1.4                     # the bright nose cap the jaws come out of
JAW_L, JAW_D = 8.4, (13.0, 5.0)
BIT_D, BIT_TIP = 2.5, 90.0                   # the bit's tip from x = 0
WASHER_D, WASHER_L = 14.0, 1.2
COLLAR_D, COLLAR_L = 12.5, 4.4
HEX_AF, SHANK_END = 6.35, 29.0               # across flats; the shank's end behind x = 0
GROOVE = (21.2, 24.4, 4.9)                   # the detent groove: from, to (behind x = 0), its diameter

X_SLEEVE0 = RING_L + SLEEVE_GAP
X_SLEEVE1 = X_SLEEVE0 + SLEEVE_L
X_NOSE1 = X_SLEEVE1 + NOSE_L
X_CAP1 = X_NOSE1 + CAP_L
X_JAW1 = X_CAP1 + JAW_L                      # 61.3: the jaws' tips
BIT_OUT = BIT_TIP - X_JAW1                   # 28.7 of bit past the jaws


def _cyl(d, x0, x1):
    return cq.Workplane(obj=cq.Solid.makeCylinder(d / 2, x1 - x0, cq.Vector(x0, 0, 0), cq.Vector(1, 0, 0)))


def _cone(d0, d1, x0, x1):
    return cq.Workplane(obj=cq.Solid.makeCone(d0 / 2, d1 / 2, x1 - x0, cq.Vector(x0, 0, 0), cq.Vector(1, 0, 0)))


def _knurl(x0, x1):
    """The knurl, as ONE toothed prism twisted 45 deg at the surface (a diamond knurl is two, met:
    OCCT does not make that boolean)."""
    r = RING_D / 2
    pts = []
    for i in range(2 * KNURL_N):
        a = math.pi * i / KNURL_N
        rr = r if i % 2 == 0 else r - KNURL_DEPTH
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    L = x1 - x0
    tw = math.degrees(L / r)
    return cq.Workplane("YZ").polyline(pts).close().twistExtrude(L, tw).translate((x0, 0, 0))


def ring(knurled: bool = True) -> list:
    """The ring's three solids (its two rounded edges, the knurled band): shown, never fused."""
    r0, r1 = RING_EDGE
    mid = _knurl(r0, RING_L - r1) if knurled else _cyl(RING_D, r0, RING_L - r1)
    return [_cone(RING_D - 2 * r0 * 0.6, RING_D, 0.0, r0), mid, _cone(RING_D, RING_D - 2 * r1 * 0.6, RING_L - r1, RING_L)]


def sleeve() -> cq.Workplane:
    s = _cone(SLEEVE_D[0], SLEEVE_D[1], X_SLEEVE0, X_SLEEVE1).union(_cone(SLEEVE_D[1], NOSE_D, X_SLEEVE1, X_NOSE1))
    g0, g1 = X_SLEEVE0 + 2.0, X_SLEEVE1 + 1.5                    # the grooves run onto the nose's shoulder
    w, r = RIB_GAP_W, SLEEVE_D[0] / 2
    slot = (cq.Workplane("XY").box(g1 - g0 - w, w, 2 * RIB_DEPTH + 2.0).translate(((g0 + g1) / 2, 0, r + 1.0 - RIB_DEPTH + 0.4))
            .union(cq.Workplane("XY").cylinder(2 * RIB_DEPTH + 2.0, w / 2).translate((g0 + w / 2, 0, r + 1.0 - RIB_DEPTH + 0.4)))
            .union(cq.Workplane("XY").cylinder(2 * RIB_DEPTH + 2.0, w / 2).translate((g1 - w / 2, 0, r + 1.0 - RIB_DEPTH + 0.4))))
    for i in range(RIB_N):
        s = s.cut(slot.rotate((0, 0, 0), (1, 0, 0), 360.0 * i / RIB_N))
    return s


def jaws() -> cq.Workplane:
    j = _cone(JAW_D[0], JAW_D[1], X_CAP1, X_JAW1)
    for i in range(3):                                           # the three jaws' partings
        cut = cq.Workplane("XY").box(JAW_L + 1.0, 0.7, JAW_D[0]).translate((X_CAP1 + JAW_L / 2 + 0.5, 0, JAW_D[0] / 2))
        j = j.cut(cut.rotate((0, 0, 0), (1, 0, 0), 120.0 * i + 60.0))
    return j


def shank() -> cq.Workplane:
    h = cq.Workplane("YZ").polygon(6, HEX_AF / math.cos(math.pi / 6)).extrude(SHANK_END - WASHER_L - COLLAR_L)
    h = h.translate((-SHANK_END, 0, 0)).edges("<X").chamfer(0.6)
    g0, g1, gd = GROOVE
    ringcut = _cyl(HEX_AF * 1.3, -g1, -g0).cut(_cyl(gd, -g1 - 1, -g0 + 1))
    return h.cut(ringcut).union(_cyl(COLLAR_D, -WASHER_L - COLLAR_L, -WASHER_L))


def bit() -> cq.Workplane:
    p = BIT_D / 2 / math.tan(math.radians(59))                   # a 118 deg point
    return _cyl(BIT_D, X_JAW1 - 6.0, BIT_TIP - p).union(_cone(BIT_D, 0.01, BIT_TIP - p, BIT_TIP))


# what each piece is: (finish, sRGB colour). The METAL colours are cadkit.web.finishes.METAL_COLOURS, which is
# how one part's faces are told metal from plastic in the viewer
SILVER, BRIGHT, STEEL, GOLD = (0.78, 0.78, 0.80), (0.86, 0.85, 0.82), (0.70, 0.71, 0.74), (0.83, 0.68, 0.25)
BLACK = (0.035, 0.035, 0.04)


def parts(knurled: bool = True) -> list:
    """(name, solid, finish, colour): the chuck's pieces, a Ø2.5 bit in it."""
    return [(f"chuck_ring_{k}", r, "aluminium", SILVER) for k, r in zip(("rear", "knurl", "front"), ring(knurled))] + [
            ("chuck_sleeve", sleeve(), "nylon", BLACK),            # the one plastic piece
            ("chuck_cap", _cyl(CAP_D, X_NOSE1, X_CAP1), "polished", BRIGHT),
            ("chuck_jaws", jaws(), "steel", STEEL),               # steel (user 11-30)
            ("chuck_washer", _cyl(WASHER_D, -WASHER_L, 0.0), "polished", BRIGHT),
            ("chuck_shank", shank(), "steel", STEEL),
            ("chuck_bit", bit(), "polished", GOLD)]


def _linear(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def one(knurled: bool = True) -> cq.Workplane:
    """The chuck as ONE part (user 11-30: one thing to select), its pieces' colours on its faces."""
    from cadkit.mesh_parts import with_mesh
    from cadkit.web.export import mesh_shape
    ps = parts(knurled)
    comp = cq.Compound.makeCompound([w.val() for _n, w, _f, _c in ps])
    by_solid = [_linear(c) for _n, _w, _f, c in ps]
    cols = [(f.wrapped, col) for sol, col in zip(comp.Solids(), by_solid) for f in sol.Faces()]
    return with_mesh(cq.Workplane(obj=comp), mesh_shape(comp.wrapped, face_colors=cols, copy=False))


if __name__ == "__main__":
    for n, s, f, _c in parts():
        b = s.val().BoundingBox()
        print(f"{n:14s} {f:10s} x {b.xmin:6.1f} {b.xmax:6.1f}  Ø {b.ylen:5.1f}")
