"""LEVER v2, FIRST PASS (user, 2026-12-01: "design a new lever ... mostly from scratch").

A LAYOUT MODEL: the mechanism at its real sizes, so its height, its reach and its clearances can
be judged. NOT print-ready: no teardrops, no fillets, the joint and the sensor end are stand-ins.

OWN FRAME (a lever is placed several times): the AXLE along Y through the origin, the body's
underside at z = Z_TOP, the springs toward -X, the arm hanging -Z. The knee pushes the arm's
bottom toward -X (angle > 0); the arm folds the other way (angle -90) with nothing resisting.

THE MECHANISM
  * the lever turns on a Ø5 stainless (304) dowel in two 695ZZ ball bearings, one in each cheek;
  * a second dowel, the PIN (Ø4), lies in the lever R_PIN under the axle. It is the one thing the
    feel parts touch;
  * two LANES run -X from the pin, side by side. In each a BLOCK carries a 695ZZ too (the
    roller) that the pin rolls against, and a die spring pushes the block toward the pin;
  ONE BEARING FOR THE WHOLE UNIT (user, 2026-12-14): 695ZZ, 5 x 13 x 4, generic from 123bearing -- the
  684 rollers were over their static rating at full press and the 694 was out of stock;
  * each block is held back by a ROD (an M4 x 40, its head in the end face): where the rod stops
    the block is where that spring's force STARTS (1, 3). Until the pin reaches a roller the
    lever feels nothing from that lane;
  * behind each spring an M4 x 20 through the end block sets how hard it is squeezed: the
    STRENGTH (2, 4). The second lane, set to start later, is the half stop's jump;
  * between the lanes an M4 x 40 comes forward to the pin: the END STOP (5), steel on steel.
All five heads are in the housing's -X end face, 2.5 mm key.

Z IS WHAT THIS IS BUILT ROUND (user: the instrument is near its comfortable thickness). The stack
is  bearing radius over the axle + R_PIN + half a lane under it,  and R_PIN is the trade: the
springs' force is the knee's torque / R_PIN, so a smaller R_PIN is a thinner housing and harder
springs. See report().
"""
from __future__ import annotations

import math

import cadquery as cq

from . import dimensions as D
from .helpers import ball_bearing_y, box_at, cyl_x, cyl_y
from cadkit.fasteners import M3, M4, NUT, NUT_END_SLIP, headed_screw, _rot_z_onto, clearance_cutter, fitted_insert, fitted_insert_cutter, m4_button_screw
from cadkit.holes import shaft_hole, shaft_hole_d, teardrop_hole
from cadkit.supports import printable_bore
from cadkit.mesh_parts import placed

B = D.BEAD
PRINT_UP_BLOCK = (0.0, 0.0, 1.0)             # the blocks lie flat
PRINT_UP_CAP = (1.0, 0.0, 0.0)               # the cap is built -X -> +X, ITS ADJUSTER FACE ON THE BED (user,
                                             # 2026-12-08: both parts want a clear plate): that face is one plane
                                             # (X_CAP_FACE, the jacks inside the block) and the tongue is the cap's,
                                             # the last thing built. It was +X -> -X, the housing standing on its tongue
PRINT_UP_HOUSING = (1.0, 0.0, 0.0)           # the housing and the cap are built -X -> +X (see PRINT_UP)
THROW, FOLD = 30.0, -90.0
ARM_LEN = 100.0                              # the axle to the arm's tip (v1's reach)

AXLE_D, AXLE_L = 5.0, 40.0                   # Ø5 x 40 dowel, 304 (non-magnetic: the magnet is on its end). Ø5 for the
                                             # 695's bore (2026-12-14; was Ø4 in a 694). A stock 5 mm shoulder screw
                                             # (M4, 2.5 key) was looked at and does not fit: its thread would stand
                                             # past the +Y bearing, where there is RING_FLOOR (1.3) before the magnet,
                                             # and a steel one shunts the magnet's field
PIN_D, PIN_L = 4.0, 28.0
R_PIN = 5.0                                  # the pin under the axle: THE trade (see the docstring)
PIN_LEAD = 4.0                               # AT REST THE PIN IS THIS FAR ROUND TOWARD THE SPRINGS, deg (user,
                                             # 2026-12-04: "heavy x 30 with the dowel forward"). Its arm on the
                                             # springs then falls faster over the throw and takes back the springs'
                                             # rise. 4, NOT THE 10 FIRST QUOTED: that sum left out the roller (the pin
                                             # also climbs off the lane's line, which shortens the arm by itself). By
                                             # the model's own contact_x: 0 ends at 1.93 kg, 4 at 1.81, 10 at 1.61
BRG = (13.0, 5.0, 4.0)                       # 695ZZ: od, bore, width (the axle's). Was a 694 (11 x 4 x 4)
ROLL = (13.0, 5.0, 4.0)                      # 695ZZ: the rollers, the same part. Was a 684 (9 x 4 x 4)
BRG_RACE_D = 6.6                             # a 695's inner race: what may bear on it (NSK's shaft abutment, F695)
SPRING = (10.0, 5.0, 30.0)                   # die spring: od, id, free length
# BOTH SPRINGS = HEAVY CLASS, Misumi SWH10-30 (user, 2026-12-04: the lever that feels right holds an even 800 g
# to the half stop and 1800 g after it; 300,000 cycles is life enough). 40.8 N/mm, 294 N for 300,000 cycles (235 N
# for a million). Knee force = spring force * (block travel per radian of lever, from contact_x) / arm. Drawn at
# that feel: main preloaded 2.85 mm (116 N: 0.59 kg at rest, 0.80 at the half stop), half-stop spring preloaded
# 5.16 mm (211 N: a 1.00 kg step, to 1.80); 1.87 at three quarters, 1.81 kg at full press, 214 N and 256 N in the
# springs. Each spring's own range at the knee, screw backed off to the 300,000-cycle limit: main 0.25 .. 1.18 kg,
# the half stop's step 0 .. 1.18 kg
SPRING_RATE = {"main": 40.8, "half": 40.8}   # N/mm
# THE SPRING'S WIRE, FOR THE VIEW (user, 2026-12-04: "an accurate helix ... like we did for the drivetrain ones").
# A die spring is wound from FLAT wire. Misumi publish OD, ID, length and rate, not the wire or the coil count, so
# those are WORKED BACK FROM THE RATE (an estimate, to be counted on the first spring bought): the wire is
# (OD - ID) / 2 = 2.5 across; 1.6 thick with 12 working coils gives 40.2 N/mm by the flat-wire formula
# k = 4 G J / (pi D^3 n) (G 79 GPa, J = 0.197 * 2.5 * 1.6^3, D 7.5) against the published 40.8, and a solid height
# of 22.4 = 25 % of travel, which is the heavy class's limit. One closed coil at each end.
SPRING_WIRE = (2.5, 1.6)                     # across (radial), thick (along the spring)
SPRING_COILS = 12                            # working coils; one more, closed, at each end
WASHER = (9.0, 0.8)                          # DIN 9021 M3, the spring's seat on the screw's tip

CLR = 0.2
LANE = SPRING[0] + 0.6                       # 10.6 square
BLOCK = LANE - 2 * CLR                       # 10.2
WEB_HW = 5.5 * B                             # 4.4: half the web between the lanes (the stop's)
LANE_Y = WEB_HW + LANE / 2                   # 9.7
ROD_W = 7.2                                  # the rail's column beside each lane
RAIL_WALL = 2 * B                            # the rail's wall between the spring and the rod
ROD_Y = LANE_Y + BLOCK / 2 + RAIL_WALL + 2.5 # 18.9: the rod's line, in the rail's channel
CAV_Y = WEB_HW + LANE + ROD_W                # 22.2
HOUS_HW = CAV_Y + 2 * B                      # 23.8
BAY_HW = LANE_Y + BLOCK / 2 + 0.4            # 15.2: the lever's bay between the cheeks
HUB_HW = BAY_HW - 0.4                        # 14.8
HUB_D = AXLE_D + 2 * 1.4                     # 6.8: all the roller leaves round the axle
BRG_Y0 = BAY_HW                              # the +Y bearing: FLUSH with the bay's wall, hard on its shoulder
BRG_PROUD = 0.2                              # the -Y bearing stands this far into the bay with the lever in
BRG_YM = BAY_HW - BRG_PROUD
# INSTALL (user 12-01: no loose key, it is fiddly and hard to service; a LEAD-IN on the lever instead). With the
# lever away the washer pushes the -Y bearing further out (LEAD_FREE more, at most). The hub's -Y end is a CONE:
# sliding the hub up between the bearings, the cone pushes that bearing back against the washer -- a few newtons
# (the washer is ~5-15 N), by hand. Then the dowel in from -Y, the set screw onto it. OUT: set screw slack, the
# 2.5 key through the +Y skin pushes magnet and dowel out, the lever pulls down past the bearing the same way.
LEAD_FREE = 0.5                              # the most the -Y bearing may stand out further with the lever away
LEAD_TIP_D = BRG_RACE_D - 0.6                # 6.0: its flat tip, on the inner race only
# NO WOBBLE WITH TWO BEARINGS (user 12-01: bearings wobble unless loaded; no second pair, cost). The hub is the
# spacer: a foot at each end on the INNER races. The +Y outer race is hard on its shoulder; a WAVE WASHER
# behind the -Y outer race pushes it at the hub, which loads both bearings and takes the play out of both.
FOOT_D = BRG_RACE_D - 0.2                    # 6.4: the hub's feet, on the inner races only
WAVE = (12.8, 10.6, 0.7)                     # the wave washer as it works: od, id, height -- on the 695's outer race.
                                             # NOT SOURCED (a 695 preload washer), ~5-15 N wanted

Z_TOP = BRG[0] / 2 + 0.3 + B                 # 7.6: the body's underside over the axle. 1.0 HIGHER since the 695
                                             # (2026-12-14, was 6.6): its seat and, round the Ø5 dowel, the set
                                             # screw's nut both need it. The board does not move (BOARD_Z)
RELIEF_R = Z_TOP - 0.2                       # 7.4: the 45 deg cone round the -Y tip runs out to here: past the 695's
                                             # outer race (6.5) and the lever's top (FACE_X 7.2)
LANE_Z = -R_PIN
Z_BOT = LANE_Z - LANE / 2 - 2 * B            # -11.9
BAY_ROOF = 1.2

# the cheeks' +X end: 2.5 past the bearing, and a bead past its seat's teardrop flat (the seat lies across the
# build, PRINT_UP_HOUSING +X, so its flat points +X): 9.73 with the 695 (was 8.0 with the 694)
_SEAT_D = shaft_hole_d(BRG[0], (0.0, 1.0, 0.0), PRINT_UP_HOUSING)
X_FRONT = max(BRG[0] / 2 + 2.5, _SEAT_D / 2 * math.sqrt(2.0) - 0.4 + B)
X_BAY = -11.5                                # the bay's -X wall: the web's front, the lanes' mouths
X_LANE0 = -47.0                              # the lanes' -X end: the end block's face
TENS_L, ROD_L, STOP_L = 20.0, 40.0, 40.0
HEAD_H = 2.2
X_TENS_SEAT = X_LANE0 - 5.2 - 2 * B          # the tension screws' recess floor (insert, a wall)
X_END = X_TENS_SEAT - 13.2                   # the end face: 13.2 of recess, the head never proud. 13.2, not 13: the cap
                                             # is then 20.0 long, whole 0.4 layers in its build (it was 19.8, and the
                                             # slicer laid a full layer over its half one)
ROD_RECESS = 5.0

ARM_T = 9.6                                  # the arm along X
PLATE = (-0.5, ARM_T / 2)                    # the arm's root, a plate +X of the pin: its x span
ARM_FULL_Z = -17.0                           # from here down the arm is its whole section

BLOCK_BACK, BLOCK_BODY, FORK_FRONT = 5.5, 6.0, 2.6
# THE 695 ROLLER'S RIM (2026-12-14): 6.5 off its centre, past the body's face (BLOCK_BACK). The body is not moved back
# for it -- that pushed the main spring's back end into the cap and its tension screw onto a jack -- a POCKET in the
# body's middle takes the rim, the fork's gap wide and through the block's height, ROLLER_CLR past the rim
ROLL_POCKET = ROLL[0] / 2 + 0.5              # 7.0: the pocket's floor off the roller's centre (3.0 of body to the seat)
SEAT_D = 1.5
LUG_L = 6.0
# RAIL_L was 28.5 until 2026-12-08: the 62 mm board's J2 solder tails stand through the +Y wall at x -43.4 (TAIL_ROWS),
# where the main block's lug arrived at the knee's full throw (its -X end at x -43.24). Three beads shorter (26.1) it
# stopped at x -40.84, 1.8 clear of a tail's solder. THE 695 ROLLER (2026-12-14) sits 2.0 further -X on the pin, so the
# rail is 2.0 shorter and its -X end, the lug and the rod stay where they were (_RAIL_END_KNEE). The rod runs 13 past
# its insert either way
_RAIL_END_KNEE = -40.84                      # the rail's -X end at the knee's full throw (RAIL_L is set under block_x)
START = {"main": 0.0, "half": 15.0}          # where each lane's force starts, deg (shown)
SIDE = {"main": 1.0, "half": -1.0}           # its side in Y
PRELOAD = {"main": 2.85, "half": 5.16}         # each spring's squeeze at rest, mm (shown)
STOP_AT = THROW


def _rot(w, deg):
    return w.rotate((0, 0, 0), (0, 1, 0), deg)


def pin_xz(deg: float) -> tuple:
    a = math.radians(deg + PIN_LEAD)
    return -R_PIN * math.sin(a), -R_PIN * math.cos(a)


def contact_x(deg: float) -> float:
    """A roller's centre x when it touches the pin at `deg`."""
    px, pz = pin_xz(deg)
    d = (PIN_D + ROLL[0]) / 2
    return px - math.sqrt(d * d - (pz - LANE_Z) ** 2)


# THREE LEVERS, ONE HOUSING (user, 2026-12-03: show the vertical knee lever and the pedals too). Only the LEVER
# part differs -- which way its arm leaves the hub -- and where the rods and the stop are set:
#   knee   the arm hangs -Z, the knee pushes it -X; folds +X under the body.
#   vert   the knee pushes UP: the arm drops to an elbow under the housing and runs -X, 30 deg low at rest
#          (v1: 20 deg of throw, 80 long). Its REST STOP is a post on the lever's +Y end, under the cheek.
#   pedal  the foot pushes DOWN: the arm leaves the bay's open front along +X, level at rest (v1: 20 deg, 89.6).
#          Its top carries a groove along X for the 2.5 key to reach the set screw.
# THE VERTICAL LEVER (user, 2026-12-04: "my lever has 12mm travel"; "the big win is aligning the lever along Y and
# getting the contact area far from the bearing which means less angle for a given amount of travel"; "pointing
# the lever away from the springs so it can travel all the way to the instrument underside"). A LONG arm out the
# bay's open front, like the pedal's, and a SMALL turn: VERT_TRAVEL at the end of VERT_ARM is 6.9 deg. The knee
# pushes UP, which is the pedal's sense upside down: SO THIS UNIT IS BUILT MIRRORED TOP TO BOTTOM -- springs and pin
# ABOVE the axle -- and everything here is drawn in the pedal's frame (pressing = the arm going -Z), the view
# mirroring it. In this frame the arm stands its throw ABOVE level at rest and comes level at full throw; mirrored,
# it hangs its throw under level and comes up level, nothing over or under it.
VERT_TRAVEL, VERT_ARM = 12.0, 100.0
VERT_BODY_GAP = 0.4                          # THE ARM, LEVEL AT FULL THROW, IS THIS FAR UNDER THE BODY, as the knee
                                             # lever is folded (user, 2026-12-04: it sat 3.7 away). The axle cannot
                                             # go up -- the springs are over it -- so the ARM is set up on the hub
THROWS = {"knee": THROW, "vert": math.degrees(math.asin(VERT_TRAVEL / VERT_ARM)), "pedal": 20.0}
ARM_LENS = {"knee": ARM_LEN, "vert": VERT_ARM, "pedal": 89.6}
PEDAL_Z = (-8.2, 2.5)                        # the pedal arm's section in z


def start_of(lane: str, kind: str = "knee") -> float:
    return 0.0 if lane == "main" else THROWS[kind] / 2


def block_x(lane: str, deg: float, kind: str = "knee") -> float:
    """The lane's roller centre at `deg`: on its rod's stop, or pushed back by the pin."""
    st = start_of(lane, kind)
    rest = contact_x(st)
    return rest if deg <= st else min(rest, contact_x(deg))


RAIL_L = round(block_x("main", THROW) - BLOCK_BACK - _RAIL_END_KNEE, 2)   # 24.1 (was 26.1 with the 684)
assert RAIL_L - LUG_L >= 13.0 + 2.0, "the rod's channel must take its 13 past the insert"
# WHERE THE 695 ROLLERS GO (2026-12-14): the furthest -X a roller's centre comes (any kind, full throw), and the nearest
# it comes to the axle (on its stop, at rest: the hub is round, so the lever's angle does not matter)
ROLLER_CLR = 0.3
ROLLER_X_MIN = min(block_x(ln, THROWS[k], k) for k in THROWS for ln in ("main", "half"))
ROLLER_R_MIN = min(math.hypot(block_x(ln, 0.0, k), LANE_Z) for k in THROWS for ln in ("main", "half"))
HUB_GROOVE_D = 2 * (ROLLER_R_MIN - ROLL[0] / 2 - ROLLER_CLR)              # 6.7: the hub, where a roller passes it


# ── the printed parts ─────────────────────────────────────────────────────────────────────────
# THE END CAP (user, 2026-12-03). Closed, the lanes trapped their blocks: a block's rail reaches |y| 21.6, the bay's
# mouth is 15.2 wide, and the end block was solid. So the housing ends at X_LANE0, its lanes open at -X, and the
# end block is a CAP, no wider than the housing (user: "we can't afford to make the assembly any wider"):
#   * LOCATED by a rectangular TONGUE on the housing's end face, in the band over the lanes, that the cap's pocket
#     slots onto ("similar to how the endplates attach to the chassis"). It holds Y and Z only. It is broken in
#     the middle, where the clamp screw passes.
#   * HELD along X by ONE CLAMP SCREW in the middle web: an M3 socket head (the 2.5 key) through the cap into an
#     M3 insert used as a NUT (user, 2026-12-03): it DROPS IN from a slot in the housing's top onto the screw's
#     axis, and the screw pulls it -X onto the slot's wall (CLAMP_WALL thick: that wall carries the clamp). The
#     body closes the slot over it once the lever is on, so it stays put with the cap off. The other screws cannot hold it: at rest each spring's push
#     on its tension screw (-X) and its rod's pull (+X) cancel in the cap, but with the knee pushing the block
#     leaves its rod and the spring pushes the cap -X, up to spring_force(1.0) a lane, and the end stop's head
#     floats (it is set by turning). The clamp takes both lanes at full throw, ~400 N.
#   * The cap goes on along +X. The tension screws' nuts sit in its +X face, each spring's washer in a
#     counterbore there; with the tension screws backed off each spring has 0.5 of room, nothing to push against.
TONGUE_HW, TONGUE_Z, TONGUE_L = 17.5, (2.4, 4.8), 2.0   # |y| reach, z span (3 beads), run along -X
TONGUE_GAP = 4.4                             # |y|: the tongue's halves stop here, either side of the clamp
CLAMP_Z, CLAMP_L = 2.8, 30.0                 # the clamp screw's height (its slot's floor over the end stop's head
                                             # room), its length: through the cap, the wall and the nut
CLAMP_HEAD = (5.5, 3.0)                      # ISO 4762 M3: head od, height
CLAMP_WALL = 4 * B                           # 3.2: the end face to the nut's slot (the insert's annulus pushes
                                             # ~400 N through it: ~8 MPa of shear round the hole)


# THE JOINT TO THE BODY, A STAND-IN (user's sketch, 2026-12-04: "we'll need to adjust all the joinery to use a
# shape like this"): HOOK RAILS that run along the INSTRUMENT'S X on every lever. In section a rail climbs at 45
# degrees from the face, runs flat, drops, and is undercut on that one side -- a hook. It prints whichever way the
# rail lies in the part: along the build it is a plain prism, and ACROSS the build (the vertical lever, which lies
# along Y) the ramp is the side printed first and the undercut opens the way the layers go, so nothing hangs flat
# (a tee would, on its first side). Every hook opens toward the player (instrument -Y), so the body's slots are
# one shape. Sizes are the old tees' (2.8 high, a 1.6 lip 1.2 off the face); the real joint is not designed.
# THE REAL SECTION IS CADKIT'S (lead, 2026-12-05: draw the body side): cadkit.joinery.joint for a tenon built
# SIDEWAYS -- its "arrow", a 45 deg ramp on the side printed first and one hook on the other, which is the user's
# sketch. One joint for every lever, so the body's slots are one shape. The vertical housing is the half that needs
# it (built along its own X, across its rails); the standard housings and the body are built ALONG the rails, where
# any section prints: the body half is declared "axial" (cadkit's side + axial pairing, 2026-12-05).
# JOINT_W: SIZED TO THE BODY'S FLOOR (lead, 2026-12-05). The floor is 4.8 thick everywhere (measured on the build's
# body_0/1/2) with motors, drivers and the anchor 0.5-0.8 over it; no ribs under the body, no rails on it (the
# user's rule: the chassis face flat, nothing for one station). A slot is JOINT_W + 0.3 deep. A two-bead stem
# (4.8 across) goes through the floor by 0.3, and no whole-bead size gives both a two-bead stem and a two-bead
# roof, so THE ROOF WINS: 2.4 across -- a slot 2.7 deep with 2.1 of floor over it, a ONE-BEAD STEM (0.8) and a
# 0.8 hook. Given up: the stem's second bead (a broken stem is a lever part to reprint; a slot through the floor
# is the body). Each standard rail is ~59 long: 47 mm2 of stem a rail.
from cadkit.joinery import PrintSpec, joint as _cadkit_joint
JOINT_W = 3 * B                              # 2.4
JOINT = _cadkit_joint(JOINT_W, 10.0, PrintSpec(0.8, "petg-gf", "side"), PrintSpec(0.8, "petg-gf", "axial"))
JOINT_ROOT = 1.0                             # the tenon's root, into its housing
JOINT_Y = 15.0                               # the standard levers' two rails, along the unit's X
JOINT_X1 = -8.0                              # .. which stop here: in front of it the roof is open for the fold
JOINT_VERT_X = (-40.0, -18.0)                # the vertical lever's two, ACROSS the unit, over its lanes' roof (the
                                             # bay is open on top in front of them). The housing is built from its
                                             # lanes' open end toward the front (PRINT_UP), so the ramps face -X
SLOT_WALL = 3 * B                            # the stand-in body strip round a slot: beside it and over it
# WHAT HOLDS THE UNIT ALONG ITS RAILS (lead, 2026-12-05: the one 2.5 key, stock screws, no new tool). The body's slots
# run the instrument's length and carry nothing for one station (user: levers install anywhere), so the lock is the
# unit's own: a JACK -- an M4 x 8 button screw standing in a TAB of the unit, in an M4 insert used as a nut, its tip
# on the body's underside. Turned in, it pushes the unit off the body and so pulls the hooks down hard on the slots'
# lips: friction on the hooks and on the tip holds it, and the joint's play is gone. Reached with the 2.5 key
# square-on from the open side under the instrument, the unit in place. A standard unit has two, on tabs off the
# cap's adjuster face over the rod heads' row (the key still reaches every head under them); the vertical unit one,
# on a tab off its housing's free side. NOT A POSITIVE STOP: nothing but friction -- ~0.6 x the jacks' push, by my
# sum 180 N for two at 150 N each against the ~50 N a 5 kg shove puts along the rails. Not print- or bench-tested.
JACK_L = 8.0                                 # the screw: M4 x 8 (stock, D.M4_BUTTON_STOCK_L)
TAB = (9.6, 9.6)                             # the tab: out from the face it stands on, across
TAB_T = Z_TOP - (LANE_Z + LANE / 2)          # 6.3: as thick as the band over the lanes
JACK_Y = JOINT_Y                             # the standard unit's two, under its rails' lines
VERT_JACK_X = sum(JOINT_VERT_X) / 2           # the vertical unit's: BETWEEN its two rails, so its tip is on solid body
                                             # and not in a slot. Its tab runs from the bed (PRINT_UP: the lanes' open
                                             # end) to just past the jack, so nothing of it starts in mid-air
assert JACK_L in D.M4_BUTTON_STOCK_L
X_CAP_FACE = X_END - TAB[0]                  # the standard cap's adjuster face: the block runs out to where the tabs
                                             # ended, so the jacks stand IN it and the face is flat for the bed. Every
                                             # head's recess runs on through it (the heads sit where they did, TAB[0]
                                             # deeper from the face). The vertical unit's cap has no jack: it ends at X_END
JACK_HEAD_D = 8.4                            # the jack's head goes in from below, and the key after it: as the recesses


def _jack_sites(vert: bool) -> list:
    """(x, y, top z, the tab's box) for each jack."""
    if vert:
        yc = HOUS_HW + TAB[0] / 2                      # on the face the board is NOT on (it is on -Y: _turned)
        x1 = VERT_JACK_X + TAB[1] / 2
        return [(VERT_JACK_X, yc, -Z_BOT, box_at(x1 - X_LANE0, TAB[0] + 0.01, TAB_T, x=(x1 + X_LANE0) / 2, y=yc - 0.005,
                                                 z=-Z_BOT - TAB_T / 2))]
    xc = X_END - TAB[0] / 2
    return [(xc, k * JACK_Y, Z_TOP, box_at(TAB[0] + 0.01, TAB[1], TAB_T, x=xc + 0.005, y=k * JACK_Y, z=Z_TOP - TAB_T / 2))
            for k in (1, -1)]


def _with_jacks(w: cq.Workplane, vert: bool) -> cq.Workplane:
    """The tabs on, each with its nut's pocket (from the top: the jack's push seats the nut on the pocket's floor)
    and the screw's way, as teardrops for the part's build direction."""
    up = PRINT_UP_HOUSING if vert else PRINT_UP_CAP
    for x, y, top, tab in _jack_sites(vert):
        w = w.union(tab)
        if not vert:                                       # in the block: the head's and the key's way up from below
            w = w.cut(printable_bore(JACK_HEAD_D, top - TAB_T - Z_BOT + 0.5, (x, y, Z_BOT - 0.5), (0, 0, 1), up))
        w = w.cut(fitted_insert_cutter(M4, (x, y, top), (0, 0, -1), NUT, overshoot=0.2, roof=False, print_up=up))
        w = w.cut(clearance_cutter(M4, (x, y, top), (0, 0, -1), TAB_T + 0.5, overshoot=0.5, print_up=up))
    return w


def jack_parts(vert: bool = False) -> list:
    """The jacks' screws (tips on the body's underside, heads down) and inserts, in the unit's frame as built."""
    out = []
    for i, (x, y, top, _tab) in enumerate(_jack_sites(vert)):
        out.append((f"lv_jack_{i}", placed(m4_button_screw(JACK_L), lambda w, x=x, y=y, top=top:
                                           w.rotate((0, 0, 0), (1, 0, 0), 180.0).translate((x, y, top - JACK_L - HEAD_H)))))
        out.append((f"lv_jack_insert_{i}", fitted_insert(M4, (x, y, top), (0, 0, -1))))
    return out


def _joint_half(length: float, mortise: bool) -> cq.Workplane:
    """A rail (or its slot's cutter) of `length`, in the joint's own frame, centred across: along +X from 0, the
    mating plane z = 0, the ramp toward -Y and the hook toward +Y."""
    w = JOINT.mortise(JOINT_ROOT + 1.0, length=length) if mortise else JOINT.tenon(JOINT_ROOT, length=length)
    bb = JOINT.tenon(JOINT_ROOT, length=length).val().BoundingBox()
    return w.translate((0, -(bb.ymin + bb.ymax) / 2, 0))


def _joint_sites(vert: bool) -> list:
    """(length, place) for each rail: `place` takes the joint's frame to the unit's. Hooks open toward the player:
    the unit's -Y on a standard lever; the vertical lever's +X (it lies turned, its +X toward the player)."""
    if vert:
        return [(2 * HOUS_HW, lambda w, xc=xc: w.rotate((0, 0, 0), (0, 0, 1), -90.0).translate((xc, HOUS_HW, -Z_BOT)))
                for xc in JOINT_VERT_X]
    return [(JOINT_X1 - X_END, lambda w, yc=yc: w.rotate((0, 0, 0), (0, 0, 1), 180.0).translate((JOINT_X1, yc, Z_TOP)))
            for yc in (JOINT_Y, -JOINT_Y)]


def _rails(vert: bool = False) -> cq.Workplane:
    w = None
    for length, place in _joint_sites(vert):
        r = place(_joint_half(length, False))
        w = r if w is None else w.union(r)
    return w


def body_slots(vert: bool = False, shift=(0.0, 0.0, 0.0)) -> cq.Workplane:
    """THE BODY SIDE, A STAND-IN: a strip of body over each rail with cadkit's slot in it, open at both ends (the
    unit slides on along the rails and is held by its jacks), and a block of plain body over each jack. `shift` moves
    them, for joint_check()."""
    w = None
    for length, place in _joint_sites(vert):
        bb = _joint_half(length, False).val().BoundingBox()
        strip = box_at(length, bb.ylen + 2 * SLOT_WALL, JOINT.height + SLOT_WALL, x=length / 2, z=(JOINT.height + SLOT_WALL) / 2)
        r = place(strip.cut(_joint_half(length + 2.0, True).translate((-1.0, 0, 0))))
        w = r if w is None else w.union(r)
    for x, y, top, _tab in _jack_sites(vert):              # .. and plain body over each jack
        w = w.union(box_at(TAB[1], TAB[1], TAB_T, x=x, y=y, z=top + TAB_T / 2))
    return w.translate(shift)


COUPON_L, COUPON_FLOOR = 40.0, 6 * B         # the fit coupon: its length; the body's floor, 4.8


def joint_coupon() -> dict:
    """THE FIT COUPON (lead, 2026-12-05; NOT QUEUED -- print STEPs go out only when the user asks): a strip of floor
    as thick as the body's with the slot in it, built along the slot as the body is, and a strip with the rail on
    it, built ACROSS the rail as the vertical housing is (the hard case; a standard housing's rail prints any way).
    Each as it lies in the joint's frame, with the direction it is built in."""
    w = _joint_half(COUPON_L, False).val().BoundingBox().ylen + 2 * SLOT_WALL
    slot = box_at(COUPON_L, w, COUPON_FLOOR, x=COUPON_L / 2, z=COUPON_FLOOR / 2).cut(
        _joint_half(COUPON_L + 2.0, True).translate((-1.0, 0, 0)))
    rail = box_at(COUPON_L, w, 4 * B, x=COUPON_L / 2, z=-2 * B).union(_joint_half(COUPON_L, False))
    return {"lv_joint_slot": (slot, (1.0, 0.0, 0.0)), "lv_joint_rail": (rail, (0.0, 1.0, 0.0))}


def joint_check(vert: bool = False) -> list:
    """(what, mm3 shared, wanted) for the rails in their slots: free as drawn and slid along the rails; caught when
    pulled off the body or pushed either way across."""
    h = housing(vert)
    along = (0.0, 5.0, 0.0) if vert else (5.0, 0.0, 0.0)
    across = (1.0, 0.0, 0.0) if vert else (0.0, 1.0, 0.0)
    vol = lambda sh: sum(x.Volume() for x in h.intersect(body_slots(vert, sh)).vals() if hasattr(x, "Volume"))
    rows = [("as drawn", vol((0, 0, 0)), False), ("slid 5 along the rails", vol(along), False),
            ("body lifted 1 off the unit", vol((0, 0, 1.0)), True),
            ("body pushed 1 across, one way", vol(tuple(1.0 * a for a in across)), True),
            ("body pushed 1 across, the other", vol(tuple(-1.0 * a for a in across)), True)]
    return [(w, v, want, (v > 0.05) == want) for w, v, want in rows]


# THE VERTICAL LEVER'S HOUSING AND CAP (vert=True) are the standard ones MIRRORED TOP TO BOTTOM inside -- lanes,
# pin and bay above the axle (see THROWS) -- with what belongs to a side put back where it belongs: THE JOINT ON
# TOP, ITS RAILS ALONG THE INSTRUMENT'S X (user, 2026-12-04: "it needs to go on top"; "it needs to point along X"), and the board's clips at the board's own
# height, since the board stays upright on the axle with its plugs opening down. That leaves the board VERT_APRON
# under this housing's bottom, on an apron let down from the +Y face.
# OPEN: (1) the terminals' tails stand 2.5 behind the board and this housing's +Y rail cavity is 1.6 behind the
# face at their height (in the standard housing it is solid roof there): the groove is drawn VERT_GROOVE deep, a
# bead left, and THE TAILS DO NOT FIT IT -- the board has to stand ~1.9 off this face, the magnet with it.
# (2) the clamp's nut slot opens downward here: the nut drops out when the screw is out.
# 2026-12-08 (user: "can we move the board to the opposite side of the LKV so it can rotate and stop upping the -z
# extent" / "Yes draw it"): THE VERTICAL LEVER IS THE STANDARD UNIT TURNED HALF ROUND ITS OWN X, board and all, not
# a mirrored one with the board left behind. The board is 5.8 over the axle and 11.1 under it; turned, that is 11.1
# over and 5.8 under, inside this housing's 11.9 and 6.6 -- so NOTHING HANGS UNDER THE HOUSING, the apron is gone,
# and (1) is closed: the tails stand into the same window as the standard housing's. The board, the magnet and the
# dowel's way are on the -Y face; the jack moved to +Y. A turn, not a mirror: the same board, bearings and lever.


def _turned(w):
    """Half a turn about the unit's X: the standard unit as the vertical lever carries it."""
    return w.rotate((0, 0, 0), (1, 0, 0), 180.0)


NUT_PINCH, NUT_PINCH_H = 0.25, 1.0           # the ridges at the nut slot's mouth: a side, high. NOT PRINT-TESTED
REST_X, REST_KEY, REST_GAP = Z_TOP, 2.5, 0.05   # the rest stubs: from this x to the front (outside the hub's sweep,
                                             # FACE_X, by 0.4); the key's way left open, |y|; off the arm at rest
_az1 = Z_BOT + VERT_BODY_GAP + PEDAL_Z[1] - PEDAL_Z[0]        # the vertical arm's top face before it is turned (lever())
REST_Z = _az1 * math.cos(math.radians(THROWS["vert"])) + X_FRONT * math.sin(math.radians(THROWS["vert"]))   # .. at
                                             # rest, at the housing's front edge: where the stubs' undersides are
VERT_APRON = Z_TOP + Z_BOT                   # -5.3: the mirrored housing's bottom (-Z_TOP) to the board's (Z_BOT)


def _whole(tees: bool = True, x_face: float = X_END) -> cq.Workplane:
    """The housing as one block with every bore in it: housing() and cap() are its two halves. `x_face`: where the
    block's -X face is (the standard cap's is X_CAP_FACE); the recesses run out to it."""
    L = X_FRONT - x_face
    h = box_at(L, 2 * HOUS_HW, Z_TOP - Z_BOT, x=(X_FRONT + x_face) / 2, z=(Z_TOP + Z_BOT) / 2)
    if tees:
        h = h.union(_rails())
    # THE ROOF IS OPEN IN FRONT OF THE AXLE, the bay's whole width: folded, the arm's +X face lies FACE_X over
    # the axle, 0.4 under the body. The cheeks stay tied by the roof behind the axle and by the web
    h = h.cut(box_at(X_FRONT + FACE_X + 0.6 + 1, 2 * BAY_HW, 4.0, x=(X_FRONT + 1 - FACE_X - 0.6) / 2, z=Z_TOP + 0.5 - 2.0 + 0.5))
    # the lever's bay: open below and at +X, a roof over the hub
    h = h.cut(box_at(X_FRONT - X_BAY + 1, 2 * BAY_HW, Z_TOP - BAY_ROOF - Z_BOT + 1,
                     x=(X_FRONT + 1 + X_BAY) / 2, z=(Z_TOP - BAY_ROOF + Z_BOT - 1) / 2))
    for s in (1, -1):
        # a lane and its rail's column, one cavity
        y0, y1 = s * WEB_HW, s * CAV_Y
        # (it overlaps the bay by 0.01 and ends ON X_LANE0: centred, it ran 0.005 into the cap and left a 0.005 step
        # on the cap's bed face)
        h = h.cut(box_at(X_BAY - X_LANE0 + 0.01, abs(y1 - y0), LANE, x=(X_BAY + X_LANE0) / 2 + 0.005, y=(y0 + y1) / 2, z=LANE_Z))
        # THE ROLLER'S WAY INTO THE LANE (2026-12-14): the 695 is 13 across and the lane 10.6 tall, so where the roller
        # runs back past the bay's wall the lane is let up over it and opened through the floor under it (a 0.1 floor
        # would be left). Only the roller's own width, ROLLER_CLR round it
        x0, zt = ROLLER_X_MIN - ROLL[0] / 2 - ROLLER_CLR, LANE_Z + ROLL[0] / 2 + ROLLER_CLR
        h = h.cut(box_at(X_BAY - x0 + 0.01, ROLL[2] + 2 * ROLLER_CLR, zt - Z_BOT + 1.0, x=(X_BAY + x0) / 2 + 0.005,
                         y=s * LANE_Y, z=(zt + Z_BOT - 1.0) / 2))
        # the tension screw: its insert (a nut: pushed -X onto the pocket's floor), its way, its recess
        p = (X_LANE0, s * LANE_Y, LANE_Z)
        h = h.cut(fitted_insert_cutter(M4, p, (-1, 0, 0), NUT, overshoot=0.2, roof=False))
        h = h.cut(clearance_cutter(M4, p, (-1, 0, 0), X_LANE0 - x_face, overshoot=0.5))
        h = h.cut(printable_bore(8.4, X_TENS_SEAT - x_face + 0.5, (x_face - 0.5, s * LANE_Y, LANE_Z), (1, 0, 0), PRINT_UP_HOUSING))
        # the rod: clear through the end block, its head's recess
        h = h.cut(printable_bore(5.0, X_LANE0 - x_face + 1, (x_face - 0.5, s * ROD_Y, LANE_Z), (1, 0, 0), PRINT_UP_HOUSING))
        h = h.cut(printable_bore(8.4, X_END + ROD_RECESS - x_face + 0.5, (x_face - 0.5, s * ROD_Y, LANE_Z), (1, 0, 0), PRINT_UP_HOUSING))
        # the bearing's seat, from the bay; the axle's way on through the +Y cheek only
        depth = BRG[2] + (0.0 if s > 0 else WAVE[2] - BRG_PROUD)   # +Y: hard on its shoulder; -Y: the washer behind
        # cadkit's seat cutter (user, 2026-12-08: "the bearing holes aren't using cadkit's hole cutter"): the housing
        # is built along X, so the seat lies sideways -- a teardrop, at the size measured for a sideways seat
        # (holes.SHAFT_FIT_TEARDROP). It was a round 11.1. NOT PRINT-TESTED on a bearing
        h = h.cut(shaft_hole(BRG[0], depth, (0.0, BAY_HW if s > 0 else -BAY_HW - depth, 0.0), (0, 1, 0), PRINT_UP_HOUSING))
    # THE DOWEL GOES IN FROM -Y, through the -Y cheek; the +Y cheek is CLOSED by its own outer bead (SKIN), with
    # only the 2.5 key's hole in it: the dowel's way back out is that key, pushing on the magnet
    # .. a TEARDROP: it lies across the build (PRINT_UP +X)
    h = h.cut(teardrop_hole(AXLE_D + 0.3, 2 * HOUS_HW + 2.0, (0.0, -HOUS_HW - 1.0, 0.0), (0.0, 1.0, 0.0), PRINT_UP_HOUSING))
    # the end stop: its insert in the web's front (pushed -X onto its floor), its way, its head's room
    p = (X_BAY, 0.0, LANE_Z)
    h = h.cut(fitted_insert_cutter(M4, p, (-1, 0, 0), NUT, overshoot=0.2, roof=False))
    h = h.cut(clearance_cutter(M4, p, (-1, 0, 0), X_BAY - x_face, overshoot=0.5))
    xt = contact_stop_tip(STOP_AT)
    h = h.cut(printable_bore(8.4, 9.5, (xt - STOP_L - HEAD_H - 4.0, 0.0, LANE_Z), (1, 0, 0), PRINT_UP_HOUSING))   # 9.5: to the vertical lever's stop (6.9 deg)
    h = h.cut(printable_bore(RING[0] + 1.0, HOUS_HW - (BRG_Y0 + BRG[2]) + 1.0, (0.0, BRG_Y0 + BRG[2] - 0.01, 0.0), (0, 1, 0), PRINT_UP_HOUSING))   # the magnet's and its ring's pocket: from the bearing's seat to the skin
    return h


def _apron(x0: float, x1: float) -> cq.Workplane:
    """The vertical lever's: the +Y face let down from the mirrored housing's bottom to the board's bottom edge."""
    return box_at(x1 - x0, 2 * B, -Z_TOP - Z_BOT + 0.01, x=(x0 + x1) / 2, y=HOUS_HW - B, z=(Z_BOT - Z_TOP) / 2)


def _board_hold(x0: float, x1: float, hooks) -> tuple:
    """(what to add, what to cut) on the +Y face from x0 to x1: the clips over the board's top and bottom edges
    in the x spans `hooks`, the tails' window (TAIL_ROWS) where it falls between x0 and x1."""
    t, reach, c = LIP
    y0, y1 = HOUS_HW, HOUS_HW + PCB_T + c + t                  # the face; the lip's outside

    def ell(xa, xb, top):                                      # an L: a bar past the board's edge, a lip over its face
        za, zb = (BOARD_Z[1] + c, Z_TOP) if top else (Z_BOT, BOARD_Z[0] - c)
        bar = box_at(xb - xa, y1 - y0 + 0.01, zb - za, x=(xa + xb) / 2, y=(y0 + y1) / 2 - 0.005, z=(za + zb) / 2)
        zl = (BOARD_Z[1] - reach, zb) if top else (za, BOARD_Z[0] + reach)
        return bar.union(box_at(xb - xa, t, zl[1] - zl[0], x=(xa + xb) / 2, y=y1 - t / 2, z=sum(zl) / 2))
    add = None
    for xa, xb in hooks:                                       # CLIPS AT THE CORNERS ONLY, top and bottom: a terminal's
        for top in (True, False):                              # body and its plug fill the face's whole height
            e = ell(xa, xb, top)                               # (10.1 + 7.3 of 16.9 + a bead), so no lip passes them
            add = e if add is None else add.union(e)
    za, zb = TAIL_Z[0] - TAIL_SIDE, TAIL_Z[-1] + TAIL_SIDE
    xa, xb = max(x0, TAIL_ROWS[0] - TAIL_SIDE) - 0.01, TAIL_ROWS[1] + TAIL_SIDE
    zm, hz = (za + zb) / 2, (zb - za) / 2
    # a pentagon in XZ: square to xb, then the gable (it closes over the build, +X)
    cut = (cq.Workplane("XZ").polyline([(xa, za), (xb, za), (xb + hz, zm), (xb, zb), (xa, zb)]).close()
           .extrude(-(TAIL_DEPTH + 0.01)).translate((0, HOUS_HW - TAIL_DEPTH, 0)))
    return add, (cut if x1 > xa else None)


def housing(vert: bool = False) -> cq.Workplane:
    """From the lanes' open ends (X_LANE0) to the front, the tongue and the clamp's insert in its end face."""
    big = 4 * HOUS_HW
    h = _whole(not vert).intersect(box_at(X_FRONT - X_LANE0 + 2, big, big, x=(X_FRONT + X_LANE0) / 2 + 1))
    for s in (1, -1):
        # THE TONGUE IS THE CAP'S (2026-12-08); here its pocket, open on this part's bed face. Its end is a BRIDGE
        # in the build: 0.4 over the tongue's end, and 2.4 deep is whole layers
        y0, y1 = s * (TONGUE_GAP - CLR), s * (TONGUE_HW + CLR)
        h = h.cut(box_at(TONGUE_L + 2 * CLR + 0.5, abs(y1 - y0), TONGUE_Z[1] - TONGUE_Z[0] + 2 * CLR,
                         x=X_LANE0 + (TONGUE_L + 2 * CLR - 0.5) / 2, y=(y0 + y1) / 2, z=sum(TONGUE_Z) / 2))
    x_nut = X_LANE0 + CLAMP_WALL
    h = h.cut(clearance_cutter(M3, (X_LANE0 - 1, 0.0, CLAMP_Z), (1, 0, 0), X_END + CLAMP_L - X_LANE0 + 2.5))
    nut = fitted_insert_cutter(M3, (x_nut, 0.0, CLAMP_Z), (1, 0, 0), NUT, roof=False)
    d, L = M3.insert_pocket_d(NUT, (1, 0, 0), None), M3.insert_l + NUT_END_SLIP
    h = h.cut(nut).cut(box_at(L, d, Z_TOP - CLAMP_Z + 1.0, x=x_nut + L / 2, z=(Z_TOP + 1.0 + CLAMP_Z) / 2))   # its slot
    if vert:
        # THE NUT'S SLOT OPENS DOWNWARD ON THIS ONE (the lanes are over it, the stop's screw through the web): two
        # RIDGES pinch its mouth, NUT_PINCH a side, so the nut is pressed in past them and stays with the screw out
        for k in (1, -1):
            h = h.union(box_at(L, NUT_PINCH + 0.01, NUT_PINCH_H, x=x_nut + L / 2, y=k * (d / 2 - NUT_PINCH / 2 + 0.005),
                               z=Z_TOP - NUT_PINCH_H / 2))
        # ITS REST STOP (lead, 2026-12-04): the arm hangs on gravity, so at rest its root lies on two STUBS that
        # reach in from the cheeks across the bay's front, where the knee lever's roof is open for the fold (this
        # one never folds). They leave the middle clear for the 2.5 key to the set screw
        zr = REST_Z + REST_GAP
        for k in (1, -1):
            h = h.union(box_at(X_FRONT - REST_X, BAY_HW - REST_KEY + 0.01, Z_TOP - zr, x=(X_FRONT + REST_X) / 2,
                               y=k * (BAY_HW + REST_KEY) / 2, z=(Z_TOP + zr) / 2))
    add, cut = _board_hold(X_LANE0, BOARD_X[1] + LIP[2], HOOKS_X)
    h = h.union(add).cut(cut)
    # the board's stop at its +X end: a bead on the face
    h = h.union(box_at(X_FRONT - BOARD_X[1] - LIP[2], PCB_T + 0.01, Z_TOP - Z_BOT, x=(X_FRONT + BOARD_X[1] + LIP[2]) / 2,
                       y=HOUS_HW + PCB_T / 2 - 0.005, z=(Z_TOP + Z_BOT) / 2))
    return _with_jacks(_turned(h).union(_rails(True)), True) if vert else h


def cap(vert: bool = False) -> cq.Workplane:
    """The end block: the five adjusters' heads and the clamp's in its -X face, the tension nuts in its +X face,
    the tongue's pocket."""
    xf = X_END if vert else X_CAP_FACE
    c = _whole(x_face=xf).intersect(box_at(X_LANE0 - xf + 2, 2 * HOUS_HW + 2, Z_TOP - Z_BOT, x=(X_LANE0 + xf) / 2 - 1,
                                           z=(Z_TOP + Z_BOT) / 2))
    for s in (1, -1):
        # the tongue, into the housing's pocket: the last thing built (PRINT_UP_CAP)
        y0, y1 = s * TONGUE_GAP, s * TONGUE_HW
        c = c.union(box_at(TONGUE_L + 0.01, abs(y1 - y0), TONGUE_Z[1] - TONGUE_Z[0], x=X_LANE0 + TONGUE_L / 2 - 0.005,
                           y=(y0 + y1) / 2, z=sum(TONGUE_Z) / 2))
        c = c.cut(printable_bore(WASHER[0] + 0.4, WASHER[1] + 0.1, (X_LANE0 - WASHER[1] - 0.1, s * LANE_Y, LANE_Z), (1, 0, 0), PRINT_UP_CAP))
    c = c.cut(clearance_cutter(M3, (X_END, 0.0, CLAMP_Z), (1, 0, 0), X_LANE0 - X_END, overshoot=0.5))
    if xf < X_END:                                         # the clamp's head sits where it did, on X_END: its way in
        c = c.cut(printable_bore(CLAMP_HEAD[0] + 0.6, X_END - xf + 0.5, (xf - 0.5, 0.0, CLAMP_Z), (1, 0, 0), PRINT_UP_CAP))
    # the board's -X end lies on the cap's side: its lip and groove run on, and a TAB closes the end
    if not vert:
        c = _with_jacks(c, False)
    add, _ = _board_hold(BOARD_X[0] - LIP[2], X_LANE0 - 2.0, ((BOARD_X[0] - LIP[2], BOARD_X[0] + CAP_CLIP),))
    # THE BOARD'S -X END: J1's mouth is ON it (its body HDR[0] along z about the rows' middle, its plug standing
    # PLUG[0] past the end), so the end is closed by two CORNER STOPS, above and below the terminal, not a full tab
    xt = BOARD_X[0] - LIP[2]
    zc = (TAIL_Z[0] + TAIL_Z[-1]) / 2
    c = c.union(add)
    for za, zb in ((Z_BOT, zc - HDR[0] / 2 - END_STOP_CLR), (zc + HDR[0] / 2 + END_STOP_CLR, Z_TOP)):
        c = c.union(box_at(B, PCB_T + LIP[2] + B + 0.01, zb - za, x=xt - B / 2, y=HOUS_HW + (PCB_T + LIP[2] + B) / 2 - 0.005,
                           z=(za + zb) / 2))
    # J1's row is 0.9 from the cap's face and its lands' solder reaches 0.05 past it: the tails' window runs
    # CAP_TAIL into the cap, three layers off its bed face (PRINT_UP_CAP)
    za, zb = TAIL_Z[0] - TAIL_SIDE, TAIL_Z[-1] + TAIL_SIDE
    c = c.cut(box_at(CAP_TAIL + 0.01, TAIL_DEPTH + 0.01, zb - za, x=X_LANE0 - CAP_TAIL / 2 + 0.005,
                     y=HOUS_HW - TAIL_DEPTH / 2, z=(za + zb) / 2))
    return _turned(c) if vert else c


# THE AXLE'S SET SCREW (user 12-01: 'what prevents the axle from sliding out +Y' / 'a small set screw in the
# lever arm?'). An M5 x 4 cup-point grub screw -- M5 because its socket is the 2.5 key (an M4 grub's is 2.0) --
# in a boss on the hub's +X side, onto the dowel (McMaster 91390A605, 25 a pack). It fixes the dowel in the lever in turning, so
# the dowel can be a SLIP fit in the hub: nothing is pressed in through the bearings' balls. Threads straight
# into the print. NEW PART (one per lever). Reached from in front (+X) with the lever at rest.
# ITS THREAD IS STEEL (user 12-01: no threading into the print, it wears). An M5 heat-set insert does not fit:
# the shortest is ~5.8 long and there is 4.2 between the dowel and the boss's end. A SQUARE NUT does: DIN 562
# M5, 8 x 8 x 2.7, slid along Y into a slot in the boss. NEW PART (one per lever), with the screw. Both McMaster,
# read 2026-12-01: screw 91390A605 $2.63 / 25, nut 97259A103 $9.77 / 100 -- $2.03 an instrument at ten levers.
# 2026-12-03 (user): THE ARM GROWS +X to FACE_X, the most the flat fold allows (folded, that face is FACE_X over
# the axle and the body is at Z_TOP), so the boss is gone: the screw is inside the arm. IT STAYS M5 (user: "the
# 2.5mm is critical"): the M5 grub into its M5 SQUARE NUT (DIN 562, 8 x 2.7), which drops into a slit from the
# lever's top. The slit OPENS INTO THE AXLE'S BORE -- no wall inside the nut (there was 0.3 to give, unprintable):
# the screw pushes the nut outward, onto SET_WALL of print at the face; the dowel slides past the nut's face.
# The nut stands over the lever's top beside the axle: folded, its corner comes SET_FOLD_CLR under the body.
FACE_X = Z_TOP - 0.4                         # 7.2: the arm's +X face (6.2 before the 695)
SET_D, SET_L, SET_CLR = 5.0, 4.0, 5.4        # the screw; its clearance hole through the print
SET_NUT = (8.0, 2.7)                         # the square nut: across flats, thick
SET_NUT_X = AXLE_D / 2 - 0.05                # the slit's inner face: 0.05 INTO the bore, so the two run together. Exactly
                                             # on it (as it was) the Ø5 bore met the slit on a tangent and the lever's
                                             # solid came out invalid (2026-12-14). The nut is drawn 0.1 out, off the bore
SET_WALL = FACE_X - SET_NUT_X - SET_NUT[1] - 0.2          # 1.85 (was 1.3 with the Ø4 dowel and the lower top)
SET_FOLD_CLR = Z_TOP - math.hypot(SET_NUT_X + 0.1 + SET_NUT[1], SET_NUT[0] / 2)   # 1.0 (was 0.35)
assert SET_WALL >= 1.5 * B and SET_FOLD_CLR >= 0.2, (SET_WALL, SET_FOLD_CLR)
LEVER_UP = (0.0, 1.0, 0.0)                   # PRINTS ALONG Y (user, 2026-12-03): the lever is a prism along its axle;
                                             # the axle's bore and the pin's eyes stand upright, the knee's bending
                                             # runs along the layers. Only the set screw's hole lies sideways
EYE_WALL = 1.5 * B                           # 1.2 round the pin
EYES = ((LANE_Y - BLOCK / 2, LANE_Y - ROLL[2] / 2 - 0.3), (LANE_Y + ROLL[2] / 2 + 0.3, HUB_HW))   # |y| bands


def lever(kind: str = "knee") -> cq.Workplane:
    """At rest. `kind`: knee (arm down), vert (arm out -X under the housing), pedal (arm out +X)."""
    # THE -Y FACE IS THE BED (LEVER_UP; user, 2026-12-03): the whole lever ends on ONE plane there, the plane of
    # the -Y foot's tip (-BRG_YM), so it lies flat. It stood on that foot alone, its side 0.2 over the bed.
    # Round the tip a 45 deg CONE (RELIEF) rises off the plane out to RELIEF_R, past the bearing's outer race and
    # the lever's top: only the tip meets the bearing, on its inner race, and nothing hangs. The cone is also the
    # LEAD-IN (sliding the lever up, it pushes the -Y bearing back against its washer). Outside it the face runs
    # BRG_PROUD (0.2) off the bay's wall. The +Y foot still stands proud: it is the top of the print.
    W, yc = HUB_HW + BRG_YM, (HUB_HW - BRG_YM) / 2
    px0, pz0 = pin_xz(0.0)                                               # the pin in the lever, at rest
    # THE HUB IS NARROWER WHERE A ROLLER PASSES (2026-12-14): the 695 roller on its stop comes 0.2 inside HUB_D/2, so the
    # hub is HUB_GROOVE_D across in the rollers' bands (the bands the pin is bare in), ROLLER_CLR off the roller. Built
    # up a band at a time along Y, HUB_D between
    bw = ROLL[2] + 0.6
    cuts = sorted(k * LANE_Y - bw / 2 for k in (-1, 1))
    ys = [-BRG_YM] + [c for y in cuts for c in (y, y + bw)] + [HUB_HW]
    w = None
    for j in range(len(ys) - 1):
        seg = cyl_y(HUB_GROOVE_D if j % 2 else HUB_D, ys[j + 1] - ys[j] + (0.01 if j < len(ys) - 2 else 0.0), ys[j])
        w = seg if w is None else w.union(seg)
    w = w.union(cyl_y(FOOT_D, BRG_Y0 + BRG_YM, -BRG_YM))                 # the feet, onto the inner races
    w = w.union(box_at(FACE_X - PLATE[0], W, -ARM_FULL_Z + 0.01, x=(PLATE[0] + FACE_X) / 2, y=yc, z=ARM_FULL_Z / 2))
    # beside the axle, up to the hub's top, inside the circle FACE_X about the axle (what the fold sweeps)
    w = w.union(box_at(FACE_X, W, HUB_D / 2 + 0.01, x=FACE_X / 2, y=yc, z=HUB_D / 4).intersect(cyl_y(2 * FACE_X, W, -BRG_YM)))
    xa, ta = (FACE_X - ARM_T / 2) / 2, ARM_T / 2 + FACE_X                 # the full section: its centre, its thickness
    if kind == "knee":
        w = w.union(box_at(ta, W, ARM_LEN + ARM_FULL_Z, x=xa, y=yc, z=(ARM_FULL_Z - ARM_LEN) / 2))
    else:
        # the pedal's arm stops at the pin's eyes; the vertical lever's (this frame is upside down for it, see
        # THROWS) runs VERT_BODY_GAP inside the housing's far face, which is the body's underside
        az = PEDAL_Z if kind == "pedal" else (Z_BOT + VERT_BODY_GAP, Z_BOT + VERT_BODY_GAP + PEDAL_Z[1] - PEDAL_Z[0])
        keep = box_at(40, 2 * W, 40, z=20 + az[0] - 0.01)
        arm = box_at(ARM_LENS[kind], W, az[1] - az[0], x=ARM_LENS[kind] / 2, y=yc, z=sum(az) / 2)
        if kind == "vert":                                                  # its throw above level at rest (see THROWS);
            arm = arm.rotate((0, 0, 0), (0, 1, 0), -THROWS[kind])           # the hub's plate is cut off on the arm's own
            keep = keep.rotate((0, 0, 0), (0, 1, 0), -THROWS[kind])         # face, so both come level together
        w = w.intersect(keep).union(arm)
    w = w.cut(printable_bore(AXLE_D, 2 * BRG_Y0 + 4, (0.0, -BRG_Y0 - 2, 0.0), (0, 1, 0), LEVER_UP))
    # THE PIN'S EYES (user 12-01: a half-round seat is not a hold). Four full rings round the pin, in the bands
    # beside each roller where only a fork's tine passes. The pin slides in along Y before the lever goes into
    # the bay; the bay's walls then keep it from sliding out. Rollers and stop still meet the BARE pin between
    for k in (1, -1):
        for y0, y1 in EYES:
            if k < 0 and y1 == HUB_HW:
                y1 = BRG_YM                                              # .. out to the bed face
            w = w.union(cyl_y(PIN_D + 2 * EYE_WALL, y1 - y0, y0 if k > 0 else -y1, x=px0, z=pz0))
    r1, y1 = LEAD_TIP_D / 2, -BRG_YM                                     # the relief (and lead-in) cone
    w = w.cut(cq.Workplane("XY").polyline([(r1, y1 - 0.01), (RELIEF_R, y1 - 0.01), (RELIEF_R, y1 + RELIEF_R - r1), (r1, y1)])
              .close().revolve(360, (0, 0, 0), (0, 1, 0)))
    w = w.cut(printable_bore(PIN_D + 0.05, 2 * HUB_HW + 3, (px0, -HUB_HW - 2, pz0), (0, 1, 0), LEVER_UP))
    w = w.cut(printable_bore(AXLE_D, 2 * BRG_Y0 + 4, (0.0, -BRG_Y0 - 2, 0.0), (0, 1, 0), LEVER_UP))                # the eyes reach the axle's bore: cut it again
    # .. and the set screw's hole: it lies across the build (LEVER_UP), so cadkit's teardrop
    w = w.cut(teardrop_hole(SET_CLR, FACE_X + 1.0, (0.0, 0.0, 0.0), (1.0, 0.0, 0.0), LEVER_UP))
    nw, nt = SET_NUT[0] + 0.4, SET_NUT[1] + 0.2                            # .. and its nut's slit, open at the top
    w = w.cut(box_at(nt, nw, nw / 2 + FACE_X, x=SET_NUT_X + nt / 2, z=(FACE_X - nw / 2) / 2))
    # the slit's +Y end is its ceiling as printed: a 45 deg gable over it
    x0, x1 = SET_NUT_X, SET_NUT_X + nt
    w = w.cut(cq.Workplane("XY").polyline([(x0, nw / 2 - 0.01), (x1, nw / 2 - 0.01), ((x0 + x1) / 2, nw / 2 + nt / 2)]).close()
              .extrude(nw / 2 + FACE_X).translate((0, 0, -nw / 2)))
    # the slit's lower inside corner comes 0.1 from the pin's bore: no sliver, the two run together there
    w = w.cut(box_at(1.0, nw, 1.2, x=SET_NUT_X - 0.3, z=-nw / 2 + 0.6))
    w = w.cut(printable_bore(PIN_D + 0.05, 2 * HUB_HW + 3, (px0, -HUB_HW - 2, pz0), (0, 1, 0), LEVER_UP))   # .. and the pin's, under the boss
    # FEATHERS THE SLICER DROPPED (cadkit.slicer_check on the knee lever, 2026-12-05; each ends in a flat a bead wide):
    bw = B
    # (1) the wall outside the nut, where the hub's round top thins it to nothing (3.5 missing): its top cut flat
    zt = math.sqrt(FACE_X ** 2 - (SET_NUT_X + nt + bw) ** 2)
    w = w.cut(box_at(FACE_X - x1 + 0.5, nw + nt + 0.2, FACE_X - zt + 0.5, x=(x1 + FACE_X + 0.5) / 2 - 0.01, y=nt / 4,
                     z=(zt + FACE_X + 0.5) / 2))
    # (2) between the axle's bore and the slit, which meet on a tangent (1.45 missing): gone where under a bead
    zf = math.sqrt((AXLE_D / 2) ** 2 - (AXLE_D / 2 - bw) ** 2)
    w = w.cut(box_at(1.0, nw, 2 * zf, x=SET_NUT_X - 0.5 + 0.01))
    # (1b) what (1) leaves over the screw's hole is under a bead between the hole and the flat (3.8 missing): the
    # hole is a SLOT open to the top through that wall. The nut still bears on the wall under the screw and on the
    # strip on its -Y side. ONE 45 DEG GABLE CLOSES THE LOT at +Y (LEVER_UP): over the slit and the cut by the bore
    # below the screw's line, and over those and the slot above it -- separate roofs left wedges between them
    w = w.cut(box_at(FACE_X - x1 + 0.5, nw / 2 + SET_CLR / 2, FACE_X, x=(x1 + FACE_X + 0.5) / 2 - 0.01,
                     y=(nw / 2 - SET_CLR / 2) / 2, z=FACE_X / 2))
    xa, xb = SET_NUT_X - 1.0 + 0.01, FACE_X + 0.5

    def gable(xr, z0, z1):
        return (cq.Workplane("XY").polyline([(xa, nw / 2 - 0.01), (xr, nw / 2 - 0.01), ((xa + xr) / 2, nw / 2 + (xr - xa) / 2)])
                .close().extrude(z1 - z0).translate((0, 0, z0)))
    w = w.cut(gable(x1, -zf, 0.0)).cut(gable(xb, 0.0, FACE_X + 0.5))
    # (3) outside the relief cone's rim, where it leaves the +X face (1.66) and the -Y eye's ring (1.19) at a
    # shallow angle: those crescents, to where they are a bead thick
    h3 = RELIEF_R - r1 + 0.2
    out_r = lambda b: b.cut(printable_bore(2 * RELIEF_R, h3 + 1.0, (0.0, y1 - 0.5, 0.0), (0, 1, 0), LEVER_UP))
    zc = math.sqrt(RELIEF_R ** 2 - (FACE_X - bw) ** 2)
    w = w.cut(out_r(box_at(1.5, h3, zc, x=FACE_X - 0.25, y=y1 + h3 / 2 - 0.01, z=-zc / 2)))
    w = w.cut(out_r(box_at(1.0, h3, 2.2, x=px0 - PIN_D / 2 - EYE_WALL + 0.25, y=y1 + h3 / 2 - 0.01, z=pz0 - 1.1)))
    if kind == "pedal":                                                    # the 2.5 key's groove to the set screw
        gw, x0, x1 = 3.4, FACE_X - 0.5, ARM_LENS[kind] + 1
        w = w.cut(box_at(x1 - x0, gw, PEDAL_Z[1] + gw / 2 + 1, x=(x0 + x1) / 2, z=(PEDAL_Z[1] + 1 - gw / 2) / 2))
        zt = PEDAL_Z[1] + 1                                                # its +Y wall is a ceiling as printed: 45 deg
        w = w.cut(cq.Workplane("YZ").polyline([(gw / 2 - 0.01, -gw / 2), (gw / 2 - 0.01, zt), (gw / 2 + zt + gw / 2, zt)]).close()
                  .extrude(x1 - x0).translate((x0, 0, 0)))
    # the end stop's tip comes to the bare pin: the plate's lip is cut back there
    return w.cut(box_at(2.0, 2 * WEB_HW - 2.0, 7.0, x=PLATE[0] + 0.6 + px0, z=pz0))


def block(lane: str) -> cq.Workplane:
    """A lane's block, its roller's centre at x = 0, on the lane's own line (y = z = 0); `lane`
    picks the side its rail is on."""
    s = SIDE[lane]
    h = BLOCK / 2
    w = box_at(BLOCK_BODY, BLOCK, BLOCK, x=-BLOCK_BACK - BLOCK_BODY / 2)
    for k in (1, -1):                                  # the fork
        # THE TINES ARE THE BLOCK'S FULL HEIGHT (print check, 2026-12-05: at 8.6 they started 0.8 off the bed,
        # PRINT_UP +Z, with nothing under them). self_check passes them at every angle
        w = w.union(box_at(BLOCK_BACK + FORK_FRONT + 0.01, h - 2.3, BLOCK, x=(FORK_FRONT - BLOCK_BACK) / 2, y=k * (h + 2.3) / 2))
    x0, x1 = -BLOCK_BACK - RAIL_L, -BLOCK_BACK
    rw = ROD_W - 2 * CLR
    rail = box_at(x1 - x0, rw, BLOCK, x=(x0 + x1) / 2, y=s * (h + rw / 2 - 0.01))
    yr = s * (ROD_Y - LANE_Y)
    # the rod's channel, open on the rail's outer side: where the insert goes in
    # .. AND ON TOP (slicer, 2026-12-05: its 1.5 roof hung 5.2 off the inner wall with nothing at its free edge --
    # 4.5 mm misplaced, 118 mm3). The rail is an L: floor and inner wall. An outer wall does not fit the width
    zs = (-3.6, h + 0.5)
    # (it starts 0.02 INSIDE the nut's pocket: it started 0.01 past it, and that left a 0.01 skin across the channel,
    # which the slicer's check found as an outline with no bead near it)
    slot = box_at(x1 - x0 - LUG_L + 0.03, rw, zs[1] - zs[0], x=(x0 + LUG_L + x1) / 2, y=s * (h + RAIL_WALL + rw / 2), z=sum(zs) / 2)
    rail = rail.cut(slot)
    w = w.union(rail)
    p = (x0 + LUG_L, yr, 0.0)                          # the rod's insert: pulled -X onto its floor
    up = PRINT_UP_BLOCK                                # both lie across the build: teardrops
    w = w.cut(fitted_insert_cutter(M4, p, (-1, 0, 0), NUT, depth=LUG_L - 2 * B, roof=False, print_up=up))
    w = w.cut(clearance_cutter(M4, p, (-1, 0, 0), LUG_L, overshoot=0.5, print_up=up))
    # THE NUT'S POCKET IS OPEN ON TOP TOO: it already broke out of the rail's outer side (6.9 in a 6.8 rail, the side
    # the insert goes in by), so its roof hung off the inner wall like the channel's (slicer: 4.5 misplaced)
    dn, ln = M4.insert_pocket_d(NUT, (-1, 0, 0), up), LUG_L - 2 * B
    w = w.cut(box_at(ln, dn, h + 0.5, x=p[0] - ln / 2, y=yr, z=(h + 0.5) / 2))
    # .. and where it breaks out of the outer side its lower lip feathers to nothing (slicer: 4.4): off, to a bead
    yo = h + rw - 0.01                                 # the rail's outer face, off the lane's line
    zl = math.sqrt((dn / 2) ** 2 - (yo - B - abs(yr)) ** 2)
    w = w.cut(box_at(ln, B + 0.5, zl, x=p[0] - ln / 2, y=s * (yo - B / 2 + 0.25), z=-zl / 2))
    w = w.cut(printable_bore(ROLL[1], BLOCK + 1, (0.0, -h - 0.5, 0.0), (0, 1, 0), PRINT_UP_BLOCK))                                   # the roller's pin
    w = w.cut(box_at(ROLL_POCKET - BLOCK_BACK + 0.01, ROLL[2] + 0.6, BLOCK + 1, x=-(BLOCK_BACK + ROLL_POCKET) / 2 + 0.005))   # the rim's pocket
    xs = -BLOCK_BACK - BLOCK_BODY
    w = w.cut(printable_bore(SPRING[0] + 0.4, SEAT_D + 0.01, (xs - 0.01, 0.0, 0.0), (1, 0, 0), PRINT_UP_BLOCK))                       # the spring's seat
    # THE SEAT IS WIDER THAN THE BLOCK (10.4 in 10.2): its rim is four corners, feathered to nothing at the middle
    # of each side (slicer: 1.55 missing). The rim goes where it is under a bead; the corners centre the spring.
    # Not on the rail's side, where the rail's wall stands behind it
    r = (SPRING[0] + 0.4) / 2
    t = math.sqrt(r * r - (h - B) ** 2)
    w = w.cut(box_at(SEAT_D + 0.02, 2 * t, BLOCK + 1, x=xs + SEAT_D / 2))
    w = w.cut(box_at(SEAT_D + 0.02, h + 1, 2 * t, x=xs + SEAT_D / 2, y=-s * (h + 1) / 2))
    return w


def _spring(x0: float, x1: float, y: float) -> cq.Workplane:
    """A lane's spring from x0 to x1: the tube OD..ID is its solid (what the overlap check sees); its LOOK is the
    flat wire on its helix at that length -- a closed coil ground flat, SPRING_COILS working coils sharing what is
    left, a closed ground coil -- drawn by cadkit.mesh_parts.coil_mesh, the helper the drivetrain's springs use."""
    tube = cyl_x(SPRING[0], x1 - x0, x0, y=y, z=LANE_Z).cut(cyl_x(SPRING[1], x1 - x0 + 2, x0 - 1, y=y, z=LANE_Z))
    from cadkit.mesh_parts import coil_mesh, with_mesh, affine_of
    wr, wt = SPRING_WIRE
    L, pc = x1 - x0, wt + 0.02                                               # pc: a closed coil's pitch
    act = L - 2 * pc
    assert act > SPRING_COILS * wt, "the spring is drawn past solid at %.2f" % L
    m = coil_mesh([(0.0, pc, pc), (pc, act / SPRING_COILS, act), (pc + act, pc, pc)], (SPRING[0] - wr) / 2,
                  section=SPRING_WIRE, clip=(0.0, L))
    return with_mesh(tube, m, affine_of(lambda w: w.rotate((0, 0, 0), (0, 1, 0), 90.0).translate((x0, y, LANE_Z))))


def contact_stop_tip(deg: float) -> float:
    """The end stop's tip x: on the pin at `deg`."""
    px, _pz = pin_xz(deg)                              # a flat tip wider than the pin's rise: it
    return px - PIN_D / 2                              # meets the pin's -X-most line


# ── the assembly ──────────────────────────────────────────────────────────────────────────────
def _screw(length, tip_x, y, z):
    """An M4 button screw along X, its head toward -X, its tip at tip_x."""
    return placed(m4_button_screw(length), lambda s: _rot_z_onto(s, (-1, 0, 0)).translate((tip_x - length - HEAD_H, y, z)))


def assembly(deg: float = 0.0, kind: str = "knee") -> list:
    out = [("lv_housing", housing()), ("lv_cap", cap()),
           ("lv_lever", _rot(lever(kind), deg)),
           ("lv_axle", cyl_y(AXLE_D, AXLE_L, MAG_Y0 - AXLE_L)),
           ("lv_pin", _rot(cyl_y(PIN_D, PIN_L, -PIN_L / 2, x=pin_xz(0.0)[0], z=pin_xz(0.0)[1]), deg))]
    yw = -BRG_YM - BRG[2] - WAVE[2]
    out.append(("lv_set_screw", _rot(cyl_x(SET_D - 0.6, SET_L, AXLE_D / 2), deg)))
    out.append(("lv_set_nut", _rot(box_at(SET_NUT[1], SET_NUT[0], SET_NUT[0], x=SET_NUT_X + 0.1 + SET_NUT[1] / 2)
                                    .cut(cyl_x(SET_D - 0.6 + 0.02, SET_NUT[1] + 2, SET_NUT_X - 1)), deg)))
    out.append(("lv_wave_washer", cyl_y(WAVE[0], WAVE[2], yw).cut(cyl_y(WAVE[1], WAVE[2] + 2, yw - 1))))
    for s in (1, -1):
        y0 = BRG_Y0 if s > 0 else -BRG_YM - BRG[2]
        out.append((f"lv_brg_{'p' if s > 0 else 'm'}", ball_bearing_y(*BRG, y0)))
    for lane in ("main", "half"):
        s, xr = SIDE[lane], block_x(lane, deg, kind)
        y = s * LANE_Y
        mv = lambda w, xr=xr, y=y: w.translate((xr, y, LANE_Z))
        out.append((f"lv_block_{lane}", mv(block(lane))))
        out.append((f"lv_roller_{lane}", ball_bearing_y(*ROLL, y - ROLL[2] / 2, x=xr, z=LANE_Z)))
        out.append((f"lv_roller_pin_{lane}", cyl_y(ROLL[1], BLOCK, y - BLOCK / 2, x=xr, z=LANE_Z)))
        x_seat = xr - BLOCK_BACK - BLOCK_BODY + SEAT_D                      # the spring's front end
        x_back = contact_x(start_of(lane, kind)) - BLOCK_BACK - BLOCK_BODY + SEAT_D - (SPRING[2] - PRELOAD[lane])
        out.append((f"lv_spring_{lane}", _spring(x_back, x_seat, y)))
        out.append((f"lv_washer_{lane}", cyl_x(WASHER[0], WASHER[1], x_back - WASHER[1], y=y, z=LANE_Z)))
        out.append((f"lv_tension_{lane}", _screw(TENS_L, x_back - WASHER[1], y, LANE_Z)))
        out.append((f"lv_tension_insert_{lane}", fitted_insert(M4, (X_LANE0, y, LANE_Z), (-1, 0, 0))))
        # the rod: its head on the recess floor when the block is on its stop, riding back with it
        lug_x = xr - BLOCK_BACK - RAIL_L + LUG_L
        head_x = X_END + ROD_RECESS + (xr - contact_x(start_of(lane, kind)))
        out.append((f"lv_rod_{lane}", _screw(ROD_L, head_x + ROD_L, s * ROD_Y, LANE_Z)))
        out.append((f"lv_rod_insert_{lane}", fitted_insert(M4, (lug_x, s * ROD_Y, LANE_Z), (-1, 0, 0))))
    out.append(("lv_stop", _screw(STOP_L, contact_stop_tip(THROWS[kind]), 0.0, LANE_Z)))
    out.append(("lv_clamp", placed(headed_screw(M3, CLAMP_L, *CLAMP_HEAD, socket_af=2.5),
                                   lambda w: _rot_z_onto(w, (-1, 0, 0)).translate((X_END - CLAMP_HEAD[1], 0.0, CLAMP_Z)))))
    out.append(("lv_clamp_insert", fitted_insert(M3, (X_LANE0 + CLAMP_WALL, 0.0, CLAMP_Z), (1, 0, 0))))
    out.append(("lv_stop_insert", fitted_insert(M4, (X_BAY, 0.0, LANE_Z), (-1, 0, 0))))
    if kind != "vert":                                   # the vertical unit's are drawn by the view, with its housing
        out += jack_parts(False)
    return out + sensor_refs()


# ── the sensor end (ENVELOPES ONLY, for the width budget and for bronner's lever board) ───────
def vert_assembly(deg: float = 0.0) -> list:
    """The vertical lever AS BUILT: the standard unit of kind "vert" turned half round X (_turned), with this kind's
    own housing and cap (the joint on top, the jack) and its jack. The board, magnet, ring and dowel turn with it."""
    out = []
    for name, wp in assembly(deg, "vert"):
        if name == "lv_housing":
            out.append((name, housing(vert=True)))
        elif name == "lv_cap":
            out.append((name, cap(vert=True)))
        else:
            out.append((name, placed(wp, _turned)))
    return out + jack_parts(True)


PITCH_MAX = 62.0                             # user 12-01: the foot pedals' pitch is the width limit
MAGNET = (6.0, 3.0)                          # diametric disc on the axle's +Y end (bronner 12-03: 6 x 3 for field margin)
CHIP_H, PCB_T = 1.75, 1.6                    # the chip's package off the board's outer face (TLE5012B, SO-8), the board
CHIP_XZ = (4.9, 6.0)                         # its body along X, over its leads along Z (bronner 12-03)
SKIN = B                                     # THE +Y CHEEK'S OUTER BEAD, left whole in front of the magnet (user 12-01:
                                             # 'what prevents the axle from sliding out +Y'; no new screw). The dowel
                                             # and magnet cannot pass it. It is plastic: the field goes through
RING = (8.0,)                                # the magnet's centring ring: its od
CHIP_SENSE = 1.22                            # TLE5012B (bronner 12-03; the MA730 is out of stock into 2027): its sensing
                                             # point ABOVE the board's outer face, +-0.18. It reads the in-plane field's
                                             # direction and wants 30..70 mT: 51 (N35) .. 58 (N42) at this gap, so the
                                             # gap is NOT to be closed for it
BOARD_GAP = 0.0                              # the board's inner face off the housing's +Y face. ONE-SIDED BOARD (user
                                             # 12-01): the chip is on the BACK with the terminals and reads the magnet
                                             # THROUGH the board; the axle is longer to bring the magnet up to it. The
                                             # terminals' solder tails want shallow reliefs in the wall
HDR = (12.02, 10.1, 8.1)                      # DORABO DB2ERC-2.54-4P: along its pins, mouth-ward, off the board
PLUG = (7.3, 10.5)                           # its plug: past the mouth, off the board
BOARD_Y = HOUS_HW + BOARD_GAP                # the board's magnet face
# THE ONE-SIDED BOARD (bronner's concept, 2026-12-03; the user would rather one-sided): its BARE BACK lies flat on the
# housing's +Y face, every part on its outer face, the chip reading the magnet THROUGH the 1.6 board. The +Y skin
# is gone: a round WINDOW, the magnet's face MAG_BACK short of the board's back. The dowel is NON-MAGNETIC (304):
# a steel one shunts the field. So the magnet no longer clings to it: it is pressed into its ring, the ring a push
# fit on the dowel's end, and both are captive between the bearing's inner race and the board (MAG_BACK of float).
# HELD BY PLASTIC ALONE (bronner's rule A35): the board slides in along +X from the housing's -X end, under a LIP
# over its top edge and HOOKS under its bottom edge, at its corners only, to a STOP at its +X end; a TAB on the
# end cap closes the -X end.
# The terminals' through-hole tails ride in a GROOVE along X in the face (it runs out the -X end, and on in the cap).
MAG_BACK = 0.3
MAG_Y0 = HOUS_HW + BOARD_GAP - MAG_BACK - MAGNET[1]       # 20.5: the magnet's inner face = the dowel's end
RING_FLOOR = MAG_Y0 - (BRG_Y0 + BRG[2])                   # 1.3: the dowel stands this far out of the +Y bearing
BOARD_H = 16.9                               # THE ROUTED BOARD IS LOCKED (user, 2026-12-14): 66 x 16.9, U4 on the axle
BOARD_Z = (Z_BOT + B, Z_BOT + B + BOARD_H)   # (-11.1, 5.8): a bead under it for the hooks. It was Z_TOP - B at the top
                                             # too; since the 695 the housing stands 1.0 more over the board's top edge
END_STOP_CLR = 0.4                           # the corner stops off J1's body, in z
CAP_CLIP = 6.0                               # the cap's clips: this much of the board's -X end, top and bottom
LIP = (B, B, 0.15)                           # lip / hook: thick, its reach over the outer face, the fit's clearance
# THE TAILS' WINDOW (2026-12-08, bronner's 62 x 16.9 board, owner: "Let's go flat, no axle change", open pockets
# accepted, no solder on the adjustment rod, plastic may be removed). The two terminals lie back to back along the
# board; their pin rows are at TAIL_ROWS, four pins each at TAIL_Z, tails 1.9 nominal and 2.2 at most behind the
# board's back. Both rows are over the HOUSING's last 4.6 before the cap, so ONE window through the +Y wall takes
# them: open at the housing's -X end (its bed, PRINT_UP +X), closed by a 45 degree gable at +X. Under z 0.3 it
# opens into the main lane's cavity (the wall is 1.6); above, it is a pocket TAIL_DEPTH deep in the band.
TAIL_ROWS = (-50.1, -47.4)                   # J1 (in, mouth on the board's -X end), J2 (out, mouth +X). 4.0 further -X
                                             # since the 66 mm board (bronner fee0bf39, owner 2026-12-08 night: J2's
                                             # plug path empty): BOTH ROWS ARE NOW ON THE CAP'S SIDE of X_LANE0, so
                                             # the window is mostly the cap's (CAP_TAIL) and the housing keeps its
                                             # last 0.8 and the gable
TAIL_Z = (-6.46, -3.92, -1.38, 1.16)
TAIL_DEPTH = 2.6                             # the longest tail + 0.4
TAIL_SIDE = 1.2                              # the window past a pin's axis: a 1.4 hole's 2.0 land and its fillet + 0.2
CAP_TAIL = X_LANE0 - (TAIL_ROWS[0] - TAIL_SIDE)   # 4.3 (was 0.6): the tails' window, on into the cap
HOOKS_X = ((1.0, 7.0), (-47.0, -41.6))       # the housing's clips (the cap carries the last 6): the terminals go between
SENSE_GAP = BOARD_Y + PCB_T + CHIP_SENSE - (MAG_Y0 + MAGNET[1])   # 3.12: magnet face to the sensing point
HDR_X0, HDR_GAP = -16.18, 0.68                  # the terminals: on the board's BACK, running -X from the chip along the
                                             # housing (user 12-01: the board goes -X, not +X), mouths -Z
BOARD_X = (-59.0, 7.0)                       # 66 long (bronner 2026-12-08 night, was 62 that day and 67 before): 12 onto
                                             # the cap's side, its +X end on the stop a bead short of the housing's front


RING_SEAT_D = BRG_RACE_D - 0.2               # 6.4: the ring's foot, on the 695's INNER race only (it turns with the axle)


def magnet_ring() -> cq.Workplane:
    """THE MAGNET'S RING (user 12-01: 'right now it's just magically stuck there' / 'what keeps the ring from
    moving?'). The magnet holds itself on the steel dowel's end; the ring centres it. THE RING IS CLAMPED: its
    floor is as thick as the dowel stands out of the bearing, so the magnet, pulling onto the dowel, pinches
    the floor against the bearing's inner race. Dowel, race, ring and magnet turn as one; the ring's foot is
    coned back so it never touches the outer race. No glue, no screw. Prints foot down (the cone is 45 deg)."""
    y0, y1, y2 = BRG_Y0 + BRG[2], MAG_Y0, MAG_Y0 + MAGNET[1]
    r0, r1 = RING_SEAT_D / 2, RING[0] / 2
    prof = [(AXLE_D / 2 + 0.05, y0), (r0, y0), (r1, y0 + r1 - r0), (r1, y2), (MAGNET[0] / 2 + 0.05, y2),
            (MAGNET[0] / 2 + 0.05, y1), (AXLE_D / 2 + 0.05, y1)]
    return cq.Workplane("XY").polyline(prof).close().revolve(360, (0, 0, 0), (0, 1, 0))


def sensor_board(view: bool = False):
    """bronner's ROUTED board (elec/geom/lever_sensor.geom.json) in the lever's frame, its plugs in. cadkit's board
    frame is centred on the outline, +Y up, parts rising +Z, SEEN FROM THE PART FACE. Here the part face looks +Y
    and the top edge +Z, and seen from +Y the lever's +X is to the LEFT, so board (x, y, z) -> (-x, z, y): a quarter
    turn about X and a half turn about Z, NOT a relabelling of axes (which is a mirror image: the first routed
    board was one, 2026-12-03). The sensor U4 is put on the axle and the outline is held to BOARD_X / BOARD_Z."""
    from . import board_geom as BG
    import json, os
    g = json.load(open(os.path.join(BG.GEOM_DIR, "lever_sensor.geom.json"), encoding="utf-8"))
    u4 = next(f for f in g["footprints"] if f["ref"] == "U4")
    def pose(q):
        return (q.rotate((0, 0, 0), (1, 0, 0), 90.0).rotate((0, 0, 0), (0, 0, 1), 180.0)
                .translate((u4["x"], BOARD_Y, -u4["y"])))
    if view:            # for the viewer: the board UNTOUCHED and its lettering, posed alike (cadkit/PCB_README.md 6)
        from . import pluggable_terminal as PT       # the mated screw plugs in J1 / J2, as the other boards draw theirs
        tb = PT.parts("lever_sensor")
        # as the instrument draws them (bronner, 2026-12-08, main f4510e75): the board without its header blocks,
        # then each header (open at its mouth), its plug and the metal as parts of their own
        return (pose(BG.BOARDS.solid("lever_sensor", skip=PT.refs("lever_sensor"))), pose(BG.BOARDS.ink("lever_sensor")),
                pose(tb["header"]), pose(tb["housing"]), pose(tb["metal"]))
    w = pose(BG.BOARDS.solid("lever_sensor", mated=True))
    x0, x1 = u4["x"] - g["outline_mm"][0] / 2, u4["x"] + g["outline_mm"][0] / 2
    z0, z1 = -u4["y"] - g["outline_mm"][1] / 2, -u4["y"] + g["outline_mm"][1] / 2
    assert max(abs(x0 - BOARD_X[0]), abs(x1 - BOARD_X[1]), abs(z0 - BOARD_Z[0]), abs(z1 - BOARD_Z[1])) < 0.011, (
        "the routed lever board does not lie on its envelope with U4 on the axle: x %.2f..%.2f z %.2f..%.2f, "
        "envelope x %.2f..%.2f z %.2f..%.2f" % (x0, x1, z0, z1, *BOARD_X, *BOARD_Z))
    assert abs(g["thickness_mm"] - PCB_T) < 1e-6
    # cadkit draws every through-hole tail as one 3.4 slab; these terminals' stand 2.5 under the board at most
    tail = BG.BOARDS.TAIL["DORABO_DB2ERC-2.54-04P_1x04_P2.54mm_Horizontal_Mated_EdgePads"]
    w = w.cut(box_at(200.0, 10.0, 200.0, y=BOARD_Y - tail - 5.0))
    bb = w.val().BoundingBox()
    assert bb.ymin > BOARD_Y - TAIL_DEPTH and bb.ymax < BOARD_Y + PCB_T + PLUG[1] + 0.05, "parts off the board's outer face: y %.2f..%.2f" % (bb.ymin, bb.ymax)
    return w


def sensor_refs() -> list:
    """Magnet, its ring and the routed board with its plugs in."""
    return [("lv_magnet", cyl_y(MAGNET[0], MAGNET[1], MAG_Y0)), ("lv_ring", magnet_ring()), ("lv_board", sensor_board())]


def width_budget() -> str:
    w = HOUS_HW + BOARD_Y + PCB_T + PLUG[1]
    return (f"width with the sensor end: {w:.1f} of {PITCH_MAX:.0f} ({PITCH_MAX - w:.1f} between neighbours); "
            f"board x {BOARD_X[0]:.1f}..{BOARD_X[1]:.1f}; magnet to sensing point {SENSE_GAP:.2f}; plugs {BOARD_Z[1] - HDR[1] - PLUG[0] - Z_BOT:.1f} above the housing's bottom")


PRINTED = ("lv_housing", "lv_cap", "lv_lever", "lv_block_main", "lv_block_half", "lv_ring")
# WHICH WAY EACH IS BUILT (lead, 2026-12-04: declare it and run the print check). Only the lever's is the user's
# (LEVER_UP); THE REST ARE MY CHOICES, for the check to have something to measure, and the model is still a layout:
#   housing  -X -> +X, its lanes' open end on the bed: lanes, rods, rails and the board's groove are all prisms
#            along the build; the axle's bore and the bearings' seats lie across it
#   cap      -X -> +X, its adjuster face on the bed, the tongue last: every screw's way stands upright; the jacks' lie across
#   blocks   -Z -> +Z, lying flat: the rail's channel is a 6.8 bridge; the insert's and the roller pin's holes lie across
#   ring     -Y -> +Y, its coned foot down
PRINT_UP = {"lv_housing": PRINT_UP_HOUSING, "lv_cap": PRINT_UP_CAP, "lv_lever": LEVER_UP,
            "lv_block_main": PRINT_UP_BLOCK, "lv_block_half": PRINT_UP_BLOCK, "lv_ring": (0.0, 1.0, 0.0)}


def print_poses(kinds=("knee", "vert", "pedal")) -> dict:
    """name -> the part turned so its build direction is +Z, for tools/print_check.py --step. The lever of each
    kind, and the vertical lever's own housing and cap, beside the standard ones."""
    def up_z(w, up):
        if up == (0.0, 0.0, 1.0):
            return w
        if up[0]:                                          # +X or -X up: a quarter turn about Y, by its sign
            return w.rotate((0, 0, 0), (0.0, 1.0, 0.0), -90.0 * up[0])
        return w.rotate((0, 0, 0), (1.0, 0.0, 0.0), 90.0 * up[1])
    out = {"lv_housing": housing(), "lv_cap": cap(), "lv_housing_vert": housing(vert=True), "lv_cap_vert": cap(vert=True),
           "lv_block_main": block("main"), "lv_block_half": block("half"), "lv_ring": magnet_ring()}
    for k in kinds:
        out["lv_lever_" + k] = lever(k)
    return {n: up_z(w, PRINT_UP[n.replace("_vert", "") if "lever" not in n else "lv_lever"]) for n, w in out.items()}


def spring_force(knee_kg: float) -> float:
    """What a spring must push with for `knee_kg` at the arm's tip, N."""
    return knee_kg * 9.81 * ARM_LEN / R_PIN


# ── STRENGTH AT THE HEAVY SPRINGS (lead, 2026-12-04) ──────────────────────────────────────────────────────────────
# Hand sums from this file's own sizes, the knee lever (the worst: the longest stroke). THE ALLOWABLES ARE MY
# ASSUMPTIONS, not measured on our PETG-GF: PLA_HELD for a load that is always there (creep), PLA_SHORT for one
# that comes with a press. Bearing ratings are the makers' usual static figures for the size (695ZZ, lever and rollers alike).
PLA_SHORT, PLA_HELD = 40.0, 12.0             # MPa
C0_ROLL = C0_AXLE = 346.0                    # N: 695ZZ static (dimensions.py's figure for it). Were 225 (684) / 350 (694)
ABUSE_KG = 5.0                               # a shove at the arm's tip with the lever on its end stop


def lane_force(lane: str, deg: float, kind: str = "knee") -> float:
    """The spring's push in `lane` at `deg`, N."""
    return SPRING_RATE[lane] * (PRELOAD[lane] + contact_x(start_of(lane, kind)) - block_x(lane, deg, kind))


def strength(kind: str = "knee") -> list:
    """(what, load, stress or load, limit, ok) rows."""
    t = THROWS[kind]
    f = {ln: lane_force(ln, t, kind) for ln in ("main", "half")}
    rest = {ln: SPRING_RATE[ln] * PRELOAD[ln] for ln in f}
    rows = []

    def row(what, got, limit, unit, note=""):
        rows.append((what, got, limit, unit, got <= limit, note))
    # a roller: the spring's push over the cosine of the pin's line off the lane's
    px, pz = pin_xz(t)
    cos = math.sqrt(1 - ((pz - LANE_Z) / ((PIN_D + ROLL[0]) / 2)) ** 2)
    row("roller 695ZZ, half-stop lane, full press", f["half"] / cos, C0_ROLL, "N", "static rating")
    row("roller 695ZZ, main lane, full press", f["main"] / cos, C0_ROLL, "N", "static rating")
    # the axle's bearings: both lanes on the pin, the lanes either side of the middle, so half each
    row("axle bearing 695ZZ, each, full press", (f["main"] + f["half"]) / cos / 2, C0_AXLE, "N", "static rating")
    # the tension screw's insert, a nut, on the floor of its pocket in the cap: its rim on the print
    rim = math.pi / 4 * (M4.insert_od ** 2 - M4.shaft_clr_d ** 2)
    row("cap under the half-stop tension nut, at rest (always)", rest["half"] / rim, PLA_HELD, "MPa", "%.1f mm2 rim" % rim)
    row("cap under the main tension nut, at rest (always)", rest["main"] / rim, PLA_HELD, "MPa")
    row("cap under a tension nut, full press", f["half"] / rim, PLA_SHORT, "MPa")
    row("rail's lug under the half-stop rod's nut, at rest (always)", rest["half"] / rim, PLA_HELD, "MPa",
        "the rod holds the spring's preload; a 2 bead wall behind it")
    row("rail's lug under the main rod's nut, at rest (always)", rest["main"] / rim, PLA_HELD, "MPa")
    wall = X_LANE0 - M4.insert_l - X_TENS_SEAT
    row("that floor in shear round the recess, at rest (always)", rest["half"] / (math.pi * 8.4 * wall), PLA_HELD, "MPa",
        "%.1f of floor" % wall)
    # the clamp: at full press both blocks are off their rods and both springs push the cap off
    pull = f["main"] + f["half"]
    rim3 = math.pi / 4 * (M3.insert_od ** 2 - M3.shaft_clr_d ** 2)
    row("housing under the clamp's M3 nut, full press", pull / rim3, PLA_SHORT, "MPa", "%.0f N on %.1f mm2" % (pull, rim3))
    row("clamp wall in shear round the nut, full press", pull / (math.pi * M3.insert_od * CLAMP_WALL), PLA_SHORT, "MPa")
    # the lever: the pin in its eyes (two eyes a roller), the fork's tines on the roller's pin
    eye = sum(y1 - y0 for y0, y1 in EYES)
    row("pin on its eyes, half-stop lane", f["half"] / (PIN_D * eye), PLA_SHORT, "MPa", "%.1f of eye" % eye)
    row("eye wall in tension", f["half"] / (2 * EYE_WALL * eye), PLA_SHORT, "MPa")
    tine = BLOCK / 2 - 2.3
    row("roller's pin on the fork's tines", f["half"] / (2 * tine * ROLL[1]), PLA_SHORT, "MPa")
    # a shove on the end stop: the knee's force times arm / R_PIN lands on the stop screw, the pin and the axle
    shove = ABUSE_KG * 9.81 * ARM_LENS[kind] / R_PIN
    rim4 = math.pi / 4 * (M4.insert_od ** 2 - M4.shaft_clr_d ** 2)
    row("%.0f kg shove on the stop: web under the stop's nut" % ABUSE_KG, shove / rim4, PLA_SHORT, "MPa", "%.0f N" % shove)
    row("%.0f kg shove on the stop: axle bearing, each" % ABUSE_KG, shove / 2, C0_AXLE, "N", "static rating")
    span = 2 * (EYES[0][0] + EYES[0][1]) / 2
    row("%.0f kg shove on the stop: the pin in bending" % ABUSE_KG, shove * span / 4 / (math.pi * PIN_D ** 3 / 32), 600.0, "MPa",
        "span %.1f; 600 = a hardened dowel's yield, taken low" % span)
    return rows


def strength_report(kind: str = "knee") -> str:
    out = ["strength, %s lever (allowables assumed: %.0f MPa with a press, %.0f MPa held):" % (kind, PLA_SHORT, PLA_HELD)]
    for what, got, limit, unit, ok, note in strength(kind):
        out.append("  %-4s %-58s %6.1f of %5.0f %s  %s" % ("ok" if ok else "OVER", what, got, limit, unit, note))
    return chr(10).join(out)



def report() -> str:
    h = Z_TOP - Z_BOT
    stroke = contact_x(0.0) - contact_x(THROW)
    return (f"housing {X_FRONT - X_END:.1f} x {2 * HOUS_HW:.1f} x {h:.1f} (X, Y, Z); pin {R_PIN} under the axle\n"
            f"block stroke over {THROW:.0f} deg: {stroke:.2f} mm; one turn of a rod = {math.degrees(0.7 / R_PIN):.1f} deg of start\n"
            f"spring force for 0.5 / 1.0 kg at the knee: {spring_force(0.5):.0f} / {spring_force(1.0):.0f} N")


def self_check(kind: str = "knee") -> int:
    """Nothing overlaps at rest, at the half stop's start, at full throw, or (the knee lever) folded."""
    bad, t = 0, THROWS[kind]
    for deg in ((FOLD, -20.0) if kind == "knee" else ()) + (0.0, t / 4, t / 2, 3 * t / 4, t):
        parts = [(n, w) for n, w in assembly(deg, kind) if "insert" not in n]
        for i, (na, a) in enumerate(parts):
            for nb, b in parts[i + 1:]:
                if {na.split("_")[1], nb.split("_")[1]} <= {"tension", "washer", "spring"}:
                    continue
                try:
                    v = sum(s.Volume() for s in a.intersect(b).vals() if hasattr(s, "Volume"))
                except Exception:
                    v = 0.0
                if v > 0.05:
                    bad += 1
                    print(f"BAD {deg:6.1f} deg: {na} x {nb} = {v:.2f} mm3")
    return bad


if __name__ == "__main__":
    print(report())
    print(width_budget())
    print(strength_report())
    bad_joint = 0
    for v in (False, True):
        for what, vol, want, ok in joint_check(v):
            bad_joint += not ok
            print("joint, %s lever, %-32s %7.2f mm3 shared (%s)  %s" % ("vertical" if v else "standard", what, vol,
                  "caught" if want else "free", "ok" if ok else "BAD"))
    if bad_joint:
        raise SystemExit(bad_joint)
    raise SystemExit(self_check())
