"""Lever / pedal sensor board — TLE5012B angle sensor + CAN node, x8.

    python3.12 elec/lever_sensor.py       # -> elec/out/lever_sensor.{net,board.json}

ONE BOARD FOR EVERY CONTROL: five knee levers and three foot pedals. It reads the
pivot angle off a diametric magnet on the axle and puts it on CAN bus B.

IT ABSORBS THE BUS-B TEE (user). Earlier rounds hung each lever off a trunk tee by
a single 4-way drop; the trunk now passes THROUGH the board, in on J1 and out on J2.
That deletes eight tee boards and eight cradles. THE COST, stated once because it is
real: a daisy chain means unplugging one lever breaks the bus for everything
downstream of it, which is exactly the property the trunk-and-drop topology was
chosen to have.

TWO 4-WAY PLUGGABLE SCREW TERMINALS (user, 2026-12-03: "the small pluggable screw terminal").
J1 the bus in, J2 the bus out, each a DORABO DB2ERC-2.54-4P header (C2927505) with its DB2EK
plug (C2927485) -- the pair the connector board's motor ports use, so the instrument has one
terminal tool. Both in harness.PH_PINOUT order (5 V, GND, CAN_H, CAN_L): a hop is four wires,
way n to way n, and a lever comes out by its two plugs. (History: JST PH until this respin, XH
before it; both in git.)

THE BOARD LIES BARE-BACK ON THE LEVER HOUSING'S +Y FACE (branner, agent/branner-lever,
src/lever_v2.py, 2026-12-03). Every part is on the OUTER face; the sensor reads the axle's
6 x 3 diametric magnet THROUGH the 1.6 mm board (magnet face 0.3 off the bare back, 2.35 to
the sensing point). One-sided assembly, which is the point (user: "save money by making it
single sided and extending the axel"). Outline 66.0 x 16.9, x -59.0..+7.0, z -11.1..+5.8 about
the axle. Printed clips hold it: no screw, no hole.

THE TWO TERMINALS LIE BACK TO BACK ALONG THE BOARD'S LENGTH SINCE 2026-12-08 (owner), at the
end away from the axle: J1 (in) opens past the board's far end, J2 (out) opens toward the axle
and its plug lies on the board. Nothing hangs below the board, so the same board serves the
vertical lever's mirrored housing. Before that both stood on the top edge with their plugs
hanging down (67 long); in git.

THE CHIP'S POSITION IS NOT NEGOTIABLE. The TLE5012B's sensitive area is at the package's
geometric centre (Infineon data sheet rev 2.0 figure 6-2: within +-0.2 in X and Y, the chip
1.22 +-0.18 above the seating plane), and it must sit on the axle axis. Everything else is
placed around it.

THE SENSOR IS A TLE5012B E1000 SINCE 2026-12-03. WHO DECIDED: bronner, not the user. The user
ruled only that a part we must wait on a restock for is not "well stocked" ("If we have to
wait for a restock seems like it won't match the 'well stocked'"), and had said they could not
answer questions overnight; the choice of THIS part is mine and is for the user to confirm
or overturn at the 2026-12-04 review. The MA730GQ-Z that was here since 2026-11-03 -- itself the replacement
for an MT6701 that ran out -- stood at 0 at JLCPCB and at Mouser with its pin-compatible
siblings, restock about 2027-01-21. Read that day: TLE5012B E1000 (LCSC C123083) 16,663 at
JLCPCB at about $2.5 (the MA730 was $4.08); 0 at Mouser with 7,495 on order. Why this one of
the stocked parts:
  * a GMR sensor reads the DIRECTION of the in-plane field and wants 30 to 70 mT of it (to
    85 C; 30 to 60 to 100 C). The dia 6 x 3 diametric magnet behind the 1.6 board, 0.3 off
    its back, is 3.12 from the chip: 51 mT (N35) to 58 mT (N42), calculated (surface-charge
    integral, 2026-12-03), the middle of the window. The plastic lets the gap run 2.82 (magnet
    against the board) to about 3.22: 51 to 61 mT with N35, 55 to 66 mT with N42. Inside
    30..70; an N42 at the closest gap is over the 60 mT that a 100 C junction would allow,
    so buy N35. OPEN: this is a calculation, nobody has measured the field at the chip.
    The AS5047P (the other stocked 14-bit part) reads the AXIAL field on a 1.1 mm circle
    and wants 35 to 70 mT of that: 36 to 41 mT there, the bottom edge of its window.
  * 15 bit, 1.0 degree maximum error over life and temperature with its auto-calibration,
    an automotive part in an SO-8.
NOT pin-compatible with the MA730 and not the same protocol: SSC, a three-wire SPI with one
bidirectional DATA pin -- so MISO goes to DATA direct and MOSI through R19 (Infineon's own
circuit, data sheet figure 3-6), and the firmware's sensor driver is new.

EVERY PIN NUMBER BELOW IS OFF THE DATASHEET, not a library symbol -- see the
per-part notes. Getting one wrong is the failure this file exists to prevent.

⚠ RE-SPUN 2026-09-21 (5 V bus, AP2112K in place of the 24 V buck) and 2026-12-03 (this
outline, the screw terminals, the automatic placer in place of the hand table).
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

OUT_DIR = os.environ.get("LEVER_OUT") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
# LEVER_OUT: write somewhere else (a trial run); LEVER_X0: a trial far end; LEVER_NO_TP=1: without the four
# debug pads (owner 2026-12-08: size the board without them, then fit them where room is left)
NO_TP = bool(os.environ.get("LEVER_NO_TP"))
os.makedirs(OUT_DIR, exist_ok=True)
os.chdir(OUT_DIR)

import json  # noqa: E402
import re  # noqa: E402

from skidl import ERC, Net, Part, Pin, generate_netlist, subcircuit  # noqa: E402

import harness                                      # noqa: E402
import netcheck                                     # noqa: E402

P = Pin.types.PASSIVE
I, O, PWR, PIN = Pin.types.INPUT, Pin.types.OUTPUT, Pin.types.PWRIN, Pin.types.PWRIN

# ── the board ────────────────────────────────────────────────────────────────
# THE OUTLINE IS branner's ENVELOPE, NOT AN OUTPUT OF THIS FILE (src/lever_v2.py). In its
# frame -- origin on the axle, +Z up, the springs toward -X -- the edges are SPEC_X0..SPEC_X1 and
# SPEC_Z0..SPEC_Z1 below. This file works in board-local mm with the origin at the board
# CENTRE, y up, so the chip sits at CHIP_XY.
# FOOTPRINTS: the MCU's is KiCad's LQFP-48 (7 x 7, 0.5 pitch). The sensor's is KiCad's
# SOIC-8 (3.9 x 4.9, 1.27 pitch), the land Infineon draws for PG-DSO-8 (data sheet figure 6-3:
# 1.27 pitch, 5.69 between the rows' centres, lands 0.65 x 1.31).
MCU_FP = "Package_QFP:LQFP-48_7x7mm_P0.5mm"
SENSOR_FP = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
# THE SPEC'S FOUR EDGES, in the spec's own frame (origin on the sensor, +X toward the
# lever, +Z up). Everything else about the outline is derived from them, because it was
# not: BOARD_W and CHIP_XY were both typed, and both encode the edges, so the +X edge
# moving on 2026-09-29 left this file describing a board that no longer existed while
# every number in it stayed self-consistent (tools/check_board_match.py now says so).
# 2026-12-03: branner's firm envelope (agent/branner-lever d2bde305). Sensor centre 7.0 from
# the +X end and 5.8 below the top edge. -X WAS -53.0: at 60 long the placer found no room
# (the MCU and its crystal fill the 13.8 mm between J2 and the sensor, and the -X field stood
# at 64 % courtyard); 67 places and routes. The real limit is x -65.0 (the end cap), by asking.
# 2026-12-08, TERMINALS BACK TO BACK: -X is -55.0, 62 long. Measured with the placer and router
# (far end / length): without the debug pads 64 meets every rule, 62 and 60 route (60 with the
# regulator further from the sensor than its rule), 58 has no room. With the pads under J2's
# plug: 62 meets every rule and routes with 0 violations, 60 routes with the regulator rule
# broken, 59 has no room. So the pads cost no length. LEVER_X0 is the switch those runs used.
# 2026-12-08 night, 66 LONG (owner: go to 66 mm): -X is -59.0. With NOTHING under J2's plug for the whole of its way
# in (elec/lever_sensor_intent.py) 62 and 64 have no room, 66 places and routes and the regulator is 15 mm from the
# sensor again. Inside the -65.0 the end cap allows.
SPEC_X0, SPEC_X1 = float(os.environ.get("LEVER_X0", -59.0)), 7.0
SPEC_Z0, SPEC_Z1 = -11.1, 5.8
BOARD_W, BOARD_L = SPEC_X1 - SPEC_X0, SPEC_Z1 - SPEC_Z0
# the axle axis in board-local mm -- half the board, less the chip's distance to the far
# edge. Grow the board on +X alone and the CENTRE moves, so this moves too.
#
# ⚠ HANDEDNESS (branner, 2026-12-03 night; the first routed board was the MIRROR IMAGE). The
# board lies on the housing's +Y face with its PART face outward. Seen from the part face with
# +Z up, lever +X is to the LEFT (right = Z x Y = -X). Board-local x runs to the RIGHT, as
# every board file and geom here does, so board x = CHIP_XY[0] - lever x: the sensor is 7.0
# from the LEFT end, the terminals to its RIGHT, the end cap's end at the far right. Every
# lever-frame x in this file goes through BX() and through nothing else.
CHIP_XY = (SPEC_X1 - BOARD_W / 2, BOARD_L / 2 - SPEC_Z1)


def BX(lever_x):
    """Board-local x of a lever-frame x."""
    return CHIP_XY[0] - lever_x

# THE TERMINALS, BACK TO BACK AT THE FAR END, OPENING ALONG THE BOARD'S LENGTH (owner 2026-12-08: "I'd like
# to try the back to back option", then "Let's go flat, no axle change"; before that both stood on the top edge
# with their mouths -Z, which tied the unit to one way up). Lever frame. Each header's pin row runs along Z,
# centred on the board's height; its open face is 8.9 in front of the row and its body's back 1.2 behind it.
#   J1 (in)  opens toward -X: its mouth is ON the board's far end and its plug hangs past it (rot 90)
#   J2 (out) opens toward +X, at the axle: its plug lies over TERM_RUN of bare board, and its lead turns up or
#            down off the board from there (rot 270)
# The backs are TERM_BACKS apart, so the rows are 2.4 + TERM_BACKS apart. Turned opposite ways, way 1 is at the
# BOTTOM of J1 and the TOP of J2 (seen from the part face): the lettering says so at each.
# THE TAILS (branner's fit check, 2026-12-08, src/lever_v2.py, made on the 68 mm trial whose rows were over the
# end cap; at 62 the rows are at x -43.4 and -46.1, over the housing just ahead of the cap, and the same rod runs
# behind them -- branner to remodel and measure, M11): the rows are in front of the
# +Y M4 rod (y 18.9, z -5); the board's back is at y 23.8. Board flat on the face, a 2.2 tail (the longest:
# DORABO 3.50 +-0.30 less 1.6 of board) ends 0.9 from the rod's thread, 0.4 with the rod hard over in its bore;
# round reliefs behind the tails, two of each row's four open into the rod's bore. The owner took that: no stand-off.
TERM_BACKS, TERM_RUN = 0.3, 7.3
TERM_MOUTH_X = SPEC_X0 + 2 * 10.1 + TERM_BACKS            # J2's open face
TERM_ROW_X = {"J1": TERM_MOUTH_X - 8.9 - 2.4 - TERM_BACKS, "J2": TERM_MOUTH_X - 8.9}
TERM_ROT = {"J1": 90.0, "J2": 270.0}
TERM_Z = (SPEC_Z0 + SPEC_Z1) / 2.0
# THE DEBUG PADS LIE UNDER J2'S PLUG (owner 2026-12-08: they are not to cost board length; a plug's body lies on
# the board, so the strip takes no part, but flat copper is fine there). Two by two in the strip's lower half,
# under the plugs' key; probed with J2's plug out. Board-local mm from the strip's sensor-side edge.
# ONLY THE TOP ROW IS LETTERED (DIO, CLK, each word under its pad): lettering prints from 1.27 mm up, and the key
# over them leaves 5.4 of height -- two rows of pads and one of words. The bottom row is GND (left, under DIO) and
# RST (right, under CLK); the manual says so.
TP_AT = {"TP1": (1.9, -3.90), "TP2": (5.4, -3.90), "TP3": (1.9, -7.52), "TP4": (5.4, -7.52)}
TP_WORD = {"TP1": "DIO", "TP2": "CLK"}
TERM_FP = "Steel:DORABO_DB2ERC-2.54-04P_1x04_P2.54mm_Horizontal_Mated_EdgePads"
# branner's clips, 0.8 onto the face at both long edges: the housing's at x +1..+7 and
# x -47..-41.6, the end cap's over the board's last 6 mm. Parts keep 1.0 off those edges there, 1.5 off the
# -X end, 0.5 off the +X end
CLIP_X = ((1.0, SPEC_X1), (-47.0, -41.6), (SPEC_X0, SPEC_X0 + 6.0))
CLIP_KEEP, END_KEEP = 1.0, (0.0, 0.5)      # nothing kept off the far end: J1's mouth is on it

# ⚠ THE REF IS PINNED FROM THE TAG, AND IT HAS TO BE. Every call already passes a tag
# that spells the intended ref ("R5", "C11"), and until 2026-09-18 that was a COINCIDENCE:
# skidl numbered these parts in CREATION order and the order happened to agree. Adding one
# resistor in the MCU block broke it -- R5 vanished, the two I2C pull-ups became R7 and R9,
# and BOARD_NOTES["placements"] is keyed by ref, so three placed parts silently referred to
# refs that no longer existed while a new R9 had no placement and would have landed on the
# origin. The board still generated, ERC still passed, and the netlist was still valid.
# Passing ref= makes the tag authoritative, so where a part is CREATED stops mattering.
def _r(ref, tag, value, desc, pkg="Resistor_SMD:R_0402_1005Metric"):
    return Part(name="R", ref_prefix=ref, ref=tag, tag=tag, dest="NETLIST", tool="skidl",
                value=value, description=desc, footprint=pkg,
                pins=[Pin(num=1, func=P), Pin(num=2, func=P)])


def _c(tag, value, desc, pkg="Capacitor_SMD:C_0402_1005Metric"):
    return Part(name="C", ref_prefix="C", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
                value=value, description=desc, footprint=pkg,
                pins=[Pin(num=1, func=P), Pin(num=2, func=P)])


@subcircuit
def lever_sensor():
    gnd, v5, v33 = Net("GND"), Net("+5V"), Net("+3V3")
    can_h, can_l = Net("CAN_H"), Net("CAN_L")
    for n in (gnd, v5, v33, can_h, can_l):
        n.drive = Pin.drives.POWER

    # ── the trunk, in on J1 and out on J2 ────────────────────────────────────
    # Two 4-way headers, each in the instrument's one bus B order (harness.PH_PINOUT: 5 V,
    # GND, CAN_H, CAN_L; the name is the list's, the PH family is gone from this board), so a
    # hop is four wires way n to way n.
    _trunk = harness.ph_trunk_pins()
    # J2's 5 V way is the SWITCHED downstream supply (+5V_OUT, Q1 below), so IN and OUT are
    # no longer interchangeable: the other three ways still pass straight through.
    v5_out = Net("+5V_OUT")
    v5_out.drive = Pin.drives.POWER
    for j, (ref, side) in enumerate((("J1", "in"), ("J2", "out"))):
        _rail = {"GND": gnd, "V5": (v5, v5_out)[j], "CAN_H": can_h, "CAN_L": can_l}
        names = _trunk[4 * j:4 * j + 4]
        jx = Part(name="DB2ERC-2.54-4P-GN", ref_prefix="J", ref=ref, tag=ref, dest="NETLIST",
                  tool="skidl", value="DB2ERC-2.54-4P-GN",
                  description="lever bus %s, 5 V: 2.54 mm pluggable header, its DB2EK plug takes "
                              "the wires on M1.6 slotted screws (LCSC C2927505 / C2927485)" % side,
                  footprint=TERM_FP,
                  pins=[Pin(num=i + 1, name=n, func=P) for i, n in enumerate(names)])
        ways = tuple(n.rsplit("_", 1)[0] for n in names)
        harness.check_ways(ways, ("V5",), where=ref)
        for i, n in enumerate(ways):
            _rail[n] += jx[i + 1]

    # ── 5 V -> 3V3, AP2112K-3.3TRG1 (LCSC C51118) ─────────────────────────────
    # Replaces the 24 V buck. SOT-23-5 (Diodes Inc DS33549): 1 IN, 2 GND, 3 EN, 4 NC,
    # 5 OUT -- the same part and pin map the output panel uses. EN tied to IN: always on.
    # 1 uF ceramic on each side is the datasheet's stability requirement. Load is ~30 mA
    # (MCU + transceiver + sensor), so it drops (5 - 3.3) x 0.03 = 0.05 W -- nothing.
    # A LINEAR regulator is also the right call beside a magnetic angle sensor: the buck
    # was the one switching node on this board, 15 mm from the angle sensor.
    # Pins off Diodes DS39724 rev 2-2 "Pin Descriptions", SOT25 column, read 2026-09-30:
    #   1 VIN  2 GND  3 EN (high = on)  4 NC  5 VOUT
    u1 = Part(name="AP2112K-3.3", ref_prefix="U", ref="U1", tag="U1", dest="NETLIST",
              tool="skidl", value="AP2112K-3.3TRG1",
              description="600 mA LDO, 5 V -> 3V3 (LCSC C51118)",
              footprint="Package_TO_SOT_SMD:SOT-23-5",
              pins=[Pin(num=1, name="IN", func=PWR), Pin(num=2, name="GND", func=PWR),
                    Pin(num=3, name="EN", func=I), Pin(num=4, name="NC", func=P),
                    Pin(num=5, name="OUT", func=P)])
    # THE REGULATOR SITS BEHIND 2.2 OHM (2026-10-04). The pedal boards are reached through
    # the leg's spring pins, a joint a player can make with the instrument on. A live 5 V
    # bus, a metre of 26 AWG (about 1 uH and 0.3 ohm) and a bare 1 uF ceramic is a tank
    # with a damping ratio near 0.2: it rings to about 7.6 V, and the AP2112's input is
    # 6.5 V absolute maximum. With 2.2 ohm in the branch the ratio is about 0.9 and there
    # is no overshoot to speak of. It costs 0.18 V at 80 mA, against 1.2 V of headroom,
    # and it is in the branch only: the bus itself passes J1 -> J2 untouched.
    # The bus keeps a 100 nF of its own at the connector (the regulator's capacitor is on
    # the far side of the resistor now). It rings on a hot plug like any bare ceramic and
    # does not mind: nothing else is on this net but the connector and the resistor.
    c_bus = _c("C3", "100nF/16V", "bus HF bypass at J1 -- rated for the hot-plug ring")
    v5 += c_bus[1]; gnd += c_bus[2]
    # REVERSED WIRES AT THE PLUG (2026-12-04; the owner fits these wires by hand). With 5 V and
    # GND swapped at J1 the regulator's substrate diode conducted through R8 -- 0.5 A, the arm
    # switch's limit, 0.55 W in an 0402 -- and the pair switch's I/O sat 2.7 V below its ground.
    # D4 takes that current instead: it holds the reversed rail at -0.45 V, the brain's TPS2553
    # folds back and raises its fault line, and nothing on any board of the arm is outside its
    # ratings. 1N5819WS, 1 A 40 V, SOD-323 (LCSC C191023, Hottech, JLCPCB BASIC part, 4.8 M in stock 2026-12-10:
    # no extended-part fee). Until 2026-12-10 it was JCET's B5819WS (C22624, extended), the same diode by its
    # ratings -- 40 V, 1 A, 0.60 V at 1 A, same SOD-323 -- and that one stays the named alternate.
    d_rev = Part(name="D", ref_prefix="D", ref="D4", tag="D4", dest="NETLIST", tool="skidl",
                 value="1N5819WS", description="reverse-polarity clamp across the bus supply at J1 "
                 "(LCSC C191023): K on +5V, A on GND",
                 footprint="Diode_SMD:D_SOD-323",
                 pins=[Pin(num=1, name="K", func=P), Pin(num=2, name="A", func=P)])
    v5 += d_rev["K"]; gnd += d_rev["A"]
    v5_ldo = Net("+5V_LDO")
    r_in = _r("R", "R8", "2R2", "damps the input capacitor against a hot-plugged bus")
    v5 += r_in[1]; v5_ldo += r_in[2]
    v5_ldo += u1["IN"], u1["EN"]
    gnd += u1["GND"]
    v33 += u1["OUT"]
    Net("U1_NC").connect(u1["NC"])
    cin = _c("C1", "1uF", "LDO input")
    v5_ldo += cin[1]; gnd += cin[2]
    cout = _c("C2", "1uF", "LDO output")
    v33 += cout[1]; gnd += cout[2]

    # ── CAN transceiver, TCAN3413DR (LCSC C22433320), the brain's bus-A part ──────────────
    # SOIC-8: 1 TXD, 2 GND, 3 VCC, 4 RXD, 5 VIO, 6 CANL, 7 CANH, 8 STB (pull-up inside: R3 to
    # GND holds normal mode). TI SLLSFS8 (ZHCSRW5A) table 4-1, read 2026-12-04.
    # ⚠ NOT THE SN65HVD230 THAT STOOD HERE UNTIL 2026-12-04, AND THE REASON IS THE BOOT0
    # DETECTOR (U6). An unpowered SN65HVD230 is not high impedance: its bus pins take 100 to
    # 350 uA at 7 V with VCC = 0 (SLOS346 p.8), 20 to 70 kohm to ground each. Every board's
    # transceiver hangs on the pass-through pair whether the board is powered or not, and the
    # only bias while the first board of an arm boots is the brain's own transceiver, 2.3 V
    # behind 20 to 50 kohm. Eight unpowered parts pull CAN_H to about 0.3 V (0.7 V at best)
    # against the detector's 0.94 V: the first board reads "USB", starts the ROM loader, never
    # powers the next, and the arm never comes up. One board on a bench passes, which is how it
    # hid. The TCAN3413 leaks 5 uA at most at 5 V unpowered (SLLSFS8 7.5, ILKG(IOFF)): eight of
    # them and eight detectors take under 13 uA at 0.94 V, the brain supplies 27 uA there at
    # its weakest, so CAN_H rests at 1.4 V or more (about 2 V typical). It also stands +-58 V on
    # the bus pins (the SN65HVD230: -4..16 V) and has a dominant time-out. Found by the
    # 2026-12-04 pre-order validation; calculated, not bench-proven.
    can_tx, can_rx = Net("CAN_TX"), Net("CAN_RX")
    # ⚠ ref= PINNED: this part has always been U2 on the board (skidl numbered it second,
    # after the buck), and with the buck gone creation order would make it U1.
    u3 = Part(name="TCAN3413DR", ref_prefix="U", ref="U2", tag="U3", dest="NETLIST",
              tool="skidl", value="TCAN3413DR", description="3.3 V CAN transceiver, high impedance unpowered",
              footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
              pins=[Pin(num=1, name="D", func=I), Pin(num=2, name="GND", func=PWR),
                    Pin(num=3, name="VCC", func=PWR), Pin(num=4, name="R", func=O),
                    Pin(num=5, name="VIO", func=PWR), Pin(num=6, name="CANL", func=P),
                    Pin(num=7, name="CANH", func=P), Pin(num=8, name="STB", func=I)])
    can_tx += u3["D"]; can_rx += u3["R"]
    v33_can = Net("+3V3_CAN")
    gnd += u3["GND"]; v33_can += u3["VCC"]; v33_can += u3["VIO"]
    can_l += u3["CANL"]; can_h += u3["CANH"]
    # STB has a pull-up inside the part (standby unless driven): R3 holds it low, normal mode.
    # (R3 was the SN65HVD230's slope resistor; same land, same value.)
    rs = _r("R", "R3", "10k", "transceiver STB held low: normal mode")
    u3["STB"] += rs[1]; gnd += rs[2]
    c_xcvr = _c("C4", "100nF", "transceiver decoupling")
    v33_can += c_xcvr[1]; gnd += c_xcvr[2]

    # BUS-B FAR-END TERMINATION, SET BY FIRMWARE (2026-12-03; it was a DIP switch, SW1, set by
    # hand on the end board -- 8.9 mm of lands this outline has no room for, and a step someone
    # can forget). R4 hangs on the pair switch's 2D port, and the switch's OE is a GPIO: the end
    # board selects 2D with OE low (terminated), every other board raises OE (the pair free).
    # The Pi knows the chain order -- each board powers the next (Q1) -- and tells the last one.
    # Until it has, firmware/lever_sensor decides for itself (hw.c): there is NO fixed terminator
    # on bus B anywhere (the brain's transceiver sits mid-bus between the two arms).
    # R4 is 0402: a single 120R across the pair sees ~17 mA in normal traffic, 0.034 W.
    # ⚠ A 100 mW 0402 (Panasonic ERJ2RKF1200X, C413065), NOT THE HOUSE 62.5 mW ONE
    # (2026-10-06, found by elec/voltage_check.py when this board was added to it). The
    # 34 mW is a typical drive at a typical duty. A transceiver's dominant output may be
    # 3 V (the brain's SN65HVD230, SLOS346 VOD max; the TCAN3413 here gives the same 3 V and
    # times a stuck TXD out), so a parked-dominant bus holds 75 mW across this part, 120 %
    # of the house part. Same land, same value.
    rt = _r("R", "R4", "120R 100mW", "CAN termination, in circuit when U5 selects 2D with OE low",
            "Resistor_SMD:R_0402_1005Metric")
    # R4 hangs off the switch's 2D port (U5 below), not off the pair: in USB mode the
    # switch lets go of it, so a terminated end board can still be flashed.
    term_h, term_l = Net("TERM_H"), Net("TERM_L")
    term_h += rt[1]; term_l += rt[2]

    # BUS-PIN CLAMPS. Two SEPARATE bidirectional TVS rather than one three-pin
    # CAN array, on purpose: a 2-pin bidirectional part is symmetric, so there is
    # no pinout to get wrong, and the 3-pin arrays' pin order is the one number I
    # could not verify. The threat is real -- a TRRS plug sweeps every contact on
    # insertion, so the leg's supply momentarily reaches CAN_H and CAN_L, and this
    # transceiver's bus pins are absolute-max -4..+16 V. (That supply is 5 V on the lever
    # bus now, inside the rating -- the clamps stay for ESD, which is what a plug on a
    # player-handled lever mostly sees.)
    for tag, net in (("D2", can_h), ("D3", can_l)):
        d = Part(name="TVS", ref_prefix="D", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
                 value="LESD5L5.0CT1G", description="bidirectional 5 V TVS, bus pin to GND, "
                 "0.5 pF (LCSC C5274293, the USB clamp motor_ctrl and output_panel use) -- the "
                 "pair carries full-speed USB too",
                 # SOD-523, not SOD-123: these are signal-line ESD clamps, not power
                 # TVS, and the big package cost 18 mm2 the board no longer has once
                 # the foot pedal's Y budget capped its height at 22.55.
                 footprint="Diode_SMD:D_SOD-523",
                 pins=[Pin(num=1, func=P), Pin(num=2, func=P)])
        net += d[1]; gnd += d[2]

    # ── MCU, CH32V203C8T6 LQFP-48 (LCSC C3001172) ────────────────────────────
    # CHANGED 2026-11-03 FROM THE G6U6 QFN-28 (user: flash every lever over its own bus
    # wires). The ROM loader serves USB on PA11/PA12 OR PB6/PB7 (WCH CH32V203 EVT doc,
    # "WCHISPTool"), and the QFN-28 has CAN on PA11/PA12 with no remap -- so it cannot
    # put USB on the pair. The C8 brings out USBFS on PB6/PB7 AND CAN1's remap 2 on
    # PB8/PB9, so USB and CAN get their own pins and PA11/PA12 stay unconnected (the
    # ROM may enable USBD there; with nothing attached that is harmless). The C8T6 has
    # 9,420 at JLC against the K8T6's 573 (2026-11-03); the C8U6 QFN-48 is the same
    # silicon in a 7x7 body (1,079) if the board ever needs the room.
    # Pins off WCH CH32V203 datasheet V3.0 table 3-1-1, the LQFP48 column, read 2026-11-03:
    #   1 VBAT  5 OSC_IN  6 OSC_OUT  7 NRST  8 VSSA  9 VDDA  23 VSS_1  24 VDD_IO_1
    #   35 VSS_2  36 VDD_2  47 VSS_3  48 VDD_IO_3  20 PB2 = BOOT1  44 BOOT0
    #   14 PA4 (sensor CS)  15 PA5 SPI1_SCK  16 PA6 SPI1_MISO  17 PA7 SPI1_MOSI
    #   34 PA13 SWDIO  37 PA14 SWCLK  39 PB3  40 PB4  41 PB5
    #   42 PB6 USBFS_DM  43 PB7 USBFS_DP  45 PB8 CAN1_RX_2  46 PB9 CAN1_TX_2
    # ⚠ FIRMWARE: CAN1 on remap 2 (PB8/PB9), not the default pins. PB2 is BOOT1 and is
    # tied to GND here (the ISP wants BOOT1 low): never drive it as an output.
    # (The QFN-28's escape history, BOOT0 tie and rotation table are in git.)
    sck, miso, mosi = Net("SENS_SCK"), Net("SENS_MISO"), Net("SENS_MOSI")
    swdio, swclk, nrst = Net("SWDIO"), Net("SWCLK"), Net("NRST")
    osc1, osc2 = Net("OSC_IN"), Net("OSC_OUT")
    usb_dp, usb_dm = Net("USB_DP"), Net("USB_DM")
    usb_sel, xcvr_en_n, ds_en, boot0 = Net("USB_SEL"), Net("XCVR_EN_N"), Net("DS_EN"), Net("BOOT0")
    pair_off = Net("PAIR_OFF")
    _mcu_pins = (
        (1, "VBAT", PWR), (5, "OSC_IN", I), (6, "OSC_OUT", O), (7, "NRST", I),
        (8, "VSSA", PWR), (9, "VDDA", PWR), (23, "VSS_1", PWR), (24, "VDD_1", PWR),
        (35, "VSS_2", PWR), (36, "VDD_2", PWR), (47, "VSS_3", PWR), (48, "VDD_3", PWR),
        (20, "PB2", I), (44, "BOOT0", I),
        (14, "PA4", O), (15, "PA5", O), (16, "PA6", I), (17, "PA7", O),
        (34, "PA13", P), (37, "PA14", P), (38, "PA15", O), (39, "PB3", O), (40, "PB4", O), (41, "PB5", O),
        (42, "PB6", P), (43, "PB7", P), (45, "PB8", I), (46, "PB9", O))
    u2 = Part(name="CH32V203C8T6", ref_prefix="U", ref="U3", tag="U2", dest="NETLIST",
              tool="skidl", value="CH32V203C8T6",
              description="RISC-V MCU, CAN + USBFS; same toolchain as the controller board",
              footprint=MCU_FP,
              pins=[Pin(num=n, name=nm, func=f) for n, nm, f in _mcu_pins])
    gnd += u2["VSSA"], u2["VSS_1"], u2["VSS_2"], u2["VSS_3"], u2["PB2"]
    v33 += u2["VBAT"], u2["VDDA"], u2["VDD_1"], u2["VDD_2"], u2["VDD_3"]
    nrst += u2["NRST"]
    osc1 += u2["OSC_IN"]; osc2 += u2["OSC_OUT"]
    can_rx += u2["PB8"]; can_tx += u2["PB9"]
    swdio += u2["PA13"]; swclk += u2["PA14"]
    sck += u2["PA5"]; miso += u2["PA6"]; mosi += u2["PA7"]
    usb_dm += u2["PB6"]; usb_dp += u2["PB7"]
    usb_sel += u2["PB3"]; xcvr_en_n += u2["PB4"]; ds_en += u2["PB5"]
    boot0 += u2["BOOT0"]
    pair_off += u2["PA15"]

    # ── THE PAIR IS USB OR CAN: TS3USB221ARSER (LCSC C128396) ──────────────────
    # TI SCDS277C table 4-1 (RSE): 1 1D+  2 1D-  3 2D+  4 2D-  5 GND  6 OE  7 D-  8 D+
    # 9 S  10 VCC; table 7-1: OE low enables, S low D = 1D, S high D = 2D. I/O 5.5 V
    # tolerant, Coff 3.5 pF, Ioff +-2 uA unpowered (sections 5.3, 5.5).
    # D = the bus pair (CAN_H = D+, CAN_L = D-), 1D = the MCU's USBFS pins, 2D = the
    # terminator. S IS PULLED LOW, so a board whose MCU is blank or in its ROM loader
    # presents USB; the application drives PB3 high to take the pair as CAN. The
    # transceiver is NOT behind the switch: it stays on plain copper and is isolated by
    # having its supply cut (Q3), so CAN never passes through 6 ohm of switch.
    u5 = Part(name="TS3USB221A", ref_prefix="U", ref="U5", tag="U5", dest="NETLIST",
              tool="skidl", value="TS3USB221ARSER",
              description="USB / CAN-termination select on the bus pair (LCSC C128396)",
              footprint="Package_DFN_QFN:Texas_UQFN-10_1.5x2mm_P0.5mm",
              pins=[Pin(num=1, name="1D+", func=P), Pin(num=2, name="1D-", func=P),
                    Pin(num=3, name="2D+", func=P), Pin(num=4, name="2D-", func=P),
                    Pin(num=5, name="GND", func=PWR), Pin(num=6, name="OE", func=I),
                    Pin(num=7, name="D-", func=P), Pin(num=8, name="D+", func=P),
                    Pin(num=9, name="S", func=I), Pin(num=10, name="VCC", func=PWR)])
    usb_dp += u5["1D+"]; usb_dm += u5["1D-"]
    term_h += u5["2D+"]; term_l += u5["2D-"]
    can_h += u5["D+"]; can_l += u5["D-"]
    gnd += u5["GND"]
    pair_off += u5["OE"]
    v33 += u5["VCC"]; usb_sel += u5["S"]
    c = _c("C13", "100nF", "switch decoupling")
    v33 += c[1]; gnd += c[2]
    r = _r("R", "R12", "100k", "S pull-down: USB until firmware says CAN")
    usb_sel += r[1]; gnd += r[2]
    # OE low enables the switch: pulled low, so a blank board presents USB (table 7-1)
    r = _r("R", "R18", "100k", "OE pull-down: the pair switch enabled until firmware frees the pair")
    pair_off += r[1]; gnd += r[2]

    # ── WHICH ONE IS ON THE PAIR DECIDES BOOT0: LMV331IDBVR (LCSC C34731) ───────
    # TI SLCS136V table 4-1, DBV: 1 IN+  2 GND  3 IN-  4 OUT (open drain)  5 VCC.
    # IN- = 0.32 x CAN_H (R13 1M over R14 470k), IN+ = 0.30 V (R15 100k over R16 10k): the
    # pair reads CAN above about 0.94 V. A biased CAN bus holds CAN_H at 2.0-3.0 V recessive
    # (ISO 11898) and higher dominant: IN- >= 0.64 V, twice the threshold,
    # OUT low, BOOT0 low, the application runs. A USB host's 15k pull-downs (or a dead,
    # floating pair -- R14) hold it near 0: OUT lets go, R17 pulls BOOT0 high, and the
    # chip starts its ROM loader on PB6/PB7. BOOT0 is sampled only at reset, so the
    # device's own D+ pull-up appearing afterwards changes nothing.
    # ⚠ IN- is never above VCC+ (rev O absolute maximum): bus B's 7.8 V transient (its
    # clamps' breakdown) is 2.5 V there, and unpowered the 1M limits the clamp current to 8 uA.
    # That is why the divider is 1M / 470k and not 1M / 1M (3.9 V).
    u6 = Part(name="LMV331", ref_prefix="U", ref="U6", tag="U6", dest="NETLIST",
              tool="skidl", value="LMV331IDBVR",
              description="bus-is-USB detector -> BOOT0 (LCSC C34731)",
              footprint="Package_TO_SOT_SMD:SOT-23-5",
              pins=[Pin(num=1, name="IN+", func=I), Pin(num=2, name="GND", func=PWR),
                    Pin(num=3, name="IN-", func=I), Pin(num=4, name="OUT", func=O),
                    Pin(num=5, name="VCC", func=PWR)])
    sense, vth = Net("BUS_SENSE"), Net("BUS_VTH")
    vth += u6["IN+"]; sense += u6["IN-"]; boot0 += u6["OUT"]
    gnd += u6["GND"]; v33 += u6["VCC"]
    c = _c("C14", "100nF", "comparator decoupling")
    v33 += c[1]; gnd += c[2]
    for tag, val, a, b, what in (
            ("R13", "1M", can_h, sense, "CAN_H into the detector"),
            ("R14", "470k", sense, gnd, "divides CAN_H; reads a floating pair as USB"),
            ("R15", "100k", v33, vth, "threshold, 0.30 V"),
            ("R16", "10k", vth, gnd, "threshold, 0.30 V"),
            ("R17", "10k", v33, boot0, "BOOT0 pull-up: high unless the bus is CAN")):
        r = _r("R", tag, val, what)
        a += r[1]; b += r[2]

    # ── THE TRANSCEIVER'S SUPPLY, default off: AO3401A (LCSC C15127) ──────────
    # Unpowered, the TCAN3413's bus pins are high impedance (5 uA at 5 V); powered, its
    # receiver bias would hold both lines near 1.9 V and wreck USB's single-ended states.
    # So it is off until the application turns it on (PB4 low). AO3401A SOT-23: 1 G, 2 S,
    # 3 D (AOS datasheet); Vgs -3.3 V gives about 60 mohm against 50 mA.
    def _pfet(tag, what):
        return Part(name="AO3401A", ref_prefix="Q", ref=tag, tag=tag, dest="NETLIST",
                    tool="skidl", value="AO3401A", description=what + " (LCSC C15127)",
                    footprint="Package_TO_SOT_SMD:SOT-23",
                    pins=[Pin(num=1, name="G", func=I), Pin(num=2, name="S", func=P),
                          Pin(num=3, name="D", func=P)])
    q3 = _pfet("Q3", "transceiver supply switch, off by default")
    v33 += q3["S"]; v33_can += q3["D"]; xcvr_en_n += q3["G"]
    r = _r("R", "R11", "100k", "holds the transceiver off until firmware")
    v33 += r[1]; xcvr_en_n += r[2]

    # ── THE NEXT BOARD'S POWER, default off: AO3401A + 2N7002 ───────────────────
    # Every board downstream is dark until this one's firmware (PB5 high) lets it up, so
    # the chain powers in order and a blank board is the ONLY ROM loader on the pair: the
    # boards upstream of it are running and have let go of the pair (PB3 high, PB4 high);
    # the ones downstream are unpowered. Q1's body diode points J2 -> J1, so it blocks
    # when off; a board plugged in backwards still powers, but no longer gates the next.
    # 2N7002 SOT-23: 1 G, 2 S, 3 D (LCSC C8545).
    q1 = _pfet("Q1", "downstream 5 V switch, off by default")
    ds_gate = Net("DS_GATE")
    v5 += q1["S"]; v5_out += q1["D"]; ds_gate += q1["G"]
    c = _c("C16", "100nF/16V", "the downstream supply's own bypass -- rated for the hot-plug ring")
    v5_out += c[1]; gnd += c[2]
    q2 = Part(name="2N7002", ref_prefix="Q", ref="Q2", tag="Q2", dest="NETLIST",
              tool="skidl", value="2N7002", description="level shift for Q1 (LCSC C8545)",
              footprint="Package_TO_SOT_SMD:SOT-23",
              pins=[Pin(num=1, name="G", func=I), Pin(num=2, name="S", func=P),
                    Pin(num=3, name="D", func=P)])
    ds_gate += q2["D"]; gnd += q2["S"]; ds_en += q2["G"]
    for tag, a, b, what in (("R9", v5, ds_gate, "holds Q1 off"),
                            ("R10", ds_en, gnd, "holds Q2 off while the MCU is in reset")):
        r = _r("R", tag, "100k", what)
        a += r[1]; b += r[2]


    y1 = Part(name="Crystal", ref_prefix="Y", ref="Y1", tag="Y1", dest="NETLIST", tool="skidl",
              value="TAXM8M4RFDCET2T", description="HSE 8 MHz, CL 12 pF (LCSC C403948, the "
              "crystal motor_ctrl and output_panel use) -- CAN bit timing wants a "
              "crystal, not the RC",
              footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
              pins=[Pin(num=1, func=P), Pin(num=2, func=P),
                    Pin(num=3, func=P), Pin(num=4, func=P)])
    osc1 += y1[1]; osc2 += y1[3]
    gnd += y1[2], y1[4]
    for tag, net in (("C5", osc1), ("C6", osc2)):
        c = _c(tag, "15pF", "crystal load: 7.5 in series + ~4.5 of pin and track = CL 12")
        net += c[1]; gnd += c[2]
    c_nrst = _c("C7", "100nF", "NRST filter")
    nrst += c_nrst[1]; gnd += c_nrst[2]

    # ⚠ WITHOUT THESE FOUR PADS THIS BOARD CANNOT BE PROGRAMMED AT ALL, and there are
    # eight to ten of them in the instrument. Audited 2026-09-17, after the same fault
    # was found on the optical board: SWDIO and SWCLK reached the MCU and stopped --
    # single-node nets, which layout drops as unplaceable and DRC cannot complain about.
    #
    # AND UNLIKE THE OTHER BOARDS THERE IS NO SECOND WAY IN. Listed from the netlist,
    # the only externally reachable nets were +24V, CAN_H, CAN_L and GND. The CH32V203
    # has no CAN bootloader -- WCH's ISP is USB or USART -- and this board brings out
    # neither, nor a BOOT0 pin. motor_ctrl and output_panel at least have USB on a
    # connector, so their ROM bootloader is reachable in principle; this one had nothing.
    # An assembled lever board would have been a brick, ten times over.
    #
    # Four pads, not five: the board is FULL. A scan of its courtyards found six free
    # 2.0 mm sites and no contiguous strip at all, so there is no room for the +3V3
    # target-sense pad the optical board carries. SWDIO, SWCLK and GND are clustered
    # within 2.5 mm for a probe; NRST is the outlier, which is the right one to strand
    # because it is only needed for connect-under-reset recovery.
    for _ref, _net, _what in (("TP1", swdio, "SWDIO"), ("TP2", swclk, "SWCLK"),
                              ("TP3", gnd, "GND"), ("TP4", nrst, "NRST")):
        if NO_TP:
            continue
        _tp = Part(name="TestPoint", ref_prefix="TP", ref=_ref, dest="NETLIST",
                   tool="skidl", value="SWD",
                   description="SWD pad -- %s; bare copper, no component" % _what,
                   footprint="TestPoint:TestPoint_Pad_D1.0mm",
                   pins=[Pin(num=1, func=P)])
        _net += _tp[1]
    for tag in ("C8", "C9", "C12", "C15"):
        c = _c(tag, "100nF", "MCU decoupling, one per VDD pair and VDDA")
        v33 += c[1]; gnd += c[2]
    c_bulk = _c("C10", "4.7uF", "MCU bulk -- 0402 since the re-spin (6.3 V X5R)")
    v33 += c_bulk[1]; gnd += c_bulk[2]

    # ── the sensor, TLE5012B E1000, PG-DSO-8 (LCSC C123083; see the header) ──
    # Pins off Infineon's TLE5012B data sheet rev 2.0 (2014-02) table 2-1 and figure 2-3, read
    # 2026-12-03:  1 IFC  2 SCK  3 CSQ  4 DATA  5 IFA  6 VDD  7 GND  8 IFB
    # Read over SSC (4.4.1): 16-bit words, data out on SCK's rising edge and read on its
    # falling edge, 8 Mbit/s at most push-pull. A read is one command word from the master
    # (register address 0x02 for the angle value), then, 130 ns after it, the sensor drives
    # DATA with the value and a safety word carrying an 8-bit CRC and status bits. ONE DATA
    # PIN, so the master must let go of it for the answer: MISO is on DATA direct and MOSI
    # reaches it through R19, 2k2 (figure 3-6's "recommended, e.g. 2.2 kOhm"), which is what
    # keeps the two push-pull drivers from fighting when both are on. 2k2 into the pin's and
    # the track's ~15 pF is a 33 ns corner: a 1 Mbit/s clock is plenty for a lever and far
    # inside it.
    # THE FIELD DIAGNOSTIC IS IN THE STATUS REGISTER: S_MAGOL (GMR magnitude out of limit)
    # says a missing or mis-gapped magnet, and every answer's safety word says the same in
    # its status nibble -- over the same three wires, so nothing else is wired.
    # Pin handling: IFA, IFB, IFC are the E1000's incremental-interface OUTPUTS (push-pull,
    # 3.2 "IIF"): left open. CSQ and DATA have internal pull-ups that are "always enabled"
    # (table 4-5 note 1), so the sensor stays deselected while the MCU is in reset and PA4
    # floats; SCK has a pull-down.
    # VDD is 3.0 to 5.5 V, 14 mA typical and 16 maximum (table 4-2): 3V3 straight off the LDO,
    # 100 nF at the pin as every application circuit in chapter 3 draws it.
    # Nothing is burned into the part: zero and direction stay in the MCU.
    u4 = Part(name="TLE5012BE1000", ref_prefix="U", ref="U4", tag="U4", dest="NETLIST",
              tool="skidl", value="TLE5012BE1000",
              description="15-bit GMR angle sensor, SSC (3-wire SPI); sensing point = package centre",
              footprint=SENSOR_FP,
              pins=[Pin(num=1, name="IFC", func=O), Pin(num=2, name="SCK", func=I),
                    Pin(num=3, name="CSQ", func=I), Pin(num=4, name="DATA", func=P),
                    Pin(num=5, name="IFA", func=O), Pin(num=6, name="VDD", func=PWR),
                    Pin(num=7, name="GND", func=PWR), Pin(num=8, name="IFB", func=O)])
    v33 += u4["VDD"]; gnd += u4["GND"]
    sck += u4["SCK"]; miso += u4["DATA"]
    r_dat = _r("R", "R19", "2k2", "MOSI onto the sensor's one DATA pin (Infineon figure 3-6)")
    mosi += r_dat[1]; miso += r_dat[2]
    csn = Net("SENS_CSN")
    csn += u4["CSQ"], u2["PA4"]
    for _n in ("IFA", "IFB", "IFC"):
        Net("SENS_%s_NC" % _n).connect(u4[_n])
    c_sens = _c("C11", "100nF", "sensor decoupling")
    v33 += c_sens[1]; gnd += c_sens[2]


def _sensor_qty():
    """One board per sensed player control: 5 knee levers + 5 pedals (6 + 5 until 2026-12-13, owner: 5 levers + 5 pedals)."""
    from src import dimensions as D
    return D.N_SENSED


_SENSOR_QTY = _sensor_qty()

# WHERE THE PARTS SIT: the sensor on the axle and the two terminals are fixed (below, and in
# elec/lever_sensor_intent.py); every other part is seated by the automatic placer
# (cadkit pcbflow place_flow) from that intent. The hand table that was here until 2026-12-03
# was drawn for a board 21.9 tall and does not fit 16.9.
# the sensor is turned 270 so its supply pins (6, 7) face -Z, where the board has room for
# the bypass; its zero angle is firmware's
_FIXED_CHIP = {"U4": (0.0, 0.0, 270.0),
               **{j: (x, TERM_Z, TERM_ROT[j]) for j, x in TERM_ROW_X.items()}}


BOARD_NOTES = {
    # HOW THE BOARD IS HELD (quality A35, owner 2026-12-03): plastic first, then a neighbouring part
    # with its own screws, then one screw through the board.
    "mounting": {
        "into": "the lever housing's +Y face (src/lever_v2.py, branner): the board lies bare-back "
                "on the face and slides in +X from the housing's -X end",
        "locate": {
            "x": {"by": "the +X stop on the housing ahead of the board, the end cap's corner stops behind it "
                        "(J1's mouth is on that end, so a full tab would close it)",
                  "play": 0.2},
            "y": {"by": "the housing face under the bare back, the corner clips' 0.8 mm lips over "
                        "the top face", "play": 0.1},
            "z": {"by": "the clips at both long edges (x +1..+7, x -47..-41.6 and the end cap's over the last 6 mm)", "play": 0.2},
        },
        "retain": [
            {"by": "plastic", "what": "printed clips on the lever housing and its end cap, 0.8 onto the "
                                      "board's face at both long edges"},
            {"by": "part", "what": "the lever's end cap: its corner stops close the -X end either side of J1's mouth, held by the cap's own M3"},
        ],
        # the sensor's position on the axle: a GMR sensor reads the field's direction, which is
        # uniform near the axis of a 6 mm diametric magnet; 0.5 mm off axis is held as before
        # (Infineon's own chip placement in the package is +-0.2)
        "critical_mm": 0.5,
    },
    # ⚠ THE ONLY BOARD THERE IS MORE THAN ONE OF, AND IT USED TO DECLARE NO COUNT AT ALL.
    # Every other board states it -- optical 1, output_panel 1, motor_ctrl 1, can_tee one
    # per motor -- and this one, the multi-unit board, stated nothing. The count existed
    # only as the BOM's angle-sensor quantity, 11, with no record of what the 11 WERE, so
    # it could not be checked and could not be traced if it moved.
    #
    # It is 6 knee levers and 5 pedals (user, 2026-09-18): one sensed axis each, one
    # angle sensor each, one of these boards each. That is D.N_SENSED, and it reproduces the
    # BOM's 11 independently -- the first time those two numbers have had a common source
    # rather than agreeing by coincidence. Derived, not typed, because a typed board count
    # is how can_tee came to ship a 9 against a ten-motor instrument (see the note there).
    "qty_per_instrument": _SENSOR_QTY,
    "outline_mm": (BOARD_W, BOARD_L),
    "layers": 4,
    "thickness_mm": 1.6,
    # Board-local mm, origin at the board centre; the axle axis lands at CHIP_XY.
    "chip_on_axle_xy": CHIP_XY,
    "vias": [],
    "fixed_chip": {_r: [BX(_x), _y + CHIP_XY[1], _rot]
                   for _r, (_x, _y, _rot) in _FIXED_CHIP.items()},
    # branner's keep-clear strips, board-local boxes [x0, y0, x1, y1]: the clips' reach along
    # both long edges, the two ends, and the run of the mated plugs in front of the headers
    "keep_clear": (
        [[BX(_b), _e0, BX(_a), _e1]
         for _a, _b in CLIP_X
         for _e0, _e1 in ((BOARD_L / 2 - CLIP_KEEP, BOARD_L / 2), (-BOARD_L / 2, -BOARD_L / 2 + CLIP_KEEP))]
        # END_KEEP is (lever -X end, lever +X end) = (board right, board left)
        + [[-BOARD_W / 2, -BOARD_L / 2, -BOARD_W / 2 + END_KEEP[1], BOARD_L / 2],
           [BOARD_W / 2 - END_KEEP[0], -BOARD_L / 2, BOARD_W / 2, BOARD_L / 2]][:1]),
    # FOUR LAYERS: an unbroken GND plane on In1 under a magnetic angle sensor, and the
    # layer set the 0.4 mm-pitch MCU's escape needs. (It was first argued against the 24 V
    # buck's switching loop; the buck is gone and the plane's other two jobs remain.)
    "zones": [("GND", "In1.Cu", 0.3), ("GND", "B.Cu", 0.3)],
    # ⚠ IN1 IS A PLANE, AND THE ROUTER HAS TO BE TOLD. A zone is just copper as far
    # as freerouting is concerned: pour GND on In1 and say nothing, and it will route
    # signals straight through the plane, which is exactly what it did here. The damage
    # is not cosmetic -- a signal in the reference plane splits the return path of every
    # trace that crosses it, and the nets carved through this one included the ones that
    # care most.
    #
    # This was found and fixed on the optical board and the fix never reached the other
    # three 4-layer boards, because it was made where the symptom appeared instead of
    # where the property belonged. A board that pours a plane declares it.
    "plane_layers": ("In1.Cu",),
    # ⚠ THE LAYER LOCAL/RETRIED NETS MAY DIVE TO. In1.Cu is the ground plane and B.Cu
    # carries a second GND pour, so In2.Cu is the one inner layer with no pads on it.
    # Without this the generator has no way off the component layer at all, which is
    # exactly why the nets stranded at the QFN stayed stranded: its only escape was
    # gated on a differential-pair setting this board has no reason to declare.
    "local_inner": "In2.Cu",
    # ⚠ 0.15 mm TRACK, because the tightest part on this board is a 0.4 mm pitch QFN-28
    # and the default 0.25 does not leave its escape fan room to turn. Four nets -- NRST,
    # OSC_OUT, CAN_RX and a +3V3 pin -- were stranded at that package and neither the
    # router nor the generator could get them out.
    # 0.15 on 1 oz copper carries ~0.5 A at a 10 C rise, against this board's largest
    # load of roughly 100 mA; the constraint here is geometry, not current.
    "track_mm": 0.15,
    # 20 passes on the re-spun board: at the default 10 the J1 move alone swapped 0
    # unconnected for 1 (OSC_OUT) -- the router re-plans everything on any change.
    "router_passes": 20,
    # ⚠ AND A PLANE NEEDS STITCHING TO IT. Declaring In1 a plane is only half the
    # job: it stops the router carrying ground THROUGH the plane, and then nothing
    # connects the ground pads TO it. Declared alone it stranded six GND pads on this
    # board -- the pour reaches them, but a pour is what routing can orphan, which is
    # the whole reason the plane is there. Every GND pad gets its own via down.
    "stitch_nets": ("GND",),
    # (the sensor is an SO-8 since 2026-12-03: no belly pad, so no stitch exception of its own)
    "stitch_exceptions": (),
    # ⚠ AND THE MCU'S PIN 1 (VSS, the corner pin) GOES STRAIGHT INTO ITS OWN BELLY LAND.
    # Left to the router it ran north along the package's west edge to a via, and with
    # SCL leaving pin 27 north-eastward that shut SDA -- pin 28, the corner pin between
    # them -- in a 1 mm pocket with no exit: 1 unconnected on every run since J1's
    # ways were re-ordered (2026-10-07). 0.7 mm of copper to the land frees the corner.
    # ⚠ AND THE PASS-THROUGH'S 5 V IS LAID, J1.1 -> J2.1, ON F.Cu (quality A1). Left to the
    # router it went down to In2.Cu at 0.40, and an inner layer needs 0.72 for 0.57 A at a
    # 10 C rise. The two pins share a column with J1's other three between them, so the
    # track steps 1.9 toward the mouth, under J1's own body (nothing else may stand there:
    # the connector zone), runs down, and steps back. 0.725 clear of every pad's edge.
    # (the QFN sensor's two belly-pad links went with it, 2026-12-03)
    "tracks": [],
    # ⚠ NO local_nets ON THIS BOARD, AND THE MEASUREMENT SAYS SO. Pre-laying every
    # short net here took it from 4 unconnected to 7. The generator is not better than
    # the router in general -- it wins on the optical board because twenty identical
    # feedback clusters in a strip holding 107 parts is a pattern, and a pattern is a
    # thing a generator does better than a search. This board is 28 x 21 with 29 parts
    # and the router has slack; deterministic copper laid first only takes that slack
    # away, and the search it constrains could have done better.
    #
    # Worth keeping the number rather than the conclusion: if this board grows a
    # component row, re-measure rather than assuming either way.
    #
    # ⚠ RE-MEASURED 2026-09-19 AS THAT NOTE ASKS, on the 34 x 28 board: "local_nets":
    # ("CAN_RX",) lays ZERO segments. The generator's reach is 6 mm single-linkage and
    # CAN_RX spans 12.5 mm end to end, so pre-laying it is not refused, it is out of
    # range. The conclusion stands for a new reason, which is worth more than the
    # conclusion: the generator is not an option for this net AT ALL, so "pre-lay
    # CAN_RX and CAN_TX fails instead" cannot be reproduced on this board and is not
    # the state to reason from any more.
    # ⚠ A SMALLER VIA, AND IT IS WHAT CLOSES THE CAN FAN -- see the note in
    # lever_sensor() for the measurement. Three signals leave three adjacent 0.4 mm-pitch
    # QFN pins and a 0.6 mm via leaves room for two; at 0.50 all three escape and this
    # board reaches 0 unconnected, 0 violations for the first time.
    #
    # THE PAD IS THE DIMENSION THAT MATTERS, NOT THE DRILL, which the sweep separates:
    #     0.60 / 0.30   1 unconnected (CAN_RX)     -- the fan has room for two
    #     0.55 / 0.30   2 unconnected (SCL, SWDIO) -- worse, not a gradient
    #     0.50 / 0.30   0 unconnected, 12 hole_clearance errors
    #     0.50 / 0.25   0 unconnected, 0 violations
    #     0.45 / 0.25   0 unconnected, 11 hole_clearance errors
    # The drill only shrinks to keep the annulus wide enough for KiCad's DEFAULT 0.25 mm
    # hole-clearance constraint, which the 0.30 drill misses by 0.011 mm.
    #
    # ⚠ (2026-10-06: THE ORDER PAGE DISAGREES WITH WHAT FOLLOWS. The reading of the
    # capability page below concluded "not surcharged"; a real order of a board with the
    # same 0.50/0.25 via was charged about 17 USD for it, plus a Kelvin test and Tg155 the
    # form adds with it. The geometry argument stands; the cost claim does not, and
    # order_options below says what the form actually does.)
    # ⚠ AND IT COSTS NOTHING, WHICH WAS WORTH CHECKING RATHER THAN ASSUMING. The via
    # note in layout.py chose 0.6/0.3 because it is JLCPCB's standard capability, so the
    # obvious reading is that this leaves it. Their published capabilities (2026-09-19)
    # say otherwise on both counts:
    #   * "Min. Via hole size/diameter ... Multilayer: 0.15 mm hole size / 0.25 mm via
    #     diameter", so 0.50/0.25 is inside standard capability, not beyond it.
    #   * The surcharge is specific: "0.2mm or 0.25mm hole size with via diameter LESS
    #     THAN 0.45mm will cost more". 0.50 is above that, so a 0.25 drill here is not
    #     surcharged. It also satisfies their "via diameter should be 0.1mm (0.15mm
    #     preferred) larger than via hole size" -- this is 0.25 larger.
    #   * Their real hole-to-copper rule is "Via hole to Track 0.2mm", LOOSER than the
    #     0.25 KiCad enforces. So the 0.50/0.30 board that failed 12 hole_clearance
    #     checks was failing a house default and not a fab limit -- it is manufacturable
    #     too. 0.50/0.25 is used because it needs no rule relaxed to prove it.
    # 2026-12-09, THE STANDARD VIA AFTER ALL (owner: try re-routing with 0.3 mm vias only). Everything above was
    # measured on the 32 x 22 board. On the 66 x 16.9 board, with the own router: 0.60 / 0.30 routes with 0 unconnected,
    # 0 violations (111 vias, every one 0.60 / 0.30); 0.55 / 0.30 and 0.50 / 0.30 route too. The 0.25 mm hole cost about
    # 37 USD an order at the fab (the via option plus the Kelvin test and Tg155 the form then adds: 14.00 -> 50.78 for
    # ten boards on the order page, 2026-12-08). LEVER_VIA is the switch the trial runs used.
    "via_mm": tuple(float(x) for x in os.environ.get("LEVER_VIA", "0.60,0.30").split(",")),
    # the lever bus passes THROUGH this board (J1 in, J2 out), so the first board of
    # a chain carries every later board supply: up to bus B limit, 0.57 A
    # +5V_OUT carries the rest of its arm: at most five boards at 80 mA peak (M33)
    "net_widths": {"+5V": 0.4, "+5V_OUT": 0.5},
    # the words the silkscreen uses. A legend is as wide as its longest line and this
    # board is 32 x 22: at the full net names the J1 legend and one SWD label only went
    # down at 0.8 mm, under the fab minimum of 1.0
    "silk_labels": {"CAN_H": "H", "CAN_L": "L", "+5V": "5V"},
    # ⚠ THE VIA SIZE IS AN ORDER-FORM FIELD, NOT JUST A GERBER FACT. JLCPCB's own
    # capability page says "please select corresponding via size option when placing
    # order" for 0.2/0.25 mm hole sizes. The gerbers carry the geometry; the process is
    # chosen on the form, and nothing in the drill file makes the operator pick it.
    "order_options": {
        "via size": "0.3 mm hole / 0.6 mm diameter, the form's default (0.3mm/(0.4/0.45mm)): LEAVE IT. Since 2026-12-09 "
                    "no via on this board is under 0.30 mm. If the form opens with 0.25 mm selected (it remembers the last "
                    "board), set it back to 0.3 and see that the Kelvin test and Tg155 it had added are gone.",
    },
    # ⚠ THE ONE DRC WARNING THIS BOARD KEEPS IS COSMETIC, AND IS KEPT ON PURPOSE.
    # silk_overlap x1: the segment of Y1's silkscreen OUTLINE against U2's outline
    # polygon, ~0.96 mm apart at 97.0,104.7. It is two part outlines touching on the ink
    # layer -- not a reference designator over a pad, which is the case that actually
    # costs something, and not anything the fab cannot handle (silk over copper is
    # clipped automatically). The parts either side of it are the crystal and the CAN
    # transceiver, both of which are where they are for routing reasons that took four
    # rounds to settle; moving one to tidy ink would risk the 0 unconnected this board
    # only just reached. Recorded rather than chased, so it is not mistaken later for a
    # warning nobody looked at.
    "refs_on_fab": True,
    # A31: which pins are supplies (the rest on a power net are straps)
    "supply_pins": {"U1": {"1": "VIN"}, "U2": {"3": "VCC", "5": "VIO"},
                    "U3": {"1": "VBAT", "9": "VDDA", "24": "VDD", "36": "VDD", "48": "VDD"},
                    "U4": {"6": "VDD"}, "U5": {"10": "VCC"}, "U6": {"5": "VCC"}},
    # THE WAYS ARE NAMED AT THE WAYS: one word in front of each contact, reading up the board, in
    # the band the mated plug covers (read with the plug out, which is when it is wired), and
    # IN / OUT under them. Board-file mm (origin top left, y down; the board centre is 100, 100).
    "tp_xy": {_t: [BX(TERM_MOUTH_X + TERM_RUN) + _x, _y] for _t, (_x, _y) in TP_AT.items()},
    "run_x": [BX(TERM_MOUTH_X + TERM_RUN), BX(TERM_MOUTH_X)],   # J2's plug lies over this strip: bare copper only (the debug pads)
    "field_x1": BX(TERM_MOUTH_X + TERM_RUN),     # board x where J2's plug run starts: every other part is left of it
    # LETTERING AT THE TERMINALS (board-file mm: centre 100, 100, y down). The two are turned opposite ways, so
    # way 1 is at the TOP of J2 and the BOTTOM of J1: a "1" stands at each, in the 2.4 band between the body and
    # the board's edge. OUT / IN over the bodies. ONE key for both (the connector board's way, owner 2026-12-01),
    # in the strip J2's plug covers: read with the plug out, which is when a lead is wired.
    "silk_fixed": [
        ["OUT", 100.0 + BX(TERM_MOUTH_X) + 4.0, 100.0 - 7.05, "front", 1.27, 0.0],
        ["1", 100.0 + BX(TERM_ROW_X["J2"]), 100.0 - 7.05, "front", 1.27, 0.0],
        ["IN", 100.0 + BX(TERM_ROW_X["J1"]) + 5.0, 100.0 - 7.05, "front", 1.27, 0.0],
        ["1", 100.0 + BX(TERM_ROW_X["J1"]), 100.0 + 7.05, "front", 1.27, 0.0],
        *([[TP_WORD[_t], 100.0 + BX(TERM_MOUTH_X + TERM_RUN) + TP_AT[_t][0], 100.0 - (TP_AT[_t][1] - 1.82), "front", 1.32, 0.0]
           for _t in TP_WORD] if not NO_TP else []),
        ["PLUG\n1 5V\n2 GND\n3 H\n4 L", 100.0 + BX(TERM_MOUTH_X) - TERM_RUN / 2.0, 100.0 - 2.46, "front", 1.35, 0.0]],     # 1.35: the H inks 0.149 at 1.33
    "silk_bare": {"J1": {"name": "IN", "key": "PLUG"}, "J2": {"name": "OUT", "key": "PLUG"}},
    "silk_mark_in_body": {_j: "mated plug: the pin-1 dot in front of the header, under the plug's "
                              "overhang -- read whenever the plug is out" for _j in ("J1", "J2")},
    "no_mounting_holes": True,
    "single_sided": True,       # every part on the outer face; the bare back lies on the housing
    # ── the quality pass (cadkit/PCB_QUALITY.md) ─────────────────────────────
    "quality": {
        # A16, PCB_QUALITY.md 'Steady and transient': U5's pins declared here (so the generated
        # U5 entries step aside), the bus side with its transient judged on the part's ESD rating
        # A2: U2's two supply pins are on opposite rows of the SOIC-8 and the supply field has no
        # seat at the package end (tried 2026-12-04: a cap pinned there leaves TP4 no room)
        "decoupling": {"exempt": {
            "U2.5": "TCAN3413 VIO, the TXD / RXD level shifter's supply (a few mA at 500 kbit/s): the "
                    "same net as VCC (pin 3), whose 100 nF (C4) is 3 mm from pin 3 and under 7 mm of "
                    "track from this pin"}},
        "pin_volts": {
            **{"D4.%d" % n: {"max": 40.0, "src": "Hottech 1N5819WS data sheet p.1: VRRM 40 V, 1 A average, "
                                                 "IFSM 25 A"} for n in (1, 2)},
            # the sensor and its DATA resistor, by hand until elec/voltage_check.py is re-seeded
            # for this board (it still seeds the lever's supply from motor_ctrl)
            **{"U4.%d" % n: {"max": 6.5, "src": "Infineon TLE5012B data sheet rev 2.0 table 4-1: "
                                                "VDD and any pin -0.5..6.5 V"} for n in range(1, 9)},
            **{"R19.%d" % n: {"max": 50.0, "src": "UNI-ROYAL 0402WGF series: maximum working "
                                                  "voltage 50 V"} for n in (1, 2)},
            **{"U5.%d" % n: {"max": 7.0, "peak": "none", "src": 'TI TS3USB221A SCDS277C (2024) s5.1: switch I/O and control inputs -0.5..7 V, VCC -0.5..4.6 V; s5.2: 12 kV HBM on the I/O', "why": "bus B's transient figure (7.8 V) is its clamps' breakdown during an ESD discharge, nanoseconds long, the event s5.2 rates this I/O for (12 kV HBM); 7 V is a DC figure. Nothing holds the pair above 5 V, under the 5.5 V operating rating"}
               for n in (3, 4, 7, 8)},
            **{"U5.%d" % n: {"max": 7.0, "src": 'TI TS3USB221A SCDS277C (2024) s5.1: switch I/O and control inputs -0.5..7 V, VCC -0.5..4.6 V; s5.2: 12 kV HBM on the I/O'} for n in (1, 2, 6, 9)},
            **{_j: {"max": 150.0, "src": "rated V -- DB2ERC-2.54-4P-GN (C2927505): DORABO drawing DB2ERC-2.54-XXP-C (2022.11.24, LCSC C2927505's PDF) technical data: UL group B 150 V / 5 A, withstanding 1300 V / 1 min; IEC 130 V / 5 A (pollution degree 2). Its plug DB2EK-2.54-XXP-C-S (C2927485, 2023.07.05): UL 150 V / 5 A, 26-20 AWG, M1.6 screw at 0.1 N.m. Read 2026-11-30"}
               for _j in ("J1", "J2")},
            "U5.10": {"max": 4.6, "src": 'TI TS3USB221A SCDS277C (2024) s5.1: switch I/O and control inputs -0.5..7 V, VCC -0.5..4.6 V; s5.2: 12 kV HBM on the I/O'},
        },
        "net_volts": {
            "PAIR_OFF": {"peak": 3.45, "v": 3.349, "why": "U3.38 (io) can reach its supply +3V3"},
        },
        "return_slot_ok": {
            "CAN_TX": {"mm": 6.5,
                       "why": "a 500 kbit/s logic line into the transceiver's D pin, driven at the "
                              "MCU's slowest pad speed (2 MHz, hw.c) so its edges are tens of "
                              "ns: a 6 mm detour in its return costs nothing at that rate"},
        },
        "unmatched_ok": {
            "USB_DP": "full speed, 12 Mbit/s, and only for WCH's ROM loader: a bit is 83 ns and "
                      "U5 -> MCU is under 15 mm, 0.1 ns end to end, so no skew it could have is "
                      "1 % of a bit. The pair's long run is the harness (fs_eye, docs)",
        },
        "power_paths": [
            # the bus passes through: the first board of a chain carries the rest, up to
            # the 565 mA maximum of motor_ctrl's TPS2553 at 49.9 k
            {"net": "+5V", "from": "J1.1", "to": ["Q1.2"], "amps": 0.57},
            # the rest of its arm, five boards at most (the lever arm is six) at 80 mA peak
            {"net": "+5V_OUT", "from": "Q1.3", "to": ["J2.1"], "amps": 0.40},
            # this board: MCU ~10 mA at 48 MHz, sensor 10 mA, transceiver 17 mA dominant
            # plus ~35 mA into the bus while it drives -- 80 mA with margin
            {"net": "+5V", "from": "J1.1", "to": ["R8.1"], "amps": 0.08},
            {"net": "+5V_LDO", "from": "R8.2", "to": ["U1.1"], "amps": 0.08},
            {"net": "+3V3", "from": "U1.5", "to": ["U3.24", "U3.36", "U3.48", "U3.9", "Q3.2",
                                                  "U4.6", "U5.10", "U6.5"],
             "amps": 0.08},
            {"net": "+3V3_CAN", "from": "Q3.3", "to": ["U2.3", "U2.5"], "amps": 0.06},
        ],
        # A13 (cadkit/PCB_QUALITY.md): what the DESIGN leaves open, and how many nets each
        # repeated structure is on. The pass fails on any difference from the routed board.
        "unconnected": {
            "U1.4": "the maker's NC pin",
            "U3": {
                "pins": "2 3 4 10 11 12 13 18 19 21 22 25 26 27 28 29 30 31 32 33",
                "why": "GPIO this board gives no function: left open, firmware leaves it an input with pull-down"
            },
            "U4": {
                "pins": "1 5 8",
                "why": "TLE5012B E1000 (rev 2.0 table 2-1, 3.2): IFC, IFA and IFB are its incremental-interface outputs; the angle and the status are read over SSC only"
            }
        },
        "net_groups": [
            {
                "name": "bus B in and out share GND, CAN_H and CAN_L; 5 V is switched (Q1)",
                "pins": [
                    "J[12].[2-4]"
                ],
                "nets": 3,
                "each": 2
            },
            {
                "name": "one CAN transceiver: TX and RX each reach the MCU",
                "nets_like": "CAN_(TX|RX)",
                "count": 2,
                "pads": 2
            },
            {
                "name": "the transceiver's bus pins",
                "pins": [
                    "U2.[67]"
                ],
                "nets": 2,
                "each": 1
            },
            {
                "name": "one angle sensor: its three SSC pins",
                "pins": [
                    "U4.[234]"
                ],
                "nets": 3,
                "each": 1
            }
        ],
        "pinouts": {
            "DB2ERC-2.54-4P-GN": "DORABO drawing DB2ERC-2.54-XXP-C (2022.11.24, sheet 1/1), 'PCB Layout' "
                                 "view: 2.54 pitch, O1.40 holes in one row 8.90 behind the open face, "
                                 "2.20 from each end pin to the body's end, no pin numbers; the way "
                                 "order is the board's, pad 1 at -X (pads at 0 / 2.54 / 5.08 / 7.62). "
                                 "J1 and J2 are each harness.PH_PINOUT (5 V, GND, CAN_H, CAN_L) on ways "
                                 "1-4. The land is the connector board's with 1.9 mm round pads "
                                 "(_EdgePads: 1.9 round, so the two rows stand 2.7 apart back to back). Read "
                                 "2026-11-30 (the drawing is an image)",
            "AP2112K-3.3TRG1": "Diodes DS39724 p.1-2, Pin Descriptions, SOT25 column: 1 VIN, "
                               "2 GND, 3 EN (high = on), 4 NC, 5 VOUT. Board: 1 +5V_LDO, 2 GND, "
                               "3 +5V_LDO, 4 open, 5 +3V3. Read 2026-10-04",
            "TCAN3413DR": (
                "TI TCAN3413 data sheet SLLSFS8 (ZHCSRW5A, Nov 2023) p.3 table 4-1, D package: "
                "1 TXD, 2 GND, 3 VCC, 4 RXD, 5 VIO, 6 CANL, 7 CANH, 8 STB; pads as KiCad's "
                "SOIC-8 -- U2 (lever_sensor): 1 CAN_TX, 3 and 5 +3V3_CAN, 4 CAN_RX, 8 to GND "
                "through R3 (read 2026-12-04)"
            ),
            "SN65HVD230DR": (
                "TI SN65HVD230 datasheet SLOS346O (rev. Apr 2018) p.5 D-package top view + Pin "
                "Functions table: 1 D, 2 GND, 3 VCC, 4 R, 5 Vref, 6 CANL, 7 CANH, 8 RS; pads as "
                "KiCad's SOIC-8 -- U3 (motor_ctrl, brain), U2 (lever_sensor), U203 (brain_board, "
                "output_board): 1 TX, 3 +3V3, 4 RX, 5 open, 8 to GND via the slope resistor (read"
                " 2026-11-18)"
            ),
            "CH32V203C8T6": "WCH CH32V203 datasheet V3.0 table 3-1-1, the LQFP48 column, read "
                            "2026-11-03: 1 VBAT, 5 OSC_IN, 6 OSC_OUT, 7 NRST, 8 VSSA, 9 VDDA, "
                            "23 / 35 / 47 VSS, 24 / 36 / 48 VDD, 14 PA4, 15-17 PA5-PA7 = "
                            "SPI1 SCK / MISO / MOSI, 20 PB2 = BOOT1, 34 PA13 = SWDIO, 37 PA14 = "
                            "SWCLK, 38 PA15, 39-41 PB3-PB5, 42 PB6 = USBFS_DM, 43 PB7 = USBFS_DP, 44 "
                            "BOOT0, 45 PB8 = CAN1_RX_2, 46 PB9 = CAN1_TX_2. Board: those; "
                            "PB2 and the VSS pins to GND, VBAT / VDDA / VDD to +3V3, PA4 the "
                            "sensor CS, PB3 the pair select, PB4 the transceiver supply, PB5 "
                            "the downstream supply, PA15 the pair switch's OE",
            "TS3USB221ARSER": "TI SCDS277C table 4-1, RSE: 1 1D+, 2 1D-, 3 2D+, 4 2D-, 5 GND, "
                              "6 OE, 7 D-, 8 D+, 9 S, 10 VCC; table 7-1 truth table. KiCad "
                              "Texas_UQFN-10_1.5x2mm_P0.5mm (RSE0010A) numbers the same. "
                              "Board: 1 USB_DP, 2 USB_DM, 3 TERM_H, 4 TERM_L, 5 GND, 6 PAIR_OFF, "
                              "7 CAN_L, 8 CAN_H, 9 USB_SEL, 10 +3V3. Read 2026-11-03",
            "LMV331IDBVR": "TI SLCS136V table 4-1, DBV: 1 IN+, 2 GND, 3 IN-, 4 OUT, 5 VCC+. "
                           "Board: 1 BUS_VTH, 2 GND, 3 BUS_SENSE, 4 BOOT0, 5 +3V3. Read 2026-11-03",
            "AO3401A": "AOS AO3401A datasheet Rev 3.1 (December 2023) p.1, SOT23 top-view drawing: 1 G, 2 S, 3 D. Q1: S +5V, D +5V_OUT, G DS_GATE; "
                       "Q3: S +3V3, D +3V3_CAN, G XCVR_EN_N",
            "2N7002": (
                "CJ (JSCJ) 2N7002 datasheet J, Sep 2016 (LCSC C8545) p.1 SOT-23 pin legend: 1 "
                "GATE, 2 SOURCE, 3 DRAIN; pads as KiCad's SOT-23 -- Q2: 1 G DS_EN, 2 S GND, "
                "3 D DS_GATE (read 2026-11-18)"
            ),
            "TLE5012BE1000": "Infineon TLE5012B data sheet rev 2.0 (2014-02) table 2-1 and figure 2-3 "
                             "(top view): 1 IFC, 2 SCK, 3 CSQ, 4 DATA, 5 IFA, 6 VDD, 7 GND, 8 IFB. "
                             "Land: figure 6-3, KiCad's SOIC-8 3.9 x 4.9. Board: 2 SENS_SCK, "
                             "3 SENS_CSN, 4 SENS_MISO (and SENS_MOSI through R19), 6 +3V3, 7 GND, "
                             "1 / 5 / 8 open. Read 2026-12-03",
            "TAXM8M4RFDCET2T": (
                "Yajingxin TAXM8M4RFDCET2T sheet (LCSC C403948, 1 page, no revision printed; page"
                " 1), 'Connection' drawing: crystal between 1 and 3, 2 and 4 marked GND; pads 1-4"
                " counter-clockwise from bottom-left as KiCad Crystal_SMD_3225-4Pin. Board: 1 "
                "OSC_IN, 3 OSC_OUT, 2 / 4 GND (read 2026-11-18)"
            ),
        },
        # The manual review, 2026-10-04. Each entry is the evidence, not a tick. Left OPEN on
        # purpose: M35 (errata)
        # and the order-time items M12, M37, M42. M30 (the order page walk) was done again on 2026-12-08 with the back to back
        # board's package. M11 was
        # measured again by branner on 2026-12-08.
        "manual": {
            "M11": "66 LONG, J2'S WAY IN EMPTY (owner 2026-12-08 night: go to 66 mm). Read from the kept board: under J2's plug width, from its mouth to the back of the plug at the start of its stroke (13.15), there is no part at all; the first one is U2 whose pads start 13.0 from the mouth and its body 13.4. The board grew 4 mm at the far end only (x -59.0..+7.0, the sensor still on the axle): J1, J2, their tails and the end cap's clip strip all moved 4.0 toward -X with that end (pin rows now at x -50.1 and -47.4, J1's plug to x -66.35); the housing's clip strips at x +1..+7 and -47..-41.6 are kept clear where they were. THE HOUSING IS NOT YET RE-DRAWN FOR THIS: src/lever_v2.py still holds BOARD_X -55 and the tails' window at the old rows (its board check stops on the envelope); branner was told 2026-12-08 night with these numbers. Every housing figure below was measured on the 62 mm board and stands only for the parts that did not move. BEFORE THAT, the 62 mm board: THE PLUGS' WAY IN (owner 2026-12-08, after the first placement stood U2, an SO-8 1.75 tall, 0.5 behind J2's seated plug): on this board the 5.85 mm behind J2's seated plug, under the plug's width, holds only 0402 parts and the UQFN (0.55 tall at most; R12, C16, C3, U5, R4, R18, C13, R15, read from the geom), the diodes D2 / D3 / D4 stand 0.57 and more outside the plug's width, and the first part over 0.6 tall under the plug's width is U2 at 13.4 from the mouth against the plug's 13.15 at the start of its stroke. J1's plug comes in from past the board's end. The outline, the terminals, their tails and every clip keep-out are where they were, so the fit below stands: only parts on the front face moved. Measured by branner in the remodelled lever v2 housing (agent/branner-bodyx 68a8135e, this board's geometry, 2026-12-08), solder taken as a 0.7 radius cylinder to the full 2.2 behind the board at both rows. Overlap: lever_v2 self check at rest, quarter, half, three-quarter and full throw and folded, 0 bad for knee, pedal and vertical; housing x board and cap x board 0.000 mm3, standard and mirrored housings. Tails: one window through the +Y wall for both rows; to the adjustment rod's thread 0.73 mm with the rod centred, 0.53 at the block's real play (0.33 with the rod 0.4 toward the wall); to the main spring block's lug 1.86 at the knee's worst throw (pedal 2.58, vertical 3.66) after the rail was shortened 28.5 -> 26.1. No contact at any throw. Plugs: J1's stands past the far end to x -62.35 beside the cap, between the cap's two corner stops (0.4 clear of J1's body each side); J2's lies on the board. Order: board in under the clips, then the cap, then the plugs. Next unit: plug top 2.3 mm from the next housing at the 62 pitch, 2.7 at 62.4; width 59.7 of 62. Vertical lever: the same board and window. Limits: no tail longer than 2.2 behind the board; spring blocks printed before 2026-12-08 have the long rail and must not be used with this board (INSTALL_NOTES)",
            "M30": "IN THE CART 2026-12-10 as lever_sensor_Y49 (saved to the cart, not checked out, not paid; the older line Y40 deleted), 10 boards, THIS package: D4 is now the basic-library 1N5819WS (C191023) in place of the extended B5819WS, nothing else changed (owner 2026-12-10: look for part swaps that avoid extended parts). Form as the Y40 walk: 4 layers, 16.9 x 66 mm, FR4 TG135, HASL with lead, 0.3 mm via default, deburring off, Remove Mark, confirm production file and parts placement both on, Economic, top side. BOM 23 of 23 matched, D4 shown as Basic. PREVIEW, zoomed on D4: its cathode bar is at the +X end of the land, the end of pad 1 (+5V, beside C3), as pcbnew has it. QUOTE for 10: PCB $15.05, assembly $110.77 (components $60.77, extended fee $30.90, ten types), total $125.82 before shipping (was $129.24). BEFORE THAT: in the cart 2026-12-09 as lever_sensor_Y40 (the older line Y38 deleted), 10 boards, THIS package: the 66 mm board re-routed with 0.60 / 0.30 vias only (owner: try re-routing with 0.3 mm vias only). Form: detected a 4 layer board of 16.9 x 66 mm, 10 boards, FR4 TG135, HASL with lead, via size LEFT at the default 0.3 mm (no Kelvin test, no Tg155 added), Remove Mark, confirm production file and parts placement both on and not automatic, Economic, top side. BOM 23 of 23 matched, every row ticked, no shortfall. PREVIEW, 2D: the parts seen sit on their lands, J1 and J2 at the +X end. QUOTE for 10: PCB $15.05 (was $51.83 with the 0.25 mm via), assembly $114.19 (components $61.06, extended fee $33.99), total $129.24 before shipping (was $166.02). BEFORE THAT: "
                   "in the cart 2026-12-08 night as lever_sensor_Y38 (saved to the cart, not checked out, not paid; the older line Y35 deleted), 10 boards, THIS package: the 66 mm board. Form: detected a 4 layer board of 16.9 x 66 mm, 10 boards, deburring off, 0.25 mm via selected (the form adds the Kelvin test and Tg155), Remove Mark, confirm production file and parts placement both on and not automatic, PCBA Economic, top side, 10 assembled, tooling holes by JLCPCB. BOM 23 of 23 matched, every row ticked, no shortfall. PREVIEW, 2D: every part on its lands, U2 the nearest part in front of J2's mouth with only lettering and the four debug pads between. QUOTE for 10 before shipping: PCB $51.83, assembly $114.19, total $166.02. Product description DIY - HS Code 902300. BEFORE THAT, the 62 mm board: in the cart 2026-12-08 evening (owner's request; saved to the cart as lever_sensor_Y35, not checked out, not paid), 10 boards (owner: 10, not 15), THIS package: the board re-placed the same day so J2's plug has a clear way in. Form: detected a 4 layer board of 16.9 x 62 mm, 10 boards, deburring off, 0.25 mm via selected (the form adds the Kelvin test and Tg155), Remove Mark, confirm production file and parts placement both on and not automatic, PCBA Economic, top side, 10 assembled, tooling holes by JLCPCB. BOM 23 of 23 matched, every row ticked, no shortfall. PREVIEW, 2D: every part on its lands, nothing but small parts in front of J2's mouth. QUOTE for 10 before shipping: PCB $51.81, assembly $114.19 (parts $61.06, extended fee $33.99, setup $8.24, hand soldering $3.61, SMT $2.98, stencil $1.55, manual assembly $1.32, nitrogen $0.99, confirm placement $0.45), total $166.00. Product description DIY - HS Code 902300. EARLIER, the first back to back placement: Walked 2026-12-08 on JLCPCB's order page with THIS package (the 62 mm back to back board), as far as the quote, nothing saved to the cart or paid. Form: detected a 4 layer board of 16.9 x 62 mm, 5 boards, 0.25 mm via selected (the form then adds the Kelvin test and the material by itself, as ORDER.txt says), Remove Mark, PCBA Economic, top side, 5 assembled, tooling holes added by JLCPCB. BOM: 23 of 23 rows matched from the package's own file, every row ticked, no shortfall; 13 extended and 10 basic types. PREVIEW: J2 (out) sits with its mouth toward the chips and J1 (in) with its mouth past the far end, back to back over the two pin rows, the silk OUT and IN above them and 1 beside way 1 of each; U1 to U6, Q1 to Q3 and Y1 show their pin-1 dots at the silk marks; the key reads PLUG 1 5V 2 GND 3 H 4 L and the pads DIO and CLK. The form's Confirm Production File and Confirm Parts Placement were left at No on this walk: set both to Yes on order day (ORDER.txt). QUOTE for 5 before shipping: PCB $44.57 (offer $8.00, via size $16.63, Kelvin test $16.61, material $3.33), assembly $85.81 (parts $35.18 for 23 lines, extended-part fees $33.99, setup $8.24, stencil $1.55, SMT $1.67, hand soldering $3.61, manual assembly $0.66, nitrogen reflow $0.91), total $130.38; build 3 days PCB + 3-4 days assembly.",
            "M29": "A12 on the kept board (quality 2026-12-09, the 66 mm board re-routed with 0.60 / 0.30 vias only, 0 FAIL; NO via under 0.30 mm any more, so the surcharged size below is not selected) against JLCPCB's standard 4-layer 1 oz table (the tool's table of 2026-10-04; re-read on order day): narrowest track 0.152 mm (minimum 0.09), smallest via 0.25 mm hole with a 0.125 mm ring (80 vias under 0.30 mm: the fab's surcharged size, select it on the order), plated-hole ring 0.25 mm, silk text 1.27 mm at least with its thinnest ink 0.150 mm, lines 0.15 mm. Tombstoning: every part is on the front and F.Cu carries no pour (the GND pours are on In1.Cu and B.Cu), so no small two-pad part has one pad in a plane (read from the board with pcbnew 2026-12-04; the same stack and pours on 2026-12-08).",
            "M35": "read 2026-10-05. " + 'WCH publishes no errata sheet: its product page lists the datasheet and the reference manual (CH32FV2x_V3xRM) and nothing else, read 2026-10-05. ' + "(CH32V203: same "
                   "manual.) The other parts were not searched for errata sheets",
            "M1": "each hop is four wires between two DB2EK screw plugs, way n to way n: J1 the bus "
                  "in and J2 the bus out, both in harness.PH_PINOUT order (5 V, GND, CAN_H, "
                  "CAN_L), the order the connector board's lever and pedal ports are built from. "
                  "Ways 2-4 are the same nets on both; way 1 of J2 is the SWITCHED 5 V for the "
                  "next board (Q1), so IN and OUT are not interchangeable: J1 faces the "
                  "connector board, silk says IN / OUT. Plugged reversed, Q1's body diode still "
                  "powers this board but the next one is no longer held dark. The plug is keyed to "
                  "its header (one way round). The motor ports use the same 4-way pair: a lever "
                  "plug in a motor header puts a 24 V coil on the 5 V way -- kept apart by the "
                  "connector board's silk and lead lengths, not by the housing. OPEN to the "
                  "user's review 2026-12-04 (a 3-way / 5-way split would key it)",
            "M19": "Q1 AO3401A (P, 5 V switch): on with Vgs -5 V (Q2 pulls its gate to GND), "
                   "Rds(on) 52 mohm max at -4.5 V (AOS Rev 3.1 p.2): 0.52 A drops 27 mV, 14 mW. "
                   "Off in reset: R9 100k holds the gate at its source. Q3 AO3401A (P, the "
                   "transceiver's 3V3): on with Vgs -3.3 V (PB4 low), 75 mohm max at -2.5 V: "
                   "60 mA drops 5 mV. Off in reset: R11 holds the gate at +3V3. Q2 2N7002 (N, "
                   "level shift): Vgs 3.3 V against Vgs(th) 2.5 V max, sinking 50 uA; R10 holds "
                   "it off in reset. No gate sees more than 5.5 V (ratings 12 / 20 V). No "
                   "series gate resistors: each gate is a DC level, switched once at start",
            "M23": "the bus pair is the USB pair (user, 2026-11-03: flash every lever over its "
                   "own bus wires). Clamps: D2 / D3 at 0.5 pF; they sit by the pair switch rather than "
                   "at J1 (M10). Path: J1 -> U5 (D -> 1D, S low) -> PB7 (D+) / PB6 (D-), two "
                   "vias a line or fewer. D+ pull-up: internal to the CH32V203's USBFS, which "
                   "WCH's ROM loader enables. No series resistors: the USBFS cell drives at "
                   "full speed's impedance without them (WCH EVT boards fit none). Clock: the "
                   "8 MHz crystal, 50 ppm, inside the 0.25 % FS needs. VBUS: none -- the board "
                   "is powered from the bus's own 5 V way and presents no VBUS to the host",
            "M43": "EXCEPTION, the user's (2026-11-03): no USB receptacle -- the board is "
                   "loaded over its own bus wires, eleven boards inside levers and pedals. "
                   "(a) J1's CAN_H / CAN_L ARE the USB pair: J1 -> U5 (default D = 1D) -> "
                   "PB6 / PB7, USBFS. motor_ctrl hands an arm's pair to the Pi's USB (R2). (b) "
                   "WCH's ROM loader, which serves USB on PA11 / PA12 or PB6 / PB7 with BOOT0 "
                   "high (CH32V203 EVT board manual, 'WCHISPTool'). (c) BOOT0 is set by the "
                   "bus, not by a hand: U6 reads the pair, high whenever it is not a biased CAN "
                   "bus. A blank or broken board therefore comes up in the ROM loader as soon "
                   "as it is powered on a pair the Pi holds as USB, and the boards before it "
                   "power it in order (Q1, ALL 'U'): first flash, updates (also over CAN "
                   "through the board's own loader) and recovery all from the Pi, with no "
                   "hand on the board. The real-receptacle line is the part excepted: the "
                   "lead is the lever bus's own four wires (user, as above). OPEN until a bench "
                   "board proves the ROM loader enumerates over the pair",
            "M2": "one polarised two-pad part, D4 (1N5819WS, the reverse clamp since 2026-12-10): "
                  "KiCad's D_SOD-323 pad 1 is the cathode and is on the 5 V way, pad 2 on ground "
                  "(elec/test_far_board_power.py reads it off the routed board). The fab's cathode "
                  "band read on our pad 1 in its order-page viewer 2026-12-15 "
                  "(elec/polarity_reads.json C191023). D2 / D3 are bidirectional, every capacitor "
                  "is ceramic",
            "M3": "In1 is an unbroken GND plane under the whole board and B.Cu carries a "
                  "second GND pour. The pass-through's return (up to 0.57 A) goes J2.2 -> "
                  "plane -> J1.2, 10 mm, directly under its own +5V track. No slot, no "
                  "split; the regulator and every IC ground drop into the plane on their "
                  "own vias",
            "M4": "U1 (AP2112K, DS39724): asks 1 uF ceramic at IN and at OUT. C1 1 uF at "
                  "IN behind R8; C2 1 uF at OUT plus C10 4.7 uF and seven 100 nF on the same "
                  "rail. Nothing on this board steps current. No rating is written on a "
                  "value here because the highest rail is 5 V and the fab's 0402 parts at "
                  "these values are 6.3 V or more; C3 and C16, the capacitors that can see a "
                  "hot-plug ring (about 10 V), are called out as 16 V parts",
            "M5": "+5V bus: C3 (16 V), R8, Q1 (VDS 30 V) and R9 only; +5V_OUT: Q1, C16 (16 V) "
                  "and J2. +5V_LDO: U1, absolute maximum 6.5 V, behind R8 (M16). +3V3: MCU "
                  "3.6 V max operating, sensor 3.3-5 V, transceiver 3.6 V, U5 4.6 V, U6 5.5 V. "
                  "CAN pins: the TCAN3413 stands +-58 V and the bus supply is 5 V, so no "
                  "fault on this bus exceeds it; U5's I/O 7 V (5.5 V operating); U6's input "
                  "sees 0.32 of CAN_H through 1M (2.5 V for bus B's 7.8 V transient, against "
                  "its 3.3 V); PB6 / PB7 see the pair only in USB mode (elec/voltage_check.py); "
                  "D2 / D3 clamp ESD. R4 carries 17 mA: 34 mW, and 75 mW with the bus held "
                  "dominant at 3 V, in an 0402 rated 100 mW (ERJ2RKF1200X; the house 0402 is "
                  "62 mW and was not used). R8 carries 80 mA: 14 mW",
            "M6": "full-speed USB (12 Mbit/s) on the bus pair, in USB mode only: the harness "
                  "eye is simulated (docs/lever-usb-flash.md), on the board the pair is under "
                  "15 mm. CAN at 500 kbit/s, SPI to the sensor at a few MHz "
                  "over about 20 mm (1 Mbit/s; the part takes 8), an 8 MHz crystal beside its pins",
            "M7": "U1: EN tied to IN, fixed 3.3 V part. U2 (SLLSFS8): STB through 10 k to "
                  "GND = normal mode; VIO on VCC's own switched rail. U4 (TLE5012B "
                  "rev 2.0 chapter 3): 100 nF at VDD, MOSI onto DATA through 2k2 (R19), "
                  "IFA / IFB / IFC open. U3: 8 MHz crystal on OSC_IN / OSC_OUT (M24), "
                  "100 nF on NRST, VDDA and each VDD pair with a capacitor, VBAT on +3V3, "
                  "BOOT1 to GND. U5 (SCDS277C): 100 nF at VCC, OE and S pulled to their "
                  "defaults. U6 (SLCS136V): open-drain output with its pull-up (R17), 100 nF at "
                  "VCC, both inputs inside 0..VCC",
            "M8": "BOOT0 (pin 44): R17 10k up, U6's open drain down -- low (the application) "
                  "whenever the pair is a biased CAN bus, high (WCH's ROM loader) when it is "
                  "held low by a USB host or floats (R14). BOOT1 / PB2: tied to GND. NRST: the "
                  "MCU's internal pull-up and C7. U1 EN: tied to IN. U2 STB: R3 to GND. U5 S: "
                  "R12 down (USB) until PB3; OE: R18 down (enabled) until PA15. Q1 off (R9 up, Q2 held off by R10), "
                  "Q3 off (R11 up) until firmware. U4 CSQ: the sensor's own pull-up, always enabled "
                  "(table 4-5), holds it high (deselected) until PA4 drives it",
            "M9": "SWD on bare 1 mm pads on the outer face, each with its name "
                  "beside it at 1.0 mm: DIO, CLK, GND, and RST beside the crystal. No 3V3 "
                  "pad: the rail is probed on C10 or C2, and the board reports itself "
                  "over CAN once it runs. The pads are the last resort (M43): firmware goes in "
                  "over the bus pair as USB",
            "M10": "CAN_H / CAN_L: D2 / D3 (LESD5L5.0CT1G, bidirectional, 0.5 pF so the pair "
                   "still carries full-speed USB) from each line to GND, beyond the terminator "
                   "switch, not at J1: the strip beside the connector tails holds the "
                   "connector-side parts. Accepted because the transceiver's bus pins are "
                   "themselves rated 16 kV HBM, U5's I/O 12 kV HBM, and no fault on this 5 V bus "
                   "reaches 24 V. Reverse polarity: one keyed plug. Over-current: the "
                   "bus is limited to 0.52 A by motor_ctrl's U6",
            "M15": "AP2112K is ceramic-stable from 1 uF. Effective output capacitance at "
                   "3.3 V of bias is about 0.6 uF (C2) + 2.5 uF (C10) + 0.7 uF (the seven "
                   "100 nF): over 3 uF. Headroom: 5 V less 0.3 V of harness less 0.18 V "
                   "in R8 is 4.5 V at the pin, against 3.3 V + 0.25 V of dropout. It "
                   "dissipates 1.2 V x 80 mA = 0.1 W at most",
            "M16": "a pedal board is reached through the leg's spring pins, a joint that "
                   "can be made with the bus live. R8, 2.2 ohm, is in series with the "
                   "regulator's input capacitor: a metre of 26 AWG (about 1 uH, 0.3 ohm) "
                   "into 1 uF has a damping ratio near 0.2 without it (a ring to about "
                   "7.6 V against 6.5 V absolute maximum) and about 0.9 with it. C3 on the "
                   "bus side rings freely and is a 16 V part with nothing else on its net",
            "M18": "the first board takes its 5 V from motor_ctrl's switch and each one after "
                   "from the board before it (Q1), so a board is never powered while its "
                   "neighbour drives its pins: an unpowered board's TCAN3413 bus pins leak 5 uA "
                   "at most (SLLSFS8 ILKG(IOFF)), U5's I/O leak 2 uA (Ioff), U6's input arrives "
                   "through 1M. On a powered board the transceiver itself is unpowered until "
                   "firmware (Q3), and PB8 / PB9 are inputs while it is. An SWD probe is the one "
                   "outside driver and is connected with the board powered",
            "M20": "SPI to the sensor: push-pull both ways, no pull-ups; CS idles high on "
                   "the part's own pull-up. "
                   "CAN: R4 120 ohm on U5's 2D port (6 ohm a side), in circuit only on the "
                   "board firmware names as the far end of its arm (S high, OE low); every "
                   "other board raises OE and leaves the pair alone. In USB mode U5 lets go of it, so an end board "
                   "can be flashed. USB: unterminated at full speed, as the standard has it; "
                   "the FS eye over the harness is simulated in docs/lever-usb-flash.md",
            "M21": "the sensor's ground pin drops into the In1 plane on its own via, its pad "
                   "and TEST reach that pin on F.Cu, C11 is 0.9 mm from its supply pin, and the only regulator is "
                   "linear -- chosen for that, in place of the buck that stood 15 mm "
                   "from the sensor",
            "M22": "no op-amp on this board",
            "M24": "Y1 TAXM8M4RFDCET2T, CL 12 pF. C5 = C6 = 15 pF: 7.5 pF in series plus "
                   "about 4.5 pF of pin and track = 12 pF. The same crystal and capacitors "
                   "as motor_ctrl and output_panel",
            "M25": "one exposed pad, the MCU's, on GND with a via to the plane (A8); it "
                   "dissipates about 35 mW. The sensor is an SO-8 with no pad, about 50 mW "
                   "(14 mA at 3.3 V)",
            "M26": "CAN_TX: MCU pin 46 (PB9, CAN1_TX remap 1) to U2 pin 1, D, the driver "
                   "input. CAN_RX: U2 pin 4, R, the receiver output, to MCU pin 45 (PB8, "
                   "CAN1_RX remap 1). SPI1: MCU pin 15 (PA5, SCK) to the sensor's 12 (SCLK), "
                   "16 (PA6, MISO) to its 7 (MISO, the sensor's output), 17 (PA7, MOSI) to its "
                   "4 (MOSI); PA4 (14) to its 5 (CS). USB: U5 1D+ to PB7 (USBFS_DP, 43), 1D- "
                   "to PB6 (USBFS_DM, 42); CAN_H is D+, CAN_L is D-",
            "M27": "BOOT0 (44): U6's output and R17, nothing else. BOOT1 (PB2, 20): GND only, "
                   "so firmware never drives PB2. SWDIO / SWCLK: a test pad each, nothing else. "
                   "NRST: C7 and a test pad. PA11 / PA12 (the USBD pins the ROM loader may also "
                   "open) are left unconnected, so it can enable them harmlessly",
            "M28": "CH32V203C8T6 is the LQFP48 column of table 3-1-1 (shared with QFN48X7), "
                   "not the LQFP32 or QFN32 ones beside it. TS3USB221ARSER is the RSE UQFN-10 "
                   "(table 4-1) and the A part (5.5 V tolerant I/O), not the TS3USB221. "
                   "LMV331IDBVR is the DBV SOT-23-5 column. TLE5012B E1000 is the PG-DSO-8, the only "
                   "package it comes in; E1000 is the derivate with the incremental "
                   "interface, which this board leaves open and reads over SSC. AP2112K-3.3TRG1 is the SOT-25 "
                   "part and TCAN3413DR the SOIC-8. Each read against the footprint the "
                   "board places (quality.pinouts)",
            "M31": "D4, the one polarised two-pad part, carries the KiCad footprint's own "
                   "cathode mark in silk (D_SOD-323). Each IC's pin-1 mark is the KiCad "
                   "footprint's own silk, outside the body; J1, J2 and the four SWD pads are "
                   "named in silk at 1.0 mm; the pinout "
                   "legend and the board name are on the back",
            "M41": "no switch or button on the board",
            "M32": "J1 and J2 are DORABO DB2ERC-2.54-4P headers with DB2EK screw plugs, the pair "
                   "the connector board's motor ports use (drawing read there, 2026-11-30). Contacts "
                   "rated 5 A; the most this bus can deliver is 0.57 A. Wires 26-20 AWG under "
                   "M1.6 slotted screws. NOT DONE, and cannot be before parts exist: a 1:1 print "
                   "offered to the real pair",
            "M33": "5 V in: MCU about 15 mA, sensor 12 mA, transceiver 17 mA dominant "
                   "plus about 35 mA into the bus while it transmits, switch and comparator "
                   "under 0.1 mA: 30 mA idle, 80 mA peak, through a 600 mA regulator. Bus B: "
                   "eleven boards idle at 30 mA and one transmitting is about 0.38 A against "
                   "motor_ctrl U6's 0.475 A minimum limit",
            "M34": "CAN_TX / CAN_RX, SPI and SWD are all 3.3 V at both ends. The sensor "
                   "runs from 3.3 V, so its outputs cannot exceed the MCU's rail",
            "M36": "the downstream 5 V (J2.1) is the bus itself through Q1: limited "
                   "upstream to 0.52 A by motor_ctrl's U6, carried on 0.4 mm copper, 5 A "
                   "contacts and a 4 A FET. This board adds no source",
            "M38": "the board lies bare-back on the lever housing and is held by printed "
                   "clips (mounting); no part stands within 1.0 mm "
                   "of an edge a clip covers (keep_clear). J1 and J2 take plug force on their "
                   "four through-hole joints each, with the header bodies backed by the board "
                   "and the board by the housing face. Every part is on the outer face "
                   "(single_sided); the terminals' tails come through into pockets in the housing "
                   "(tails 1.9 nominal, 2.2 at most behind the board: DORABO draws the pins 3.50 +-0.30 below the body). "
                   "The M4 adjustment rod runs behind the rows; the owner's rule (2026-12-08) is that no solder may "
                   "touch it. branner measured the flat board's longest tail 0.41 clear at worst on the 68 mm trial; "
                   "to be measured again at this length (M11)",
            "M39": "MCU: unused GPIO are left open and set by firmware to pulled inputs; "
                   "PB8 is grounded with BOOT0. U4: IFA, IFB and IFC are outputs, "
                   "left open. U2: no unused pin. U1 pin 4: NC",
            "M40": "the generator carries the record beside each value: the crystal and "
                   "its capacitors (M24), R8 (M16), the BOOT0 detector's divider and why "
                   "it is 1M / 470k (U6), the pair switch's default (USB), the 0.50 / 0.25 "
                   "via, the row of SWD pads, the capacitor at each supply pin, and the "
                   "MCU's turn (so its bus pins face the bus parts)",
        },
    },
    "zone_clearance": 0.5,      # inherited KiCad default, unreviewed
}


if __name__ == "__main__":
    lever_sensor(tag="lever")
    ERC()
    generate_netlist(file_=os.path.join(OUT_DIR, "lever_sensor.net"))
    netcheck.grounds_meet(os.path.join(OUT_DIR, "lever_sensor.net"))
    if not NO_TP:                       # a sizing run: SWDIO / SWCLK end on the MCU alone without their pads
        netcheck.no_orphan_pins(os.path.join(OUT_DIR, "lever_sensor.net"))
    import volts_decl                   # A16: generated, see volts_decl.py
    volts_decl.into(BOARD_NOTES, "lever_sensor")
    # PA15 joined the pair switch's OE on 2026-12-03: rated as its neighbour PB3 is (the same
    # table row) until elec/voltage_check.py is re-seeded for the connector board's lever arm
    _pv = BOARD_NOTES["quality"]["pin_volts"]
    _pv.setdefault("U3.38", _pv["U3.39"])
    # U2 became a TCAN3413 on 2026-12-04: its own ratings, not the SN65HVD230 seed's
    _t = "TI TCAN3413 data sheet SLLSFS8A s5.1: VCC, VIO, TXD, STB, RXD -0.3..6 V; CANH, CANL -58..58 V"
    for _k in "123458":
        _pv["U2." + _k] = {"max": 6.0, "src": _t}
    for _k in "67":
        _pv["U2." + _k] = dict(_pv.get("U2." + _k, {}), max=58.0, src=_t)
    for _k in ("1", "2"):               # R18 is R12's twin: the same 100k 0402 on the same rail
        if "R12." + _k in _pv:
            _pv.setdefault("R18." + _k, _pv["R12." + _k])
    import part_alternates
    part_alternates.stamp(BOARD_NOTES)    # cadkit M42: alternates + waivers, one table
    with open(os.path.join(OUT_DIR, "lever_sensor.board.json"), "w") as f:
        json.dump(BOARD_NOTES, f, indent=2)
    print("board %.1f x %.1f mm, chip on the axle at (%.2f, %.2f)" % (BOARD_W, BOARD_L, *CHIP_XY))
