"""The +X end of the v2 deck: the OPTICAL panel and the MAGNETIC pickup's swappable slot region.

User, 2026-11-14. From the +X endplate going -X:

  OPTICAL PANEL   a thin section that houses the optical pickup board. It is exactly wide enough
                  that the board's -X edge sits on the panel's -X edge with v1's sensing geometry:
                  the sensor row SENSE_D (20) out from the string's termination on the bridge
                  bearing, and the board's -X edge v1's keepout past the row (the PD15 courtyard
                  and the emitter rail's lane: optical_pickup.PCB_X1S). The board itself is being
                  redesigned (bronner), so it is drawn as a stand-in strip on the panel's plinth.
                  The plinth stands in the same y band as the endplate's raised part, so the two
                  read as one raised block; outside it the panel is flush with the deck.
  SLOT REGION     v1's system (src/top_plate.py), ported: a PICKUP PIECE trimmed to the pickup
                  and N_SMALL equal small FILLER panels, any number of them +X of it. Swapping which
                  slots hold the piece coarse-moves the magnetic pickup; it slides +-X_SLIDE on its
                  height plate in between. The piece carries v1's mount unchanged: the cavity, the
                  -Y skirt, three top-access M3 x 16 socket-head jacks lifting/tilting the height plate, the
                  +Y wall and -Y retention screw on the plate. The region ends at panel 3's seam,
                  so panels 1-3 (the LED cradle, the UI) never move.

All panels here are v1's solid 6.4 deck between the walls (the LED board stops short of the
region), with the v2 tongue on each wall.
"""
from __future__ import annotations

import cadquery as cq

from . import dimensions as D
from . import deck_layout as DL
from . import deck_v2 as DK
from . import optical_pickup as OP
from . import pickup_mount as PM
from .helpers import box_at, cyl, heal
from cadkit.fasteners import M4, cut_counterbore
from cadkit.kept import kept
from cadkit.web.finishes import made_of

GAP = DK.GAP
TZ, PZ = DK.TZ, DK.PZ
BZ = 0.0                                        # the region panels' underside: v1's 6.4 deck


# direct_bench read as _DB.attribute, never through a helper: kept cannot see a module a function returns
# (deck_v2's note, 2026-11-24)
from . import direct_bench as _DB               # noqa: E402 (deck_v2 already imports it at module level)


# ── the optical panel ─────────────────────────────────────────────────────────────────────────
SENSE_D = OP.SENSE_D                            # 20.0: v1's sensor row off the termination
SENSE_EDGE = OP.SENSE_X - OP.PCB_X1S            # 4.16: v1's keepout, the row to the board's -X edge
PLINTH_TOP = OP.PLINTH_TOP                      # 12.04: the board's underside (worst-case thickness)
OPT_BOARD_W = OP.PCB_X0 - OP.PCB_X1S            # 8.81: v1's sensor strip, -X edge to +X edge


def termination_x() -> float:
    """Where the string leaves the bridge bearing's top: over the bridge axle."""
    return _DB.X_BEND


def optical_x() -> tuple:
    """(x0, x1) of the optical panel: its -X edge is the board's -X edge."""
    x1 = _DB.ep_x()["x_j"] - GAP
    x0 = termination_x() - SENSE_D - SENSE_EDGE
    assert x1 - x0 >= OPT_BOARD_W + GAP, (x0, x1, "the sensor strip no longer fits the panel")
    return x0, x1


def sense_x() -> float:
    return termination_x() - SENSE_D


# ── the slot region ───────────────────────────────────────────────────────────────────────────
# (2026-12-03, user: TRIM THE PIECE to the pickup.) The piece is only as wide as the pickup's
# opening needs: the 1.6 end wall each side (both +Y jacks stand off the opening's +Y edge since
# 2026-12-03, so nothing else is -X of it). The rest of the region is N_SMALL equal small panels. Each one moved from
# -X of the piece to +X of it moves the pickup one pitch -X, and a pitch is no more than the
# pickup's own slide on its plate (2 X_SLIDE), so every X in reach is covered.
def piece_w() -> float:
    px = DL.CAVITY_X / 2 + DL.END_WALL_T                                       # +X of the centre
    mx = DL.CAVITY_X / 2 + DL.END_WALL_T                                       # -X of it
    return px + mx


def slot0_x() -> float:
    return optical_x()[0] - GAP


def region_end() -> float:
    """The region's -X end: panel 3's +X face, a GAP on."""
    return DK.panel_x(DK.N_PANELS - 1)[1] + GAP


def _small_len() -> float:
    """The region less the piece: what the small panels share, each with its GAP."""
    return (slot0_x() + GAP - region_end()) - (piece_w() + GAP)


N_SMALL = int(-(-(_small_len() / (2 * DL.X_SLIDE)) // 1))   # the fewest with a pitch <= 2 X_SLIDE
N_POS = N_SMALL + 1                             # coarse positions: 0 .. N_SMALL small panels +X of it
PIECE_POS = N_SMALL                             # shown: the piece at the -X end (user 2026-12-03, to see
SHOW_SLIDE = -1.0                               # the reach) with the pickup slid all the way -X


def pitch() -> float:
    return _small_len() / N_SMALL


def band_w() -> float:
    return pitch() - GAP


def slot_x(i: int, pos: int = PIECE_POS) -> tuple:
    """Small panel i's (x0, x1), +X face first, with `pos` of them +X of the piece."""
    a = slot0_x() - i * pitch() - (0.0 if i < pos else piece_w() + GAP)
    return a, a - band_w()


def piece_x(pos: int = PIECE_POS) -> tuple:
    """(+X face, -X face, centre) of the piece with `pos` small panels +X of it."""
    a = slot0_x() - pos * pitch()
    b = a - piece_w()
    return a, b, (a + b) / 2


# v1's piece interior, ported: everything in y and z is v1's, x is relative to the piece centre
WALL = DL.WALL
SKIRT_T = DL.SKIRT_T
JACKS = [(jx - DL.PICKUP_X_NOM, jy) for jx, jy in DL.JACK_POS]      # (dx, y) off the centre
# the end walls stop short of the +Y jacks' nubs, which reach out under them (v1's piece was 80 wide
# and its walls cleared them; at this pitch the nub's boss reaches 1.7 into the wall)
END_WALL_Y1 = DL.RAIL_Y1
FILL_UP = DL.PIECE_UP                           # the piece and the fillers print deck-down, as v1


def _body(x0: float, x1: float) -> cq.Workplane:
    """A region panel x1 (-X) .. x0 (+X): the skin over the walls, v1's solid 6.4 deck between
    them, the tongue down each wall's groove."""
    wl = DK.walls()
    w = DK._box(x1, x0, wl["y0"], wl["y1"], PZ, TZ)
    w = w.union(DK._box(x1, x0, wl["b0"] + DK.SKIRT_CLR, wl["b1"] - DK.SKIRT_CLR, BZ, PZ + 0.01))
    return w.union(DK._tongues(x1, x0))


def optical_panel() -> cq.Workplane:
    x0, x1 = optical_x()
    ya, yb = _DB.ep_raised_y()
    w = _body(x1, x0)
    w = w.union(DK._box(x0, x1, ya, yb, TZ - 0.01, PLINTH_TOP))
    sx0, sx1, sy0, sy1 = j4_slot()
    w = w.cut(DK._box(sx0, sx1, sy0, sy1, BZ - 3.0, PLINTH_TOP + 0.01))
    # THE PANEL PRINTS +X -> -X (the user, 2026-12-02), so the slot's -X web is its roof: in the deck
    # it bridges between the slot's two ends, but the plinth's part of it stood on nothing ("an
    # unbridgable overhang near the ribbon connector cutout. If we remove the circled area it should
    # print"). The plinth has no -X web beside the slot: the slot is open to the panel's -X edge there.
    w = w.cut(DK._box(x0 - 0.01, sx0 + 0.01, sy0, sy1, TZ, PLINTH_TOP + 0.01))
    # THE POCKET under R2's underside parts (bronner, 2026-12-02), read off the routed board's geometry
    # (r2_pocket): every part and land on the board's underside, POCKET_CLR round them, down to the
    # deck's top. It is open to the panel's -X edge, so it prints as a channel. When the parts come
    # within POCKET_LEDGE of the panel's +X edge it runs out through that edge too: the board's +X
    # end then rests on the endplate's seat (r2_seat_cut), not on the plinth.
    px1, py0, py1 = r2_pocket()
    w = w.cut(DK._box(x0 - 0.01, px1 if x1 - px1 >= POCKET_LEDGE else x1 + 0.01, py0, py1,
                      TZ, PLINTH_TOP + 0.01))
    # POSTS up off the pocket's floor to the board where the parts leave room (r2_posts): at the
    # panel's -X edge, so they carry the board a short way in from its -X edge (the edge takes pick
    # strikes; lead, 2026-12-02). The panel prints +X -> -X, so a post's +X face would be a ceiling:
    # each is a POST_PAD flat top with a 45 deg ramp down to the floor on its +X side.
    h = PLINTH_TOP - TZ
    for ya_, yb_ in r2_posts():
        w = w.union(cq.Workplane("XZ", origin=(0, yb_, 0))
                    .polyline([(x0, TZ - 0.01), (x0 + POST_PAD + h, TZ - 0.01),
                               (x0 + POST_PAD, PLINTH_TOP), (x0, PLINTH_TOP)]).close().extrude(yb_ - ya_))
    # the J4 slot's -X opening stays open (above)
    w = w.cut(DK._box(x0 - 0.02, sx0 + 0.01, sy0, sy1, TZ - 0.02, PLINTH_TOP + 0.01))
    return r2_mount(w)


# ── R2'S MOUNT (quality A35, with bronner, 2026-12-03) ────────────────────────────────────────────
# Plastic against the board's routed outline cannot hold the 0.15 the optics need across the strings
# (the outline itself is +-0.2), so the board LOCATES on two printed PINS through drilled holes: a round
# hole at the +Y end (x and y), a slot long in Y at the -Y end (rotation). The comb's lid clamps it:
# its -Y TAB hooks under a LIP on the plinth, and at +Y one M3 x 10 goes through the lid AND THE BOARD's round
# hole into a heat-set insert in the plinth (owner, 2026-12-09: "just have the M3 go through the board directly";
# before that the screw stood in an ear past the board's end and a second printed pin took the round hole). The board grew 5.5 past each end for the holes
# (OPT_R2_Y), so the plinth runs out under both ends too.
R2_HOLE = (-25.63, 67.25)       # the round NPTH 3.10 (bronner's geom), world: the lid's M3 passes through it
R2_SLOT = (-25.63, -51.75)      # the 3.00 x 4.0 slot, long in Y
PIN_D = 2.80                    # 0.10 a side in the 3.00 holes, nominal (a printed pin: coupon it)
PIN_UP = D.BEAD                 # its top over the board's top
PIN_CH = 0.4                    # the top's lead-in
LIP_CLR = 0.2                   # round the lid's tab, and the boss's top under the ear
LIP_IN = 0.6                    # the lip's +Y face short of the lid's -Y end (room to swing the lid in)
EAR_SCREW = 10.0                # M3 x 10 (m3_shcs_10)


def _board_top() -> float:
    return PLINTH_TOP + OP.PCB_T


def _pin(x: float, y: float) -> cq.Workplane:
    """A locating pin standing on the plinth's top through the board to PIN_UP over it. The panel
    prints +X -> -X, so the pin's +X side would be a round overhang: that side is 45 degree flats
    meeting a flat at r - 0.1, all inside the 3.00 hole (x is the loose axis, 0.30)."""
    import math
    r = PIN_D / 2
    c = r / math.sqrt(2.0)
    xf = r - 0.1
    yf = c - (xf - c)
    assert math.hypot(xf, yf) < 1.5 - 0.01, "the pin's flats reach the hole"
    pts = [(xf, yf)] + [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
                        for a in range(45, 316, 15)] + [(xf, -yf)]
    h = _board_top() + PIN_UP - PLINTH_TOP
    body = (cq.Workplane("XY", origin=(x, y, PLINTH_TOP - 0.01)).polyline(pts).close().extrude(h + 0.01))
    top = (cq.Workplane("XY", origin=(x, y, PLINTH_TOP + h - PIN_CH)).polyline(pts).close()
           .workplane(offset=PIN_CH).polyline([(px * (r - PIN_CH) / r, py * (r - PIN_CH) / r) for px, py in pts])
           .close().loft())
    return body.cut(DK._box(x - 3, x + 3, y - 3, y + 3, PLINTH_TOP + h - PIN_CH, PLINTH_TOP + h + 1)).union(top)


def r2_mount(w: cq.Workplane) -> cq.Workplane:
    from cadkit.fasteners import HEAT_SET, cut_fitted_insert
    from . import optical_comb as OC
    x0, x1 = optical_x()
    ya, yb = _DB.ep_raised_y()
    (by0, by1) = OPT_R2_Y
    bt = _board_top()
    cx, cy = (OPT_R2_X[0] + OPT_R2_X[1]) / 2.0, (OPT_R2_Y[0] + OPT_R2_Y[1]) / 2.0
    # the plinth under the board's ends, past the raised band
    if by0 < ya:
        w = w.union(DK._box(x0, x1, by0, ya + 0.01, TZ - 0.01, PLINTH_TOP))
    if by1 > yb:
        w = w.union(DK._box(x0, x1, yb - 0.01, by1, TZ - 0.01, PLINTH_TOP))
    # the pin: at the -Y slot only. The +Y hole takes the lid's M3 (owner 2026-12-09, src/optical_comb.py)
    for x, y in (R2_SLOT,):
        assert x0 + 3.0 < x < x1 - 3.0 and by0 < y < by1, "an R2 pin is off the plinth"
        w = w.union(_pin(x, y))
    # the +Y END STOP: the plinth carried on past the board's end, SEAT_CLR off it, out to the deck's +Y face,
    # LIP_CLR under the board's top (it was the boss under the lid's ear until the screw moved onto the board)
    ex, ey = OC.ear_axis()
    ex, ey = ex + cx, ey + cy
    assert abs(ex - R2_HOLE[0]) < 0.01 and abs(ey - R2_HOLE[1]) < 0.01, "the lid's screw (%.2f, %.2f) is not on R2_HOLE" % (ex, ey)
    btop = bt - LIP_CLR
    ystep = by1 + SEAT_CLR
    y_far = DK.walls()["y1"]
    w = w.union(DK._box(x0, x1, ystep, y_far, TZ - 0.01, btop))
    # THE LID'S M3 x 10 comes down through the lid's column and the board's 3.10 hole into an insert under it.
    # The insert's pocket reaches -Y into the pocket under the board's parts (the nearest, R1, ends 2.4 from the
    # hole), so a BOSS stands on the pocket's floor round it, boss_wall of plastic all round, its top SUNK under
    # the parts over it (+ POCKET_CLR), and the insert is set flush with that top: wholly in plastic, the screw
    # still through all 4.3 of it. The panel prints +X -> -X, so the boss's +X face is a 45 degree ramp off the
    # floor, like the posts'.
    rb = DL.JACK.insert_pilot_d / 2.0 + DL.JACK.boss_wall
    _, _, py1 = r2_pocket()
    over = [b for b in _r2_boxes(heights=True)
            if b[3] + POCKET_CLR > ey - rb and b[1] + POCKET_CLR > ex - rb and b[0] - POCKET_CLR < ex + rb]
    sink = max([b[4] for b in over] + [0.0]) + POCKET_CLR if ey - rb < py1 - 0.05 else 0.0
    assert sink <= 1.5, "the lid screw's insert would sit %.2f under the board" % sink
    itop = PLINTH_TOP - sink
    if sink:
        hb = itop - TZ
        w = w.union(cq.Workplane("XZ", origin=(0, py1 + 0.01, 0))
                    .polyline([(ex - rb, TZ - 0.01), (ex + rb + hb, TZ - 0.01), (ex + rb, itop), (ex - rb, itop)])
                    .close().extrude(py1 + 0.01 - (ey - rb)))
        for b in _r2_boxes(heights=True):       # nothing under the board stands in the boss or its ramp
            if b[3] + POCKET_CLR > ey - rb and b[1] + POCKET_CLR > ex - rb and b[0] - POCKET_CLR < ex + rb + hb:
                zt = itop - max(0.0, b[0] - POCKET_CLR - (ex + rb))
                assert PLINTH_TOP - b[4] - POCKET_CLR >= zt - 1e-6, "an underside part stands in the lid screw's boss: %s" % (b,)
        w = w.cut(cyl(DL.JACK.insert_pilot_d, sink + 0.01, z=itop).translate((ex, ey, 0.0)))
    w = cut_fitted_insert(DL.JACK, w, (ex, ey, itop), (0.0, 0.0, -1.0), HEAT_SET,
                          print_up=(-1.0, 0.0, 0.0))
    tip = bt + 1.55 - EAR_SCREW
    assert itop - DL.JACK.insert_depth - tip >= 0.5, "the M3 x %g ends inside the insert" % EAR_SCREW
    w = w.cut(cyl(DL.JACK.shaft_clr_d, itop - DL.JACK.insert_depth - (tip - 1.0), z=tip - 1.0)
              .translate((ex, ey, 0.0)))
    # the -Y LIP over the lid's tab: a block from the tab's tip less LIP_CLR and a two-bead wall up to
    # LIP_IN short of the lid's end, with the tab's slot through it, open to +Y
    tx0, tx1, ty0, ty1, tz0, tz1 = OC.tab_box()
    tx0, tx1, ty0, ty1 = tx0 + cx, tx1 + cx, ty0 + cy, ty1 + cy
    tz0, tz1 = tz0 - OP.PCB_T + bt, tz1 - OP.PCB_T + bt
    ly0, ly1 = ty0 - LIP_CLR - D.MIN_WALL_2P, ty1 - LIP_IN
    lz1 = tz1 + LIP_CLR + D.MIN_WALL_2P
    assert ly1 < by0 - SEAT_CLR + 1e-6, "the lip stands on the board's end"
    lip = DK._box(x0, x1, ly0, ly1, TZ - 0.01, lz1)
    lip = lip.cut(DK._box(tx0 - LIP_CLR, tx1 + LIP_CLR, ty0 - LIP_CLR, ly1 + 1.0, tz0 - LIP_CLR, tz1 + LIP_CLR))
    return w.union(lip)


POCKET_CLR = 0.4
POCKET_LEDGE = 1.5              # the narrowest +X ledge on the plinth worth keeping
POST_PAD = 1.30                 # a post's flat top, from the panel's -X edge in
POST_W = (1.6, 4.0)             # a post's width in Y: the least worth printing, the most drawn  (12-03: 1.9 -> 1.6, two beads: the finished board leaves 1.88 between strings)


_R2_CHIP_H = {"C_0402_1005Metric": 0.55, "R_0402_1005Metric": 0.40, "C_0603_1608Metric": 0.90, "R_1206_3216Metric": 0.65}


def _r2_boxes(heights: bool = False) -> list:
    """R2's underside parts and lands as (x0, x1, y0, y1) boxes, instrument mm
    (elec/geom/optical_board.geom.json, the board's frame its outline's centre). heights=True: each box with how
    far it stands under the board, (x0, x1, y0, y1, h): board_geom's table, the chip sizes here, a land 0.15;
    a part in neither stands the pocket's whole depth."""
    import json
    import os
    g = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                    "elec", "geom", "optical_board.geom.json")))
    cx, cy = (OPT_R2_X[0] + OPT_R2_X[1]) / 2.0, (OPT_R2_Y[0] + OPT_R2_Y[1]) / 2.0
    assert abs(g["outline_mm"][0] - (OPT_R2_X[1] - OPT_R2_X[0])) < 0.01 and abs(
        g["outline_mm"][1] - (OPT_R2_Y[1] - OPT_R2_Y[0])) < 0.01, "R2's outline is not OPT_R2_X / OPT_R2_Y"
    boxes = []
    for f in g["footprints"]:
        if f["side"] == "B" and f.get("fab"):
            from .board_geom import _HEIGHT
            boxes.append(tuple(f["fab"]) + (_HEIGHT.get(f["fpid"], _R2_CHIP_H.get(f["fpid"], PLINTH_TOP - TZ)),))
        for l in f.get("lands", ()):
            if l["side"] == "B":
                pts = [tuple(float(v) for v in q.split(",")) for q in l["poly"].split()]
                boxes.append((min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts), 0.15))
    return [(b[0] + cx, b[1] + cx, b[2] + cy, b[3] + cy) + ((b[4],) if heights else ()) for b in boxes]


def r2_pocket() -> tuple:
    """(+X edge, -Y edge, +Y edge) of the pocket: R2's underside parts and lands, grown POCKET_CLR."""
    x0, x1 = optical_x()
    over = [b for b in _r2_boxes() if b[1] > x0 - POCKET_CLR]
    return (max(b[1] for b in over) + POCKET_CLR, min(b[2] for b in over) - POCKET_CLR,
            max(b[3] for b in over) + POCKET_CLR)


def r2_posts() -> list:
    """[(y0, y1)] of the posts: every run along the panel's -X edge, inside the board's ends and clear
    of the J4 slot, where no underside part comes within POCKET_CLR of a post and its ramp, at least
    POST_W[0] wide; a run wider than POST_W[1] takes one post that wide, in its middle."""
    x0, _ = optical_x()
    xr = x0 + POST_PAD + (PLINTH_TOP - TZ)
    _, _, sy0, sy1 = j4_slot()
    lo, hi = OPT_R2_Y[0] + POST_EDGE_IN, OPT_R2_Y[1] - POST_EDGE_IN
    # THE RAMP FALLS AWAY UNDER THE BOARD at 45 deg, so a part over it is in the way only where it stands lower
    # than the ramp there: its -X edge nearer the pad than its own height (+ POCKET_CLR). (12-03: every part over
    # the ramp's footprint counted, whatever its height, and the finished board got no post at all.)
    xp = x0 + POST_PAD
    # a bare LAND (0.15 of solder) is where the copper is, to the board's own accuracy: LAND_CLR off it, not the
    # POCKET_CLR a placed part gets. (The amplifiers' pads leave 1.87 between strings at POCKET_CLR, 2.07 at this.)
    clr = lambda b: LAND_CLR if b[4] <= 0.15 else POCKET_CLR
    block = sorted([(b[2] - clr(b), b[3] + clr(b)) for b in _r2_boxes(heights=True)
                    if b[0] - clr(b) < min(xr, xp + b[4] + clr(b)) and b[1] + clr(b) > x0] + [(sy0, sy1)])
    out, y = [], lo
    for b0, b1 in block + [(hi, hi)]:
        top = min(b0, hi)
        if top - y >= POST_W[0]:
            m, wd = (y + top) / 2.0, min(top - y, POST_W[1])
            out.append((m - wd / 2.0, m + wd / 2.0))
        y = max(y, b1)
    return out


LAND_CLR = 0.20
POST_EDGE_IN = 0.10             # a post stops this far inside the board's ends


def r2_seat_cut(xj: float) -> cq.Workplane:
    """What the bridge endplate gives up for R2 (bronner / the user, 2026-12-02): the board reaches
    OPT_R2_X[1] over the endplate, so from its joint face xj to SEAT_CLR past the board's +X edge, over
    the board's Y extent, the endplate stands only to the board's underside (PLINTH_TOP): the SEAT.
    Where the board's underside parts reach past xj, the pocket goes on into it. A wall left between
    the seat and the raised band's edge thinner than MIN_WALL_2P goes too."""
    (_, bx1), (by0, by1) = OPT_R2_X, OPT_R2_Y
    ya, yb = _DB.ep_raised_y()
    y0, y1 = by0 - SEAT_CLR, by1 + SEAT_CLR
    y0 = ya - 1.0 if y0 - ya < D.MIN_WALL_2P else y0
    y1 = yb + 1.0 if yb - y1 < D.MIN_WALL_2P else y1
    cut = DK._box(xj - 1.0, bx1 + SEAT_CLR, y0, y1, PLINTH_TOP, PLINTH_TOP + 20.0)
    px1, py0, py1 = r2_pocket()
    if px1 > xj:
        cut = cut.union(DK._box(xj - 1.0, px1, py0, py1, TZ, PLINTH_TOP + 0.01))
    assert bx1 - max(px1, xj) >= POCKET_LEDGE, "R2's seat on the endplate is %.2f wide" % (bx1 - max(px1, xj))
    return cut


SEAT_CLR = 0.30                 # the board's +X edge to the endplate's step, and its ends to the band's


def optical_board() -> cq.Workplane:
    """STAND-IN: R2's outline (OPT_R2_X / OPT_R2_Y), flat at the plinth's height."""
    (x0, x1), (ya, yb) = OPT_R2_X, OPT_R2_Y
    return DK._box(x0, x1, ya, yb, PLINTH_TOP, PLINTH_TOP + OP.PCB_T)


# ── THE RIBBON'S OPTICAL END: J4, DECLARED (lead, 2026-11-23) ─────────────────────────────────────
# The optical board is being redesigned (no MCU: the brain board's STM32H743 reads its converters
# over a 20-way ribbon, elec/brain_board.py J4). Its shape is not decided, but where the ribbon lands
# on it is, here, so the harness measures a real end and the redesign has a fixed interface to keep:
#   * THE SAME PART AS THE BRAIN'S J4, a 2 x 10 1.27 mm vertical SMD header (HX PZ1.27, the socket
#     src/ribbon_socket.py draws), and THE SAME WAY ON EVERY PIN: an IDC ribbon is wire n = pin n
#     at both ends, so OPT_J4_PINOUT IS brain J4's order: both read elec/harness.py's OPT_RIBBON
#     (check_j4_mirror, below, holds this module to that one constant).
#   * ON THE UNDERSIDE (B), pointing -Z into a slot through the plinth: the strip's top face is
#     under the strings (optical_pickup.PCB_TOP), with no room for 7.4 mm of header and socket.
#     That makes the redesigned board two-sided for assembly: one part on B.
#   * AT THE BOARD'S +Y END SINCE 2026-12-01 (lead; R2, elec/optical_board.py): centre
#     (OPT_J4_XY), rows along Y, pin 1 at the -Y end as before. It was at the -Y end, on the sensor
#     row, where R2's emitters now come up through the board; and the -Y end is under the picking
#     hand, so the board grows there only underneath. The ribbon leaves the socket +X (toward the
#     endplate) and turns down through the slot to the body cavity, then to the brain on the -Y
#     wall: about 110 mm more ribbon than from the -Y end.
#   * R2's BOARD: x OPT_R2_X, y OPT_R2_Y. OWNER 2026-12-01: the board and its panel may reach -X
#     over the strip the pickup plate reserves for its screw (10.618 today, about to change with
#     M3 screws) and sit on the panel installed there; so R2 grows OPT_R2_EXT that way, not at
#     the -Y end under the picking hand. The stand-in below is drawn to it; the shelf under the
#     -X part, the trench under the board and the slot's plastic are branner's and follow.
#   * THE SLOT IS IN THE PLINTH AND THE PANEL ONLY (lead): a MIN_WALL_2P web each side in X, and
#     in Y it starts a web in from the plinth's -Y face. The side rails are nowhere near it
#     (asserted); if it ever reaches one, the header moves, not the rail.
# Plug the ribbon before the board goes down on the plinth (INSTALL_NOTES).
def _harness():
    """elec/harness.py, the one place a cable's way order is written down. It imports nothing
    but the standard library, so loading it builds no netlist (elec/brain_board.py would)."""
    import importlib.util
    import os
    import sys
    if "harness" in sys.modules:
        return sys.modules["harness"]
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "elec", "harness.py")
    spec = importlib.util.spec_from_file_location("harness", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["harness"] = mod
    spec.loader.exec_module(mod)
    return mod


OPT_J4_FP = "Connector_PinHeader_1.27mm:PinHeader_2x10_P1.27mm_Vertical_SMD"   # brain J4's footprint
OPT_J4_N = 10                                   # ways a row
OPT_J4_SIDE = "B"
OPT_J4_PINOUT = _harness().OPT_RIBBON           # way n = pin n: the brain's J4, one constant (elec/harness.py)
J4_BODY = (3.41, 12.70)                         # the footprint's F.Fab body, across x along the rows
J4_PLASTIC = 1.30                               # HX PZ1.27: 5.3 off the board, 4.0 of pin past its plastic
SLOT_WEB = D.MIN_WALL_2P                        # the plinth's wall either side of the slot
SLOT_CLR = 0.5                                  # socket to slot, along Y
OPT_J4_XY = (-26.46, 54.0)                      # J4's body centre, instrument mm (R2, lead 2026-12-01)
OPT_R2_EXT = 1.6                                # R2's reach -X over the neighbouring panel (elec/optical_board.py EXT_X;
                                                # 10.0 -> 1.6, the narrow board, bronner 2026-12-02)
OPT_R2_EP = 3.25                                # ...and +X over the bridge endplate (r2_seat_cut)
OPT_R2_X = (-32.16 - OPT_R2_EXT, -20.75 + OPT_R2_EP)   # R2's board: 16.26 wide
OPT_R2_Y = (-54.5, 70.0)                        # 5.5 / 3.5 past the old ends (-49.0, +64.5) for the two locating
                                                # holes (elec/optical_board.py MOUNT_EXT, bronner 2026-12-03)


def j4_socket_len() -> float:
    """The IDC socket along its rows: Samtec FFSD, N x 1.27 + 4.19 (src/ribbon_socket.py)."""
    return OPT_J4_N * 1.27 + 4.19


def j4_slot() -> tuple:
    """(x0, x1, y0, y1) of the ribbon slot through the plinth and the panel."""
    x0, x1 = optical_x()
    ya, _ = _DB.ep_raised_y()
    sx0, sx1 = x0 + SLOT_WEB, x1 - SLOT_WEB
    sy0 = OPT_J4_XY[1] - j4_socket_len() / 2.0 - SLOT_CLR
    sy1 = sy0 + j4_socket_len() + 2.0 * SLOT_CLR
    wl = DK.walls()
    assert wl["b0"] + SLOT_WEB < sy0 and sy1 < wl["b1"] - SLOT_WEB, (
        "the J4 slot reaches a side rail: move the header, not the rail", (sy0, sy1), wl)
    return sx0, sx1, sy0, sy1


def j4_centre() -> tuple:
    """(x, y) of J4's body centre in instrument mm: the strip's middle in X, in the slot in Y."""
    return OPT_J4_XY


def j4_pose() -> tuple:
    """(x, y, z) of J4's F.Fab body middle, 0.5 off the face it stands on (the board's underside):
    what new_boards_view.header_pose reads, the way every other board's header is measured."""
    cx, cy = j4_centre()
    return cx, cy, PLINTH_TOP - 0.5


def _j4_socket_z() -> float:
    """The socket's mating face, down from the board's underside."""
    from . import ribbon_socket as RS
    return PLINTH_TOP - RS.MOUTH


def j4_ribbon_exit() -> tuple:
    """Where the ribbon leaves the panel's underside, down into the body cavity."""
    from . import ui_panel as UP
    cx, cy = j4_centre()
    return cx + UP.IDC_BODY_R / 2.0 + 1.0 + UP.RIBBON_T / 2.0, cy, BZ


def j4_ribbon_in_slot() -> float:
    """The ribbon's length from the socket to the panel's underside: out +X, then down."""
    from . import ui_panel as UP
    cx, _ = j4_centre()
    return (j4_ribbon_exit()[0] - (cx + UP.IDC_BODY_R / 2.0)) + (_j4_socket_z() - UP.IDC_CABLE_M - BZ)


def j4_parts() -> list:
    """J4's plastic under the stand-in, the IDC socket on it, and the ribbon down the slot."""
    from . import ui_panel as UP
    cx, cy = j4_centre()
    bx, by = J4_BODY
    hdr = DK._box(cx - bx / 2, cx + bx / 2, cy - by / 2, cy + by / 2, PLINTH_TOP - J4_PLASTIC, PLINTH_TOP)
    L, r = j4_socket_len(), UP.IDC_BODY_R
    zm = _j4_socket_z()
    sock = DK._box(cx - r / 2, cx + r / 2, cy - L / 2, cy + L / 2, zm - UP.IDC_BODY_M, zm)
    zc = zm - UP.IDC_BODY_M - UP.IDC_GAP
    sock = sock.union(DK._box(cx - r / 2, cx + r / 2, cy - L / 2, cy + L / 2, zc - UP.IDC_COVER_M, zc))
    # the ribbon: out of the body/cover gap toward +X, then straight down the slot past the panel
    w, t = 2 * OPT_J4_N * 0.635, UP.RIBBON_T
    zr = zm - UP.IDC_CABLE_M
    xe = j4_ribbon_exit()[0]
    rib = DK._box(cx + r / 2, xe + t / 2, cy - w / 2, cy + w / 2, zr - t / 2, zr + t / 2)
    rib = rib.union(DK._box(xe - t / 2, xe + t / 2, cy - w / 2, cy + w / 2, BZ - 6.0, zr + t / 2))
    sx0, sx1, sy0, sy1 = j4_slot()
    assert sx0 < cx - r / 2 and xe + t / 2 < sx1 and sy0 < cy - L / 2 and cy + L / 2 < sy1, (
        "J4's socket or ribbon does not fit its slot")
    return [("optical_j4", hdr), ("optical_idc", sock), ("optical_idc_ribbon", rib)]


def _j4_piece(nm: str) -> cq.Workplane:
    return dict(j4_parts())[nm]


def check_j4_mirror() -> None:
    """The optical end carries brain J4's ways pin for pin (a straight-through IDC ribbon).

    Both ends are ONE constant, elec/harness.py's OPT_RIBBON (manual review M1, 2026-11-30):
    elec/brain_board.py builds its J4 from it and OPT_J4_PINOUT above is it. This used to read
    brain_board.py's pin table as text and compare two typed copies; a comment and two renamed
    nets in that file broke the read on a correct board. What is left to hold: this module's
    copy is still that tuple, and it has a way for every pin of the header."""
    ribbon = _harness().OPT_RIBBON
    bad = [(i + 1, x, y) for i, (x, y) in enumerate(zip(ribbon, OPT_J4_PINOUT)) if x != y]
    assert not bad and len(OPT_J4_PINOUT) == len(ribbon), (
        "optical J4 is not harness.OPT_RIBBON (pin, harness, optical): %s" % bad)
    assert len(OPT_J4_PINOUT) == 2 * OPT_J4_N, (
        "optical J4 has %d ways, its header %d pins" % (len(OPT_J4_PINOUT), 2 * OPT_J4_N))


def filler(slot: int, pos: int = PIECE_POS) -> cq.Workplane:
    a, b = slot_x(slot, pos)
    return _body(a, b)


# THE PICKUP SITS AT THE PIECE'S +X END (user, 2026-12-03): the opening's +X side is just the end
# wall, DL.END_WALL_T, and the optical board reaches that far over the piece and no further. So the
# pickup (opening, plate, jacks, retention) is PK_SHIFT +X of the piece's centre, and every coarse
# position puts it as far toward the bridge as the piece allows.
R2_OVER = DL.END_WALL_T                         # the optical board's reach -X over the pickup piece


def pk_shift() -> float:
    x0, x1, _ = piece_x()
    return (x0 - x1) / 2 - DL.END_WALL_T - DL.CAVITY_X / 2


def pk_ctr(pos: int = PIECE_POS) -> float:
    """The pickup's (and its opening's) centre x with the piece at `pos`."""
    return piece_x(pos)[2] + pk_shift()


def _cavity(ctr: float, grow: float = 0.0) -> cq.Workplane:
    return box_at(DL.CAVITY_X + 2 * grow, DL.CAVITY_Y + 2 * grow, (TZ - BZ) + 2,
                  x=ctr, y=DL.PLATE_CTR_Y, z=(BZ + TZ) / 2)


def rail_reach() -> float:
    """How far a rail stands in from its end wall at the bottom: the air between the wall and the
    tray's edge and the tray's chamfer, less the tray's drop onto it."""
    return DL.TRAY_AIR + DL.TRAY_CH - DL.TRAY_REST


def tray_slide_clear(step: float = 4.0) -> float:
    """The tray slid in from +Y along the rails, at its lowest setting: the most it ever shares with
    the piece (mm3). Run by hand (py -3.12 -m src.deck_v2_region) -- the gate only sees it home."""
    # (2026-12-03: the whole way in, from clear of the piece's +Y edge. It ENTERS LOW, ENTER_DROP
    # under its resting height, to pass under the +Y tenon -- the Y-clamp boss is 0.22 too tall to
    # pass it level -- and rises to resting height before its edges reach the rails.)
    piece, tray = pickup_piece(), pickup_plate()
    tb = tray.val().BoundingBox()
    out = DK.walls()["y1"] + 1.0 - tb.ymin              # the tray's -Y tip past the piece's +Y edge
    rise = END_WALL_Y1 + 3.0 - DL.PLATE_Y0              # its edges still short of the rails
    worst, dy = 0.0, out
    while dy >= -1e-9:
        dz = -ENTER_DROP if dy > rise else 0.0
        worst = max(worst, piece.intersect(tray.translate((0.0, dy, dz))).val().Volume())
        dy -= step
    return worst


ENTER_DROP = D.BEAD


def pickup_piece(pos: int = PIECE_POS) -> cq.Workplane:
    """v1's _pickup_piece at slot position `pos`: solid deck but for the cavity and the jacks' bores,
    the -Y skirt and the two end walls under it, the retention screw's relief and slot."""
    x0, x1, cp = piece_x(pos)
    c = pk_ctr(pos)
    body = _body(x0, x1).cut(_cavity(c))
    body = body.union(box_at(x0 - x1, SKIRT_T, BZ - DL.SKIRT_DEEP_BOT,
                             x=cp, y=-(DL.HY_CLAMP + SKIRT_T / 2), z=(BZ + DL.SKIRT_DEEP_BOT) / 2))
    ya = -DL.HY_CLAMP
    # the end walls, END_WALL_T thick, flush with the opening's X edges (2026-12-03: were WALL at the
    # piece's ends, with the plate's light flange between)
    hw = DL.CAVITY_X / 2
    for xe in (c + hw + DL.END_WALL_T / 2, c - hw - DL.END_WALL_T / 2):
        body = body.union(box_at(DL.END_WALL_T, END_WALL_Y1 - ya, BZ - DL.SKIRT_DEEP_BOT,
                                 x=xe, y=(ya + END_WALL_Y1) / 2, z=(BZ + DL.SKIRT_DEEP_BOT) / 2))
    # THE RAILS the tray lands on (DL.TRAY_CH): a 45 degree wedge along each end wall's bottom edge,
    # pointing inward, its face meeting the tray's chamfer when the tray's bottom is at the walls'
    for sg, xw in ((1.0, c + hw), (-1.0, c - hw)):
        zb, r = DL.SKIRT_DEEP_BOT, rail_reach()
        body = body.union(DL._prism_y([(xw + sg * 0.5, zb), (xw - sg * r, zb), (xw, zb + r),
                                       (xw + sg * 0.5, zb + r)], ya - 0.5, END_WALL_Y1))
    # the retention screw's relief over its boss, and its slot through the -Y skirt (v1's, after
    # every union: a later union would refill them)
    body = body.cut(box_at(DL.RET_RELIEF_W, DL.RET_RELIEF_Y1 - DL.RET_RELIEF_Y0,
                           DL.RET_RELIEF_Z1 - BZ + 0.5, x=c + DL.RET_DX,
                           y=(DL.RET_RELIEF_Y0 + DL.RET_RELIEF_Y1) / 2, z=(BZ - 0.5 + DL.RET_RELIEF_Z1) / 2))
    body = body.cut(box_at(DL.RET_SLOT_W, SKIRT_T + 2.0, BZ - DL.RET_SLOT_Z0, x=c + DL.RET_DX,
                           y=-(DL.HY_CLAMP + SKIRT_T / 2), z=(BZ + DL.RET_SLOT_Z0) / 2))
    # the jacks: each head captured in the solid deck from the top, through cadkit's counterbore
    for dx, jy in JACKS:
        body = cut_counterbore(body, DL.HEAD_POCKET_D, TZ - DL.JACK_HEAD_Z,
                               DL.JACK.shaft_clr_d + 0.4, TZ - (BZ - 1.0),
                               (c + dx, jy, TZ), (0.0, 0.0, -1.0),
                               print_up=FILL_UP, overshoot=1.0)
    # the bosses' reliefs in the underside. One that comes within two beads of the cavity's X wall
    # is opened INTO the cavity as a square slot: a round cut that just meets a wall leaves a knife
    # edge either side (the M3 boss's relief is tangent to it, 0.03 through)
    rd = DL.JACK.boss_od + D.BEAD
    for dx, jy in JACKS:
        body = body.cut(cyl(rd, DL.JACK_BOSS_RELIEF + 0.5, z=BZ - 0.5).translate((c + dx, jy, 0.0)))
        xf = x0 if dx > 0 else x1                                  # the piece's face on its side
        if abs(xf - (c + dx)) - rd / 2 < D.MIN_WALL_2P:            # under two beads: open it out
            body = body.cut(box_at(abs(xf - (c + dx)) + 0.5, rd, DL.JACK_BOSS_RELIEF + 0.5,
                                   x=(c + dx + xf + (0.5 if dx > 0 else -0.5)) / 2, y=jy,
                                   z=BZ - 0.5 + (DL.JACK_BOSS_RELIEF + 0.5) / 2))
        gap = abs(dx) - DL.CAVITY_X / 2 - rd / 2
        if gap < D.MIN_WALL_2P and abs(jy - DL.PLATE_CTR_Y) < DL.CAVITY_Y / 2 - rd / 2:
            sg = 1.0 if dx > 0 else -1.0
            xw = c + sg * (DL.CAVITY_X / 2 - 0.5)                  # just inside the cavity
            body = body.cut(box_at(abs(c + dx - xw), rd, DL.JACK_BOSS_RELIEF + 0.5,
                                   x=(c + dx + xw) / 2, y=jy, z=BZ - 0.5 + (DL.JACK_BOSS_RELIEF + 0.5) / 2))
        # the same where a relief comes within two beads of the retention relief's side wall (the -Y
    # jack's does)
        rel = dx - DL.RET_DX                                       # off the retention relief's centre
        gap = abs(rel) - rd / 2 - DL.RET_RELIEF_W / 2
        if gap < D.MIN_WALL_2P and DL.RET_RELIEF_Y0 + rd / 2 < jy < DL.RET_RELIEF_Y1 - rd / 2:
            sg = 1.0 if rel > 0 else -1.0
            xw = c + DL.RET_DX + sg * (DL.RET_RELIEF_W / 2 - 0.5)  # just inside the relief
            body = body.cut(box_at(abs(c + dx - xw), rd, DL.JACK_BOSS_RELIEF + 0.5,
                                   x=(c + dx + xw) / 2, y=jy, z=BZ - 0.5 + (DL.JACK_BOSS_RELIEF + 0.5) / 2))
    return heal(body)


def pickup_plate(pos: int = PIECE_POS) -> cq.Workplane:
    """v1's height plate, at the pickup's centre."""
    return DL.pickup_zplate.translate((pk_ctr(pos) - DL.PICKUP_X_NOM, 0.0, 0.0))


def _mount_hardware(pos: int = PIECE_POS) -> list:
    """The pickup, its three jacks (screw + insert nut) and its retention screw + insert: v1's
    _pickup_mount_components, at the pickup's centre."""
    from cadkit.fasteners import insert as f_insert, headed_screw, seated_insert, m4_button_screw
    c = pk_ctr(pos)
    # shown slid its whole X_SLIDE one way on the plate (SHOW_SLIDE: +1 against the +X end, -1
    # against the -X end)
    out = [("pickup", PM.pickup_demo().translate((c + SHOW_SLIDE * DL.X_SLIDE, DL.PK_CTR_Y, PM.PK_TOP)))]
    js, ji = None, None
    for dx, jy in JACKS:
        s = headed_screw(DL.JACK, DL.JACK_SCREW_L, head_d=DL.PJ_HEAD_D, head_h=DL.PJ_HEAD_H,
                         socket_af=2.5).translate((c + dx, jy, DL.JACK_HEAD_Z + DL.PJ_HEAD_H))
        n = f_insert(DL.JACK).translate((c + dx, jy, DL.JACK_MOUTH_Z))
        js = s if js is None else js.union(s)
        ji = n if ji is None else ji.union(n)
    out += [("pickup_jack_screw", js), ("pickup_jack_insert", ji)]
    g = m4_button_screw(DL.RET_SCREW_L).rotate((0, 0, 0), (1, 0, 0), 90)       # head -Y, tip +Y
    gb = g.val().BoundingBox()
    out.append(("pickup_ret_screw", g.translate((c + DL.RET_DX, DL.PK_YM - gb.ymax, DL.RET_SCREW_Z))))
    out.append(("pickup_ret_insert", seated_insert(M4, (c + DL.RET_DX, DL.PK_MAX_YM - DL.RET_BOSS_L,
                                                        DL.RET_SCREW_Z), (0, 1, 0))))
    return out


def check_jack_key() -> float:
    """The +X jack's socket, with the piece at its +X-most position, clears R2's -X edge by a 2.5
    key's corner and DL.KEY_CLR (a 90 degree key goes straight down into it). Returns the air.
    The edge is where R2 is to stop (R2_OVER over the piece, user 2026-12-03); the stand-in may
    still be the wide board until bronner's narrow one lands (r2_over_now says by how much)."""
    sx = pk_ctr(0) + DL.JACK_PX_OFF
    air = (piece_x(0)[0] - R2_OVER) - (sx + DL.KEY_HEX_R)
    assert air >= DL.KEY_CLR - 1e-6, (
        "the +X jack's socket at x %.2f: a 2.5 key's corner is %.2f from the optical board's edge "
        "(need %.2f)" % (sx, air, DL.KEY_CLR))
    return air


def parts(pos: int = PIECE_POS) -> list:
    check_j4_mirror()
    check_jack_key()
    # the board itself is src.new_boards_view's optical_board_pcb now (R2 is routed, 2026-12-02): the
    # outline stand-in optical_board() is no longer placed beside it
    out = [("deck_optical", kept(optical_panel))]
    out += [(nm, made_of(kept(_j4_piece, nm), m)) for nm, m in
            (("optical_j4", "nylon"), ("optical_idc", "nylon"), ("optical_idc_ribbon", "pvc"))]
    out += [
           ("deck_pickup", kept(pickup_piece, pos)), ("pickup_plate", kept(pickup_plate, pos))]
    for i in range(N_SMALL):
        out.append((f"deck_filler_{i + 1}", kept(filler, i, pos)))
    return out + _mount_hardware(pos)


def report() -> str:
    x0, x1 = optical_x()
    c = [round(pk_ctr(p), 2) for p in range(N_POS)]
    return (f"optical panel x {x0:.2f}..{x1:.2f} ({x1 - x0:.2f}); sensors at {sense_x():.2f}, "
            f"{SENSE_D} off the termination at {termination_x():.2f}\n"
            f"small panels: {N_SMALL} x {band_w():.2f} (pitch {pitch():.3f}), region {slot0_x():.2f}..{region_end():.2f}\n"
            f"piece {piece_w():.2f}, opening {DL.CAVITY_X:.2f}; pickup centre at the {N_POS} "
            f"positions {c}, each +-{DL.X_SLIDE} on the plate\n"
            f"R2 reaches {r2_over_now():.2f} over the piece (target {R2_OVER:.2f})")


def r2_over_now() -> float:
    return piece_x(0)[0] - OPT_R2_X[0]


if __name__ == "__main__":
    print(report())
    print("rails: reach %.2f; tray sliding in from +Y shares at most %.3f mm3 with the piece"
          % (rail_reach(), tray_slide_clear()))
