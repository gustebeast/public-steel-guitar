# -*- coding: utf-8 -*-
"""A PRINTED HORIZONTAL DRILL PRESS round a hex-shank chuck (SHOP TOOL; user 11-30, after the drill clamp).

It drills the instrument's holes and nothing else: the END holes of the 641 mm wall bars, the
anchor holes through their faces, and the tie holes through the 304 datum and floor bars. The chuck
lies along the table and feeds sideways on two hardened rods; any drill or impact driver turns its hex.

FRAME (the table's, as built and as seen in the viewer): Z up, the table top z = 0. The drill's
axis runs along X at height AXIS_Z over y = 0, the bit pointing +X, the handle straight up.
x = 0 is the head posts' front face: the press is at -X of it, the work at +X. Stations ON THE
DRILL are measured back from the chuck's tip (U_*: u mm behind the tip is world x = tip - u).

PARTS
  BASE    ONE print, flat on the table (builds -Z -> +Z). Behind x = 0 the rod frame: four posts
          hold the two rods' ends (a set screw down onto each); two flat rails, the head's sill and
          the tail's chevron tie (bent back round the clamp) join them. The tail posts are the
          sled's back stop, the head posts its front stop (the deepest hole); an M4 x 40 in the
          -Y head post, turned from the front, stops it sooner. In front of it the WELL (a thin floor) and the SHELF, a block whose flat top is
          a bed plate and half a wall bar's thickness under the bit and whose face toward the drill (the THRUST
          FACE) stands square to it. A RAIL on the shelf's top and a KEY on the well's floor, on
          the bit's line, are what the printed work holders register on. Nothing is wider than
          the posts.
  RODS    2x McMaster 6112K44, 8 mm hardened 1055, 200 long, at (y +-YR, AXIS_Z): the bit is on
          the line between them. They slide in from behind the tail and overhang it.
  SLED    rides the rods on TWO LM8UU bushings (one per housing, pressed in from behind, each
          housing pinched by an M4 x 20 from the top). Its PLATE stands round the chuck's black
          sleeve; three pins on the plate's back carry SIX 608 bearings (two a pin) that the
          chuck's silver ring runs between. The top pin is on an ARM of the plate (a hinge web,
          a slit, an M4 x 20 pinch) drawn down until the ring has no play. The ring's coned front
          edge seats on the plate's bore: the chuck goes in from behind and stops there. A pad
          under the -Y housing is where the depth stop lands.
  NUTS    (x3) a printed barrel with a heat-set insert on each pin's end: an M4 x 40 from the
          plate's front clamps the two bearings' inner races between the pin's shoulder and it.
  CHUCK   McMaster 28055A72 (src.chuck), bought. A drill or an impact driver on its hex turns
          it and feeds it; everything on it turns, so nothing clamps it.
  BEDS    (x2) a loose plate on the shelf's rail under a wall bar lying flat, one per end hole: its
          thickness, its ridge and its nose place the cut.
  CRADLES (x4) a loose block under a tie bar standing in the well, one per hole row: its ledge
          and its tower place the cut, off the floor and the key.
  REST    a loose block as tall as shelf and bed, under the far end of a wall bar.
  SPACERS loose blocks for the wall bar's anchor holes (two risers, an end gauge).

SETUPS (python -m src.drill_press prints the spacer table)
  end0 / end1   a wall bar FLAT on bed a / b, its end flush with the bed's nose, an edge on the
                ridge: the two M3 tap holes in each end.
  datum / floor a tie bar STANDING on its cradle, its back on the thrust face, its end on the
                cradle's tower: the four tie holes (and their counterbores).
  anchor        a wall bar standing in the well on an anchor riser, its +X end flush with the
                anchor end gauge (on the table, against the base's -Y side): the four anchor holes.

CHECKS: python -m src.drill_press (clearances, install paths), tools/dp_overlaps.py (every setup,
both ends of the stroke), coupons/drill_press/export.py (print-posed STEPs, plates).
"""
from __future__ import annotations

import math

import cadquery as cq

from . import chuck as CH
from .helpers import ball_bearing

from cadkit.fasteners import (HEAT_SET, M4 as _M4, M4_BUTTON_HEAD_H, NUT, _rot_z_onto, clearance_cutter,
                              fitted_insert, fitted_insert_cutter, m4_button_screw)
from cadkit.bearings import bearing_axle, printed_pin_d
from cadkit.holes import shaft_hole, teardrop_hole
from cadkit.mesh_parts import placed

B = 0.8                                      # one bead (0.8 nozzle)

# ── THE CHUCK (user 11-30: the drill's own clamp would not hold it; hold a hex-shank chuck in the
#    press and drive its hex with any drill or impact driver). src.chuck is the bought part,
#    McMaster 28055A72, on its own axis: x = 0 its silver ring's rear face, the bit toward +X ──
BIT_D = CH.BIT_D
BIT_GAP = 4.0                                # the retracted bit's tip off the metal it will cut (user 11-30)
HOLE_MAX = 12.7 + 2.3                        # 15.0: the deepest cut the instrument needs -- a tie bar's 12.7 and the
                                             # bit's point (1.4 at 4.5) out its back. The wall bars' end holes are
                                             # 10.5 at most (direct_bench._wall_bar: an M3 x 20's reach + 2)
END_HOLE_MAX = 10.5

# ── THE FIT: upright round holes on the 0.8 nozzle shrink ~0.6; the measured snug slide is
#    shaft + 0.85 drawn (polymaker-hole-fit). Sideways (teardrop) holes go through cadkit fit=True ──
SHAFT_FIT = 0.85
ROD_D, ROD_L = 8.0, 200.0                    # McMaster 6112K44 (x2)
                                             # the rods' seats: cadkit.holes.shaft_hole (8.30 sideways: coupons/shaft_fit,
                                             # 2026-12-01, the second tightest of 8.25..8.40 "fits best")
LM_ID, LM_OD, LM_L = 8.0, 15.0, 24.0         # LM8UU (Bearings Direct LM08UU, sealed, x2)
LM_BORE = LM_OD + 0.6                        # 15.6 drawn, 15.0 AS PRINTED: line to line on the bushing (user 12-01: at
                                             # + 0.85 a bushing slid in and out with its pinch tight). The slit lets
                                             # the housing spring open to take it; the pinch then has it at once

# ── the M4 x 20 pinch (user 11-25: M4s on hand): head on one cheek, across a slit, into an
#    insert in the other cheek. The cheeks and the slit are its length ──
PINCH_L, PINCH_W = 20.0, 2 * B

# ── THE ROLLERS: the chuck turns, all of it, so it runs between SIX 608 skate bearings (user 11-30:
#    eight on hand), two on each of three pins round the silver ring. Two pins are fixed; the third
#    is on an ARM of the sled's plate that a pinch screw draws down onto the ring ──────────────
BRG_ID, BRG_OD, BRG_W = 8.0, 22.0, 7.0       # a 608
ROLL_CLR = 0.0                               # the sled is DRAWN CLAMPED (user 12-01): the three rollers on the ring, the
                                             # bore round, the slit's faces parallel. It PRINTS with the arm swung open
BAND_T = B                                   # 0.8: a TPU BAND stretched over the silver ring, the rollers run on it
                                             # (user 12-01: steel on steel is loud; one bead squashes ~0.05 at the
                                             # clamp's load -- an estimate). 0 = no band, rollers on the ring
BAND_ID = CH.RING_D - 1.2                    # 43.8 as printed: 2.7 % stretch onto the 45 ring (user 12-01: undersize
                                             # it so it stretches and locks; the ring's knurl holds it too)
TYRE_ID = BRG_OD - 0.6                       # 21.4: THE OTHER WAY to try (user 12-01), a tyre on each bearing in
                                             # place of the band -- same 0.8, so the same plates serve either. Not both
BAND_END = (1.0, 1.0)                        # its ends inside the ring's rear face / behind the plate's rear face
ROLL_R = CH.RING_D / 2 + BAND_T + BRG_OD / 2 + ROLL_CLR   # 34.3: the pins off the axis
ROLL_DEG = (90.0, 210.0, 330.0)              # the pins round the axis (from +Y toward +Z): the first is the arm's
STUB_D = printed_pin_d("608")                        # 8.2 (user 12-01: 8.0 fits well, a bit tighter wanted; 8.1 printed still loose). A pin: printed, upright, an M4 x 40 through it. Drawn AT the 608's bore:
                                             # retractable-cable-spool's axles (PETG-GF, 0.8 nozzle, upright) fit their
                                             # 608s at 8.0 and measured "a touch loose" at 7.95 (its params.AXLE_PRINT_D)
BOSS_D, BOSS_L = 12.0, 1.8                   # a pin's shoulder: on a bearing's inner race only
STUB_L = BRG_W - 0.2                         # 6.8: a pin carries ONE bearing (user 12-01: the rear bearings stood 0.5
                                             # off the chuck). The sled's pins carry the front three, the REAR CLAMP's
                                             # pins the rear three; the M4 x 40 draws the two pins' shoulders onto the
                                             # pair's inner races. The pins do not touch: 0.4 between their ends
PIN_FLOAT_D = 5.0                            # the screw's hole through a SLED pin: the rear clamp finds its own
                                             # centre on the ring (+-0.5) before the three screws are tightened
NUT_L = 11.6                                 # the arm roller's NUT: a printed barrel, an M4 insert slid into its far end.
                                             # Only the insert's KNURL is in plastic (user 12-01), its pilot stands out
BORE_SHRINK = 0.6                            # an upright round hole prints this much under its drawn diameter
PLATE_BORE_FIT = CH.SLEEVE_D[0] + 1.2        # 43.8 AS PRINTED: 0.6 clear of the turning black sleeve all round. The
                                             # ring (45) does not pass: its coned front edge SEATS on the bore's rim,
                                             # the chuck's forward stop (the one place the sled touches the chuck)
PLATE_BORE = PLATE_BORE_FIT + BORE_SHRINK    # 44.4 drawn
RING_SEAT = round(CH.RING_L - CH.RING_EDGE[1] * (1 - (PLATE_BORE_FIT - CH.SLEEVE_D[0]) / (CH.RING_D - CH.SLEEVE_D[0])), 2)
                                             # 17.0: the ring's rear face behind the plate's rear face, seated
ARM_DEG = (45.0, 135.0)                      # the arm: from its HINGE (a web left at the plate's rim) to its SLIT
HINGE_T, SLIT_W = 3 * B, 0.0                 # the web; the slit CLAMPED: SHUT. The plates are DRAWN with the pinch
                                             # screws run right home (user 12-01: "round / flat when fully closed" --
                                             # the user runs them till they bottom, it holds "super locked"): the two
                                             # faces of each slit flat on each other, the bores round
ARM_SQUEEZE = 1.1                            # .. and the arm's roller this far INSIDE where it would just touch: what
                                             # the 2.4 slit of the printed pair gave when run shut (its outer end met
                                             # first, 2.1 deg, 1.07 at the roller). It goes into the TPU band, the
                                             # pins and the hinge; the drawn arm roller overlaps the band by it
ARM_LIFT = 0.6                               # AS PRINTED the arm is swung open about its web: its roller this far off
                                             # the band (ARM_SQUEEZE + ARM_LIFT from where it is drawn). Printed, the
                                             # bore is not round and the slit is a taper (~3.7 at the screw)
HINGE_L, HINGE_RELIEF = 8.0, 3.0             # the web's free length along the rim, and the pocket under it. SIZED (user
                                             # 11-30: balance strength and bending): the pin, 28 from the web, moves
                                             # 0.5 for a 1 deg bend; a web t thick and L long strains t * angle / 2L --
                                             # 0.26 % at 2.4 x 8 (1.05 % at the 2 mm the bare cut left, near PETG-GF's
                                             # yield). It carries only half the roller's preload (~25 N on 29 mm2)
LUG_R = (39.0, 52.0)                         # the pinch's lugs, off the axis (the screw midway)

# ── the frame ───────────────────────────────────────────────────────────────────────────────
AXIS_Z = 49.2                                # the drill's axis over the table: the lower lug 2 off it. (No
                                             # lower would serve: a wall bar's face holes need half its height.)
YR = 55.0                                    # the rods at y = +-YR, z = AXIS_Z: the +Y housing 2 off the loose jaw, open

# ── the sled ────────────────────────────────────────────────────────────────────────────────
YOKE_T = 15 * B                              # 12: the PLATE, in front of the ring, round the black sleeve
YOKE_R = ROLL_R + 7.0                        # 40.75: the plate, a ring out past the pins
ARM_H = 10.0                                 # the yoke's arms to the housings, each side of the axis
HOUSE_D = LM_BORE + 2 * 6 * B                # 25.45
HOUSE_L = 35 * B                             # 28: one bushing, the lip in front of it, the lead-in behind
LM_LIP = 2 * B                               # the lip at the housing's front (on the bed); the rear is open
LM_LEAD = 2 * B                              # a 45 deg lead-in at the open mouth
HOUSE_PIN_W = LM_BORE / 2 + 2 * B + _M4.insert_pilot_d / 2    # 12.45: a housing's pinch screw, two beads off the bushing
                                                              # (user 12-01: it sat a whole wall further out than it need)
HOUSE_LUG_W = HOUSE_PIN_W + _M4.insert_pilot_d / 2 + 2 * B    # 17.1: its lug's outer face
# THE DEPTH STOP (user 11-30): one M4 x 40 through a heat-set insert in the -Y HEAD POST, its head at
# the post's front face (turned from the front, in the open), its tip toward the sled. Fed right up,
# the sled's housings land on the head posts themselves: the DEEPEST hole. Turn the screw in and its
# tip stands out behind the post, onto the PAD under the -Y housing: a shallower hole. The thread
# alone holds it (the depth need not be fine).
STOP_PAD_R, STOP_PAD_L = 8 * B, 10.0
STOP_Y, STOP_D = -YR, HOUSE_D / 2 + STOP_PAD_R - 1.5          # the stop's axis: under the -Y rod, 17.6 below it
STOP_L, STOP_HEAD_D, STOP_HEAD_H = 40.0, 7.6, 2.2
STOP_SET = 6.0                               # the tip behind the post, as drawn (0 .. STOP_L - BLOCK_T = 20)
MIN_GAP = 0.0                                # at full feed the housings are ON the head posts
TRAVEL = BIT_GAP + HOLE_MAX                  # 19.0: the feed is the gap and the deepest hole, no more (user 11-30)

# ── the base ────────────────────────────────────────────────────────────────────────────────
BLOCK_T = 25 * B                             # 20: the posts along X (the rods' seats)
POST_HW = 10.0                               # the posts +-10 about the rods
POST_TOP = AXIS_Z + 11.0                     # the posts' top: the set screw's insert over the rod
ROD_SKIN = 2.0                               # the head's sockets are blind
RAIL_H = 5 * B                               # 4.0: the rails, flat strips: the key to the screw under the drill (its
                                             # axis 7.8 up) passes over the -Y one wherever the sled stands
TAIL_SILL_H = 9.0                            # the tail's tie (the jaws pass 2 over it, the motor 4)
HEAD_SILL_H = 8.0                             # the head's sill: a tie between the posts and the well's floor, twice the floor
X_HEAD = 0.0
TIE_T, TIE_W = 12.7, 38.1                    # a tie bar's section
X_METAL = X_HEAD - BLOCK_T - MIN_GAP - TRAVEL - YOKE_T - RING_SEAT + CH.BIT_TIP + BIT_GAP   # the work's near face: BIT_GAP
                                             # past the bit's tip, the sled fully back
X_SHELF = X_METAL + TIE_T                    # the THRUST FACE: a tie bar standing on it starts at X_METAL
SHELF_L = 56.0                               # the shelf along X
WELL_FLOOR = 4.0
BAR_T, BAR_H, BAR_L = 6.35, 88.9, 641.35     # a wall bar: 1/4 x 3-1/2 A-36
BED_T = 6.0                                  # a BED's plate between the shelf and a bar lying on it: the
                                             # one adjustment of the cut's height (user 11-30). Reprint it a layer
                                             # thicker or thinner, or shim it, after a test hole
WORK_Z = AXIS_Z - BAR_T / 2                  # 46.025: under a bar lying flat, the bit at mid thickness
SHELF_Z = WORK_Z - BED_T                     # 40.025: the shelf's top
FENCE_SPACER = 4.0                           # the smaller strip between the fence and a flat bar (user 11-30: a
                                             # small spacer, so the cut is easy to adjust -- reprint the strip)
FENCE_Y = FENCE_SPACER + 8.0                 # 12: the fence's face at y = -FENCE_Y (8.0: the upper end hole off the top edge)
FENCE_T = 8 * B                              # the shelf runs this far past the beds' -Y edge
RAIL_Y, RAIL_X0, RAIL_UP, RAIL_W = 20.0, 12.0, 2.0, 4 * B   # the beds' RAIL, a rib standing on the shelf's top (user 11-30: a rail out
                                             # of the base, a slot for it in the insert): its middle's y, its front end
                                             # behind the thrust face, its height and width (the slot over it is roofed at
                                             # 45 deg to a peak: a flat roof over a wider rail would be a bridge)
BASE_HY = YR + POST_HW                       # 65: the whole base keeps inside the posts' outer faces (user 11-30)
SHELF_Y1 = BASE_HY

# ── THE INSTRUMENT'S HOLES (tools/dp_holes.py checks these against their sources) ─────────────
END_HOLES = (5.5, BAR_H - 8.0)               # a wall bar's end holes over its BOTTOM edge (direct_bench.EP_SCREW_Z)
TIE_L, TIE_END = 88.93, 6.5                  # a tie bar's length; its holes off each end (nut_flex_study Y_TIE)
DATUM_HOLES = (5.0, 20.71)                   # over the datum bar's +X edge (nut_flex_study X_TIES, _datum_sec)
FLOOR_HOLES = (9.25, 24.95)                  # over the floor bar's +X edge (X_TIES, _floor_sec)
ANCHOR_END = 157.5                           # a wall bar's anchor holes off its +X END (direct_bench ANCHOR, ep_x)
ANCHOR_HOLES = (3.5, 25.81, 48.13, 70.44)    # .. over its bottom edge (direct_bench._anchor_screw_z). The upper two
                                             # are drilled with the bar turned bottom edge up: 40.77 and 18.46 over
                                             # the edge that is then down

# ── the work holders. ONE printed piece places each cut (user 11-30) ───────────────────────────
# A BED lies on the shelf under a flat wall bar: its thickness is the hole's height in the bar, its
# RIDGE along its -Y edge the hole's place across it, its nose (X_METAL) where the bar's end goes.
# A slot under it rides the shelf's RAIL; the slot's closed end on the rail's front end places it
# along the bit. One per end hole.
BED_RIDGE = (FENCE_Y - END_HOLES[0], FENCE_Y - (BAR_H - END_HOLES[1]))   # 6.5 (the bar's BOTTOM edge on it), 4.0 (its TOP edge)
RIDGE_H = 6.0
# A CRADLE stands on the well's floor under a standing tie bar, its back on the thrust face: the
# LEDGE is the hole row's height, the TOWER at its end the stop for the bar's end. A SLOT under it
# drops over the KEY, a rib on the floor on the bit's line, so the tower's face is TIE_END off the
# bit. Turned end for end on the same key it places the holes at the bar's other end. A row NEAREST
# the bar's +X edge is drilled with that edge UP (the bar low), the other row with it down.
KEY_W, KEY_H, KEY_FIT = 8 * B, 4.0, 0.3      # the key: 6.4 wide, 4 high; the slot this much wider and higher
CRADLE_D = 20.0                              # from the thrust face: under the bar and 7.3 in front of it
CRADLE_TOWER, CRADLE_LEDGE, CRADLE_OVER = 10.0, 60.0, 20.0   # the tower along the bar, the ledge, the tower over the ledge


def _riser(h):
    return round(AXIS_Z - WELL_FLOOR - h, 2)


CRADLES = {                                  # name -> (ledge height over the floor, notches in the tower's top)
    "dp_cradle_datum_a": (_riser(round(TIE_W - DATUM_HOLES[0], 2)), 1),   # 12.1: +X edge UP, the row 5.0 off it
    "dp_cradle_datum_b": (_riser(DATUM_HOLES[1]), 2),                     # 24.49: +X edge down, the row 20.71 off it
    "dp_cradle_floor_a": (_riser(round(TIE_W - FLOOR_HOLES[0], 2)), 3),   # 16.35: +X edge UP, the row 9.25 off it
    "dp_cradle_floor_b": (_riser(FLOOR_HOLES[1]), 4),                     # 20.25: +X edge down, the row 24.95 off it
}
# ── the wall bar's anchor holes keep loose blocks: name -> (size, size, spare size, chamfered corners).
#    The end gauge stands on the TABLE against the base's -Y side, the bar's +X end flush with its far face ──
RISER_L, END_SPARE = 60.0, 60.0
SPACERS = {
    "dp_spacer_anchor_a": (_riser(ANCHOR_HOLES[0]), _riser(ANCHOR_HOLES[1]), RISER_L, 4),                # 41.7 / 19.39
    "dp_spacer_anchor_b": (_riser(round(BAR_H - ANCHOR_HOLES[3], 2)), _riser(round(BAR_H - ANCHOR_HOLES[2], 2)), RISER_L, 0),   # 26.74 / 4.43
    "dp_spacer_anchor_end": (round(ANCHOR_END - BASE_HY, 2), 12.0, END_SPARE, 0),                        # 92.5
}
MARK = 3.0                                   # a marked corner's chamfer
REST_X, REST_L = 300.0, 30.0                 # the loose rest along the bar

UP_FRONT = (-1.0, 0.0, 0.0)                  # the sled and the jaw print on their +X face: build +X -> -X
UP_TABLE = (0.0, 0.0, 1.0)                   # the base, as it stands


# ── primitives, in the table's frame ────────────────────────────────────────────────────────
def _box(x0, x1, y0, y1, z0, z1) -> cq.Workplane:
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def _cyl_x(d, x0, x1, y=0.0, z=AXIS_Z) -> cq.Workplane:
    """A cylinder along X."""
    return cq.Workplane(obj=cq.Solid.makeCylinder(d / 2, x1 - x0, cq.Vector(x0, y, z), cq.Vector(1, 0, 0)))


def _cyl_z(d, z0, z1, x, y) -> cq.Workplane:
    """A cylinder along Z."""
    return cq.Workplane(obj=cq.Solid.makeCylinder(d / 2, z1 - z0, cq.Vector(x, y, z0), cq.Vector(0, 0, 1)))


def _cone_x(r0, r1, x0, x1, y=0.0, z=AXIS_Z) -> cq.Workplane:
    """A cone along X: radius r0 at x0, r1 at x1."""
    return cq.Workplane(obj=cq.Solid.makeCone(r0, r1, x1 - x0, cq.Vector(x0, y, z), cq.Vector(1, 0, 0)))


def _prism_x(yz, x0, x1) -> cq.Workplane:
    """A (y, z) outline run along X."""
    return cq.Workplane("YZ").polyline(yz).close().extrude(x1 - x0).translate((x0, 0, 0))


def _prism_y(xz, y0, y1) -> cq.Workplane:
    """An (x, z) outline run along Y."""
    return cq.Workplane("XZ").polyline(xz).close().extrude(-(y1 - y0)).translate((0, y0, 0))


def _vol(a, b) -> float:
    v = a.intersect(b)
    return round(v.val().Volume(), 3) if v.vals() else 0.0


def _screw(length, seat, shank) -> cq.Workplane:
    """A button screw, the underside of its head at `seat`, its shank running along `shank`."""
    top = tuple(seat[i] - M4_BUTTON_HEAD_H * shank[i] for i in range(3))
    return placed(m4_button_screw(length), lambda s: _rot_z_onto(s, tuple(-k for k in shank)).translate(top))


# ── the stroke ──────────────────────────────────────────────────────────────────────────────
def sled_front_full() -> float:
    return X_HEAD - BLOCK_T - MIN_GAP


def sled_front_retracted() -> float:
    return sled_front_full() - TRAVEL


def travel_max() -> float:
    return TRAVEL


X_TAIL1 = sled_front_retracted() - HOUSE_L         # the tail posts' front: the housings' rear ends land on it, the
                                                   # sled's BACK STOP (user 11-30)
X_TAIL0 = X_TAIL1 - BLOCK_T                        # the base's rear end
BASE_X0 = X_TAIL0
BASE_X1 = X_SHELF + SHELF_L                        # its front end: the shelf's far edge
X_ROD1 = X_HEAD - ROD_SKIN                         # the rods' front ends
X_ROD0 = X_ROD1 - ROD_L                            # .. their rear ends, behind the tail


def ring_x(f: float = 0.0) -> float:
    """The silver ring's rear face (the chuck's own x = 0), the sled fed f from fully retracted."""
    return sled_front_retracted() + f - YOKE_T - RING_SEAT


def bit_x(f: float = 0.0) -> float:
    """The bit's tip."""
    return ring_x(f) + CH.BIT_TIP


def _about_axis(w, deg):
    """Turned about the chuck's axis, from +Y toward +Z."""
    return w.rotate((0, 0, AXIS_Z), (1, 0, AXIS_Z), deg)


def _polar(r, deg):
    a = math.radians(deg)
    return r * math.cos(a), AXIS_Z + r * math.sin(a)


def chuck_parts(f: float = 0.0) -> list:
    """The chuck where it runs, as one part: [("chuck", solid)]."""
    at = (ring_x(f), 0.0, AXIS_Z)
    return [("chuck", placed(CH.one(), lambda w: w.translate(at)))]


def roller_sites(f: float = 0.0) -> list:
    """The three pins: (k, y, z, x of the plate's front face)."""
    xf = sled_front_retracted() + f
    return [(k, *_polar(ROLL_R - (ARM_SQUEEZE if k == 0 else 0.0), d), xf) for k, d in enumerate(ROLL_DEG)]


KEEP_GAP = 0.6                               # the rear clamp's face behind the ring's rear face: it is the KEEPER too
LAYER = 0.4                                  # the layer height: what a wall ALONG the build is counted in
REAR_SKIN = 2 * LAYER                        # 0.8 under and over the pinch's insert pocket (user 12-01: these walls
                                             # are layers, not beads, so 0.8 serves where a bead-built wall wants 1.6)
REAR_PINCH_LO, REAR_PINCH_HI = 3.25, 3.95    # the pocket's reach from the pinch's axis toward the bed / away. The
                                             # high side is its teardrop's point, CUT OFF FLAT 0.25 short (a 0.5
                                             # bridge; the insert is 3.15 there) so both skins are 0.8 on whole layers
REAR_T = 22 * LAYER                          # 8.8: REAR_SKIN + the pocket (7.2) + REAR_SKIN (user 12-01)
REAR_FLAT = 1.5                              # off its rim's bottom: the base's floor is 0.3 higher back there
REAR_BORE = 36.0                             # its hole: the drill's chuck reaches the hex; the ring's flat rear face
                                             # (40 across inside its rounded edge) does not pass


def keeper_x(f: float = 0.0) -> tuple:
    """(rear face, front face) of the rear clamp's plate."""
    xw = ring_x(f) - KEEP_GAP
    return xw - REAR_T, xw


def rear_pinch(f: float = 0.0) -> tuple:
    """The rear clamp's pinch: as the sled's (arm_pinch), in its own plate."""
    xb, xw = keeper_x(f)
    c, shank = arm_pinch(f)
    return (xb + REAR_SKIN + REAR_PINCH_LO, c[1], c[2]), shank


def _rear_pinch_cutter(f: float = 0.0) -> cq.Workplane:
    """The rear clamp's pinch holes, the teardrops' points cut off flat REAR_SKIN under the plate's front face."""
    xb, xw = keeper_x(f)
    c, shank = rear_pinch(f)
    return _pinch_cut(c, shank, (1.0, 0.0, 0.0), NUT).intersect(_box(xb - 5, xw - REAR_SKIN, -200, 200, -200, 400))


def _swing_open(s, x0, x1):
    """A clamp plate drawn pinched -> as it prints, its arm swung open about the hinge's web."""
    far = 90.0
    wedge = _prism_x([(0.0, AXIS_Z), _polar(far, ARM_DEG[0]), _polar(1.5 * far, 90.0), _polar(far, ARM_DEG[1])], x0, x1)
    # the web is split down its middle: a sliver of it goes with the arm too, so the swing leaves no crack
    wedge = wedge.union(_about_axis(_box(x0, x1, YOKE_R - HINGE_T, YOKE_R + 1.0, AXIS_Z - 0.3, AXIS_Z + 0.01), ARM_DEG[0]))
    py, pz = _arm_pivot()
    arm = s.intersect(wedge).rotate((0, py, pz), (1, py, pz), -arm_open_deg())
    return s.cut(wedge).union(arm).clean()


def _clamp_cuts(s, x0, x1, bore):
    """The hinge and the slit that make a plate's 45..135 deg sector an ARM (see the sled)."""
    s = s.cut(_about_axis(_box(x0 - 1, x1 + 1, bore / 2 - 2.0, YOKE_R - HINGE_T, AXIS_Z - 1.0, AXIS_Z + 1.0), ARM_DEG[0]))
    relief = (_cyl_x(2 * (YOKE_R - HINGE_T), x0 - 1, x1 + 1).cut(_cyl_x(2 * (YOKE_R - HINGE_T - HINGE_RELIEF), x0 - 2, x1 + 2))
              .intersect(_box(x0 - 1, x1 + 1, 0.0, YOKE_R, AXIS_Z - HINGE_L / 2, AXIS_Z + HINGE_L / 2)))
    s = s.cut(_about_axis(relief, ARM_DEG[0]))                                        # the web's free length, under the rim
    if SLIT_W <= 0:                                                                   # shut: the swing open makes the gap
        return s
    return s.cut(_about_axis(_box(x0 - 1, x1 + 1, bore / 2 - 2.0, LUG_R[1] + 2.0, AXIS_Z - SLIT_W / 2, AXIS_Z + SLIT_W / 2),
                             ARM_DEG[1]))                                             # the arm's slit


def rear_clamp(f: float = 0.0, clamped: bool = False) -> cq.Workplane:
    """THE REAR CLAMP (user 12-01, in place of the keeper and the arm roller's nut): a second plate like the
    sled's, behind the silver ring, carrying the three REAR bearings on its own pins and pinched onto the
    ring by its own M4 x 20. It hangs on the three M4 x 40 only, so it centres itself on the ring: pinch it
    with those three slack, then tighten them. Its face 0.6 behind the ring keeps the chuck in. Each pin's
    M4 x 40 ends in an insert slid into the plate's rear face. Prints on its rear face, the arm swung open
    (clamped=True: as it sits pinched)."""
    xb, xw = keeper_x(f)
    x1 = _nut_x1(f)                                   # the rear bearings' rear faces
    up = (1.0, 0.0, 0.0)
    n = _cyl_x(2 * YOKE_R, xb, xw)
    n = n.union(_about_axis(_box(xb, xw, LUG_R[0], LUG_R[1], AXIS_Z - PINCH_L / 2, AXIS_Z + PINCH_L / 2), ARM_DEG[1]))
    for _k, y, z, _xf in roller_sites(f):
        n = n.union(bearing_axle("608", (xw - 0.01, y, z), (1, 0, 0), shoulder_l=x1 - xw + 0.01, shoulder_d=BOSS_D,
                                 end_gap=BRG_W - STUB_L))                             # a pin: cadkit's bearing axle
    n = n.cut(_cyl_x(REAR_BORE, xb - 1, xw + 1))
    n = n.cut(_box(xb - 1, xw + 1, -YOKE_R, YOKE_R, AXIS_Z - YOKE_R - 1, AXIS_Z - YOKE_R + REAR_FLAT))   # a flat: over the base's floor behind the sled
    n = _clamp_cuts(n, xb, xw, REAR_BORE)
    n = n.cut(_rear_pinch_cutter(f))
    for _k, y, z, _xf in roller_sites(f):
        n = n.cut(clearance_cutter(_M4, (x1 + STUB_L, y, z), (-1, 0, 0), x1 + STUB_L - xb, overshoot=0.5, print_up=up))
        n = n.cut(fitted_insert_cutter(_M4, (xb, y, z), (1, 0, 0), NUT, overshoot=0.5, print_up=up,
                                       roof=False, knurl_only=True))
    return n if clamped else _swing_open(n, xb - 5, x1 + STUB_L + 5)


def _nut_x1(f: float = 0.0) -> float:
    """The rear bearings' rear faces: what the rear clamp's shoulders bear on."""
    return roller_sites(f)[0][3] - YOKE_T - BOSS_L - 2 * BRG_W


def band(f: float = 0.0, fitted: bool = False) -> cq.Workplane:
    """THE BAND: one bead of TPU round the silver ring, under all six rollers. As it prints (44.2 inside), or
    fitted=True stretched on the ring. Prints standing on an end, one wall, no seam wanted: spiral (vase) mode."""
    x0 = ring_x(f) + BAND_END[0]
    x1 = roller_sites(f)[0][3] - YOKE_T - BAND_END[1]
    d = CH.RING_D if fitted else BAND_ID
    return _cyl_x(d + 2 * BAND_T, x0, x1).cut(_cyl_x(d, x0 - 1, x1 + 1))


def tyre() -> cq.Workplane:
    """A bearing's TPU tyre, as it prints, at the origin on the X axis: the alternative to band(). Six."""
    return _cyl_x(TYRE_ID + 2 * BAND_T, 0.0, BRG_W, 0.0, 0.0).cut(_cyl_x(TYRE_ID, -1.0, BRG_W + 1.0, 0.0, 0.0))


def roller_hardware(f: float = 0.0) -> list:
    out = []
    for k, y, z, xf in roller_sites(f):
        x1 = xf - YOKE_T - BOSS_L
        for j in range(2):
            x0 = x1 - (j + 1) * BRG_W
            out.append((f"dp_roller_brg_{k}{j}", ball_bearing(BRG_OD, BRG_ID, BRG_W)       # as the instrument draws its own
                        .rotate((0, 0, 0), (0, 1, 0), 90).translate((x0, y, z))))
        out.append((f"dp_roller_screw_{k}", _screw(40.0, (xf, y, z), (-1, 0, 0))))
        xi = keeper_x(f)[0]                                               # the rear clamp's rear face
        out.append((f"dp_roller_insert_{k}", fitted_insert(_M4, (xi, y, z), (1, 0, 0), knurl_only=True)))
    return out


def arm_pinch(f: float = 0.0) -> tuple:
    """The arm's pinch: (point on the slit, shank direction, head on the arm)."""
    xf = sled_front_retracted() + f
    a = math.radians(ARM_DEG[1])
    y, z = _polar(sum(LUG_R) / 2, ARM_DEG[1])
    return (xf - YOKE_T / 2, y, z), (0.0, -math.sin(a), math.cos(a))


# ── the pinch ───────────────────────────────────────────────────────────────────────────────
def _pinch_cut(c, shank, up, mode=HEAT_SET) -> cq.Workplane:
    """A pinch's holes, its axis through `c` (on the slit) along `shank` (head -> insert)."""
    w = PINCH_L / 2
    head = tuple(c[i] - w * shank[i] for i in range(3))
    far = tuple(c[i] + w * shank[i] for i in range(3))
    h = clearance_cutter(_M4, head, shank, PINCH_L, overshoot=1.0, print_up=up)
    return h.union(fitted_insert_cutter(_M4, far, tuple(-k for k in shank), mode, overshoot=1.0, print_up=up,
                                        roof=mode == HEAT_SET))


def _pinch_parts(name, c, shank) -> list:
    w = PINCH_L / 2
    head = tuple(c[i] - w * shank[i] for i in range(3))
    far = tuple(c[i] + w * shank[i] for i in range(3))
    return [(f"dp_screw_{name}", _screw(PINCH_L, head, shank)),
            (f"dp_insert_{name}", fitted_insert(_M4, far, tuple(-k for k in shank)))]


def pinch_sites(f: float = 0.0) -> list:
    """The housings' M4 x 20 pinches, one each: (name, point on the slit, shank direction). Heads on top, the
    inserts set from underneath."""
    xf = sled_front_retracted() + f
    out = []
    for sy, k in ((1, "p"), (-1, "m")):
        out.append((f"house_{k}", (xf - HOUSE_L / 2, sy * (YR + HOUSE_PIN_W), AXIS_Z), (0.0, 0.0, -1.0)))
    return out


# ── the sled ────────────────────────────────────────────────────────────────────────────────
def _arm_pivot() -> tuple:
    """The middle of the hinge's web: what the arm swings about."""
    return _polar(YOKE_R - HINGE_T / 2, ARM_DEG[0])


def arm_open_deg() -> float:
    """How far the arm is swung open as printed: its roller ARM_LIFT off the band."""
    py, pz = _arm_pivot()
    ry, rz = _polar(ROLL_R - ARM_SQUEEZE, ROLL_DEG[0])
    return math.degrees((ARM_SQUEEZE + ARM_LIFT) / math.hypot(ry - py, rz - pz))


def sled(f: float = 0.0, clamped: bool = False) -> cq.Workplane:
    """The sled AS IT PRINTS, the arm swung open; clamped=True: as it sits pinched on the chuck (how it is
    designed: round bore, parallel slit, the pinch screw straight)."""
    s = _sled_clamped(f)
    if clamped:
        return s
    xf = sled_front_retracted() + f
    return _swing_open(s, xf - HOUSE_L - 5, xf + 5)


def _sled_clamped(f: float = 0.0) -> cq.Workplane:
    xf = sled_front_retracted() + f        # its front face: the print bed
    xs = xf - YOKE_T                       # the plate's rear face: the ring seats on the bore's rim here
    xr = xf - HOUSE_L                      # the housings' open rear ends
    up = UP_FRONT
    zs = AXIS_Z - STOP_D
    s = _cyl_x(2 * YOKE_R, xs, xf)                                                    # the plate: a ring ..
    s = s.union(_box(xs, xf, -YR, YR, AXIS_Z - ARM_H, AXIS_Z + ARM_H))                # .. and its arms to the housings
    s = s.union(_about_axis(_box(xs, xf, LUG_R[0], LUG_R[1], AXIS_Z - PINCH_L / 2, AXIS_Z + PINCH_L / 2), ARM_DEG[1]))   # the pinch's lugs
    for sy in (1, -1):
        s = s.union(_cyl_x(HOUSE_D, xr, xf, sy * YR))                                 # a housing
        s = s.union(_box(xr, xf, *sorted((sy * YR, sy * (YR + HOUSE_LUG_W))),
                         AXIS_Z - PINCH_L / 2, AXIS_Z + PINCH_L / 2))                 # its pinch lug, outboard
    s = s.union(_cyl_x(2 * STOP_PAD_R, xf - STOP_PAD_L, xf, STOP_Y, zs))              # the stop's pad
    for _k, y, z, _xf in roller_sites(f):
        s = s.union(bearing_axle("608", (xs + 0.01, y, z), (-1, 0, 0), shoulder_l=BOSS_L + 0.01, shoulder_d=BOSS_D,
                                 end_gap=BRG_W - STUB_L))                             # a pin: cadkit's bearing axle
    # every cut last
    s = s.cut(_cyl_x(PLATE_BORE, xs - 0.01, xf + 1))                                  # the bore, round the sleeve
    # the hinge: ONE cut from the bore out to a web at the plate's RIM (user 11-30). Out there the web is
    # level with the top pin, so the pin swings nearly straight down onto the ring
    s = _clamp_cuts(s, xs, xf, PLATE_BORE)
    c, shank = arm_pinch(f)
    s = s.cut(_pinch_cut(c, shank, up, NUT))                                          # the arm's: screw and nut
    for _k, y, z, _xf in roller_sites(f):
        s = s.cut(clearance_cutter(_M4, (xf, y, z), (-1, 0, 0), YOKE_T + BOSS_L + STUB_L, overshoot=1.0, print_up=up))
        s = s.cut(_cyl_x(PIN_FLOAT_D, xs - BOSS_L - STUB_L - 1, xf + 1, y, z))         # .. opened: the rear clamp floats
    for sy in (1, -1):
        s = s.cut(_cyl_x(LM_BORE, xr - 1, xf - LM_LIP, sy * YR))                      # the bushings' bore, open behind
        s = s.cut(_cone_x(LM_BORE / 2 + LM_LEAD, LM_BORE / 2, xr - 0.01, xr + LM_LEAD, sy * YR))
        s = s.cut(_cyl_x(ROD_D + 2.0, xr - 1, xf + 1, sy * YR))                       # the rod's way through the lip
        s = s.cut(_box(xr - 1, xf + 1, *sorted((sy * YR, sy * (YR + HOUSE_LUG_W + 1))),
                       AXIS_Z - PINCH_W / 2, AXIS_Z + PINCH_W / 2))                   # the pinch's slit
    for _name, c, shank in pinch_sites(f):
        s = s.cut(_pinch_cut(c, shank, up))
    return s


def bushings(f: float = 0.0) -> list:
    xf = sled_front_retracted() + f
    out = []
    for sy in (1, -1):
        x0 = xf - LM_LIP - LM_L
        out.append(_cyl_x(LM_OD, x0, x0 + LM_L, sy * YR).cut(_cyl_x(LM_ID, x0 - 1, x0 + LM_L + 1, sy * YR)))
    return out


def stop_parts(f: float = 0.0) -> list:
    """The stop screw and its insert in the -Y head post: the tip STOP_SET behind the post, or on the
    sled's pad if that is nearer."""
    xf = sled_front_retracted() + f
    zs = AXIS_Z - STOP_D
    tip = max(xf, X_HEAD - BLOCK_T - STOP_SET)
    return [("dp_stop_screw", _screw(STOP_L, (tip + STOP_L, STOP_Y, zs), (-1, 0, 0))),
            ("dp_stop_insert", fitted_insert(_M4, (X_HEAD, STOP_Y, zs), (-1, 0, 0)))]


# ── the base ────────────────────────────────────────────────────────────────────────────────
def post_sites() -> list:
    """The four rod seats: (name, x of the post's middle, y)."""
    return [(f"{n}_{k}", x, sy * YR) for n, x in (("tail", X_TAIL0 + BLOCK_T / 2), ("head", X_HEAD - BLOCK_T / 2))
            for sy, k in ((1, "p"), (-1, "m"))]


def base() -> cq.Workplane:
    up = UP_TABLE
    y0, y1 = YR - POST_HW, YR + POST_HW
    yw = BASE_HY                                                # the base's -Y edge
    yf = FENCE_Y + FENCE_T                                      # the fence's back
    b = _box(X_TAIL0, X_TAIL1, -y0, y0, 0, TAIL_SILL_H)                               # the tail's tie (nothing passes low now)
    b = b.union(_box(X_HEAD - BLOCK_T, X_HEAD, -y0, y0, 0, HEAD_SILL_H))              # the head's
    for sy in (1, -1):
        ya, yb = sorted((sy * y0, sy * y1))
        b = b.union(_box(X_TAIL0, X_TAIL1, ya, yb, 0, POST_TOP))                      # a tail post
        b = b.union(_box(X_HEAD - BLOCK_T, X_HEAD, ya, yb, 0, POST_TOP))              # a head post
        b = b.union(_box(X_TAIL1, X_HEAD - BLOCK_T, ya, yb, 0, RAIL_H))               # a rail
    yc = CRADLE_LEDGE - TIE_END + 2.5                           # a cradle turned toward +Y reaches this far -Y
    b = b.union(_box(X_HEAD, X_SHELF, -yf, SHELF_Y1, 0, WELL_FLOOR))                  # the well's floor, as wide as the shelf
    b = b.union(_box(X_SHELF - CRADLE_D - 2.0, X_SHELF, -yc, -yf + 0.01, 0, WELL_FLOOR))   # .. and a tongue under a cradle turned toward +Y (user 11-30: just that)
    b = b.union(_box(X_SHELF - CRADLE_D - 2.0, X_SHELF, -KEY_W / 2, KEY_W / 2, 0, WELL_FLOOR + KEY_H))   # .. and the cradles' key
    b = b.union(_box(X_SHELF, BASE_X1, -yf, SHELF_Y1, 0, SHELF_Z))                    # the shelf
    b = b.union(_box(X_SHELF + RAIL_X0, BASE_X1, RAIL_Y - RAIL_W / 2, RAIL_Y + RAIL_W / 2, SHELF_Z - 0.01, SHELF_Z + RAIL_UP))   # the beds' rail
    # every cut last
    for name, xm, y in post_sites():
        if name.startswith("tail"):
            b = b.cut(shaft_hole(ROD_D, BLOCK_T + 2.0, (X_TAIL0 - 1.0, y, AXIS_Z), (1, 0, 0), up))
        else:
            b = b.cut(shaft_hole(ROD_D, BLOCK_T + 1.0 - ROD_SKIN, (X_HEAD - BLOCK_T - 1.0, y, AXIS_Z), (1, 0, 0), up))
        b = b.cut(fitted_insert_cutter(_M4, (xm, y, POST_TOP), (0, 0, -1), HEAT_SET, print_up=up, roof=False))
        b = b.cut(_cyl_z(_M4.insert_bore_d, AXIS_Z, POST_TOP, xm, y))                 # the set screw's way to the rod
    zs = AXIS_Z - STOP_D                                                              # the depth stop, through the -Y head post
    b = b.cut(fitted_insert_cutter(_M4, (X_HEAD, STOP_Y, zs), (-1, 0, 0), HEAT_SET, overshoot=1.0, print_up=up))
    b = b.cut(clearance_cutter(_M4, (X_HEAD, STOP_Y, zs), (-1, 0, 0), BLOCK_T, overshoot=1.0, print_up=up))
    return b


def base_hardware() -> list:
    out = []
    for name, xm, y in post_sites():
        out.append((f"dp_set_insert_{name}", fitted_insert(_M4, (xm, y, POST_TOP), (0, 0, -1))))
        out.append((f"dp_set_screw_{name}", _screw(10.0, (xm, y, AXIS_Z + ROD_D / 2 + 0.05 + 10.0), (0, 0, -1))))
    return out


def rods() -> list:
    return [_cyl_x(ROD_D, X_ROD0, X_ROD1, sy * YR) for sy in (1, -1)]


# ── the loose pieces ────────────────────────────────────────────────────────────────────────
def rest(x0: float = REST_X) -> cq.Workplane:
    """The loose rest under a flat wall bar's far end: as tall as the shelf and its bed plate."""
    return _box(x0, x0 + REST_L, -10.0, 90.0, 0, WORK_Z)


def bed(k: int, z0: float = SHELF_Z) -> cq.Workplane:
    """The bed for end hole k (0: the lower, the bar's bottom edge on the ridge; 1: the upper, its
    top edge on it), where it lies: on the shelf, the SLOT under it over the shelf's rail, slid back
    until the slot's closed end is on the rail's front end. Told apart by the notches in its nose
    (k + 1)."""
    yf = -FENCE_Y
    zt = z0 + BED_T                                              # its top: under the bar
    ks = RAIL_W / 2 + KEY_FIT / 2
    zs = z0 + RAIL_UP + KEY_FIT                                  # the slot's walls end, its roof starts
    b = _box(X_METAL, BASE_X1, yf, SHELF_Y1, z0, zt)                                  # the plate
    b = b.union(_box(X_METAL, BASE_X1, yf, yf + BED_RIDGE[k], zt - 0.01, zt + RIDGE_H))   # the ridge
    b = b.cut(_prism_x([(RAIL_Y - ks, z0 - 1.0), (RAIL_Y - ks, zs), (RAIL_Y, zs + ks), (RAIL_Y + ks, zs), (RAIL_Y + ks, z0 - 1.0)],
                       X_SHELF + RAIL_X0, BASE_X1 + 1.0))                              # the slot, peaked
    for j in range(k + 1):
        b = b.cut(_box(X_METAL - 1.0, X_METAL + 3.0, 40.0 + 8.0 * j, 44.0 + 8.0 * j, z0 - 1, zt + 1))
    return b


def cradle(name: str, side: int = -1) -> cq.Workplane:
    """A cradle where it stands: on the well's floor, over the key, its back on the thrust face, its
    tower toward `side` (-1: -Y, the bar's hole nearest that end on the bit; +1: the other end's).
    Told apart by the V notches in the ledge's far end."""
    h, marks = CRADLES[name]
    z0 = WELL_FLOOR
    ks = KEY_W / 2 + KEY_FIT / 2                                  # the slot's half width
    y0, y1, y2 = -TIE_END - CRADLE_TOWER, -TIE_END, -TIE_END + CRADLE_LEDGE   # as it stands toward -Y
    yz = [(y0, z0), (y0, z0 + h + CRADLE_OVER), (y1, z0 + h + CRADLE_OVER), (y1, z0 + h), (y2, z0 + h)]
    for j in reversed(range(marks)):                              # the notches, down the far end
        zc = z0 + 3.0 + 3.0 * j
        yz += [(y2, zc + 1.2), (y2 - 1.2, zc), (y2, zc - 1.2)]
    yz += [(y2, z0), (ks, z0), (ks, z0 + KEY_H + KEY_FIT), (-ks, z0 + KEY_H + KEY_FIT), (-ks, z0)]
    return _prism_x([(-side * y, z) for y, z in yz], X_SHELF - CRADLE_D, X_SHELF)


def spacer(name: str, order=(0, 1, 2), at=(0.0, 0.0, 0.0)) -> cq.Workplane:
    """A spacer as a loose block: its three sizes run along (X, Y, Z) in `order`, its low corner
    `at`. The default is how it prints: both gauge sizes in the bed's plane, the spare one up.
    The marked corners are the edges along the spare size."""
    *dims, marks = SPACERS[name]
    d = [dims[i] for i in order]
    w = cq.Workplane("XY").box(*d, centered=False)
    if marks:
        ax = "XYZ"[list(order).index(2)]
        edges = sorted(w.edges(f"|{ax}").vals(), key=lambda e: (round(e.Center().x, 3), round(e.Center().y, 3),
                                                              round(e.Center().z, 3)))
        w = w.newObject(edges[:marks]).chamfer(MARK)
    return w.translate(at)


STENCIL_T, STENCIL_HOLE, STENCIL_LIP = LAYER, 3.0, (2 * B, 2.0)     # one layer; a hole a pencil goes through; the lips


def stencil(bar: str) -> cq.Workplane:
    """A one-layer sheet the size of a tie bar's drilled face, a hole at each of its four tie holes (user,
    2026-12-07: "a stencil" to hold on the datum / floor bar and see where the holes go). Drawn flat as it prints:
    the sheet on z 0, x across the bar from its +X edge at x = 0, y along it. A lip stands on the +X edge and on
    one end, outside the sheet, so it seats on the bar from either face (the holes are the same from both ends).
    Told apart like the cradles: one notch in the free long edge for the datum bar, three for the floor bar."""
    rows = {"datum": DATUM_HOLES, "floor": FLOOR_HOLES}[bar]
    lw, lh = STENCIL_LIP
    s = cq.Workplane("XY").box(TIE_W, TIE_L, STENCIL_T, centered=False)
    s = s.union(cq.Workplane("XY").box(lw, TIE_L + lw, lh, centered=False).translate((-lw, -lw, 0)))   # the +X edge's lip
    s = s.union(cq.Workplane("XY").box(TIE_W + lw, lw, lh, centered=False).translate((-lw, -lw, 0)))   # one end's
    for x in rows:
        for y in (TIE_END, TIE_L - TIE_END):
            s = s.cut(cq.Workplane("XY").circle(STENCIL_HOLE / 2).extrude(lh + 1).translate((x, y, -0.5)))
    for k in range({"datum": 1, "floor": 3}[bar]):
        y = TIE_L / 2 + (k - ({"datum": 1, "floor": 3}[bar] - 1) / 2) * 6.0
        s = s.cut(cq.Workplane("XY").polyline([(TIE_W + 1, y - 3), (TIE_W - 2.5, y), (TIE_W + 1, y + 3)]).close()
                  .extrude(lh + 1).translate((0, 0, -0.5)))
    return s


def fixture(setup: str) -> list:
    """A setup's work and the spacers that place it."""
    if setup in ("end0", "end1"):
        k = int(setup[-1])
        edge = END_HOLES[0] if k == 0 else BAR_H - END_HOLES[1]   # the hole off the edge on the ridge
        y0 = -edge
        xe = X_METAL                                            # the bar's end, flush with the bed's nose: BIT_GAP off the bit
        return [("work_wall_bar", _box(xe, xe + 330.0, y0, y0 + BAR_H, WORK_Z, WORK_Z + BAR_T)),
                (f"dp_bed_{'ab'[k]}", bed(k)), ("dp_rest", rest())]
    if setup in ("datum", "floor", "datum_far", "floor_far"):
        bar = setup.split("_")[0]
        far = setup.endswith("_far")                              # the cradle turned end for end: the bar's other end
        cn = f"dp_cradle_{bar}_a"                                 # the row nearest the +X edge, that edge up
        z0 = WELL_FLOOR + CRADLES[cn][0]
        ya = TIE_END - TIE_L if far else -TIE_END                 # the hole nearest the bar's +Y / -Y end on the bit
        return [(f"work_{bar}_bar", _box(X_SHELF - TIE_T, X_SHELF, ya, ya + TIE_L, z0, z0 + TIE_W)),
                (cn, cradle(cn, 1 if far else -1))]
    if setup == "anchor":
        z0 = AXIS_Z - ANCHOR_HOLES[0]                             # the lowest hole on the bit
        ra, ge = SPACERS["dp_spacer_anchor_a"], SPACERS["dp_spacer_anchor_end"]
        yw = BASE_HY
        return [("work_wall_bar", _box(X_SHELF - BAR_T, X_SHELF, -ANCHOR_END, -ANCHOR_END + 330.0, z0, z0 + BAR_H)),
                ("dp_spacer_anchor_a", spacer("dp_spacer_anchor_a", (1, 2, 0), (X_SHELF - ra[1], KEY_W / 2 + 2.0, WELL_FLOOR))),
                ("dp_spacer_anchor_end", spacer("dp_spacer_anchor_end", (1, 0, 2), (X_SHELF - BAR_T - ge[1], -yw - ge[0], 0.0)))]
    raise ValueError(setup)


# ── the whole press ─────────────────────────────────────────────────────────────────────────
SETUPS = ("end0", "end1", "datum", "datum_far", "floor", "floor_far", "anchor")
KEEPER, BAND, TYRE = "dp_rear_clamp", "dp_band", "dp_tyre"
PRINTED = ("dp_base", "dp_sled", KEEPER, BAND, TYRE) + ("dp_rest", "dp_bed_a", "dp_bed_b") + tuple(CRADLES) + tuple(SPACERS)


def printed() -> dict:
    """Every printed part, where the press is built (the spacers and the rest as they print)."""
    out = {"dp_base": base(), "dp_sled": sled(), KEEPER: rear_clamp(0.0), BAND: band(0.0), TYRE: tyre(), "dp_rest": rest(0.0), "dp_bed_a": bed(0, 0.0), "dp_bed_b": bed(1, 0.0)}
    out.update({n: cradle(n) for n in CRADLES})
    out.update({n: spacer(n) for n in SPACERS})
    return out


def assembly(f: float = 0.0, setup: str = "end0") -> list:
    out = [("dp_base", base()), ("dp_sled", sled(f, clamped=True))] + [(KEEPER, rear_clamp(f, clamped=True)), (BAND, band(f, fitted=True))]
    out += [(f"dp_rod_{k}", r) for k, r in enumerate(rods())]
    out += [(f"dp_lm8uu_{k}", b) for k, b in enumerate(bushings(f))]
    for name, c, shank in pinch_sites(f):
        out += _pinch_parts(name, c, shank)
    out += _pinch_parts("arm", *arm_pinch(f)) + _pinch_parts("arm_rear", *rear_pinch(f))
    out += roller_hardware(f) + stop_parts(f) + base_hardware() + fixture(setup) + chuck_parts(f)
    return out


def intended_contact(a: str, b: str) -> bool:
    """For the overlap gate: the bit is in the work it is drilling."""
    pair = {a, b}
    return "chuck" in pair and (a.startswith("work_") or b.startswith("work_"))


def self_check() -> list:
    """(what, value, ok): clearances that must hold and install paths that must be clear."""
    res = []

    def add(what, value, ok):
        res.append((what, value, bool(ok)))

    bs = base()
    add("the axis over half a wall bar's height", round(AXIS_Z - WELL_FLOOR - BAR_H / 2, 2), AXIS_Z - WELL_FLOOR >= BAR_H / 2)
    add("retracted bit tip off a standing tie bar", round(X_SHELF - TIE_T - bit_x(0), 2), abs(X_SHELF - TIE_T - bit_x(0) - BIT_GAP) < 1e-6)
    gf = X_METAL - bit_x(0)
    add("retracted bit tip off a flat wall bar's end", round(gf, 2), 3.5 <= gf <= 4.5)
    add("deepest end hole in a flat wall bar", round(TRAVEL - gf, 1), TRAVEL - gf >= END_HOLE_MAX + 2.0)
    add("bit tip at full feed, past the thrust face", round(bit_x(TRAVEL) - X_SHELF, 1), bit_x(TRAVEL) > X_SHELF + 2.0)
    add("full feed: the housings on the head posts", round(X_HEAD - BLOCK_T - sled_front_full(), 2),
        abs(X_HEAD - BLOCK_T - sled_front_full()) < 1e-9)
    add("the stop's range (tip behind the post, screw right in)", STOP_L - BLOCK_T, STOP_L - BLOCK_T >= TRAVEL)
    jaws = ring_x(TRAVEL) + CH.X_JAW1
    add("the jaws at full feed, before the metal", round(X_METAL - jaws, 1), jaws < X_METAL - 2.0)
    add("base length (the bed's 250)", round(BASE_X1 - BASE_X0, 1), BASE_X1 - BASE_X0 <= 250.0)
    add("base width (the bed's 235)", 2 * BASE_HY, 2 * BASE_HY <= 235.0)
    add("rods behind the tail", round(X_TAIL0 - X_ROD0, 1), X_ROD0 < X_TAIL0)
    side = YR - HOUSE_D / 2 - (ROLL_R * math.cos(math.radians(30)) + BRG_OD / 2)
    add("a roller off the housing beside it", round(side, 2), side >= 1.5)
    from cadkit.fasteners import nut_depth
    pb = _rear_pinch_cutter(0.0).val().BoundingBox()
    lo, hi = pb.xmin - keeper_x(0.0)[0], keeper_x(0.0)[1] - pb.xmax
    add("rear clamp: skin under / over the pinch's pocket", (round(lo, 2), round(hi, 2)), min(lo, hi) >= REAR_SKIN - 1e-6)
    tip = sled_front_retracted() - 40.0                        # an M4 x 40's tip
    grip = min(keeper_x(0.0)[0] + nut_depth(_M4, True) - tip, _M4.insert_l)
    add("a roller's screw in its insert", round(grip, 2), grip >= 3.5)
    for f in (0.0, TRAVEL):
        sl, tag = sled(f, clamped=True), "f%.0f" % f
        hw = roller_hardware(f) + [(KEEPER, rear_clamp(f, clamped=True))]
        bd = band(f, fitted=True)
        arm_brg = [h for hn, h in hw if hn.startswith("dp_roller_brg_0")]      # drawn ARM_SQUEEZE into the band: intended
        hw = [(hn, h) for hn, h in hw if not hn.startswith("dp_roller_brg_0")]
        t = sum(_vol(h, bd) for h in arm_brg)
        add(f"{tag} the arm's rollers squeeze the band", round(t, 1), t > 0)
        t = _vol(sl, bd) + sum(_vol(h, bd) for _hn, h in hw)
        add(f"{tag} band x sled, rollers, rear clamp", t, t < 0.05)
        for n, v in chuck_parts(f):
            add(f"{tag} sled x {n}", _vol(sl, v), _vol(sl, v) == 0)
            add(f"{tag} base x {n}", _vol(bs, v), _vol(bs, v) == 0)
            t = sum(_vol(h, v) for _hn, h in hw)
            add(f"{tag} rollers x {n}", t, t == 0)
        add(f"{tag} base x sled", _vol(bs, sl), _vol(bs, sl) == 0)
        t = sum(_vol(bs, h) for _hn, h in hw)
        add(f"{tag} base x rollers", t, t == 0)
    sl = sled(0.0)
    ry, rz = _polar(ROLL_R - ARM_SQUEEZE, ROLL_DEG[0])
    xs = sled_front_retracted() - YOKE_T
    pin = _cyl_x(STUB_D, xs - 6.0, xs - 5.0, ry, rz)
    py, pz = _arm_pivot()
    swung = pin.rotate((0, py, pz), (1, py, pz), -arm_open_deg())
    want, got = _vol(sled(0.0, clamped=True), pin), _vol(sl, swung)
    add("printed: the arm's pin swung open with the arm", round(got / want, 3), got / want > 0.995)
    lift = swung.val().Center().z - AXIS_Z - ROLL_R
    add("printed: the arm's roller off the band", round(lift, 2), abs(lift - ARM_LIFT) < 0.05)
    add("printed: one solid", len(sl.solids().vals()), len(sl.solids().vals()) == 1)
    tot = sum(_vol(sl, v.translate((-dx, 0, 0))) for dx in range(4, 84, 4) for n, v in chuck_parts(0.0))
    add("the chuck slides +X in from behind, onto its seat", tot, tot == 0)
    tot = sum(_vol(r.translate((-dx, 0, 0)), bs.union(sl)) for dx in (0, 60, 120, 180) for r in rods())
    add("the rods slide in from behind the tail", tot, tot == 0)
    tot = sum(_vol(b.translate((-dx, 0, 0)), sl) for dx in range(4, 84, 4) for b in bushings(0.0))
    add("the bushings press into the sled from behind", tot, tot == 0)
    for n in SPACERS:
        add(f"{n} sizes", SPACERS[n][:3], min(SPACERS[n][:2]) >= 4.0)
    return res


if __name__ == "__main__":
    bad = 0
    for what, value, ok in self_check():
        if not ok or value:
            print(f"{'ok ' if ok else 'BAD'} {what:58s} {value}")
        bad += not ok
    for n, w in printed().items():
        bb = w.val().BoundingBox()
        print(f"{n:16s} {w.val().Volume() / 1000:6.1f} cm3  {len(w.solids().vals())} solid  "
              f"{bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f}")
    raise SystemExit(bad)
