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


# THE MAGNETS (user, 2026-12-10; deck_v2.MAG_GROOVE_W): N52 discs MAG_D x MAG_T, K&J D32-N52 (3/16 x
# 1/8 in), glued face-flush in pockets in each tongue's tip. 2026-12-11 (user: keep a 1.6 floor in
# the groove over the bar): each pulls on a CHASSIS disc, K&J D31-N52 (3/16 x 1/16, MAG_CT), glued
# flush in a blind pocket in that floor (1.6 of plastic under it to glue to), through DK.MAG_CLR -- disc to disc, ~1.9 N a pair (a charge
# model scaled to K&J's 7.5 N rating), against ~0.3 N for a disc onto the bar through the floor.
# The chassis discs sit at every place a panel's disc can land: the middle of each filler slot
# over all the piece's positions (chassis_sites), and the optical panel's middle. Each filler and
# the optical panel have one a side; the piece one per slot it covers, a side. POLARITY: every
# chassis disc the same face up, every panel disc the other face down.
MAG_D, MAG_T = 3 / 16 * 25.4, 1 / 8 * 25.4    # 4.7625 x 3.175 (K&J sell them in inches, +-0.1)
MAG_CT = DK.CHASSIS_DISC_T                      # 1.5875, the chassis disc, in a blind pocket in the groove's floor
MAG_EDGE = 0.1                                  # the discs' tumbled edge round, as drawn
MAG_POCKET_CLR = 0.1                            # on the diameter: a glued slip fit (0.82 of tongue each side)
MAG_N_PER_N = 1.9                               # the rough pull of one disc pair through the gap, newtons
SITE_MERGE = 2.0                                # filler middles closer than this share a chassis disc


def _filler_mids() -> list:
    """The middle of every place a filler can sit, over every piece position, -X to +X."""
    return sorted({round(sum(slot_x(i, p)) / 2, 3) for p in range(N_POS) for i in range(N_SMALL)})


def pry_xs() -> list:
    """The blade's notches: every filler place's middle (the piece's stretch included) and the
    optical panel's."""
    return _filler_mids() + [sum(optical_x()) / 2]


def chassis_sites() -> list:
    """The chassis discs' x (one per wall each): the filler middles, two closer than SITE_MERGE
    shared at their midpoint, and the optical panel's middle."""
    out = []
    for x in _filler_mids():
        if out and x - out[-1][-1] < SITE_MERGE:
            out[-1].append(x)
        else:
            out.append([x])
    return [sum(g) / len(g) for g in out] + [sum(optical_x()) / 2]


def piece_mag_xs(pos: int = PIECE_POS) -> list:
    """The piece's discs: one over each filler place it covers. Those lie k pitches plus half a band
    in from its +X face (fillers +X of it) or that plus the piece's overrun of whole pitches (fillers
    -X of it); the disc sits between the two."""
    a = piece_x(pos)[0]
    n = int((piece_w() + GAP) // pitch())
    over = piece_w() + GAP - n * pitch()
    return [a - (k * pitch() + band_w() / 2 + over / 2) for k in range(n)]


def _mag_tongues(x0: float, x1: float, print_up, xs) -> cq.Workplane:
    """The straight tongue down each wall's groove, x1..x0, MAG_CLR over the groove's floor, and its
    discs' pockets at xs."""
    from cadkit.holes import teardrop_hole
    wl = DK.walls()
    zt = DK.groove_floor() + DK.MAG_CLR             # the tip
    tw = DK.MAG_GROOVE_W - 2 * DK.MAG_SIDE_CLR
    assert (tw - MAG_D - MAG_POCKET_CLR) / 2 >= D.BEAD, "the disc's pocket walls"
    out = None
    for yc in (wl["c0"], wl["c1"]):
        t = DK._box(x1, x0, yc - tw / 2, yc + tw / 2, zt, PZ + 0.01)
        for xm in xs:
            par = abs(print_up[2]) > 0.99
            cut = teardrop_hole(MAG_D + MAG_POCKET_CLR, MAG_T + 0.1 + 1.0, axis_point=(xm, yc, zt - 1.0),
                                axis_dir=(0, 0, 1), print_up=print_up,
                                round_because="along the build: the panel prints deck-down" if par else None)
            t = t.cut(cut)
        out = t if out is None else out.union(t)
    return out


def _disc(t: float, x: float, y: float, z0: float) -> cq.Workplane:
    """A K&J disc, MAG_D x t, its axis along Z, bottom face at z0."""
    return (cq.Workplane("XY", origin=(x, y, z0)).circle(MAG_D / 2).extrude(t)
            .edges().fillet(MAG_EDGE))


def magnet_parts(pos: int = PIECE_POS) -> list:
    """Every disc as drawn: the panels' D32-N52 face-flush in the tongues' tips, the chassis'
    D31-N52 flush with the top of the groove's floor, one under each panel disc's place."""
    wl = DK.walls()
    zt = DK.groove_floor() + DK.MAG_CLR
    xs = [sum(slot_x(i, pos)) / 2 for i in range(N_SMALL)] + piece_mag_xs(pos) + [sum(optical_x()) / 2]
    out = []
    for k, yc in enumerate((wl["c0"], wl["c1"])):
        out += [(f"deck_magnet_{k}_{j}", _disc(MAG_T, x, yc, zt)) for j, x in enumerate(xs)]
        out += [(f"chassis_magnet_{k}_{j}", _disc(MAG_CT, x, yc, DK.groove_floor() - MAG_CT))
                for j, x in enumerate(chassis_sites())]
    return out


def mag_counts() -> dict:
    """Discs per instrument: in the panels and in the chassis."""
    return {"panel": 2 * (N_SMALL + len(piece_mag_xs()) + 1), "chassis": 2 * len(chassis_sites())}


def _body(x0: float, x1: float, print_up=FILL_UP, xs=None) -> cq.Workplane:
    """A region panel x1 (-X) .. x0 (+X): the skin over the walls, v1's solid 6.4 deck between
    them, the straight tongue down each wall's groove with its magnets (2026-12-10: was the
    dovetail; see deck_v2.MAG_GROOVE_W)."""
    wl = DK.walls()
    w = DK._box(x1, x0, wl["y0"], wl["y1"], PZ, TZ)
    w = w.union(DK._box(x1, x0, wl["b0"] + DK.SKIRT_CLR, wl["b1"] - DK.SKIRT_CLR, BZ, PZ + 0.01))
    return w.union(_mag_tongues(x0, x1, print_up, [(x0 + x1) / 2] if xs is None else xs))


def optical_panel() -> cq.Workplane:
    x0, x1 = optical_x()
    ya, yb = _DB.ep_raised_y()
    w = _body(x1, x0, print_up=(-1.0, 0.0, 0.0))      # it prints +X -> -X (below)
    w = w.union(DK._box(x0, x1, ya, yb, TZ - 0.01, PLINTH_TOP))
    sx0, sx1, sy0, sy1 = j4_slot()
    # TRIAL 2026-12-09 (the header turned, rows along X): a POCKET for the socket, as deep as the socket and its cover,
    # across the panel's whole width, and a slot through the floor only where the ribbon goes down. (A slot through
    # the panel as wide as the socket would cut the panel's +Y end off.)
    from . import ui_panel as UP
    zf = _j4_socket_z() - UP.IDC_BODY_M - UP.IDC_GAP - UP.IDC_COVER_M - 0.5
    w = w.cut(DK._box(sx0, sx1, sy0, sy1, zf, PLINTH_TOP + 0.01))
    rw = 2 * OPT_J4_N * 0.635 / 2.0 + 0.5
    rye = j4_ribbon_exit()[1]
    w = w.cut(DK._box(OPT_J4_XY[0] - rw, OPT_J4_XY[0] + rw, rye - UP.RIBBON_T / 2.0 - 0.5, sy1, BZ - 3.0, zf + 0.01))
    # THE PANEL PRINTS +X -> -X (the user, 2026-12-02), so the slot's -X web is its roof: in the deck
    # it bridges between the slot's two ends, but the plinth's part of it stood on nothing ("an
    # unbridgable overhang near the ribbon connector cutout. If we remove the circled area it should
    # print"). The plinth has no -X web beside the slot: the slot is open to the panel's -X edge there.
    if sx0 > x0:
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
    if sx0 > x0:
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
R2_HOLE = (-24.98, 60.74)       # the round NPTH 3.10 (bronner's geom), world: on the plinth's printed pin
R2_SLOT = (-24.98, -50.2)       # the 3.40 x 3.5 slot, long in Y (0.3 toward -Y since the six-layer board, 2026-12-10)
PIN_D = 2.80                    # 0.10 a side in the 3.00 holes, nominal (a printed pin: coupon it)
PIN_UP = D.BEAD                 # its top over the board's top
PIN_CH = 0.4                    # the top's lead-in
LIP_CLR = 0.2                   # round the lid's tab, and the boss's top under the ear
LIP_LEAD = 0.5                  # the 45 deg flare round the mouth of the endplate lip's slot
LIP_IN = 0.6                    # the lip's +Y face short of the lid's -Y end (room to swing the lid in)
EAR_SCREW = 8.0                 # M3 x 8, from underneath (10 from the top until 2026-12-09)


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
    # THE PIN: at the +Y round hole (x and y). The -Y slot takes the lid's one screw (owner 2026-12-09)
    assert x0 + 3.0 < R2_HOLE[0] < x1 - 3.0 and by0 < R2_HOLE[1] < by1, "the R2 pin is off the plinth"
    # ...on a POST of its own down to the pocket's floor (the pocket under the board's parts runs under it)
    w = w.union(DK._box(R2_HOLE[0] - 1.7, R2_HOLE[0] + 1.7, R2_HOLE[1] - 1.7, R2_HOLE[1] + 1.7, TZ - 0.01, PLINTH_TOP))
    for b in _r2_boxes():
        assert not (b[0] - 0.2 < R2_HOLE[0] + 1.7 and b[1] + 0.2 > R2_HOLE[0] - 1.7 and b[2] - 0.2 < R2_HOLE[1] + 1.7 and b[3] + 0.2 > R2_HOLE[1] - 1.7), "an underside part stands in the pin's post: %s" % (b,)
    w = w.union(_pin(*R2_HOLE))
    ex, ey = OC.ear_axis()
    assert abs(ex + cx - R2_HOLE[0]) < 0.05 and abs(ey + cy - R2_HOLE[1]) < 0.05, "the board's round hole (%.2f, %.2f) is not on R2_HOLE" % (ex + cx, ey + cy)
    # the +Y END STOP: the plinth carried on past the board's end, SEAT_CLR off it, out to the deck's +Y face,
    # LIP_CLR under the board's top
    # (NO END STOP past the board's +Y end since 2026-12-09, owner: "you can remove the bump on the panel". The pin
    # locates the board; the lid is held by the endplate's lip at +X.)
    # THE LID'S ONE M3 x 8 COMES UP FROM UNDERNEATH at the -Y slot (owner 2026-12-09, src/optical_comb.py NUT_S):
    # head on a pad under the plinth, through the plinth and the board's slot into a thin square nut hidden in the
    # lid. The panel, board, strip and lid are assembled off the instrument.
    # (a CLEARANCE hole, not self-tap: a screw threaded in the plinth AND in the nut would never draw the nut down)
    from cadkit.fasteners import cut_clearance
    hx, hy = R2_SLOT
    sx_, sy_ = OC.dims()["holes"][0]
    assert abs(sx_ + cx - hx) < 0.05 and abs(sy_ + cy - hy) < 0.05, "the board's slot (%.2f, %.2f) is not on R2_SLOT" % (sx_ + cx, sy_ + cy)
    assert x0 + 3.0 < hx < x1 - 3.0 and by0 < hy < by1, "the -Y screw is off the plinth"
    # THE HEAD'S BORE (2026-12-10): the panel is solid from BZ to the plinth here, so the head goes up a bore from
    # the underside to its seat R2_PAD under TZ, and the shank's clearance goes on from there through the plinth.
    from cadkit.fasteners import cut_counterbore
    up_ = (-1.0, 0.0, 0.0)
    w = cut_counterbore(w, R2_HEAD_D, (TZ - R2_PAD) - BZ, DL.JACK.clr_d((0.0, 0.0, 1.0), up_), PLINTH_TOP - BZ,
                        (hx, hy, BZ), (0.0, 0.0, 1.0), print_up=up_, overshoot=0.5)
    # THE -Y TOOTH (trial 2026-12-09): the board's end edge has a notch R2_NOTCH wide and deep (elec/optical_board.py
    # NOTCH_*) on this tooth, flush with the board's top: it stops the board turning about the +Y pin
    nx = cx + R2_NOTCH[0]
    w = w.union(DK._box(nx - R2_NOTCH[1] / 2.0 + 0.1, nx + R2_NOTCH[1] / 2.0 - 0.1, by0 - 1.2, by0 + R2_NOTCH[2] - 0.15, TZ - 0.01, bt))
    w = w.union(DK._box(x0, x1, by0 - 1.2, by0 - SEAT_CLR, TZ - 0.01, PLINTH_TOP))
    tip = TZ - R2_PAD + EAR_SCREW - bt                 # the screw's tip over the board's top
    assert abs(tip - OC.SCREW_TIP) < 0.01 and EAR_SCREW == OC.SCREW_L, "the lid's screw as drawn (optical_comb.SCREW_TIP) is not the plinth's: %.2f" % tip
    lo_, hi_ = OC.NUT_FLOOR + 1.0, OC.NUT_FLOOR + OC.NUT_T + OC.NUT_CLR
    assert lo_ <= tip - 0.16 and tip + 0.16 <= hi_, "the M3 x %g's tip is %.2f over the board" % (EAR_SCREW, tip)
    return w


def r2_ep_lip(cut_only: bool = False) -> cq.Workplane:
    """TRIAL 2026-12-09: the LIP ON THE BRIDGE ENDPLATE over the lid's +X tab (src/optical_comb.py tab_box): a
    block beside the board's +X edge, past the last bearing, with the tab's slot in it, open toward -X. The lid
    hooks under it tilted and swings down; the one screw at -Y does the rest."""
    from . import optical_comb as OC
    cx, cy = (OPT_R2_X[0] + OPT_R2_X[1]) / 2.0, (OPT_R2_Y[0] + OPT_R2_Y[1]) / 2.0
    bt = _board_top()
    tx0, tx1, ty0, ty1, tz0, tz1 = OC.tab_box()
    tx0, tx1, ty0, ty1 = tx0 + cx, tx1 + cx, ty0 + cy, ty1 + cy
    tz0, tz1 = tz0 - OP.PCB_T + bt, tz1 - OP.PCB_T + bt
    wl = D.MIN_WALL_2P + LIP_LEAD            # the walls carry the mouth's lead-in and stay two beads there
    x0 = OPT_R2_X[1] + SEAT_CLR
    lip = DK._box(x0, tx1 + LIP_CLR + wl, ty0 - LIP_CLR - wl, ty1 + LIP_CLR + wl,
                  PLINTH_TOP - 0.01, tz1 + LIP_CLR + wl)
    slot = DK._box(OPT_R2_X[1], tx1 + LIP_CLR, ty0 - LIP_CLR, ty1 + LIP_CLR, tz0 - LIP_CLR, tz1 + LIP_CLR)
    # the endplate slides on toward -X with the lid already down (owner 2026-12-09): the slot's mouth flares 45 deg
    # so the tab finds it
    sy, sz = (ty1 - ty0) + 2 * LIP_CLR, (tz1 - tz0) + 2 * LIP_CLR
    mouth = (cq.Workplane("YZ", origin=(x0 - 0.01, (ty0 + ty1) / 2.0, (tz0 + tz1) / 2.0))
             .rect(sy + 2 * LIP_LEAD, sz + 2 * LIP_LEAD).extrude(LIP_LEAD, taper=45))
    # THE SLOT IS CUT FROM THE ENDPLATE AS WELL AS FROM THE LIP'S BLOCK (2026-12-10: the endplate's own plastic
    # stood in it, 12.6 mm3 of the lid's tab inside the endplate): direct_bench cuts `slot` before it adds `lip`
    slot = slot.union(mouth)
    return slot if cut_only else lip.cut(slot)


R2_NOTCH = (4.5, 3.0, 1.2)       # the board's -Y edge notch: its middle from the board's centre line, width, depth
R2_PAD, R2_PAD_D = 0.30, 7.0    # the head's seat, this far under TZ: it sets how far the tip comes up
R2_HEAD_D = 6.5                 # the bore the M3 cap head (5.5) goes up, from the panel's underside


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
        if f["ref"] == "J4":                     # the header has its own pocket (j4_slot), in the panel and the endplate
            continue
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
    # TRIAL 2026-12-09: the turned header's socket overhangs the board's +X edge: its pocket goes on into the endplate
    from . import ui_panel as UP
    sx0, sx1, sy0, sy1 = j4_slot()
    zf = _j4_socket_z() - UP.IDC_BODY_M - UP.IDC_GAP - UP.IDC_COVER_M - 0.5
    if sx1 > xj:
        cut = cut.union(DK._box(xj - 1.0, sx1, sy0, sy1, zf, PLINTH_TOP + 0.01))
        rw = 2 * OPT_J4_N * 0.635 / 2.0 + 0.5
        if OPT_J4_XY[0] + rw > xj:
            # THE RIBBON'S GROOVE RUNS DOWN TO WHERE THE ENDPLATE ENDS (2026-12-10): the ribbon lies in X here, its
            # +X edge strip past the joint face, and a flat ribbon cannot step sideways, so the strip needs its way
            # down the endplate's -X face as far as the plastic goes (solid from BZ - 3 to about -38.5 at this Y).
            cut = cut.union(DK._box(xj - 1.0, OPT_J4_XY[0] + rw, j4_ribbon_exit()[1] - UP.RIBBON_T / 2.0 - 0.5, sy1, R2_RIBBON_Z, zf + 0.01))
    # the panel's -Y TOOTH (r2_mount) stands past the joint face in the board's notch: its room, SEAT_CLR round it
    tx_ = (OPT_R2_X[0] + OPT_R2_X[1]) / 2.0 + R2_NOTCH[0] + R2_NOTCH[1] / 2.0 - 0.1
    if tx_ > xj:
        cut = cut.union(DK._box(xj - 1.0, tx_ + SEAT_CLR, by0 - 1.2 - SEAT_CLR, by0 + R2_NOTCH[2] - 0.15 + SEAT_CLR,
                                TZ - 0.02, PLINTH_TOP + 0.01))
    assert bx1 - max(px1, xj) >= POCKET_LEDGE, "R2's seat on the endplate is %.2f wide" % (bx1 - max(px1, xj))
    return cut


R2_RIBBON_Z = -39.5             # the ribbon groove's foot: just under the endplate's solid at the header's Y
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
OPT_J4_XY = (-23.08, 52.14)   # TRIAL 2026-12-09 (bronner, owner: turn the header, last at +Y); was (-26.46, 54.0), rows along Y
_OLD_J4_XY = (-26.46, 54.0)                      # J4's body centre, instrument mm (R2, lead 2026-12-01)
OPT_R2_EXT = 1.6                                # R2's reach -X over the neighbouring panel (elec/optical_board.py EXT_X;
                                                # 10.0 -> 1.6, the narrow board, bronner 2026-12-02)
OPT_R2_EP = 4.55                                # ...and +X over the bridge endplate (r2_seat_cut)
OPT_R2_X = (-32.16 - OPT_R2_EXT, -20.75 + OPT_R2_EP)   # R2's board: 16.26 wide
OPT_R2_Y = (-52.8, 63.54)                       # 5.5 / 3.5 past the old ends (-49.0, +64.5) for the two locating
                                                # holes (elec/optical_board.py MOUNT_EXT, bronner 2026-12-03)


def j4_socket_len() -> float:
    """The IDC socket along its rows: Samtec FFSD, N x 1.27 + 4.19 (src/ribbon_socket.py)."""
    return OPT_J4_N * 1.27 + 4.19


def j4_slot() -> tuple:
    """(x0, x1, y0, y1) of the ribbon slot through the plinth and the panel. TRIAL 2026-12-09: the header's rows run
    along X (the socket is 16.89 that way, wider than this panel: the neighbouring panel and the endplate need a
    notch each, NOT DRAWN), and the ribbon leaves toward +Y, then down."""
    from . import ui_panel as UP
    cx, cy = OPT_J4_XY
    L, r = j4_socket_len(), UP.IDC_BODY_R
    sx0, sx1 = cx - L / 2.0 - SLOT_CLR, cx + L / 2.0 + SLOT_CLR
    sy0 = cy - r / 2.0 - SLOT_CLR
    sy1 = j4_ribbon_exit()[1] + UP.RIBBON_T / 2.0 + SLOT_CLR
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
    return cx, cy + UP.IDC_BODY_R / 2.0 + 1.0 + UP.RIBBON_T / 2.0, BZ


def j4_ribbon_in_slot() -> float:
    """The ribbon's length from the socket to the panel's underside: out +Y, then down."""
    from . import ui_panel as UP
    _, cy = j4_centre()
    return (j4_ribbon_exit()[1] - (cy + UP.IDC_BODY_R / 2.0)) + (_j4_socket_z() - UP.IDC_CABLE_M - BZ)


def j4_parts() -> list:
    """J4's plastic under the stand-in, the IDC socket on it, and the ribbon down the slot (rows along X)."""
    from . import ui_panel as UP
    cx, cy = j4_centre()
    by, bx = J4_BODY
    hdr = DK._box(cx - bx / 2, cx + bx / 2, cy - by / 2, cy + by / 2, PLINTH_TOP - J4_PLASTIC, PLINTH_TOP)
    L, r = j4_socket_len(), UP.IDC_BODY_R
    zm = _j4_socket_z()
    sock = DK._box(cx - L / 2, cx + L / 2, cy - r / 2, cy + r / 2, zm - UP.IDC_BODY_M, zm)
    zc = zm - UP.IDC_BODY_M - UP.IDC_GAP
    sock = sock.union(DK._box(cx - L / 2, cx + L / 2, cy - r / 2, cy + r / 2, zc - UP.IDC_COVER_M, zc))
    # the ribbon: out of the body/cover gap toward +Y, then straight down the slot past the panel
    w, t = 2 * OPT_J4_N * 0.635, UP.RIBBON_T
    zr = zm - UP.IDC_CABLE_M
    ye = j4_ribbon_exit()[1]
    rib = DK._box(cx - w / 2, cx + w / 2, cy + r / 2, ye + t / 2, zr - t / 2, zr + t / 2)
    rib = rib.union(DK._box(cx - w / 2, cx + w / 2, ye - t / 2, ye + t / 2, BZ - 6.0, zr + t / 2))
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
    the piece (mm3). Run by hand (python3.12 -m src.deck_v2_region) -- the gate only sees it home."""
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
    body = _body(x0, x1, xs=piece_mag_xs(pos)).cut(_cavity(c))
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
    return out + _mount_hardware(pos) + magnet_parts(pos)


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
