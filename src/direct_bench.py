"""DIRECT BENCH -- every string's screw driven straight off its own NEMA17, no belt (user, 2026-11-09).

Began as a fit study (like v1's changer bench): bought parts as they are, printed frames as plain blocks, the
instrument's limits (pickup, deck, side walls, keyhead) as GHOSTS the overlap gate measures. Held
from the instrument: the crown at NUT_BLOCK_X, the bridge bearings (STRING_Z), the strings fanning
from nut_y to string_y (9.5), Tr8x2 screws and the brass H-nut, CARRIAGE_TRAVEL, SERVO42D motors.

THE LAYOUT
 1. TWO BENDS. Every string leaves the bridge bearing straight DOWN on one line (x = 0), and turns
    -X under a SECOND 688 at its row's depth. The rows' axles all sit on x = -8 under the bridge
    axle: a string dropping to a lower row passes 4 mm outside every upper axle (its surface is at
    x = -4) and 7 mm beside the upper rows' bearings (they sit only at their own strings' Y).
 2. THREE ROWS, string i on row i % 3, DZ apart. A screw passes other strings' motors on its way
    to its own, so a neighbour closer than the motor's half-width + the screw in Y (9.5 and 19
    both are) has to be DZ >= 21.15 + 4 + clearance away in Z. Strings three apart (28.5) clear
    in Y, so three rows are the fewest.
 3. THE SCREW LIES ALONG -X and the nut rides it: the string pulls the nut +X, the screw is in
    TENSION into its 688 at the motor end. A yoke on the nut's +X face holds the ball end on
    the screw axis (no couple, the X rig's yoke), a Ø3.5 rod through the nut's other ear keeps it
    from turning.
 4. THE SPRING WRAPS THE SCREW. An extension spring from a collar on the nut's boss back to one
    common ANCHOR WALL pulls the nut -X, on the axis. A fixed sleeve over the screw keeps the coils
    off the turning threads. It stops at the wall rather than running back to the motor: a Ø16
    spring passing the other motors would need ~30 of row pitch where the Ø8 screw needs 26.
 5. MOTORS COAXIAL, staggered along X in STATIONS. Two motors need different stations if their
    bodies overlap in YZ (closer than 44.7 in both Y and Z): rows 0 and 2 are 2 DZ apart, so they
    share; strings 57 apart on a row share. Four stations.
 6. EVERYTHING ON AXIS (user, 2026-11-09): every screw and motor runs straight along X under its
    own string, no yaw. String 1's motor then stands past today's +Y rail (42.75 + 21.15 > 54.75),
    and the rail MOVES OUT to clear it (RAIL_HI, "I don't mind the width change at the +y side").

    python3.12 -m src.direct_bench          -> the layout report;   --gate -> the overlap gate
    view: scope src.direct_bench --attr assembly, `agent_sync.py view --solo`
"""

from __future__ import annotations

import math
import re as _re
import functools as _functools
from functools import lru_cache as _lru_cache

from cadkit.kept import kept
try:                    # BOUGHT HARDWARE DRAWN AS IT IS (cadkit.mesh_parts, 2026-11-16): threads, knurls
    from cadkit.mesh_parts import placed, fused, insert_mesh, swap_bore, with_mesh, affine_of
except ImportError:     # a cadkit before them: the plain proxies, placed and joined as ever
    insert_mesh = swap_bore = None

    def placed(part, place):
        return place(part)

    def fused(parts):
        out = None
        for p in parts:
            out = p if out is None else out.union(p)
        return out
from cadkit.board_geom import mask_rgb as _mask_rgb   # a board is a solder-mask colour (cadkit f715f57)

import cadquery as cq

from . import dimensions as D
from . import m3_hardware as M3H
from cadkit.fasteners import HEAT_SET, NUT, NUT_END_SLIP, fitted_insert_cutter, fitted_insert
from cadkit.fasteners import M3 as CK_M3, clearance_cutter
from cadkit.holes import SHAFT_FIT_TEARDROP
from cadkit.threads import helical_body, no_clean
from .helpers import box_at, cyl_x, cyl_y, ball_bearing


def cyl_z(d: float, length: float, z0: float, *, x: float = 0.0, y: float = 0.0) -> cq.Workplane:
    """Solid cylinder along +Z from z0, centred on (x, y) (helpers has X and Y only)."""
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(
        d / 2, length, pnt=cq.Vector(x, y, z0), dir=cq.Vector(0, 0, 1)))

N = D.N_STRINGS
# THE TRAVEL (user, 2026-11-12): from the slack end (keyhole plate on the endplate) to where the nut may pull. Restringing leaves an unknown slack the motor
# takes up, so the travel covers slack -> open -> +3 st on the stretchiest string with hand slack
# to spare (E9's G#4: ~0.0-5 + 6.3 + 2.6 = ~14). It stops 1 mm short of the tightest spring's
# coils closing (string 10, 16.6 from the slack end), where that string's screw tip meets the
# keyplate (screw_tip: the tip is set there, 2026-11-18).
# 30 (user, 2026-12-08: "Go ahead with 30mm and assume it can handle 115N"; the 2026-12-07 spring plan): ONE
# STIFF SPRING for every slot, and WHERE a string sits in the travel is what sets its help -- a heavy string
# starts at the endplate, where the spring pulls hardest, a light one further along; the software parks the
# keyplate there from the copedent before the string is locked. 15.6 could not hold both ends of the supported
# envelope (docs/supported-strings.md). The 30 came from CALCULATED stretch (~60 % over the one string measured
# on the bench) with 2 of winding settle and 2 of scatter allowed: the worst case for room; it may shrink.
T_TRAVEL = 30.0
T_OPEN = D.DL_OPEN / T_TRAVEL                       # the pose drawn as "open": DL_OPEN from the slack end (a string's
                                                    # own open pitch is anywhere from ~4 to ~23 along the travel)

# ── rows ────────────────────────────────────────────────────────────────────────────────────
R = D.BRG688_OD / 2                                 # 8, every bend
BR_C = (D.BRIDGE_AXLE_X, D.BRIDGE_BEARING_Z)        # (-8, 8)
X_DROP = BR_C[0] + R                                # 0: every string's drop line
X_BEND = X_DROP - R                                 # -8: the bend axles, and the exit point
Z_TOP = -32.0                                       # row 0: the nut's ears (22) under the pickup (-20)
DZ = 26.4                                           # 21.15 + 4 + 0.5 + the gauges' half-diameters
LEVELS = 3


def level(i: int) -> int:
    return i % LEVELS


def z_level(k: int) -> float:
    """The string's exit height under row k's bend = the screw axis (less half the gauge)."""
    return Z_TOP - k * DZ


# THE SCREW AXES ARE GAUGE-AGNOSTIC (user, 2026-11-22: "Ideally we would support every string being the
# thinnest and thickest supported gauge"): each axis is where the MIDDLE of the gauge envelope leaves
# its bend, not the demo set's string. Any gauge .010-.080 on any string then leaves the bend within
# +-0.45 of the axis (a ~0.2 deg tilt on the run to the ball), and every collar is one part: shared
# pairs sit exactly SHARE_NB pitches apart at one height.
GAUGE_MIN = 0.010 * 25.4
DRIVE_GAUGE = (GAUGE_MIN + D.STRING_GAUGE_MAX) / 2        # 1.143 (.045)


def za(i: int) -> float:
    """String i's screw axis: the envelope's middle gauge leaving its bend (DRIVE_GAUGE)."""
    return z_level(level(i)) - DRIVE_GAUGE / 2


def y_of(i: int) -> float:
    return D.string_y(i)


# ── along the screw (x, before the yaw) ─────────────────────────────────────────────────────
# THE YOKE'S M3s (user, 2026-11-12): HEADS ON THE KEYHOLE PLATE'S +X FACE, each shank -X
# through the plate, the printed spacer and the nut flange into a brass INSERT in the collar (the
# collar then needs no way in for a head, and prints with no bridge: the old heads behind it
# needed a bayonet and pockets nothing could print). The insert's +X end is flush on the flange's
# back face, so the string's pull runs plate -> screws -> insert -> brass flange with no plastic
# in it; the inserts only hold the collar on against the spring. So the screw's length sets the
# yoke, and the yoke sets the gap from the nut to the ball -- the one lever on travel (the screw
# tip may come up to the ball). M3 x 30 (McMaster 91292A022; user 2026-11-12: travel to spare),
# a different SKU from the bar clamp's (two SKUs, user 2026-11-12); the spacer is shortened so
# it bites KEY_M3_ENGAGE into the insert (user, 2026-11-12: shorten the yoke slightly).
KEY_M3_L = 30.0
# THE YOKE GROWS YOKE_GROW (2026-12-08, the 30 mm travel): the leadscrew's tip stands a travel and the steel
# stack behind the yoke's +X face (screw_tip), and at slack the nut must still be on it. The old yoke left the
# nut 1.5 OFF the screw there. +15 (user, 2026-12-08: "Go with M3 x 50" -- +5 left 3.5 of thread, the spring's
# 115 N on under two turns: "that seems like it would concentrate the force onto a smaller area") leaves 13.5 of
# the nut's 15 on the screw at slack, all 15 from 1.5 into the travel. The stack's screw is M3 x 50. Everything
# behind the nut (springs, plugs, anchor, housings, motors) follows YOKE_GROW further -X (DRIVE_DX), and the
# guide rods grow by it.
YOKE_GROW = 15.0
# THE BRASS M3 INSERT (McMaster 94459A130) IS cadkit.fasteners.M3 (user, 2026-11-17: "fitted inserts
# should be done via cadkit and have a parameter for whether they are acting as nuts or heat set"):
# every pocket is fitted_insert_cutter(INS, ..., HEAT_SET or NUT) and every drawn insert
# fitted_insert(INS, ...), so two pockets of one mode cannot differ. HEAT_SET drops into 4.8 round
# (the bench's plug, 2026-11-17: the 4.0 pilot "much too small"); NUT slides into 5.5 round, 5.1
# sideways (the collar clamps, 2026-11-16).
INS = M3H.M3
COL_INS = (INS.insert_od, INS.insert_l)            # 4.7 over the knurl, 4.3 long
INS_HEAT_D = INS.insert_pocket_d(HEAT_SET)          # 4.8, printed round
INS_POCKET_L = COL_INS[1] + 0.3                     # a heat-set pocket's depth: the insert sinks flush
PLUG_EAR_HW = INS_HEAT_D / 2 + D.BEAD               # 3.2: their bosses, ONE bead round the pocket --
                                                    # the old boss: 0.9 already met string 4/6 and 5/7's
                                                    # plugs (probe 2026-11-17), so the drop-in pocket
                                                    # takes the wall down to the least we print
KEY_M3_ENGAGE = COL_INS[1] - 0.3                    # 4.0 of thread in the insert
YK_H = KEY_M3_L - D.NUT_FLANGE_T - KEY_M3_ENGAGE + YOKE_GROW   # 37.5: flange face -> plate's +X face
# THE KEYHOLE PLATE (user, 2026-11-12: a ball end on a 2.4 printed roof is ~8 mm^2 of plastic
# under the whole string, and the yoke's M3s threaded into plastic -- neither holds for years).
# The roof is now a LASER-CUT 304 PLATE, 4 mm, the nut plates' sheet (one JLCCNC order): the
# keyhole is cut in it and the yoke's two M3s pass through it (Ø3.4, heads on its +X face), so
# the string goes ball -> steel plate -> steel screws -> brass inserts -> nut, no thread in plastic. The printed yoke
# behind it only spaces it and shapes the ball's pocket. YK_H (flange face -> plate's +X face)
# is unchanged; the plate is its last YK_ROOF.
# THE BALL'S WHOLE LENGTH IN THE PLATE (user, 2026-11-18: "4mm pocket plus however much metal we need to
# hold the string reliably"): a 4 mm SEAT layer the 3-long ball sinks right into, nothing of it left to tip
# over a rim, and a 3 mm LOAD layer it pulls on -- the ball's ~4.9 mm^2 on it at ~30 MPa, and the layer
# bending between the two ear screws at ~35 MPa on a ~7 mm lever, a sixth of 304's yield (2 mm was ~77).
# Both sheets are stocks already quoted (the nut plates' 4, the old keyhole plate's 3). YK_H does NOT grow:
# the printed spacer behind gives up the 3, and the screw's tip loses nothing -- 7.4 short of an UNSEATED
# ball at full travel before, 8.4 short of the seated one now (the ball sits 4 further +X in its seat).
# ONE 3 mm POCKET SHEET (user, 2026-11-23: "Let's go with 3x2"; JLCCNC at 10 instruments $64 for 3 + 3 against
# $90 for 3 + 2 + 2). Hole up the ball is Ø4 along the pull: it now stands 1 behind the stack (0.19 past
# the -X face as it rests on the slit's edges), into the yoke's pocket. The roll landscape is unchanged
# (keyhole_v4 study rerun: every misrolled stop identical, the seat still the only deep rest, 1.8 of
# capture past the ball's equator instead of 2.8).
KEY_SEAT_DEPTH = 3.0                                # the seat layer: one 3 mm pocket sheet
KEY_LOAD_T = 3.0                                    # the layer the ball pulls on
# KEYHOLE v4, LASER STACK (user, 2026-11-22: "CNC is way too expensive ... stacked laser cut parts";
# src/test/keyhole_v4_laser_study.py, with v3's goals): the 4 mm seat sheet is now TWO 2 mm POCKET
# sheets (one outline, two per string) under the 3 mm LOAD sheet. The pocket is a KEY_POCKET_Y x
# KEY_POCKET_Z rectangle round the axis only a HOLE-UP ball (cylinder axis Z: Y 4, Z 3) fits; a
# sideways one (Y 3) falls straight through the 3.2 slit. The entry hole's rim passes through the
# pocket's top corner at KEY_CUSP_Y, so between seat and entry there is only a sliver with a point:
# no ledge a ball can stop on. The study's roll landscape holds at +-0.1 on every cut (JLCCNC's).
KEY_POCKET_SHEET = 3.0                              # the pocket sheet (cut >= sheet: 3.2 >= 3)
KEY_POCKET_Y = D.STRING_NUT_D + 0.25                # 4.25 (4.15 at -0.1 left a far-proud roll trap)
KEY_POCKET_Z = D.STRING_NUT_L + 0.2                 # 3.2
KEY_CUSP_Y = 1.5                                    # where the entry's rim meets the pocket's top
KEY_ARM_LO = -2.15                                  # the pocket sheets' slit stops here, flat
KEY_SLIT_Z0 = -3.2                                  # the load sheet's slit: round bottom here
assert KEY_POCKET_SHEET == KEY_SEAT_DEPTH
YK_ROOF = KEY_SEAT_DEPTH + KEY_LOAD_T               # 6: the steel stack (was 7; YK_H kept, the yoke 1 longer)
YK_D = D.NUT_FLANGE_L                               # 22: round, as the nut's flange
NUT_LIP_REG_D = D.NUT_LIP_D + 0.6                   # 10.8: the yoke's register on the nut's Ø10.2 lip,
                                                    # printed round from the bed (user, 2026-11-17:
                                                    # 10.7 "a touch undersized ... on with some force";
                                                    # the plank bench's 10.6 was too tight). The
                                                    # collar's bore round the boss is the same 10.8.
BRG_CLR = 1.0                                       # the endplate's face off the bend bearings' rim
# the rods' plate (and the balls' windows), the endplate's -X wall: its +X face BRG_CLR off the
# bend bearings' rim (user, 2026-11-12), its thickness whole beads, chosen for the load by the
# FEA (tools: the endplate under the strings' open-pitch pull, sustained). Its -X face is x_j,
# where the body's walls and floor end.
EP_PLATE_N = 4                                      # beads: FEA 2026-11-12, with the axles in their
                                                    # bores, 3.2 / 4.8 / 7.2 thick read 8.9 / 8.8 / 8.6
                                                    # MPa peak at open pitch: the axles tie the fingers,
                                                    # the plate barely matters; 3.2 clears the pickup
ROD_PLATE = (X_BEND - R - BRG_CLR - EP_PLATE_N * D.BEAD, X_BEND - R - BRG_CLR)
# THE DRIVE'S PLACE ALONG X (user, 2026-11-12: "tons of space at -X: move the motors, anchor, etc
# -X to make room for the 30 mm screw"). At the slack end the yoke's +X face stands YK_CLR off the
# endplate's plate; the nut, collar, springs, plugs, anchor plate and motors all sit DRIVE_DX
# further -X than the 2026-11-11 layout (nut flange at -42, anchor at -190), so the springs and
# the leadscrews keep their lengths; only the guide rods grow by DRIVE_DX.
# THE SLACK END IS CONTACT (user, 2026-11-12): to restring, the motor drives the keyhole plate
# all the way onto the endplate's plate, its hard stop
YK_CLR = 0.0
X_FT0 = ROD_PLATE[0] - YK_CLR - YK_H                # the nut flange's +X face at the slack end
X_YT0 = X_FT0 + YK_H                                # the yoke's +X face there
DRIVE_DX = -42.0 - X_FT0
# THE ROUND NUT (user, 2026-11-09): the common Tr8x2 brass flange nut, Ø22 x 3.5 flange with FOUR
# Ø3.5 holes on a Ø16 circle at 45 deg -- no flats needed here (a row's nuts are 28.5 apart, the
# next row's 28.1). Its holes do everything:
#   45 / 225 deg  two M3 x 12 SHCS from behind, through the collar's plate and the flange, into the
#                 yoke: they hold the yoke ON (the string pulls it +X, off the flange) and clamp the
#                 spring's collar, and a diagonal pair pulls on the axis.
#   135 deg       (was the guide rod's, through the nut; now empty -- see THE GUIDE ROD)
NUT_PCD = 16.0
HOLE_ANG = {"m3": (45.0, 225.0), "rod": 135.0, "web": (0.0, 180.0)}


# THE GUIDE ROD (user, 2026-11-11/12: one held at one end is no reliable rotation lock; hold it at
# BOTH ends). A 3/16 in 304 stainless rod (McMaster 89535K84, 2 ft lengths cut in three: ROD_L),
# outside the nut at GUIDE_R, GUIDE_ANG (the one direction free on all ten strings in the space
# scan; 30/210 sit on the plug's insert ears). One length for every string: its -X end in a blind
# seat in a boss on the ANCHOR PLUG (the plug's neck length varies, the seat's depth takes it),
# its +X end in the ROD PLATE. The NUT never touches it: the COLLAR (clamped to the nut by the
# M3s) carries a TAB with a RADIAL SLOT -- a close fit across (the rotation lock), GUIDE_FLOAT free
# along the radius, so the nut is never pushed off the screw's axis by a rod a little out of line.
GUIDE_D = 25.4 * 3 / 16                             # 4.76
# 15.35: 1.6 from its own string's spring-end sleeve; 325: as far as it goes from the NEIGHBOURS'
# collars and sleeves (user, 2026-11-12: rotate it, do not push it out; the scan put the worst
# neighbour gap at 4.5 there against 3.4 at 300, and the collar's tab 7 over the floor; 290 put
# the plug's boss into the next plug). 2026-11-16 (the anchor collars to Ø24.7 for two beads
# round their clamp): the rod passes collar B, so it stands SPIN_GAP outside that swept circle
# (15.65). (335 was tried with the ties and put the rod into the next string's nut collar along
# the travel: 325 stays, the ties take the room instead.)
GUIDE_R, GUIDE_ANG = 15.65, 325.0                   # off the screw axis; deg from +Y toward +Z
GUIDE_ANG_1 = GUIDE_ANG                             # string 1: as the rest


def guide_ang(i: int) -> float:
    return GUIDE_ANG_1 if i == 0 else GUIDE_ANG
GUIDE_SEAT = GUIDE_D + 0.2                          # its two seats, a slip fit (it is trapped)
GUIDE_SLOT = GUIDE_D + 0.1                          # the slot across, the rotation lock (user,
                                                    # 2026-11-18: +0.2 printed with play enough to
                                                    # turn before it grips; straight upright walls)
# THE ENDPLATE'S ROD SEAT (user, 2026-11-18: GUIDE_SEAT's +0.2 printed too small to take the rod).
# A round hole up the print (the endplate prints along X) on the 0.8 nozzle: the measured 1/4"
# fit (memory polymaker-hole-fit) is shaft + 0.85 for a snug slide in GF, and a hole this small
# shrinks at least as much -- so +0.85, the crush ribs at its bottom still biting ROD_RIB into the
# rod. Unverified at Ø4.76: the first print of it is the check.
EP_ROD_SEAT = GUIDE_D + 0.85                        # 5.61
PLUG_GUIDE_SEAT = GUIDE_SEAT + 0.4                   # the plug's: Ø5.36 (user, 2026-11-17: plug_9 would
                                                    # not go on the rod at all; +0.2 still too tight)
GUIDE_FLOAT = 0.4                                   # the slot's play along the radius, each way:
                                                    # print error between the rod's seats and the
                                                    # screw's axis (was 1.0; user, 2026-11-18: less,
                                                    # so the endplate's head slots stay small)
GUIDE_WALL = 3 * 0.8                                # round the slot and the seat: three beads
TAB_L = 8.0                                         # the tab along x: the slot's bearing length


def at_ang(a: float, r: float = NUT_PCD / 2):
    """(dy, dz) of angle a (deg, from +Y toward +Z) at radius r."""
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))


M3_HEAD = (5.5, 3.0)                                # SHCS head diameter, height
EP_HEAD_HOLE = M3_HEAD[0] + 0.6 + 0.85              # 6.95: the M3 heads' holes, 0.3 round the head
                                                    # as printed (upright, the same +0.85 rule)
EP_HEAD_LEAD = 0.8                                  # their 45 deg lead-in, a bead
M3_L = 12.0
# RESTRINGING (user, 2026-11-09): a KEYHOLE in the yoke's roof. The ball end goes in through a
# hole KEY_DROP off the axis (KEY_SIGN), then slides along a slit only the string fits through, to sit on the
# axis behind the roof; the string's pull holds it there. The rod plate has a WINDOW in front of
# each keyhole the ball passes through (it was a Ø2 hole: the ball could never get past it).
KEY_D = 5.4                                         # the ball's way in: any roll (4 x 3 corner to corner 5.0)
# its centre off the axis (v4): the rim through the pocket's top corner at (KEY_CUSP_Y, KEY_POCKET_Z / 2)
KEY_DROP = KEY_POCKET_Z / 2 + math.sqrt((KEY_D / 2) ** 2 - KEY_CUSP_Y ** 2)      # 3.84
# THE HOLE IS OVER THE AXIS (user, 2026-11-18): with the string running straight off the bearings,
# tension never pulled the ball up the slit, so the SEAT holds it under load and the hole goes
# where restringing is easiest -- on top: the ball drops in and falls down the slit into its seat
# by itself, and stays there slack while the string is wrapped. (It was KEY_DROP under the axis.)
KEY_SIGN = 1.0                                      # +1: the hole over the axis; -1: under
KEY_Z = KEY_SIGN * KEY_DROP                         # the hole's centre, z off the axis
# THE SLIT TAKES THE GAUGE ENVELOPE (user, 2026-11-18), not the set's heaviest: it was 2.2 for string 10's
# 1.78, only 0.17 over the .080 we support. AND ITS NECK (user, measured: string 10 swells to 2.2 at the
# nut, D.STRING_NECK_EXTRA): the swollen part is what sits in the slit. 0.2 of room over that, laser cut.
# The ball bears on what is left of its Ø4 face round the slit, ~6.3 mm^2: 147 N is ~23 MPa there,
# well under 304's yield (the printed stand-in's PETG-GF only has to last the bench).
# ...BUT KEPT TIGHT (user, 2026-11-18: "for the metal version I would aim for 2.2 to 2.25mm ... choose a
# value between based on the error tolerance of JLCCNC"). JLCCNC publishes +-0.1 on cut features and hole
# diameters (jlccnc.com/help/article/sheet-metal-fabrication-guidelines, 3.1), wider than that window,
# so the slit is set so its NARROWEST cut still passes string 10's measured 2.2 neck: 2.3 drawn, 2.2-2.4
# delivered, still far under the Ø4 ball. A .080 at the envelope swells to ~2.45 there and would NOT
# pass: a set that heavy needs this plate recut.
SLIT_TOL = 0.1                                      # JLCCNC's published cut tolerance, +-
# v4 (2026-11-22, v3's goals): 3.2 -- passes a .080's ~2.45 neck with room for its swell, and is over
# the ball's 3 so a hole-SIDEWAYS ball falls through instead of hanging (the 2.3 above is superseded)
SLIT_W = 3.2
# ...NARROWER ON A PRINTED STAND-IN (user, 2026-11-18): the printer rounds the slit's sharp corners where
# it meets the seat and the ball's hole, so the neck between them prints wider than drawn and the ball
# moves through it more easily than through the laser-cut steel. A stand-in carries ONE string, so its
# slit is sized for that one (slit_w_printed): its gauge, its neck, and the printed slot's ~0.4 loss + 0.2.
def slit_w_printed(g: float) -> float:
    return g + D.STRING_NECK_EXTRA + 0.6
# THE BALL'S SEAT (user, 2026-11-18: wrapped and pulled, "it pops out"): tension pulled at any
# angle slid the ball down the slit's flat face to the hole. A RECESS round the slit's top on the
# plate's -X face: tension pulls the ball INTO it, and to reach the hole it must first back out
# -X against the string. Drawn for the PRINTED plate (it lies on the bed: +1.0 over the ball for
# the shrink), just clear of the ball's hole (4.9 of 5.0 between centres).
# DEEPENED (user, 2026-11-18: "popped out of the keyplate once I started tensioning ... the pocket for
# the ball is 1.2mm deep but the ball is 3mm x 4mm"): 1.2 let the 3-long ball tip over the rim under a
# side pull. Now KEY_SEAT_DEPTH, the ball's whole length and 1 over (see YK_ROOF).
KEY_SEAT = (D.STRING_NUT_D + 1.0, KEY_SEAT_DEPTH)   # Ø5.0 x 4.0 deep (printed)
assert KEY_SEAT[1] >= D.STRING_NUT_L, "the ball stands out of its seat"
# ...ON THE STEEL PLATE (user, 2026-11-18: "will be sheet metal so ... laser cut"): TWO SHEETS, the
# 7 mm split 3 + 4 (KEY_LOAD_T + KEY_SEAT_DEPTH). The 3 mm KEYHOLE PLATE (+X, the heads on it) is the old plate; the 4 mm SEAT
# PLATE under it (-X, on the yoke) has the same outline, hole, slit and screw holes, and a Ø4.3
# hole round the slit's top: the recess, the sheet's thickness deep. Both clamped by the stack's
# screws; every other part sees the one 7 mm roof.
KEY_SEAT_T = KEY_SEAT_DEPTH                         # 4.0: the seat sheet, the seat as deep as the printed one
KEY_SEAT_STEEL = D.STRING_NUT_D + 0.3                # 4.3: laser cut, as drawn
# ...and its reach under / over the axis: its FLOOR level with the bottom of the keyhole's ball
# hole (user, 2026-11-12: a ball slid in along the floor drops straight into the pocket; a floor
# a ball's width lower ran it into the plate's steel under the hole)
WIN_Z = (min(KEY_Z - KEY_D / 2, -3.2), max(KEY_Z + KEY_D / 2, 3.2))
# THE SPRING (user, 2026-11-13: stainless, it lives inside the instrument for years): McMaster
# 9665K36 -- CUT-TO-LENGTH 302 STAINLESS, 0.75 in OD, 0.091 in wire, 20 in close-wound, straight
# cut ends; cut into SPRING_COILS whole-coil pieces (~5 a length, ~$6.40 each). 7.54 lbf (33.5 N)
# initial tension; 1.37 lbf/in for the 20 in length (~220 coils), so ~1.55 N/mm for 34 working
# coils -- ~10 % softer than the spring-steel 9654K335 it replaces (31.3 N, 1.72 N/mm at 35). Peak pull ~75 N: ~310 MPa
# in the wire (Wahl-corrected, C 7.2), well inside 302 spring wire's extension-spring allowable.
# A production spring is to be wound to a force-at-length drawing.
# Each end SCREWS
# ONTO A SEAT, its last coils wound over a plug of the spring's own inside diameter -- the way
# cut-to-length springs are meant to be ended -- so nothing is hooked off the axis.
#   NUT END: the COLLAR -- a plate clamped under the two M3 heads on the flange's back, two webs at
#            +-Y past the heads, and the seat on the far side of them, round the screw.
#   WALL END: the ANCHOR PLUG -- a seat on the plate's +X face, bolted through the plate to the
#            thrust HOUSING behind it (THE THRUST HOUSING).
#   NO SLEEVE (user, 2026-11-12): the plug and the collar never turn and the screw does, so a sleeve
#   round it rubbed wherever a bent screw whipped. The spring cannot reach the screw anyway: it is
#   always in tension (31 N before it stretches), so it stays straight post to post, Ø14.4 inside
#   round a Ø8 screw. Both parts are just SCREW_CLR round the screw.
# THE FRUGAL SPRING (user, 2026-11-24: "Let's try to get the 29 coil 1.6 version working"): McMaster
# 9664K27, MUSIC-WIRE extension spring STOCK, 0.625 in OD, 0.063 in wire, 36 in, 2.32 lbf (10.3 N)
# initial tension, $8.74 a stick -- 13 pieces a stick, ~$7 an instrument against the stainless's $64.
# Its low initial tension leaves 43 N of the 53 to come from stretch, so it takes many soft coils: 29
# working (the most the plug's room takes), 0.77 N/mm -- the pull falls from 56 N at slack through 53
# at open to 44 N at full raise (the stainless: 59 / 53 / 35): more help where the motor works hardest,
# less where a lowered string is lightest. The rate from the wire (music wire G 79.3 GPa; the formula
# gives both old springs' catalogue rates to under 1 %). Peak ~56 N: ~580 MPa in the wire (Wahl, C 8.9),
# about two thirds of music wire's extension-spring allowable at this size. Rust: a PTFE dry film.
# THE STIFF SPRING (user, 2026-12-07 / 12-08: "moving the anchor and changing to a thicker spring"): McMaster
# 9664K28, the same stock family and outside diameter one wire size up -- 0.625 in OD, 0.080 in wire, 36 in,
# 6.45 lbf (28.7 N) initial tension, $11.29 a stick (read off their table 2026-12-07), 11 pieces a stick. 28
# working coils: 2.28 N/mm, SPRING_F0 (115 N) with the keyplate on the endplate falling to 47 N at the end of
# the 30 mm travel, still 18 N over the coils closing. ~590 MPa in the wire at 115 N (Wahl, C 6.8), about two
# thirds of the allowable taken for this wire (an estimate, not McMaster's). 0.092 wire (9664K61) closes at
# 47 N, inside the travel. THE GRIP FITS BELOW ARE THE 1.6 WIRE'S, CARRIED OVER UNTESTED (user, 2026-12-08:
# "the exact spring grip that's not too important just try your best for now"): coupons before real parts.
SPRING_OD, SPRING_WIRE = 15.875, 2.032              # 0.625 / 0.080 in
SPRING_ID = SPRING_OD - 2 * SPRING_WIRE             # 11.81: the seats' diameter
SPRING_ACTIVE = 28                                  # working coils between the grips (whole turns)
SPRING_IT = 6.45 * 4.448222                         # 28.7 N initial tension (9664K28)
SPRING_G = 79300.0                                  # music wire, MPa
SPRING_K = (SPRING_G * SPRING_WIRE ** 4 / (8 * (SPRING_OD - SPRING_WIRE) ** 3)) / SPRING_ACTIVE   # 0.77 N/mm
# THE FORCE PER STRING (user, 2026-11-11: per-position lengths). Each string's spring is set at
# OPEN pitch to 95 % of its lightest string at -3 st (any C6/E9 gauge players use), less 1 N of
# drift over the +-3 st travel and less 5 N for the stock spring's tolerance (McMaster's
# +-0.3 lbf / +-10 % rate on a sibling: ~+-4..6 N); a strong spring then still stays under the
# string at -3 st, so the nut never crosses its backlash. Typical setups get 37..46 % help at
# their top raise. Index = string - 1. The plug's neck sets the stretch (spring_len_open).
# ONE FORCE FOR EVERY STRING (user, 2026-11-23: "you can have your thick low C at position 1 or 10 and
# it'll work either way" -- any set's strings at their intended tension, in any slot). The lightest
# intended string of the common C6 / E9 sets is ~19 lbf open (E9 light, D3 .028w at 615 mm: 60.5 N at
# -3 st); 95 % of that less the 6 N above is 51.5. The travel floors it at 53 with 34 working coils
# (less and the coils close inside the travel). 53 FOR ALL TEN (user, 2026-11-23: "less work for the
# motors and it seems very unlikely it would ever lead to a force flip"): 7.5 N under that string at
# -3 st; only a strong-tolerance spring on a ~19 lbf wound string lowered a full 3 st comes close
# (traditional copedents lower those 2 st at most). One plug; screws cut one length per station.
# ...SUPERSEDED 2026-12-08: ONE PULL AT THE ENDPLATE, SPRING_F0, the same plug in every slot. A string's help is
# set by where the software starts it along the travel (its lowest played note 5 % + 6 N over the spring there),
# not by its plug's neck.
SPRING_F0 = 115.0
# HOW AN END HOLDS (user, 2026-11-09: "wrap the wire at the end around something"). Each seat is a
# THREADED POST: a helical groove the spring's last GRIP_TURNS coils are screwed into (the wire
# wraps the post, the load spread round the whole thread; its crests show between the coils).
# THE GRIP SLEEVE (user, 2026-11-12: no bent end): over each end's grip coils, a printed SLEEVE
# carrying the OTHER HALF of the thread (the post's groove holds the wire's inner half, the
# sleeve's its outer), screwed on over the coils home against the stop flange by hand and held
# there by ONE SCREW (the sleeves' LOCK, below; the detent teeth that were here could not be
# printed true). So the spring is just cut to SPRING_COILS: no bending, no heating, no tang.
# THE GRIP THREAD IS THE SPRING'S OWN PITCH (user, 2026-11-17, bench: at 3.6 the wire had to be
# pulled open to the printed grooves, the post's crests were shaved by it, and the sleeve only
# went on by the wire cutting its own way -- which it did, and held, back and forth). The spring
# is close-wound, so its coils lie one wire apart: GRIP_PITCH is SPRING_WIRE and the coils go on
# as they come. FOUR turns (user, 2026-11-17, bench: "the threads seem short ... increase the
# amount of spring that gets engaged"): 9.24 of grip, under the old 3 x 3.6. The pieces are cut to
# SPRING_COILS (42), so the working coils and the rate stay as they were; the plugs' necks take up the
# longer spring (no anchor or motor moves).
GRIP_TURNS, GRIP_PITCH = 6, SPRING_WIRE              # 6 of the 1.6 wire (9.6 of grip; the 0.091's
                                                    # 4 x 2.31 held on the bench)
SPRING_COILS = SPRING_ACTIVE + 2 * GRIP_TURNS       # 42: the cut piece
SEAT_GRIP = GRIP_TURNS * GRIP_PITCH                 # 9.24 of post under them
SEAT_L = SEAT_GRIP                                   # no more: the open coils cross past it
SLEEVE_WALL = 2 * D.BEAD                            # the grip sleeve's wall past the spring
SLEEVE_OD = SPRING_OD + 0.2 + 2 * SLEEVE_WALL        # 19.28, the 0.625 spring's
# THE THREADS' FIT (2026-11-17). Each groove is the wire's Ø plus a clearance, on the wire's
# centre line. At the spring's own pitch neighbouring grooves overlap, so there is no land: the
# crests are the cusps where two turns' grooves meet, GROOVE_CUSP(g) off the wire's centre, and
# what holds the wire is how far a cusp reaches into the valley between two coils (the wire's
# radius less that). The SLEEVE's is a hole (printed holes come out small): +0.3, so its cusps
# reach ~0.55 into the outside valleys and the print's shrink only makes the wire cut a little,
# which the bench showed holds. The POST's is cut in the outside of a boss: +0.2, ~0.66 into the
# inside valleys (user, 2026-11-17, bench: at +0.4 "a bit too loose ... the overall diameter could
# be larger"). The bore and the post's blank only need to lie between
# the wire's centre line and the cusps (the grooves then cut every bit of them): asserted.
SLEEVE_GROOVE_P = (SPRING_WIRE + 0.50, 0.0)          # 2026-12-13, the 9664K28 2.03 wire (user, spring_thread_k28
                                                     # sleeves 030..050: "the largest most clearance outer
                                                     # thread wins") -- was +0.40, the 1.6 wire's:
                                                     # Ø, its centre off R_COIL (+ out): the plug's
                                                     # (PETG-GF) OUTER thread (user, 2026-11-17: +0.3
                                                     # a touch tight, "a bit too much wrist strength";
                                                     # 11-29 1.6 wire coupons: +0.35 "felt good" alone;
                                                     # 12-03 the real plug, post and sleeve together:
                                                     # too tight, the outer thread blamed -> +0.40)
SLEEVE_GROOVE_C = (SPRING_WIRE + 0.40, 0.0)          # 2026-12-13, the 9664K28 2.03 wire (user, pctg_spring_thread_k28
                                                     # sleeves 040..060: "for outer, tightest is ideal") -- was
                                                     # +0.30, the 1.6 wire's: the collar's (PCTG): user 11-29, spring_thread_pctg
                                                     # sleeves 025..045, "the second tightest" = +0.30
# THE 1.6 WIRE'S POST (user, 2026-11-29, spring_thread coupons, PETG-GF on the 0.8 nozzle): +0.2..0.4
# "way too loose", +0.1 "decent"; the groove can't narrow further at pitch = wire, so the post grows by
# moving the +0.1 groove OUTWARD -- +0.30 on the radius "good, don't want to go any larger". The 2.31
# wire's per-material fits (11-17: collar PCTG +0.2, plug PETG-GF +0.3) did not carry over. PCTG
# (user 11-29, spring_thread_pctg ladder up20..up40): up35, one step bigger than PETG-GF.
POST_GROOVE_C = (SPRING_WIRE + 0.1, 0.15)            # the collar's (PCTG) post. 2026-12-13, the 9664K28 wire (user,
                                                     # pctg_spring_thread_k28 posts up05..up35: up05 "a bit too
                                                     # loose, second loosest is the best") -- was 0.35, the 1.6 wire's
POST_GROOVE_P = (SPRING_WIRE + 0.1, 0.04)            # 2026-12-13, the 9664K28 2.03 wire (user, bench plugs up15 /
                                                     # up05 with the +0.50 sleeve: "the looser of the two fits
                                                     # perfect"). Drawn 0.04, not 0.05: at +0.1 / 0.05 out the
                                                     # groove's inner edge lies EXACTLY on the wire's inner face
                                                     # (r + 0.05 - 0.05), and that tangency failed the gate's
                                                     # spring <-> plug boolean (lead, 12-13). 0.01 is far under
                                                     # the print's resolution. Was 0.25, the 1.6 wire's:
                                                     # the plug's (PETG-GF): 0.30 -> 0.25 (12-03: the real
                                                     # plug still too tight with the sleeve at +0.40)
CREST_FLAT = 0.05                                    # the blank this far short of the cusps


def groove_cusp(g) -> float:
    """How far off R_COIL a groove's cusps (its crests) lie: two turns' circles meeting."""
    return math.sqrt((g[0] / 2) ** 2 - (GRIP_PITCH / 2) ** 2)


# THE BLANKS END AT THE CRESTS (2026-11-17). Neighbouring turns' circles overlap at this pitch,
# and cut as overlapping sweeps OCCT returns broken solids (the post in 4 pieces, the sleeve a
# negative volume). So the post's blank and the sleeve's bore stop CREST_FLAT short of the cusp
# radius, and each turn's cutter is its circle CLIPPED there: narrower than a pitch, so no two
# turns overlap (cadkit/threads.py's rule); the crests are a hair of flat the nozzle rounds anyway.
def sleeve_clr(g) -> float:
    """The sleeve's bore off R_COIL for groove g."""
    return groove_cusp(g) + g[1] + CREST_FLAT


SLEEVE_CLR = sleeve_clr(SLEEVE_GROOVE_C)             # the collar's bore off R_COIL (its stack channels)
def post_in(g) -> float:
    """The post's blank in off R_COIL for groove g: CREST_FLAT short of its cusps."""
    return groove_cusp(g) - g[1] + CREST_FLAT
# A LEAD-IN at every end the spring's cut end starts its thread at (user, 2026-11-17: the sleeve
# printed on its far end "hits a wall and can't keep cutting" -- the first layers squashed onto
# the bed close the groove's mouth): a 45 deg cone from past the wire's outside to the cusps.
LEAD_PAST = 0.3
# ONE OD FROM THE STOP TO THE GRIP'S END (user, 2026-12-17: "let's change to a single OD ... lock it to a number
# of bead widths"): the solid each spring end butts against is as round as the grip, SLEEVE_WALL (two beads) past the
# spring. It was 22.45, the 0.75 spring's SLEEVE_OD, kept when the spring shrank: a 1.6 step nothing needed.
# At the least: the wall (~1 MPa of hoop from the spring's 115 N on two beads). At the most: the collar's guide rod,
# r 13.3. The stack's inserts reach r 10.75 and have their own bumps, whatever this is.
STOP_D, STOP_T = SLEEVE_OD, 2.0
R_COIL = (SPRING_OD - SPRING_WIRE) / 2              # 8.37: the wire's centre
SEAT_D = 2 * (R_COIL - post_in(POST_GROOVE_C))     # the posts' widest crests (the collar's)
PLUG_GAP = 4.5                                      # the plug's flange off the plate: with the
                                                    # flange the ears' 6.5 (an M4 insert's 5 and
                                                    # the bolt's tip past it)
SCREW_CLR = 10.0                                    # the plug's and collar's holes round the Ø8 screw
# THE NECK'S WALL IS TWO BEADS (user's bench, 2026-12-17: string 6's printed with slits down it). It was as round as
# the spring's bore (11.8), 0.9 round the screw's way: one bead, which parted wherever it met an ear's.
PLUG_NECK_D = SCREW_CLR + 2 * D.MIN_WALL_2P          # 13.2
# THE GRIP IS ONE PART WITH ITS PLUG OR COLLAR (user, 2026-11-17): the sleeves and their M3
# locks are gone. The spring's two ends are one helix in two fixed threads, so it can only turn
# by walking deeper into one end, and it bottoms there (under half a turn when the collar's
# holes are aligned to its nut).


# THE ANCHOR PLATE (user, 2026-11-09): every spring's pull, about 73 N each and ~730 N in all,
# held ALL THE TIME. A printed wall fails under it (4.8 PETG-GF across 97 between the cheeks,
# holed to ~30 of section: ~77 MPa, ~7 mm of sag, then creep). It is LASER-CUT 304 STAINLESS,
# 4 mm, the nut plates' stock and order (JLCCNC sheet metal), BENT INTO A TRAY: its top, bottom
# and both ends folded ANCHOR_FL toward +X. The top and bottom folds make it a channel ~16 deep
# (I ~5800 mm^4 through the worst hole row: ~50 MPa at the middle of the rail-to-rail span,
# yield 205; a flat sheet: I ~360, ~215 MPa and 1.4 mm of sag -- the folds stay). The END FOLDS
# lie flat on the side walls and BEAR ON SCREW SHANKS (user, 2026-11-12, replacing the pins):
# ANCHOR_SCREW_N M4 button heads a side, put in from inside the EMPTY body before anything else
# (so no key has to reach past the springs, and nothing shows outside), each through the rail's
# inner skin and tapped into the A-36 bar (since 2026-12-10 THROUGH A HOLE IN THE END FOLD, its
# head on the fold; see below). The tray drops in from above against a printed REFERENCE RIB on
# each wall (at the web's -X face); the strings and springs pull it +X (~2 kN), the holes' walls
# onto the shanks, steel on steel into the bars. The heads keep the folds on the walls; the UI and the deck over it keep it
# from lifting when the strings are off.
ANCHOR_T = 4.0
ANCHOR = (-190.0 - DRIVE_DX - ANCHOR_T, -190.0 - DRIVE_DX)   # the plate's web, x
ANCHOR_Z = (None, -8.0)                             # its top at most (DECK_UNDER -3.2); _anchor_z
ANCHOR_FL = 16.0                                    # the top and bottom folds' depth, toward +X
ANCHOR_CLR = 0.5                                    # off the body's walls and floor, and under the UI
M4_HEAD = (7.6, 2.2)                                # ISO 7380 button head (the housing's bolts)
# THE SCREWS: ~2 kN over 2 x ANCHOR_SCREW_N = 250 N each, bending the shank over ~4.3 (the fold's
# middle off the bar's face, through the skin): ~350 MPa in the M4's core (Ø3.14), under the 18-8
# (A2-70) button heads' ~450 yield; three a side was ~470, at yield. M4 x 10, the stock length the
# instrument already buys 80 of: the spacer and the skin take 6.6, 3.4 (~5 turns) in the bar.
# THE SCREWS GO THROUGH HOLES IN THE END FOLDS (user, 2026-12-10, replacing shanks beside the
# folds' edges): the holes are laser-cut with the blank, so the tray's X (and Z) is set by the
# screws, not by a bent flange's length (+-0.3); the tray no longer slides on the shanks. Each head
# sits on the fold's inner face, so the body's printed depth guides are gone. The hole is as near
# the web as JLCCNC's hole-to-bend rule lets it (its edge 2 x T off the web's inner face): the heads
# end ~2 mm inside the folds' +X edge, leaving the brain board's -X end the slide room to clear the
# +X endplate (it comes out -X, then up, with that endplate on). Screwed in with the tray in place.
ANCHOR_SCREW_N, ANCHOR_SCREW_L = 4, 10.0
# THE RIBBON SLOT (owner 2026-12-11): the connector board's 30-way ribbon runs -Y to the -Y wall and along it
# to the brain board; at the anchor it steps off the wall (the end fold and its screw heads) and goes through
# the web here, a stadium long in z that passes the FFSD-15 socket's head (23.2 x 5.1) with ~2 mm all round.
# Its edges stay ANCHOR_SLOT_EDGE off the -Y end fold's and the bottom fold's outer faces (a laser-cut hole
# about 2.5 T + the bend radius from a bend, so the folds bend true); nearest web hole (rod 12's seat) 11.5 away.
ANCHOR_SLOT = (10.0, 30.0)                          # width (y), length (z), ends round
ANCHOR_SLOT_EDGE = 14.0
ANCHOR_HOLE_D = 4.4                                 # M4 clearance, laser-cut in the end folds
ANCHOR_SPACER_L = ANCHOR_CLR + ANCHOR_T             # the head's seat off the wall: the fold's gap and thickness
ANCHOR_SCREW_DX = 2 * ANCHOR_T + ANCHOR_HOLE_D / 2  # the shank's axis off the web's +X face (hole-to-bend 2T)
# THE CONNECTOR BOARD R1's SEAT (lead / bronner, 2026-12-01; the routed board a7c42580): 100 x 100,
# flat on the floor's posts, parts up. Its one M4 near the +X edge, its -X edge under two hooks.
# src.new_boards_view checks the drawn board against every number here.
CB_BOSS = (-532.65, -34.0, -102.2)                  # the M4 boss: x, y, top (the board's underside)
CB_BOX = ((-622.65, -522.65), (-64.0, 36.0))        # the board's outline: x, y
CB_T = 1.6
CB_HOOK_Y = ((-49.0, -41.0), (28.0, 36.0))          # bronner's two bare patches on the -X edge (2.5 deep)
CB_HOOK_GAP, CB_HOOK_OVER = 0.3, 2.3                # the post's face off the edge; the ramp's reach over it
CB_HOOK_X0 = -627.3                                 # the posts' backs: the leg adapters' ribs' +X edge
CB_REST_D = 8 * D.BEAD                              # 6.4: bronner's spots are 6 with no tail inside 8
CB_REST = ((-597.25, -47.4), (-564.05, -47.4), (-597.25, -13.4), (-564.05, -13.4))
ANCHOR_RIB = (3 * D.BEAD, 10.0, 0.2)                # the reference rib: across x, out from the wall
                                                    # (past the bend's radius), its gap to the web
# THE COLLAR (user, 2026-11-12): SOLID from the nut flange back to its stop flange, as round as
# the flange (STOP_D), PRINTED +X -> -X, its +X face (on the flange) on the bed: two insert pockets
# up from that face, each under a 45 deg CONE ROOF, the stop flange's face and its detent teeth on
# top. Nothing overhangs. COLLAR_L is the length the plate and the old heads' room took, kept so
# the springs keep their lengths.
COLLAR_L = 3.0 + M3_HEAD[1] + 0.5                   # 6.5: flange's back face -> the stop flange

def x_yt(t: float) -> float:
    return X_YT0 - t * T_TRAVEL


def x_ft(t: float) -> float:
    """Nut flange's +X face."""
    return x_yt(t) - YK_H


def x_collar(t: float):
    """The collar along x: its +X face (on the nut flange's back), the stop flange (from, to),
    the seat (from, to) -- the seat runs -X from the flange, the spring's end on the flange."""
    pb = x_ft(t) - D.NUT_FLANGE_T                   # the nut flange's back face
    f1 = pb - COLLAR_L
    f0 = f1 - STOP_T
    return pb, (f0, f1), (f0 - SEAT_L, f0)


def spring_len_slack() -> float:
    """The spring, end coil centre to end coil centre, with the keyplate on the endplate: the grips plus the
    working coils close-wound and stretched to SPRING_F0."""
    return 2 * SEAT_GRIP + SPRING_ACTIVE * SPRING_WIRE + (SPRING_F0 - SPRING_IT) / SPRING_K


def _plug_x0(i=None) -> float:
    """The plug's flange face off the plate: PLUG_GAP, and string i's neck longer by however much
    shorter its spring sits than the plain plug would leave it (None: the plain plug)."""
    f0 = ANCHOR[1] + PLUG_GAP
    if i is None:
        return f0
    free = x_collar(0.0)[1][0] - SPRING_WIRE / 2 - (f0 + STOP_T + SPRING_WIRE / 2)
    d = free - spring_len_slack()
    assert d >= 0, f"string {i + 1}: its spring wants {-d:.1f} more than the plain plug leaves"
    return f0 + d


def x_plug(i=None):
    """The anchor plug along x: the neck off the plate's +X face, the stop flange, the seat."""
    a1 = ANCHOR[1]
    f0 = _plug_x0(i)
    return (a1, f0), (f0, f0 + STOP_T), (f0 + STOP_T, f0 + STOP_T + SEAT_L)


def spring_span(t: float, i=None):
    """The spring, x from..to: its end coils' centres a wire's radius off each flange face."""
    return x_plug(i)[1][1] + SPRING_WIRE / 2, x_collar(t)[1][0] - SPRING_WIRE / 2


def spring_force(t: float, i: int) -> float:
    span = spring_span(t, i)
    return SPRING_IT + SPRING_K * (span[1] - span[0] - 2 * SEAT_GRIP - SPRING_ACTIVE * SPRING_WIRE)


# THE SCREW'S TIP IS SET ON THE KEYPLATE, THE SPRING CLOSED (user, 2026-11-18: setting the collars
# against the spring in a crowded instrument was the hard step). Assembled with no string, the spring's
# own initial tension pulls the nut -X until its coils close solid; the screw is threaded in until its
# tip touches the keyplate's back face, and the collars are turned onto the bearing and clamped --
# nothing pushes on the screw then, so they turn easily. So the tip stands where each string's coils
# close (t_coil_close), and the screw's stop and the spring's stop are one. The travel (T_TRAVEL, slack
# to +3 st) stops short of every string's; the window the yoke gives (YK_H + NUT_H - YK_ROOF) bounds it.
# The screws are cut per string to suit (report()); spring-to-spring scatter moves the motor end.
def t_coil_close(i: int) -> float:
    """t at which string i's spring closes solid (coil on coil between its grips)."""
    closed = 2 * SEAT_GRIP + SPRING_ACTIVE * SPRING_WIRE
    lo, hi = 0.0, 4.0
    for _ in range(60):
        m = (lo + hi) / 2
        a, b = spring_span(m, i)
        lo, hi = (m, hi) if b - a > closed else (lo, m)
    return lo


# ...THEN HALF A TURN BACK (2026-11-23, the 3 + 3 stack): a seated ball now stands 1 behind the keyplate's
# back face, so a tip left touching it would meet the ball at full travel. Touch, then back off SCREW_BACKOFF
# turns: the tip sits where the 7 mm stack's back face was, and every cut length is as it was.
SCREW_BACKOFF = 0.5                                 # turns
BALL_PROUD = KEY_LOAD_T + D.STRING_NUT_D - YK_ROOF  # 1.0: a seated ball past the stack's back face


# THE SOFT SPRING DOES NOT CLOSE NEAR THE TRAVEL (2026-11-24): 29 coils of 9664K27 close ~45 past full
# raise, far outside the yoke's window. So the nut is held where the stainless spring closed (T_TIP,
# every screw length kept) by the SPRING GAUGE (spring_gauge, a printed tool): a C round the spring
# from the plug's stop flange to the collar's, its length the span there. Assembled with no string,
# the spring pulls the collar onto the gauge; the screw is threaded in until its tip touches the
# keyplate's back face, backed off, the collars clamped, the gauge pulled off sideways.
T_TIP = 1.0 + 0.5 / T_TRAVEL                        # 0.5 past the travel's end (was 1.0603, where the 0.091
                                                    # stainless's coils closed, when the travel was 15.6)


def screw_tip(i: int) -> float:
    """String i's screw tip: touched on the keyplate's back face with the nut at T_TIP, backed off."""
    return x_yt(T_TIP) - YK_ROOF - SCREW_BACKOFF * D.SCREW_PITCH


assert SCREW_BACKOFF * D.SCREW_PITCH >= BALL_PROUD, "the tip meets a seated ball at full travel"


# at slack the keyplate is on the endplate, so the nut cannot run off the screw; the weakest springs
# (strings 1, 2, 4: they close past the yoke's window) still leave over a turn in the nut there, where
# only the spring pulls (~65 N on brass Tr8)
SLACK_ENGAGE_MIN = D.SCREW_PITCH
for _i in range(N):
    assert t_coil_close(_i) > 1.0, f"string {_i + 1}'s spring closes inside the travel"
    assert screw_tip(_i) - (x_ft(0.0) - D.NUT_H) >= SLACK_ENGAGE_MIN, f"string {_i + 1}: under a turn in the nut at slack"


# INSTALLING THE RODS (user, 2026-11-12: "we need a way to install the guide rods"). Each goes in
# LAST, from -X: through a hole in the anchor plate, the plug's boss (a through hole), the
# collar's slot, and home into its blind seat in the endplate, where three CRUSH RIBS grip its
# tip (ROD_GRIP: the only axial load is the tab's ~2 N of friction). So the endplate is on and
# screwed down first, and no rod has to find a hidden hole. Its -X end stands out of the plate's
# -X face into the housing's CAP (a blind pocket on a boss), for pliers to pull it.
# its +X end, deep in the endplate (user, 2026-11-13: "deepen the guide rod holes", 1.6 of
# plastic kept round them): with the endplate printed +X -> -X the axle bores peak -X and are
# round in z, so every rod passes 2.5+ over or under them; what stops the seat is the strings'
# slots (X_DROP - EP_STR_CLR, open the full height), which the rods of strings 4, 7 and 10 cross.
# The seat's floor ROD_SEAT_WALL short of them: ~24 of grip
ROD_SEAT_WALL = 1.6
EP_STR_CLR = 1.5                                    # the endplate's fill stands this far -X of the
                                                    # string's vertical drop (user: inset for clearance)
ROD_TIP = X_DROP - EP_STR_CLR - ROD_SEAT_WALL - 0.3
# THE SLOT'S ROOF (user, 2026-11-13): the slot's -X end is a 45 deg gable peaked -X (the build
# direction), SLOT_ROOF_CLR square off every gauge the instrument takes (the string's centre drops
# at X_DROP + g/2, round the bearing's OD). The rods beside it keep ROD_SEAT_WALL (asserted below,
# where rod_yz exists).
SLOT_ROOF_CLR = 1.0
SLOT_APEX_X = min(X_DROP + g / 2 - math.sqrt(2) * (g / 2 + SLOT_ROOF_CLR)
                  for g in tuple(D.STRING_GAUGE) + (D.STRING_GAUGE_MAX,))
# ITS LENGTH: a 2 ft stock length (McMaster 89535K84) cut in THREE EQUAL pieces, no offcut (user,
# 2026-11-13: "use the entire thing ... saves another cut"; the rod may be -5/+10 of 193.3).
# 609.6 / 3, less the two cuts' kerf (~1 each); the stock is cut long (+ tolerance), so a piece
# lands ROD_L .. a third (rod_l_max). Pushed home in its seat, the rest is -X: the housing's cap
# 2026-12-08 (the 30 mm travel): the anchor stands YOKE_GROW further -X, so a third of a 2 ft length no longer
# reaches the cap. 217.5 = the old third + the 15. FOUR FROM A 3 ft LENGTH (user, 2026-12-08: "Go with 3 ft
# lengths"; $4.32, read off McMaster that day): three cuts, ~41 left on the last piece, trimmed like the others
# (a 2 ft length gave two and 173 of waste).
ROD_STOCK, ROD_PIECES, ROD_KERF = 914.4, 4, 1.0
ROD_L = 202.5 + YOKE_GROW                           # 217.5
ROD_END = ROD_TIP - ROD_L                           # every string the same
ROD_GRIP, ROD_RIB = 4.0, 0.15                       # the ribs: length at the seat's bottom, bite

# ── motors and stations ─────────────────────────────────────────────────────────────────────
M_HALF = D.MOTOR_SQ / 2                             # 21.15
M_BACK = 60.7                                       # pulley plane -> the driver's back
M_FACE = 7.5                                        # pulley plane -> the faceplate
PLUG = (21.15, 29.9, 6.2, 44.5, 38.5)               # coil plug + leads: off the axis from..to,
                                                    # half-width, and its x range (back of ref)
# THE COUPLER IS ONE PRINTED PIECE (user, 2026-11-09), x from the pulley plane:
#   MOTOR END  the motor pulley's own open D bore (components.MOTOR_BORE_CLR) over the shaft's
#              flat, -4 .. +4: its -X face on the D key's stop, the shaft cut flush at +4 as
#              for the pulley (MOTOR_SHAFT_CUT_L). A friction fit: it TURNS the screw, nothing
#              more -- the string pulls the screw +X, away from the motor, so no thrust reaches
#              the shaft.
#   SCREW END  a formed-thread socket the screw turns into, pinched by the anchor collars' own
#              clamp (_coupler: the collar with a shaft section): ONE M3 x 10 across the split
#              into an insert used as a nut (_coupler_clamp). The drilled cross pin is gone.
#   THRUST     none: the coupler only TURNS the screw (~0.09 N m). The thrust bearings are on the
#              anchor plate (THE THRUST HOUSING below), so the motor carries no axial load.
from .motor_coupler import CPL_D, CPL_X, CPL_GRIP, SCREW_X0   # src.motor_coupler

# THE THRUST HOUSING (user, 2026-11-09: "put the thrust bearings on the anchor"; one 688 since
# 2026-11-14; both collars clamped, 2026-11-15). Along -X from the anchor plate's -X face:
#   COLLAR B   threaded on the Tr8 and pinched by its M3, its boss on the inner race's +X face
#   HOUSING    over collar B from the plate WITHOUT TOUCHING IT (posts only round it), then its
#              LIP on the outer race's +X face, then the bearing's POCKET (open -X)
#   BEARING    the one 688
#   LID        on the outer race's -X face, shutting the bearing in
#   COLLAR A   the same part as B, turned end for end, its boss on the inner race's -X face
# Two M3 x 30 (the yoke's SKU) through the lid, the housing's posts and the plate into heat-set
# inserts in the plug clamp lid, housing, plate and plug together. The inner race is pinched
# between the collars' bosses, the outer race between the lip and the lid: with the spring and
# the motor off the screw cannot move along X at all.
#   strings on:  the screw pulls +X: collar A -> inner race -> outer race -> the lip -> the
#                housing's posts -> THE PLATE (compression). The plug's spring pull meets it in
#                the ties.
#   strings off: the spring pushes the screw -X: collar B -> inner race -> outer race -> the lid
#                -> the ties -> the plug, whose spring pull it is: the plate sees nothing.
# Either way the motor only turns the screw.
# THE BEARING'S POCKET (user, 2026-11-17): drawn at the 688's own 16.0 it would print ~0.3-0.4
# under (every round hole along the build has: the yoke's 10.6 on a 10.2 lip too tight, 10.7
# slides; the guide rod needed +0.6, the M3 +0.7). The lip and the lid hold the bearing in X, so
# the pocket only centres it: 16.3, a firm push by hand (16.2 if it comes out loose). Its mouth
# is on the bed, so a 45 deg CHAMFER there takes the elephant's foot.
HOUSE_POCKET_D = D.BRG688_OD + 0.3                  # 16.3
HOUSE_MOUTH_CH = 0.5
# THE BAYONET (user, 2026-11-18: "the lid is still separating from the housing. We need support all
# the way around, not just at the two screws"): the lid's +X face carries BAY_N slant-hook teeth
# (cadkit joinery.bayonet) that drop through as many pockets in the housing's -X face and twist
# under its lips. The teeth's straight face IS the bearing's bore (no housing wall inside them), so
# the ring only needs the tooth (1.6 neck, 1.6 tall), its undercut and a 1.6 wall outside it:
# r 8.15 -> 12.4 leaves the undercut 0.75 (25 deg off the axis). 12.4 is what the neighbours allow
# (their ears stand 12.9 off each axis at the lid's x). The ties stop the twist; seated, each lid
# turns ~14 deg at most before its ears meet a NEIGHBOUR'S lid (scratch bay3.py). AS FEW TEETH AS THE
# TWIST ALLOWS, set by an INSTALL ORDER (user, 2026-11-18: longer teeth and pockets print surer; "set the
# number of tenons based on that while going as few as possible"): every lid/sense/neighbour's first
# touch mapped to 90 deg (scratch bay8.py) and every sense assignment searched for an order (baysolve.py):
# 2-4 teeth admit none; 5 (36 deg) works fitting strings 1 -> 10, each lid turned as BAY_SENSE says.
# Axial play before the slant bears: ~0.36 (clearance / sin 26).
HOUSE_D = 24.8                                      # the bayonet's ring, r 12.4: 1.6 wall outside
                                                    # the lip, 0.5 to the neighbours' ears
BAY_N = 5
# the lid goes on turned BAY_SENSE * twist (right-handed about +X: +1 = clockwise seen from -X, the lid's
# side) and turns back to seat; fitted in string order 1 -> 10, the neighbours it would meet not yet on
BAY_SENSE = {0: 1, 1: -1, 2: -1, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1, 8: 1, 9: -1}
# THE LID STAYS Ø19.5 (the pocket's 1.6 wall; the teeth's necks are that wall carried on up): its
# ears clear the neighbours' lids through the twist by 0.57 at worst (string 2), where Ø21 already
# touches (scratch bay6.py). It meets the housing face to face on its ears; the ring is the teeth's.
LID_D = HOUSE_POCKET_D + 4 * D.BEAD                 # 19.5
# TURNING NEVER TOUCHES FIXED (user, 2026-11-14: "ideally the bearings handle all the contact"):
# every collar face stands SPIN_GAP off the plate, the lip and the lid, and every fixed thing
# SPIN_GAP outside the collars' swept circle -- the bearing's own axial play (~0.1) and a collar
# printed a little long both come out of it
SPIN_GAP = 0.8
# THE COLLARS ARE ONE PART (user, 2026-11-15: "both collars threaded and clamped with a screw";
# collar B was a jam nut in the plate's hole). The coupler's formed thread in the bore, split
# through on one side and pinched across the split by an M3 whose HEAD SITS INSIDE THE BODY,
# into a BRASS INSERT on the split's far side (user, 2026-11-16: no screws threaded into plastic,
# and two beads everywhere). Two 0.8 beads cannot be had at any size: its boss on the inner race
# is 0.9 at best (the race's land Ø10.4 round the thread's Ø8.6). It PRINTS ON THE 0.8 NOZZLE all
# the same (user, 2026-11-16: "spots between 1.6 and 0.8 thickness ... will likely print fine"),
# its walls 0.8 at least -- COLLAR_WALL round every hole sets the size: the clearance hole at the split, the head's pocket and the
# insert's keep 0.8 off the thread's crests and 0.8 inside the body, and the pockets leave through
# FLATS square to them (top and bottom), so no pocket runs out through the round at a slant and
# leaves a feathered edge -- Ø24.8 is the least that does (scratch: the clamp's 2-D layout).
COLLAR_WALL = 0.8                                   # the least wall (one 0.8 bead; the user's floor)
COLLAR_D, CLAMP_L = 24.8, 11.0                      # Ø, body length: the head's teardrop pocket
                                                    # (r 3, its peak r*sqrt2 along +X) two beads
                                                    # off both faces
COLLAR_SCREW = (6.78, 3.43)                         # the clamp M3's axis off the bore, its head's
                                                    # underside off the split's middle
COLLAR_INS_Z = 2.85                                 # the insert's top (its floor) under the split's
                                                    # middle; slid in from the bottom flat, it
                                                    # pulls up against that floor
# THE INSERT IS A NUT, NOT HEAT-SET (user, 2026-11-16: "a wider slot ... use them as a nut"): it slides
# into its pocket by hand and the clamp screw pulls it up against the pocket's floor, so it comes back
# out and goes in again as often as the collar does. Its pocket is a SNUG SLIDE sized as a round hole
# (the knurl's 4.7 + 0.8: the fit print's PETG-GF slide was +0.85 on 1/4", small holes shrink more),
# drawn as the sideways teardrop it is (cadkit holes fit=True: 0.4 smaller)
COLLAR_SPLIT = 1.0                                  # the split's width
COLLAR_M3_L = 10.0                                  # M3 x 10: 4.0 of the insert's 4.3 of thread,
                                                    # its tip inside the insert
LIP_T = 4.0                                         # 5 beads: the lip spans its three posts under
                                                    # the strings' pull
LID_T = LIP_T                                       # the same, so both collars' bosses match
RACE_OUT_D = 13.6                                   # lip and lid holes: on the outer race only
RACE_IN_D = 10.4                                    # collar bosses: on the inner race only
# THE BOSS (user, 2026-11-16: "very thin ... make it a smooth cylinder rather than threaded ... any
# room to increase its OD"). Only its TIP has to be on the inner race (Ø10.4 inside the 688's 10.6
# land, clear of the shields); the rest runs through the lip / lid hole (Ø13.6), so it is that hole
# less SPIN_GAP a side, the tip SPIN_GAP long (the shields sit back of the race face). Its bore is
# SMOOTH, clear of the screw's crests (prints ~8.2 on the Ø8 screw): the body's 11 of thread grip,
# the boss only carries the race. Walls: 1.6 (two beads) along the hole, 0.8 at the tip.
BOSS_D = RACE_OUT_D - 2 * SPIN_GAP                  # 12.0
BOSS_TIP = SPIN_GAP                                 # Ø RACE_IN_D, on the race
BOSS_BORE = 8.8                                     # drawn: the formed thread's crest groove + 0.2
# THE TIES (2-D packing of every string against its neighbours, 2026-11-15): the ties pass collar
# B, so they stand outside its swept circle, between the neighbours' collars. An M4 fits nowhere
# (best -1.8 mm, every pair of angles); an M3 with one bead round its shank fits at 23 / 300 deg,
# r 14.55: 1.05 to the nearest neighbour's collar, rod or ear (scratch ear_fast.py). 2026-11-16,
# the collars to Ø24.7: searched again with the rod's angle (scratch ear_pack2.py; the ties at
# least 90 apart so the lip is held on two sides; then inside the anchor tray's folds): 152 / 310 -- SPIN_GAP + 0.3 off its own
# collar B, 1.09+ clear of the neighbours, 1.6 + 0.35 of the plug between a tie's insert and the
# rod's seat.
# PER STRING (user, 2026-11-16: "the outer rim of drive trains would use slots on the outside
# perimeter"): one pattern for all ten left the inner strings boxed in, so each string has its own
# pair, the edge ones turned out to the free side. Searched together (scratch ear_per_string3.py,
# coordinate ascent + joint moves): every head SPIN_GAP outside every collar A, every spacer outside
# every collar B, the ears inside the anchor tray's folds, and the ears' rings (EAR_WALL) off every
# neighbour's ears, rods, housings and plugs, and inside the body's ribs behind the plate (the
# spacers: y -81.7..56.0) and its walls. The worst is strings 4, 7 and 8's plug: 1.07 between a
# tie's insert and the rod's seat (scratch ear_per_string5.py). (a1, a2, r)
TIES = {0: (152.0, 282.0, 16.15), 1: (152.0, 350.0, 16.45), 2: (32.0, 302.0, 16.35),
        3: (304.0, 150.0, 16.45), 4: (152.0, 282.0, 16.45), 5: (152.0, 302.0, 16.45),
        6: (304.0, 150.0, 16.45), 7: (304.0, 138.0, 16.45), 8: (143.0, 233.0, 16.45),
        9: (152.0, 242.0, 16.45)}
# STRING 8 RE-PACKED (2026-11-24, every guide rod the same length): rod 10 (string 7 hooks it) now runs
# back through the anchor to string 7's plug, 2.6 off string 8's old tie at 104 deg, and string 8's
# plug seats rod 11, whose seat broke into the old 194 deg tie's insert bore (5.0 apart, 5.1 of holes).
# 143 / 233 (scratch tie8.py, the same rings and margins): 2.2 to rod 10's boss, 1.0 between the
# 233 tie's insert bore and rod 11's seat (7.1 apart), 0.94 over the tray's
# bottom fold (a 1-bead ear there)
# the ears' walls round a tie's hole or insert: 1.2 (user, 2026-11-16: "spots between 1.6 and 0.8
# will likely print fine"), which is what lets the rings pass their neighbours
EAR_WALL = 1.2


def ear_ang(i: int) -> tuple:
    return TIES[i][:2]


def ear_r(i: int) -> float:
    return TIES[i][2]


def tie_offsets(i: int) -> list:
    """String i's two ties, (dy, dz) off its axis."""
    return [at_ang(a, ear_r(i)) for a in ear_ang(i)]
TIE_L = 40.0                                        # M3 x 40 (user, 2026-11-17: "just get 40mm
                                                    # screws"): 5 past the 35 into the plug, to its
                                                    # inserts PLUG_INS_FLOOR up (THE PLUG'S INSERTS)
# THE PLUG'S INSERTS ARE NUTS (user, 2026-11-17: "I don't trust those inserts to resist creep under
# the spring tension ... the plug could get its inserts ripped out"; "have them go long enough that
# they could go into inserts that rest on a surface of the plug and work like a nut"). They were
# heat-set flush in the plug's -X face, so the spring pulled the plug off them through the knurl's
# grip alone. Now each drops down a bore from the ear's +X face onto a FLOOR PLUG_INS_FLOOR thick
# over the plate: the spring pulls the plug +X, the floor bears on the insert, the tie on the lid.
# To pull out, an insert would now have to punch through the floor (~85 mm^2 in shear, ~1 MPa at
# the worst tie). The bore is the 4.8 drop-in (cadkit's HEAT_SET size: the narrow ears have no
# room for a nut's 5.5), its knurl only stopping it turning; the floor's hole is PLUG_FLOOR_HOLE,
# tighter than the clearance, for more bearing under the insert's end.
PLUG_INS_FLOOR = 7 * D.BEAD                         # 5.6
# (12-03: the floor's hole was PLUG_FLOOR_HOLE 3.4 round along the build -- the M3 had to THREAD
# through it; now cadkit's M3 clearance_cutter, 3.7 along the build)
BENCH_TIE_L = KEY_M3_L                              # M3 x 30: the wood bench's plug keeps its heat-set
                                                    # inserts flush in the -X face (user, 2026-11-17:
                                                    # "35 shouldn't be anywhere, I never bought that
                                                    # length. 30 we can use just in the bench"). Lid
                                                    # face to plug face is 30, so the bench lid SINKS
                                                    # the heads BENCH_HEAD_SINK (the pre-11-16 lid)
BENCH_HEAD_SINK = 2.0                               # 2.0 into the lid: 2.0 of the insert's thread
                                                    # (4 turns: ~35 N a tie from the spring), 2.0 of
                                                    # lid left under the head (user, 2026-11-18: the
                                                    # first 3.3 left 0.7, "just a few layers")
TIE_BOSS = M3H.CLR_PRINTED_D / 2 + EAR_WALL         # the lip's and lid's bosses round the ties
# THE TIES' SPACERS (user, 2026-11-16): past collar B the housing has no room for a two-bead
# wall round a tie (one bead left 1.05 to the next string's collar), so each tie runs through a
# ALUMINIUM ROUND SPACER, OD 4.5 / ID 3.2, 13 long (for M3; McMaster 94669A107, $0.65; 11 and 12
# are $1.77, 18-8 $1.80+), standing from the lip to the plate --
# the strings' pull goes lip -> spacers -> plate. Its stock length sets the room collar B
# turns in.
# CUT FROM TUBE (user, 2026-11-24, frugal: "the tie spacers sound pretty easy to do ourselves since
# aluminum is easy to cut"): K&S 8104, 3/16 in OD x 0.014 wall aluminium, 12 in for $1.39 -- cut to 13
# (a 12 in tube makes 20 with the kerfs). Its 4.05 bore is loose on the M3 (it only carries the lip's
# compression to the plate); its 4.76 face still lands round the plate's 3.5 tie hole.
TIE_SPACER = (4.7625, 4.0513, 13.0)                 # OD, ID, length
PLATE_HOLE_D = 10.0                                 # the plate's hole: the screw only
NEMA17_HOLES = 31.0                                 # the faceplate's M3 square
SLOT_STATIONS = (0,)                                # the +X-most motors: oversized (slotted) holes


def x_brg():
    """The bearing, x from..to."""
    x1 = ANCHOR[0] - TIE_SPACER[2] - LIP_T
    return x1 - D.BRG688_W, x1


def x_lip():
    b1 = x_brg()[1]
    return b1, b1 + LIP_T


def x_lid():
    b0 = x_brg()[0]
    return b0 - LID_T, b0


# THE BEARING IS SPLIT 50/50 BETWEEN HOUSING AND LID (user, 2026-11-18: the 4 mm lid "deforms instead
# of staying sturdy"). Each holds half the 688's width in its own pocket, so the lid is as thick as
# the housing through its ears (4 + 2.3 = 6.3: ~4x stiffer in bending than the bare 4, ~2.6x less
# stress) for the same overall length. THE HALVES MEET FACE TO FACE (user, 2026-11-18: with a gap, the
# two ties -- not opposite each other -- closed it on one side and opened it on the other): the faces
# stop the lid rocking, and the pockets together are RACE_CRUSH short of the bearing, so the floors
# pinch the outer race as the faces close.
SPLIT_GAP = 0.0
RACE_CRUSH = 0.1
# THE POCKETS' FLOORS PRINTED PROUD (user, 2026-11-18: the pair stood 0.8 apart on the bearing, not
# 0.4) while each floor was a ceiling over a mouth on the bed. With the bayonet both halves print
# their mating face UP (HOUSE_UP, LID_UP), so both floors are floors again: no sag to draw back.
POCKET_FLOOR_SAG = 0.0


def bayonet():
    """The housing/lid bayonet (cadkit joinery.bayonet): r_in the bearing's bore, r_out the ring."""
    from cadkit.joinery import bayonet as _bay, PrintSpec
    gf = PrintSpec(0.8, "PETG-GF", "up")
    # r_in a hair inside the bore: the pocket's cut then trims the teeth to it (drawn ON it, the
    # revolved face and the cylinder left a sliver solid)
    return _bay(HOUSE_POCKET_D / 2 - 0.05, HOUSE_D / 2, gf, gf, n=BAY_N)


def _bay_world(w: cq.Workplane, i: int) -> cq.Workplane:
    """cadkit's bayonet frame (axis +Z, the lid below z = 0) onto string i: +Z -> +X at x_split."""
    return w.rotate((0, 0, 0), (0, 1, 0), 90.0).translate((x_split()[0], y_of(i), za(i)))


def x_split():
    """(lid's +X face, housing's -X face): SPLIT_GAP apart (0: touching) about the bearing's middle."""
    b0, b1 = x_brg()
    m = (b0 + b1) / 2
    return m - SPLIT_GAP / 2, m + SPLIT_GAP / 2


def x_house():
    """The housing, x from..to: its -X face (half way along the bearing) to the lip's +X face
    (the spacers stand from there to the plate)."""
    return x_split()[1], x_lip()[1]


def x_collar_b():
    """Collar B: (body from, body to), and its boss's end (the bearing's +X face). SPIN_GAP off
    the lip (so its boss is collar A's: one part); the spacers' spare length is off the plate."""
    c0 = x_lip()[1] + SPIN_GAP
    return (c0, c0 + CLAMP_L), x_brg()[1]


def x_collar_a():
    """Collar A: (body from, body to), and its boss's end (the bearing's -X face)."""
    body1 = x_lid()[0] - SPIN_GAP
    return (body1 - CLAMP_L, body1), x_brg()[0]


PLATE_T = 4.0
# THE MOTOR SCREWS' BOSSES (user, 2026-11-18): the motor's M3 holes are shallow, so a screw through
# the bare 4 plate bottoms out before it clamps. Each screw point stands MPLATE_BOSS proud of the
# plate's +X face (the head's side), the screw then reaching MOTOR_ENGAGE into the motor. M3 x 10
# (user, 2026-11-25: fewer screw SKUs -- the collars' COLLAR_M3_L), so the boss is 2, not the 4 the
# M3 x 12 needed.
MOTOR_M3_L = 10.0
MOTOR_ENGAGE = 4.0
MPLATE_BOSS = MOTOR_M3_L - PLATE_T - MOTOR_ENGAGE    # 2.0
MPLATE_BOSS_D = 5.5 + 4 * 0.8                       # the head's Ø5.5 and two beads round it
STATION_GAP = 1.3
STATION_P = M_BACK + CPL_X[1] + STATION_GAP         # 77.0: no bearing block any more
# THE NEAREST STATION'S COUPLER IS ITS COLLAR A (user, 2026-11-15): the coupler already grips the
# screw as collar A does (the formed thread, pinched by its C clamp) and takes a boss on a 688's
# inner race (motor_coupler.coupler's boss_l, as the plank bench's X rig). On station 0 its +X face
# stands where collar A's would, its boss through the lid onto the race; so its X is set by the
# bearing, not the motor -- the shaft sits CPL_SLACK short of the D's stop and the screw's end
# CPL_SLACK further in, so the motor plate's place along X is free that much either way. With
# the motor pulled, the coupler stays pinched on the screw: still locked in X.
CPL_SLACK = 1.0
X_REF0 = x_collar_a()[0][1] - CPL_X[1] - CPL_SLACK  # station 0's pulley plane


def coupler_is_collar(i: int) -> bool:
    return STATION[i] == 0

# station of each string (nearest 0): rows 0 and 2 share; 57 apart on a row share. The ORDER is
# the one (of the 24) where every motor's coil plug finds a side no passing screw, station-mate,
# rail or deck takes (searched; the middle row's lone string 5 has to be the farthest).
STATION = {1: 0, 7: 0, 0: 1, 6: 1, 2: 1, 8: 1, 3: 2, 9: 2, 5: 2, 4: 3}


def x_ref(i: int) -> float:
    return X_REF0 - STATION[i] * STATION_P


# ── the rails ───────────────────────────────────────────────────────────────────────────────
Y_LO, Y_HI = -116.35, 54.75                         # today's rails' inner faces
KEYHEAD_X = D.KEYHEAD_INBOARD_X                     # -607.8
DECK_UNDER = -3.2
WALL_CLR = 0.4


THETA = 0.0                                         # no yaw: everything on its string's axis


def yaw(wp: cq.Workplane, i: int) -> cq.Workplane:
    """Swing a string's drive part by THETA about its exit point (0: as drawn)."""
    if THETA == 0.0:
        return wp
    return wp.rotate((X_BEND, y_of(i), 0), (X_BEND, y_of(i), 1), math.degrees(THETA))


def yaw_pt(p, i: int):
    x, y, z = p
    dx, dy = x - X_BEND, y - y_of(i)
    c, s = math.cos(THETA), math.sin(THETA)
    return (X_BEND + dx * c - dy * s, y_of(i) + dx * s + dy * c, z)


# ── plug directions: searched so no passing screw, no station-mate, no deck or floor meets it ─
DIRS = {0: (0.0, 1.0), 270: (1.0, 0.0), 90: (-1.0, 0.0), 180: (0.0, -1.0)}   # phi -> (dy, dz)


def _plug_box(i: int, phi: int):
    dy, dz = DIRS[phi]
    a, b, hw = PLUG[0], PLUG[1], PLUG[2]
    y, z = y_of(i), za(i)
    if dy:
        ys = sorted((y + dy * a, y + dy * b))
        return (ys[0], ys[1], z - hw, z + hw)
    zs = sorted((z + dz * a, z + dz * b))
    return (y - hw, y + hw, zs[0], zs[1])


def _hits(b, c):
    return b[0] < c[1] and c[0] < b[1] and b[2] < c[3] and c[2] < b[3]


def _motor_box(j: int):
    """String j's motor, as a (y0, y1, z0, z1) box in the YZ plane."""
    return (y_of(j) - M_HALF, y_of(j) + M_HALF, za(j) - M_HALF, za(j) + M_HALF)


def _plug_dirs() -> dict:
    floor = min(za(i) for i in range(N)) - M_HALF
    out = {}
    for i in sorted(range(N), key=lambda k: STATION[k]):
        # a +Y plug past today's rail would widen it further: try it last there
        order = (90, 0, 180, 270) if y_of(i) + PLUG[1] > Y_HI else (90, 270, 0, 180)
        for phi in order:
            b = _plug_box(i, phi)
            if b[3] > DECK_UNDER - 0.5 or b[2] < floor:
                continue
            if b[0] < Y_LO + WALL_CLR:               # the -Y rail stays; the +Y one moves out
                continue
            bad = False
            for j in range(N):
                if j == i:
                    continue
                if STATION[j] > STATION[i]:           # j's screw passes i's motor
                    r = D.SCREW_OD / 2 + 0.3
                    if _hits(b, (y_of(j) - r, y_of(j) + r, za(j) - r, za(j) + r)):
                        bad = True
                elif STATION[j] == STATION[i]:
                    if _hits(b, _motor_box(j)) or (j in out and _hits(b, _plug_box(j, out[j]))):
                        bad = True
            if not bad:
                out[i] = phi
                break
        else:
            raise ValueError(f"no plug direction for string {i + 1}")
    return out


PLUG_DIR = _plug_dirs()


def _rail_hi() -> float:
    """Where the +Y rail's inner face has to be: past every motor and plug, and never in."""
    far = max(max(y_of(i) + M_HALF, _plug_box(i, PLUG_DIR[i])[1]) for i in range(N))
    return max(Y_HI, far + WALL_CLR)


RAIL_HI = _rail_hi()


# ── report ──────────────────────────────────────────────────────────────────────────────────
def report() -> str:
    out = ["rows z (axis): " + "  ".join(f"{k}: {z_level(k):.1f}" for k in range(LEVELS)) +
           f"   DZ {DZ}",
           f"+Y rail inner face {RAIL_HI:.2f} (today {Y_HI}): {RAIL_HI - Y_HI:+.2f} wider, all on axis",
           "stations x (pulley plane): " + "  ".join(f"{X_REF0 - s * STATION_P:.1f}"
                                                      for s in range(4)) + f"  pitch {STATION_P}",
           "string row station  motor (x, y, z)            plug  screw length  spring at slack/full"
           "   N at slack/open/full"]
    for i in range(N):
        m = yaw_pt((x_ref(i), y_of(i), za(i)), i)
        sl = screw_tip(i) - screw_x0(i)
        s0 = spring_span(0, i)[1] - spring_span(0, i)[0]
        s1 = spring_span(1, i)[1] - spring_span(1, i)[0]
        dirn = {0: "+Z", 90: "-Y", 180: "-Z", 270: "+Y"}[PLUG_DIR[i]]
        out.append(f"  {i + 1:2d}   {level(i)}     {STATION[i]}     ({m[0]:7.1f}, {m[1]:6.1f}, {m[2]:6.1f})"
                   f"   {dirn}   {sl:6.1f}        {s0:5.1f} / {s1:5.1f}"
                   f"   {spring_force(0, i):4.1f} / {spring_force(T_OPEN, i):4.1f} / {spring_force(1, i):4.1f}")
    low = min(za(i) for i in range(N)) - M_HALF
    far = min(x_ref(i) for i in range(N)) - M_BACK
    out.append(f"deepest: the lowest motor's bottom z {low:.1f}  (today's bottom -81.8)")
    out.append(f"farthest motor back x {far:.1f}  (keyhead {KEYHEAD_X})")
    return "\n".join(out)


# ── geometry ────────────────────────────────────────────────────────────────────────────────
def _seg(a, b, d):
    va, vb = cq.Vector(*a), cq.Vector(*b)
    v = vb - va
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(d / 2, v.Length, va, v.normalized()))


def _tube_x(od, idd, x0, x1, y, z):
    return cyl_x(od, x1 - x0, x0, y=y, z=z).cut(cyl_x(idd, x1 - x0 + 2, x0 - 1, y=y, z=z))


YOKE_UP = (-1.0, 0.0, 0.0)                          # prints +X -> -X: the plate's face on the bed;
                                                    # the register only widens going up (the ears'
                                                    # feet it was turned for went 2026-11-23). Was
                                                    # -X -> +X (user, 2026-11-14).
BENCH_YOKE_UP = (1.0, 0.0, 0.0)                     # the bench's (no feet): -X -> +X, as before, so
                                                    # its inserts' notches open on top


def _hold_ear(i: int, a: float, x0: float, x1: float, r: float) -> cq.Workplane:
    """The wood bench's hold ear, x0..x1: round HOLD_EAR_R about the screw at (r, a), joined to
    the body."""
    y, z = y_of(i), za(i)
    dy, dz = at_ang(a, r)
    ear = cyl_x(2 * HOLD_EAR_R, x1 - x0, x0, y=y + dy, z=z + dz)
    return ear.union(_radial_box_at(i, x0, x1, D.NUT_FLANGE_L / 2 - 2.0, r, 2 * HOLD_EAR_R, a))


# THE KEYHOLE'S PROPORTIONS, (plate thickness, entry Ø, entry's drop off the axis, the yoke's pocket
# along X): the steel v4 stack's (default), or a PRINTED plate's own (wood_bench.WB_KEY: printed
# plastic cannot hold v4's +-0.1 sheet pocket, user 2026-11-24). The yoke takes the same tuple, so
# its pocket matches the plate's entry and the stack's length (yoke + plate) never changes.
KEY_V4 = (YK_ROOF, KEY_D, KEY_DROP, D.STRING_NUT_D + 0.6)


def _yoke(i: int, t: float, bench: bool = False, key: tuple = KEY_V4) -> cq.Workplane:
    """Printed YOKE_UP. The lip register steps in to the bore on a 45 deg cone, not a flat ring.
    `key`: the plate it is under (KEY_V4)."""
    YK_ROOF, KEY_D, KEY_DROP, pk = key
    KEY_Z = KEY_SIGN * KEY_DROP
    y, z = y_of(i), za(i)
    ft, yt = x_ft(t), x_yt(t)
    out = cyl_x(YK_D, YK_H - YK_ROOF, ft, y=y, z=z)                                 # the spacer
    for a in (BENCH_HOLD_ANG if bench else ()):                                       # the bench's ears
        out = out.union(_hold_ear(i, a, ft, ft + BENCH_YOKE_L, BENCH_HOLD_R))
    for a in (() if bench else STACK_ANG):                                            # the screws' bosses
        dy, dz = at_ang(a, STACK_R)
        out = out.union(cyl_x(STACK_YOKE_BOSS_D, YK_H - YK_ROOF, ft, y=y + dy, z=z + dz))
    out = out.cut(cyl_x(D.SCREW_OD + 0.8, yt - YK_ROOF - ft + 1, ft - 1, y=y, z=z))   # tip + ball
    out = out.cut(cyl_x(NUT_LIP_REG_D, D.NUT_LIP_L + 1.3, ft - 1, y=y, z=z))          # lip register
    rl, rb = NUT_LIP_REG_D / 2, (D.SCREW_OD + 0.8) / 2                                # ... its roof
    xl = ft + D.NUT_LIP_L + 0.3
    out = out.cut(_cone_x(rl, rb - 0.01, xl - 0.01, xl + rl - rb, y, z))
    ry, rz = rod_yz(i)
    out = out.cut(cyl_x(GUIDE_D + 2.0, YK_H + 2, ft - 1, y=ry, z=rz))                 # rod: clear
    if bench:
        for a in HOLE_ANG["m3"]:                                                      # the M3 x 30s
            dy, dz = at_ang(a)
            out = out.cut(cyl_x(M3H.CLR_PRINTED_D, YK_H + 2, ft - 1, y=y + dy, z=z + dz))
        for a in BENCH_HOLD_ANG:      # the ear screws: their way, the insert's slot from outside
            dy, dz = at_ang(a, BENCH_HOLD_R)
            xs0 = ft + BENCH_FLOOR
            xs1 = xs0 + BENCH_SEAT_L
            out = out.cut(cyl_x(M3H.CLR_PRINTED_D, BENCH_FLOOR + 2.0, ft - 1.0, y=y + dy, z=z + dz))
            out = out.cut(cyl_x(HOLD_WSH_POCKET, BENCH_SEAT_L + 1.0, xs0, y=y + dy, z=z + dz))
            out = out.cut(_radial_box_at(i, xs0, xs1 + 1.0, BENCH_HOLD_R, BENCH_HOLD_R + HOLD_EAR_R + 2.0,
                                         2 * HOLD_EAR_R + 1.0, a))
    else:
        for a in STACK_ANG:                                                           # the stack's
            dy, dz = at_ang(a, STACK_R)
            out = out.cut(cyl_x(M3H.CLR_PRINTED_D, YK_H + 2, ft - 1, y=y + dy, z=z + dz))
    # behind the plate, a pocket the ball slides up in (its 3 along the axis, Ø4 across)
    rx0 = yt - YK_ROOF                            # pk: v4, a ball in any roll is its Ø along X
    # ...its bottom ROUND, the plate's ball hole (user, 2026-11-12: a square pocket left two
    # ledges of steel under the hole a ball could catch on when the string is pulled down)
    out = out.cut(box_at(pk, KEY_D, KEY_DROP, x=rx0 - pk / 2, y=y, z=z + KEY_Z / 2))
    out = out.cut(cyl_x(KEY_D, pk, rx0 - pk, y=y, z=z + KEY_Z))
    if not bench:
        # ...ITS END A 45 DEG ROOF (user, 2026-11-17: printed +X -> -X, "we end up with another
        # unprintable overhang where the string nut goes"): the pocket's section carried on -X and
        # up together until it is inside the screw's bore, so its end is a slope, not a ceiling
        rise = KEY_DROP + KEY_D / 2
        sec = (cq.Workplane("YZ").workplane(offset=rx0 - pk)
               .center(y, z + KEY_Z / 2).rect(KEY_D, KEY_DROP).extrude(0.01)
               .union(cq.Workplane("YZ").workplane(offset=rx0 - pk).center(y, z + KEY_Z)
                      .circle(KEY_D / 2).extrude(0.01)))
        face = sec.faces("<X").val()                 # carried toward the axis (-KEY_SIGN in z)
        out = out.cut(cq.Workplane(obj=cq.Solid.extrudeLinear(face,
                                                             cq.Vector(-rise, 0.0, -KEY_SIGN * rise))))
    return out


def keyhole_plate(m3_d: float = 3.4, bench: bool = False, seat: bool = False,
                  layer: str = None, slit_w: float = None, key: tuple = KEY_V4) -> cq.Workplane:
    """The keyhole plate in its own frame (+X face at x = 0, axis on y = z = 0), as cut from the
    YK_ROOF (3 + 4 mm sheets): a Ø YK_D disc, the ball's hole KEY_DROP over (KEY_SIGN)
    the axis, the slit up to a round end on the axis, and the stack screws' clearance holes at
    STACK_ANG / STACK_R (Ø3.4 laser cut: the heads sit on its +X face). A PRINTED stand-in passes the printed
    clearance as m3_d; bench=True: the wood bench's, no ears, its M3 x 30s at HOLE_ANG["m3"].
    `key`: its proportions (KEY_V4); seat=True cuts the ball's seat over the KEY_LOAD_T load layer."""
    YK_ROOF, KEY_D, KEY_DROP, _ = key
    KEY_Z = KEY_SIGN * KEY_DROP
    w = cyl_x(YK_D, YK_ROOF, -YK_ROOF, y=0, z=0)
    for a in (() if bench else STACK_ANG):                       # the screws' lobes
        dy, dz = at_ang(a, STACK_R)
        w = w.union(cyl_x(2 * STACK_LOBE_R, YK_ROOF, -YK_ROOF, y=dy, z=dz))
    sw = slit_w or SLIT_W                                        # a printed stand-in passes its own
    w = w.cut(cyl_x(KEY_D, YK_ROOF + 2, -YK_ROOF - 1, y=0, z=KEY_Z))
    w = w.cut(box_at(YK_ROOF + 2, sw, KEY_DROP, x=-YK_ROOF / 2, y=0, z=KEY_Z / 2))
    w = w.cut(cyl_x(sw, YK_ROOF + 2, -YK_ROOF - 1, y=0, z=0))
    if seat:                                                     # THE BALL'S SEAT (printed)
        w = w.cut(cyl_x(KEY_SEAT[0], YK_ROOF - KEY_LOAD_T + 1, -YK_ROOF - 1, y=0, z=0))
        assert KEY_DROP >= (KEY_D + KEY_SEAT[0]) / 2, "the entry runs into the seat: no ledge holds the ball"
    for dy, dz in ((at_ang(a) for a in HOLE_ANG["m3"]) if bench
                   else (at_ang(a, STACK_R) for a in STACK_ANG)):
        w = w.cut(cyl_x(m3_d, YK_ROOF + 2, -YK_ROOF - 1, y=dy, z=dz))
    return w


def _key_v4_cuts(pocket: bool, x0: float, x1: float) -> cq.Workplane:
    """Keyhole v4's through-cuts for one sheet x0..x1: the slit (the load sheet's round-bottomed at
    KEY_SLIT_Z0, the pocket sheets' flat at KEY_ARM_LO), the pocket rectangle (pocket sheets), the entry."""
    L, r = x1 - x0, SLIT_W / 2
    xm = (x0 + x1) / 2
    if pocket:
        c = (box_at(L + 2, SLIT_W, KEY_Z - KEY_ARM_LO, x=xm, y=0, z=(KEY_Z + KEY_ARM_LO) / 2)
             .union(box_at(L + 2, KEY_POCKET_Y, KEY_POCKET_Z, x=xm, y=0, z=0)))
    else:
        c = (cyl_x(SLIT_W, L + 2, x0 - 1, y=0, z=KEY_SLIT_Z0 + r)
             .union(box_at(L + 2, SLIT_W, KEY_Z - (KEY_SLIT_Z0 + r), x=xm, y=0,
                           z=(KEY_Z + KEY_SLIT_Z0 + r) / 2)))
    return c.union(cyl_x(KEY_D, L + 2, x0 - 1, y=0, z=KEY_Z))


def key_sheet(k: int) -> cq.Workplane:
    """Keyhole v4's laser sheets in the plate's frame: k 0 the 3 mm LOAD sheet (x -3..0, the heads on
    it), k 1 the 3 mm POCKET sheet under it (x -6..-3)."""
    x0, x1 = ((-KEY_LOAD_T, 0.0), (-KEY_LOAD_T - KEY_POCKET_SHEET, -KEY_LOAD_T))[k]
    w = cyl_x(YK_D, x1 - x0, x0, y=0, z=0)
    for a in STACK_ANG:                                          # the screws' lobes, then their holes
        dy, dz = at_ang(a, STACK_R)
        w = w.union(cyl_x(2 * STACK_LOBE_R, x1 - x0, x0, y=dy, z=dz))
    for a in STACK_ANG:
        dy, dz = at_ang(a, STACK_R)
        w = w.cut(cyl_x(3.4, x1 - x0 + 2, x0 - 1, y=dy, z=dz))
    return w.cut(_key_v4_cuts(k > 0, x0, x1))


def key_seat_plate(m3_d: float = 3.4) -> cq.Workplane:
    """The 3 mm POCKET sheet (keyhole v4)."""
    return key_sheet(1)


# SHARED GUIDE RODS (user, 2026-11-22: "instead of gripping one guide rod completely we had each
# collar grip two slightly less than halfway around. This way two collars could share a single rod and
# slide past each other without contact"; src/test/shared_rod_study.py). Rod k is shared by collar k
# (its OWN JAW: today's tab and slot, cut back to its side of the SPLIT LINE -- through the rod,
# tangent to its own collar) and collar k - SHARE_NB, the same-row +Y neighbour (its HOOK: a half
# ring round the rod's far side, SHARE_GAP short of the line). Strings 8-10 have no -Y neighbour, so
# three NEW RODS (k = N .. N + 2) stand where strings "11-13"'s would. Each collar then bears both
# ways along the split line at TWO rods ~23 apart: the turn AND the swing about the rod are locked.
SHARE_NB = 3                                        # the same-row neighbour, 3 strings over
# each jaw this far short of the split line (user, 2026-11-22: moving parts off their perfect path need
# clearance or they jam): 1.2 between neighbours; the own collar's GUIDE_FLOAT (0.4 along the split's
# normal), the hook's bore play and turn (~0.13) and print error (~0.2) still leave ~0.45
SHARE_GAP = 0.6
N_RODS = N + SHARE_NB                               # 10 own + 3 new


def rod_owner_axis(k: int):
    """(y, z) of the collar axis that OWNS rod k (a new rod: its virtual string's)."""
    if k < N:
        return y_of(k), za(k)
    i = k - SHARE_NB
    return y_of(i) - SHARE_NB * D.STRING_PITCH, za(i)


def rod_yz(i: int):
    if i >= N:
        oy, oz = rod_owner_axis(i)
        dy, dz = at_ang(GUIDE_ANG, GUIDE_R)
        return oy + dy, oz + dz
    dy, dz = at_ang(guide_ang(i), GUIDE_R)
    return y_of(i) + dy, za(i) + dz


def rods_seated(i: int) -> list:
    """The rods string i's endplate seats take: its own, and the new rod its collar hooks."""
    return [i] + ([i + SHARE_NB] if i + SHARE_NB >= N else [])


def rod_off(i: int, k: int):
    """(angle deg, radius) of rod k off string i's axis (at_ang's convention)."""
    ry, rz = rod_yz(k)
    dy, dz = ry - y_of(i), rz - za(i)
    return math.degrees(math.atan2(dz, dy)), math.hypot(dy, dz)


def rod_hooker_axis(k: int):
    """(y, z) of the collar axis that HOOKS rod k: its owner's +Y same-row neighbour (strings 1-3's
    rods: a virtual one, so every collar is cut the same)."""
    oy, oz = rod_owner_axis(k)
    return oy + SHARE_NB * D.STRING_PITCH, oz


def _split_normal(k: int) -> float:
    """Rod k's split, EVEN (user, 2026-11-23: "split it more evenly"): the line through the rod bisects
    the directions to its two collars, so each takes the half facing it -- two like C jaws, each ~32 deg
    off its own radius. Returns the angle (deg, +Y toward +Z) of the OWNER's half's centre: the s axis.
    (Was square to the owner's radius: the own jaw a radial half, the hook round the far side; the same
    weakest lock, 15.6, but one way rode on the own jaw's trimmed edges alone, the hook giving 7.4.)"""
    ry, rz = rod_yz(k)
    ao = math.degrees(math.atan2(rod_owner_axis(k)[1] - rz, rod_owner_axis(k)[0] - ry))
    ah = math.degrees(math.atan2(rod_hooker_axis(k)[1] - rz, rod_hooker_axis(k)[0] - ry))
    b = ao + ((ah - ao + 540.0) % 360.0 - 180.0) / 2           # the bisector of the two directions
    c1, c2 = b + 90.0, b - 90.0
    near = lambda a: abs((a - ao + 540.0) % 360.0 - 180.0)
    return c1 if near(c1) < near(c2) else c2


def stack_float(i: int) -> tuple:
    """(inward, outward): how far string i's stack can float along its own rod's radius (guide_ang).
    The own jaw's slot allows GUIDE_FLOAT each way; the HOOK on rod i + SHARE_NB bears once the collar
    moves +s on that rod's split (_split_normal: its material is the rod's -s side), after the bore's
    play. So one way is cut to the hook's play over its share of the motion (2026-11-23: the +X
    endplate's head holes were sized for the old single-rod float, +-GUIDE_FLOAT)."""
    uy, uz = at_ang(guide_ang(i), 1.0)
    sy, sz = at_ang(_split_normal(i + SHARE_NB), 1.0)
    play = (GUIDE_SLOT - GUIDE_D) / 2
    c = uy * sy + uz * sz                                   # outward motion's share along +s
    fout = GUIDE_FLOAT if c <= 1e-9 else min(GUIDE_FLOAT, play / c)
    fin = GUIDE_FLOAT if -c <= 1e-9 else min(GUIDE_FLOAT, play / -c)
    return fin, fout


def _split_side(k: int, x0: float, x1: float, own: bool, reach: float, edge: float = None) -> cq.Workplane:
    """Rod k's split line (_split_normal): the own side (s >= GAP) or the hook side (s <= -GAP), a box
    `reach` each way."""
    ry, rz = rod_yz(k)
    ang = _split_normal(k)
    g = SHARE_GAP if edge is None else edge
    s0, s1 = (g, reach) if own else (-reach, -g)
    b = cq.Workplane("XY").box(x1 - x0, s1 - s0, 2 * reach).translate(((x0 + x1) / 2, (s0 + s1) / 2, 0))
    return b.rotate((0, 0, 0), (1, 0, 0), ang).translate((0, ry, rz))


def _hook_solid(i: int, t: float) -> cq.Workplane:
    """Collar i's HOOK on rod i + SHARE_NB, solid (its bore cut with the collar's holes)."""
    k = i + SHARE_NB
    pb = x_collar(t)[0]
    x0, x1 = pb - TAB_L, pb
    ry, rz = rod_yz(k)
    oy, oz = y_of(i), za(i)
    L = math.hypot(oy - ry, oz - rz)
    ang = math.degrees(math.atan2(oz - rz, oy - ry))
    r_o = GUIDE_SLOT / 2 + GUIDE_WALL
    ring = cyl_x(2 * r_o, x1 - x0, x0, y=ry, z=rz)
    reach = L - (STOP_D / 2 - 1.0)                              # into the collar's body
    arm = (cq.Workplane("XY").box(x1 - x0, reach, 2 * r_o).translate(((x0 + x1) / 2, reach / 2, 0))
           .rotate((0, 0, 0), (1, 0, 0), ang).translate((0, ry, rz)))
    return ring.union(arm).intersect(_split_side(k, x0 - 1, x1 + 1, False, L + 5))


def _share_cuts(i: int, t: float, w: cq.Workplane) -> cq.Workplane:
    """The hook's bore, and the own tab cut back to s >= +SHARE_GAP. EVERY collar the same (user,
    2026-11-22: "simplify installation and get consistent behavior across all 10 strings"), strings 1-3
    too, though no hook shares their rods."""
    pb = x_collar(t)[0]
    x0, x1 = pb - TAB_L, pb
    ry, rz = rod_yz(i + SHARE_NB)
    w = w.cut(cyl_x(GUIDE_SLOT, x1 - x0 + 2, x0 - 1, y=ry, z=rz))
    ry, rz = rod_yz(i)
    near = cyl_x(2 * (GUIDE_SLOT / 2 + GUIDE_WALL + 3.0), x1 - x0 + 2, x0 - 1, y=ry, z=rz)
    w = w.cut(_split_side(i, x0 - 1, x1 + 1, False, 12.0, edge=-SHARE_GAP).intersect(near))
    return w


def _radial_box(i: int, x0: float, x1: float, r0: float, r1: float, w: float) -> cq.Workplane:
    """A box x0..x1, from radius r0 to r1 off string i's axis toward its guide rod, w wide."""
    return _radial_box_at(i, x0, x1, r0, r1, w, guide_ang(i))


def _radial_box_at(i: int, x0: float, x1: float, r0: float, r1: float, w: float,
                   a: float) -> cq.Workplane:
    """A box x0..x1, from radius r0 to r1 off string i's axis toward angle a, w wide."""
    b = box_at(x1 - x0, w, r1 - r0, x=(x0 + x1) / 2, y=0, z=(r0 + r1) / 2)        # along +Z ...
    return b.rotate((0, 0, 0), (1, 0, 0), a - 90).translate((0, y_of(i), za(i)))


COLLAR_UP = (-1.0, 0.0, 0.0)                        # prints +X -> -X: its +X face (on the nut's
                                                    # flange) on the bed, its post last
# THE BORE ROUND THE NUT'S BOSS: 10.7 (user, 2026-11-17, bench: the first collar's 10.6 "actually
# fits pretty well"; it only needed a chamfer -- the ELEPHANT'S FOOT at its mouth on the bed kept the
# boss out; the 11.4 that followed printed ~1 mm over the Ø10.1 boss). A CLEARANCE (the two M3s locate
# the collar), its mouth CHAMFERED (COLLAR_MOUTH_CH). Each insert's pocket opens into it through its
# slot (COLLAR_SLIT_W), which takes away the sliver the two would leave. THAT IS SOUND because the
# string's load is not in the plastic: the plate's screws pull each insert +X onto the nut's flange,
# brass on steel (the insert's mouth is flush with the face). The plastic holds only the spring's
# pull (SPRING_F, 53-74 N: ~37 N an insert) and keeps the inserts from turning.
COLLAR_NUT_D = D.NUT_BOSS_D + 0.5                   # 10.7: the 10.6 that fits, a touch looser (user)
COLLAR_MOUTH_CH = 0.5
assert COLLAR_NUT_D / 2 >= D.NUT_BOSS_D / 2 + 0.2, "the collar's bore round the nut's boss"
# ...AND NO KNIFE EDGES THERE (print_check 2026-11-17: the bore all but tangent to each pocket left
# two 23 deg wedges a pocket, 4.6 long): a SLOT from the bore into each pocket, COLLAR_SLIT_W wide,
# so the walls either side end blunt, a bead thick at least. Narrower than the insert (4.7), which
# it still holds: the knurl keeps ~3/4 of its round.
COLLAR_SLIT_W = 3.4
_s = COLLAR_SLIT_W / 2
assert (NUT_PCD / 2 - math.sqrt((INS_HEAT_D / 2) ** 2 - _s ** 2)
        - math.sqrt((COLLAR_NUT_D / 2) ** 2 - _s ** 2)) >= D.BEAD - 1e-9, "the slot's edges: a bead"
assert COLLAR_SLIT_W < COL_INS[0] - 1.0, "the slot lets the insert out"
# THE STACK WITHOUT EARS (user, 2026-11-23: the ears cost collar-to-collar room -- 0.215 between
# strings 1 and 2; src/test/stack_retainer_study.py, "channel"): ONE-PIECE COLLAR, two M3 x 35
# (STACK_M3_L) through the NUT FLANGE'S OWN HOLES. The nut is clocked NUT_CLOCK so two of its four
# holes stand at STACK_ANG (+-Y, across the slit, clear of the ball's way in): the head on the
# keyhole plate's +X face, the shank -X through the plates, the yoke, the flange and the collar's
# LIP into a FITTED INSERT USED AS A NUT (cadkit NUT mode, never melted), its whole face on the lip.
# The insert goes in by hand down an ACCESS CHANNEL (its Ø the NUT pocket's, 5.5) from the collar's
# -X end, through the spring's grip and the stop flange, to its pocket in the solid band:
#   * the channels split the inner POST in two halves -- a radial WEDGE from the axis, tangent to
#     each channel (no knife edges), and a 45 deg CHAMFER down each edge in the grip, so the groove's
#     tooth ramps out of the split (print_check, 2026-11-23: a square cut left stubs of crest);
#   * the SLEEVE is not slotted: a BUMP of CH_SKIN over each channel (to the +X face, the bed, so
#     it hangs over nothing);
#   * the LIP (CH_LIP, 1.9) under each insert stays whole, 0.8 from the screw's hole to the nut's
#     bore (user, 2026-11-23: "we can keep that 0.8 wall").
# The channels take 77 of 360 deg of the grip (21 %) off post and sleeve; 4 turns are left ~0.5 MPa.
# LOADS: the string pulls the plate +X and the spring the collar -X (~100 N a screw worst case);
# they stretch the screws and press the insert onto the lip, ~15 MPa at its face but a thin layer
# confined on the steel nut's flange 1.9 away (~2 MPa there): its creep is bounded at tens of um.
# The flange's holes keep the nut from turning: no pin. The yoke and the plates carry only the
# screws' holes at STACK_R (no ears, no feet).
NUT_CLOCK = 45.0                                    # the nut's holes at 0/90/180/270 (from 45/135/...)
STACK_ANG = (0.0, 180.0)                            # the two used
STACK_R = NUT_PCD / 2                               # 8.0: the flange's own holes
STACK_M3_L = 35.0 + YOKE_GROW                       # M3 x 50 since the yoke grew 15 (user, 2026-12-08).
                                                    # (x 35 on the old yoke; 40 there reached 5 into the grip
                                                    # and hit the spring's coil)
CH_SKIN = D.MIN_WALL_2P                             # the sleeve's bump outside each channel
CH_DIR = (1.0, 0.0, 0.0)                            # the insert slides +X, onto the lip
CH_D = INS.insert_pocket_d(NUT, CH_DIR, COLLAR_UP)  # 5.5: the channel = the NUT pocket
CH_LIP = COLLAR_L - (INS.insert_l + NUT_END_SLIP)  # the lip: the pocket (from the stop flange) to the +X face
CH_R_TAN = math.sqrt(STACK_R ** 2 - (CH_D / 2) ** 2)  # 7.51: where the split's sides touch the channels
# the split in the grip: inside the sleeve's bore, and 0.1 short of CH_R_TAN (2026-12-13: the K28 collar's
# +0.40 sleeve put R_COIL + SLEEVE_CLR - 0.08 at 7.56, 0.05 past it, and the cut left a zero-area face on
# the stop flange -- open edges in the slicer). It only has to clear the post's crest (CH_POST_CREST).
CH_WEDGE_R_GRIP = min(R_COIL + SLEEVE_CLR - 0.08, CH_R_TAN - 0.1)
CH_POST_CREST = R_COIL - post_in(POST_GROOVE_C)     # the post's crest
CH_CHAMFER = 1.0                                    # the split's edges, at the crest (> the tooth)
assert CH_WEDGE_R_GRIP >= CH_POST_CREST + 0.3, "the grip's split must cut through the post's crest"
CH_TH = math.degrees(math.asin(CH_D / 2 / STACK_R))  # the channel's half-angle from the axis
# the yoke and the plates are Ø22 (the flange's), so a hole at r 8 leaves one bead outside it
# (print_check, 2026-11-23: 1.15, single-bead): a BOSS on the yoke round each screw, its wall
# MIN_WALL_2P; a LOBE on each laser sheet, its web the sheet's thickness (the laser rule)
STACK_YOKE_BOSS_D = M3H.CLR_PRINTED_D + 2 * D.MIN_WALL_2P
STACK_LOBE_R = 3.4 / 2 + max(KEY_LOAD_T, KEY_POCKET_SHEET)
assert STACK_R - M3H.CLR_PRINTED_D / 2 - COLLAR_NUT_D / 2 >= D.BEAD - 0.01, "the lip: screw hole to nut bore"
assert STACK_R - INS.insert_od / 2 >= D.NUT_BOSS_D / 2 + 0.3, "the insert clear of the nut's boss"
assert CH_LIP >= 2 * D.BEAD, "the lip under the insert"
assert STACK_M3_L >= YK_H + D.NUT_FLANGE_T + CH_LIP + INS.insert_l, "the screw through the whole insert"
assert STACK_M3_L <= YK_H + D.NUT_FLANGE_T + COLLAR_L + STOP_T + 0.5, "the tip short of the spring's coil in the grip"
# THE WOOD BENCH'S STACK (user, 2026-11-17: "build it without waiting for new screws ... a
# workaround for 30mm screws ... okay if the workaround has potential to creep"; "use our earlier
# idea where we have multiple clamping screws connecting different pieces in the stack"): the
# yoke's two M3 x 30s through the plate, the yoke and the flange's 45 / 225 holes into the
# collar's inserts (flush on the flange's back), and the ears joined by an M3 x 20 each (the bar
# clamps'): head on the collar ear's -X face, shank +X beside the flange into an insert as a nut
# in a slot in the yoke's ear. No washers. bench=True draws it.
# its ears' angles and washers (the instrument's ears until 2026-11-23)
BENCH_HOLD_ANG = (50.0, 232.0)
HOLD_WSH = (7.0, 3.2, 0.5)                          # DIN 125 M3 washer: OD, ID, thickness
HOLD_WSH_POCKET = HOLD_WSH[0] + 0.3                 # its pocket across
HOLD_EAR_R = HOLD_WSH_POCKET / 2 + D.BEAD           # 4.45: the ears round the screw, one bead wall
BENCH_KEY_M3_L = KEY_M3_L                           # M3 x 30
BENCH_HOLD_M3_L = 20.0
BENCH_COLLAR_L = 5.0                                # the collar ear along x, from its face
# the ear screws' heads sit -X of the collar's ear, beside the stop flange and the wall round the
# spring (both Ø22.45): BENCH_HOLD_R puts them clear of it, nothing cut from the collar for them
# (user, 2026-11-18: a relief at HOLD_R left a wall under a bead). One string on the bench, so no
# neighbours limit it.
BENCH_HOLD_R = max(STOP_D, SLEEVE_OD) / 2 + (M3_HEAD[0] + 0.5) / 2 + 0.5    # 14.7
BENCH_SEAT_L = HOLD_WSH[2] + INS.insert_l + NUT_END_SLIP   # 5.1: the yoke's slot
BENCH_FLOOR = BENCH_HOLD_M3_L - BENCH_COLLAR_L - D.NUT_FLANGE_T - 5.0   # 6.5: the yoke ear's floor
BENCH_YOKE_L = BENCH_FLOOR + BENCH_SEAT_L            # the insert at the ear's +X end, no lid over it
                                                    # (as the instrument collar's, user 2026-11-17)
assert BENCH_YOKE_L <= YK_H - YK_ROOF - 1.0, "the bench yoke ear reaches the keyhole plate"
assert BENCH_COLLAR_L + M3_HEAD[1] <= COLLAR_L + STOP_T, "the bench head reaches the spring's end"


def _collar(i: int, t: float, bench: bool = False) -> cq.Workplane:
    # A THREAD IS IN IT: every boolean after that goes without CadQuery's face-unify, which hangs on helical
    # faces (cadkit.threads.no_clean). A plain wrapper, NOT @no_clean(): behind the decorator cadkit.kept no
    # longer saw what the builder calls, and handed the build a stale shape kept under the same name
    with no_clean():
        return _collar_thread(i, t, bench)


def _collar_thread(i: int, t: float, bench: bool = False) -> cq.Workplane:
    """Printed COLLAR_UP. Every solid first, then every hole (user, 2026-11-17: a part unioned after
    a hole fills it back in)."""
    y, z = y_of(i), za(i)
    pb, (f0, f1), (s0, s1) = x_collar(t)
    x0, x1 = spring_span(t, i)
    out = cyl_x(STOP_D, pb - f0, f0, y=y, z=z)                                      # solid
    out = out.union(_post(i, x0, x1 - x0 - SEAT_GRIP, SCREW_CLR))                   # threaded post
    out = out.union(_wall_collar(i, t))                                             # outer wall
    # the TAB: from the +X face out past the rod, TAB_L along x, and its RADIAL SLOT. Its outer
    # end is ROUND, concentric with the slot's (user, 2026-11-12: the square corners came close to
    # the next string's spring): GUIDE_WALL all round the slot
    w = GUIDE_SLOT + 2 * GUIDE_WALL
    lo, hi = GUIDE_R - GUIDE_FLOAT, GUIDE_R + GUIDE_FLOAT
    out = out.union(_radial_box(i, pb - TAB_L, pb, D.NUT_FLANGE_L / 2 - 2.0, hi, w))
    dy, dz = at_ang(guide_ang(i), hi)
    out = out.union(cyl_x(w, TAB_L, pb - TAB_L, y=y + dy, z=z + dz))
    for a in (BENCH_HOLD_ANG if bench else ()):                                     # the bench's ears
        out = out.union(_hold_ear(i, a, pb - BENCH_COLLAR_L, pb, BENCH_HOLD_R))
    out = out.union(_hook_solid(i, t))                                              # shared rod
    x_lo = out.val().BoundingBox().xmin
    if not bench:                              # the channels' BUMPS, outside the sleeve, to the bed
        for a in STACK_ANG:
            dy, dz = at_ang(a, STACK_R)
            bump = cyl_x(CH_D + 2 * CH_SKIN, pb - x_lo, x_lo, y=y + dy, z=z + dz)
            out = out.union(bump.cut(cyl_x(SLEEVE_OD - 0.02, pb - x_lo + 2, x_lo - 1, y=y, z=z)))
    # ---- holes, last ----
    out = out.cut(cyl_x(SCREW_CLR, pb - x_lo + 2, x_lo - 1, y=y, z=z))             # the screw's way
    nb = D.NUT_H - D.NUT_FLANGE_T + 1.0                                            # the boss's length
    out = out.cut(cyl_x(COLLAR_NUT_D, nb + 1.0, pb - nb, y=y, z=z))                # ... and its bore
    rn = COLLAR_NUT_D / 2                                                           # ... its mouth's chamfer
    out = out.cut(_cone_x(rn, rn + COLLAR_MOUTH_CH + 0.01, pb - COLLAR_MOUTH_CH, pb + 0.01, y, z))
    if bench:
        # the M3 x 30s' inserts: heat-set, up from the +X face (the bed) under cadkit's cone roof
        for a in HOLE_ANG["m3"]:
            dy, dz = at_ang(a)
            out = out.cut(fitted_insert_cutter(INS, (pb, y + dy, z + dz), (-1.0, 0.0, 0.0), HEAT_SET,
                                               depth=INS_POCKET_L, overshoot=1.0, print_up=COLLAR_UP))
            out = out.cut(_radial_box_at(i, pb - INS_POCKET_L, pb + 1.0, COLLAR_NUT_D / 2 - 0.5,
                                         NUT_PCD / 2, COLLAR_SLIT_W, a))            # ... its slot
        for a in BENCH_HOLD_ANG:          # the ear screws' way: the heads stand clear of the wall
            dy, dz = at_ang(a, BENCH_HOLD_R)
            xe = pb - BENCH_COLLAR_L
            out = out.cut(cyl_x(M3H.CLR_PRINTED_D, BENCH_COLLAR_L + 2.0, xe - 1.0, y=y + dy, z=z + dz))
    else:
        out = _stack_channels(i, t, out, x_lo)
    out = out.cut(_radial_box(i, pb - TAB_L - 1, pb + 1, lo, hi, GUIDE_SLOT))
    for r in (lo, hi):                                                              # round ends
        dy, dz = at_ang(guide_ang(i), r)
        out = out.cut(cyl_x(GUIDE_SLOT, TAB_L + 2, pb - TAB_L - 1, y=y + dy, z=z + dz))
    return _share_cuts(i, t, out)


def _grip_split(i: int, t: float, x_from: float) -> cq.Workplane:
    """The post's split in the grip, x_from .. the stop flange: a radial wedge to CH_WEDGE_R_GRIP
    (only the spring's room past the post) at each STACK_ANG, and its edges' 45 deg chamfers, ONE
    cutter (fused first: they are plain prisms; 2026-12-03, eight cuts against the threaded collar
    took 95 of its 153 s)."""
    f0 = x_collar(t)[1][0]
    tools = [_sector_x(i, x_from, f0, a - CH_TH, a + CH_TH, CH_WEDGE_R_GRIP) for a in STACK_ANG]
    tools += [_split_chamfer(i, x_from, f0, e, sg, CH_POST_CREST - CH_CHAMFER, CH_WEDGE_R_GRIP)
              for a in STACK_ANG for e, sg in ((a + CH_TH, 1.0), (a - CH_TH, -1.0))]
    cutter = tools[0]
    for u in tools[1:]:
        cutter = cutter.union(u)
    return cutter


def _stack_channels(i: int, t: float, out: cq.Workplane, x_lo: float) -> cq.Workplane:
    """THE STACK WITHOUT EARS' holes in the collar: each channel, its insert's pocket and the screw's
    hole through the lip; the post's split (a radial wedge, tangent to the channels) through the
    stop flange and the band, and in the grip with its edges' chamfers (_grip_split), ONE cut.
    (2026-12-03: cutting the grip's split from the post alone, before the union, handed back an
    inside-out solid -- volume -1291 -- and every later cut crawled: 678 s.)"""
    y, z = y_of(i), za(i)
    pb, (f0, f1), _ = x_collar(t)
    mouth, floor = f1, pb - CH_LIP
    for a in STACK_ANG:
        dy, dz = at_ang(a, STACK_R)
        py, pz = y + dy, z + dz
        out = out.cut(cyl_x(CH_D, mouth - x_lo + 1.01, x_lo - 1, y=py, z=pz))          # the channel
        out = out.cut(fitted_insert_cutter(INS, (mouth, py, pz), CH_DIR, NUT, print_up=COLLAR_UP,
                                           roof=False, material=MATERIAL["collar"]))   # its pocket:
        # PCTG 0.1 under the channel (cadkit NUT_MATERIAL_ADJ; user 2026-11-24: 5.5 let the insert
        # spin), so it slides down the channel free and is pressed the last 4.6 into its pocket
        out = out.cut(cyl_x(M3H.CLR_PRINTED_D, CH_LIP + 2, floor - 1, y=py, z=pz))     # the lip
    # THE SPLIT: in the grip to CH_WEDGE_R_GRIP (only the spring's room past the post); through the
    # stop flange and the band to the tangent points (no notch in the solid); to the pockets' floor
    r_tan = CH_R_TAN
    cutter = _sector_x(i, f0 - 0.01, floor, STACK_ANG[0] - CH_TH, STACK_ANG[0] + CH_TH, r_tan)
    for a in STACK_ANG[1:]:                    # through the stop flange and the band: one cut
        cutter = cutter.union(_sector_x(i, f0 - 0.01, floor, a - CH_TH, a + CH_TH, r_tan))
    cutter = cutter.union(_grip_split(i, t, x_lo - 1))
    return out.cut(cutter)


def _sector_x(i: int, x0: float, x1: float, a0: float, a1: float, r: float) -> cq.Workplane:
    """A sector of string i's section from angle a0 to a1, radius r, x0..x1."""
    pts = [(0.0, 0.0)] + [at_ang(a0 + (a1 - a0) * k / 16, r) for k in range(17)]
    return cq.Workplane("YZ", origin=(x0, y_of(i), za(i))).polyline(pts).close().extrude(x1 - x0)


def _split_chamfer(i: int, x0: float, x1: float, e: float, sg: float, r1: float, r2: float) -> cq.Workplane:
    """A 45 deg chamfer along the split's radial side at angle e (the material toward sg), from r1
    on that side out to r2 (clipped there: the sleeve's bore is past it), x0..x1."""
    u, n = at_ang(e, 1.0), at_ang(e + sg * 90, 1.0)
    rr = r2 + 0.3
    pts = [(u[0] * r1 - n[0] * 0.01, u[1] * r1 - n[1] * 0.01),        # 0.01 into the split
           (u[0] * rr - n[0] * 0.01, u[1] * rr - n[1] * 0.01),
           (u[0] * rr + n[0] * (rr - r1), u[1] * rr + n[1] * (rr - r1))]
    tri = cq.Workplane("YZ", origin=(x0, y_of(i), za(i))).polyline(pts).close().extrude(x1 - x0)
    return tri.intersect(cyl_x(2 * r2, x1 - x0, x0, y=y_of(i), z=za(i)))


def _collar_inserts(i: int, t: float, bench: bool = False) -> list:
    """The stack's two inserts, as nuts on the collar's lip at the channels' pockets (the bench: the
    M3 x 30s' two, flush on the flange's back, and the ear screws' two in the yoke's slots): ONE
    PART EACH (user, 2026-11-17: only multi-material prints and boards are several pieces)."""
    y, z = y_of(i), za(i)
    pb, ft = x_collar(t)[0], x_ft(t)
    if bench:
        return ([fitted_insert(INS, (pb, y + dy, z + dz), (-1.0, 0.0, 0.0))
                 for dy, dz in (at_ang(a) for a in HOLE_ANG["m3"])]
                + [fitted_insert(INS, (ft + BENCH_FLOOR, y + dy, z + dz), (1.0, 0.0, 0.0))
                   for dy, dz in (at_ang(a, BENCH_HOLD_R) for a in BENCH_HOLD_ANG)])
    mouth = x_collar(t)[1][1]
    return [fitted_insert(INS, (mouth, y + dy, z + dz), CH_DIR)
            for dy, dz in (at_ang(a, STACK_R) for a in STACK_ANG)]


def _m3s(i: int, t: float, bench: bool = False) -> list:
    """The stack's screws (the bench: the M3 x 30s and the ear screws); one part each."""
    y, z = y_of(i), za(i)
    if bench:
        xh = x_collar(t)[0] - BENCH_COLLAR_L                 # the ear screws' heads, on the collar
        return ([_cap("m3", BENCH_KEY_M3_L, (x_yt(t) + M3_HEAD[1], y + dy, z + dz), (-1, 0, 0))
                 for dy, dz in (at_ang(a) for a in HOLE_ANG["m3"])]
                + [_cap("m3", BENCH_HOLD_M3_L, (xh - M3_HEAD[1], y + dy, z + dz), (1, 0, 0))
                   for dy, dz in (at_ang(a, BENCH_HOLD_R) for a in BENCH_HOLD_ANG)])
    return [_cap("m3", STACK_M3_L, (x_yt(t) + M3_HEAD[1], y + dy, z + dz), (-1, 0, 0))
            for dy, dz in (at_ang(a, STACK_R) for a in STACK_ANG)]


def _cap(kind: str, length: float, top, shank_dir) -> cq.Workplane:
    from .motor_coupler import cap_screw
    return cap_screw(kind, length, top, shank_dir)


COILS = True                                        # (unused since the screw and spring are mesh-only parts, 2026-11-15)


def _helix(z0: float, pitch: float, h: float, d: float, r: float = R_COIL) -> cq.Workplane:
    """A wire of diameter d round radius r (the wire's, R_COIL) from local z0 for h, starting at
    angle 0 (local +x), in the SPRING'S FRAME: local z along the screw (-> world +X), placed by
    _in_spring."""
    hx = cq.Wire.makeHelix(pitch=pitch, height=h, radius=r)
    return (cq.Workplane("XZ").center(r, 0).circle(d / 2)
            .sweep(cq.Workplane("XY").add(hx), isFrenet=True).translate((0, 0, z0)))


def _grip_section(groove, side: float, r_far: float) -> list:
    """ONE PITCH of a grip wall's meridian section for cadkit.threads.helical_body: plain wall from `r_far` to
    the surface the cusps stand on, and the coils' round groove let into that surface. `groove` (Ø, centre off
    R_COIL): SLEEVE_GROOVE or POST_GROOVE_C / _P. `side` -1: the post (material inside, r_far its bore);
    +1: the sleeve (material outside, r_far its outside).
    THE WALL IS BUILT WITH ITS GROOVE, NEVER CUT (2026-12-03, cadkit 758bf16). The groove was a helical cutter
    taken out of the wall one turn at a time: 60-120 s a part, and before that a single sweep that OCCT's cut
    could miss altogether (plug_5 and sleeve_p_5 went out with no groove, user 2026-11-16). helical_body sweeps
    this section and raises unless the solid holds what the section says. The groove is the true arc (it was
    32 chords) and runs out through both end faces, as it did (user, 2026-11-17: a spring stuck at a face the
    groove stopped short of)."""
    rc, gr = R_COIL + groove[1], groove[0] / 2
    r_wall = R_COIL + side * (groove_cusp(groove) + side * groove[1] + CREST_FLAT)
    w = math.sqrt(gr ** 2 - (r_wall - rc) ** 2)                 # the groove's half-width at the wall
    assert 2 * w < GRIP_PITCH, "the groove is a pitch wide at the wall"
    h = GRIP_PITCH / 2
    return [(r_far, -h), (r_wall, -h), (r_wall, -w), ("arc", (rc + side * gr, 0.0), (r_wall, w)),
            (r_wall, h), (r_far, h)]


def _in_spring(wp: cq.Workplane, i: int, x0: float) -> cq.Workplane:
    """Local spring frame -> the string's (local +x, angle 0, lands on world -Z)."""
    return wp.rotate((0, 0, 0), (0, 1, 0), 90).translate((x0, y_of(i), za(i)))


def _screw(i: int, x0: float, x1: float) -> cq.Workplane:
    """The leadscrew from x0 to x1 along +X: the instrument's Tr8x2 rod, a MESH-ONLY PART
    (cadkit.mesh_parts, 2026-11-15): its solid is the plain Ø8 cylinder its crests ride on -- what
    the gate, the bounding boxes and the STEP see -- and its look the thread drawn in closed form
    (milliseconds, any length). It was OCCT's helix cut: minutes a screw, and empty or ringed at
    some lengths (187 mm, 2026-11-15)."""
    from . import components as C
    y, z = y_of(i), za(i)
    proxy = cyl_x(D.SCREW_OD, x1 - x0, x0, y=y, z=z)
    try:
        from cadkit.mesh_parts import threaded_rod_mesh, with_mesh, affine_of
    except ImportError:                             # vendored cadkit before 4e2a993: the plain rod
        return proxy
    m = threaded_rod_mesh(x1 - x0, D.SCREW_OD, C._TR_ROOT_D, D.SCREW_PITCH, hand=D.SCREW_HAND)
    return with_mesh(proxy, m, affine_of(lambda w: w.rotate((0, 0, 0), (0, 1, 0), 90)
                                         .translate((x0, y, z))))


def _spring(i: int, t: float) -> cq.Workplane:
    """A MESH-ONLY PART (cadkit.mesh_parts, 2026-11-15): its solid is the tube OD..ID the gate
    always checked; its look the wire on its helix -- grip coils, the stretched working coils,
    grip coils -- drawn in closed form instead of three OCCT sweeps."""
    x0, x1 = spring_span(t, i)
    proxy = _tube_x(SPRING_OD, SPRING_ID, x0, x1, y_of(i), za(i))
    try:
        from cadkit.mesh_parts import coil_mesh, with_mesh, affine_of
    except ImportError:                             # vendored cadkit before 4e2a993: the tube
        return proxy
    L = x1 - x0
    act = L - 2 * SEAT_GRIP
    k = SPRING_ACTIVE                               # whole turns: every piece starts at angle 0
    assert act > k * SPRING_WIRE, "the working coils solid"
    m = coil_mesh([(0.0, GRIP_PITCH, SEAT_GRIP), (SEAT_GRIP, act / k, act),
                   (SEAT_GRIP + act, GRIP_PITCH, SEAT_GRIP)], R_COIL, SPRING_WIRE)
    return with_mesh(proxy, m, affine_of(lambda w: _in_spring(w, i, x0)))


def _post(i: int, x0: float, z0: float, bore: float, groove=POST_GROOVE_C) -> cq.Workplane:
    """A threaded post SEAT_L long from local z0 (spring frame at x0), its groove matching the
    grip coils (angle 0 at z0, whole turns), bored for what passes through it."""
    # the post reaches its flange at one end, and stops half a pitch short of the open coils at
    # the other (where the pitch changes, the next turn would ride over its last crest)
    lo = -SPRING_WIRE / 2 if z0 <= 0 else GRIP_PITCH / 2
    hi = SPRING_WIRE / 2 if z0 > 0 else -GRIP_PITCH / 2
    assert abs(round(SEAT_L / GRIP_PITCH) * GRIP_PITCH - SEAT_L) < 1e-6, "the grip groove is whole turns"
    # (built 0.5 inside its bore and bored after: a section ending ON the bore leaves a face on the very
    # cylinder the part's screw hole is cut with later, and those cuts then hang or come out invalid)
    post = helical_body(_grip_section(groove, -1.0, bore / 2 - 0.5), GRIP_PITCH, z0 + lo, z0 + SEAT_L + hi, z0)
    # the lead-in at the free end (the end the spring starts on): a 45 deg chamfer off the cusps
    free = z0 + SEAT_L + hi if z0 <= 0 else z0 + lo
    sg = -1.0 if z0 <= 0 else 1.0                    # into the post from the free end
    r_c = R_COIL - groove_cusp(groove) + groove[1]
    r_f = R_COIL - SPRING_WIRE / 2 - LEAD_PAST
    post = post.cut(_lead_in(free, sg, r_f, r_c, outside=True))
    post = post.cut(cq.Workplane("XY").add(cq.Solid.makeCylinder(bore / 2, SEAT_L - lo + hi + 2,
                                                                 cq.Vector(0, 0, z0 + lo - 1))), clean=False)
    return _in_spring(post, i, x0)


def _sleeve_local(zf: float, z_far: float, z0: float, groove=SLEEVE_GROOVE_C) -> cq.Workplane:
    """The grip's OUTER WALL in the spring's frame: from the flange face zf to z_far, bore
    sleeve_clr(groove) off the wire's centre line, and the grip coils' groove (helix from z0, as the
    post's). ONE PART WITH ITS PLUG OR COLLAR (user, 2026-11-17: "why not merge them into a single
    part?"): the spring screws into the slot between it and the post. No lock: the spring's two
    ends are one helix in two fixed threads, so turning it walks it deeper into one end until it
    bottoms there (user: "the spring ends up hitting the end of the threads at one side")."""
    body = helical_body(_grip_section(groove, 1.0, SLEEVE_OD / 2), GRIP_PITCH, zf, z_far, z0)
    r_c = R_COIL + groove_cusp(groove) + groove[1]
    r_f = R_COIL + SPRING_WIRE / 2 + LEAD_PAST
    body = body.cut(_lead_in(z_far, 1.0 if zf > z_far else -1.0, r_f, r_c))   # the slot's mouth
    return body


def _wall_plug(i: int) -> cq.Workplane:
    """The plug's outer wall, from its stop flange over the post (world)."""
    return _in_spring(_sleeve_local(-SPRING_WIRE / 2, SEAT_L - GRIP_PITCH / 2, 0.0, SLEEVE_GROOVE_P), i,
                      spring_span(0.0, i)[0])


def _wall_collar(i: int, t: float) -> cq.Workplane:
    """The collar's outer wall, from its flange back over its post (world)."""
    x0, x1 = spring_span(t, i)
    L = x1 - x0
    return _in_spring(_sleeve_local(L + SPRING_WIRE / 2, L - SEAT_L + GRIP_PITCH / 2, L - SEAT_GRIP),
                      i, x0)


def _lead_in(zface: float, sg: float, r_face: float, r_in: float, outside: bool = False) -> cq.Workplane:
    """A 45 deg lead-in cutter at the face zface, running sg into the part, in the spring's frame:
    from r_face at the face to r_in. outside=False: a bore's chamfer (removes inside the cone);
    True: a post's (removes outside it)."""
    h = abs(r_face - r_in)
    z0 = zface - sg * 0.5                           # the cone carried 0.5 past the face
    base = cq.Vector(0, 0, z0)
    d = cq.Vector(0, 0, sg)
    if outside:
        cone = cq.Solid.makeCone(r_face - 0.5, r_in, h + 0.5, base, d)
        big = cq.Solid.makeCylinder(SLEEVE_OD, h + 0.5, base, d)
        return cq.Workplane("XY").add(big.cut(cone))
    return cq.Workplane("XY").add(cq.Solid.makeCone(r_face + 0.5, r_in, h + 0.5, base, d))


PLUG_UP = (1.0, 0.0, 0.0)                           # prints -X -> +X: the neck's end on the bed,
                                                    # the teeth last (user, 2026-11-14)


HULL_N = 24


def _hull_prism_x(circles: list, corners: list, x0: float, x1: float) -> cq.Workplane:
    """A prism along X, x0..x1, over the convex hull of circles (y, z, r) and points (y, z) in YZ --
    true arcs and lines, not a polygon of many tiny facets (2026-11-18: those meshed with open
    edges in the slicer).
    ⚠ NOT cadquery.hull.find_hull (2026-11-23, the stack without ears: on the +X endplate's head
    holes beside the windows it LOOPED until the build died of MemoryError after half an hour, on
    11 of 20 inputs; gave an invalid solid on 6 and a null curve on 2). _hull_wire: the hull's
    elements found from a dense sampling, then drawn exactly; its area checked against the samples."""
    wire = _hull_wire([(y, z, r) for y, z, r in circles] + [(y, z, 0.0) for y, z in corners])
    prism = cq.Solid.extrudeLinear(cq.Face.makeFromWires(wire), cq.Vector(0, 0, x1 - x0))
    return cq.Workplane(obj=prism.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 1, 1), 120)
                        .translate(cq.Vector(x0, 0, 0)))


def _hull_wire(elems: list, n: int = 720) -> cq.Wire:
    """The convex hull of circles and points (y, z, r; r 0 = a point) as one closed wire in the
    XY plane: lines along the outer tangents, arcs on the circles between them. WHICH elements
    the hull touches, and in what order, come from a monotone-chain hull of the circles sampled
    n round (exact for the points); the geometry itself is exact."""
    pts, owner = [], {}
    for k, (y, z, r) in enumerate(elems):
        ring = ([(y + r * math.cos(2 * math.pi * j / n), z + r * math.sin(2 * math.pi * j / n))
                 for j in range(n)] if r > 0 else [(y, z)])
        for q in ring:
            key = (round(q[0], 6), round(q[1], 6))
            owner.setdefault(key, k)
            pts.append(q)
    hull = _hull2d(pts)                                     # counter-clockwise
    seq = [owner[q] for q in hull]
    order = [k for j, k in enumerate(seq) if k != seq[j - 1]] or seq[:1]   # runs, cyclic
    if len(order) > 1 and order[0] == order[-1]:
        order.pop()
    if len(order) == 1:                                     # one circle holds everything
        y, z, r = elems[order[0]]
        return cq.Wire.assembleEdges([cq.Edge.makeCircle(r, cq.Vector(y, z, 0))])

    def tangent(a, b):
        """The outward normal of the outer tangent from element a to b (hull on the left)."""
        (ya, za_, ra), (yb, zb, rb) = elems[a], elems[b]
        dy, dz = yb - ya, zb - za_
        L = math.hypot(dy, dz)
        uy, uz = dy / L, dz / L
        sn = (ra - rb) / L
        c = math.sqrt(max(0.0, 1.0 - sn * sn))
        return uy * sn + uz * c, uz * sn - uy * c

    m = len(order)
    norms = [tangent(order[j], order[(j + 1) % m]) for j in range(m)]   # pair j: order[j] -> next
    edges = []
    for j in range(m):
        a, b = order[j], order[(j + 1) % m]
        ny, nz = norms[j]
        (ya, za_, ra), (yb, zb, rb) = elems[a], elems[b]
        pa = cq.Vector(ya + ra * ny, za_ + ra * nz, 0)
        pb = cq.Vector(yb + rb * ny, zb + rb * nz, 0)
        if (pb - pa).Length > 1e-7:
            edges.append(cq.Edge.makeLine(pa, pb))
        if rb > 0:                                           # the arc on b, to the next tangent
            oy, oz = norms[(j + 1) % m]
            t0, t1 = math.atan2(nz, ny), math.atan2(oz, oy)
            span = (t1 - t0) % (2 * math.pi)
            if span > 1e-7:
                tm = t0 + span / 2
                edges.append(cq.Edge.makeThreePointArc(
                    cq.Vector(yb + rb * math.cos(t0), zb + rb * math.sin(t0), 0),
                    cq.Vector(yb + rb * math.cos(tm), zb + rb * math.sin(tm), 0),
                    cq.Vector(yb + rb * math.cos(t1), zb + rb * math.sin(t1), 0)))
    wire = cq.Wire.assembleEdges(edges)
    area = cq.Face.makeFromWires(wire).Area()
    ref = 0.5 * abs(sum(hull[j - 1][0] * hull[j][1] - hull[j][0] * hull[j - 1][1] for j in range(len(hull))))
    rmax = max(r for _, _, r in elems)
    per = sum(math.dist(hull[j - 1], hull[j]) for j in range(len(hull)))
    assert wire.IsClosed() and ref <= area <= ref + per * rmax * (1 - math.cos(math.pi / n)) + 1e-6, \
        "the hull's wire disagrees with its samples (%.4f vs %.4f)" % (area, ref)
    return wire


def _hull2d(pts: list) -> list:
    """The convex hull of 2D points, counter-clockwise (monotone chain)."""
    pts = sorted(set((round(x, 6), round(y, 6)) for x, y in pts))

    def half(seq):
        h = []
        for p in seq:
            while len(h) >= 2 and ((h[-1][0] - h[-2][0]) * (p[1] - h[-2][1])
                                   - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0])) <= 0:
                h.pop()
            h.append(p)
        return h
    lo, hi = half(pts), half(pts[::-1])
    return lo[:-1] + hi[:-1]


def _cone_x(r0: float, r1: float, x0: float, x1: float, y: float, z: float) -> cq.Workplane:
    """A frustum along +X from radius r0 at x0 to r1 at x1."""
    return cq.Workplane("XY").add(cq.Solid.makeCone(r0, r1, x1 - x0, pnt=cq.Vector(x0, y, z),
                                                    dir=cq.Vector(1, 0, 0)))


def _anchor_plug(i: int, bench: bool = False) -> cq.Workplane:
    # A THREAD IS IN IT: every boolean after that goes without CadQuery's face-unify, which hangs on helical
    # faces (cadkit.threads.no_clean). A plain wrapper, NOT @no_clean(): behind the decorator cadkit.kept no
    # longer saw what the builder calls, and handed the build a stale shape kept under the same name
    with no_clean():
        return _anchor_plug_thread(i, bench)


def _anchor_plug_thread(i: int, bench: bool = False) -> cq.Workplane:
    """The plug, clear of the ANCHOR's M4 heads by 0.5 (string 1's stop flange reached one, 0.8
    deep, with the 2.31 grip). Kept apart from _anchor_plug_raw because the anchor screws sit on the
    body's walls, and the body is sized from the drive -- body_box measures the RAW plugs (a cut
    only takes material away, so it cannot widen the body)."""
    out = kept(_anchor_plug_raw, i, bench)
    for yw, sg, ax, az in _anchor_screw_at():
        y_a = yw + sg * ANCHOR_SPACER_L
        y_b = y_a + sg * (M4_HEAD[1] + 0.5)
        out = out.cut(cyl_y(M4_HEAD[0] + 1.0, abs(y_b - y_a) + 1.0, min(y_a, y_b) - 0.5, x=ax, z=az))
    return out


# THE TIE BOSSES GROW TO TWO BEADS WHERE THERE IS ROOM (user, 2026-11-17: plug_9's one-bead wall
# round its insert "is too thin so the slicer dropped it"). The room is each boss's distance to the
# nearest OTHER plug, probed 2026-11-17 on PLUG_EAR_HW bosses (tie_offsets' order); a boss takes
# all but PLUG_EAR_GAP of it, up to two beads round the pocket. Strings 4-8's upper bosses
# (and string 2's) sit 0.1-0.45 off their neighbour's plug, so they keep one bead: only moving
# the ties would make room there. The overlap gate checks the result. Probed again 2026-12-17 (one OD, the
# 13.2 neck): string 9's lower boss is free, string 8's has 3.84; the rest within 0.1.
_PLUG_EAR_ROOM = {0: (4.94, 5.43), 1: (3.65, 10.66), 2: (7.08, 19.92), 3: (3.40, 5.66),
                  4: (3.60, 5.35), 5: (3.60, 13.08), 6: (3.33, 7.03), 7: (3.33, 3.84),
                  8: (5.37, 25.91), 9: (25.59, 11.31)}
PLUG_EAR_HW_MAX = INS_HEAT_D / 2 + 2 * D.BEAD       # 4.0: two beads round the pocket
PLUG_EAR_GAP = 0.3                                  # left to the neighbouring plug


def plug_ear_hw(i: int) -> tuple:
    """String i's two tie bosses' half-widths (tie_offsets' order): as much of their room as
    PLUG_EAR_GAP leaves, between one bead (PLUG_EAR_HW) and two (PLUG_EAR_HW_MAX). The
    bench's plug gets the same ears: it has no neighbour, but it is there to test the instrument's (user, 2026-12-17)."""
    return tuple(max(PLUG_EAR_HW, min(PLUG_EAR_HW_MAX, r - PLUG_EAR_GAP)) for r in _PLUG_EAR_ROOM[i])


# ... AND A NARROW BOSS IS A WHOLE TWO-BEAD BOSS WITH ITS NEIGHBOUR'S SIDE FLATTENED (2026-12-17). The sides went to
# two beads on 2026-11-17 and left 0.9 round the insert on the neighbour's side: a lone bead 4.3 long, its own
# stroke, starting and stopping at the same two spots every layer, and the user's print had a slit there. Two bosses
# 6.91 apart have no room for two walls between two inserts, so THE INSERT'S BORE IS OPEN ON THAT SIDE: a SLOT,
# EAR_SLOT wide, where the wall would be under two beads. The insert is held round ~260 deg (it is a nut on the
# floor: the bore only keeps it from turning) and is wider (4.7) than the slot. The floor under it keeps its whole ring, flattened at
# plug_ear_hw (1.3 or more round the screw). The neighbour's direction from the boss's axis (deg, +Y toward +Z, as
# at_ang): 47 / -133 its boss, -118 its web. Keyed by tie_offsets' order; every narrow boss must be listed.
_PLUG_EAR_NEIGHBOUR = {1: {0: (47.0,)}, 3: {0: (-133.0, -118.0)}, 4: {0: (47.0,)}, 5: {0: (47.0,)},
                       6: {0: (-133.0, -118.0)}, 7: {0: (-133.0, -118.0), 1: (55.0,)}}
EAR_SLOT = 3.6
assert PLUG_EAR_HW - math.sqrt((INS_HEAT_D / 2) ** 2 - (EAR_SLOT / 2) ** 2) >= 2 * D.BEAD - 0.01, "thin beside the slot"
assert EAR_SLOT <= INS.insert_od - 1.0, "the insert would come out through the slot"


def _ear_beyond(i: int, k: int, n: float, d: float, x0: float, x1: float, w: float) -> cq.Workplane:
    """What lies more than `d` from tie boss k's axis toward `n`, x0..x1, `w` wide: the neighbour's side."""
    dy, dz = tie_offsets(i)[k]
    return (box_at(x1 - x0, 6.0, w, x=(x0 + x1) / 2, y=d + 3.0, z=0)
            .rotate((0, 0, 0), (1, 0, 0), n).translate((0, y_of(i) + dy, za(i) + dz)))


def _plug_ears(i: int, x0: float, x1: float) -> cq.Workplane:
    """The plug's two ears: each web as wide as its room (plug_ear_hw), each boss two beads round the insert, a
    narrow one flattened toward its neighbour."""
    out = _ears(i, x0, x1, plug_ear_hw(i))
    for k, ((dy, dz), hw) in enumerate(zip(tie_offsets(i), plug_ear_hw(i))):
        ns = _PLUG_EAR_NEIGHBOUR.get(i, {}).get(k)
        assert (ns is None) == (hw >= PLUG_EAR_HW_MAX - 1e-6), (i, k, "a narrow boss needs its neighbour")
        if ns is None:
            continue
        b = cyl_x(2 * PLUG_EAR_HW_MAX, x1 - x0, x0, y=y_of(i) + dy, z=za(i) + dz)
        for n in ns:
            b = b.cut(_ear_beyond(i, k, n, hw, x0 - 1, x1 + 1, 2 * PLUG_EAR_HW_MAX + 1.0))
        out = out.union(b)
    return out


def _anchor_plug_raw(i: int, bench: bool = False) -> cq.Workplane:
    # A THREAD IS IN IT: every boolean after that goes without CadQuery's face-unify, which hangs on helical
    # faces (cadkit.threads.no_clean). A plain wrapper, NOT @no_clean(): behind the decorator cadkit.kept no
    # longer saw what the builder calls, and handed the build a stale shape kept under the same name
    with no_clean():
        return _anchor_plug_raw_thread(i, bench)


def _anchor_plug_raw_thread(i: int, bench: bool = False) -> cq.Workplane:
    """Printed -X -> +X (PLUG_UP). Every step out in radius going +X is a 45 deg cone (user,
    2026-11-14): under the stop flange, and from each insert's pocket down to its screw's hole; and
    the screws' holes run right out through the teeth, which would otherwise hang over them. Every
    solid first, then every hole (user, 2026-11-17: the guide rod's boss, unioned after the ties'
    pockets were cut, filled one of them back in)."""
    y, z = y_of(i), za(i)
    (a0, a1), (f0, f1), (s0, s1) = x_plug(i)
    out = cyl_x(PLUG_NECK_D, f0 - a0, a0, y=y, z=z)                                # neck
    out = out.union(cyl_x(STOP_D, f1 - f0, f0, y=y, z=z))                           # stop flange
    rise = (STOP_D - PLUG_NECK_D) / 2                                               # ... on a cone
    out = out.union(_cone_x(PLUG_NECK_D / 2, STOP_D / 2, f0 - rise, f0 + 0.01, y, z))
    # the ties' bosses: on the instrument they END AT THE INSERT'S TOP (user, 2026-11-17: the plastic
    # +X of the inserts was wasted -- "trim those down"; then "it would be nice to have plastic around
    # the insert because it grips and makes it easier to tighten"): the floor, then the drop-in bore
    # round the insert, and nothing past it. The bench keeps its heat-sets and its bosses' length.
    e1 = f1 if bench else min(f1, a0 + PLUG_INS_FLOOR + INS.insert_l)
    out = out.union(_plug_ears(i, a0, e1))
    out = out.union(_post(i, spring_span(0.0, i)[0], 0.0, SCREW_CLR, POST_GROOVE_P))  # threaded post
    out = out.union(_wall_plug(i))                                                  # outer wall
    # the guide rod's -X SEAT: a boss at GUIDE_R on the plate, its web back to the neck -- FROM THE
    # AXIS (user, 2026-11-17: begun just inside the neck, its corners left a notch each side)
    # EVERY ROD THE SAME (user, 2026-11-24: "all the guide rods be the same length and be supported in
    # a similar manner"): strings 8-10's plugs seat the new rod their collar hooks the same way, a boss
    # on a web from the axis
    for k in rods_seated(i):
        a, r = rod_off(i, k)
        ry, rz = rod_yz(k)
        out = out.union(cyl_x(GUIDE_SEAT + 2 * GUIDE_WALL, f1 - a0, a0, y=ry, z=rz))
        out = out.union(_radial_box_at(i, a0, f1, 0.0, r, GUIDE_SEAT + 2 * GUIDE_WALL, a))
    # ---- holes, last ----
    out = out.cut(cyl_x(SCREW_CLR, s1 - a0 + 2, a0 - 1, y=y, z=z))                 # the screw's way
    x_end = out.val().BoundingBox().xmax
    xi = a0 + PLUG_INS_FLOOR                     # the ties' inserts: on the floor, as nuts
    for ty, tz in (() if bench else tie_offsets(i)):  # the tie's way through the floor, then the insert's bore down to it
        out = out.cut(clearance_cutter(CK_M3, (a0, y + ty, z + tz), (1.0, 0.0, 0.0), PLUG_INS_FLOOR + 1.0,
                                       overshoot=1.0, print_up=PLUG_UP))   # cadkit's M3 clearance
        out = out.cut(fitted_insert_cutter(INS, (x_end + 0.01, y + ty, z + tz), (-1.0, 0.0, 0.0),
                                           HEAT_SET, depth=x_end + 0.01 - xi, overshoot=1.0,
                                           print_up=PLUG_UP, roof=False))
    for k, ns in (() if bench else _PLUG_EAR_NEIGHBOUR.get(i, {}).items()):         # a narrow boss's bore: its
        out = out.cut(_ear_beyond(i, k, ns[0], 0.0, xi, e1 + 1.0, EAR_SLOT))        # slot toward its neighbour
    for ty, tz in (tie_offsets(i) if bench else ()):   # the BENCH's: heat-set flush in the -X face,
        out = out.cut(fitted_insert_cutter(INS, (a0, y + ty, z + tz), (1.0, 0.0, 0.0), HEAT_SET,  # M3 x 30
                                           depth=INS_POCKET_L, overshoot=1.0, print_up=PLUG_UP))
        out = out.cut(cyl_x(M3H.CLR_PRINTED_D, x_end + 1 - (a0 + INS_POCKET_L), a0 + INS_POCKET_L,
                            y=y + ty, z=z + tz))
    for k in rods_seated(i):                                                        # the rods' seats
        ry, rz = rod_yz(k)
        out = out.cut(cyl_x(PLUG_GUIDE_SEAT, f1 - a0 + 2, a0 - 1, y=ry, z=rz))
    return out


def _ears(i: int, x0: float, x1: float, hw) -> cq.Workplane:
    """String i's two ears (ear_ang): a web from the axis out to a boss round ear_r, x0..x1; hw one
    half-width for both, or one each (ear_ang's order)."""
    y, z = y_of(i), za(i)
    out = None
    er = ear_r(i)
    hws = tuple(hw) if isinstance(hw, (tuple, list)) else (hw, hw)
    for a, hw in zip(ear_ang(i), hws):
        e = box_at(x1 - x0, 2 * hw, er, x=(x0 + x1) / 2, y=0, z=er / 2)         # along +Z ...
        e = e.union(cyl_x(2 * hw, x1 - x0, x0, y=0, z=er))
        e = e.rotate((0, 0, 0), (1, 0, 0), a - 90).translate((0, y, z))        # ... turned to a
        out = e if out is None else out.union(e)
    return out


def rod_cap_x() -> tuple:
    """The rod's cap: the LIP'S +X FACE (2026-11-16: the 13 long spacers put the lip past the
    rod's end, so no pocket -- the rod's -X end floats over collar B and stops on the lip).
    (floor, floor)"""
    xp = x_lip()[1]
    assert xp < ROD_END, "the rod's end runs into the lip"
    assert ROD_END - xp <= 3.0, "the rod floats too far before the lip stops it"
    return xp, xp


def rod_l_max() -> float:
    """The longest rod the cap takes, pushed home in its seat: a cut piece (ROD_L, a little long) has to fit."""
    m = ROD_TIP - rod_cap_x()[1] - 0.3
    assert m >= ROD_L + 1.0, (m, "a cut rod no longer fits the cap")
    return m


HOUSE_UP = (-1.0, 0.0, 0.0)                         # prints +X -> -X: the lip on the bed, the
                                                    # pocket and the bayonet's groove open on top
                                                    # (was -X -> +X, the pocket's mouth on the bed,
                                                    # the lip a 1.2 ledge over it, the rod's
                                                    # pocket open on top
LID_UP = (1.0, 0.0, 0.0)                            # prints -X -> +X: the heads' face on the bed, the
                                                    # pocket and the bayonet's teeth on top


def _housing(i: int) -> cq.Workplane:
    """The bearing's pocket and the lip: a Ø19.2 with webs out to the ties and to the guide rod,
    whose cap the lip's +X face is (2026-11-16: no pocket; the rod floats up to it, rod_cap_x). NOTHING past the lip (user,
    2026-11-16): the ties' steel spacers carry the lip to the plate, and the rod runs bare past
    collar B (~2 clear; the plug and the plate hold it -- a post round it there left 0.87 of wall
    on the collar's side, and the spacer at 300 deg cut into it)."""
    y, z = y_of(i), za(i)
    h0, _ = x_house()
    l0, l1 = x_lip()
    rb = GUIDE_SEAT / 2 + GUIDE_WALL
    out = cyl_x(HOUSE_D, l1 - h0, h0, y=y, z=z).union(_ears(i, h0, l1, TIE_BOSS))
    for k in rods_seated(i):                         # each rod's cap (strings 8-10: the new rod's too)
        a, r = rod_off(i, k)
        ry, rz = rod_yz(k)
        out = out.union(_radial_box_at(i, h0, l1, 0.0, r, 2 * rb, a))
        out = out.union(cyl_x(2 * rb, l1 - h0, h0, y=ry, z=rz))
    out = out.cut(cyl_x(HOUSE_POCKET_D, l0 - RACE_CRUSH / 2 + POCKET_FLOOR_SAG - (h0 - 1), h0 - 1, y=y, z=z))  # the pocket, open -X
    out = out.cut(_bay_world(bayonet().mortise(drop=1.0), i))                   # the bayonet's groove
    out = out.cut(cyl_x(RACE_OUT_D, l1 - l0 + 2, l0 - 1, y=y, z=z))            # the lip's hole
    rod_l_max()                                                                 # a third still fits
    for dy, dz in tie_offsets(i):
        out = out.cut(cyl_x(M3H.CLR_PRINTED_D, l1 - h0 + 2, h0 - 1, y=y + dy, z=z + dz))
    return _housing_label(out, i, h0, l1, rb)


LABEL_PROUD = 0.5                                   # the string's number, raised (version_mark)
LABEL_INSET = 0.4                                   # off the face's ends


def _housing_label(out: cq.Workplane, i: int, h0: float, l1: float, rb: float) -> cq.Workplane:
    """"S<n>" raised on a SIDE of the web out to the guide rod (user, 2026-11-16: the housings
    are per string now, so each carries its string; the Rennie Mackintosh face of the boards
    and the display). The -X face is the bed and the +X face the rod's cap and collar B's
    face, so a side: the one turned away from the nearer tie, flat from where it leaves the
    Ø19.2 to where it meets the rod's boss, figures as tall as that run allows reading along X
    (the housing's 9), raised, not cut -- its strokes are under a bead. No wall is touched."""
    from .version_mark import raise_mark, emboss_mark
    g = math.radians(guide_ang(i))
    u = (math.cos(g), math.sin(g))                                  # out along the web, (y, z)
    n = (-math.sin(g), math.cos(g))                                 # across it
    a = min(ear_ang(i), key=lambda a: abs((a - guide_ang(i) + 180) % 360 - 180))
    s = -1.0 if math.sin(math.radians(a) - g) > 0 else 1.0          # away from the nearer tie
    r0 = math.sqrt((HOUSE_D / 2) ** 2 - rb ** 2) + LABEL_INSET      # the flat run along u
    r1 = GUIDE_R - LABEL_INSET
    length = l1 - h0 - 2 * LABEL_INSET
    text = f"S{i + 1}"
    m = emboss_mark(text, 1.0, LABEL_PROUD)                         # its size per unit figure
    if m is None:
        return out
    bb = m.val().BoundingBox()
    h = min((r1 - r0) / bb.ylen, length / bb.xlen)                  # as tall as the face allows
    rc = (r0 + r1) / 2
    at = ((h0 + l1) / 2, y_of(i) + rc * u[0] + s * rb * n[0], za(i) + rc * u[1] + s * rb * n[1])
    return raise_mark(out, text, at, (0.0, s * n[0], s * n[1]), (1.0, 0.0, 0.0), h, LABEL_PROUD)


def _tie_spacers(i: int) -> list:
    """The two aluminium spacers, lip to plate, round the ties: one part each."""
    od, idd, L = TIE_SPACER
    x1 = ANCHOR[0]
    assert abs(x1 - L - x_lip()[1]) < 1e-6
    return [_tube_x(od, idd, x1 - L, x1, y_of(i) + dy, za(i) + dz) for dy, dz in tie_offsets(i)]


def _lid(i: int, bench: bool = False) -> cq.Workplane:
    """On the outer race's -X face, and round the bearing's -X half (x_split): the ties' heads on
    its -X face (the bench: sunk BENCH_HEAD_SINK in it, for its M3 x 30s), collar A's boss through
    its hole. Its pocket's mouth is its +X face, the bed (LID_UP), chamfered as the housing's."""
    y, z = y_of(i), za(i)
    d0, b0 = x_lid()
    d1 = x_split()[0]
    # the bench's: two beads round the heads' pockets (user, 2026-11-18: one bead deformed)
    boss = (M3_HEAD[0] + 0.5) / 2 + D.MIN_WALL_2P if bench else TIE_BOSS
    out = cyl_x(LID_D, d1 - d0, d0, y=y, z=z).union(_ears(i, d0, d1, boss))
    out = out.union(_bay_world(bayonet().tenon(root=1.0), i))                  # the bayonet's teeth
    out = out.cut(cyl_x(RACE_OUT_D, d1 - d0 + 2, d0 - 1, y=y, z=z))
    out = out.cut(cyl_x(HOUSE_POCKET_D, d1 + 5 - (b0 + RACE_CRUSH / 2 - POCKET_FLOOR_SAG), b0 + RACE_CRUSH / 2 - POCKET_FLOOR_SAG, y=y, z=z))   # the pocket, open +X, on through the teeth
    for dy, dz in tie_offsets(i):  # the ties' heads on its -X face (not sunk)
        out = out.cut(cyl_x(M3H.CLR_PRINTED_D, d1 - d0 + 2, d0 - 1, y=y + dy, z=z + dz))
        if bench:                  # ... the bench's sunk, on the bed now: the step to the hole
            hp = (M3_HEAD[0] + 0.5) / 2                                         # coned 45 deg
            out = out.cut(cyl_x(2 * hp, BENCH_HEAD_SINK + 1, d0 - 1, y=y + dy, z=z + dz))
            rc = M3H.CLR_PRINTED_D / 2
            out = out.cut(_cone_x(hp, rc, d0 + BENCH_HEAD_SINK - 0.01, d0 + BENCH_HEAD_SINK + hp - rc,
                                  y + dy, z + dz))
    return out


def _housing_bolts(i: int, bench: bool = False) -> list:
    """The two ties: M3 x 40, heads on the lid, through the housing's posts and the plate into
    the plug's inserts: one part each."""
    y, z = y_of(i), za(i)
    hu = x_lid()[0] + (BENCH_HEAD_SINK if bench else 0.0)   # the heads' underside: on the lid's -X
    return [_cap("m3", BENCH_TIE_L if bench else TIE_L,     # face (the bench's: sunk in it)
                 (hu - M3_HEAD[1], y + dy, z + dz), (1, 0, 0))
            for dy, dz in tie_offsets(i)]


def _inserts(i: int, bench: bool = False) -> list:
    """The plug's two M3 inserts (the collar's: COL_INS), used as nuts on the floor PLUG_INS_FLOOR
    over its -X face: one part each."""
    y, z = y_of(i), za(i)
    x = ANCHOR[1] + (0.0 if bench else PLUG_INS_FLOOR)   # the bench's: flush, heat-set
    return [fitted_insert(INS, (x, y + dy, z + dz), (1.0, 0.0, 0.0)) for dy, dz in tie_offsets(i)]


COLLAR_A_UP = (1.0, 0.0, 0.0)                       # prints -X -> +X: its -X face on the bed, the
                                                    # boss last (user, 2026-11-14)
COLLAR_B_UP = (-1.0, 0.0, 0.0)                      # the same part turned end for end: the same print


def collar_screw_x() -> float:
    """The clamp screw's axis along the collar, from its body's -X face (collar A's frame): the
    head's teardrop pocket (r, peaked r*sqrt2 along +X) centred, so both faces keep their wall."""
    hp = (M3_HEAD[0] + 0.5) / 2
    return (CLAMP_L + hp - hp * math.sqrt(2)) / 2


def _collar_screw_xw(which: str) -> float:
    """The same, in the world: collar B is A turned end for end, so it measures from its +X end."""
    (c0, c1), _ = x_collar_a() if which == "a" else x_collar_b()
    return c0 + collar_screw_x() if which == "a" else c1 - collar_screw_x()


def _collar_local(boss_l: float = SPIN_GAP + LID_T, shaft: float = 0.0, body_l: float = CLAMP_L,
                  screw_x: float = None, grip: float = 0.0) -> cq.Workplane:
    """THE COLLAR, along +X from 0: the body 0..CLAMP_L, the boss (`boss_l`) on to the race; split
    on +Y from the bore right out (body AND boss: a boss left whole is a closed ring round the
    thread and the screw could not pinch it), pinched by an M3 from +Z whose head sits inside the
    body. THE BORE IS THE COUPLER'S FORMED THREAD (user, 2026-11-14: "so it grips better").
    `shaft` > 0: THE COUPLER (user, 2026-11-16: "the same design as the collar except with an extra
    section for the motor shaft"): a Ø CPL_D section `shaft` long on -X, the body `body_l` long with
    its screw at `screw_x`, the motor's D bore from the coupler's end to `grip` and the thread on
    from there; the split and the flats run on through it all."""
    from cadkit.holes import teardrop_hole
    from .motor_coupler import _thread_socket
    from .motor_coupler import FORM_MAJOR_C
    L, Lb = body_l, boss_l
    out = cyl_x(COLLAR_D, L, 0.0)
    if Lb > 0:                                    # the boss: Ø BOSS_D, its tip on the race
        tip = min(BOSS_TIP, Lb)
        assert (RACE_IN_D - BOSS_BORE) / 2 >= COLLAR_WALL - 1e-9 and FORM_MAJOR_C < BOSS_BORE, "the boss tip's wall"
        out = out.union(cyl_x(RACE_IN_D, Lb, L))
        if Lb > tip:
            out = out.union(cyl_x(BOSS_D, Lb - tip, L))
    if shaft > 0:
        out = out.union(cyl_x(CPL_D, shaft, -shaft))
        # the step out to the clamp body a 45 deg cone, not a shelf: the coupler prints standing on
        # its motor end, and a flat step there is a 3.4 ceiling over air
        ch = (COLLAR_D - CPL_D) / 2
        assert ch <= shaft + 1e-9, "the cone runs past the shaft section"
        out = out.union(cq.Workplane("XY").add(cq.Solid.makeCone(
            CPL_D / 2, COLLAR_D / 2, ch, cq.Vector(-ch, 0, 0), cq.Vector(1, 0, 0))))
    out = out.cut(box_at(L + Lb + shaft + 2, COLLAR_D / 2 + 1.0, COLLAR_SPLIT,
                         x=(L + Lb - shaft) / 2, y=(COLLAR_D / 2 + 1.0) / 2, z=0.0))
    sy, sz = COLLAR_SCREW
    zi, (_, ins_l) = COLLAR_INS_Z, COL_INS
    # COLLAR_WALL ROUND EVERY HOLE: the cross-section's corners nearest the thread's
    # crests, and round the head's pocket and the insert out to the round, up to the flats
    w, R = COLLAR_WALL, COLLAR_D / 2
    wall = FORM_MAJOR_C / 2 + w
    hp = (M3_HEAD[0] + 0.5) / 2
    hs = COLLAR_SPLIT / 2
    ri = INS.insert_pocket_d(NUT, (0, 0, 1), COLLAR_A_UP) / 2       # the insert's pocket, as drawn
    z_top, z_bot = sz + M3_HEAD[1], -(zi + ins_l)                 # the flats: the head's top and
                                                                  # the insert's end flush
    assert math.hypot(sy - 1.7, hs) >= wall - 1e-6, "the clearance hole at the split"
    assert math.hypot(sy - hp, sz) >= wall - 1e-6, "the head's pocket"
    assert math.hypot(sy - ri, zi) >= wall - 1e-6, "the insert's pocket"
    assert sz - hs >= w and zi - hs >= w, "over and under the split"
    assert z_top - FORM_MAJOR_C / 2 >= w and -z_bot - FORM_MAJOR_C / 2 >= w, "the flats off the bore"
    assert math.hypot(sy + hp + w, z_top) <= R + 1e-6, "round the head's pocket, to its flat"
    assert math.hypot(sy + ri + w, -z_bot) <= R + 1e-6, "round the insert, to its flat"
    eng = COLLAR_M3_L - (sz + zi)
    assert 3.5 <= eng <= ins_l, (eng, "the screw's thread in the insert, its tip inside it")
    for zc, up in ((z_top, 1), (z_bot, -1)):                      # the flats, the body's whole length
        out = out.cut(box_at(L + shaft + 2, COLLAR_D + 2, R, x=(L - shaft) / 2, y=0.0,
                             z=zc + up * R / 2))
    # the head's pocket is a teardrop peaked +X (the print's up): it reaches r on -X and r*sqrt2
    # on +X, so centre THAT envelope, and both faces keep two beads
    xm = collar_screw_x() if screw_x is None else screw_x
    assert min(xm - hp, L - xm - hp * math.sqrt(2)) >= w - 1e-9, "the head's pocket walls"
    assert min(xm - ri, L - xm - ri * math.sqrt(2)) >= w - 1e-9, "the insert's pocket walls"
    # the insert's slide-in pocket (from the bottom flat), the clearance hole across the split, the
    # head's pocket (out through the top flat)
    out = out.cut(fitted_insert_cutter(INS, (xm, sy, -zi), (0.0, 0.0, -1.0), NUT, depth=ins_l + 1.0,
                                       print_up=COLLAR_A_UP, roof=False))   # out through the flat
    for d, z0, h in ((3.4, -zi - 0.01, zi + sz + 0.02), (M3_HEAD[0] + 0.5, sz, R)):
        out = out.cut(teardrop_hole(d, h, axis_point=(xm, sy, z0), axis_dir=(0, 0, 1),
                                    print_up=COLLAR_A_UP))
    # the thread last, UNCLEANED (as the coupler: a cleaned cut drops the ridges). The coupler's
    # cutter runs along +Y in its own frame; turned onto +X here.
    if shaft > 0:                                                 # the motor's D, before the thread
        out = out.cut(_d_bore_local(shaft, grip))
    if Lb > 0:                                    # the boss's bore smooth (BOSS_BORE > the thread's major)
        out = out.cut(cyl_x(BOSS_BORE, Lb + 1.0, L))
    th = _thread_socket(grip if shaft > 0 else -1.0, L + 1.0).rotate((0, 0, 0), (0, 0, 1), -90)
    return out.cut(th, clean=False, tol=1e-3)   # fuzzy: no zero-area sliver where a crest meets an end face (Bambu read it as 5 open edges)


# THE SCREW SPINNER (user, 2026-11-18: "a male plastic hex that has a C clamp to attach to the screw
# (same style as the collar)"; "just taking the collar, adding a bridge over the screw hole in the top
# and putting the hex on top"), driven by the user's 3/8 in hex socket to run each screw in at install.
# Collar A's body as it is and as it prints (-X on the bed, its pockets peaked +X), the screw in from
# the bed side; on its +X face a FLAT CAP bridging the bore, the screw's end bottoming on it; the hex
# straight on the cap. The cap's underside is RECESSED a little over the thread's crests, so no
# ridge ends on a face (touching, they left Bambu 10 open edges).
SPIN_HEX_AF = 9.55                                  # 3/8 in (9.525) across flats, standing: the
                                                    # user's fit coupon (hex_fit_38, 2026-11-18) -- 9.55
                                                    # "fits perfect" (the 1/4 lost its corners to the
                                                    # 0.8's 2.0 turn; 3/8 keeps ~0.4 of lock)
SPIN_HEX_L = 8.0                                    # engaged in the bit's socket (user, 2026-11-18)
SPIN_CAP_T = 2.4                                    # the cap over the recess: three beads' worth


def screw_spinner() -> cq.Workplane:
    """The jig in collar A's frame: the clamp body 0..CLAMP_L along +X, a flat cap over it, the hex."""
    from .motor_coupler import FORM_MAJOR_C
    L = CLAMP_L
    body = _collar_local(boss_l=0.0)
    bb = body.val().BoundingBox()
    rec_d, rec_h = FORM_MAJOR_C + 0.4, 0.6          # the recess over the thread's end: the bridge
    cap_t = rec_h + SPIN_CAP_T
    cap = (cyl_x(COLLAR_D, cap_t, L)
           .intersect(box_at(cap_t, bb.ylen, bb.zlen, x=L + cap_t / 2, y=bb.center.y, z=bb.center.z))
           .cut(cyl_x(rec_d, rec_h, L - 0.01)))
    x0 = L + cap_t
    hexs = (cq.Workplane("YZ", origin=(x0 - 0.01, 0, 0)).polygon(6, 2 * SPIN_HEX_AF / math.sqrt(3))
            .extrude(SPIN_HEX_L + 0.01)
            .rotate((0, 0, 0), (1, 0, 0), 30.0))      # a FLAT on +Y, where the split leaves: cut through
                                                       # a corner it left two 60 deg tips and a sliver
    out = body.union(cap).union(hexs)
    # the collar's SPLIT runs on up through the cap and the hex: closed over by them, the M3 could
    # not pinch the thread (the socket holds the split hex's shape)
    top = x0 + SPIN_HEX_L
    return out.cut(box_at(top - L + 1.0, COLLAR_D / 2 + 1.0, COLLAR_SPLIT,
                          x=(L - 0.5 + top + 0.5) / 2, y=(COLLAR_D / 2 + 1.0) / 2, z=0.0))


# THE COUPLER'S CLAMP (user, 2026-11-16: "as close to centered as possible while leaving sufficient
# clearance from the mount plate"): its screw at the coupler's middle, which pinches the D AND the
# screw's socket (1.5 past the joint), and the Ø COLLAR_D body run down toward the motor as far as the
# plate allows -- its 45 deg cone to Ø CPL_D at the coupler's end, so everything outside the plate's
# pilot hole (less SPIN_GAP) stands SPIN_GAP off the plate's face. Motor frame (y along the shaft).
_PILOT_R = (D.NEMA17_PILOT_D + 0.6) / 2                              # the mount's pilot hole
CPL_CONE = (COLLAR_D - CPL_D) / 2                                    # 3.4: the cone's length
PLATE_FACE_Y = -M_FACE + PLATE_T                                     # -3.5: the motor plate's back face


def cpl_layout(face_y: float = PLATE_FACE_Y) -> tuple:
    """(the body's start, the screw) along the shaft for a mount whose back face is at `face_y`
    (motor frame): the body as near the motor as that face allows, the screw at the coupler's
    middle unless the body starts too late for it (its head's pocket keeps COLLAR_WALL off the
    body's end). The instrument's plate: (-0.6, 5.5)."""
    body = max(CPL_X[0] + CPL_CONE,
               face_y + SPIN_GAP + (COLLAR_D / 2 - (_PILOT_R - SPIN_GAP)))
    hp = (M3_HEAD[0] + 0.5) / 2
    return body, max((CPL_X[0] + CPL_X[1]) / 2, body + hp + COLLAR_WALL)


def _cpl_loc(body_y: float) -> cq.Location:
    """The coupler's own frame (the collar's: axis +X from the body's start, split +Y, screw head
    +Z) -> the motor's (axis +Y from the pulley plane, the D's flat +Z): the split comes out on -Z,
    away from the flat, the head on -X."""
    return cq.Plane(origin=(0, body_y, 0), xDir=(0, 1, 0), normal=(-1, 0, 0)).location


def _to_motor(w: cq.Workplane, body_y: float) -> cq.Workplane:
    loc = _cpl_loc(body_y)
    return cq.Workplane("XY").add([v.moved(loc) for v in w.vals()])


def _d_bore_local(shaft: float, grip: float) -> cq.Workplane:
    body_y = CPL_GRIP - grip
    """src.motor_coupler's D bore (D_CLR, its corners at the nozzle's radius), from 1 past the
    coupler's end to the shaft's end (CPL_GRIP), in the coupler's own frame."""
    from . import motor_coupler as MC
    wp = cq.Workplane("XZ", origin=(0, CPL_GRIP, 0))
    dh, pts = MC._d_bore(wp, CPL_GRIP - CPL_X[0] + 1.0, CPL_X[0] - 1.0, CPL_GRIP, MC.D_CLR)
    loc = _cpl_loc(body_y).inverse
    return cq.Workplane("XY").add([v.moved(loc) for v in MC._round_y_edges(dh, pts).vals()])


def _coupler_body(boss_l: float, face_y: float = PLATE_FACE_Y) -> cq.Workplane:
    """The coupler in the motor frame, from CPL_X[0] to CPL_X[1] (+ boss_l), laid out for a mount
    whose back face is at face_y (cpl_layout)."""
    body_y, screw_y = cpl_layout(face_y)
    return _to_motor(_collar_local(boss_l=boss_l, shaft=body_y - CPL_X[0],
                                   body_l=CPL_X[1] - body_y, screw_x=screw_y - body_y,
                                   grip=CPL_GRIP - body_y), body_y)


def _collar_a(i: int) -> cq.Workplane:
    """BUILT ONCE (kept with no arguments: its key is its own code and dimensions, not where it
    stands) and placed: twenty collars, one formed-thread cut."""
    (c0, _), _ = x_collar_a()
    return kept(_collar_local).translate((c0, y_of(i), za(i)))


def _collar_b(i: int) -> cq.Workplane:
    """Collar A turned end for end about Z: its boss -X onto the race's +X face, split on -Y."""
    (_, c1), _ = x_collar_b()
    return kept(_collar_local).rotate((0, 0, 0), (0, 0, 1), 180).translate((c1, y_of(i), za(i)))


def _collar_m3(i: int, which: str) -> cq.Workplane:
    (c0, c1), _ = x_collar_a() if which == "a" else x_collar_b()
    sy, sz = COLLAR_SCREW
    sg = 1 if which == "a" else -1
    return _cap("m3", COLLAR_M3_L, (_collar_screw_xw(which), y_of(i) + sg * sy, za(i) + sz + M3_HEAD[1]),
                (0, 0, -1))


def _collar_ins(i: int, which: str) -> cq.Workplane:
    """The clamp's brass insert, under the split (both collars: collar B is A turned about Z, so
    only y changes side), its top on the pocket's floor."""
    (c0, c1), _ = x_collar_a() if which == "a" else x_collar_b()
    sy, _ = COLLAR_SCREW
    sg = 1 if which == "a" else -1
    return fitted_insert(INS, (_collar_screw_xw(which), y_of(i) + sg * sy, za(i) - COLLAR_INS_Z),
                         (0.0, 0.0, -1.0))


def _collar_a_ins(i: int) -> cq.Workplane:
    return _collar_ins(i, "a")


def _collar_b_ins(i: int) -> cq.Workplane:
    return _collar_ins(i, "b")


def _collar_a_m3(i: int) -> cq.Workplane:
    return _collar_m3(i, "a")


def _collar_b_m3(i: int) -> cq.Workplane:
    return _collar_m3(i, "b")


def _nut(i: int, t: float, bench: bool = False) -> cq.Workplane:
    """The round Tr8x2 flange nut, axis along -X: lip on the flange's +X face, boss behind; its
    holes NUT_CLOCK round (the bench's at 45/135/..: its M3 x 30s at HOLE_ANG["m3"])."""
    y, z, ft = y_of(i), za(i), x_ft(t)
    out = cyl_x(D.NUT_FLANGE_L, D.NUT_FLANGE_T, ft - D.NUT_FLANGE_T, y=y, z=z)
    out = out.union(cyl_x(D.NUT_LIP_D, D.NUT_LIP_L, ft, y=y, z=z))
    out = out.union(cyl_x(D.NUT_BOSS_D, D.NUT_H - D.NUT_FLANGE_T, ft - D.NUT_H, y=y, z=z))
    out = out.cut(cyl_x(D.SCREW_OD, 30, ft - 20, y=y, z=z))
    for a in (45.0, 135.0, 225.0, 315.0):
        dy, dz = at_ang(a + (0.0 if bench else NUT_CLOCK))
        out = out.cut(cyl_x(3.5, 10, ft - 5, y=y + dy, z=z + dz))
    if swap_bore is None:
        return out
    # its look: the Tr8x2 thread through it (crests on the screw's root + clearance), the rest as built
    return with_mesh(out, swap_bore(out, D.SCREW_OD, D.SCREW_PITCH, (ft, y, z), (1, 0, 0),
                                    flank_deg=15.0, minor=D.SCREW_OD - D.SCREW_PITCH,
                                    hand=D.SCREW_HAND))


def _ball_x(t: float) -> float:
    """The ball's centre, SEATED: hole up in the v4 pocket, on the load sheet (the string's pull)."""
    return x_yt(t) - KEY_LOAD_T - D.STRING_NUT_D / 2


MOTOR_FINISH = {}                                   # motor part -> its finish (motor_parts)


def _motor_frame(wp: cq.Workplane, i: int) -> cq.Workplane:
    """The motor's own frame (shaft +Y from the pulley plane, the D's flat +Z) -> string i's."""
    return (wp.rotate((0, 0, 0), (0, 1, 0), PLUG_DIR[i]).rotate((0, 0, 0), (0, 0, 1), -90)
            .translate((x_ref(i), y_of(i), za(i))))


def _cpl_shift(i: int) -> float:
    return CPL_SLACK if coupler_is_collar(i) else 0.0


def _coupler(i: int, face_y: float = PLATE_FACE_Y) -> cq.Workplane:
    """THE COLLAR WITH A SHAFT SECTION (_collar_local), in string i's motor frame (its D bore on the
    shaft's flat). On station 0 it is collar A as well: a boss through the lid onto the inner race,
    CPL_SLACK up the shaft."""
    boss = SPIN_GAP + LID_T if coupler_is_collar(i) else 0.0
    # built once per kind (kept on its own dimensions), then placed
    return _motor_frame(kept(_coupler_body, boss, face_y).translate((0, _cpl_shift(i), 0)), i)


def _coupler_clamp(i: int, k: str, face_y: float = PLATE_FACE_Y) -> cq.Workplane:
    """The coupler's clamp part `k` ("m3" or "insert"): the collar's M3 x 10 and slide-in insert, in
    the coupler's own frame, carried into string i's motor frame."""
    sy, sz = COLLAR_SCREW
    body_y, screw_y = cpl_layout(face_y)
    xm = screw_y - body_y
    if k == "m3":
        w = _cap("m3", COLLAR_M3_L, (xm, sy, sz + M3_HEAD[1]), (0, 0, -1))
    else:
        w = fitted_insert(INS, (xm, sy, -COLLAR_INS_Z), (0.0, 0.0, -1.0))
    return placed(w, lambda p: _motor_frame(_to_motor(p, body_y).translate((0, _cpl_shift(i), 0)), i))


def _motor(i: int) -> list:
    from . import components as C
    out = []
    # NO WRITE TO MOTOR_FINISH here (material_of fills it): a global this changed in place made
    # its own kept key move mid-build, so every motor rebuilt on every run
    for k, wp, _, _fin in C.motor_parts():
        w = (wp.rotate((0, 0, 0), (0, 1, 0), PLUG_DIR[i]).rotate((0, 0, 0), (0, 0, 1), -90)
             .translate((x_ref(i), y_of(i), za(i))))
        out.append((f"motor_{k}_{i}" if k else f"motor_{i}", w))
    return out


def _bend_parts() -> list:
    """Each string's two 688s: the bridge bearing and the bend bearing at its row. Their AXLES
    are the endplate's (endplate_axles): they run wall to wall, so they are sized by the body."""
    out = []
    for i in range(N):
        out.append((f"bend_brg_{i}", kept(_bend_brg, i)))
        out.append((f"bridge_brg_{i}", kept(_bridge_brg, i)))
    return out


def _bend_brg(i: int) -> cq.Workplane:
    return (ball_bearing(D.BRG688_OD, D.BRG688_ID, D.BRG688_W).rotate((0, 0, 0), (1, 0, 0), -90)
            .translate((X_BEND, y_of(i) - D.BRG688_W / 2, z_level(level(i)) + R)))


def _bridge_brg(i: int) -> cq.Workplane:
    from .helpers import ball_bearing_y
    return ball_bearing_y(D.BRIDGE_BEARING_OD, D.BRIDGE_AXLE_D + 0.3, D.BRIDGE_BEARING_W,
                          y_of(i) - D.BRIDGE_BEARING_W / 2, x=D.BRIDGE_AXLE_X, z=D.BRIDGE_BEARING_Z)


# (the CHEEKS and the separate COMB are gone: the ENDPLATE holds the axles. Kept for the
# bearings' clearances:)
COMB_CLR, COMB_RELIEF = 0.1, 0.5
RACE_D, SHIELD_D = 10.6, 17.0                       # 688 inner race OD (finger contact), relief to


def _tube_y(od, idd, y0, y1, zc):
    return (cyl_y(od, y1 - y0, y0, x=X_BEND, z=zc)
            .cut(cyl_y(idd, y1 - y0 + 2, y0 - 1, x=X_BEND, z=zc)))


def _anchor_y():
    """SIZED TO THE BODY (user, 2026-11-11): ANCHOR_CLR off its walls' inner faces."""
    y0, y1 = body_box()["inner"][1]
    return y0 + ANCHOR_CLR, y1 - ANCHOR_CLR


def _anchor_z():
    """Its bottom ANCHOR_CLR over the body's floor; its top ANCHOR_Z[1] (under the deck), or
    ANCHOR_CLR under the UI station where that hangs over the channel (its clamp, z -15.9)."""
    z0 = body_box()["inner"][2][0]
    top = min(ANCHOR_Z[1], body_box()["ui_bottom_at_anchor"] - ANCHOR_CLR)
    assert top - ANCHOR_T >= za(0) + SPRING_OD / 2 + 1.0, "the anchor's top fold onto row 0's springs"
    return z0 + ANCHOR_CLR, top


def _anchor_screw_z():
    """The ANCHOR_SCREW_N screws a side, evenly from under the top fold (a head's radius and 0.5
    off it) down to the bar's bottom less a tapped hole's margin."""
    z0, z1 = _anchor_z()
    hi = min(z1 - ANCHOR_T - M4_HEAD[0] / 2 - 0.5, BAR_Z[1] - 3.5)
    lo = max(z0 + ANCHOR_T + M4_HEAD[0] / 2 + 0.5, BAR_Z[0] + 3.5)
    n = ANCHOR_SCREW_N
    return tuple(round(hi - k * (hi - lo) / (n - 1), 2) for k in range(n))


def _anchor() -> cq.Workplane:
    from cadkit.holes import teardrop_hole
    x0, x1 = ANCHOR
    (y0, y1), (z0, z1), T, F = _anchor_y(), _anchor_z(), ANCHOR_T, ANCHOR_FL
    w = box_at(T, y1 - y0, z1 - z0, x=(x0 + x1) / 2, y=(y0 + y1) / 2, z=(z0 + z1) / 2)
    xf = x1 + F / 2                                  # the folds' middle, x
    for zc in (z1 - T / 2, z0 + T / 2):              # top and bottom: the channel (flaps of
        w = w.union(box_at(F, y1 - y0 - 2 * T, T, x=xf, y=(y0 + y1) / 2, z=zc))   # their own,
                                                     # between the end folds)
    for yc in (y1 - T / 2, y0 + T / 2):              # both ends: on the walls, screwed through
        w = w.union(box_at(F, T, z1 - z0, x=xf, y=yc, z=(z0 + z1) / 2))
        for zs in _anchor_screw_z():
            w = w.cut(teardrop_hole(ANCHOR_HOLE_D, T + 2, axis_point=(x1 + ANCHOR_SCREW_DX, yc - T / 2 - 1, zs),
                                    axis_dir=(0, 1, 0), print_up=(0, 0, 1),
                                    round_because="laser-cut 304 sheet, not printed"))
    sw, sl = ANCHOR_SLOT                              # the connector ribbon's slot, by the -Y end
    w = w.cut(cq.Workplane("YZ", origin=(x0 - 10, 0, 0))
              .center(y0 + ANCHOR_SLOT_EDGE + sw / 2, z0 + ANCHOR_SLOT_EDGE + sl / 2)
              .slot2D(sl, sw, 90).extrude(T + 20))
    for i in range(N):                               # the screw's hole, the two ties, and
        y, z = y_of(i), za(i)                        # the rod's way in
        w = w.cut(cyl_x(PLATE_HOLE_D, 20, x0 - 10, y=y, z=z))
        for k in rods_seated(i):
            ry, rz = rod_yz(k)
            w = w.cut(cyl_x(GUIDE_SEAT + 0.4, 20, x0 - 10, y=ry, z=rz))
        for dy, dz in tie_offsets(i):
            w = w.cut(cyl_x(3.5, 20, x0 - 10, y=y + dy, z=z + dz))   # the ties (M3)
    return w


def _anchor_screw_at():
    """[(y of the wall's inner face, sign toward the inside, x, z)] for every anchor screw."""
    b0, b1 = body_box()["inner"][1]
    x = ANCHOR[1] + ANCHOR_SCREW_DX
    return [(yw, sg, x, z) for yw, sg in ((b0, 1), (b1, -1)) for z in _anchor_screw_z()]


def _anchor_screws() -> list:
    """The M4 x 10 button heads: head on its spacer, into the wall and the bar; one part each."""
    return [_cap("m4", ANCHOR_SCREW_L, (x, yw + sg * (ANCHOR_SPACER_L + M4_HEAD[1]), z), (0, -sg, 0))
            for yw, sg, x, z in _anchor_screw_at()]


def string_pieces(i: int, t: float, drop: float = 0.0, nut: str = "flex") -> list:
    """String i's path for cadkit.mesh_parts.tube_path_mesh, as it runs: from its tail in the nut
    flex-clamp (_flex_pieces: under the datum, round its edge, over the insert's crown), over
    the bridge bearing (90 -> 0 deg), along to the bend axle and round it (0 -> -90 deg), out to the
    ball. Straight runs and true arcs, so the desktop tracer draws it exact (user, 2026-11-16:
    "infinitely smooth rather than segmented"). `drop` lowers the crown and the bridge, and
    nut="block" runs it over the v2 nut block instead (both the wood bench's: KH_DROP)."""
    g = D.STRING_GAUGE[i]
    y1 = y_of(i)
    rr = R + g / 2
    bx, bz = BR_C[0], BR_C[1] + drop
    zc = z_level(level(i)) + R
    top = (bx, y1, bz + rr)
    nut_pc = _flex_pieces(i, top, drop) if nut == "flex" else _nut_pieces(i, top, drop)
    return nut_pc + [
            ("arc", (bx, y1, bz), (0, 1, 0), top, 90.0),
            ("line", (bx + rr, y1, bz), (X_BEND + rr, y1, zc)),
            ("arc", (X_BEND, y1, zc), (0, 1, 0), (X_BEND + rr, y1, zc), 90.0),
            ("line", (X_BEND, y1, zc - rr), yaw_pt((_ball_x(t), y1, za(i)), i))]


def _nut_pieces(i: int, top, drop: float = 0.0) -> list:
    """The string at the nut block (nut_block_v2.string_pieces_local: over the crown, one wrap
    round the rod, the tail down into the window), in the world, in from the bridge's `top`."""
    from . import nut_block_v2 as NB2
    ox, oz = D.NUT_BLOCK_X, D.STRING_Z + drop
    W = lambda p: (p[0] + ox, p[1], p[2] + oz)             # noqa: E731
    out = []
    for pc in NB2.string_pieces_local(i, (top[0] - ox, top[2] - oz)):
        if pc[0] == "line":
            out.append(("line", W(pc[1]), W(pc[2])))
        elif pc[0] == "arc":
            out.append(("arc", W(pc[1]), pc[2], W(pc[3]), pc[4]))
        else:
            out.append(("helix", W(pc[1]), pc[2], W(pc[3])) + tuple(pc[4:]))
    out[0] = ("line", tuple(top), out[0][2])                 # the run in, from the bridge's lane
    return out


S_TAIL_WALL = 0.0                                   # the tail channels run out the edge (2026-11-22): the cut
                                                    # ends stop 0.3 inside the instrument's face


def _flex_pieces(i: int, top, drop: float = 0.0) -> list:
    """The string at the NUT FLEX-CLAMP (nut_flex_study), exact, in from the bridge's `top`: OVER
    THE INSERT'S CROWN (its top at z = 0, every gauge), the crossing tangent down to the datum's ground
    +X edge (RD), round under it, and along the datum's underside, pinched by the jaw, out -X to the
    tail, cut to lie in its TAIL CHANNEL (nut_endplate_study) 0.3 short of the channel's end wall."""
    from . import nut_block_v2 as NB2
    S = _NF
    g = D.STRING_GAUGE[i]
    y0 = D.nut_y(i)
    ox, oz = D.NUT_BLOCK_X, D.STRING_Z + drop
    P = lambda x, z: (x + ox, y0, z + oz)                     # noqa: E731
    xd1, zd = S.LAY["XD1"], S.LAY["ZD"]
    c1, r1 = (S.XC, -g - S.RC), S.RC + g / 2                  # the crown
    c2 = (xd1 - S.RD, zd + S.RD)                              # the datum's edge
    _, t1 = NB2._tangent_up((top[0] - ox, top[2] - oz), 0.0, c1, r1)
    _, p1, p2 = S.tangent(g, xd1, zd)
    a1 = math.degrees(math.atan2(t1[1] - c1[1], t1[0] - c1[0]))
    ap1 = math.degrees(math.atan2(p1[1] - c1[1], p1[0] - c1[0]))
    ap2 = math.degrees(math.atan2(p2[1] - c2[1], p2[0] - c2[0]))
    zb = zd - g / 2                                           # under the datum
    return [("line", tuple(top), P(*t1)),
            ("arc", P(*c1), (0.0, -1.0, 0.0), P(*t1), ap1 - a1),
            ("line", P(*p1), P(*p2)),
            ("arc", P(*c2), (0.0, 1.0, 0.0), P(*p2), ap2 + 90.0),
            ("line", P(c2[0], zb), P(S.X_BACK_NEW + S_TAIL_WALL + 0.3, zb))]


def _piece_points(pieces, n_arc: int = 6) -> list:
    """The pieces as a polyline (arcs in n_arc chords): the gate's proxy follows the look."""
    pts = []
    for pc in pieces:
        if pc[0] == "line":
            pts += [pc[1], pc[2]]
        else:
            c, ax, st, ang = pc[1], pc[2], pc[3], pc[4]
            sgn = -ax[1]                                       # (0,-1,0): angle up; (0,1,0): down
            a0 = math.atan2(st[2] - c[2], st[0] - c[0])
            r = math.hypot(st[2] - c[2], st[0] - c[0])
            for k in range(n_arc + 1):
                a = a0 + sgn * math.radians(ang) * k / n_arc
                pts.append((c[0] + r * math.cos(a), st[1], c[2] + r * math.sin(a)))
    out = []
    for p in pts:
        if not out or math.dist(out[-1], p) > 1e-3:
            out.append(p)
    return out


def with_string_look(proxy: cq.Workplane, i: int, t: float, drop: float = 0.0,
                     nut: str = "flex") -> cq.Workplane:
    """The string's proxy (the gates' solid, unchanged) with its exact look hung on it."""
    from cadkit.mesh_parts import tube_path_mesh, with_mesh
    return with_mesh(proxy, tube_path_mesh(string_pieces(i, t, drop, nut), D.STRING_GAUGE[i]))


def _string(i: int, t: float) -> cq.Workplane:
    g = D.STRING_GAUGE[i]
    y0, y1 = D.nut_y(i), y_of(i)
    zs = D.STRING_Z + g / 2
    rr = R + g / 2
    bx = (BR_C[0], y1, BR_C[1] + rr)                 # the clamp's path, tail first, to the crown
    pts = list(reversed(_piece_points(_flex_pieces(i, bx))))[:-1] + [(BR_C[0], y1, zs)]
    for k in range(1, 7):                            # over the bridge, 90 -> 0 deg
        a = math.pi / 2 * (1 - k / 6)
        pts.append((BR_C[0] + rr * math.cos(a), y1, BR_C[1] + rr * math.sin(a)))
    zc = z_level(level(i)) + R
    for k in range(0, 7):                            # round the bend, 0 -> -90 deg
        a = -math.pi / 2 * k / 6
        pts.append((X_BEND + rr * math.cos(a), y1, zc + rr * math.sin(a)))
    pts.append(yaw_pt((_ball_x(t), y1, za(i)), i))
    out = None
    for a, b in zip(pts, pts[1:]):
        if math.dist(a, b) > 1e-3:
            s = _seg(a, b, g)
            out = s if out is None else out.union(s)
    return with_string_look(out, i, t)


def _mplate(i: int) -> cq.Workplane:
    """The motor's plate: pilot and the four M3s. At the +X-most station (SLOT_STATIONS) every
    hole is 1.2 oversize -- slotted every way, +-0.6 -- so the motor lines up on its short screw
    (held at both ends: the anchor's 688s and the motor's own bearings) before it is tightened."""
    y, z, xr = y_of(i), za(i), x_ref(i)
    extra = 1.2 if STATION[i] in SLOT_STATIONS else 0.0
    x0 = xr - M_FACE
    out = box_at(PLATE_T, D.MOTOR_SQ, D.MOTOR_SQ, x=x0 + PLATE_T / 2, y=y, z=z)
    for sy in (1, -1):                                       # the screws' bosses (MPLATE_BOSS)
        for sz in (1, -1):
            out = out.union(cyl_x(MPLATE_BOSS_D + extra, MPLATE_BOSS + 0.01, x0 + PLATE_T - 0.01,
                                  y=y + sy * NEMA17_HOLES / 2, z=z + sz * NEMA17_HOLES / 2))
    out = out.cut(cyl_x(D.NEMA17_PILOT_D + 0.6 + extra, 10, x0 - 1, y=y, z=z))
    for sy in (1, -1):
        for sz in (1, -1):
            out = out.cut(cyl_x(M3H.CLR_PRINTED_D + extra, 10 + MPLATE_BOSS, x0 - 1,
                                y=y + sy * NEMA17_HOLES / 2, z=z + sz * NEMA17_HOLES / 2))
    return out


def _keyplate_at(i: int, t: float) -> cq.Workplane:
    return key_sheet(0).translate((x_yt(t), y_of(i), za(i)))


def _keyseat_at(i: int, t: float) -> cq.Workplane:
    return key_sheet(1).translate((x_yt(t), y_of(i), za(i)))


def _ball(i: int, t: float) -> cq.Workplane:
    """Seated HOLE UP (keyhole v4): its cylinder axis along Z, the Ø across the slit."""
    return cyl_z(D.STRING_NUT_D, D.STRING_NUT_L, za(i) - D.STRING_NUT_L / 2, x=_ball_x(t), y=y_of(i))


# THE NEW RODS (shared guide rods) ARE LIKE THE REST (user, 2026-11-24: "all the guide rods be the same
# length and be supported in a similar manner"): ROD_L, seated in the endplate, through the anchor
# plate into a seat on string i's plug and capped by string i's housing (strings 8-10: the string
# whose collar hooks it).


def _rod(i: int):
    """String i's guide rod; strings 8-10 also the NEW rod their collar hooks (two pieces)."""
    own = cyl_x(GUIDE_D, ROD_L, ROD_END, y=rod_yz(i)[0], z=rod_yz(i)[1])
    if i + SHARE_NB < N:
        return own
    ry, rz = rod_yz(i + SHARE_NB)
    return [own, cyl_x(GUIDE_D, ROD_L, ROD_END, y=ry, z=rz)]


# THE SCREW'S MOTOR END sits SCREW_END_MARGIN past where the coupler first grips (SCREW_X0): the tip is
# set by the spring as built (screw_tip), so a spring cut a little short moves the end -X, toward the
# motor shaft's -- the margin takes most of one coil's 2.3. The coupler still grips 8 of thread.
SCREW_END_MARGIN = 2.5


def screw_x0(i: int) -> float:
    """String i's screw, its motor end along x: the length to cut it is screw_tip(i) - screw_x0(i)."""
    return x_ref(i) + SCREW_X0 + _cpl_shift(i) + SCREW_END_MARGIN


def _screw_at(i: int) -> cq.Workplane:
    return _screw(i, screw_x0(i), screw_tip(i))


def _brg(i: int) -> cq.Workplane:
    return (ball_bearing(D.BRG688_OD, D.BRG688_ID, D.BRG688_W)
            .rotate((0, 0, 0), (0, 1, 0), 90).translate((x_brg()[0], y_of(i), za(i))))


def _cpl_m3(i: int) -> cq.Workplane:
    return _coupler_clamp(i, "m3")


def _cpl_insert(i: int) -> cq.Workplane:
    return _coupler_clamp(i, "insert")


# String i's parts: (name, builder, whether it moves with travel t). EACH IS KEPT ON ITS OWN
# (user, 2026-11-12: "Why aren't we caching everything separately?"): an edit to one part's code
# rebuilds that part only -- the coil springs and the threaded screws (most of the build time)
# are not redone for a collar or a plug change, and parts that do not move with travel are built
# once for every t.
_STRING_PARTS = (
    ("yoke", _yoke, True), ("keyplate", _keyplate_at, True), ("keyseat", _keyseat_at, True),
    ("ball", _ball, True),
    ("nut", _nut, True), ("collar", _collar, True), ("m3", _m3s, True),
    ("col_ins", _collar_inserts, True),
    ("spring", _spring, True), ("plug", _anchor_plug, False),
    ("rod", _rod, False), ("screw", _screw_at, False), ("coupler", _coupler, False),
    ("cpl_m3", _cpl_m3, False), ("cpl_insert", _cpl_insert, False),
    ("housing", _housing, False), ("hb", _housing_bolts, False),
    ("insert", _inserts, False), ("collar_a", _collar_a, False),
    ("ca_m3", _collar_a_m3, False), ("collar_b", _collar_b, False),
    ("cb_m3", _collar_b_m3, False), ("ca_ins", _collar_a_ins, False),
    ("cb_ins", _collar_b_ins, False), ("lid", _lid, False), ("tie_spacer", _tie_spacers, False),
    ("brg", _brg, False), ("mplate", _mplate, False),
)


# MESH-ONLY parts (cadkit.mesh_parts): made in milliseconds, so never kept (a kept round trip
# would drop the mesh hung on them)
_MESH_ONLY = {"screw", "spring"}
# the parts that ride the nut AS ONE RIGID BODY: built once, at t = 0, and moved along x to t
# (2026-11-15: the gate's three t's, and every view at another t, read one build of each)
_RIGID = {"yoke", "keyplate", "keyseat", "ball", "nut", "collar", "m3", "col_ins"}


# the parts the WOOD BENCH draws its own way (bench=True: its screws, THE WOOD BENCH'S STACK)
_BENCHED = {"yoke", "collar", "m3", "col_ins", "nut", "plug", "hb", "insert", "lid"}


def string_parts(i: int, t: float, raw: bool = False, bench: bool = False) -> list:
    """String i's drive, drawn along -X at (y_of(i), za(i)), yawed into place: each part kept.
    raw: the plug before its anchor clearance (body_box's measure; see _anchor_plug). bench: the
    wood bench's stack and plug (THE WOOD BENCH'S STACK) -- True for every _BENCHED part, or a set of
    names: only those (the dual-rod bench keeps the bench's ties and takes the instrument's stack)."""
    out = []
    for nm, make, moves in _STRING_PARTS:
        bx = (True,) if bench and nm in _BENCHED and (bench is True or nm in bench) else ()
        if raw and make is _anchor_plug:
            make = _anchor_plug_raw
        if nm in ("collar_a", "ca_m3", "ca_ins") and coupler_is_collar(i):
            continue                                # the coupler is its collar A
        if nm in _MESH_ONLY:
            w = make(i, t) if moves else make(i)
        elif moves and nm in _RIGID:
            dx = x_ft(t) - x_ft(0.0)
            w = kept(make, i, 0.0, *bx)
            if dx and w is not None:
                mv = lambda p: placed(p, lambda q: q.translate((dx, 0.0, 0.0)))   # noqa: E731
                w = [mv(p) for p in w] if isinstance(w, (list, tuple)) else mv(w)
        else:
            w = kept(make, i, *((t,) if moves else ()), *bx)
        if w is None:                               # a part this variant has not got
            continue
        if isinstance(w, (list, tuple)):            # several pieces: ONE PART EACH (user, 2026-11-17)
            out += [(f"{nm}_{k}_{i}", yaw(p, i)) for k, p in enumerate(w)]
        else:
            out.append((f"{nm}_{i}", yaw(w, i)))
    out += [(nm, yaw(w, i)) for nm, w in kept(_motor, i)]
    out.append((f"string_{i}", kept(_string, i, t)))
    return out


# -- THE UI STATION (user, 2026-11-11) ---------------------------------------------------------
# The lead's station (src.ui_panel) as it is -- the display at the same X off the bridge bearings,
# the joystick and the power button either side as close as they go -- but moved +Y until the
# display module's +Y edge TOUCHES THE FRET BORDER (as far toward the centre as it can go), so
# the body grows -Y for it as little as possible. The whole station moves together, by ui_parts()[1].
def _ui_src() -> str:
    """A VALUE KEY for the station's cached parts: kept cannot see ui_panel through the import
    inside _ui_moved, so a change there (the clamp's near bar cut back for the brain board,
    2026-11-29) left the old clamp in the store and the overlap gate red on a part that no
    longer existed (2026-11-30). The key is the text of what the station is drawn from."""
    import hashlib
    root = _Path(__file__).resolve().parent
    h = hashlib.sha1()
    for f in (root / "ui_panel.py", root / "deck_layout.py", root / "board_geom.py",
              root.parent / "elec" / "geom" / "ui_board.geom.json"):
        h.update(f.read_bytes())
    return h.hexdigest()


def _ui_moved(_src: str = ""):
    from . import ui_panel as U
    parts = U.parts()
    ymax = dict(parts)["ui_display"].val().BoundingBox().ymax
    dy = U.fret_border_y() - ymax
    return [(nm, w.translate((0.0, dy, 0.0))) for nm, w in parts], dy


@_lru_cache(maxsize=None)
def ui_parts() -> tuple:
    parts, dy = kept(_ui_moved, _ui_src())
    return tuple((nm, w) for nm, w in parts), dy


# -- THE BODY (user, 2026-11-11): a hollow box, no roof, opaque PETG-GF like the lead's ----------------------------------------
# Its +X, +-Y and floor are the drive's and the UI's extents (the strings and the anchor plate
# left out: the plate is SIZED TO the body) plus BODY_CLR; its -X end is the nut block's, so the
# body holds the scale length and the nut. Its walls stand to the deck's top.
# The -X end is THE NUT FLEX-CLAMP ENDPLATE (user, 2026-11-22: "consider the new nut endplate as a
# pass ... promote it"; the v2 keyhead is gone, git history has it): src/test/nut_endplate_study.py
# round the steel of nut_flex_study.py (datum, floor, head plate, inserts, shoes, disc stacks,
# standoffs). Its bed face is nut_flex_study.X_BACK_NEW, read live.
from .test import nut_flex_study as _NF
NUT_BLOCK_X0 = D.NUT_BLOCK_X + _NF.X_BACK_NEW
BODY_CLR = 2.0                                      # inside the walls and ends
FLOOR_CLR = 0.5                                     # the floor under the lowest motor (user, 2026-11-12:
                                                    # the motors hang on their plates; the floor never
                                                    # touches them, but no more gap than print tolerance)
BODY_END_WALL = D.WALL_THICKNESS                    # 10.4: only the body box's X ends (the endplates are the real ends)
# THE LEVERS' COMB IN THE FLOOR (user, 2026-12-17: "Update the chassis to add the mortises"): src.lever_v2's slots, cut
# up into the underside and running the body's WHOLE LENGTH along X, open at both ends, so they are in every
# section's layers and a unit slides to any x. LEVER_COMB sites JOINT_PITCH apart across Y (lever_comb_y), hooks
# toward the player (-Y), each with its land's scoop for a lock screw. The floor is the slot and two beads over it.
# A UNIT GOES IN FROM THE -X END: "to install or swap Y position the user will need to remove the -x endplate and
# body adapters" (the adapters hang under the floor's corners, across a unit's way in).
from . import lever_v2 as _LV
BODY_FLOOR = _LV.JOINT_H + 2 * D.BEAD               # 5.6 (was 4.8, before the comb)


def _compound(nm, w):
    # a part of several solids (a pair of bolts) goes as ONE compound: the view and the export
    # take a part's first solid only
    if len(w.solids().vals()) <= 1:
        return (nm, w)
    out = cq.Workplane("XY").add(cq.Compound.makeCompound(w.solids().vals()))
    look = getattr(w, "_cadkit_mesh", None)          # a hung look (cadkit.mesh_parts): same frame
    if look is not None:
        out._cadkit_mesh = look
    return (nm, out)


def _drive(t: float, raw: bool = False) -> list:
    """Every part but the anchor plate and its bolts, the UI, the ghosts and the body.
    KEPT PART BY PART (user, 2026-11-11: "changing the chassis shouldn't rebuild the items inside
    it"; 2026-11-12: every showable part its own entry): each part is read back from cadkit's
    store until something IT reads changes."""
    out = []
    for i in range(N):
        out += string_parts(i, t, raw)              # each part kept on its own (_STRING_PARTS)
    out += _bend_parts()
    return [_compound(nm, w) for nm, w in out]


def _extents(drive, ui, pick):
    """(lo, hi, ui_bottom_at_anchor): the drive's, the pickup's and the UI's extents, plain
    numbers -- KEPT, so a body change costs no re-measuring (406 optimal boxes, ~11 s). The
    parts come in as ARGUMENTS, kept results named by where they came from: the key is cheap."""
    lo, hi = [1e9] * 3, [-1e9] * 3
    for w in drive + pick + ui:
        bb = w.val().BoundingBox()
        for k, (a, b) in enumerate(((bb.xmin, bb.xmax), (bb.ymin, bb.ymax), (bb.zmin, bb.zmax))):
            lo[k], hi[k] = min(lo[k], a), max(hi[k], b)
    ax0, ax1 = ANCHOR[0], ANCHOR[1] + ANCHOR_FL
    zs = [bb.zmin for bb in (w.val().BoundingBox() for w in ui) if bb.xmax > ax0 and bb.xmin < ax1]
    return lo, hi, min(zs, default=ANCHOR_Z[1] + 1.0)


@_lru_cache(maxsize=None)
def body_box() -> dict:
    """{"inner"/"outer": ((x0, x1), (y0, y1), (z0, z1)), "ui_bottom_at_anchor": z}."""
    from .deck_layout import DECK_UNDER
    from .deck_layout import ghosts as _ghosts
    pick = [w for nm, w in _ghosts(y_hi=RAIL_HI) if nm == "ghost_pickup"]
    drive = [w for nm, w in _drive(T_OPEN, raw=True) if not nm.startswith("string")]
    lo, hi, ui_bottom = kept(_extents, drive, [w for _, w in ui_parts()[0]], pick)
    top = DECK_UNDER + 9.6                          # the deck's top: the walls' top
    inner = ((NUT_BLOCK_X0 + BODY_END_WALL, hi[0] + BODY_CLR), (lo[1] - BODY_CLR, hi[1] + BODY_CLR),
             (lo[2] - FLOOR_CLR, top))
    outer = ((NUT_BLOCK_X0, inner[0][1] + BODY_END_WALL),
             (inner[1][0] - BODY_WALL, inner[1][1] + BODY_WALL), (inner[2][0] - BODY_FLOOR, top))
    return dict(inner=inner, outer=outer, ui_bottom_at_anchor=ui_bottom)


# THE WALL BARS (user, 2026-11-12): a 1/4 x 3-1/2 in A-36 flat bar in each side wall, its 3-1/2
# standing in Z. The usable height runs from the lowest motor's bottom to the strings' top less
# 20 (103.6): the bar sits at its top, under a two-bead skin and its clearance. Steel, not
# aluminium: the bars set the length the strings are stretched over, and steel expands with
# them (aluminium would drift ~3-4 cents/degC).
# THE CLAMP (user, 2026-11-12): each endplate screws to the bars' ends, four M3s along X into
# holes drilled and tapped in the bar ends (+Z+Y, -Z+Y, +Z-Y, -Z-Y; a printed drill jig puts them
# dead centre), M3 x 16 through a Ø9 washer (DIN 9021 M3: ~9 MPa on the plastic at 0.5 kN, a
# level PETG-GF holds without creeping off), reached down a tunnel from the +X end. The bars STOP SHORT of the endplate's wall (EP_GAP), so the
# screws pull the endplate onto the walls' ends and squeeze the sections together; the bar end
# only locates in a shallow POCKET. Sizes from the load (memory endplate-bar-clamp): pocket 5
# (locating only), wall 8 (bending over the bar's width), the counterbore over it for the head
# and washer.
# HOT-ROLLED BAR, CUT TO LENGTH (user, 2026-11-24, frugal: "Let's go with the cheaper option and
# redo the instrument walls to fit the extra .35mm. Also should redo our clamp plan to handle the
# 1.6mm accuracy"; confirmed 2026-12-02 over JLCCNC's 6 mm sheet, whose thickness tolerance they do
# not publish): Metals Depot F214312, 1/4 x 3-1/2 A-36, sawn to length by them at +-1/16 in; we
# drill the anchor's holes and the end holes. The mill's tolerances are carried, not hoped away
# (ASTM A6 bar-size flats, the conservative side -- measure the delivered bars):
#   thickness +-0.30 (BAR_T_OVER: the channel takes the thickest),
#   width +1/16 / -1/32 (BAR_H_OVER: the bar SITS ON ITS CHANNEL'S FLOOR, the overrun rises into
#     a taller channel; the bar is drawn BAR_H_OVER lower so the channel's roof stays put),
#   cut length +-1/16 (BAR_L_TOL: see kh_x -- the nut end takes it all).
BAR_T, BAR_H = 25.4 / 4, 25.4 * 3.5                  # 6.35 across Y, 88.9 in Z, nominal
BAR_T_OVER, BAR_H_OVER, BAR_L_TOL = 0.30, 25.4 / 16, 25.4 / 16
BAR_CLR, BAR_SKIN = 0.2, 2 * D.BEAD
# THE SIDE WALLS are the bar's channel and a SKIN each side of it, in whole beads (user, 2026-12-02:
# the 2.0 skins were the old 10.4 wall less the channel, not a choice; start at two beads, 1.6, for
# the width, and go to three, 2.4, if a 1.6 skin does not print true over the section's height)
WALL_SKIN = 2 * D.BEAD
BODY_WALL = BAR_T + BAR_T_OVER + 2 * BAR_CLR + 2 * WALL_SKIN   # 10.25 (was 10.4): round the thickest bar
STRING_TOP = D.STRING_Z + 1.9 / 2                    # the heaviest string's top
# THE BARS' HEIGHT (2026-12-02): the channel's roof BAR_SKIN under the DECK GROOVE (was: 20 under the
# strings' top). Printed along X the groove is nozzle-made and deeper (deck_layout.deck_groove), so
# the bars come down under it; the floor has room. DECK_SEAT is deck_v2.PZ, the walls' tops.
from . import deck_layout as _DL
DECK_SEAT = D.DECK_TOP_Z - 3 * D.BEAD
BAR_ROOF = DECK_SEAT - _DL.deck_groove()[1] - BAR_SKIN        # the channel's roof
BAR_Z = (BAR_ROOF - BAR_CLR - BAR_H_OVER - BAR_H, BAR_ROOF - BAR_CLR - BAR_H_OVER)
EP_POCKET, EP_GAP, EP_WALL = 5.0, 1.0, 8.0
# ISO 7089 / DIN 125-A M3 washer (user, 2026-11-12: the Ø9 DIN 9021 left a razor edge; the head
# is 2.45 from the wall's outer face, so a washer may reach 0.85 past it and keep 1.6 of wall)
EP_WASHER = (7.0, 0.5)                               # OD, thickness
EP_TUNNEL = 7.2                                      # the screw's way in from the +X end (as printed,
                                                     # fit=True): 0.1 a side over the washer, 1.6 wall
EP_M3_CLR = M3H.CLR_PRINTED_D                       # 3.7: printed round (along EP_UP)
EP_SCREW_Z = (BAR_Z[0] + BAR_H - 8.0, BAR_Z[0] + 5.5)  # the two screws in each bar end, both set off
                                                     # the bar's BOTTOM edge (it sits on it; a wide
                                                     # bar's extra is all above) (the low one
                                                     # 5.5 up: its tunnel then clears row c's axle)


def bar_y() -> tuple:
    """Each wall bar's centre y (the -Y wall's, the +Y wall's): the middle of its wall."""
    (_, _), (y0, y1), _ = body_box()["outer"]
    return y0 + BODY_WALL / 2, y1 - BODY_WALL / 2


def ep_x() -> dict:
    """Along X from the JOINT (x_j: the walls' and the rod plate's -X face) to the +X END: the
    bar's pocket, its end (the gap after it), the BACK WALL the screws pull on, and the end."""
    x_j = ROD_PLATE[0]
    bar_end = x_j + EP_POCKET
    wall0 = bar_end + EP_GAP
    # the +X end (the fingers' tips) flush with the outside of the heaviest gauge the instrument
    # takes where it drops off the bearings (user, 2026-11-12: no more than that)
    x_end = X_BEND + R + D.STRING_GAUGE_MAX
    # the screw heads FLUSH with the +X end (user, 2026-11-12): the back wall runs on to the
    # washer under the head, so it is EP_WALL at least (the 8 the load needs) and usually more
    wall1 = x_end - EP_WASHER[1] - M3H.HEAD_H
    assert wall1 - wall0 >= EP_WALL, "the back wall is thinner than the load needs"
    return dict(x_j=x_j, bar_end=bar_end, wall0=wall0, wall1=wall1, x_end=x_end)


def kh_x() -> dict:
    """The -X (nut) endplate's clamp, mirrored from ep_x: from its bed face (x0) the head
    recesses (washer + head, flush), the BACK WALL the screws pull on, the gap, the bar's pocket,
    and the JOINT (x_kj) where the walls and floor end. Its THIN BAND is only what the load needs:
    an EP_WALL back wall (nut_endplate_study, user 2026-11-20).

    THE CUT LENGTH'S +-1/16 (2026-11-24): the bar is held along X by the anchor's screws, and their
    holes are drilled from its +X END (the jig butts that end), so the +X gap is always EP_GAP and
    the nut end carries the whole tolerance. The bar is ordered at bar_order_l (whole 1/16 in, the
    longest that, cut 1/16 long, still stops EP_GAP short of this back wall); bar_x0 is the
    nominal end, bar_x0_long / _short the extremes. The pocket is EP_POCKET past the nominal end, so
    the shortest bar still sits EP_POCKET - BAR_L_TOL in it (locating only: the wall channel holds
    the bar along its length)."""
    x0 = NUT_BLOCK_X0
    wall1 = x0 + EP_WASHER[1] + M3H.HEAD_H
    wall0 = wall1 + EP_WALL
    bar_x0 = ep_x()["bar_end"] - bar_order_l()
    return dict(x0=x0, wall1=wall1, wall0=wall0, bar_x0=bar_x0, bar_x0_long=bar_x0 - BAR_L_TOL,
                bar_x0_short=bar_x0 + BAR_L_TOL, x_kj=bar_x0 + EP_POCKET)


def bar_order_l() -> float:
    """The length to order (whole 1/16 in): the longest whose +1/16 still leaves EP_GAP to the nut
    endplate's back wall."""
    wall0 = NUT_BLOCK_X0 + EP_WASHER[1] + M3H.HEAD_H + EP_WALL
    room = ep_x()["bar_end"] - (wall0 + EP_GAP) - BAR_L_TOL
    return math.floor(room / (25.4 / 16) + 1e-9) * (25.4 / 16)


# McMaster 18-8 M3 SHCS stock lengths (91292A: 20, 22, 25, 30 read 2026-11-12) and the thread in the
# bar: 1.5 d -- in steel that already outlasts the screw, and every mm more is drilling and
# tapping the bar end (user, 2026-11-12: only as deep as a firm, lasting grip needs); the tapped
# hole goes EP_TAP_EXTRA past the tip
M3_STOCK = (16.0, 20.0, 22.0, 25.0, 30.0, 35.0, 40.0)
EP_ENGAGE, EP_TAP_EXTRA = 1.5 * 3.0, 2.0


def bar_screw_len(end: int = 1) -> float:
    """The shortest stock M3 that, head flush with the end, reaches EP_ENGAGE into the bar
    (end 1: the +X endplate's; -1: the nut endplate's)."""
    if end > 0:
        e = ep_x()
        need = e["wall1"] - e["bar_end"] + EP_ENGAGE
    else:
        k = kh_x()
        need = k["bar_x0_short"] - k["wall1"] + EP_ENGAGE   # the shortest bar: the end furthest
    return min(L for L in M3_STOCK if L >= need)


def _bar_box(yc: float, x0: float, x1: float, grow: float = 0.0) -> cq.Workplane:
    z0, z1 = BAR_Z[0] - grow, BAR_Z[1] + grow
    return box_at(x1 - x0, BAR_T + 2 * grow, z1 - z0, x=(x0 + x1) / 2, y=yc, z=(z0 + z1) / 2)


def bar_channel(yc: float, x0: float, x1: float) -> cq.Workplane:
    """The printed channel round a wall bar: BAR_CLR round the THICKEST and WIDEST bar the mill
    sends, its floor BAR_CLR under the bar's bottom (the bar sits there), the width's overrun all
    above."""
    t = BAR_T + BAR_T_OVER + 2 * BAR_CLR
    z0, z1 = BAR_Z[0] - BAR_CLR, BAR_Z[1] + BAR_H_OVER + BAR_CLR
    return box_at(x1 - x0, t, z1 - z0, x=(x0 + x1) / 2, y=yc, z=(z0 + z1) / 2)


def _wall_bars() -> list:
    return [(f"wall_bar_{k}", kept(_wall_bar, k)) for k in range(2)]


def wall_bar_blank(k: int = 0) -> cq.Workplane:
    """The wall bar as we drill it (user 2026-11-24, confirmed 2026-12-02: Metals Depot 1/4 x 3-1/2
    hot-rolled A-36, cut to bar_order_l): the anchor's M4 tap-drill holes through the face, set off
    the +X END and the BOTTOM edge by a drill jig. The end holes are drilled too."""
    x0, x1, yc = kh_x()["bar_x0"], ep_x()["bar_end"], bar_y()[k]
    b = _bar_box(yc, x0, x1)
    for zp in _anchor_screw_z():                     # the anchor's screws: tapped M4 through
        b = b.cut(cyl_y(3.3, BAR_T + 2, yc - BAR_T / 2 - 1, x=ANCHOR[1] + ANCHOR_SCREW_DX, z=zp))
    return b


def _wall_bar(k: int) -> cq.Workplane:
    """Bar k (0: -Y, 1: +Y): the laser-cut blank plus the two tapped M3 holes in each end (drawn
    as the tap drill), drilled by us."""
    x0 = kh_x()["bar_x0"]                            # in the nut endplate's pocket
    x1 = ep_x()["bar_end"]
    yc = bar_y()[k]
    b = wall_bar_blank(k)
    for zc in EP_SCREW_Z:
        depth = bar_screw_len() - (ep_x()["wall1"] - x1) + EP_TAP_EXTRA
        b = b.cut(cyl_x(2.5, depth, x1 - depth, y=yc, z=zc))
        # the nut end: as deep as the screw reaches into the LONGEST bar (its end the closest)
        depth = bar_screw_len(-1) - (kh_x()["bar_x0_long"] - kh_x()["wall1"]) + EP_TAP_EXTRA
        b = b.cut(cyl_x(2.5, depth, x0, y=yc, z=zc))
    return b


def _bar_screws() -> list:
    """The four M3 SHCS (bar_screw_len) and their washers: through the back wall into the bar
    ends, the head on its washer flush with the +X end."""
    e = ep_x()
    out = []
    for yc in bar_y():
        for zc in EP_SCREW_Z:
            top = e["wall1"] + EP_WASHER[1] + M3H.HEAD_H
            out.append(_cap("m3", bar_screw_len(), (top, yc, zc), (-1, 0, 0)))
    return out


def _bar_washers() -> list:
    """The bar screws' washers (EP_WASHER), one part each, on the wall's +X face."""
    e = ep_x()
    return [cyl_x(EP_WASHER[0], EP_WASHER[1], e["wall1"], y=yc, z=zc)
            .cut(cyl_x(3.2, EP_WASHER[1] + 1, e["wall1"] - 0.5, y=yc, z=zc))
            for yc in bar_y() for zc in EP_SCREW_Z]


# THE WI-FI ANTENNA'S MOUNT (lead, 2026-11-23; brenner's spot, src.antenna): the SC0480 kit's dipole
# lies INSIDE the body (user: nothing sticks out), along -X from its base at src.antenna.BASE in the
# floor's -Y bay beside motor 8; tools/check_antenna.py gates its 15 mm to metal and 10 to copper.
# Everything here is READ from src.antenna, so the mount follows the dipole wherever it is put.
#   TAB    a tombstone standing up off the floor, its -X face at BOSS_X, PANEL_T thick, carrying
#          the kit's D-hole (Ø6.5, one flat 6.0 across -- the bulkhead's thread is keyed by it, so
#          the nut tightens with no spanner on the hex) on the dipole's axis; round over the axis,
#          ANT_TAB_R = the nut's corners + two beads. Hex + toothed washer +X, nut -X.
#   CLIP   one saddle ANT_CLIP_FROM_TIP from the tip, so a stomp cannot wag the dipole: a Ø8 bore
#          (ANT_CLIP_CLR over the body) open on top to ANT_SNAP_W, a 45 deg lead-in over that.
# PRINTED with the body, ALONG X (-X -> +X), in the middle of a section (user, 2026-12-02: every
# section the same way): the tab's -X face is a ceiling there, so it is SQUARE (to its top,
# ANT_TAB_R over the axis) and BRIDGES between two CHEEKS, one each side ANT_CHEEK[0] off the axis,
# that lean 45 deg back down to the floor on its -X side. The cheeks stand clear of the nut: a nut
# driver (S8, ~13 across) goes on it along the axis before the dipole does. The D-hole lies along
# the build (its profile in the layers), so it needs no bridge of its own.
ANT_TAB_R = 9.24 / 2 + 2 * D.BEAD                 # the nut's corners (S8) + two beads round them
ANT_CHEEK = (8.0, 2 * D.BEAD)                     # the cheeks: inner face off the axis (y), thick
ANT_CLIP_FROM_TIP = 26.5                          # the saddle's centre from the dipole's tip (lead: x ~ -320)
ANT_CLIP_L = 8.0                                  # its length along the dipole
ANT_CLIP_CLR = 0.2                                # its bore over the dipole's Ø8
ANT_SNAP_W = 7.2                                  # its mouth: the Ø8 jacket squeezes through
ANT_LEAD = 0.8                                    # the mouth's 45 deg lead-in


def _x_post(cx: float, cy: float, d: float, z0: float, z1: float) -> cq.Workplane:
    """A round post Ø d at (cx, cy) up from z0 to z1, PRINTABLE BUILT -X -> +X: its -X half is a
    45 deg ramp, d wide, from its top's -X edge down to z0 (it reaches z1 - z0 past the post there)."""
    h = z1 - z0
    post = cq.Workplane("XY", origin=(cx, cy, z0 - 0.01)).circle(d / 2).extrude(h + 0.01)
    ramp = (cq.Workplane("XZ", origin=(0, cy + d / 2, 0))
            .polyline([(cx - d / 2 - h, z0 - 0.01), (cx, z0 - 0.01), (cx, z1), (cx - d / 2, z1)])
            .close().extrude(d))
    return post.union(ramp)


def _antenna_mount() -> tuple:
    """(solids, cuts) for the body: the antenna's tab with its ribs and the saddle clip; the
    D-hole and the saddle's bore and mouth."""
    from . import antenna as A
    bx, by, bz = A.BASE
    assert A.AXIS == (-1.0, 0.0, 0.0), "the mount is drawn for a dipole lying along -X"
    c0 = body_box()["inner"][2][0]                  # the floor's top
    x0, x1 = A.BOSS_X, A.BOSS_X + A.PANEL_T
    assert body_up_at(x0)[0] > 0, "the tab's -X face bridges between the cheeks only built -X -> +X"
    r = ANT_TAB_R
    zt = bz + r                                     # the tab's (square) top
    cg, ct = ANT_CHEEK
    tab = box_at(x1 - x0, 2 * cg, zt - c0 + 0.01, x=(x0 + x1) / 2, y=by, z=(c0 + zt) / 2 - 0.005)
    for sg in (-1, 1):                              # the cheeks: the -X face bridges between them
        yo = by + sg * (cg + ct / 2)
        tab = tab.union(cq.Workplane("XZ", origin=(0, yo + ct / 2 + 0.01, 0))
                        .polyline([(x0 - (zt - c0), c0 - 0.01), (x1, c0 - 0.01), (x1, zt), (x0, zt)])
                        .close().extrude(ct + 0.02))
    # the saddle clip
    tip = bx - A.DIPOLE_L
    cx = tip + ANT_CLIP_FROM_TIP
    rb = A.DIPOLE_R + ANT_CLIP_CLR
    zt = bz + math.sqrt(rb * rb - (ANT_SNAP_W / 2) ** 2)     # the mouth: the bore's chord = ANT_SNAP_W
    hw = rb + D.MIN_WALL_2P
    # the saddle's end toward its section's BED (body_up_at) leans back 45 deg off the floor, so it
    # starts on the floor and grows up, the bore through it all
    zc_top = zt + ANT_LEAD
    xa_, xb_ = cx - ANT_CLIP_L / 2, cx + ANT_CLIP_L / 2
    h_ = zc_top - c0
    if body_up_at(cx)[0] > 0:
        prof, xm, xn = [(xa_ - h_, c0 - 0.01), (xb_, c0 - 0.01), (xb_, zc_top), (xa_, zc_top)], xa_ - h_ - 1, xb_ + 1
    else:
        prof, xm, xn = [(xa_, c0 - 0.01), (xb_ + h_, c0 - 0.01), (xb_, zc_top), (xa_, zc_top)], xa_ - 1, xb_ + h_ + 1
    clip = (cq.Workplane("XZ", origin=(0, by + hw, 0)).polyline(prof).close().extrude(2 * hw))
    # the hole: Ø D_HOLE_D with its flat on +Z, D_HOLE_FLAT across from the far side
    hd = A.D_HOLE_D
    flat = A.D_HOLE_FLAT - hd / 2                   # the flat's distance from the axis
    # A round hole cannot be bridged (user, 2026-12-02): the tab's -X face is a bridge between the
    # cheeks, so its first BODY_LAYER leaves a SLOT hd tall right across between them (the strands run
    # along Y, cheek to cheek, above and below it), the second bridges along Z over that slot and
    # leaves an hd SQUARE, and the D-hole starts behind those two (the nut bears on the slot's edges
    # and the square's; the D keys the thread in the rest of PANEL_T).
    L = BODY_LAYER
    assert x1 - x0 - 2 * L >= 1.5, "the tab is too thin for two bridge layers and a keyed D"
    hole = cyl_x(hd, x1 - x0 - 2 * L + 1, x0 + 2 * L, y=by, z=bz).cut(
        box_at(x1 - x0 + 4, hd + 1, hd, x=(x0 + x1) / 2, y=by, z=bz + flat + hd / 2))
    hole = hole.union(box_at(L + 1, 2 * cg, hd, x=x0 + L - (L + 1) / 2, y=by, z=bz))      # the slot
    hole = hole.union(box_at(L + 0.01, hd, hd, x=x0 + 1.5 * L, y=by, z=bz))               # the square
    lm = xn - xm                                    # the bore and mouth run through the lean too
    bore = cyl_x(2 * rb, lm, xm, y=by, z=bz)
    mouth = (cq.Workplane("YZ", origin=(xm, 0, 0))
             .polyline([(by - ANT_SNAP_W / 2, zt), (by + ANT_SNAP_W / 2, zt),
                        (by + ANT_SNAP_W / 2 + ANT_LEAD + 0.01, zt + ANT_LEAD + 0.01),
                        (by - ANT_SNAP_W / 2 - ANT_LEAD - 0.01, zt + ANT_LEAD + 0.01)]).close()
             .extrude(lm))
    mouth = mouth.union(box_at(lm, ANT_SNAP_W, zt - bz + 0.01, x=xm + lm / 2, y=by,
                               z=(bz + zt) / 2))       # the bore's top half up to the mouth
    return [tab, clip], [hole, bore, mouth]


def _antenna_parts() -> list:
    """The kit as drawn (names start 'antenna': tools/check_antenna.py skips them): the dipole
    (its Ø10 base and Ø8 body, src.antenna.solids) and the bulkhead -- its D-keyed 1/4-36 thread
    through the tab, the hex flange on a toothed washer +X of it, the nut -X, the cable's boot."""
    from . import antenna as A
    bx, by, bz = A.BASE
    dip = cq.Workplane(obj=A.solids()[0]).union(cq.Workplane(obj=A.solids()[1]))
    x0, x1 = A.BOSS_X, A.BOSS_X + A.PANEL_T
    thr_flat = 5.85 - 6.35 / 2                     # the thread's flat (brief: 5.85 across)
    hx0 = x1 + 0.5                                  # the toothed washer between the tab and the hex
    thread = cyl_x(6.35, hx0 - bx, bx, y=by, z=bz).cut(
        box_at(hx0 - bx + 2, 8, 6, x=(bx + hx0) / 2, y=by, z=bz + thr_flat + 3))

    def hexp(xa, xb):
        return cq.Workplane("YZ", origin=(xa, by, bz)).polygon(6, 9.24).extrude(xb - xa)
    bulk = thread.union(hexp(hx0, hx0 + 2.0)).union(hexp(bx + 0.01, x0 - 0.01))   # hex flange, nut
    bulk = bulk.union(cyl_x(8.0, bx + A.CONN_L - (hx0 + 2.0), hx0 + 2.0, y=by, z=bz))  # the boot
    return [("antenna_dipole", dip), ("antenna_bulkhead", bulk)]


# THE BODY PRINTS ALONG X, IN SECTIONS (user, 2026-12-02: v1's sections printed -Z -> +Z and the
# printer cannot hold a true right angle up a tall part, so their seams showed; "change the chassis
# to print along the x axis. This way the seam between sections can be a top/bottom layer"). EVERY
# section builds -X -> +X (SECTION_UP, all BODY_UP; user, 2026-12-02: "get all the chassis sections
# printed the same direction", so every seam is a top face on a bed face and carries its keys). The bed is the X2D's (255 x 255 x 260): the body's
# section (177 x 116) fits two to a plate, each at most SECTION_MAX tall. THREE sections (user,
# 2026-12-02: "get it down to three"):
#
# WHERE THE SEAMS ARE: EQUAL THIRDS (user, 2026-12-02), each a whole number of BODY_LAYER from the
# +X end (the body's -X face is on that grid too: body_x0). Nothing inside pins a seam:
#   - the anchor screws' depth guides RAMP 45 deg up off the wall from just past the END FOLDS
#     (user: "start the ramp right at the anchor edge"), and the brain board's U leans on the same
#     line, so they print in the middle of a section;
#   - the antenna's tab bridges between two cheeks (ANT_CHEEK).
# THE SEAMS' KEYS: SEAM_KEY square tenons, one in each wall under its bar's channel, on a section's
# TOP face into a socket in the next one's bed face (peaked, so its end prints). They line the
# sections up (user, 2026-12-02: an end user who takes the endplates off may not think to re-check
# the alignment); the bars, in their channels the whole length, and the endplates' screws hold them.
BODY_UP = (1.0, 0.0, 0.0)
SECTION_UP = (BODY_UP,) * 3                          # each section's build direction: all -X -> +X
SECTION_MAX = 250.0                                 # tallest section on the X2D (260 build height)
FOLD_CLR = 0.3                                      # the depth guides' ramp past the fold's edge, at the fold
BODY_LAYER = 0.4                                    # every section a whole number of layers (user, 2026-12-02)
SEAM_KEY, SEAM_KEY_L, SEAM_KEY_CLR = 6 * D.BEAD, 6.0, 0.1   # 4.8 square, 6 long; its socket 0.1 a side
SEAM_KEY_LEAD = D.BEAD                              # the tenon's tip chamfer


def body_x0() -> float:
    """The body's -X face: the nut endplate's joint (kh_x x_kj), moved +X onto the BODY_LAYER grid
    from the +X joint (user, 2026-12-02: "make the body .004 shorter"), so every section is a whole
    number of layers. The joint opens by that much (0.004), far under a bead."""
    xj, n = ep_x()["x_j"], BODY_LAYER
    return xj - math.floor((xj - kh_x()["x_kj"]) / n + 1e-9) * n


def body_seams() -> tuple:
    """The x of each seam between sections, -X to +X."""
    x0, xj, n = body_x0(), ep_x()["x_j"], BODY_LAYER
    L = round((xj - x0) / 3 / n) * n
    return (xj - 2 * L, xj - L)


def anchor_ramp_x0() -> float:
    """The x where the anchor screws' depth guides (and the brain board's U) leave the wall: their
    -X faces run 45 deg from here, d off the wall at x0 + d, FOLD_CLR past the fold's edge where
    the fold starts (ANCHOR_CLR off the wall)."""
    return ANCHOR[1] + ANCHOR_FL + FOLD_CLR - ANCHOR_CLR


def body_spans() -> list:
    """[(x0, x1)] of each section, -X to +X."""
    xs = [body_x0(), *body_seams(), ep_x()["x_j"]]
    spans = list(zip(xs[:-1], xs[1:]))
    assert all(b - a + SEAM_KEY_L <= SECTION_MAX + 10.0 for a, b in spans), spans
    return spans


def _seam_key_sites() -> list:
    """(y, z) of the keys at every seam: each wall's middle, under its bar's channel."""
    z0 = body_box()["outer"][2][0]
    zk = (z0 + BAR_Z[0] - BAR_CLR) / 2
    return [(y, zk) for y in bar_y()]


def body_up_at(x: float) -> tuple:
    """The build direction of the section that holds x."""
    for (a, b), up in zip(body_spans(), SECTION_UP):
        if a <= x <= b:
            return up
    raise ValueError(f"x {x:.2f} is off the body")


def _seam_tenon(x: float, y: float, z: float, d: float = 1.0) -> cq.Workplane:
    """A key standing on a face at x, out along d (+1: +X)."""
    k = SEAM_KEY
    t = box_at(SEAM_KEY_L + 0.01, k, k, x=x + d * (SEAM_KEY_L - 0.01) / 2, y=y, z=z)
    return t.edges(">X" if d > 0 else "<X").chamfer(SEAM_KEY_LEAD)


def _seam_socket(x: float, y: float, z: float, s: float = 1.0) -> cq.Workplane:
    """Into a face at x, along s (+1: +X): the tenon's room and a 45 deg pyramid past it (in a bed
    face its end is then a roof that prints; in a top face a pit, harmless)."""
    k = SEAM_KEY + 2 * SEAM_KEY_CLR
    d = SEAM_KEY_L + SEAM_KEY_CLR
    box = box_at(d + 1.0, k, k, x=x + s * (d - 1.0) / 2, y=y, z=z)
    tip = (cq.Workplane("YZ", origin=(x + s * d, y, z)).rect(k, k)
           .workplane(offset=s * k / 2).rect(0.01, 0.01).loft())
    return box.union(tip)


def seam_keys(j: int):
    """Seam j (between sections j and j + 1): which side carries the keys' tenons -- 'lo' (section j,
    its +X face a top face), 'hi' (section j + 1, its -X face a top face) or None (bed on bed)."""
    if SECTION_UP[j][0] > 0:
        return "lo"
    if SECTION_UP[j + 1][0] < 0:
        return "hi"
    return None


def body_section(k: int) -> cq.Workplane:
    """Section k of the body as it prints (still in the world frame): its slab of _body, the seams'
    keys (seam_keys) -- a tenon where its face is a top face, the socket in the other."""
    spans = body_spans()
    x0, x1 = spans[k]
    (_, _), (y0, y1), (z0, z1) = body_box()["outer"]
    from cadkit.kept import kept as _kept
    from . import deck_v2 as _DK                    # _body reads deck_v2 through an import kept cannot
    w = _kept(_body, _DK.cutter_key() + _lever_key()).intersect(box_at(x1 - x0, y1 - y0 + 2, z1 - z0 + 2, x=(x0 + x1) / 2,
                                      y=(y0 + y1) / 2, z=(z0 + z1) / 2))
    for y, z in _seam_key_sites():
        if k + 1 < len(spans):                       # its +X seam
            side = seam_keys(k)
            if side == "lo":
                w = w.union(_seam_tenon(x1, y, z, 1.0))
            elif side == "hi":
                w = w.cut(_seam_socket(x1, y, z, -1.0))
        if k > 0:                                    # its -X seam
            side = seam_keys(k - 1)
            if side == "lo":
                w = w.cut(_seam_socket(x0, y, z, 1.0))
            elif side == "hi":
                w = w.union(_seam_tenon(x0, y, z, -1.0))
    return w


def lever_comb_y() -> tuple:
    """The comb's sites across Y: all that fit between the two inboard adapter sockets, centred there. Each slot is
    two beads off a socket, its land's scoop one."""
    from . import body_adapter_v2 as _BA
    L, b = _LV, D.BEAD
    lo, hi = _BA.stations(-1)[1] + _BA.HOST_W / 2, _BA.stations(1)[1] - _BA.HOST_W / 2
    a = lo + max(L.JOINT_MID + L.JOINT_B + L.JOINT_C + 2 * b, L.LAND_Y + L.LAND_W / 2 + b)
    z = hi - (L.JOINT_H + L.JOINT_C * math.sqrt(2.0) + L.JOINT_TOP_IN - L.JOINT_MID) - 2 * b
    n = int((z - a) // L.JOINT_PITCH) + 1
    s0 = round((a + z - (n - 1) * L.JOINT_PITCH) / 2, 1)
    return tuple(s0 + L.JOINT_PITCH * k for k in range(n))


def lever_comb() -> cq.Workplane:
    """The comb's cutter: each site's slot and its land's scoop, the body's length and 1 past each end."""
    z0 = body_box()["outer"][2][0]
    x0, xj = body_x0(), ep_x()["x_j"]
    n = xj - x0 + 2.0
    one = _LV._joint_half(n, True).union(_LV.land_cutter(n))
    one = one.rotate((0, 0, 0), (0, 0, 1), 180.0)   # the hook toward -Y
    out = None
    for y in lever_comb_y():
        c = one.translate((xj + 1.0, y, z0 - _LV.JOINT_C))
        out = c if out is None else out.union(c)
    return out


def _lever_key() -> str:
    """What the comb is cut from, for the body's cache (kept does not see through the import)."""
    L = _LV
    return repr((L.JOINT_C, L.JOINT_A, L.JOINT_B, L.JOINT_H, L.JOINT_MID, L.JOINT_TOP_IN, L.JOINT_PITCH, L.JOINT_INNER_R,
                 L.JOINT_CORNER_R, L.LAND_Y, L.LAND_W, L.LAND_D, L.LAND_EDGE_R))


def _body(_deck_key: str = "") -> cq.Workplane:
    """The walls and floor up to the endplate, all ending at x_j: one solid here, PRINTED IN
    SECTIONS along X (body_section), each building -X -> +X. The floor carries the strings' pull across the middle (2026-11-12:
    no floor gap; the walls alone left the endplate a 168 mm beam at ~16 MPa through a lane).
    Each wall carries its bar's channel, open at +X."""
    from cadkit.holes import teardrop_hole
    (x0, _), (y0, y1), (z0, z1) = body_box()["outer"]
    (a0, _), (b0, b1), (c0, _) = body_box()["inner"]
    xj = ep_x()["x_j"]
    x0 = body_x0()                                   # the -X end: the nut endplate's joint, on the layer grid
    w = box_at(xj - x0, y1 - y0, z1 - z0, x=(x0 + xj) / 2, y=(y0 + y1) / 2, z=(z0 + z1) / 2)
    w = w.cut(box_at(xj + 1 - a0, b1 - b0, z1 - c0 + 2.0, x=(a0 + xj + 1) / 2, y=(b0 + b1) / 2,
                     z=(c0 + z1 + 2.0) / 2))
    for yc, yin in zip(bar_y(), (b0, b1)):
        w = w.cut(bar_channel(yc, x0 - 1, xj + 1))
        for zp in _anchor_screw_z():                 # the anchor screws through the INNER skin
            lo, hi = min(yc, yin), max(yc, yin)      # only (the outer skin stays whole)
            w = w.cut(teardrop_hole(4.4, hi - lo + 0.5, axis_point=(ANCHOR[1] + ANCHOR_SCREW_DX,
                                    lo - (0.5 if lo == yin else 0), zp), axis_dir=(0, 1, 0),
                                    print_up=BODY_UP))
        # the anchor's REFERENCE RIB (user, 2026-11-12): at the web's -X face, floor to its top. Its
        # +X face is the reference; built -X -> +X its -X side leans 45 deg back to the wall, so it
        # grows off the wall's face (a square rib's -X face was a 10-deep ceiling)
        rw, ro, rg = ANCHOR_RIB
        sg = 1 if yin == b0 else -1
        za0, za1 = c0, _anchor_z()[1]
        xr1 = ANCHOR[0] - rg
        xr0 = xr1 - rw
        yw_ = yin - sg * 0.01
        rib = (cq.Workplane("XY", origin=(0, 0, za0))
               .polyline([(xr0 - ro, yw_), (xr1, yw_), (xr1, yin + sg * ro), (xr0, yin + sg * ro)]).close()
               .extrude(za1 - za0))
        w = w.union(rib)
        for i in range(N_RODS):                      # the guide rods' way past it, and their
            ry, rz = rod_yz(i)                       # caps on the housings (string 1's meets it)
            w = w.cut(cyl_x(2 * (GUIDE_SEAT / 2 + GUIDE_WALL) + 2.0, rw + ro + 2, xr0 - ro - 1,
                            y=ry, z=rz))
        # (the screws' printed depth guides went 2026-12-10: each head now sits on the end fold,
        # screwed through its laser-cut hole)
    w = w.union(_ob_channel())                   # the brain board's far end: stop and Y channel
    w = w.cut(_ob_groove())                      # the brain board's bottom edge
    # THE CONNECTOR BOARD'S SEAT (lead / bronner, 2026-12-01): one M4 heat-set boss up off the
    # floor, its top the board's underside (4.9 off the floor; the headers' tails hang 2.2 at
    # most), the insert's pocket in its top; four plain posts under the board's middle; and two
    # HOOKS over its -X edge. The board goes in tilted, that edge first under the hooks, and comes
    # down onto the boss. A hook is a post with a 45 deg ramp leaning out over the edge: the edge
    # can lift CB_HOOK_GAP before the ramp has it. BUILT -X -> +X (2026-12-02): a post standing up
    # off the floor starts, along X, as a 4.9 tall edge with nothing under it but the floor at its
    # foot (user, 2026-12-02: a teardrop in plan does not help -- its point is that edge), so the
    # boss and every post are ROUND with a 45 deg RAMP down to the floor on their -X side
    # (_x_post); each hook's back leans the same way; the boss's insert pocket peaks +X
    from cadkit.fasteners import M4, cut_pocket
    bx, by, bt = CB_BOSS
    w = w.union(_x_post(bx, by, M4.boss_od, c0, bt))
    for rx, ry in CB_REST:
        w = w.union(_x_post(rx, ry, CB_REST_D, c0, bt))
    xf = CB_BOX[0][0] - CB_HOOK_GAP                 # the posts' faces
    zb = bt + CB_T                                  # the board's top
    zh = zb + CB_HOOK_OVER + D.BEAD                 # the hook's top
    prof = [(CB_HOOK_X0 - (zh - c0), c0 - 0.01), (xf, c0 - 0.01), (xf, zb), (xf + CB_HOOK_OVER, zb + CB_HOOK_OVER),
            (xf + CB_HOOK_OVER, zh), (CB_HOOK_X0, zh)]
    for ya, yb in CB_HOOK_Y:
        w = w.union(cq.Workplane("XZ", origin=(0, yb, 0)).polyline(prof).close().extrude(yb - ya))
    w = cut_pocket(M4, w, (bx, by, bt), (0, 0, -1), overshoot=0.5, print_up=BODY_UP)
    adds, cuts = _antenna_mount()                   # the Wi-Fi antenna's tab and saddle (src.antenna)
    for a in adds:
        w = w.union(a)
    for c in cuts:
        w = w.cut(c)
    from . import deck_v2 as _DK                    # the walls stop at the deck panels' underside,
    w = w.cut(_DK.wall_cutter())                     # a groove down each for the panels' tongues
    # THE BODY ADAPTERS' SOCKETS (user, 2026-11-17: the legs' adapters slide in along X), and the
    # floor ribs over the inboard ones (src.body_adapter_v2)
    from . import body_adapter_v2 as _BA
    w = w.union(_BA.body_add()).cut(_BA.body_cut())
    return w.cut(lever_comb())                       # the levers' slots, last: nothing is added into them


# THE ENDPLATE (user, 2026-11-12): ONE printed PETG-GF part, the instrument's +X end from the
# JOINT (x_j, where the walls and floor end) to the end, the full height (the bed under it to the
# bridge axle's top), PRINTED +X -> -X (EP_UP). Just enough of it to:
#   - hold each GUIDE ROD (its seat from the plate's back, ~24 deep: ROD_TIP);
#   - be the ROD PLATE (x_j .. ROD_PLATE[1]), with the balls' windows;
#   - hold the 4 AXLES (the three bend rows and the bridge): each slides in from the -Y face to a
#     STOP AXLE_STOP_T short of the +Y face, where a PUSH hole lets a 2.5 key push it back out;
#   - put a FINGER in all 9 gaps between the strings (each lane LANE_HW each side of a string,
#     its bearings' clearance), the side zones solid past strings 1 and 10;
#   - take the BAR ENDS: a POCKET (locating), the GAP, the BACK WALL the M3s pull on, and a
#     tunnel from the +X end down to the screw heads.
# THE AXLE BORES: v1's (bridge_endplate.AXLE_BORE, a teardrop at Ø8 + 0.4, a good fit in PETG-GF;
# user, 2026-11-18: the + 0.2 they had here printed tight). 2026-12-01: + 0.4 was "a touch loose" on the
# wood bench; the fit coupon (8.25 / 8.30 / 8.35 / 8.40) picked 8.30, now cadkit's SHAFT_FIT_TEARDROP
EP_AXLE_BORE = D.BRIDGE_AXLE_D + SHAFT_FIT_TEARDROP
EP_AXLE_ROOM = D.BRIDGE_AXLE_D + 0.4                 # PINNED at the old bore: the heights and lanes sized off the bore stay put
EP_TOP = D.BRIDGE_BEARING_Z + EP_AXLE_ROOM / 2 + 3 * D.BEAD   # 14.5: over the bridge axle (pinned: only the bore itself got smaller)
LANE_HW = D.BRG688_W / 2 + COMB_CLR                  # 2.6: a string's lane, its bearings in it
LANE_WALL = 2 * D.BEAD                               # a lane's floor over the next row's axle bore
EP_BRG_CLR = 1.0                                     # a lane's roof / floor off a bearing's rim
# the slot's gable (SLOT_APEX_X) stays ROD_SEAT_WALL off every rod seat's tip it passes beside
for _i in range(N_RODS):
    _ry, _ = rod_yz(_i)
    for _j in range(N):
        _dy = abs(_ry - y_of(_j)) - EP_ROD_SEAT / 2          # the seat's nearest edge off the lane's middle
        if _dy < LANE_HW:
            assert SLOT_APEX_X + max(_dy, 0.0) - (ROD_TIP + 0.3) >= ROD_SEAT_WALL - 1e-9, (
                f"the slot's roof in lane {_j + 1} leaves rod {_i + 1}'s seat "
                f"{SLOT_APEX_X + max(_dy, 0.0) - ROD_TIP - 0.3:.2f} of wall")
AXLE_STOP_T, PUSH_D = 3.0, 3.2                       # the +Y stop; the push-out hole (a 2.5 key)
# THE ENDPLATE PRINTS +X -> -X (user, 2026-11-13: "a clean look on the exterior"): its +X end on
# the bed, the joint face (x_j) last. Every hole along X (rods, M3 heads, bar screws, I/O) prints
# ROUND; the bores across it (the axles) peak toward -X. The one bridge is the rod plate's +X face
# over each lane (2 LANE_HW, 5.2 across): the lane reaches EP_DROOP into the plate there, so a
# sagging bridge still clears the bend bearing's rim by BRG_CLR.
EP_UP = (-1.0, 0.0, 0.0)
EP_DROOP = 0.5


def axle_zs() -> list:
    """(name, z) of the four axles, all at x X_BEND."""
    return [(f"bend_axle_r{'abc'[k]}", z_level(k) + R) for k in range(LEVELS)] + \
           [("bridge_axle", D.BRIDGE_BEARING_Z)]


AXLE_L = 100.0                                       # STOCK: McMaster 6459K118, O8 x 100 (user,
                                                     # 2026-11-13: no cutting; was 106.7 with an 8 grip)


def axle_span() -> tuple:
    """Each axle's y: one length for all four rows (one part to stock), the outermost lanes'
    width plus what AXLE_L leaves each side as its grip in plastic. It goes in from -Y down its bore and stops on the +Y wall."""
    ys = [y_of(i) for i in range(N)]
    grip = (AXLE_L - (max(ys) - min(ys)) - 2 * LANE_HW) / 2       # 4.65 at 100
    assert grip >= 0.5 * D.BRIDGE_AXLE_D, grip
    return min(ys) - LANE_HW - grip, max(ys) + LANE_HW + grip


def endplate_axles() -> list:
    return [(nm, kept(_axle, k)) for k, (nm, _) in enumerate(axle_zs())]


def _axle(k: int) -> cq.Workplane:
    a, b = axle_span()
    return cyl_y(D.BRIDGE_AXLE_D, b - a, a, x=X_BEND, z=axle_zs()[k][1])


# ── THE BRAIN BOARD (bronner's single board, 2026-11-13) ───────────────────────────────────
# INSTALL (user, 2026-11-30): THE BOARD SLIDES IN -X WITH THE +X ENDPLATE OFF and no screw holds
# it: _ob_channel is its far end, the floor groove its bottom edge, the endplate its near end.
# What follows is the 2026-11-19 text the pocket was cut to; where it says the board "drops -Z
# at its final x", read "slides -X along the groove to the stop" -- the pocket is the same.
# INSTALL (user, 2026-11-19, replacing the 11-13 drop-and-slide): the board is 167.7 long now
# (to x -167.3, 0.8 off the anchor screws' bosses, 1.6 off their heads), too long to slide, so the
# +X ENDPLATE COMES OFF for a board swap: the board drops -Z beside the -Y wall at its FINAL x,
# its bottom edge into a groove in the body's floor, and the endplate slides back on -X over
# it (the POCKET's channels run along X either way) until J5's shoulder meets the outer wall. The pocket FOLLOWS THE BOARD (user: no
# more plastic away than it needs): a slot for the laminate, and for each part that ends up
# inside the endplate a channel its courtyard's outline and height, all along X (the slide).
# The outer face shows only the I/O: J5's round hole through its 4.0 clamp wall, the USB-Cs'
# overmold stadiums. The board's outline and its parts are bronner's export, final position
# (src/brain_board_pocket.json, copied from his elec/brain_board.pocket.json).
import json as _json
from pathlib import Path as _Path
OB = _json.loads(_Path(__file__).with_name("brain_board_pocket.json").read_text(encoding="utf-8"))
OB_CLR = 0.4                                        # round every channel: a sliding fit
OB_COVER_T = 1.6                                    # the +X face over the board (user, 2026-11-23: at least 1.6)
OB_COVER_R = 1.0                                    # the pocket's -Y wall into the cover


def _ob_part(p: dict) -> tuple:
    """A part's (x0, x1, z0, z1, h) in instrument coordinates, its courtyard."""
    return p["x"][0], p["x"][1], p["z"][0], p["z"][1], p["h"]


def _ob_extent() -> tuple:
    """The pocket's box behind the cover, (y0, y1, z0, z1): the laminate, every courtyard and
    every tail, OB_CLR round."""
    face, (ly0, ly1), (bz0, bz1) = OB["component_face_y"], OB["laminate_y"], OB["z"]
    ys, zs = [ly0, ly1], [bz0, bz1]
    for p in OB["parts_past_inner_face"]:
        x0, x1, z0, z1, h = _ob_part(p)
        ys += [face, face + h]; zs += [z0, z1]
        tl = p.get("tail")
        if tl:
            ys += list(tl["y"]); zs += list(tl["z"])
    return min(ys) - OB_CLR, max(ys) + OB_CLR, min(zs) - OB_CLR, max(zs) + OB_CLR


def _ob_pocket() -> cq.Workplane:
    """The cutter (user, 2026-11-23: "the face cleanly wraps around the USB-C ports and the jack. Past
    the initial cover layer we can open it up wider rather than trying to fit the board perfectly";
    the cover at least 1.6; the PCB never shows). bronner's FLUSH PANEL (3700aff9): the board's edge
    is the cover's inner face. So:
      * a COVER OB_COVER_T thick at the +X face; through it only the USB-C shells' stadiums (from
        the inner face) and J5's Ø11.8 hole with its nut's counterbore from the outer face;
      * behind it ONE BOX over the laminate, every courtyard and every tail, open through the -X
        joint face (the per-part channels left a 0.4 ledge at the cover: an FEA notch);
      * J5's CLAMP BOSS: Ø OB boss, from the jack's shoulder to the cover, left solid (the slot for
        the laminate still through it): the 4.0 wall its nut clamps.
    The cavity's -Y wall meets the cover in an OB_COVER_R round: that wall carries the strings' load."""
    xj, xe = ROD_PLATE[0], X_BEND + R + D.STRING_GAUGE_MAX
    face, (ly0, ly1), (bz0, bz1) = OB["component_face_y"], OB["laminate_y"], OB["z"]
    edge, c = OB["edge_x"], OB_CLR
    xc = xe - OB_COVER_T                            # the cover's inner face: the board's edge
    assert xc >= edge - 0.01, f"the board's edge {edge - xc:.2f} into the {OB_COVER_T} cover"
    ya, yb, za_, zb_ = _ob_extent()
    w = box_at(xc - (xj - 1), yb - ya, zb_ - za_, x=(xj - 1 + xc) / 2, y=(ya + yb) / 2, z=(za_ + zb_) / 2)
    w = w.edges("|Z").edges(">X").edges("<Y").fillet(OB_COVER_R)
    slot = box_at(xc - (xj - 1) + 0.02, ly1 - ly0 + 2 * c, bz1 - bz0 + 2 * c,   # the laminate, always clear
                  x=(xj - 1 + xc) / 2, y=(ly0 + ly1) / 2, z=(bz0 + bz1) / 2)
    for p in OB["parts_past_inner_face"]:
        x0, x1, z0, z1, h = _ob_part(p)
        zc, ya_ = (z0 + z1) / 2, face + p.get("axis_off_face", 0.0)
        op = p.get("opening", "")
        if "shoulder_x" in p:                       # J5: the clamp boss, then the hole and counterbore
            xs = p["shoulder_x"]
            boss_d = float(_re.search(r"boss ([0-9.]+)", p.get("wall", "boss 18.8")).group(1))
            boss = cyl_x(boss_d, xc - xs + 0.01, xs, y=ya_, z=zc).cut(slot)
            w = w.cut(boss)
            w = w.union(cyl_x(float(op.split()[1]), xe + 1 - (xs - 0.01), xs - 0.01, y=ya_, z=zc))
            cb = p["cbore"]
            w = w.union(cyl_x(cb["d"], cb["depth"] + 1, cb["from_x"] - cb["depth"], y=ya_, z=zc))
            continue
        xm = xc - 0.01                              # the USB-Cs: their shells' stadiums, through the cover
        if op.startswith("round"):
            w = w.union(cyl_x(float(op.split()[1]), xe + 1 - xm, xm, y=ya_, z=zc))
        elif op.startswith("stadium"):
            sw, sh = (float(v) for v in op.split()[1].split("x") if v) if "x" in op.split()[1]                 else (float(op.split()[1]), float(op.split()[3]))
            w = w.union(cq.Workplane("YZ", origin=(xm, ya_, zc)).slot2D(sw, sh, angle=90)
                        .extrude(xe + 1 - xm))
    return w


def _ob_groove() -> cq.Workplane:
    """The body floor's groove under the board's bottom edge, its whole length to x_j."""
    (ly0, ly1), bz0, c = OB["laminate_y"], OB["z"][0], OB_CLR
    x0, x1 = OB["minus_x_edge"] - c, ROD_PLATE[0] + 1
    return box_at(x1 - x0, ly1 - ly0 + 2 * c, 3.0, x=(x0 + x1) / 2, y=(ly0 + ly1) / 2,
                  z=bz0 - c + 1.5)


OB_GRIP = 1.0                                       # the far channel's hold on the board's -X end (2.4 until 2026-12-10:
                                                    # the board ends 4.1 from the CM5's far holes now, and their M2.5 nuts
                                                    # stand 2.9 round behind the board; 1.0 leaves them 0.2)
OB_CH_TOP = -17.0                                   # its top: 1.1 under the UI clamp's near bar (-15.9)
OB_CH_FIN = 2 * D.BEAD                              # the stop fin behind the board's end
OB_CH_POST = 3 * D.BEAD                             # the post in front of the board
OB_CH_LEAD = D.BEAD                                 # the 45 deg lead-in on both jaws (the post keeps two beads at its tip)


def _ob_channel() -> cq.Workplane:
    """THE BRAIN BOARD SLIDES IN AND NOTHING SCREWS IT DOWN (user, 2026-11-30: "it slides into place
    with the endplate off, is held in place in all directions except the way it slid in ... the
    endplate screwing on should hold it"). With the +X endplate off the board goes in -X along the
    floor groove, component face +Y, until its -X end is in this U off the -Y wall:

      * a FIN across the board's plane, OB_CLR past its end: the -X STOP;
      * the wall side of the U behind the board and a POST in front, OB_CLR off each face over the
        last OB_GRIP of the board: -Y and +Y at the far end, floor to OB_CH_TOP. Nothing on the
        board stands within 4 mm of that end (elec/geom, kept v6), so the post meets bare laminate;
      * the floor groove under the whole bottom edge: -Z, and Y along the length;
      * the endplate, slid back on over the board's +X end: its slot is +-Y and +-Z there, its
        cover's inner face +X. Up (+Z) at the far end is the deck panel's rib, 1.2 over the edge.

    The U is one prism off the floor, its -X side a 45 deg line from the post's -X corner back to the
    wall (the body builds -X -> +X), never further -X than the anchor screws' guides' line. Where it
    would touch an anchor screw's HEAD it is scalloped 0.3 round the head (since the anchor moved -X
    the U stands clear of the heads; the scallops then cut nothing).
    SINCE 2026-12-10 the board ends 1.3 further +X (-166.0, owner: only the clearance it needs)."""
    from cadkit.holes import teardrop_hole
    (_a0, _), (b0, _b1), (c0, _) = body_box()["inner"]
    (ly0, ly1), c = OB["laminate_y"], OB_CLR
    xs = OB["minus_x_edge"] - c                     # the stop's face
    xf, xg = xs - OB_CH_FIN, OB["minus_x_edge"] + OB_GRIP
    yb, yf = ly0 - c, ly1 + c                       # the slot's two faces
    yp, e = yf + OB_CH_POST, OB_CH_LEAD
    assert yb - b0 >= D.MIN_WALL_2P, f"the U's wall side is {yb - b0:.2f} thick"
    u = (cq.Workplane("XY", origin=(0, 0, c0 - 0.01))
         # NO POST IN FRONT OF THE BOARD (owner 2026-12-10: "We are planning on changing the board retention so it
         # slides -x and then up +z so we don't want that lip on the -x side"): the board now ends 0.6 mm past the CM5,
         # and a post over its last OB_GRIP would stand in the module. What is left is the wall side behind the board
         # and the fin, the -X stop, out to where the post's face was. INTERIM: the new retention replaces this U.
         .polyline([(xf, b0 - 0.01), (xg, b0 - 0.01), (xg, yb - e), (xg - e, yb), (xs, yb), (xs, yp), (xf, yp)]).close()
         .extrude(OB_CH_TOP - c0 + 0.01))
    # BUILT -X -> +X (2026-12-02), mid-section: the fin's -X face would be a ceiling off the wall.
    # The whole U's -X side is the anchor screws' guides' 45 deg line instead (anchor_ramp_x0: it
    # cannot start further -X, the anchor's end fold is there): filled out to it near the wall,
    # cut back to it out at the post (the post still grips the board's end over ~2.6)
    # 2026-12-10 (user: "it wastes a lot of plastic currently, likely because of how the design used to
    # look before the anchor moved"): the 45 deg line started at anchor_ramp_x0 (20.6 back of the fin
    # since the anchor moved -X), so the lean stood 20.6 off the wall, 12 past the post, floor to
    # OB_CH_TOP. It now starts where a 45 deg line from the wall meets the post's corner (xf, yp):
    # the fin's -X face is still carried at 45 deg, and no further -X than anchor_ramp_x0.
    x0r = max(anchor_ramp_x0(), xf - (yp - b0))
    zr0, hr = c0 - 0.01, OB_CH_TOP - c0 + 0.01
    lean = (cq.Workplane("XY", origin=(0, 0, zr0))
            .polyline([(x0r, b0 - 0.01), (xf + 0.01, b0 - 0.01), (xf + 0.01, b0 + xf + 0.01 - x0r)]).close()
            .extrude(hr))
    back = (cq.Workplane("XY", origin=(0, 0, zr0 - 1))
            .polyline([(x0r - 30, b0 - 0.01), (x0r, b0 - 0.01), (x0r + yp + 1 - b0, yp + 1), (x0r - 30, yp + 1)])
            .close().extrude(hr + 2))
    u = u.union(lean).cut(back)
    xa = ANCHOR[1] + ANCHOR_SCREW_DX
    for zs in _anchor_screw_z():                    # round each anchor screw's head (peaked +X)
        y0 = b0 + ANCHOR_SPACER_L - 0.01
        u = u.cut(teardrop_hole(M4_HEAD[0] + 0.6, yp + 1.0 - y0, axis_point=(xa, y0, zs),
                                axis_dir=(0, 1, 0), print_up=BODY_UP))
        u = u.cut(teardrop_hole(4.4, ANCHOR_SPACER_L + 1.0, axis_point=(xa, b0 - 0.5, zs),   # and its
                                axis_dir=(0, 1, 0), print_up=BODY_UP))                       # shank (the lean)
    return u


def _ob_board() -> cq.Workplane:
    """What the gates know of bronner's board BEYOND his own drawing of it (new_boards_view, in
    the gate model since 2026-11-19): each endplate-reaching part's COURTYARD, and its
    through-hole tails unclipped -- the sizes the endplate pocket is cut to. The laminate and
    the parts' bodies are his parts', not repeated here."""
    face = OB["component_face_y"]
    w = None
    for p in OB["parts_past_inner_face"]:
        px0, px1, z0, z1, h = _ob_part(p)
        if "shoulder_x" in p:                       # J5: its body to the shoulder (the stub is in its hole)
            px1 = p["shoulder_x"]
        px1 = min(px1, OB["edge_x"])                # courtyards stop at the cover (bronner, 2026-11-23)
        b = box_at(px1 - px0, h, z1 - z0, x=(px0 + px1) / 2, y=face + h / 2, z=(z0 + z1) / 2)
        if "shell" in p and "mouth_x" in p:         # a USB-C's shell through the cover to its mouth
            sw, sh = p["shell"]
            ya_ = face + p.get("axis_off_face", 0.0)
            b = b.union(cq.Workplane("YZ", origin=(px1 - 0.01, ya_, (z0 + z1) / 2))
                        .slot2D(sw, sh, angle=90).extrude(p["mouth_x"] - px1 + 0.01))
        w = b if w is None else w.union(b)
        tl = p.get("tail")
        if tl:
            (tx0, tx1), (tz0, tz1), (ty0, ty1) = tl["x"], tl["z"], tl["y"]
            w = w.union(box_at(tx1 - tx0, ty1 - ty0, tz1 - tz0, x=(tx0 + tx1) / 2,
                               y=(ty0 + ty1) / 2, z=(tz0 + tz1) / 2))
    return w


def _seg_dist(p, a, b) -> float:
    """Distance from point p to segment a-b (YZ)."""
    vy, vz = b[0] - a[0], b[1] - a[1]
    L = vy * vy + vz * vz
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * vy + (p[1] - a[1]) * vz) / L))
    return math.hypot(p[0] - a[0] - t * vy, p[1] - a[1] - t * vz)


def _head_ends(i: int, a: float) -> list:
    """String i's stack head at angle a: its float's two ends (YZ), from stack_float."""
    uy, uz = at_ang(guide_ang(i), 1.0)
    dy, dz = at_ang(a, STACK_R)
    fin, fout = stack_float(i)
    return [(y_of(i) + dy - fin * uy, za(i) + dz - fin * uz),
            (y_of(i) + dy + fout * uy, za(i) + dz + fout * uz)]


def _head_head_wall() -> float:
    """The least plastic between two stack heads' holes in the +X endplate."""
    hs = [_head_ends(i, a) for i in range(N) for a in STACK_ANG]
    return min(min(_seg_dist(p, *hs[n]) for p in hs[m]) - EP_HEAD_HOLE
               for m in range(len(hs)) for n in range(len(hs)) if m != n)


def _endplate(rods: bool = True, only: int = None, bench: bool = False,
              extra_rods: tuple = ()) -> cq.Workplane:
    """only: draw ONE string's lane, window, rod and reliefs (the wood bench's slice); bench: the
    heads' holes where the bench's M3 x 30s stand (HOLE_ANG["m3"]); extra_rods: more rods' seats
    (the dual-rod wood bench: the rod string 6's collar hooks, whose owner is not on the bench)."""
    strings = range(N) if only is None else (only,)
    from cadkit.holes import teardrop_hole
    (_, _), (y0, y1), (z0, _) = body_box()["outer"]
    e = ep_x()
    xj, xe = e["x_j"], e["x_end"]
    w = box_at(xe - xj, y1 - y0, EP_TOP - z0, x=(xj + xe) / 2, y=(y0 + y1) / 2, z=(z0 + EP_TOP) / 2)
    # (NO RELIEF UNDER THE PICKUP any more: user, 2026-12-02. It was a step down to z -20.5 across the
    # pickup's width where the pickup reached x -20; the pickup ends at x -34 now and the joint face is
    # at -20.2, so all that was left of it was a 0.2 mm skim off this face.)
    heads = []        # the M3 heads' holes, cut AFTER the rods' bosses (a boss filled one back in)
    head_ends = []    # ...each one's float, end to end (the seats' walls are judged on them)
    for i in strings:                                           # the lanes, and the windows
        za_i = za(i)
        # each lane runs out through the +X end and the top (user, 2026-11-12: open, only the
        # fingers between the bearings, so a string feeds in and out when restringing)
        # ...and down as deep as the window, so the keyhole's bottom shows from above and the
        # ball goes straight in (user, 2026-11-12), but LANE_WALL over the peak of the next
        # row's axle bore (peaked -X as printed, so round in z) where one runs under the lane
        lo = za_i + WIN_Z[0]
        under = [zc for _, zc in axle_zs() if zc < za_i]
        if under:
            lo = max(lo, max(under) + EP_AXLE_ROOM / 2 + LANE_WALL)   # pinned: the lanes do not move with the fit
        # THE LANE IS FILLED OVER ITS BEND BEARING (user, 2026-11-12: no string goes in there):
        # open from the window's floor up to EP_BRG_CLR over the bend bearing (a flat roof: it
        # is a side wall as printed, +X -> -X); solid from there up to a pocket with a flat floor
        # EP_BRG_CLR under the bridge bearing, open through the top; and a SLOT at the +X face the
        # string drops through, EP_STR_CLR off it, the lane's whole height
        y_i, x0l, x1l = y_of(i), ROD_PLATE[1] - EP_DROOP, xe + 1
        zr = z_level(level(i)) + R + D.BRG688_OD / 2 + EP_BRG_CLR      # the roof's eaves
        w = w.cut(box_at(x1l - x0l, 2 * LANE_HW, zr - lo, x=(x0l + x1l) / 2, y=y_i,
                         z=(lo + zr) / 2))
        zb = BR_C[1] - D.BRG688_OD / 2 - EP_BRG_CLR                    # the bridge's pocket
        w = w.cut(box_at(x1l - x0l, 2 * LANE_HW, EP_TOP + 1 - zb, x=(x0l + x1l) / 2, y=y_i,
                         z=(zb + EP_TOP + 1) / 2))
        # THE STRING'S SLOT ENDS IN A ROOF (user, 2026-11-13): its -X end is a 45 deg gable
        # peaked -X, the build direction, so the fill over the bend bearing ends in a roof and
        # not a 5.2 bridge; the gable stands EP_STR_CLR off the heaviest string all round
        xa, xs = SLOT_APEX_X, SLOT_APEX_X + LANE_HW
        w = w.cut(box_at(x1l - xs, 2 * LANE_HW, EP_TOP + 1 - lo, x=(xs + x1l) / 2, y=y_i,
                         z=(lo + EP_TOP + 1) / 2))
        w = w.cut(cq.Workplane("XY", origin=(0, 0, lo))
                  .polyline([(xs + 0.01, y_i - LANE_HW), (xs + 0.01, y_i + LANE_HW), (xa, y_i)]).close()
                  .extrude(EP_TOP + 1 - lo))
        lo, hi = WIN_Z
        # the window as wide as the lane (user, 2026-11-12): the ball comes down the lane, so
        # anything wider only took plate away (and met the M3 heads' holes)
        w = w.cut(box_at(ROD_PLATE[1] - xj + 2, 2 * LANE_HW, hi - lo, x=(xj + ROD_PLATE[1]) / 2,
                         y=y_of(i), z=za_i + (lo + hi) / 2))
        # THE M3 HEADS' HOLES (user, 2026-11-12, trial: heads on the keyhole plate's +X face): the
        # plate still bottoms out on the rod plate, the heads (3 tall) sunk in it, right through
        # the plate. EP_HEAD_HOLE across (0.3 round the head, plus the upright hole's shrink), and
        # a STADIUM +-GUIDE_FLOAT along the guide rod's radius (user, 2026-11-18): the collar's tab
        # lets the whole stack float that far that way, so the heads do too. A 45 deg LEAD-IN at
        # the mouth steers them in.
        ga = guide_ang(i)
        uy, uz = at_ang(ga, 1.0)
        hd = EP_HEAD_HOLE
        fin, fout = (GUIDE_FLOAT, GUIDE_FLOAT) if bench else stack_float(i)   # the stack's real float
        for dy, dz in ((at_ang(a) for a in HOLE_ANG["m3"]) if bench
                       else (at_ang(a, STACK_R) for a in STACK_ANG)):   # the stack's heads
            ends = [(y_of(i) + dy - fin * uy, za_i + dz - fin * uz),
                    (y_of(i) + dy + fout * uy, za_i + dz + fout * uz)]
            yc, zc = (ends[0][0] + ends[1][0]) / 2, (ends[0][1] + ends[1][1]) / 2
            heads.append(cq.Workplane("YZ", origin=(xj - 1, yc, zc))
                         .slot2D(fin + fout + hd, hd, ga).extrude(ROD_PLATE[1] - xj + 2))
            if not bench:
                head_ends.append(ends)
            # where a hole stands within two beads of the window, the sliver between them is
            # OPENED (user, 2026-11-12: too little plastic there to print): the CONVEX HULL of the
            # hole and the window is cut, so no knife point is left where a circle meets a side
            # (2026-11-18: the bigger holes met the window at the corners, not only beside it)
            wy0, wy1 = y_of(i) - LANE_HW, y_of(i) + LANE_HW
            wz0, wz1 = za_i + WIN_Z[0], za_i + WIN_Z[1]
            gap = min(math.hypot(max(wy0 - ey, 0.0, ey - wy1), max(wz0 - ez, 0.0, ez - wz1))
                      for ey, ez in ends) - hd / 2
            if gap >= 2 * D.BEAD + EP_HEAD_LEAD and EP_HEAD_LEAD > 0:   # clear of the window: the lead-in, a 45 deg
                lead = (cq.Workplane("YZ", origin=(xj - 0.01, yc, zc))           # stadium funnel
                        .slot2D(fin + fout + hd + 2 * EP_HEAD_LEAD, hd + 2 * EP_HEAD_LEAD, ga)
                        .workplane(offset=EP_HEAD_LEAD + 0.02)
                        .slot2D(fin + fout + hd - 0.04, hd - 0.04, ga).loft())
                heads.append(lead)
            elif gap < 2 * D.BEAD + EP_HEAD_LEAD:     # opened into the window: no lead-in (its
                rh = hd / 2                           # funnel met the hull's sides in points)
                heads.append(_hull_prism_x([(ey, ez, rh) for ey, ez in ends],
                                           [(wy0, wz0), (wy1, wz0), (wy1, wz1), (wy0, wz1)],
                                           xj - 1, ROD_PLATE[1] + 1))
    # the rods' BOSSES: GUIDE_WALL round each seat where it runs beside a lane (strings 4-5, 7-8
    # and 10 have ~0.9 without), to the seat's floor, then a 45 deg cone down to 0.8 of wall --
    # the boss's +X end faces the bed as printed (+X -> -X), so it may not end flat in a lane
    rb = GUIDE_SEAT / 2 + GUIDE_WALL               # (its old size: 2.1 of wall round EP_ROD_SEAT)
    rc = EP_ROD_SEAT / 2 + D.BEAD
    seats = [k for i in (strings if rods else ()) for k in rods_seated(i)] + list(extra_rods)
    for i in seats:
        ry, rz = rod_yz(i)
        xb = ROD_TIP + 0.3
        w = w.union(cyl_x(2 * rb, xb - xj, xj, y=ry, z=rz))
        w = w.union(cq.Solid.makeCone(rb, rc, rb - rc, cq.Vector(xb - 0.01, ry, rz), cq.Vector(1, 0, 0)))
    for c in heads:                       # holes after solids: the bosses stand beside the heads
        w = w.cut(c)
    if head_ends:                         # two heads' holes never run together (1.83 at 50/232)
        assert _head_head_wall() >= D.MIN_WALL_2P, "two stack heads' holes within MIN_WALL_2P"
    # a head's hole within two beads of a rod's seat is OPENED into it (user, 2026-11-23: the 232 ear
    # left ~1 of plastic to the hooked rod's seat): the hull of the two over the hole's depth, as the
    # windows are -- the rod is still gripped deeper in its seat, and the head clears it
    for ends in head_ends:
        for k in sorted(set(seats)):
            ry, rz = rod_yz(k)
            if _seg_dist((ry, rz), *ends) - EP_HEAD_HOLE / 2 - EP_ROD_SEAT / 2 < 2 * D.BEAD:
                w = w.cut(_hull_prism_x([(ey, ez, EP_HEAD_HOLE / 2) for ey, ez in ends]
                                        + [(ry, rz, EP_ROD_SEAT / 2)], [], xj - 1, ROD_PLATE[1] + 1))
    for i in (strings if rods else ()):                            # ...but EP_BRG_CLR off every
        zc = z_level(level(i)) + R                               # bend bearing's rim, where a
        w = w.cut(cyl_y(D.BRG688_OD + 2 * EP_BRG_CLR, 2 * LANE_HW, y_of(i) - LANE_HW,   # boss runs
                        x=X_BEND, z=zc))                         # beside the next row's lane
    for i in seats:
        ry, rz = rod_yz(i)
        w = w.cut(cyl_x(EP_ROD_SEAT, ROD_TIP + 0.3 - (xj - 3), xj - 3, y=ry, z=rz))   # round
        # the CRUSH RIBS at its bottom (ROD_GRIP): three, at the bottom and +-120, each reaching
        # ROD_RIB inside the rod's circle -- the rod, pushed home from -X, stays put
        rr = GUIDE_D / 2 - ROD_RIB
        for a in (270.0, 30.0, 150.0):
            rib = box_at(ROD_GRIP, 0.8, 1.0, x=ROD_TIP + 0.3 - ROD_GRIP / 2, y=0, z=rr + 0.5)
            w = w.union(rib.rotate((0, 0, 0), (1, 0, 0), a - 90).translate((0, ry, rz)))
    a, b = axle_span()
    for nm, zc in axle_zs():                                     # the axles: in from -Y, the stop,
        w = w.cut(teardrop_hole(EP_AXLE_BORE, b - (y0 - 1), axis_point=(X_BEND, y0 - 1, zc),
                                axis_dir=(0, 1, 0), print_up=EP_UP))
        w = w.cut(teardrop_hole(PUSH_D, y1 + 1 - (b - 0.5), axis_point=(X_BEND, b - 0.5, zc),
                                axis_dir=(0, 1, 0), print_up=EP_UP))   # and the push-out hole
    for i in strings:                                           # the fingers' reliefs: off the
        for zc in (z_level(level(i)) + R, D.BRIDGE_BEARING_Z):   # turning outer races, both sides
            yb = y_of(i)
            w = w.cut(_tube_y(SHIELD_D, RACE_D, yb - LANE_HW - COMB_RELIEF, yb - LANE_HW + 0.01, zc))
            w = w.cut(_tube_y(SHIELD_D, RACE_D, yb + LANE_HW - 0.01, yb + LANE_HW + COMB_RELIEF, zc))
    for yc in bar_y():                                           # the bars' ends
        w = w.cut(bar_channel(yc, xj - 1, e["wall0"]))            # pocket + gap
        for zc in EP_SCREW_Z:
            w = w.cut(cyl_x(EP_M3_CLR, e["wall1"] - e["bar_end"] + 1, e["bar_end"], y=yc, z=zc))
            w = w.cut(cyl_x(EP_TUNNEL, xe + 1 - e["wall1"], e["wall1"], y=yc, z=zc))   # a short
            # bridge as printed (the back wall's +X face round the screw), 7.2 across
    # FLAT PAST THE STRINGS (user, 2026-11-14): outside the strings' band the endplate stands only to
    # the top panels' top, so the instrument is flat except where the strings need the height
    from . import deck_v2 as _DK
    ya, yb = ep_raised_y()
    for ys0, ys1 in ((y0 - 1.0, ya), (yb, y1 + 1.0)):
        w = w.cut(box_at(xe - xj + 2, ys1 - ys0, EP_TOP + 1 - _DK.TZ, x=(xj + xe) / 2,
                         y=(ys0 + ys1) / 2, z=(_DK.TZ + EP_TOP + 1) / 2))
    from . import deck_v2_region as _VR
    if only is None:
        w = w.cut(_ob_pocket())                                  # the brain board
        # optical R2's SEAT: the board reaches over the endplate (deck_v2_region.r2_seat_cut): the seat, the pocket,
        # the header's socket, the ribbon's groove down the joint face and the panel's -Y tooth (2026-12-10)
        w = w.cut(_VR.r2_seat_cut(xj))
    w = w.cut(_VR.r2_ep_lip(cut_only=True)).union(_VR.r2_ep_lip())                # TRIAL 2026-12-09 (bronner): the lip over the optical lid's +X tab
    from . import body_adapter_v2 as _BA                         # the +X adapters' sockets
    w = w.cut(_BA.end_cut(1))
    return w


def ep_raised_y() -> tuple:
    """The +X endplate's raised band in y (user, 2026-11-14): the outermost strings' lanes and one
    more FINGER past each (a finger is what stands between two lanes), and wide enough that the
    bridge axle (stock AXLE_L, its top at z 12) keeps its bore: its -Y end flush with the step, its
    +Y end on the AXLE_STOP_T stop wall with the push hole through it."""
    ys = sorted(y_of(i) for i in range(N))
    finger = min(b - a for a, b in zip(ys, ys[1:])) - 2 * LANE_HW
    a, b = axle_span()
    # ...AND AS FAR AS THE OPTICAL BOARD REACHES (user, 2026-12-02: "extend the prism we draw initially
    # for the string rollers to go all the way to the PCB extent"): R2's board runs 11.5 past the
    # band at +Y (its ribbon end), and the raised block beside it ended short, leaving a notch.
    from . import deck_v2_region as _VR
    return (min(ys[0] - LANE_HW - finger, a, _VR.OPT_R2_Y[0]),
            max(ys[-1] + LANE_HW + finger, b + AXLE_STOP_T, _VR.OPT_R2_Y[1]))


@_lru_cache(maxsize=None)
def endplate_full():
    return kept(_endplate)


def assembly_at(t: float, base: list) -> list:
    """assembly(t) from `base`, an assembly (with anything appended to it) at another t: ONLY THE
    DRIVE DEPENDS ON t (assembly() draws _drive(t) first, then parts that stand still), so the drive
    is drawn at t and the rest of `base` is reused as it is -- the same list, in the same order, as
    assembly(t) (the drive-travel gate's input; src.build checked it equal, 2026-11-23)."""
    dr = [(nm, _made(nm, w)) for nm, w in _drive(t)]
    assert [nm for nm, _ in base[:len(dr)]] == [nm for nm, _ in dr], "base does not start with the drive"
    return dr + list(base[len(dr):])


def assembly(t: float = T_OPEN, all_ghosts: bool = False) -> list:
    from .deck_layout import ghosts as _ghosts
    out = _drive(t) + [("endplate", endplate_full())] + endplate_axles()   # the drive FIRST (assembly_at)
    # EVERY PART THE VIEW CAN SHOW OR HIDE IS KEPT ON ITS OWN (user, 2026-11-12): an edit
    # rebuilds the parts whose code or inputs it touched, and nothing else
    out += [_compound("anchor", kept(_anchor))]
    out += [(f"anchor_m4_{k}", w) for k, w in enumerate(kept(_anchor_screws))]
    out += _wall_bars() + [(f"bar_m3_{k}", w) for k, w in enumerate(kept(_bar_screws))]
    out += [(f"bar_washer_{k}", w) for k, w in enumerate(kept(_bar_washers))]
    out += nut_end_parts()                           # the -X endplate and what it holds
    from . import deck_v2 as _DK                     # the top panels and the fret LED stand-in
    out += _DK.parts()
    out = [(nm, _made(nm, w)) for nm, w in out] + list(ui_parts()[0])
    # ob_board, the brain board's courtyard keep-out, is NOT a part of the instrument (owner 2026-12-10: "remove
    # the dummy keep out part and handle that non-visually so it doesn't disturb the instrument model"): it is
    # in gate_only() below, which every overlap gate adds to the model it checks and no view draws
    if all_ghosts:
        out += gate_only()
    # the body AS IT PRINTS (user, 2026-12-02: "I still see the [body] as one selectable part"): its
    # three sections (body_section), each its own part, keyed at the seams
    out += [(f"body_{k}", _made(f"body_{k}", kept(body_section, k))) for k in range(len(body_spans()))]
    out += [(nm, _made(nm, w)) for nm, w in _antenna_parts()]   # the Wi-Fi kit, inside (src.antenna)
    from . import body_adapter_v2 as _BA              # the legs' adapters, one a corner
    out += [(nm, _made(nm, w)) for nm, w in _BA.parts()]
    out += [g for g in _ghosts(y_hi=RAIL_HI)
            if g[0] not in ("ghost_bottom_now", "ghost_pickup") and all_ghosts]   # the pickup is drawn now
    return out


def _nf_part(kind: str, *a) -> cq.Workplane:
    """One part of the nut flex-clamp end, in the world (kept on its own: nut_end_parts)."""
    from .test import nut_endplate_study as E
    S = _NF
    if kind == "endplate":
        return E.endplate()
    if kind == "bar_m3":
        return E.bar_screws()[0][a[0]]
    if kind == "bar_washer":
        return E.bar_washers()[a[0]]
    if kind == "datum":
        w = S.datum()
    elif kind == "floor":
        w = S.floor_bar()
    elif kind == "head_plate":
        w = S.head_plate()
    elif kind == "standoff":
        w = S.standoff(S.X_TIES[a[1]], (2 * a[0] - 1) * S.Y_TIE)
    elif kind == "tie":
        w = S.z_screw(S.X_TIES[a[1]], (2 * a[0] - 1) * S.Y_TIE, bool(a[2]))
    else:
        i = a[0]
        y, g = D.nut_y(i), D.STRING_GAUGE[i]
        if kind == "insert":
            w = S.insert(-g, y)
        elif kind == "shoe":
            w = S.shoe(S.shoe_x(S.contact_z(g, "op")), y)
        elif kind == "screw":
            w = S.screw(y)
        elif kind == "sqnut":
            w = S.nut(S.shoe_x(S.contact_z(g, "op")), y)
        elif kind == "disc":
            w = S.discs(y)[a[1]]
        else:
            raise ValueError(kind)
    return w.translate(E.AT)


def nut_end_parts() -> list:
    """The -X end: the flex-clamp endplate and its steel, every piece its own part (one piece per
    part)."""
    S = _NF
    # the endplate reads the body's frame (the leg adapters' sockets, body_box) and the two nut studies
    # through calls kept cannot see: key it on them by VALUE (2026-11-22: it went stale after the
    # screw axes moved and overlapped the adapters by 65 mm3)
    import hashlib
    import os
    from . import body_adapter_v2 as _BA
    src = hashlib.sha1(b"".join(open(os.path.join(os.path.dirname(__file__), "test", f), "rb").read()
                                for f in ("nut_endplate_study.py", "nut_flex_study.py"))).hexdigest()
    # ... and on what the study reads of THIS module (it imports it at module level, where kept cannot
    # follow): the bar clamp's frame. The bar screws and washers carry the same key (2026-11-24: they
    # stayed M3 x 16 at the old height after the hot-rolled bar moved them)
    ep_key = (tuple(sorted(_BA.frame().items())), src,
              (EP_SCREW_Z, tuple(sorted(kh_x().items())), bar_y(), BAR_T, BAR_T_OVER, BAR_H_OVER, BAR_Z,
               BAR_CLR, EP_TUNNEL, EP_M3_CLR, EP_WASHER, EP_ENGAGE, M3_STOCK))
    out = [("nut_endplate", kept(_nf_part, "endplate", ep_key)), ("nut_datum", kept(_nf_part, "datum")),
           ("nut_floor", kept(_nf_part, "floor")), ("nut_head_plate", kept(_nf_part, "head_plate"))]
    for s in (0, 1):
        for k in range(len(S.X_TIES)):
            out.append((f"nut_standoff_{s}_{k}", kept(_nf_part, "standoff", s, k)))
            out += [(f"nut_tie_{s}_{k}_{top}", kept(_nf_part, "tie", s, k, top)) for top in (0, 1)]
    for i in range(D.N_STRINGS):
        for kind in ("insert", "shoe", "screw", "sqnut"):
            out.append((f"nut_{kind}_{i}", kept(_nf_part, kind, i)))
        n = len(S.discs(D.nut_y(i)))
        out += [(f"nut_disc_{i}_{k}", kept(_nf_part, "disc", i, k)) for k in range(n)]
    out += [(f"nut_bar_m3_{k}", kept(_nf_part, "bar_m3", k, ep_key)) for k in range(2 * len(EP_SCREW_Z))]
    out += [(f"nut_bar_washer_{k}", kept(_nf_part, "bar_washer", k, ep_key)) for k in range(2 * len(EP_SCREW_Z))]
    return out


# What each part is made of, for the viewer's shine (cadkit.web.finishes.made_of): printed
# frames in the instrument's PETG-GF, the bought parts as they are.
MATERIAL = {
    "yoke": "petg-gf", "keyplate": "steel", "keyseat": "steel", "collar": "pctg", "block": "petg-gf", "mplate": "petg-gf",
    "endplate": "petg-gf", "bar_m3": "steel", "bar_washer": "steel", "bridge_axle": "steel", "bridge_brg": "polished", "anchor": "stainless", "anchor_m4": "steel",
    "body": "petg-gf", "adapter": "petg-gf", "wall_bar": "steel", "ob_board": "board",
    "antenna_dipole": "pvc", "antenna_bulkhead": "brass",
    "nut_endplate": "petg-gf", "nut_datum": "stainless", "nut_floor": "stainless", "nut_head_plate": "stainless",
    "nut_standoff": "steel", "nut_tie": "steel", "nut_insert": "stainless", "nut_shoe": "stainless",
    "nut_screw": "steel", "nut_sqnut": "steel", "nut_disc": "steel", "nut_bar_m3": "steel",
    "nut_bar_washer": "steel",
    "nut": "brass", "ball": "brass", "screw": "steel", "rod": "steel", "string": "polished",
    "brg": "polished", "bend_brg": "polished", "bridge_bearings": "polished",
    "bend_axle_ra": "steel", "bend_axle_rb": "steel", "bend_axle_rc": "steel",
    "spring": "stainless", "plug": "petg-gf", "m3": "steel", "col_ins": "brass",
    "coupler": "petg-gf",
    "cpl_m3": "steel", "cpl_insert": "brass", "housing": "petg-gf", "hb": "steel", "insert": "brass",
    "collar_a": "petg-gf", "collar_b": "petg-gf", "ca_m3": "steel", "cb_m3": "steel", "ca_ins": "brass", "cb_ins": "brass", "lid": "petg-gf", "tie_spacer": "aluminium",
    "deck": "pctg-black", "deck_white": "pctg-clear", "fret_board": "board",
    "fret_leds": "nylon",                        # bought 5050s: a moulded white package, its colour kept
    # the +X end (src/deck_v2_region.py): the optical panel, the pickup's piece and fillers, its mount
    "deck_optical": "pctg-black", "deck_pickup": "pctg-black", "deck_filler": "pctg-black",
    "optical_board": "board", "optical_r1": "board", "pickup": "aluminium", "pickup_plate": "petg-gf",
    "optical_j4": "nylon", "optical_idc": "nylon", "optical_idc_ribbon": "pvc",   # the declared ribbon end (deck_v2_region J4)
    "pickup_jack_screw": "steel", "pickup_jack_insert": "brass",
    "pickup_ret_screw": "steel", "pickup_ret_insert": "brass",
    "deck_magnet": "polished", "chassis_magnet": "polished",   # Ni-Cu-Ni plated N52 discs
}


# THE PART NAMES ARE PLAIN (user, 2026-11-14): this is the instrument now, so its parts carry no
# bench prefix. owns() is how the shared tools (check_overlaps, check_sweep, web_materials, the
# build's colours) know a name is this instrument's and ask here.
def owns(name: str) -> bool:
    """Is `name` (indices off) one of this instrument's parts?"""
    b = _re.sub(r"(_\d+)+$", "", name.split("__")[0])
    return b in _OWN or b in _motor_names()


@_functools.lru_cache(maxsize=None)
def _motor_names() -> frozenset:
    """The motor's part names as _motor draws them (indices off): "motor" and "motor_<k>".
    Exact names, not a "motor" prefix: v1's motor_shaft_saw_jig is not ours."""
    from . import components as C
    return frozenset(f"motor_{k}" if k else "motor" for k, *_ in C.motor_parts())


def material_of(base: str):
    """The material of a direct-bench part (its name, indices off), or None."""
    inner = base
    if inner.startswith("motor"):
        if not MOTOR_FINISH:
            from . import components as C
            MOTOR_FINISH.update({k: fin for k, _, _, fin in C.motor_parts()})
        return MOTOR_FINISH.get(inner[6:] if inner != "motor" else "")
    return MATERIAL.get(inner)


def _made(nm: str, w):
    from cadkit.web.finishes import made_of
    m = material_of(_re.sub(r"(_\d+)+$", "", nm))
    return made_of(w, m) if m else w


# ── colours (src.build._color_for asks here for  names) ──────────────────────────────────
# inner name ( and EVERY trailing index group off) -> a key of build._COLORS, or an RGB.
COLORS = {
    "nut": "nut", "ball": "string_nut", "screw": "leadscrew", "brg": "screw_bearing",
    "string": "string", "bridge_bearings": "bridge_bearings", "rod": "guide_rod",
    "bend_brg": "bridge_bearings", "bend_axle_ra": "leadscrew", "bend_axle_rb": "leadscrew",
    "bend_axle_rc": "leadscrew",
    "yoke": (0.39, 0.58, 0.93), "collar": (0.85, 0.45, 0.15),
    "spring": "leg_latch_spring", "plug": (0.85, 0.45, 0.15), "adapter": (0.36, 0.42, 0.46),
    "m3": "set_screw", "col_ins": "nut",
    "coupler": (0.85, 0.45, 0.15), "cpl_m3": "set_screw", "cpl_insert": "nut",
    "housing": (0.30, 0.36, 0.42), "hb": "set_screw", "insert": "nut",
    "collar_a": (0.85, 0.45, 0.15), "collar_b": (0.85, 0.45, 0.15), "ca_m3": "set_screw",
    "cb_m3": "set_screw", "ca_ins": "nut", "cb_ins": "nut", "lid": (0.30, 0.36, 0.42), "tie_spacer": (0.78, 0.79, 0.81), "block": (0.30, 0.36, 0.42), "mplate": (0.30, 0.33, 0.38),
    "endplate": (0.36, 0.30, 0.42), "bar_m3": "set_screw", "bar_washer": "set_screw", "bridge_axle": "set_screw",
    "bridge_brg": "bridge_bearings", "anchor": "nut_plate", "anchor_m4": "set_screw",
    "nut_endplate": (0.36, 0.30, 0.42), "nut_datum": "nut_plate", "nut_floor": "nut_plate",
    "nut_head_plate": "nut_plate", "nut_standoff": "set_screw", "nut_tie": "set_screw",
    "nut_insert": "nut_plate", "nut_shoe": "nut_plate", "nut_screw": "set_screw", "nut_sqnut": "set_screw",
    "nut_disc": "leg_latch_spring", "nut_bar_m3": "set_screw", "nut_bar_washer": "set_screw",
    "antenna_dipole": (0.10, 0.10, 0.12), "antenna_bulkhead": "nut",
    "body": "chassis", "wall_bar": "nut_plate", "keyplate": "nut_plate", "keyseat": "nut_plate", "ob_board": _mask_rgb("green"),
    "deck": (0.16, 0.16, 0.18), "deck_white": (0.95, 0.95, 0.92), "fret_board": _mask_rgb("green"),
    "optical_board": _mask_rgb("green"),        # the stand-in: no mask ordered yet, the fab default
    "optical_r1": _mask_rgb("black"),           # the R1 board in hand (src.wood_bench): ordered black
    "optical_j4": (0.10, 0.10, 0.12), "optical_idc": (0.10, 0.10, 0.12), "optical_idc_ribbon": (0.62, 0.62, 0.64),
    # the +X end (src/deck_v2_region.py): panels as the deck, the pickup's hardware as v1's
    "deck_optical": (0.16, 0.16, 0.18), "deck_pickup": (0.16, 0.16, 0.18), "deck_filler": (0.16, 0.16, 0.18),
    "pickup": (0.10, 0.10, 0.12), "pickup_plate": (0.85, 0.65, 0.30),
    "pickup_jack_screw": (0.55, 0.55, 0.58), "pickup_ret_screw": (0.55, 0.55, 0.58),
    "pickup_jack_insert": (0.80, 0.60, 0.35), "pickup_ret_insert": (0.80, 0.60, 0.35),
    "deck_magnet": (0.78, 0.78, 0.80), "chassis_magnet": (0.78, 0.78, 0.80),
    "fret_leds": (1.0, 0.98, 0.85),
}


# every base name this instrument draws (owns() reads it): the tables above, the drive's parts, and
# the few drawn with no material or colour of their own
_OWN = (set(MATERIAL) | set(COLORS) | {nm for nm, _, _ in _STRING_PARTS}
        | {"string", "bend_axle_ra", "bend_axle_rb", "bend_axle_rc"})


def color_of(base: str, table: dict):
    inner = base
    v = COLORS.get(inner, inner)
    return v if isinstance(v, tuple) else table.get(v)


# ── the gate ────────────────────────────────────────────────────────────────────────────────
_IDX = _re.compile(r"_(\d+)$")


def _base(nm: str):
    m = _IDX.search(nm)
    b, i = (_re.sub(r"(_\d+)+$", "", nm), int(m.group(1))) if m else (nm, None)
    return ("motor" if b.startswith("motor") else b), i


_SAME = {frozenset(p) for p in (
    ("screw", "nut"), ("screw", "brg"), ("screw", "coupler"),
    ("nut_screw", "nut_sqnut"),                     # the clamp screw in its square nut
    ("nut", "yoke"), ("nut", "collar"),
    ("m3", "col_ins"), ("col_ins", "collar"),       # threaded; heat-set (melted in)
    ("m3", "collar"), ("m3", "nut"), ("m3", "yoke"), ("m3", "keyplate"), ("m3", "keyseat"),
    ("spring", "plug"),
    ("yoke", "ball"), ("string", "ball"), ("string", "yoke"),
    ("collar", "spring"), ("brg", "block"), ("coupler", "motor"),
    ("motor", "mplate"), ("motor",), ("coupler", "block"),
    ("cpl_m3", "cpl_insert"),
    ("housing", "brg"), ("collar_a", "brg"), ("collar_b", "brg"),
    ("collar_a", "screw"), ("collar_b", "screw"), ("ca_m3", "collar_a"), ("cb_m3", "collar_b"),
    ("ca_m3", "ca_ins"), ("cb_m3", "cb_ins"), ("ca_ins", "collar_a"), ("cb_ins", "collar_b"),
    ("lid", "brg"), ("lid", "housing"), ("hb", "lid"), ("hb", "tie_spacer"), ("tie_spacer", "housing"),
    ("hb", "housing"), ("hb", "plug"), ("hb", "insert"), ("insert", "plug"),
    ("housing", "plug"))}


def is_intended(a: str, b: str) -> bool:
    (ba, ia), (bb_, ib) = _base(a), _base(b)
    if ia is not None and ia == ib and frozenset((ba, bb_)) in _SAME:
        return True
    pair = {ba, bb_}
    if all(n.startswith("ghost_") for n in pair):
        return True
    bends = {"bend_axle_ra", "bend_axle_rb", "bend_axle_rc", "bend_brg"}
    if "string" in pair and pair & (bends | {"bridge_brg", "bridge_axle", "ghost_keyhead"}):
        return True
    if "bridge_brg" in pair and "bridge_axle" in pair:       # each bridge 688 on its axle
        return True
    if pair == {"nut_standoff", "nut_tie"}:                  # the ties thread into their own standoff
        ka = [int(v) for v in _re.findall(r"\d+", a)[:2]]
        kb = [int(v) for v in _re.findall(r"\d+", b)[:2]]
        return ka == kb
    if "string" in pair and pair & {"nut_datum", "nut_insert"}:      # pinched between them
        return True
    if pair & {"bar_m3", "nut_bar_m3"} and "wall_bar" in pair:   # threaded into the bar ends
        return True
    # the lead's instrument's ghosts (deck, walls, keyhead) stand where this body's own walls,
    # bars and endplates now are: no clash to report against a ghost of the other design
    if any(n.startswith("ghost_") for n in pair) and (pair & {
            "wall_bar", "endplate", "bar_m3", "body", "bridge_axle",
            "bend_axle_ra", "bend_axle_rb", "bend_axle_rc"} or any(n.startswith("nut_") for n in pair)):
        return True
    # the deck panels ARE the lead's deck ghost now, and cap the walls its wall ghosts stand in
    if pair & {"ghost_deck", "ghost_wall_hi", "ghost_wall_lo", "ghost_keyhead"} and pair & {
            "deck", "deck_white", "fret_board", "fret_leds"}:
        return True
    if pair == {"deck", "deck_white"}:      # one print, two filaments: they share faces
        return True
    if "bend_brg" in pair and pair & bends - {"bend_brg"}:      # each 688 on its axle
        return True
    if "rod" in pair and "endplate" in pair:
        return True
    if "anchor_m4" in pair and pair & {"ghost_wall_hi", "ghost_wall_lo", "wall_bar"}:
        return True                                  # (tapped into the bar)
    if "anchor" in pair and pair & {"ghost_wall_hi", "ghost_wall_lo"}:   # sized to THIS body
        return True
    if "anchor" in pair and pair & {"plug", "housing", "hb", "tie_spacer"}:
        return True
    if "ob_board" in pair and any(n.startswith("brain_board") for n in pair):
        return True                                  # the courtyards round his own parts
    return False


def gate_only() -> list:
    """[(name, solid)] CHECKED BY THE OVERLAP GATES AND DRAWN NOWHERE: volumes that are not objects. Today the
    brain board's courtyards and unclipped tails where they reach the endplate (_ob_board): the room the
    endplate pocket is cut to. src.build.gate_only() hands these to the build's gates and the scratch gate."""
    return [("ob_board", _made("ob_board", kept(_ob_board)))]


def gate(ts=(0.0, T_OPEN, 1.0)) -> int:
    """Each spring checked as its whole tube, OD to ID (stricter than the coils, and a helix
    against its neighbours costs minutes)."""
    global COILS
    from cadkit import overlap_check as OC
    COILS = False
    bad = 0
    for t in ts:
        comps = [(nm, cq.Compound.makeCompound(w.vals()) if len(w.vals()) > 1 else w.val())
                 for nm, w in assembly(t, all_ghosts=True)]
        print(f"\n#### travel t = {t:.2f}")
        bad += OC.run(comps, is_intended)
    return bad


if __name__ == "__main__":
    import sys
    print(report())
    if "--gate" in sys.argv:
        sys.exit(gate())
