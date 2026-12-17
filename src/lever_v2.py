"""LEVER v2, FIRST PASS (user, 2026-12-01: "design a new lever ... mostly from scratch").

A LAYOUT MODEL: the mechanism at its real sizes, so its height, its reach and its clearances can
be judged. NOT print-ready: no teardrops, no fillets, the joint and the sensor end are stand-ins.

OWN FRAME (a lever is placed several times): the AXLE along Y through the origin, the body's
underside at z = Z_TOP, the springs toward -X, the arm hanging -Z. The knee pushes the arm's
bottom toward -X (angle > 0); the arm folds the other way (angle -90) with nothing resisting.

THE MECHANISM
  * the lever turns on a Ø5 440C ground shaft (pressed into it) in two 695ZZ ball bearings, one in each cheek;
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
from cadkit.fasteners import M3, M4, NUT, nut_depth, NUT_END_SLIP, headed_screw, _rot_z_onto, clearance_cutter, fitted_insert, fitted_insert_cutter, m4_button_screw
from cadkit.holes import shaft_hole, shaft_hole_d, teardrop_hole
from cadkit.supports import printable_bore
from cadkit.mesh_parts import placed

B = D.BEAD
PRINT_UP_BLOCK = (0.0, 0.0, 1.0)             # the blocks lie flat
PRINT_UP_CAP = (1.0, 0.0, 0.0)               # the cap is built -X -> +X, ITS ADJUSTER FACE ON THE BED (user,
                                             # 2026-12-08: both parts want a clear plate): that face is one plane
                                             # (X_END) and the tongue is the cap's,
                                             # the last thing built. It was +X -> -X, the housing standing on its tongue
PRINT_UP_HOUSING = (1.0, 0.0, 0.0)           # the housing and the cap are built -X -> +X (see PRINT_UP)
THROW, FOLD = 30.0, -90.0
ARM_LEN = 100.0                              # the axle to the arm's tip (v1's reach)

AXLE_D, AXLE_L = 5.0, 41.0                   # Ø5 x 41 ground shaft, 440C (user, 2026-12-15: the magnetic one, JLCMC
                                             # BACA-S6W-D5-L41; 40 until the blocks grew 0.6 for the 10 mm roller pin,
                                             # which moved both bearings out 0.6: 41 runs 0.3 past the -Y one's face), g6, cut to length; $0.79 at 10+). Ø5 for the 695's bore
                                             # (2026-12-14; was Ø4 in a 694). It is MAGNETIC and the magnet sits on its
                                             # end: the field it pulls in turns with the magnet, so it reads as an
                                             # offset the calibration takes out (user accepted; bench to confirm)
# NO SET SCREW (user, 2026-12-15): the shaft is a PRESS FIT in the lever's bore. The only torque turning it in the
# lever is the bearings' drag (a few N.mm); a snug fit over the bore's length holds hundreds, and a press loads
# the shaft hard into the bore. If it ever slips, the magnet (on the shaft) shifts by a fixed angle: the firmware
# re-zeroes at the rest stop. The bore stands upright in the print (LEVER_UP), so it prints round: drawn
# AXLE_PRESS over the shaft, where cadkit's upright slip fit is +0.85 (SHAFT_FIT_ROUND, an upright hole prints
# ~0.6 under its drawn size). UNTESTED AT Ø5: the fit coupon picks it (small holes shrink more)
AXLE_PRESS = 0.6
PIN_D, PIN_L = 4.0, 29.0                     # JLCMC BACA-S6W-D4-L29, 440C. 28 until the lanes moved out 0.3 (user, 2026-12-15:
                                             # the 10 mm roller pin): 29 keeps 2.2 of it in each outer eye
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
LANE = SPRING[0] + 0.6                       # 10.6: the lane's height (Z); across Y it is LANE_W
BLOCK = LANE - 2 * CLR                       # 10.2: the block's height (Z)
# THE LANE IS WIDER THAN IT IS TALL (user, 2026-12-15): the roller's pin is a stock Ø5 x 10 440C shaft (JLCMC's shortest
# cut; a 9 was a pack-of-5 dowel at 3x the price), so the block is the pin plus its lip across Y, 0.6 over the square
ROLL_PIN_LIP = 0.8                           # the lip that stops the roller's pin on the lever's side: one bead (user, 2026-12-15)
ROLL_PIN_L = 10.0                            # the roller's pin: JLCMC BACA-S6W-D5-L10, flush with the block's outer face
BLOCK_W = ROLL_PIN_L + ROLL_PIN_LIP          # 10.8: the block across Y
LANE_W = BLOCK_W + 2 * CLR                   # 11.2
WEB_HW = 5.5 * B                             # 4.4: half the web between the lanes (the stop's)
LANE_Y = WEB_HW + LANE_W / 2                 # 10.0
ROD_W = 7.2                                  # the rail's column beside each lane
RAIL_WALL = 2 * B                            # the rail's wall between the spring and the rod
ROD_Y = LANE_Y + BLOCK_W / 2 + RAIL_WALL + 2.5   # 19.5: the rod's line, in the rail's channel
CAV_Y = WEB_HW + LANE_W + ROD_W              # 22.8
HOUS_HW = CAV_Y + 2 * B                      # 24.4
BAY_HW = LANE_Y + BLOCK_W / 2 + 0.4          # 15.8: the lever's bay between the cheeks
HUB_HW = BAY_HW - 0.4                        # 14.8
HUB_D = AXLE_D + 2 * 1.4                     # 6.8: all the roller leaves round the axle
BRG_Y0 = BAY_HW                              # the +Y bearing: FLUSH with the bay's wall, hard on its shoulder
BRG_PROUD = 0.2                              # the -Y bearing stands this far into the bay with the lever in
BRG_YM = BAY_HW - BRG_PROUD
# INSTALL (user 12-01: no loose key, it is fiddly and hard to service; a LEAD-IN on the lever instead). With the
# lever away the washer pushes the -Y bearing further out (LEAD_FREE more, at most). The hub's -Y end is a CONE:
# sliding the hub up between the bearings, the cone pushes that bearing back against the washer -- a few newtons
# (the washer is ~5-15 N), by hand. Then the shaft pressed in from -Y, through the bearings into the lever. OUT:
# the 2.5 key through the +Y skin pushes magnet and shaft out (a press: back the lever), the lever pulls down past
# the bearing the same way.
LEAD_FREE = 0.5                              # the most the -Y bearing may stand out further with the lever away
LEAD_TIP_D = BRG_RACE_D - 0.6                # 6.0: its flat tip, on the inner race only
# NO WOBBLE WITH TWO BEARINGS (user 12-01: bearings wobble unless loaded; no second pair, cost). The hub is the
# spacer: a foot at each end on the INNER races. The +Y outer race is hard on its shoulder; a WAVE WASHER
# behind the -Y outer race pushes it at the hub, which loads both bearings and takes the play out of both.
FOOT_D = BRG_RACE_D - 0.2                    # 6.4: the hub's feet, on the inner races only
WAVE = (12.7, 9.8, 0.6)                      # the wave washer as it works: od, id, height -- on the 695's outer race.
                                             # McMaster 9714K392 (user, 2026-12-15): steel, 0.385 x 0.5 in, 0.005 thick,
                                             # 1.27 free, 1.5 lb (6.7 N) at 0.61 -- ~10 N/mm, so 0.6 gives ~7 N and a
                                             # 0.1 print error moves it only ~1 N. Its crests (~11.2 across) land on
                                             # the outer race, clear of the shield

Z_TOP = BRG[0] / 2 + 0.3 + B                 # 7.6: the body's underside over the axle. 1.0 HIGHER since the 695
                                             # (2026-12-14, was 6.6): its seat needs it (and the set screw's nut
                                             # did, gone 2026-12-15). The board does not move (BOARD_Z)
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
ROLL_PIN_KEY = 3.2                           # the hole through the lip: the 2.5 key (2.9 across its corners) pushes the pin out
ROLL_POCKET = ROLL[0] / 2 + 0.5             # 7.0: the pocket's floor off the roller's centre (3.0 of body to the seat)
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
# SIZED TO THE BODY'S FLOOR (lead, 2026-12-05): the floor is 4.8 thick everywhere with motors, drivers and the anchor
# 0.5-0.8 over it, so the slot's depth is what the floor can give. cadkit's arrow was 2.4 across (a 2.7 slot, 2.1 of
# roof, a one-bead stem); it is replaced below.
# THE SECTION, REDRAWN HERE (user, 2026-12-15): "adjust these edges A and B to be at least 1.6mm long" and "model
# the 90 degree corners based on what the slicer can actually draw". cadkit's arrow at 2.4 had a 0.95 stem wall (A)
# under a 0.8 hook (B); its slanted top is CUT FLAT instead ("so long as we keep B at 1.6"), so the slot still fits
# the body's 4.8 floor. In the joint's frame (y across, z up from the mating plane, the stem's wall at y = 0):
#   stem wall (A) 0 -> JOINT_A, hook underside (B) 0 -> JOINT_B, the hook's outer wall up JOINT_HOOK_H to the flat
#   top, the top in to JOINT_TOP_IN past the stem's wall, then ONE 45 deg ramp down to the face (it is printed
#   first on the vertical housing, which builds across its rails).
# EVERY WALL OF IT TWO BEADS, AND AS MANY RAILS AS FIT (user, 2026-12-17: "let's go 1.6"; "as many joints as we can fit
# while ensuring both the mortises and tenons keep enough thickness to print reliably"): the hook (was 1.2), the
# slot's lip (was 1.4), the neck at the hook, the floor over the slot and the body between two slots. 0.6 more height:
# the rail 3.8, THE BODY'S FLOOR 5.4 WHERE A LEVER GOES (was 4.8; the body has no slots drawn yet).
# CORNERS AS THE SLICER LAYS THEM: where the section lies IN the layers (the body, built along its slots; the
# standard housings, built along their rails) a convex corner is the outer wall's bead turning: r = half that bead,
# JOINT_CORNER_R (slicer_check: a sharp square corner under its 0.82 bead stands 0.17 off). A CONCAVE one (under the
# hook, and the stem's foot on the face) is rounded too (user, 2026-12-17: "the rounding isn't complete"): drawn
# sharp it PRINTS at about 1.05 (print_corners.PRINTS_SHARP, measured), and two of those do not fit the 1.6 stem
# wall, so JOINT_INNER_R, all it has room for. The slot's lip, which stands in those corners, is rounded that less the clearance: the gap
# stays JOINT_C round the bend. Where the section crosses the layers (the vertical housing's rails) the corners are
# layer steps and stay SHARP (user, same day), which leaves that rail more room round the same lip.
# THE HOOK'S END FILLS THE SLOT'S POCKET, each rail as it prints (user, 2026-12-17: "there is a fair bit of empty
# space"). The pocket is drawn round: the slicer lays it so, and a corner drawn sharp prints round
# anyway ("that creates an issue at the outer corners where the rounded mortise reduces clearance"). The standard
# rail's tips are concentric with it, JOINT_C off all round. The vertical housing's cannot be a round: its hook grows
# a layer at a time, so it ends in ONE LAYER OF ONE BEAD, centred, on a square hook a layer shorter. That is only
# true with the hook's end on a layer boundary of that housing's build: asserted in _joint_sites.
# THE FACES STAND JOINT_C APART TOO (user, 2026-12-17: "there's 0 clearance here"): the unit's face and the body's
# were drawn touching over their whole width. The body's face is at z = JOINT_C in the joint's frame.
# THE RAIL IS FIXED AND THE SLOT TAKES THE CLEARANCE: with the rail 3.8 tall the slot is 3.8 deep from the body's face
# whatever JOINT_C is (1.6 of the 5.4 floor over it), and the slot's lip is JOINT_A - 2 JOINT_C. So one rail of each
# kind tries every clearance (src/test/lever_joint_coupon.py), and the pick changes only the body.
JOINT_C = 0.40                               # per side, PICKED FROM THE COUPONS (user, 2026-12-17, set 4 at 0.30 0.35 0.40: the
                                             # standard rails "fit the medium and large clearance similarly, so I say go with the
                                             # large clearance since we'll be extending the joint to a longer length"; the vertical
                                             # lever's "a bit tighter but still reasonable"). Was cadkit's 0.15; the
                                             # fit plates of 2026-10 had 0.25 too tight for this pairing of prints,
                                             # 0.30 right for a layer-made rail in an in-layer slot and 0.33 for both in-layer
JOINT_A = 2 * B + 2 * JOINT_C                # 2.4: the stem's wall under the hook: the slot's lip is two beads
JOINT_B = 4 * B                              # 3.2: the hook's underside, its round end included. Was 2.0 (user, 2026-12-17: "a
                                             # longer section for the part that actually retains along Z"): the rounds at both its
                                             # ends left 0.5 of flat on the lip, and none with the rail pushed to the ramp's side.
                                             # Now 1.7, and 1.2. No height; the lip and the hook reach 1.6 x as far
JOINT_LAYER = 0.4                            # the print's layer: the vertical rail's hook ends in one, a bead (B) high
JOINT_HOOK_H = 2 * B                         # 1.6: the hook's outer wall to the flat top
JOINT_TOP_IN = 2 * B - JOINT_HOOK_H          # 0: the flat top past the stem's wall, then the ramp: the neck is two beads
JOINT_H = JOINT_A + JOINT_HOOK_H             # 4.0: the rail's height
JOINT_MID = 0.6                              # the stem's wall, from the site's centre line
JOINT_INNER_R = 0.95                         # the standard rails' concave corners, up the stem wall.
                                             # The slot's convex corners, which stand in them: that less the clearance
JOINT_CORNER_R = 0.55                        # the standard rails' convex corners, round the hook's end.
                                             # The slot's concave corners round them: that and the clearance
JOINT_ROOT = 1.0                             # the tenon's root, into its housing
JOINT_PITCH = 15 * B                         # 12.0: rail to rail, THE CHASSIS'S OWN COMB (user, 2026-12-17: "The chassis needs to
                                             # allow varying installation positions along Y"), so nothing in it is special to a
                                             # place. 8.0 was the closest; 12 leaves a LAND between any two slots that the
                                             # lock screw may mark ("increase the joinery spacing such that a screw could fit
                                             # between any two joints"). Whole layers (0.4)
LAND_Y, LAND_W, LAND_D = JOINT_MID + 5.7, 3.2, 0.6   # its groove, from a site's centre line toward the hook: the screw's tip bears
                                             # on the groove's floor, so a mark and its burr stay under the sliding face.
                                             # All of it between the hook's slot (3.6 at JOINT_C 0.40) and the next slot's ramp
                                             # (7.8): nothing hollow behind it, the lip's root whole. A SCOOP, one arc from
                                             # edge to edge, its edges rounded (user, 2026-12-17: "round the 90 degree corners")
LAND_EDGE_R = 0.4
JOINT_Y = tuple(-15.0 + JOINT_PITCH * i for i in range(4))   # the standard levers' FOUR, along the unit's X. The land past the
                                             # first is at y -21.3, in the -Y cheek: the lock screw's (LOCK_Y)
JOINT_X1 = -8.0                              # .. which stop here: in front of it the roof is open for the fold
JOINT_VERT_X = tuple(-43.6 + JOINT_PITCH * i for i in range(3))   # the vertical lever's THREE, ACROSS the unit, over its lanes' roof (the
                                             # bay is open on top in front of them). The housing is built from its
                                             # lanes' open end toward the front (PRINT_UP), so the ramps face -X
# THE LOCK SCREW (user, 2026-12-17: "retaining the lever once it's where you want it .. at the +x end we already have
# extra length because of the teardrop shape on the bearing cuts, could we fit an M3 into that space?"): an M3 x 10
# socket head (the 2.5 key) in the cheek without the board, tilted in over the bearing's teardrop, up and toward -X, its
# tip on a land of the chassis. A press pushes the unit -X, INTO the tip.
# IT THREADS IN AN M3 INSERT USED AS A NUT, dropped into a pocket from the mating face, NO HEAT (user, same day: the
# square nut's slot left "unprintably thin plastic"; "the insert just needs enough plastic around it to stop it from
# rotating"; "it is acting as a nut here so no heat"): the screw's push seats it on the pocket's floor. Two beads round
# it, and two between its pocket and the bearing's seat. Its mouth end is sunk until its whole rim is under the face.
# THE TILT (user: "could we angle the screw more down or do we need it to be 45 degrees?"): not needed, and with the
# insert it buys no length either: the nose is 6.1 past X_FRONT at 40 deg and 7.1 upright (tools: lock_point at each
# tilt). A 45 deg screw pushes the unit +X as hard as it lifts it when it is tightened; at 20 the push is a third of
# the lift, which the tip's bite holds. 20 on both levers (6.9 and 5.5 of nose; under 20 the vertical lever's screw
# comes too near its bearing, its land being where it is).
LOCK_L = 10.0
LOCK_TILT = {False: 20.0, True: 20.0}        # from upright, by `vert`
LOCK_WALL = 2 * B                            # round the insert's pocket, and off the seat


def _lock_sink(vert: bool) -> float:
    """The insert's mouth end, along the screw under the mating face: all of its rim under that face, tilted as it is."""
    return M3.insert_od / 2 * math.tan(math.radians(LOCK_TILT[vert])) + 0.1


JOINT_VERT_CAP = JOINT_VERT_X[0] - JOINT_PITCH   # -55.6: the comb's one place on the vertical lever's cap (user, 2026-12-17:
                                             # "The cap on the LKV has no tenon")
LOCK_Y = JOINT_Y[0] - LAND_Y                 # -21.3
LOCK_VERT_Y = BAY_HW + (HOUS_HW - BAY_HW) / 2   # 20.1
SLOT_WALL = 3 * B                            # the stand-in body past its end slots
# WHAT HOLDS THE UNIT ALONG ITS RAILS: NO JACK (user, 2026-12-15: "Get rid of the jacks and the extra plastic you added
# for them"). The two M4 x 8 jacks in tabs, their inserts, the cap's 9.6 run-out past X_END that held them (X_CAP_FACE)
# and the vertical housing's tab are gone; the cap ends at X_END like the vertical unit's. Nothing but the rails' fit
# holds the unit along the slots now.


def _joint_pts(c: float, below: float, wide: float) -> list:
    """The section (dilated `c`, mitred), and the slab under the mating plane `below` deep, `wide` past each side:
    the host the rail stands on, or the room outside the body round a slot. Stem wall at y = 0, hook toward +Y."""
    yt = -JOINT_TOP_IN - c * (math.sqrt(2) - 1)         # the top's ramp end
    yf = -JOINT_TOP_IN - JOINT_H - c * math.sqrt(2)     # the ramp's foot on the face
    yr = JOINT_B + c
    return [(yr + wide, -below), (yr + wide, c), (c, c), (c, JOINT_A - c), (yr, JOINT_A - c), (yr, JOINT_H + c),
            (yt, JOINT_H + c), (yf + c, c), (yf - wide, c), (yf - wide, -below)]


def _joint_half(length: float, mortise: bool, layered: bool = True, c: float = JOINT_C) -> cq.Workplane:
    """A rail (or its slot's cutter) of `length`, in the joint's own frame, centred across: along +X from 0, the
    mating plane z = 0, the ramp toward -Y and the hook toward +Y. `layered`: the RAIL's section lies in its print's
    layers (the standard housings); False for the vertical housing's, built across them. The slot's body is always
    built along it. Corners rounded as they print (see JOINT_CORNER_R, JOINT_INNER_R)."""
    r, ri = JOINT_CORNER_R, JOINT_INNER_R
    rl, rp = ri - c, r + c
    if mortise:                                        # the body's convex corners (the cutter's concave ones), then its concave
        prof = (cq.Workplane("YZ").polyline(_joint_pts(c, JOINT_ROOT + 1.0, 2.0)).close()
                .offset2D(rl, "arc").offset2D(-rl, "arc").offset2D(-rp, "arc").offset2D(rp, "arc"))
    else:
        prof = cq.Workplane("YZ").polyline(_joint_pts(0.0, JOINT_ROOT, 2.0)).close()
        if layered:                                    # the rail's concave corners filled, then its convex ones rounded
            prof = prof.offset2D(ri, "arc").offset2D(-ri, "arc").offset2D(-r, "arc").offset2D(r, "arc")
    w = prof.extrude(length)
    if not mortise and not layered:                    # its last layer is one bead: the hook's two tips go
        z0, z1 = JOINT_A, JOINT_H
        for za, zb in ((z0, (z0 + z1 - B) / 2), ((z0 + z1 + B) / 2, z1)):
            w = w.cut(box_at(length + 2, JOINT_LAYER, zb - za, x=length / 2, y=JOINT_B - JOINT_LAYER / 2, z=(za + zb) / 2))
    if not mortise:                                    # its own width of host under it, not the slab's margins
        y0, y1 = -JOINT_TOP_IN - JOINT_H, JOINT_B
        w = w.intersect(box_at(length + 2, y1 - y0, JOINT_H + JOINT_ROOT + 2, x=length / 2, y=(y0 + y1) / 2,
                               z=(JOINT_H - JOINT_ROOT) / 2))
    return w.translate((0, JOINT_MID, 0))


def _joint_sites(vert: bool) -> list:
    """(length, place) for each rail: `place` takes the joint's frame to the unit's. Hooks open toward the player:
    the unit's -Y on a standard lever; the vertical lever's +X (it lies turned, its +X toward the player).
    EVERY RAIL THE UNIT HAS FACE FOR (user, 2026-12-17: "why not use the full available space to fit more"): the
    vertical lever's comb goes on over its two cheeks, in front of the bay, short rails a cheek long; the one over the
    lock screw's nut is on the other cheek only. The standard lever's rail on the board's cheek runs to the front."""
    if vert:
        xs = [JOINT_VERT_X[0] + JOINT_PITCH * k for k in range(len(JOINT_VERT_X) + 2)]
        for xc in xs + [JOINT_VERT_CAP]:                                      # the hook's end, up its build from X_LANE0: whole layers
            up = (xc + JOINT_MID + JOINT_B - X_LANE0) / JOINT_LAYER
            assert abs(up - round(up)) < 0.02, "the vertical rail's hook ends %.2f layers up" % up
        assert JOINT_VERT_CAP + JOINT_MID - JOINT_H >= X_END and JOINT_VERT_CAP + JOINT_MID + JOINT_B <= X_LANE0
        assert xs[-1] + JOINT_MID + JOINT_B <= X_FRONT and abs(xs[-1] + LAND_Y - lock_point(True)[0]) < 2.5
        at = lambda xc, y1: (lambda w: w.rotate((0, 0, 0), (0, 0, 1), -90.0).translate((xc, y1, -Z_BOT)))
        cheek, k = HOUS_HW - BAY_HW, (1 if LOCK_VERT_Y > 0 else -1)
        out = [(2 * HOUS_HW, at(xc, HOUS_HW)) for xc in (JOINT_VERT_CAP,) + JOINT_VERT_X]   # the first is the cap's
        out += [(cheek, at(xs[-2], HOUS_HW)), (cheek, at(xs[-2], -BAY_HW))]
        return out + [(cheek, at(xs[-1], -BAY_HW if k > 0 else HOUS_HW))]
    at = lambda x1, yc: (lambda w: w.rotate((0, 0, 0), (0, 0, 1), 180.0).translate((x1, yc, Z_TOP)))
    assert JOINT_Y[-1] - JOINT_MID - JOINT_B >= BAY_HW + B, "the board's cheek does not carry its rail"
    return [(JOINT_X1 - X_END, at(JOINT_X1, yc)) for yc in JOINT_Y[:-1]] + [(X_FRONT - X_END, at(X_FRONT, JOINT_Y[-1]))]


def _rails(vert: bool = False) -> cq.Workplane:
    w = None
    for length, place in _joint_sites(vert):
        r = place(_joint_half(length, False, not vert))
        w = r if w is None else w.union(r)
    return w


def land_cutter(length: float) -> cq.Workplane:
    """A land's groove in the joint's own frame (along +X from 0, the body's face at z = JOINT_C)."""
    rad = ((LAND_W / 2) ** 2 + LAND_D ** 2) / (2 * LAND_D)
    zc = JOINT_C + LAND_D - rad
    prof = (cq.Workplane("YZ").moveTo(-LAND_W / 2 - 2.0, -1.0).lineTo(-LAND_W / 2 - 2.0, JOINT_C).lineTo(-LAND_W / 2, JOINT_C)
            .threePointArc((0.0, zc + rad), (LAND_W / 2, JOINT_C)).lineTo(LAND_W / 2 + 2.0, JOINT_C).lineTo(LAND_W / 2 + 2.0, -1.0).close()
            .offset2D(LAND_EDGE_R, "arc").offset2D(-LAND_EDGE_R, "arc"))
    return prof.extrude(length).translate((0, LAND_Y, 0))


def _lock_dir(vert: bool) -> tuple:
    t = math.radians(LOCK_TILT[vert])
    return (-math.sin(t), 0.0, math.cos(t))            # up and toward -X


def _seat_gap(x: float, z: float) -> float:
    """From a point in the cheek's XZ to the bearing seat's outline: its circle, and the teardrop's flanks to the apex."""
    rad = _SEAT_D / 2
    ax = rad * math.sqrt(2.0)
    t = rad * math.sqrt(0.5)
    best = abs(math.hypot(x, z) - rad) if x < abs(z) or math.hypot(x, z) < rad else 1e9
    for k in range(101):
        f = k / 100.0
        best = min(best, math.hypot(x - (t + (ax - t) * f), abs(z) - t * (1.0 - f)))
    return best


def _lock_clear(xe: float, vert: bool) -> bool:
    """The insert's pocket and the screw's way, LOCK_WALL off the seat all along."""
    d, zt = _lock_dir(vert), (-Z_BOT if vert else Z_TOP)
    into = tuple(-c for c in d)
    pr, hr = M3.insert_pocket_d(NUT, into, PRINT_UP_HOUSING) / 2, M3.clr_d(into, PRINT_UP_HOUSING) / 2
    s = 0.0
    while zt - s * d[2] > -_SEAT_D:
        if _seat_gap(xe - s * d[0], zt - s * d[2]) < (pr if s <= _lock_sink(vert) + nut_depth(M3) else hr) + LOCK_WALL:
            return False
        s += 0.1
    return True


def lock_point(vert: bool = False) -> tuple:
    """Where the lock screw's axis passes the unit's mating face. The standard lever's: as near the bearing as the walls
    allow. The vertical lever's: where the tip's leading edge (its +X side) comes down on the middle of the last land's
    groove, which runs ACROSS it."""
    d = _lock_dir(vert)
    if vert:
        rise = JOINT_C + LAND_D - M3.screw_d / 2 * -d[0]              # the tip's centre over the mating face
        xe = JOINT_VERT_X[-1] + 2 * JOINT_PITCH + LAND_Y - M3.screw_d / 2 * d[2] + rise * -d[0] / d[2]
        assert _lock_clear(xe, True), "the vertical lever's lock screw is too near its bearing"
        return (xe, LOCK_VERT_Y, -Z_BOT)
    xe = 4.0
    while not _lock_clear(xe, False):
        xe += 0.02
    return (round(xe, 2), LOCK_Y, Z_TOP)


def _lock_at(vert: bool, s: float) -> tuple:
    """The point `s` along the lock screw from the mating face, back toward its head."""
    (x, y, z), d = lock_point(vert), _lock_dir(vert)
    return x - s * d[0], y, z - s * d[2]


def _lock(h: cq.Workplane, vert: bool = False) -> cq.Workplane:
    """The housing with the lock screw's nose, its insert's pocket (from the mating face) and its way on out."""
    (x, y, z), d = lock_point(vert), _lock_dir(vert)
    into = tuple(-c for c in d)
    pr = M3.insert_pocket_d(NUT, into, PRINT_UP_HOUSING) / 2 + LOCK_WALL
    deep = _lock_sink(vert) + nut_depth(M3)
    x1 = x + deep * -d[0] + pr * d[2]                  # two beads past the pocket's far corner
    zb = z - deep * d[2] - pr * -d[0]
    k = 1 if y > 0 else -1
    h = h.union(box_at(x1 - X_FRONT + 0.5, HOUS_HW - BAY_HW, z - zb, x=(x1 + X_FRONT - 0.5) / 2, y=k * (HOUS_HW + BAY_HW) / 2, z=(z + zb) / 2))
    # (both from 3 outside the face: tilted, the mouth is a slant across them)
    h = h.cut(fitted_insert_cutter(M3, (x, y, z), into, NUT, depth=deep, overshoot=3.0, print_up=PRINT_UP_HOUSING, roof=False))
    return h.cut(clearance_cutter(M3, (x, y, z), into, 30.0, overshoot=3.0, print_up=PRINT_UP_HOUSING))


def lock_parts(vert: bool = False) -> list:
    """The lock screw run up onto the land, and its insert."""
    d = _lock_dir(vert)
    tip = -(JOINT_C + LAND_D - M3.screw_d / 2 * -d[0]) / d[2]       # the tip's leading edge on the groove's floor
    scr = placed(headed_screw(M3, LOCK_L, *CLAMP_HEAD, socket_af=2.5),
                 lambda w: _rot_z_onto(w, tuple(-c for c in d)).translate(_lock_at(vert, tip + LOCK_L + CLAMP_HEAD[1])))
    return [("lv_lock", scr), ("lv_lock_insert", fitted_insert(M3, _lock_at(vert, _lock_sink(vert)), tuple(-c for c in d)))]


def body_slots(vert: bool = False, shift=(0.0, 0.0, 0.0)) -> cq.Workplane:
    """THE BODY SIDE, A STAND-IN: a piece of the body's floor over the rails with their slots in it, open at both ends (the
    unit slides on along the rails). `shift` moves them, for joint_check()."""
    # one piece, on over the lock screw: the chassis's comb does not stop where the unit's rails do
    (lx, ly, z), past = lock_point(vert), 6.0
    h = JOINT_H + 2 * B - JOINT_C
    if vert:                                           # the slots run along Y; two more of them in front of the rails
        at, n = [JOINT_VERT_CAP + JOINT_PITCH * k for k in range(len(JOINT_VERT_X) + 3)], 2 * HOUS_HW
        x0, x1, y0, y1 = at[0] + JOINT_MID - JOINT_H - SLOT_WALL, lx + past, -HOUS_HW, HOUS_HW
        turn = lambda w, c: w.rotate((0, 0, 0), (0, 0, 1), -90.0).translate((c, HOUS_HW, z))
    else:
        at, n = list(JOINT_Y), lx + past - X_END
        x0, x1, y0, y1 = X_END, lx + past, ly - LAND_W / 2 - 2 * B, at[-1] - JOINT_MID + JOINT_H + SLOT_WALL
        turn = lambda w, c: w.rotate((0, 0, 0), (0, 0, 1), 180.0).translate((lx + past, c, z))
    w = box_at(x1 - x0, y1 - y0, h, x=(x0 + x1) / 2, y=(y0 + y1) / 2, z=z + JOINT_C + h / 2)
    for c in at:
        w = w.cut(turn(_joint_half(n + 2.0, True).translate((-1.0, 0, 0)), c))
        w = w.cut(turn(land_cutter(n + 2.0).translate((-1.0, 0, 0)), c))     # its land's groove
    return w.translate(shift)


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
# dowel's way are on the -Y face. A turn, not a mirror: the same board, bearings and lever.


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
    block's -X face is; the recesses run out to it."""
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
    if not vert:
        # .. and on through the two middle rails over it, or the nut could not go in. They start again past it from
        # their own stems at 45 deg in plan (built -X -> +X)
        h = h.cut(cq.Workplane("XY", origin=(0, 0, Z_TOP)).polyline(
            [(x_nut, -d / 2), (x_nut + L, -d / 2), (x_nut + L + d / 2, 0.0), (x_nut + L, d / 2), (x_nut, d / 2)]).close()
            .extrude(JOINT_H + 1.0))
    if vert:
        # THE NUT'S SLOT OPENS DOWNWARD ON THIS ONE (the lanes are over it, the stop's screw through the web): two
        # RIDGES pinch its mouth, NUT_PINCH a side, so the nut is pressed in past them and stays with the screw out
        for k in (1, -1):
            h = h.union(box_at(L, NUT_PINCH + 0.01, NUT_PINCH_H, x=x_nut + L / 2, y=k * (d / 2 - NUT_PINCH / 2 + 0.005),
                               z=Z_TOP - NUT_PINCH_H / 2))
        # ITS REST STOP (lead, 2026-12-04): the arm hangs on gravity, so at rest its root lies on two STUBS that
        # reach in from the cheeks across the bay's front, where the knee lever's roof is open for the fold (this
        # one never folds)
        zr = REST_Z + REST_GAP
        for k in (1, -1):
            h = h.union(box_at(X_FRONT - REST_X, BAY_HW - REST_KEY + 0.01, Z_TOP - zr, x=(X_FRONT + REST_X) / 2,
                               y=k * (BAY_HW + REST_KEY) / 2, z=(Z_TOP + zr) / 2))
    add, cut = _board_hold(X_LANE0, BOARD_X[1] + LIP[2], HOOKS_X)
    h = h.union(add).cut(cut)
    # the board's stop at its +X end: a bead on the face
    h = h.union(box_at(X_FRONT - BOARD_X[1] - LIP[2], PCB_T + 0.01, Z_TOP - Z_BOT, x=(X_FRONT + BOARD_X[1] + LIP[2]) / 2,
                       y=HOUS_HW + PCB_T / 2 - 0.005, z=(Z_TOP + Z_BOT) / 2))
    if vert:                                           # the cap's rail is the cap's
        rails = _rails(True).intersect(box_at(200.0, 200.0, 200.0, x=X_LANE0 + 100.0))
        return _lock(_turned(h).union(rails), True)
    return _lock(h)


def cap(vert: bool = False) -> cq.Workplane:
    """The end block: the five adjusters' heads and the clamp's in its -X face, the tension nuts in its +X face,
    the tongue's pocket."""
    xf = X_END
    # THE STANDARD CAP CARRIES ITS LENGTH OF THE RAILS (user, 2026-12-17: "should we put the joinery on the cap as
    # well?"): a third of their length, and the end furthest from the axle. It is built along them, as the housing is.
    # (The vertical lever's run across the unit: one of them is over its cap, see below.)
    zt = Z_TOP + (0.0 if vert else JOINT_H + 1.0)
    c = _whole(x_face=xf).intersect(box_at(X_LANE0 - xf + 2, 2 * HOUS_HW + 2, zt - Z_BOT, x=(X_LANE0 + xf) / 2 - 1,
                                           z=(zt + Z_BOT) / 2))
    for s in (1, -1):
        # the tongue, into the housing's pocket: the last thing built (PRINT_UP_CAP)
        y0, y1 = s * TONGUE_GAP, s * TONGUE_HW
        c = c.union(box_at(TONGUE_L + 0.01, abs(y1 - y0), TONGUE_Z[1] - TONGUE_Z[0], x=X_LANE0 + TONGUE_L / 2 - 0.005,
                           y=(y0 + y1) / 2, z=sum(TONGUE_Z) / 2))
        c = c.cut(printable_bore(WASHER[0] + 0.4, WASHER[1] + 0.1, (X_LANE0 - WASHER[1] - 0.1, s * LANE_Y, LANE_Z), (1, 0, 0), PRINT_UP_CAP))
    c = c.cut(clearance_cutter(M3, (X_END, 0.0, CLAMP_Z), (1, 0, 0), X_LANE0 - X_END, overshoot=0.5))
    # the board's -X end lies on the cap's side: its lip and groove run on, and a TAB closes the end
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
    if vert:
        return _turned(c).union(_rails(True).intersect(box_at(200.0, 200.0, 200.0, x=X_LANE0 - 100.0)))
    return c


# (THE AXLE'S SET SCREW, M5 grub in a square nut in a slit, is gone: 2026-12-15, the shaft is pressed in. See AXLE_PRESS)
FACE_X = Z_TOP - 0.4                         # 7.2: the arm's +X face (6.2 before the 695)
LEVER_UP = (0.0, 1.0, 0.0)                   # PRINTS ALONG Y (user, 2026-12-03): the lever is a prism along its axle;
                                             # the axle's bore and the pin's eyes stand upright, the knee's bending
                                             # runs along the layers
EYE_WALL = 1.5 * B                           # 1.2 round the pin
EYES = ((LANE_Y - BLOCK_W / 2, LANE_Y - ROLL[2] / 2 - 0.3), (LANE_Y + ROLL[2] / 2 + 0.3, HUB_HW))   # |y| bands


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
    w = w.cut(printable_bore(AXLE_D + AXLE_PRESS, 2 * BRG_Y0 + 4, (0.0, -BRG_Y0 - 2, 0.0), (0, 1, 0), LEVER_UP))   # the shaft's press bore
    # FEATHER THE SLICER DROPPED (cadkit.slicer_check on the knee lever, 2026-12-05; ends in a flat a bead wide):
    bw = B
    # (3) outside the relief cone's rim, where it leaves the +X face (1.66) and the -Y eye's ring (1.19) at a
    # shallow angle: those crescents, to where they are a bead thick
    h3 = RELIEF_R - r1 + 0.2
    out_r = lambda b: b.cut(printable_bore(2 * RELIEF_R, h3 + 1.0, (0.0, y1 - 0.5, 0.0), (0, 1, 0), LEVER_UP))
    zc = math.sqrt(RELIEF_R ** 2 - (FACE_X - bw) ** 2)
    w = w.cut(out_r(box_at(1.5, h3, zc, x=FACE_X - 0.25, y=y1 + h3 / 2 - 0.01, z=-zc / 2)))
    w = w.cut(out_r(box_at(1.0, h3, 2.2, x=px0 - PIN_D / 2 - EYE_WALL + 0.25, y=y1 + h3 / 2 - 0.01, z=pz0 - 1.1)))
    # the end stop's tip comes to the bare pin: the plate's lip is cut back there
    return w.cut(box_at(2.0, 2 * WEB_HW - 2.0, 7.0, x=PLATE[0] + 0.6 + px0, z=pz0))


def block(lane: str) -> cq.Workplane:
    """A lane's block, its roller's centre at x = 0, on the lane's own line (y = z = 0); `lane`
    picks the side its rail is on."""
    s = SIDE[lane]
    h, hz = BLOCK_W / 2, BLOCK / 2                     # half across (Y), half tall (Z)
    w = box_at(BLOCK_BODY, BLOCK_W, BLOCK, x=-BLOCK_BACK - BLOCK_BODY / 2)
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
    zs = (-3.6, hz + 0.5)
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
    w = w.cut(box_at(ln, dn, hz + 0.5, x=p[0] - ln / 2, y=yr, z=(hz + 0.5) / 2))
    # .. and where it breaks out of the outer side its lower lip feathers to nothing (slicer: 4.4): off, to a bead
    yo = h + rw - 0.01                                 # the rail's outer face, off the lane's line
    zl = math.sqrt((dn / 2) ** 2 - (yo - B - abs(yr)) ** 2)
    w = w.cut(box_at(ln, B + 0.5, zl, x=p[0] - ln / 2, y=s * (yo - B / 2 + 0.25), z=-zl / 2))
    # THE ROLLER'S PIN, STOPPED BY A LIP ON THE LEVER'S SIDE (user, 2026-12-15). The housing's walls are 0.3-0.5 off
    # the pin's OUTER end at every angle, but on the lever's side the main lane's pin had 8+ mm free at rest: crept
    # 0.3 there, the next press ran its end into the lane wall's edge and jammed. The lip (ROLL_PIN_LIP, one bead)
    # closes the bore on the -s side, so the pin can only walk the way a wall stops it. The bore is drawn at the
    # pin's own 5.0, 0.3 under the sideways no-play slip (cadkit.holes, +0.30): a light press. ROLL_PIN_KEY through
    # the lip pushes it out with the 2.5 key. Pressed in from the outer side before the block goes into its lane
    yb = (-h + ROLL_PIN_LIP, h + 0.5) if s > 0 else (-h - 0.5, h - ROLL_PIN_LIP)
    w = w.cut(printable_bore(ROLL[1], yb[1] - yb[0], (0.0, yb[0], 0.0), (0, 1, 0), PRINT_UP_BLOCK))                                 # the roller's pin
    w = w.cut(printable_bore(ROLL_PIN_KEY, BLOCK_W + 1, (0.0, -h - 0.5, 0.0), (0, 1, 0), PRINT_UP_BLOCK))                             # the key's way
    w = w.cut(box_at(ROLL_POCKET - BLOCK_BACK + 0.01, ROLL[2] + 0.6, BLOCK + 1, x=-(BLOCK_BACK + ROLL_POCKET) / 2 + 0.005))   # the rim's pocket
    xs = -BLOCK_BACK - BLOCK_BODY
    w = w.cut(printable_bore(SPRING[0] + 0.4, SEAT_D + 0.01, (xs - 0.01, 0.0, 0.0), (1, 0, 0), PRINT_UP_BLOCK))                       # the spring's seat
    # THE SEAT IS TALLER THAN THE BLOCK (10.4 in 10.2; across Y the block is 10.8: a 0.2 side wall, the rail behind it on
    # the rail's side and opened to the top below on the other): its rim is corners, feathered to nothing at the middle
    # of each side (slicer: 1.55 missing). The rim goes where it is under a bead; the corners centre the spring.
    # Not on the rail's side, where the rail's wall stands behind it
    r = (SPRING[0] + 0.4) / 2
    t = math.sqrt(r * r - (hz - B) ** 2)
    w = w.cut(box_at(SEAT_D + 0.02, 2 * t, BLOCK + 1, x=xs + SEAT_D / 2))
    # .. AND THAT CORNER IS OPEN TO THE TOP: NO ROOF (user, 2026-12-15: model no unsupported overhang, only bridges).
    # Its flat roof at +t was a 0.8 x 1.5 ledge with nothing under its outer edge. Every roof tried in its place made an
    # edge the printer cannot start: sloped across Y, a downward ridge at the seat's round edge; sloped along X off the
    # body, its line across the seat's 45 deg peak climbs under 45 at any slope; a wall at |y| = h - B, a 0.13 fin.
    # So the corner goes, out from the middle trim's wall (|y| = t), the seat's depth: three corners centre the
    # spring (both on the rail's side and this side's lower), and its end coil sits on the seat's floor
    m = -s
    w = w.cut(box_at(SEAT_D + 0.02, h + 1 - t, hz + 1 + t, x=xs + SEAT_D / 2, y=m * (h + 1 + t) / 2, z=(hz + 1 - t) / 2))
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
        out.append((f"lv_roller_pin_{lane}", cyl_y(ROLL[1], ROLL_PIN_L, y - BLOCK_W / 2 + (ROLL_PIN_LIP if s > 0 else 0.0),
                                                   x=xr, z=LANE_Z)))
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
    return out + sensor_refs() + lock_parts()


# ── the sensor end (ENVELOPES ONLY, for the width budget and for bronner's lever board) ───────
def vert_assembly(deg: float = 0.0) -> list:
    """The vertical lever AS BUILT: the standard unit of kind "vert" turned half round X (_turned), with this kind's
    own housing and cap (the joint on top). The board, magnet, ring and dowel turn with it."""
    out = []
    for name, wp in assembly(deg, "vert"):
        if name == "lv_housing":
            out.append((name, housing(vert=True)))
        elif name == "lv_cap":
            out.append((name, cap(vert=True)))
        elif name.startswith("lv_lock"):
            out.append((name, dict(lock_parts(True))[name]))
        else:
            out.append((name, placed(wp, _turned)))
    return out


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
# is gone: a round WINDOW, the magnet's face MAG_BACK short of the board's back. THE SHAFT IS MAGNETIC (440C, user
# 2026-12-15; it was 304 because a steel one shunts some field off the chip -- 51..58 mT here against the chip's
# 30..70, bench to confirm the margin). The magnet is pressed into its ring, the ring a push fit on the shaft's end, and both are captive between the bearing's inner race and the board (MAG_BACK of float).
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
#   cap      -X -> +X, its adjuster face on the bed, the tongue last: every screw's way stands upright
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
    tine = BLOCK_W / 2 - 2.3
    row("roller's pin on the lipped tine (half the load)", f["half"] / 2 / ((tine - ROLL_PIN_LIP) * ROLL[1]), PLA_SHORT, "MPa",
        "%.1f of pin in it" % (tine - ROLL_PIN_LIP))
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
