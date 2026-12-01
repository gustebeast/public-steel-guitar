"""The one place the instrument's XH pin order is written down.

⚠ THIS CONSTANT WAS WRITTEN OUT THREE TIMES AND NOTHING COMPARED THE COPIES. can_tee.py
and motor_ctrl.py each defined their own `XH_PINOUT`, the second with the comment "same
order as every other board" -- which was a claim, not a check -- and lever_sensor.py did
not use either, it spelled the order inline in its J1 pin list. All three agreed on
2026-09-19 when this was found. Nothing would have said so if they had not.

⚠ AND THIS IS THE CONSTANT LEAST ABLE TO SURVIVE DISAGREEMENT. Every XH cable in the
instrument is interchangeable by construction -- that is the point of one pinout and one
crimp -- so the pin order is not a per-board detail, it is a property of the HARNESS,
and a board that gets it wrong does not fail on that board. It puts 24 V into CAN_H of
whatever it is plugged into. No DRC, netlist check or router can see it: each board is
internally consistent with its own copy, which is exactly why every copy has to go.

THE ORDER, FOR EVERY JST LEAD IN THE INSTRUMENT: POWER ON THE OUTSIDE, GROUND NEXT TO
IT, DATA IN THE MIDDLE.

    2-way   power, GND
    4-way   power, GND, data, data
    6-way   power, GND, data, data, GND, power
    8-way   power, GND, data, data, data, data, GND, power

A housing wider than four is the 4-way and its mirror, so it reads the same from either
end. XH carries 24 V and PH carries 5 V, and the two families do not mate.

⚠ TWO FAULTS DECIDE IT, AND AN ORDER THAT ANSWERS ONLY ONE IS WRONG.
  1. A WHISKER BETWEEN TWO CRIMPS. Neighbouring ways short far more easily than distant
     ones, so no data way sits beside a power way: its neighbours are ground or data.
     Power's one neighbour is ground, and that short is the supply's own to clear. (A
     strand from the 24 V way to a clock way beside it would be the rail on a Pi GPIO
     through 68 ohm.)
  2. A LEAD PUSHED INTO THE WRONG SOCKET OF ITS FAMILY. There are a dozen 4-way XH leads
     in the instrument and they all seat in each other's sockets. Because EVERY lead has
     the same order, a wrong one still puts power on power and ground on ground. This is
     why the order may not be changed for one lead alone, however good the reason looks
     on that lead: one connector with ground and power swapped turns "the lights lead in
     a tee" from nothing into the trunk shorted through a board's ground.

The trunk is +24 V, GND, CAN_H, CAN_L. An 8-way trunk connector carries the bus in on
ways 1-4 and out on ways 5-8 MIRRORED (CAN_L, CAN_H, GND, +24 V), so a node sits INLINE
on the bus and the chain daisy-chains through it -- how the tees and the sensor boards
are wired -- and the two CAN_L ways meet in the middle, not CAN_L and the rail.
"""
from __future__ import annotations

XH_PINOUT = ("V24", "GND", "CAN_H", "CAN_L")
# ⚠ BUS B IS THE SAME ORDER AT A DIFFERENT VOLTAGE, AND IT NEEDS ITS OWN NAME (2026-09-22).
# The lever/pedal bus runs at 5 V on JST PH -- a different FAMILY from the 24 V XH motor
# tees precisely so no harness can cross them -- but way 1 is +5 V, not +24 V. Calling it
# XH_PINOUT would have put the string "V24" on a 5 V contact in every board that bound to
# it, which is the same class of silent disagreement this module exists to stop.
# lever_sensor.py had already spelled this tuple inline rather than import a wrong name.
# The ORDER is deliberately the same shape (rail, return, H, L), so one crimp habit
# covers the instrument; it is only the rail's NAME that differs.
PH_PINOUT = ("V5", "GND", "CAN_H", "CAN_L")


# THE UI RIBBON, way by way -- ONE list for both ends (2026-10-02). The Pi cap's J5 and the
# UI board's J2 are the same 1.27 mm 2x7 header joined by a straight 14-way IDC cable, so
# way n at one end IS way n at the other. Until today each board carried its own order:
# the cap had the clock beside the ground on ways 1-2, the UI board had the switches on
# 1-5, and the UI board's connector was a 2.54 mm IDC that takes a different ribbon
# altogether. Neither board's DRC could see the other.
# ⚠ THE ORDER IS THE UI BOARD'S, AND THE ROUTER CHOSE IT. The cap's order was tried first
# (clock on ways 1-2) and the UI board would not route: its header's pin 1 is at the end
# AWAY from the display, so every display net had to cross every switch net on two layers
# -- CS_N and RES_N left open on three runs out of three. This order puts the display's
# six lines at the display's end. The clock still runs between two quiet conductors:
# GND on 8, +3V3 (an AC ground) on 10. The cap has a 40-pin header to fan into and can
# take either order; the UI board cannot.
UI_RIBBON = ("SW_A", "SW_B", "SW_C", "SW_D", "SW_PUSH", "ENC_A", "ENC_B",
             "GND", "SCLK", "+3V3", "SDIN", "DC", "CS_N", "RES_N",
             # THE POWER BUTTON'S TWO THROWS, appended so ways 1-14 stay where both
             # boards routed them. They are NOT the Pi's: the cap passes them through to
             # the brain board, which is where the supply comes in and the only place it
             # can be cut. Each is shorted to GND (way 8) in one of the button's two
             # states and open in the other -- UP with the button out, DN with it latched
             # in -- and whatever pulls them up has to stay at or under the switch's
             # 12 V 0.3 A (elec/ui_board.py, SW2).
             "PWR_SW_UP", "PWR_SW_DN")


# THE THREE CABLES BETWEEN THE KEYHEAD BOARDS AND THE OUTPUT PANEL, way by way (2026-10-04).
# Each is a straight lead, so way n at one end is way n at the other, and each end's
# generator asserts its connector against the tuple here rather than typing its own.
# Rails are named by voltage; a board maps them onto its own net names.
#   PWR_LINK     output_panel J10 <-> motor_ctrl J3   6-way: the 24 V trunk on two contacts
#                each way, and the power button's two throws going back to the panel
#   LIGHTS_LINK  motor_ctrl J7 <-> pi_cap J4          4-way: fused 24 V for the lights out,
#                the two throws in
#   PI_5V_LINK   motor_ctrl J5 <-> pi_cap J2          6-way PH: the Pi's 5 V on two contacts
#   BRAIN_POWER  brain_board J10, J12 <-> brain      two 4-way XH in parallel: 5-20 V, <= 10 A
#   BRAIN_SIGNAL brain_board J11 <-> brain board     6-way PH: enable / mode out, button / PG in
#
# Each is the standard at the top of this file: power, GND, data, data, and a 6-way adds
# GND, power on the far end.
# "NC" is a way with no conductor: the contact is in the header, nothing is crimped to it.
NC = "NC"
PWR_LINK = ("V24", "GND", "PWR_SW_UP", "PWR_SW_DN", "GND", "V24")
LIGHTS_LINK = ("V24", "GND", "PWR_SW_UP", "PWR_SW_DN")
PI_5V_LINK = ("V5", "GND", NC, NC, "GND", "V5")
# the two lighting drops (pi_cap J3 -> the fret boards, pi_cap J6 -> the foot strip)
LED_DROP = ("V24", "GND", "SCK", "SDT")
# a two-way power lead (output_panel J9 -> the optical board's J2)
POWER_PAIR = ("V24", "GND")

# THE CONNECTOR BOARD'S MOTOR TERMINALS SINCE THE DRIVERS MOVED ONTO IT (connector board R1,
# 2026-11-30): a 4-way plug carries one motor's two coils, a pair per coil, and no rail. Which
# end of a coil is "1" only sets the direction of rotation, which the driver's firmware owns.
MOTOR_PHASES = ("A1", "A2", "B1", "B2")
# ...and the SERVO42D debug port on the same board: 24 V and bus A for a closed-loop SERVO42D
# (the owner's stand-in motor). FIVE ways, so a motor's 4-way plug cannot enter it and its own
# plug cannot enter a motor header; the second ground keeps 24 V a way apart from the CAN pair.
SERVO_DEBUG = ("V24", "GND", "GND", "CAN_H", "CAN_L")
# The brain board's feed (direct-drive instrument, 2026-11-13): TWO leads, brain_board -> brain.
# BRAIN_POWER  J10 + J12, TWO 6-way XH leads in parallel, 22 AWG: the chargers' OR-ed 5-20 V.
#   Sized from the worst case, not the budget. PD caps CURRENT -- 3 A below 20 V, 5 A only at
#   20 V on a 5 A cable -- so one port is <= 5 A, but two ports at the same voltage share
#   through the ideal diodes: 6.5 A from two 65 W chargers, up to 10 A from two 5 A
#   contracts. At <= 2.5 A a way (XH's 3 A, derated for paralleling) 10 A is 4 VIN + 4 GND
#   ways: TWO VIN AND TWO GND ON EACH LEAD, the rails at the ends beside their grounds.
#   ⚠ THE FIRST CUT HAD ONE VIN WAY A LEAD (5 A a way at the worst case, over XH's 3 A):
#   caught 2026-11-13 writing the brain board's power_paths. Way 3 is a PRESENCE LOOP --
#   strapped to GND at the brain end, pulled up and read at the brain board -- so a missing
#   lead is SENSED, not left to an install note (lead, 2026-11-13); way 4 is empty. Six ways,
#   not five: JST makes no 5-way side-entry XH-SM4 (KiCad has 3, 4 and 6). ⚠ THE WIRE IS 22 AWG XH, NOT A NEW GAUGE:
#   the two-gauge rule (user, 2026-11-01) -- 22 AWG XH for the high rail, 26 AWG PH for 5 V,
#   no third gauge, no new crimp die. A first cut here used a VH 2-way on 18 AWG and broke
#   it (caught by the lead). The boost that makes the 24 V is on the brain board.
# BRAIN_SIGNAL J11, 6-way PH on 26 AWG (logic only -- the two-gauge rule's small wire; lead,
#   2026-11-13: it was XH, which cost the brain board 6.5 mm of top edge), NO POWER WAY: BRAIN_EN and LOW_PWR from the brain board's MCU
#   (it reads the contracts and picks the mode before anything big starts), PWR_BTN and
#   BRAIN_PG back from the brain board, open drain, pulled up at the brain board. Ground at
#   both ends, so a reversed lead puts ground on ground.
BRAIN_POWER = ("VIN", "GND", "LEAD_SENSE", NC, "GND", "VIN")
BRAIN_SIGNAL = ("GND", "BRAIN_EN", "LOW_PWR", "PWR_BTN", "BRAIN_PG", "GND")
# The brain board's two halves (2026-11-13, the split): output_power J20 -> output_signal J20,
# a 2 x 12 1.27 mm board-to-board pair, NO cable. Way n is the connector's pin n: odd ways one
# row, even the other, so way n faces n+-1 across and n+-2 along. What crosses, and why it is
# only this: the power half has both PD sinks, the ideal diodes, the INA226, the data switch
# and the 5 V buck; the signal half has the MCU that talks to all of them and every 5 V load.
#   V5_PRE x5   the buck's 5 V BEFORE the bead (FB1 is on the signal half, where the rails it
#               separates are). Worst case 2.64 A: U15's 1.80 A limit (the optical board) +
#               U21's 0.58 A (the MCU + PHY, optical's M25 figure) + 0.26 A analog. 0.53 A a
#               way on five, under half a 1.27 mm contact's typical 1 A.
#   GND x6      the same 2.64 A back, 0.44 A a way; and one beside each power way.
#   +3V3D x1    the signal half's logic rail OUT to the power half's pull-ups, U17 and U16:
#               ~5 mA.
#   12 signals  the two PD sinks' I2C (HUSB238, no interrupt; each its own bus, fixed 0x08), the INA226's
#               I2C2 + ALERT, DATA_SEL (U17), and the two brain-lead presence loops.
OUTPUT_LINK = ("V5", "V5", "V5", "V5", "V5", "GND", "GND", "GND", "V3D", "GND", "GND",
               "PDA_SCL", "PDA_SDA", "PDB_SCL", "PDB_SDA",
               "I2C2_SCL", "I2C2_SDA", "INA_ALERT_N", "DATA_SEL", "PWR_LEAD1_N", "PWR_LEAD2_N",
               "GND")


def check_ways_2row(ways, power, ground=("GND",), where=""):
    """check_ways for a two-row header numbered odd / even (way n's neighbours: n+-1 across,
    n+-2 along). The same standard: a rail only beside ground or that rail."""
    ways = tuple(ways)
    for i, w in enumerate(ways):
        if w not in power:
            continue
        across = i + 1 if i % 2 == 0 else i - 1
        for j in (across, i - 2, i + 2):
            if 0 <= j < len(ways) and ways[j] not in ground and ways[j] != w:
                raise AssertionError(
                    "%s: way %d (%s) carries a rail and way %d (%s) beside it is neither "
                    "ground nor that rail -- elec/harness.py, the standard"
                    % (where, i + 1, w, j + 1, ways[j]))


check_ways_2row(OUTPUT_LINK, ("V5", "V3D"), where="OUTPUT_LINK")


def check_ways(ways, power, ground=("GND",), where=""):
    """Raise unless `ways` (a connector's names, way 1 first) keeps the standard: every
    way named in `power` at an END or beside a ground, and no other way beside power.
    Generators call it on every JST they build, so an order typed by hand cannot ship."""
    ways = tuple(ways)
    for i, w in enumerate(ways):
        if w not in power:
            continue
        for j in (i - 1, i + 1):
            if 0 <= j < len(ways) and ways[j] not in ground and ways[j] not in power:
                raise AssertionError(
                    "%s: way %d (%s) carries a rail and way %d (%s) beside it is neither "
                    "ground nor that rail -- elec/harness.py, the standard"
                    % (where or "connector", i + 1, w, j + 1, ways[j]))
    return ways


def xh_trunk_pins():
    """Pin names for an 8-way trunk: bus in on 1-4, bus out on 5-8 mirrored."""
    return (tuple(x + "_IN" for x in XH_PINOUT)
            + tuple(x + "_OUT" for x in reversed(XH_PINOUT)))


def ph_trunk_pins():
    """Pin names for bus B through a lever/pedal sensor board, way by way: the bus IN on
    J1's ways 1-4 and OUT on J2's, listed after them as 5-8. NOT MIRRORED, unlike the XH
    trunk: since 2026-10-19 the two halves are two 4-way PH connectors (user: so one lever
    can be pulled or moved by its own two cables), each in PH_PINOUT order, and every hop
    between boards is a STRAIGHT PHR-4 jumper, way n to way n -- any cable fits any hop."""
    return (tuple(x + "_IN" for x in PH_PINOUT)
            + tuple(x + "_OUT" for x in PH_PINOUT))


# THE CONNECTOR RIBBON (user, 2026-11-13: the brain board becomes the brain, and the field
# connectors -- ten motors, both bus-B arms, both LED drops -- move to a passive CONNECTOR BOARD
# in the +Y -X corner on ONE premade 2 x 15 1.27 mm IDC ribbon). Way n = header pin n = ribbon
# wire n; the header numbers odd / even (n+-1 across, n+-2 along). Power on PARALLEL wires
# (user: "use multiple ribbon pins for power and ground"; nothing on it is audio): +24 V (the
# motors) on 4, the lighting's fused +24 V on 2, ground on 12. Each rail sits beside ground or
# itself along the cable AND on the header, and the two clock pairs ride between grounds.
# ⚠ ROTATION-SAFE, WHICH IS WHY IT READS AS A PALINDROME (lead 2026-11-17). No 1.27 mm
# SHROUDED header is stocked, so the IDC plug fits either way round; turned 180 deg, way n
# lands on way 31 - n. Every rail therefore faces itself: +24 V (ways 14-17, the centre) on
# +24 V, the lights' +24 V (9, 11, 20, 22) on itself, ground on ground; the two arms' 5 V
# (8, 23) swap, both 5 V from identical switches. Signals only ever meet signals: the arms'
# CAN pairs swap (CAN on CAN), the two SPI clocks swap, and bus A's pair meets the two SPI
# data lines, which carry 68R series resistors at the brain (R40-R43) -- so a reversed plug
# is survivable without a series R in the terminated CAN buses. The lights take FOUR ways
# (docs/lighting-bus.md: 1.70 A at full white; contacts derated to 0.8 A, so two ways'
# 1.6 A was short) behind F3's 3 A, at or under 4 x 1 A. Found by a search over the
# symmetric layouts that pass both check_ways rules (CAN pairs on adjacent wires and across
# the header, each clock beside ground).
CONN_RIBBON = ("PED_H", "PED_L", "CANA_H", "CANA_L", "SCK", "GND", "GND", "V5_PED",
               "V24L", "GND", "V24L", "GND", "GND", "V24", "V24", "V24", "V24", "GND", "GND",
               "V24L", "GND", "V24L", "V5_LEV", "GND", "GND",
               "SCK_FOOT", "SDT_FOOT", "SDT", "LEV_H", "LEV_L")
_RIB_SWAP = {"V5_PED": "V5_LEV", "V5_LEV": "V5_PED"}
for _n, _w in enumerate(CONN_RIBBON):            # the rotation: a rail meets its own rail
    _r = CONN_RIBBON[len(CONN_RIBBON) - 1 - _n]
    if _w in ("V24", "V24L", "GND") or _r in ("V24", "V24L", "GND"):
        assert _r == _w, "CONN_RIBBON way %d (%s) meets %s when the plug is turned" % (_n + 1, _w, _r)
    elif _w in _RIB_SWAP:
        assert _r == _RIB_SWAP[_w], (_n + 1, _w, _r)
    else:
        assert _r not in ("V24", "V24L", "GND", "V5_PED", "V5_LEV"), (_n + 1, _w, _r)


def ribbon_ways(name):
    """Header pin numbers carrying `name` on CONN_RIBBON (way n = pin n)."""
    return [i + 1 for i, w in enumerate(CONN_RIBBON) if w == name]


assert len(CONN_RIBBON) == 30
check_ways(CONN_RIBBON, ("V24", "V24L", "V5_PED", "V5_LEV"), where="CONN_RIBBON (cable)")
check_ways_2row(CONN_RIBBON, ("V24", "V24L", "V5_PED", "V5_LEV"), where="CONN_RIBBON (header)")


# THE OPTICAL RIBBON, way by way -- ONE list for both ends (manual review M1, 2026-11-30). Brain
# board J4 <-> the optical board's J4: the same 2 x 10 1.27 mm header joined by a straight 20-way
# IDC ribbon, so way n = header pin n = ribbon wire n at both ends. Until today the order was
# typed twice -- elec/brain_board.py's J4 pin table and src/deck_v2_region.py's OPT_J4_PINOUT --
# and the check that compared them parsed brain_board.py as TEXT; a comment and two renamed nets
# (commit c455ba658) broke the parse and the check asserted on a correct board. Both files now
# read this tuple. The names are the signals at the optical board's end; the brain maps V5 to
# +5V_OPT (U15's switched, limited 5 V) and puts R332 / R333 33R in SAI_SCK / SAI_FS at the MCU
# (its ways 4 / 6 are the nets SAI_SCK_J / SAI_FS_J).
# The order was chosen in brain_board.py (2026-11-13) and is only MOVED here: 5 V on two wires,
# seven grounds so every 12.288 MHz line has a ground beside it on the cable and the bit clock has
# one on each side. NOT rotation-safe and the header is not keyed: brain_board.py's J4 note says
# what a turned plug does and what is relied on instead.
OPT_RIBBON = ("V5", "V5", "GND", "SAI_SCK", "GND", "SAI_FS", "GND", "SAI_SD1", "SAI_SD2", "GND",
              "SAI_SD3", "SAI_SD4", "GND", "SAI_SD5", "GND", "OPT_EMIT", "GND",
              "I2C2_SDA", "I2C2_SCL", "GND")
assert len(OPT_RIBBON) == 20
check_ways(OPT_RIBBON, ("V5",), where="OPT_RIBBON (cable)")
