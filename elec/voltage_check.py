"""Voltage on every pin against its rating -- five boards, from their netlists.

    python3.12 elec/voltage_check.py                 # all five, writes the report
    python3.12 elec/voltage_check.py motor_ctrl      # one board, findings to stdout only
    python3.12 elec/voltage_check.py --declare       # ALSO write elec/volts/<board>.json; prints each
                                                   # declared max that changes and refuses a fall
                                                   # unless --allow-lower U13.23,... names the pin
    python3.12 elec/voltage_check.py --elec <dir>    # another worktree's elec/

Written by the pre-order review of 2026-10-06 (as research/review/voltage_check.py) and
brought into the repo the same day, because cadkit's A16 asks every board for exactly what
this computes: `--declare` writes each board's quality.net_volts and quality.pin_volts to
elec/volts/<board>.json, and the generators load that file into BOARD_NOTES. So the
declarations are never typed: a net's level changes in SEEDS here, a rating in
voltage_ratings.json, and the file is written again. It reads each board's netlist and
fab.py's part tables, so the order after any change is: generator, this, generator.

WHAT IT IS FOR. cadkit/PCB_QUALITY.md has M4 (capacitor ratings) and M5 (absolute ratings)
as MANUAL items: a reader signs that every part survives its rail. Nothing computes it. This
does: it gives every net a worst-case voltage, looks up every pin's rating by the LCSC code the
part is ordered under, and lists what is over, what is under-derated, and what could not be
checked. It reads the netlist and fab.py's part tables and nothing else of the board, so it
runs on any board the generators emit.

THREE VOLTAGES PER NET, because "worst case" is three different questions:
    v    steady worst case      supply tolerance, regulator tolerance. Derating is judged on this.
    vt   worst case transient   what the rail's clamp lets through, a live-plug ring, load-release
                                overshoot. Absolute maxima are judged on this.
    vf   credible single fault  a neighbouring conductor shorted on, a regulator failed short,
                                phantom power on the jack. Reported separately: FAULT, not FAIL.
plus `lo`, the most negative the net goes (only where something can pull it below ground).

HOW A NET GETS ITS NUMBERS. Rails are SEEDED in `SEEDS` below from their sources, each with a
written reason. Everything else is PROPAGATED from the netlist:
  * through a resistor, ferrite, fuse or inductor a net inherits the upstream level (an upper
    bound: a pull-up to 5 V makes the net a 5 V net);
  * a net held by resistors to ground and to ONE other net is a divider and gets the divided
    value, from the resistor values in the netlist;
  * an IC output pin can reach its own supply, so the net is at least that;
  * relay contacts, analog switches and pot terminals pass a level through.
A net nothing explains is reported UNRESOLVED rather than guessed.

WHAT IS JUDGED.
  FAIL      steady worst case exceeds an absolute maximum or a rated voltage/power/current.
  SUSPECT   the transient level exceeds it; or steady exceeds the RECOMMENDED limit; or a
            capacitor is under-derated (class-II ceramic above 60 % of rating on a rail of
            12 V or more, anything above 80 %); or a resistor/fuse/contact is above 80 % of
            rating; or a clamp's stand-off is below the rail it sits on.
  FAULT     only the single-fault level exceeds the rating.
  UNVERIFIED no rating could be read for the pin (see the ratings file for why).

Ratings live beside this file in voltage_ratings.json, keyed by LCSC code, each with the
document and page it was read from. A board change that introduces a new code shows up as
UNVERIFIED until someone adds the entry.

PROMOTING IT. Each check returns (subject, verdict, text) like a cadkit quality rule; the
board-specific part is SEEDS / models, which is what BOARD_NOTES["quality"] would carry.

Exit status: the number of FAILs.
"""
from __future__ import annotations

import collections
import csv
import io
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "cadkit", "pcbflow"))
from nettie import is_net_tie  # noqa: E402  (vendored cadkit: the same answer quality A16 uses)
DEFAULT_ELEC = HERE
OUT = os.path.join(HERE, "out", "volts")              # the report and the per-pin tables
DECL = os.path.join(HERE, "volts")                    # what the generators load (tracked)
LEG = ()      # the leg_pogo boards: removed with the v1 leg (main 762d12a8)
BOARDS = ("can_tee", "pi_cap", "motor_ctrl", "output_panel", "optical", "lever_sensor") + LEG + ("brain", "brain_board",
                                                                                                "connector_board", "optical_board")
ORDER = ("output_panel", "motor_ctrl", "pi_cap", "optical", "can_tee", "lever_sensor") + LEG + ("brain", "brain_board",
                                                                                                "connector_board", "optical_board")   # sources before sinks
GNDS = ("GND", "PWR_GND", "AGND")    # AGND: the isolated audio domain's own 0 V (brain_board)
EPS = 1e-6

RAT = json.load(io.open(os.path.join(HERE, "voltage_ratings.json"), encoding="utf-8"))
PARTS = RAT["parts"]
BRICK = RAT["system"]["brick"]
RAIL_TVS = PARTS[RAT["system"]["rail_tvs"]]

# ── THE 24 V RAIL ─────────────────────────────────────────────────────────────────────────
# steady: the brief's 24 V + 10 %. The brick itself is +/-3 % (24.72 V); the extra is room for
#         stepper regeneration lifting the rail below anything that clamps it.
# transient: the rail clamp's voltage AT THE SURGE THIS RAIL IS TAKEN TO SEE
#         (voltage_ratings.json, system.surge). The clamp's catalogue VC is at its rated
#         pulse, 38.6 A for the SMCJ24A; linear between maximum breakdown and VC, so a
#         max-breakdown unit carrying 20 A stands at 34.4 V. `V24_VC` keeps the catalogue
#         point, and `tvs_amps_at()` says how many amps of surge reach a given rating.
#         ⚠ THE SURGE FIGURE IS A BOUND AND NOT THE BRICK'S RATING. The brick's rated
#         6.67 A is not what it can hand a clamp (it limits at about 150 %), and the
#         drivers return winding current that did not come out of the brick's budget at
#         that instant; and VC rises with temperature. So the clamp is the 1.5 kW part,
#         sized so that the answer does not depend on the argument: it reaches the
#         converters' 36 V operating limit at 26.7 A and their 38 V absolute at 34.9 A.
V24_STEADY = BRICK["vnom"] * 1.10
V24_SUSTAIN = RAIL_TVS["vbr_max"]
V24_VC = RAIL_TVS["vc"]
SURGE = RAT["system"]["surge"]
V24_CLAMP = V24_SUSTAIN + (V24_VC - V24_SUSTAIN) * min(1.0, SURGE["i"] / RAIL_TVS["ipp"])
V24_BRICK = BRICK["vnom"] * (1 + BRICK["tol"])
V24_LIVE_PLUG = 2 * V24_BRICK                 # an undamped LC ring toward twice the source


def tvs_amps_at(volts):
    """Surge current at which the rail TVS (max-breakdown unit) lets the rail reach `volts`."""
    t = RAIL_TVS
    return max(0.0, (volts - t["vbr_max"]) / (t["vc"] - t["vbr_max"]) * t["ipp"])


CAN_TVS = PARTS["C14486"]                     # NUP2105L across bus A at motor_ctrl


RAIL24 = dict(v=V24_STEADY, vt=V24_CLAMP,
              why="24 V +10 %% steady (brick is +/-3 %%: %.2f V; OVP trips at up to %.1f V); "
                  "transient = the %s clamp at %.0f A of surge, a bound on what this rail is "
                  "handed: %.1f V (breakdown %.1f-%.1f V; its catalogue VC is %.1f V at %.1f A)"
                  % (V24_BRICK, BRICK["vnom"] * BRICK["ovp_max_frac"], RAIL_TVS["mpn"], SURGE["i"],
                     V24_CLAMP, RAIL_TVS["vbr_min"], RAIL_TVS["vbr_max"], V24_VC, RAIL_TVS["ipp"]))
CAN_A = dict(v=5.0, vt=CAN_TVS["vbr_max"], vf=V24_STEADY,
             why="bus A: dominant level of a 5 V transceiver in a SERVO42D (assumed, not known); "
                 "transient = the NUP2105L's maximum breakdown either way (24 V stand-off, so the "
                 "+24 V conductor beside it in the same 4-wire trunk is a level it stands, not one "
                 "it clamps); FAULT = that conductor shorted on")

CAN_B = dict(v=5.0, vt=7.8, why="bus B: 5 V nodes; nothing above 5 V in its cable; transient = the "
                                 "ESD5B5.0 clamps' maximum breakdown (motor_ctrl D4 / D5, and each lever board's own)")

_D10 = PARTS["C169430"]
V24_INLET_CLAMP = _D10["vbr_max"] + (_D10["vc"] - _D10["vbr_max"]) * min(1.0, 4.3 / _D10["ipp"])
# net -> spec.  ("abs", {...}) | ("like", net, dv) | ("ratio", net, k) | ("buck", ic, top, bot)
#               | ("ldo", ic) | ("from", board, net)        -- last element is always the reason
SEEDS = {
    "can_tee": {
        "+24V": ("abs", RAIL24),
        "CAN_H": ("abs", CAN_A), "CAN_L": ("abs", CAN_A),
    },
    "motor_ctrl": {
        # ⚠ THE RAIL'S TRANSIENT COVERS WHAT THE BRICK AND THE MOTORS CAN DO. A LIVE PLUG IS
        # SEPARATE: its current is set by the lead and the capacitors. Worked in
        # motor_ctrl.py at F1 (lead 0.3-2 uH, 30-120 mohm, into C1 and through F1's
        # 0.24 ohm into U5's 9 uF): 34.1 V on the rail and 33.4 V at U5's VIN in the worst corner,
        # both under the 34.4 V declared here, so the rail's figure stands for it too.
        "+24V": ("abs", RAIL24),
        "SW": ("like", "+24V", 0.0, "buck switch node: VIN while the high side is on"),
        "SW5": ("like", "+24V_BUCK", 0.0, "buck switch node: VIN while the high side is on"),
        "+3V3": ("buck", "U1", "R1", "R2", "LMR16006: VFB max x (1 + top/bot), 1 % resistors; "
                                           "+5 % load-release overshoot as the transient"),
        "+5V_RAW": ("buck", "U5", "R10", "R11",
                    "LMR33630: VFB max x (1 + top/bot), 1 % resistors; +5 % overshoot; FAULT = "
                    "U5's high side fails short and D9 (SMBJ5.0A) clamps at its VC while F1 clears",
                    {"vf": PARTS["C83333"]["vc"]}),
        "CANA_H": ("abs", CAN_A), "CANA_L": ("abs", CAN_A),
        "CANB_H": ("abs", CAN_B), "CANB_L": ("abs", CAN_B),
        # R2: each bus B arm on its own pair, behind U9 / U10 (lever flashing)
        "PED_H": ("abs", CAN_B), "PED_L": ("abs", CAN_B),
        "LEV_H": ("abs", CAN_B), "LEV_L": ("abs", CAN_B),
        # ...and the flash lane. U9 / U10 join an arm to it only with S high, which is USB mode:
        # every node on that arm has released the pair (lever.h LC_RELEASE: transceiver supply
        # off, PB8 / PB9 floating) and U3 is on the open 1D side, so the lane carries USB
        # levels. 5 V only with a harness fault (the 5 V way onto a data way) during a flash.
        "FLASH_DP": ("abs", dict(v=3.6, vt=3.6, vf=5.0, why="the flash lane's D+, joined to an arm only in USB mode "
                                                          "(U9 / U10 S high); 5 V only with a harness fault")),
        "FLASH_DM": ("abs", dict(v=3.6, vt=3.6, vf=5.0, why="the flash lane's D-, joined to an arm only in USB mode "
                                                          "(U9 / U10 S high); 5 V only with a harness fault")),
        "PWR_SW_UP": ("from", "output_panel", "SW_SENSE", "the power button's throw, from output_panel"),
        "PWR_SW_DN": ("from", "output_panel", "SW_SENSE", "the power button's throw, from output_panel"),
        "VBUS_NC": ("abs", dict(v=5.25, vt=5.5, why="USB VBUS on the lead from the Pi; lands on a lone pad")),
        "CC1": ("abs", dict(v=5.25, vt=5.5, why="R2 USB-C CC, 5k1 Rd to GND here; a host's Rp pulls it toward its VBUS at most")),
        "CC2": ("abs", dict(v=5.25, vt=5.5, why="R2 USB-C CC, 5k1 Rd to GND here; a host's Rp pulls it toward its VBUS at most")),
    },
    "lever_sensor": {
        "+5V": ("from", "motor_ctrl", "+5V_BUSB", "bus B's 5 V from motor_ctrl J2 / J6, behind its switch"),
        "+3V3": ("ldo", "U1", "AP2112K-3.3: 3.3 V +1.5 %; +3 % transient"),
        "CAN_H": ("abs", CAN_B), "CAN_L": ("abs", CAN_B),
        "+5V_OUT": ("like", "+5V", 0.0, "the next board's 5 V: +5V through Q1"),
        "+3V3_CAN": ("like", "+3V3", 0.0, "the transceiver's 3V3: +3V3 through Q3"),
        # U5 joins the pair to PB6 / PB7 only with S low, which is USB mode: the pair is then a
        # USB pair (3.6 V at most) and the transceiver is unpowered. In CAN mode 1D is open.
        # A wire shorted to the 5 V way while it is USB is the fault case (PB6 / PB7 are FT).
        "USB_DP": ("abs", dict(v=3.6, vt=3.6, vf=5.0, why="USBFS D+ through U5 (VOH 3.6 V max, USB 2.0 7.1.1), joined only in USB "
                                                        "mode; 5 V only with a harness fault")),
        "USB_DM": ("abs", dict(v=3.6, vt=3.6, vf=5.0, why="USBFS D- through U5, joined only in USB "
                                                        "mode; 5 V only with a harness fault")),
    },
    **{leg: {
        "+5V": ("from", "motor_ctrl", "+5V_BUSB", "bus B's 5 V from motor_ctrl J2 / J6, behind its switch"),
        "CAN_H": ("abs", CAN_B), "CAN_L": ("abs", CAN_B),
    } for leg in LEG},
    "pi_cap": {
        "+24V_LED": ("from", "motor_ctrl", "+24V_LED", "lighting bus from motor_ctrl J7, after F3"),
        "+5V_PI": ("from", "motor_ctrl", "+5V", "the Pi's 5 V from motor_ctrl J5"),
        "+3V3_PI": ("abs", dict(v=3.3 * 1.05, vt=3.3 * 1.08,
                                why="Raspberry Pi 3V3 rail, taken as 3.3 V +5 % (assumed; the Pi's "
                                    "PMIC tolerance was not looked up)")),
        "PWR_SW_UP": ("from", "output_panel", "SW_SENSE", "the power button's throw, from output_panel"),
        "PWR_SW_DN": ("from", "output_panel", "SW_SENSE", "the power button's throw, from output_panel"),
    },
    "output_panel": {
        "+24V": ("abs", RAIL24),
        "+24V_JACK": ("like", "+24V_IN", 0.0, "the jack side of R61, 5 mohm from it"),
        "+24V_IN": ("abs", dict(v=V24_STEADY, vt=max(V24_CLAMP, V24_INLET_CLAMP),
                                why="inlet, ahead of the switch: steady as the rail; transient = a "
                                    "live plug ringing toward 2 x %.2f V into C55's 100 nF with "
                                    "Q2 off, held by D10 (lead Z about 4.5 ohm, 4.3 A)" % V24_BRICK)),
        "ROLE_VDET": ("abs", dict(v=1.0, vt=1.0, why="behind R41: TI's 900k keeps the pin under its 4 V "
                                                    "at 28 V on VBUS, so under 1 V at 5.5 V")),
        "SW": ("like", "+24V", 0.0, "buck switch node: VIN while the high side is on"),
        "V5_PRE": ("buck", "U5", "R11", "R12", "LMR33630: VFB max x (1 + top/bot), 1 % resistors; "
                                               "+5 % overshoot"),
        "+3V3": ("ldo", "U6", "AP2112K-3.3: 3.3 V +1.5 %; +3 % transient"),
        "VMID": ("ratio", "+5V", 0.5, "R17/R18 mid-rail"),
        "SW_SENSE": ("abs", dict(v=PARTS["C248313"]["vz_max"], vt=PARTS["C248313"]["vz_max"] + 0.2,
                                 why="clamped by D8 (BZT52C10T, VZ max 10.6 V) behind R33+R34 = 9.4 k; "
                                     "+0.2 V for its 20 ohm at the transient current")),
        "RELAY_COIL": ("like", "+5V", 1.25, "coil turn-off: +5V plus D4's forward drop (1.25 V max)"),
        "AUDIO_PROC": ("abs", dict(lo=-3.0, v=3.0, vt=3.0, why="PCM5102A line out, 2.1 Vrms ground-centred")),
        "DAC_OUT_R": ("abs", dict(lo=-3.0, v=3.0, vt=3.0, why="PCM5102A line out, 2.1 Vrms ground-centred")),
        "DAC_FILT": ("abs", dict(lo=-3.0, v=3.0, vt=3.0, why="PCM5102A line out behind 470R")),
        "DAC_R_FILT": ("abs", dict(lo=-3.0, v=3.0, vt=3.0, why="PCM5102A line out behind 470R")),
        "DAC_ATT": ("abs", dict(lo=-1.5, v=1.5, vt=1.5, why="DAC out / 2 (R14, R15)")),
        "RING_ATT": ("abs", dict(lo=-1.5, v=1.5, vt=1.5, why="DAC out / 2 (R24, R25)")),
        "DIRECT_AC": ("abs", dict(lo=-2.6, v=2.6, vt=2.6, why="pickup buffer, AC-coupled to 0 V: +/- half the 5 V rail")),
        "AUDIO_SEL": ("abs", dict(lo=-2.6, v=2.6, vt=2.6, why="relay common: either source, 0 V referenced")),
        "RING_SEL": ("abs", dict(lo=-2.6, v=2.6, vt=2.6, why="relay common: either source, 0 V referenced")),
        "OUT_BUF_IN": ("like", "+5V", 0.0, "AC-coupled onto VMID: VMID +/- 2.6 V, bounded by the 5 V rail"),
        "RING_BUF_IN": ("like", "+5V", 0.0, "AC-coupled onto VMID: VMID +/- 2.6 V, bounded by the 5 V rail"),
        "PICKUP_IN": ("like", "+5V", 0.0, "AC-coupled onto VMID; a magnetic pickup is volts at most"),
        "PICKUP_HOT": ("abs", dict(lo=-5.0, v=5.0, vt=5.0, why="magnetic pickup at the screw terminal: "
                                                              "assumed under 5 V peak (external, unverifiable)")),
        "ADC_IN": ("like", "+5V", 0.0, "AC-coupled ADC input, biased inside the PCM1808; bounded by VCC"),
        # 48 V phantom is 48 +/-4 V behind 6.81 k per leg (IEC 61938 P48); the bleed resistor
        # loads it, so the jack contact sits at 52 x 100k / (100k + 6.81k).
        "JACK_TIP": ("abs", dict(lo=-2.6, v=2.6, vt=2.6, vf=52.0 * 100e3 / (100e3 + 6.81e3),
                                 why="output behind its DC block; FAULT = 48 V phantom (52 V max) from a mixer's "
                                     "XLR input through its 6.81 k, loaded by the 100 k bleed")),
        "JACK_RING": ("abs", dict(lo=-2.6, v=2.6, vt=2.6, vf=52.0 * 100e3 / (100e3 + 6.81e3),
                                  why="as JACK_TIP: a TRS ring lands on XLR pin 3")),
        # A phantom-powered input adds one more event here: the insertion edge through C1 lifts
        # this node until D5 breaks down (5.8-7.8 V) for C1's charging time, 6.81 k x 2.2 uF =
        # 15 ms at under 8 mA. It is milliseconds and milliamps, so it is not carried as a level.
        "OUT_BLOCKED": ("like", "+5V", 0.0, "op-amp side of the DC block, behind R9: the buffer's own rail"),
        "RING_BLOCKED": ("like", "+5V", 0.0, "op-amp side of the DC block, behind R20: the buffer's own rail"),
        "DAC_VNEG": ("abs", dict(lo=-3.4, v=0.0, vt=0.0, why="PCM5102A charge-pump negative rail")),
        "DAC_CAPM": ("abs", dict(lo=-3.4, v=0.0, vt=0.0, why="PCM5102A flying cap, negative side")),
        "THRU_DP": ("abs", dict(v=3.6, vt=3.6, vf=5.25, why="USB 2.0 data pass-through; FAULT = VBUS in the connector")),
        "THRU_DM": ("abs", dict(v=3.6, vt=3.6, vf=5.25, why="USB 2.0 data pass-through; FAULT = VBUS in the connector")),
        "PI_DP": ("abs", dict(v=3.6, vt=3.6, vf=5.25, why="USB 2.0 data, U14 to J2; FAULT = VBUS in the connector")),
        "PI_DM": ("abs", dict(v=3.6, vt=3.6, vf=5.25, why="USB 2.0 data, U14 to J2; FAULT = VBUS in the connector")),
        "J1_VBUS": ("abs", dict(v=5.25, vt=5.5, why="J1's VBUS: a host's on the cable, or U15 sourcing it; no PD, so 5 V either way")),
        "VBUS_PI_NC": ("abs", dict(v=5.25, vt=5.5, why="host VBUS on the cable; pads only")),
        "VBUS_UP_NC": ("abs", dict(v=5.25, vt=5.5, why="host VBUS on the cable; pads only")),
    },
    "optical": {
        "V24_IN": ("from", "output_panel", "+24V_OPT",
                   "24 V from output_panel J9, after its F1. A live plug does not ring here: U13's 5 uF "
                   "sits behind R44's 2 ohm, four times the 0.45 ohm of a 1 uH lead into it"),
        "SW": ("like", "+24V", 0.0, "buck switch node: VIN while the high side is on"),
        "V5_PRE": ("buck", "U13", "R40", "R41", "LMR33630: VFB max x (1 + top/bot), 1 % resistors; +5 % overshoot"),
        "+3V3D": ("ldo", "U8", "AP2114H-3.3: 3.3 V +1.5 %; +3 % transient"),
        "+3V3A": ("ldo", "U9", "TPS7A2033: 3.3 V +1.5 % (assumed); +3 % transient"),
        "LED_ROW": ("like", "V5_PRE", 0.0, "emitter cathodes: float up to the anode rail when Q1 is off"),
        "VBUS": ("abs", dict(v=5.25, vt=5.5, why="USB VBUS from the hub port (output_panel +5V) or any host: 5.25 V max")),
        "USB_CC1": ("abs", dict(v=5.25, vt=5.5, why="host Rp pull-up to VBUS")),
        "USB_CC2": ("abs", dict(v=5.25, vt=5.5, why="host Rp pull-up to VBUS")),
    },
}

BRAIN_VIN = dict(v=21.0, vt=_D10["vbr_max"] + (_D10["vc"] - _D10["vbr_max"]) * min(1.0, 4.3 / _D10["ipp"]),
                 why="the chargers' USB PD contract, 20 V +5 %% (USB PD 3.x 7.1.8); transient = D1 (%s) at "
                     "a live-plug's 4.3 A, the inlet's figure on output_panel" % _D10["mpn"])
# THE INSTRUMENT'S (R2) RAIL CLAMP IS ITS OWN (lead, 2026-11-14): brain D3 / brain_board D203
# went SMCJ24A -> SMCJ26A, whose 26 V stand-off sits nearer the 26.4 V steady figure. The R1
# boards keep system.rail_tvs (the SMCJ24A they were built with). Same surge bound.
R2_RAIL_TVS = PARTS[os.environ.get("R2_RAIL_TVS", "C310042")]
R2_V24_CLAMP = R2_RAIL_TVS["vbr_max"] + (R2_RAIL_TVS["vc"] - R2_RAIL_TVS["vbr_max"]) * min(1.0, SURGE["i"] / R2_RAIL_TVS["ipp"])
# STEADY FROM THE BOOST ITSELF (lead, 2026-11-14), not the brick's 24 V +10 %: VREF 1.212 V max
# (SNVS954H 6.5: 1.188 / 1.2 / 1.212) through the 1 % divider at its worst, 50.725k high and
# 2.67k low -> 24.70 V. PLUS 1.0 V of allowance for the decel back-drive into the bulk: the
# boost cannot sink, so energy the drivers return lifts the rail until the loads drain it. A
# SUSTAINED lift needs the motors to return more than they draw; measured they are net
# consumers (~0.9 W a motor moving, motor-power-measured), so what returns is a bump a
# few ms long (0.3 J -- ten 54 g cm2 rotors from 1000 rpm, ASSUMED -- is gone into ~50 W of
# load in 6 ms), i.e. a TRANSIENT the clamp bounds. The 1.0 V covers that bump's tail plus
# the boost's load-release overshoot between events; 25.7 V stays under D3's 26 V stand-off.
BRAIN_24_STEADY = 1.212 * (1 + 50.725 * 1.01 / (2.67 * 0.99)) + 1.0
BRAIN_24 = dict(v=BRAIN_24_STEADY, vt=R2_V24_CLAMP,
                why="the LM5122 boost's output, 1.2 V x (1 + 50.725 / 2.67) = 24.0 V nominal; steady %.2f V = "
                    "VREF 1.212 V max (SNVS954H 6.5) through the 1 %% divider at its worst (24.70 V) + 1.0 V "
                    "for regeneration's tail and load-release overshoot (the boost cannot sink; the motors "
                    "are net consumers, so regeneration is a bump, bounded by the clamp); transient = D3, "
                    "%s, at %.0f A of surge: %.1f V (breakdown %.1f-%.1f V, VC %.1f V at %.1f A)"
                    % (BRAIN_24_STEADY, R2_RAIL_TVS["mpn"], SURGE["i"], R2_V24_CLAMP, R2_RAIL_TVS["vbr_min"],
                       R2_RAIL_TVS["vbr_max"], R2_RAIL_TVS["vc"], R2_RAIL_TVS["ipp"]))
SEEDS["brain"] = {
    "VIN_BRAIN": ("abs", BRAIN_VIN),
    "VIN_SW": ("like", "VIN_BRAIN", 0.0, "behind Q2, the power switch"),
    "BST_VIN": ("like", "VIN_BRAIN", 0.0, "the LM5122's VIN, filtered from VIN_SW"),
    "BST_LMID": ("like", "VIN_BRAIN", 0.0, "the boost inductor's input side, behind R109"),
    "BST_CSPF": ("like", "VIN_BRAIN", 0.0, "current sense, R109's input side"),
    "BST_CSNF": ("like", "VIN_BRAIN", 0.0, "current sense, R109's inductor side"),
    "+24V": ("abs", BRAIN_24),
    "BST_SW": ("like", "+24V", 1.0, "boost switch node: VOUT plus Q9's body diode while it commutates"),
    "SW7": ("like", "+24V", 0.0, "buck switch node: VIN while the high side is on"),
    # U5 is the TPS552892-Q1 buck-boost on VIN_BRAIN (brain.py, 2026-11-17)
    "SW5_1": ("like", "VIN_BRAIN", 0.0, "buck-boost input switch node: VIN while its high side is on"),
    "SW5_2": ("like", "+5V_BB", 0.7, "buck-boost output switch node: VOUT plus a body diode"),
    **({
        # BRAIN_CM5_PROTECT efuse (brain.py U21, lead 2026-11-22): nothing clamps +5V_BB / +5V_RAW now --
        # a U5 high-side short puts VIN_BRAIN on them and U21 (TPS259470A, IN 28 V abs max) turns the
        # CM5 off at its OVLO; +5V_CM5's fault is the trip plus the inductor-limited rise during tOVLO
        "+5V_BB": ("buck", "U5", "R10", "R11",
                   "TPS552892-Q1: VREF max x (1 + top/bot), 1 % resistors; +5 % overshoot; FAULT = U5's "
                   "high side fails short: VIN_BRAIN on the rail (U21 opens the CM5's side)",
                   {"vf": BRAIN_VIN["v"]}),
        "+5V_RAW": ("like", "+5V_BB", 0.0, "behind R113, the output sense"),
        "+5V_CM5": ("abs", dict(v=5.33, vt=5.58, vf=6.3,
                                why="behind U21 (eFuse, RON 45 mR max): U5's 5.33 V static max (VREF 1.212 V, "
                                    "SLVSGT7 s6.5), +5 % load release; FAULT = U21's OVLO trip 5.81 V max plus "
                                    "~0.5 V of inductor-limited rise in 2 x tOVLO (SLVSFC9C s6.6) -- brain.py's "
                                    "known limit")),
        "U21_OVLO": ("ratio", "+5V_RAW", 100.0 / 474.0, "R120 / (R119 + R120): 1.2 V at the trip"),
        "U21_ILM": ("abs", dict(v=2.0, vt=2.0, why="TPS259470 ILM: current-monitor output into RILM, driven "
                                                    "by the part ('Internally Limited', SLVSFC9C s6.1); 2 V an "
                                                    "assumed bound")),
        "U21_AUXOFF": ("like", "+3V3", 0.0, "open drain, R124 to +3V3"),
        "QOD_G": ("like", "+3V3", 0.0, "R123 to +3V3"),
        "QOD_D": ("like", "+5V_CM5", 0.0, "R122 from +5V_CM5"),
    } if os.environ.get("BRAIN_CM5_PROTECT", "efuse") == "efuse" else {
        "+5V_BB": ("buck", "U5", "R10", "R11",
                   "TPS552892-Q1: VREF max x (1 + top/bot), 1 % resistors; +5 % overshoot; FAULT = U5 "
                   "fails short and D9 (SMBJ5.0A) clamps at its VC while F2 clears",
                   {"vf": PARTS["C83333"]["vc"]}),
        "+5V_RAW": ("like", "+5V_BB", 0.0, "behind R113, the 10 mR output sense"),
        "+5V_SW": ("like", "+5V_RAW", 0.0, "behind U21, the CM5 rail's load switch"),
    }),
    "VCC5": ("abs", dict(v=5.5, vt=6.0, why="TPS552892 VCC: its internal LDO, ~5.2 V; 5.5 V an assumed bound, "
                                            "the pin is rated 6 V (SLVSGT7 s6.1)")),
    "BOOT5_1": ("like", "SW5_1", 5.5, "bootstrap: SW1 plus VCC"),
    "BOOT5_2": ("like", "SW5_2", 5.5, "bootstrap: SW2 plus VCC"),
    **{n: ("abs", dict(v=3.0, vt=3.0, why="driven by the TPS552892's own low-voltage circuitry; rated VCC+0.3; "
                                         "3 V an assumed bound"))
       for n in ("FSW5", "COMP5", "COMP5_Z")},
    "FB5": ("ratio", "+5V_BB", 30.1 / 130.1, "R11 / (R10 + R11): the regulated 1.2 V"),
    # EN5: R12 / R13 from VIN_SW (D21 hides the divider from the propagation) -- 21 V x
    # 23.2 x 1.01 / (100 x 0.99 + 23.2 x 1.01) = 3.99 V; C26 (4.7 uF, tau 88 ms) filters
    # any surge, so transient = steady. FLASH through R17 / D21 is 3.3 V, lower.
    "EN5": ("abs", dict(v=4.0, vt=4.0, why="U5 EN: the R12 / R13 divider off VIN_SW at 21 V (3.99 V), "
                                          "RC-filtered by C26's 88 ms; FLASH via D21 is lower")),
    "+5V_AUX": ("buck", "U7", "R14", "R15", "LMR33630: VFB max x (1 + top/bot), 1 % resistors; +5 % overshoot"),
    "+3V3": ("ldo", "U8", "AP2112K-3.3: 3.3 V +1.5 %; +3 % transient"),
    "CM5_3V3": ("abs", dict(v=3.3 * 1.05, vt=3.3 * 1.08,
                            why="the CM5's own 3V3 output, taken as 3.3 V +5 % (assumed, as the Pi's on pi_cap)")),
    "CANA_H": ("abs", CAN_A), "CANA_L": ("abs", CAN_A),
    "CANB_H": ("abs", CAN_B), "CANB_L": ("abs", CAN_B),
    "PED_H": ("abs", CAN_B), "PED_L": ("abs", CAN_B),
    "LEV_H": ("abs", CAN_B), "LEV_L": ("abs", CAN_B),
    "FLASH_DP": SEEDS["motor_ctrl"]["FLASH_DP"], "FLASH_DM": SEEDS["motor_ctrl"]["FLASH_DM"],
    **{n: ("abs", dict(v=3.6, vt=3.6, vf=5.25, why="USB 2.0 data to the brain board over a C-to-C lead; "
                                                    "FAULT = a cable's VBUS onto a data way"))
       for n in ("GADGET_DP", "GADGET_DM", "OB_LINK_DP", "OB_LINK_DM")},
    **{n: ("abs", dict(v=5.25, vt=5.5, why="the data-only link carries no VBUS; a standard cable's VBUS "
                                           "wire lands on these pads only, 5.25 V if anything drives it"))
       for n in ("J13_VBUS_NC", "J14_VBUS_NC")},
    # the boost's own nets (LM5122, SNVS954): VCC is its 7.6 V regulator; BST rides on SW
    "BST_VCC": ("abs", dict(v=8.0, vt=8.5, why="LM5122 VCC regulator, 7.6 V typical; taken +5 % (assumed, "
                                                "the maximum not looked up)")),
    "BST_LO": ("like", "BST_VCC", 0.0, "low-side gate drive: 0 to VCC"),
    "BST_BST": ("like", "BST_SW", 8.0, "bootstrap: SW plus VCC less D17's drop"),
    "BST_HO": ("like", "BST_SW", 8.0, "high-side gate drive: SW to BST"),
    # SS, RT, COMP, RES are driven only by the LM5122's own low-voltage circuitry (its RT
    # oscillator, SS current source, error amplifier and hiccup timer), all rated 7 V abs max
    # by the maker (SNVS954H 6.1) -- what the IC puts on them sits below that. 5 V is an
    # ASSUMED bound, not a figure read from the datasheet.
    **{n: ("abs", dict(v=5.0, vt=5.0, why="driven only by the LM5122's own low-voltage circuitry, "
                                         "pins rated 7 V; 5 V an assumed bound"))
       for n in ("BST_COMP", "BST_COMPMID", "BST_RES", "BST_RT", "BST_SS")},
    "BST_FB": ("ratio", "+24V", 2.67 / 53.395, "R105 / (R103 + R104 + R105): the regulated 1.2 V, "
                                               "and the divided rail whatever it does"),
    "BST_FBMID": ("ratio", "+24V", 3.495 / 53.395, "(R104 + R105) / (R103 + R104 + R105)"),
    "PWR_PULL": ("like", "VIN_BRAIN", 0.0, "Q3's drain, R50 from Q2's gate: at most VIN with Q3 off"),
    "PWR_Q3_SRC": ("like", "SW_GATE", 0.0, "between Q3 and Q10: R63 ties it to Q3's gate with both off; "
                                         "Q3 on, it follows PWR_PULL only while Q10 holds it at GND"),
    "SW_SENSE": ("abs", dict(v=PARTS["C242279"]["vz_max"], vt=PARTS["C242279"]["vz_max"] + 0.2,
                             why="clamped by D8 (BZT52C10T, VZ max 10.6 V) behind R53 + R54 = 9.4 k; "
                                 "+0.2 V for its 20 ohm at the transient current (as output_panel)")),
    "SW_GATE": ("like", "SW_SENSE", 0.0, "Q3's gate, R55 from SW_SENSE"),
    "BTN_OUT_G": ("like", "SW_SENSE", 0.0, "Q12's gate, R57 from SW_SENSE"),
    # the power button's throws: on this instrument they come from the UI ribbon, and the
    # button's far side is the brain's own 3V3 logic -- taken at output_panel's clamped figure
    # (D8, BZT52C10T) so the bound does not need that board's netlist
    **{n: ("abs", dict(v=PARTS["C242279"]["vz_max"], vt=PARTS["C242279"]["vz_max"] + 0.2,
                       why="the power button's throw, bounded as output_panel's SW_SENSE (D8 clamp)"))
       for n in ("PWR_SW_UP", "PWR_SW_DN")},
}

# ── THE BRAIN BOARD, IN TWO HALVES (2026-11-13) ──────────────────────────────────────────
# output_power: both PD sinks, the ideal diodes, VIN_BUS -> R112 -> the brain leads, the 5 V
# buck. output_signal: the H743, the PHY, the audio chain; it takes V5_PRE from output_power
# over J20 and sends +3V3D back. ORDER resolves output_power first, so output_signal reads
# its J20 nets with ("from", "output_power", ...); the one net that flows the other way,
# +3V3D, is seeded on output_power from U21's own figures instead (a "from" cannot point at
# a board resolved later).
#
# VBUS / VIN_BUS / VIN_BRAIN reuse BRAIN_VIN: they ARE the brain's VIN_BRAIN (the same net,
# carried on J10 / J12), the same chargers' 20 V contract (+5 %, USB PD 3.x 7.1.8; EPR is not
# enabled, brain_board.py), and the clamp at every place on this path is the same SMF24A
# (D11 / D15 at the ports, D19 at the leads) taking the same live-plug current, so its
# transient is the same figure.
PD_VIN = dict(BRAIN_VIN, why="USB PD contract, 20 V +5 %% (USB PD 3.x 7.1.8; EPR not enabled); transient = "
                             "the %s clamps (D11 / D15 at the ports, D19 at the brain leads) at a live plug's "
                             "4.3 A -- BRAIN_VIN, the same net the brain board takes on J10 / J12" % _D10["mpn"])
# ...but the PORTS clamp lower: D11 / D15 are SMCJ22A since 2026-12-04 (SMBJ22A, 29.1 V, from
# 2026-11-13), which take the same live plug to 27.8 V -- under the STUSB4500's 28 V on VDD,
# VBUS_VS_DISCH, DISCH and VBUS_EN_SNK (DS12499 table 20). Everything behind
# a port -- VBUS, VOUT, VIN_BUS through the ideal diode, VIN_BRAIN through R112 -- is bounded
# by that clamp; D19 (SMF24A, VBR from 26.7 V) at the leads conducts no earlier than it.
_DP = PARTS["C3015346"]
PORT_VIN = dict(PD_VIN, vt=_DP["vbr_max"] + (_DP["vc"] - _DP["vbr_max"]) * min(1.0, 4.3 / _DP["ipp"]),
                why="USB PD contract, 20 V +5 %% (USB PD 3.x 7.1.8; EPR not enabled); transient = the port "
                    "clamps D11 / D15 (%s) at a live plug's 4.3 A, the inlet figure BRAIN_VIN uses" % _DP["mpn"])
_AP2114 = PARTS["C150716"]
_V3D = _AP2114["vout"] * (1 + _AP2114["vout_tol"])
_USB_PD_DATA = ("abs", dict(v=3.6, vt=3.6, vf=PD_VIN["v"],
                            why="USB 2.0 data (VOH 3.6 V max, USB 2.0 7.1.1) from a PD port to U17; FAULT = "
                                "the port's own VBUS, up to the 20 V contract, onto a data way (a damaged cable)"))
_PD_CC = ("abs", dict(v=5.25, vt=5.5, vf=PD_VIN["v"],
                      why="USB-C CC behind the sink's 5k1 Rd (inside the STUSB4500): a source's Rp pull-up, or "
                          "VCONN (5.5 V max) on the other CC; FAULT = VBUS (the contract) shorted onto it in "
                          "the plug, the case the STUSB4500's CC pins are rated for (22 V, DS12499 table 20 and p.1)"))
SEEDS["output_power"] = {
    **{n: ("abs", PORT_VIN) for n in ("PA_VBUS", "PB_VBUS", "VIN_BUS", "VIN_BRAIN")},
    **{"P%s_VOUT" % s: ("like", "P%s_VBUS" % s, 0.0, "behind Q%d, the port switch" % q)
       for s, q in (("A", 4), ("B", 5))},
    "VSTBY": ("like", "PA_VBUS", 0.0, "either port's VBUS through D14 / D16 (SS34): taken at VBUS, ignoring the drop"),
    "SW": ("like", "VSTBY", 0.0, "buck switch node: VIN while the high side is on"),
    "V5_PRE": ("buck", "U5", "R11", "R12", "LMR33630: VFB max x (1 + top/bot), 1 % resistors; +5 % overshoot"),
    "+3V3D": ("abs", dict(v=_V3D, vt=_V3D * 1.03,
                          why="U21 (AP2114H-3.3) on output_signal, back over J20 way 9: 3.3 V +1.5 %, +3 % "
                              "transient -- U21's own figures, as output_signal's +3V3D")),
    "DATA_SEL": ("like", "+3V3D", 0.0, "the H743's output on output_signal over J20 (R92 holds it low when "
                                       "the MCU is off): a +3V3D logic level"),
    # the presence loops: J10 / J12 way 3 is LEAD_SENSE, grounded on the brain board (harness.BRAIN_POWER);
    # unplugged, R120 / R122 pull it to +3V3D through R119 / R121
    "J10_LOOP": ("like", "+3V3D", 0.0, "lead presence loop: pulled up to +3V3D through R119 + R120, the brain end grounds it"),
    "J12_LOOP": ("like", "+3V3D", 0.0, "lead presence loop: pulled up to +3V3D through R121 + R122, the brain end grounds it"),
    **{n: _USB_PD_DATA for n in ("USBA_DP", "USBA_DM", "USBB_DP", "USBB_DM")},
    **{n: _PD_CC for n in ("PA_CC1", "PA_CC2", "PB_CC1", "PB_CC2")},
    "GADGET_DP": SEEDS["brain"]["GADGET_DP"], "GADGET_DM": SEEDS["brain"]["GADGET_DM"],
    "J3_VBUS_NC": SEEDS["brain"]["J13_VBUS_NC"],
    # the STUSB4500's own nets (ST DS12499, LCSC C2678061)
    **{"P%s_VIN" % s: ("like", "P%s_VBUS" % s, 0.0, "STUSB4500 VDD behind its 10 R: VBUS") for s in "AB"},
    **{"P%s_GDRV" % s: ("like", "P%s_VBUS" % s, 0.0, "STUSB4500 VBUS_EN_SNK, open drain: released, it sits at VBUS "
                                                     "through 49k9 + 5k1") for s in "AB"},
    **{"P%s_GATE" % s: ("like", "P%s_VBUS" % s, 0.0, "the port P-FET's gate: at its source (VBUS) when off, "
                                                     "below it when on") for s in "AB"},
    **{"P%s_VS" % s: ("like", "P%s_VBUS" % s, 0.0, "the VBUS monitor's hold node: VBUS through D223 / D224 and 470 R") for s in "AB"},
    **{"P%s_VS_PIN" % s: ("like", "P%s_VBUS" % s, 0.0, "STUSB4500 VBUS_VS_DISCH behind 1 k: VBUS") for s in "AB"},
    **{"P%s_DISCH" % s: ("like", "P%s_VBUS" % s, 0.0, "STUSB4500 DISCH behind 4k7 from the switched side: VOUT, VBUS at most") for s in "AB"},
    **{"P%s_VSYS" % s: ("like", "+3V3D", 0.0, "STUSB4500 VSYS behind its 10 R from +3V3D") for s in "AB"},
    **{"P%s_VREG_1V2" % s: ("abs", dict(v=1.3, vt=1.3, why="STUSB4500's own 1.2 V regulator output (DS12499 2.2.13)")) for s in "AB"},
    **{"P%s_VREG_2V7" % s: ("abs", dict(v=2.9, vt=2.9, why="STUSB4500's own 2.7 V regulator output (DS12499 2.2.15)")) for s in "AB"},
    # the LM74700-Q1's own nets (SNOSD17G): the charge pump stops VCAP 13.9 V max over ANODE,
    # and GATE is driven from VCAP
    **{"P%s_VCAP" % s: ("like", "P%s_VOUT" % s, 13.9, "LM74700 charge pump: VCAP - ANODE turns off at "
                                                       "13.9 V max (SNOSD17G s6.5)")
       for s in "AB"},
    **{"P%s_ORGATE" % s: ("like", "P%s_VOUT" % s, 13.9, "LM74700 GATE: driven from VCAP, so at most "
                                                         "VCAP (SNOSD17G s6.5; GATE-ANODE 15 V abs, s6.1)")
       for s in "AB"},
}
SEEDS["output_signal"] = {
    "V5_PRE": ("from", "output_power", "V5_PRE", "the 5 V buck's output from output_power, J20 ways 1-5"),
    "+3V3D": ("ldo", "U21", "AP2114H-3.3: 3.3 V +1.5 %; +3 % transient"),
    "+3V3": ("ldo", "U6", "AP2112K-3.3: 3.3 V +1.5 %; +3 % transient"),
    **{n: ("from", "output_power", n, "over J20 from output_power, where its pull-up or driver is")
       for n in ("PDA_SCL", "PDA_SDA", "PDB_SCL", "PDB_SDA",
                 "I2C2_SCL", "I2C2_SDA", "INA_ALERT_N", "PWR_LEAD1_N", "PWR_LEAD2_N")},
    # the brain lead J11 (harness.BRAIN_SIGNAL): PWR_BTN is the brain's Q12 open drain and
    # BRAIN_PG its CH32V307 behind R62 -- the brain board's own levels for them
    "LINK_PWR_BTN": ("from", "brain", "LINK_PWR_BTN", "the power button from the brain board on J11 (Q12, open drain)"),
    "LINK_BRAIN_PG": ("from", "brain", "LINK_BRAIN_PG", "the brain board's 24 V good on J11, its MCU behind R62"),
    # USB: the H743's OTG_FS to a CM5 host port on J9 over a data-only C-to-C lead (as brain J14)
    "MCU_DP": SEEDS["brain"]["OB_LINK_DP"], "MCU_DM": SEEDS["brain"]["OB_LINK_DM"],
    "J9_VBUS_NC": SEEDS["brain"]["J14_VBUS_NC"],
    # the PHY to the optical board on J4, whose VBUS this board sources (U15, from V5_PRE)
    **{n: ("abs", dict(v=3.6, vt=3.6, vf=5.25, why="USB 2.0 data, U4 to J4; FAULT = J4's VBUS (V5_PRE through "
                                                  "U15, 5.17 V steady max) onto a data way, as output_panel's PI_DP"))
       for n in ("OPT_DP", "OPT_DM")},
    # the analog chain is output_panel's (R2), kept exactly by brain_board.py: its levels with it
    **{n: SEEDS["output_panel"][n] for n in (
        "AUDIO_PROC", "DAC_OUT_R", "DAC_FILT", "DAC_R_FILT", "DAC_ATT", "RING_ATT", "DIRECT_AC",
        "AUDIO_SEL", "RING_SEL", "OUT_BUF_IN", "RING_BUF_IN", "PICKUP_IN", "PICKUP_HOT", "ADC_IN",
        "JACK_TIP", "JACK_RING", "OUT_BLOCKED", "RING_BLOCKED", "DAC_VNEG", "DAC_CAPM",
        "RELAY_COIL", "VMID")},
}


# ── THE BRAIN BOARD AS ONE (user, 2026-11-13: "I want a single brain board") ───────────
# The two halves' seeds, joined: what crossed J20 is local now, so every ("from",
# "output_power", ...) on the signal half goes (its driver or pull-up is on this board and
# resolves here), +3V3D is U21's own LDO again, and the optical board's USB (OPT_DP / OPT_DM,
# the PHY) is gone with the forwarder MCU (user, 2026-11-13): the ribbon J4 carries the SAI
# lanes, the emitter gate and I2C2 instead. output_power / output_signal stay defined above as
# the split's record; they are no longer BOARDS.
_OPT_LANE = ("abs", dict(v=_V3D, vt=_V3D * 1.03, vf=5.25,
                         why="a 3.3 V logic lane on the ribbon J4 (the H743 at +3V3D, or the optical "
                             "board's converters at their 3.3 V IOVDD); FAULT = the ribbon's +5V_OPT "
                             "(V5_PRE through U15, 5.17 V steady max) onto it, a crushed IDC"))
SEEDS["brain_board"] = {
    **{k: v for k, v in SEEDS["output_power"].items() if k not in ("+3V3D",)},
    **{k: v for k, v in SEEDS["output_signal"].items()
       if not (v[0] == "from" and v[1] == "output_power") and k not in ("OPT_DP", "OPT_DM")},
    "+3V3D": ("ldo", "U21", "AP2114H-3.3: 3.3 V +1.5 %; +3 % transient"),
    "+5V_OPT": ("like", "V5_PRE", 0.0, "U15 (the ribbon's current-limited switch) passes V5_PRE"),
    **{n: _OPT_LANE for n in ("SAI_SCK", "SAI_FS", "SAI_SD1", "SAI_SD2", "SAI_SD3", "SAI_SD4",
                              "SAI_SD5", "OPT_EMIT")},
}

# (ref regex, pin regex, spec) -- for nets that have no stable name, picked by a pin on them
PIN_SEEDS = {
    "pi_cap": [(r"^J1$", r".*", ("like", "+3V3_PI", 0.0, "Raspberry Pi GPIO: 3.3 V CMOS"))],
    "output_panel": [(r"^J[1-3]$", r"^[AB]5$", ("abs", dict(v=5.25, vt=5.5, why="USB-C CC: a host's Rp pull-up to VBUS")))],
    "brain": [(r"^J[12]$", r".*", ("like", "CM5_3V3", 0.0, "CM5 GPIO / unused pins: 3.3 V CMOS"))],
}



# ── REVIEWER'S NOTES: what a finding means, printed under it ──────────────────────────────
# Keyed (ref, severity). These are judgement, not arithmetic -- delete one when its finding
# goes away (the script says when a note no longer matches anything).
REVIEW_NOTES = {
    "can_tee": {
        ("J1", "SUSPECT"): "The boards' own figure. JST's 3 A is per contact with AWG22 at room temperature; "
                           "nothing but harness resistance shares the current between the two feeds.",
    },
    "motor_ctrl": {
        ("D9", "SUSPECT"): "The NOMINAL rail (5.02 V) is already above the 5.0 V stand-off. It costs leakage "
                           "(up to 0.8 mA at 25 C, more hot), not function: breakdown starts at 6.4 V.",
        ("U6", "FAULT"): "Single fault, by design: U5 shorted, D9 holds the 5 V rail at up to 9.2 V while F1 clears. "
                         "That is above this switch's 7 V and above whatever the Pi accepts on its 5 V pins.",
        ("U4", "FAULT"): "Same event as U6, seen through R18/R19: microamps into the pin.",
        ("U11", "FAULT"): "The same event as U6: U11 is U6's twin on the lever arm (R2).",
        ("U7", "FAULT"): "Not a path: the 5 V is the flash lane's harness fault (an arm's 5 V way onto a data way "
                         "during a flash), and U8 never joins its 1D (U7) to its 2D (the lane). The checker passes "
                         "a voltage through every side of a switch at once.",
        ("U9", "SUSPECT"): "The 7.8 V is the ESD5B5.0 clamps' breakdown during an ESD discharge, nanoseconds long, "
                           "the event SCDS277C s5.2 rates this I/O for (12 kV HBM); 7 V is a DC figure. Bus B's "
                           "nodes are 3.3 V transceivers; the 5 V steady is CAN_B's conservative figure.",
        ("U10", "SUSPECT"): "As U9: the clamps' ESD breakdown against a DC rating; bus B is 3.3 V transceivers.",
    },
    "output_panel": {
        ("D5", "SUSPECT"): "Only with the 5 V rail at the top of its tolerance AND the buffer clipped to the rail. Ignore.",
        ("J6", "SUSPECT"): "A connector's working voltage against a microsecond ring: not a real exposure. The current "
                           "line is the brick's full 6.67 A; the instrument's own budget is 3.5 A (47 %).",
    },
    "optical": {
    },
}

# ── LOAD MODELS: what a low-value resistor actually carries ───────────────────────────────
# A resistor's dissipation is bounded by (its nets' extremes)^2 / R. Where that bound is under
# half the rating nothing more is needed. Where it is not, the real load has to be SAID --
# ("v", volts across) or ("i", amps through), with the reason. Missing = UNVERIFIED.
def _vod(L, R):
    return PARTS["C12084"]["vod_max"]


RES_MODEL = {
    "can_tee": {"R1": ("v", _vod, "CAN termination: SN65HVD230 dominant VOD max 3 V, 100 % dominant")},
    # bus A's far-end terminator: ISO 11898-2 caps a dominant VOD at 3 V for every compliant node
    # (the SERVO42D's transceiver is not known; the board's own is 3 V max), held dominant
    "connector_board": {"R1": ("v", lambda L, R: 3.0, "bus A termination: ISO 11898-2 dominant VOD max 3 V, "
                                                      "100 % dominant")},
    "motor_ctrl": {"R23": ("i", 0.8, "U5's input at 15 W out, the figure F1 is sized on"),
                   "R5": ("v", lambda L, R: PARTS["C22433320"]["vod_max"],
                          "CAN termination: TCAN3413 dominant VOD max 3 V, 100 % dominant")},
    "lever_sensor": {
        "R4": ("v", _vod, "CAN termination, switched in on the last board only: TCAN3413 dominant VOD "
                          "max 3 V, 100 % dominant"),
        "R8": ("i", 0.08, "in series with the LDO's input: the board's whole draw, 80 mA by its own budget (CH32V203 + "
                          "TCAN3413 dominant + MA730)"),
    },
    "brain": {
        **{r: ("v", lambda L, R: PARTS["C22433320"]["vod_max"],
               "CAN termination: TCAN3413 dominant VOD max 3 V, 100 % dominant") for r in ("R5", "R6")},
        "R23": ("i", 0.8, "the CM5 buck's input at its 15 W, the figure F1 is sized on (as motor_ctrl)"),
        **{r: ("i", 0.016, "series termination into a CMOS input; worst case the CM5 pin's 16 mA "
                           "drive into a shorted line (as pi_cap)") for r in ("R40", "R41", "R42", "R43")},
        **{r: ("i", lambda L, R: L("VIN_BRAIN")["v"] / (R("R53") + R("R54")),
               "button held: the throw grounds SW_SENSE, R53 + R54 across VIN") for r in ("R53", "R54")},
        **{r: ("i", 0.001, "into a gate (Q3 / Q12) behind C50 or R58: microamps; 1 mA allowed")
           for r in ("R55", "R57")},
        **{r: ("i", 0.001, "current-sense filter into the LM5122's CSP / CSN: microamps; 1 mA allowed")
           for r in ("R110", "R111")},
        "R109": ("v", lambda L, R: 12.6 * R("R109"), "the boost's input shunt: 12.6 A at its worst "
                                                     "(9 V in, full load; brain.py) x 4 mohm"),
        "R108": ("i", 0.01, "the LM5122's own VIN supply current, milliamps; 10 mA allowed"),
        "R113": ("v", lambda L, R: 5.0 * R("R113"), "U5's output sense: the TPS552892's 50 mV ISP-ISN "
                                                    "limit holds it to 5.0 A (SLVSGT7 8.2.2.6) x 10 mohm"),
        # BRAIN_CM5_PROTECT efuse: the +5V_CM5 discharge (Q18 + R122) conducts only while U21's AUXOFF is
        # low, i.e. U21's FET is off or still in inrush (SLVSFC9C Table 7-4: UVP/UVLO, OVLO, inrush L;
        # every load fault H). Off, +5V_CM5 is the CM5's own caps decaying through R122 -- zero once
        # they are empty; in inrush the ramp (dVdt open, the fastest) is milliseconds. No steady load.
        "R122": ("i", 0.0, "U21's discharge: carries only the decay of +5V_CM5's caps, and the inrush ramp's "
                           "milliseconds, while AUXOFF is low (SLVSFC9C Table 7-4); 129 mW peak for "
                           "milliseconds, inside a thick-film 0805's 2.5 x P short-time overload"),
    },
    "pi_cap": {r: ("i", 0.016, "series termination into a CMOS input; worst case the Pi pin's 16 mA "
                               "drive into a shorted line") for r in ("R1", "R2", "R3", "R4")},
    "output_panel": {
        "R5": ("i", lambda L, R: L("RELAY")["v"] / (R("R5") + R("R36")), "gate series: only R36's pull-down current"),
        "R9": ("v", lambda L, R: L("+5V")["v"] / 2, "output series behind a DC block: at most half the rail, as a "
                                                    "square wave into a shorted jack"),
        "R20": ("v", lambda L, R: L("+5V")["v"] / 2, "as R9; a TS plug shorts ring to sleeve"),
        "R13": ("i", lambda L, R: 3.0 / (R("R13") + R("R14") + R("R15")), "DAC peak into the 20 k attenuator"),
        "R23": ("i", lambda L, R: 3.0 / (R("R23") + R("R24") + R("R25")), "DAC peak into the 20 k attenuator"),
        "R61": ("v", lambda L, R: 0.0334, "the inlet shunt: 6.67 A x 5 mohm"),
        "R33": ("v", lambda L, R: L("+24V_IN")["v"] / 2, "button held: R33+R34 across the inlet, half each"),
        "R34": ("v", lambda L, R: L("+24V_IN")["v"] / 2, "button held: R33+R34 across the inlet, half each"),
    },
    "optical": {
        "R36": ("i", lambda L, R: L("LED_GATE")["v"] / (R("R36") + R("R38")), "gate series: only R38's pull-down current"),
        "R42": ("i", 0.001, "MID reference: the photodiodes' microamps; 1 mA allowed"),
        "R43": ("i", 0.05, "bead damper in series with C134: ripple current only; 50 mA allowed"),
        "R44": ("i", 0.30, "buck input current, the board's own declared 0.30 A"),
        "R54": ("i", 0.582, "U8 input: +3V3D at its 582 mA worst case (M25)"),
    },
}

# capacitors that are not to ground and whose stress is NOT the difference of their nets' extremes
CAP_ACROSS = {
    "output_panel": {
        "C48": ("div", "+24V_IN", "R32", "R31", "gate-source: the R32/(R31+R32) share of the inlet with Q3 on"),
        "C4": ("fixed", 7.0, "bootstrap: CB-SW, held by the LMR16006 (abs max 7 V)"),
        "C32": ("fixed", 3.5, "charge-pump flying capacitor: one supply's worth"),
    },
    "motor_ctrl": {
        "C3": ("fixed", 7.0, "bootstrap: CB-SW, held by the LMR16006 (abs max 7 V)"),
        "C20": ("fixed", 5.5, "bootstrap: BOOT-SW, held by the LMR33630 (abs max 5.5 V)"),
    },
    "optical": {"C163": ("fixed", 5.5, "bootstrap: BOOT-SW, held by the LMR33630 (abs max 5.5 V)")},
    "brain": {
        "C20": ("fixed", 5.5, "bootstrap: BOOT-SW, held by the LMR33630 (abs max 5.5 V)"),
        "C54": ("fixed", 5.5, "bootstrap: BOOT-SW, held by the LMR33630 (abs max 5.5 V)"),
        "C48": ("fixed", 12.7, "Q2 gate-source: across D12 (BZT52C12T, VZ 11.4-12.7 V), which holds it"),
        "C99": ("fixed", 9.0, "boost bootstrap: BST-SW, VCC (7.6 V) charged through D17"),
    },
}

# MOSFET gate-source stress where the bound from the nets is not the real one
FET_VGS = {
    "output_panel": {"Q2": ("div", "+24V_IN", "R32", "R31", "gate divider: Vgs = -Vin x R32/(R31+R32)")},
    "brain": {"Q2": ("zener", "D12", "D12 (12 V zener) gate to source: the gate can sit no further "
                                     "than its VZ max from VIN"),
              "Q3": ("fixed", PARTS["C242279"]["vz_max"] + 0.2,
                     "R63 (1M) ties the source to the gate whenever Q10 is off, and Q10 on puts it at GND: "
                     "Vgs is at most SW_GATE, which D8 clamps"),
              "Q9": ("fixed", 15.0, "boost high side: HO swings SW..BST, and BST-SW is held by the LM5122 "
                                    "(15 V abs max, VCC 7.6 V through D17 in use)")},
}

# zener dissipation: (source net, series resistors)
ZENER_FEED = {"output_panel": {"D8": ("+24V_IN", ("R33", "R34"))},
              "brain": {"D8": ("VIN_BRAIN", ("R53", "R54")),
                        "D12": ("VIN_BRAIN", ("R50",))},
              # the port switches' gate clamps: VBUS through the zener into the STUSB4500's VBUS_EN_SNK,
              # R71 / R76 (5k1) the only resistance on that path (brain_board, 2026-11-30)
              "output_power": {"D20": ("PA_VBUS", ("R71",)), "D22": ("PB_VBUS", ("R76",))}}

# ── CURRENTS: (ref, contacts or None, amps, where the number comes from) ──────────────────
# The amps are the boards' OWN declared figures (BOARD_NOTES["quality"]["power_paths"] in the
# generators) unless the note says otherwise; this only sets them beside the part's rating.
CURRENTS = {
    "can_tee": [
        ("J1", 1, 3.0, "trunk +24 V on ONE contact per way: can_tee.py declares 3.0 A through the tee "
                       "(output_panel J7 and motor_ctrl J1 each declare 2.9 A into an end tee)"),
        ("J2", 1, 0.58, "one motor's drop: a tenth of the 5.8 A the two feeds declare for ten motors slewing"),
        ("SW1", None, PARTS["C12084"]["vod_max"] / 120.0, "terminator switch: VOD max 3 V / 120 ohm while dominant"),
    ],
    "motor_ctrl": [
        ("J3", 2, 5.24, "24 V in on two contacts: output_panel.py's ten-motor figure for this feed"),
        ("J1", 1, 2.9, "bus A west feed, one contact (motor_ctrl.py power_paths)"),
        ("J7", 1, 1.70, "lighting bus, every zone full white"),
        ("J5", 2, 3.0, "5 V to the Pi on two contacts"),
        ("J2", 1, 0.57, "bus B 5 V, the TPS2553's maximum limit"),
        ("J6", 1, 0.57, "bus B 5 V, the TPS2553's maximum limit"),
        ("F1", None, 0.8, "U5's input at 15 W out (motor_ctrl.py: 69-78 % across the input range)"),
        ("F2", None, 3.0, "U5's output to the Pi"),
        ("F3", None, 1.70, "lighting bus"),
        ("L2", None, 3.0, "U5's rated output; its high-side limit is up to 5.05 A (p.6)"),
        ("L1", None, 0.25, "3V3 load"),
    ],
    "pi_cap": [
        ("J2", 2, 3.0, "5 V to the Pi on two contacts"),
        ("J4", 1, 1.70, "lighting bus in"),
        ("J3", 1, 1.70, "to fret_led"),
        ("J6", 1, 0.77, "to foot_led_a"),
        ("J5", 1, 0.57, "UI ribbon 3V3, the TPS2553's maximum limit"),
        ("J1", 2, 3.0, "5 V into the Pi on header pins 2 and 4"),
    ],
    "output_panel": [
        ("J6", 1, 6.67, "the brick's full rated output against the jack's 7.5 A (the instrument is budgeted 3.5 A)"),
        ("J7", 1, 2.9, "motor trunk head, ONE contact (output_panel.py: 2.9 A with ten motors moving)"),
        ("J10", 2, 5.24, "feed 2 on two contacts, ten motors (output_panel.py; 3.8 A once the brick's 6.67 A is the limit)"),
        ("J9", 1, 0.30, "optical board"),
        ("F1", None, 0.30, "optical board's declared input current"),
        ("FB1", None, 0.3, "board 5 V"),
        ("L1", None, 1.8, "board 5 V + J1's 1.5 A"),
        ("J1", 1, 1.5, "J1 sourcing VBUS, U15's nominal (1.8 A at its limit)"),
        ("Q2", None, 6.67, "the brick's full output through the switch"),
    ],
    "optical": [
        ("J2", 1, 0.26, "24 V in"),
        ("L1", None, 1.20, "buck peak (optical.py power_paths)"),
        ("FB1", None, 0.17, "analog LDO feed"),
    ],
}


# ── the brain board's two halves: models, currents and notes ─────────────────────────────
FET_VGS["output_power"] = {
    # The port switch, a P-FET since 2026-11-30. ON, VBUS_EN_SNK pulls the gate down
    # through 5k1 against 49k9 to the source: 91 % of VBUS, which the 12 V zener across
    # gate-source stops at VZ. OFF, 49k9 holds the gate at the source. The gate never rises more
    # than the zener's forward drop over the source.
    **{q: ("fixed", PARTS["C507911"]["vz_max"],
           "gate-source clamped by one BZT52C12T (VZ max %.1f V), cathode on the source; under ~14 V of VBUS the "
           "49k9 / 5k1 divider sets it" % PARTS["C507911"]["vz_max"]) for q in ("Q4", "Q5")},
    **{q: ("fixed", 13.9, "LM74700 GATE swings from ANODE (its discharge switch) up to VCAP, which the charge "
                          "pump stops at 13.9 V max over ANODE (SNOSD17G s6.5); the source is ANODE")
       for q in ("Q6", "Q7")},
}
CAP_ACROSS["output_power"] = {
    **{c: ("fixed", 13.9, "LM74700 charge-pump cap, VCAP to ANODE: the pump stops at 13.9 V max (SNOSD17G s6.5)")
       for c in ("C85", "C91")},
    "C4": ("fixed", 5.5, "bootstrap: BOOT-SW, held by the LMR33630 (abs max 5.5 V)"),
}
CAP_ACROSS["output_signal"] = {"C32": CAP_ACROSS["output_panel"]["C32"]}
RES_MODEL["output_power"] = {
    "R112": ("v", lambda L, R: 10.0 * R("R112"), "the INA226 shunt (4 mohm 2512): both ports at 5 A, the "
                                                 "J10 + J12 leads' 10 A worst case (output_split.py power_paths, "
                                                 "4 x 2.5 A) x its resistance"),
    **{r: ("i", 0.0025, "STUSB4500 VBUS_EN_SNK through the gate zener, steady worst case: the highest its own "
                        "over-voltage limit can be set, contract + 5 %% shifted + 15 %% (DS12499 3.4 p.13) = 24 V: "
                        "(24 - 11.4 V VZ min) / 5k1 = 2.5 mA; 1.9 mA at vSafe max 21 V. The 27.8 V clamp level is a "
                        "surge, not a steady state")
       for r in ("R71", "R76")},
    **{r: ("i", 0.0003, "gate-source resistor: the zener's 12.7 V at most across 49k9") for r in ("R72", "R77")},
    # the discharge pulse (288 ms at a time, DS12499 table 18): 21 V / 1.47 k through R73 + R70 (R78 + R75),
    # 21 V / 4k7 through R335 / R336. Steady, the monitor pin and DISCH draw microamps; the pulse is
    # 1.5-2 x the 0402 / 0603 rating for a third of a second (brain_board.py: short-time overload).
    **{r: ("i", 0.002, "VBUS monitor path, steady: the pin's input current, taken at 2 mA; the 14 mA discharge "
                       "is a 288 ms pulse (brain_board.py)") for r in ("R73", "R78", "R70", "R75")},
    **{r: ("i", 0.001, "DISCH, steady: off (open drain); its 4.5 mA discharge is a 288 ms pulse") for r in ("R335", "R336")},
    **{r: ("i", 0.01, "STUSB4500 VSYS: its supply current, taken at 10 mA (DS12499 table 22: 165 uA at most idle)") for r in ("R337", "R338")},
    **{r: ("i", 0.01, "STUSB4500 VDD: its supply current, taken at 10 mA (DS12499 table 22: 210 uA at most idle; no "
                      "running figure is given)") for r in ("R74", "R79")},
}
RES_MODEL["output_signal"] = {
    **{r: RES_MODEL["output_panel"][r] for r in ("R5", "R9", "R20", "R13", "R23")},
    "R98": ("i", 0.58, "U21's input: +3V3D at its 0.58 A worst case (output_split.py power_paths; optical's M25 "
                       "figure, as optical R54)"),
}
CURRENTS["output_power"] = [
    ("J20", 5, 2.64, "V5_PRE on five ways (harness.OUTPUT_LINK: U15's 1.80 A limit + U21's 0.58 A + 0.26 A analog)"),
    ("J10", 2, 5.0, "VIN_BRAIN, one brain lead's share of 10 A on its two VIN ways (output_split.py power_paths)"),
    ("J12", 2, 5.0, "VIN_BRAIN, one brain lead's share of 10 A on its two VIN ways (output_split.py power_paths)"),
    ("L1", None, 2.64, "the 5 V buck's output: everything V5_PRE carries over J20"),
]
CURRENTS["output_signal"] = [
    ("J20", 5, 2.64, "V5_PRE on five ways (harness.OUTPUT_LINK)"),
    ("FB1", None, 0.26, "the analog 5 V (output_split.py power_paths)"),
]
REVIEW_NOTES["output_power"] = {
    ("J10", "SUSPECT"): "Accepted (lead, 2026-11-13): 2.5 A a way on two XH ways is exactly the two-gauge rule's "
                        "sizing for a 22 AWG XH power way; the 10 A is the worst case of both leads on one charger.",
    ("J12", "SUSPECT"): "As J10.",
    ("L1", "SUSPECT"): "Accepted (lead, 2026-11-13): no 4.7 uH 5040 part at LCSC reaches Isat AND Irms >= 3.43 A "
                       "(the ferrite 5040s stop at 3.0-3.3 A); the nearest, Sunlord MWSA0503S-4R7MT (C408410, "
                       "Isat 3.68 / Irms 4.0 A), is a 5.4 x 5.2 land. 2.64 A is the worst case of every V5_PRE load at once.",
}
REVIEW_NOTES["output_signal"] = {
    ("D5", "SUSPECT"): REVIEW_NOTES["output_panel"][("D5", "SUSPECT")],
    ("D7", "SUSPECT"): "As D5.",
}


# ── CODES fab.py DOES NOT GIVE YET ────────────────────────────────────────────────────────
# (value, footprint) -> LCSC code, per board, read only where fab.py's tables name nothing.
# fab.py is where codes belong (the output halves' PD parts moved there 2026-11-13); what is
# left is a part not chosen yet, rated as a stand-in. Delete a row once fab.py names the part.
_OUT_CODES = {
    # J20 is not chosen (output_split open item): both halves rated as a stocked 1.27 mm
    # 2 x 12 SMD socket, with an ASSUMED working voltage -- see its ratings entry
    ("PinSocket_2x12_P1.27mm", "PinSocket_2x12_P1.27mm_Vertical_SMD"): "C22436132",
    ("PinHeader_2x12_P1.27mm", "PinHeader_2x12_P1.27mm_Vertical_SMD"): "C22436132",
}
CODE_FALLBACK = {"output_power": _OUT_CODES, "output_signal": _OUT_CODES}

# ── the brain board as ONE (2026-11-13): the halves' tables joined, J20 gone ──────────────
ZENER_FEED["brain_board"] = dict(ZENER_FEED["output_power"])
FET_VGS["brain_board"] = dict(FET_VGS["output_power"])
CAP_ACROSS["brain_board"] = {**CAP_ACROSS["output_power"], **CAP_ACROSS["output_signal"]}
RES_MODEL["brain_board"] = {**RES_MODEL["output_power"], **RES_MODEL["output_signal"]}
CURRENTS["brain_board"] = (
    [c for c in CURRENTS["output_power"] if c[0] != "J20" and c[0] != "L1"]
    + [c for c in CURRENTS["output_signal"] if c[0] != "J20"]
    + [("L1", None, 2.64, "the 5 V buck's output: every V5_PRE load at once (U15's 1.80 A limit + "
                          "U21's 0.58 A + 0.26 A analog)")])
REVIEW_NOTES["brain_board"] = {**REVIEW_NOTES["output_power"], **REVIEW_NOTES["output_signal"]}
# Not carried onto the merged board (lead, 2026-11-18: a note accepting a risk must describe
# the board it sits on): L1 is the FXL0630-4R7-M here (Isat 9 A), not the 5040 the note
# accepted; J10 / J12 and D5 / D7 raise no SUSPECT on this board, so there is nothing to accept.
for _k in ("J10", "J12", "L1", "D5", "D7"):
    REVIEW_NOTES["brain_board"].pop((_k, "SUSPECT"), None)
_QOD_NOTE = (
    "Accepted (lead, 2026-11-22): the 6.3 V is +5V_CM5's FAULT level, U205's high side short for the ~2 us "
    "before U221's OVLO opens (brain.py's known limit). R122 is not across it then: Q18 conducts only after "
    "AUXOFF falls, which OVLO itself causes (SLVSFC9C Table 7-4), so R122 sees only the decay from <= 6.3 V: "
    "6.3^2 / 220 = 0.18 W peak, falling with tau ~22 ms, on a 125 mW / 150 V 0805 with pulse headroom.")
REVIEW_NOTES.setdefault("brain", {})[("R122", "FAULT")] = _QOD_NOTE
REVIEW_NOTES["brain_board"][("R322", "FAULT")] = _QOD_NOTE
# ── the brain BUILT ONTO the brain board (brain_board.MERGED, 2026-11-13) ───────────────
# brain.py's parts are renumbered +200 there (U5 -> U205), its colliding net names get a B_
# prefix, its +5V_AUX buck is gone (V5_PRE feeds it) and, with the CH32 folded into the H743,
# its +3V3 LDO too (+3V3D). Its tables join the brain board's through _rn, so a brain
# change shows up here without retyping.
import re as _re


def _rn(ref):
    m = _re.match(r"^([A-Z]+)(\d+)$", ref)
    return "%s%d" % (m.group(1), int(m.group(2)) + 200) if m else ref


def _rn_fn(f):
    return f if not callable(f) else (lambda L, R, _f=f: _f(L, lambda r: R(_rn(r))))


_BRAIN_GONE = {"+5V_AUX", "+3V3", "J13_VBUS_NC", "J14_VBUS_NC", "GADGET_DP", "GADGET_DM",
               "OB_LINK_DP", "OB_LINK_DM"}


def _rn_seed(spec):
    if spec[0] == "buck":
        return (spec[0], _rn(spec[1]), _rn(spec[2]), _rn(spec[3])) + tuple(spec[4:])
    if spec[0] == "ldo":
        return (spec[0], _rn(spec[1])) + tuple(spec[2:])
    return spec


SEEDS["brain_board"].update({k: _rn_seed(v) for k, v in SEEDS["brain"].items()
                              if k not in _BRAIN_GONE})
for _n in ("J10_LOOP", "J12_LOOP", "J3_VBUS_NC", "J9_VBUS_NC",    # the leads and links: on-board now
           "LINK_BRAIN_PG", "LINK_PWR_BTN", "SW7", "+3V3"):    # BRAIN_PG gone; PWR_BTN its own; U7 / U8 gone
    SEEDS["brain_board"].pop(_n, None)
PIN_SEEDS["brain_board"] = [(r"^J20[12]$", pr, sp) for _r, pr, sp in PIN_SEEDS["brain"]]
for _T in (RES_MODEL, CAP_ACROSS, FET_VGS, ZENER_FEED):
    _T["brain_board"] = dict(_T.get("brain_board", {}))
    for _k, _v in _T.get("brain", {}).items():
        _v = tuple(_rn_fn(x) for x in _v)
        if _T is ZENER_FEED:
            _v = (_v[0], tuple(_rn(r) for r in _v[1]))
        elif _T is FET_VGS and _v[0] == "zener":
            _v = (_v[0], _rn(_v[1])) + _v[2:]
        _T["brain_board"][_rn(_k)] = _v
# SAI source terminators (manual review M20, 2026-11-30): one STM32H743 pin's worth of current at most
RES_MODEL["brain_board"].update({r: ("i", 0.025, "in series with one H743 I/O: 25 mA is the pin's absolute "
                                                 "maximum output current (DS12110 Table 15), 21 mW in 33R")
                                 for r in ("R332", "R333")})
RES_MODEL["brain_board"].update({r: ("i", 0.016, "in series with one CM5 GPIO: 16 mA is the pad's largest "
                                               "drive setting (RP1 / BCM2712 GPIO, CM5 datasheet), 8 mW in 33R")
                                 for r in ("R325", "R326")})
RES_MODEL["brain_board"]["FB1"] = ("i", 0.12, "the isolated 9 V filter resistor: U30's whole 111 mA rating "
                                              "(YLPTEC p.1) through it, 32 mW in 2R2")
CAP_ACROSS["brain_board"].pop("C254", None)    # brain C54: U7's bootstrap, U7 is gone
# the service port's ideal diode (brain_board._service_port): the panel ports' pattern
FET_VGS["brain_board"]["Q8"] = FET_VGS["output_power"]["Q6"]
CAP_ACROSS["brain_board"]["C67"] = CAP_ACROSS["output_power"]["C85"]
# no brain leads (J10 / J12) on the merged board; L1 carries every logic 5 V now -- brain_board's
# U5 sum: optical 1.8 + H743 0.58 + isolated audio 0.3 + transceivers / arm switches ~0.45
CURRENTS["brain_board"] = ([c for c in CURRENTS["brain_board"] if c[0] not in ("J10", "J12", "L1")]
                            + [("L1", None, 3.1, "the ONE logic 5 V buck's output, merged: optical "
                                "1.8 A + the H743 0.58 + isolated audio 0.3 + the brain's 3.3 V / arm "
                                "loads ~0.45 (brain_board U5)")])
# THE ISOLATED AUDIO DOMAIN (brain_board._isolation, 2026-11-13): its rails were renamed
# (+5V -> +5V_A, +3V3 -> +3V3_A) and now come from U30 (B0509S 5 -> 9 V) -> FB1 -> U31 (LP2985-50)
for _k, _v in list(SEEDS["brain_board"].items()):
    if _v[0] in ("like", "ratio") and _v[1] in ("+5V", "+3V3"):
        SEEDS["brain_board"][_k] = (_v[0], {"+5V": "+5V_A", "+3V3": "+3V3_A"}[_v[1]]) + tuple(_v[2:])
SEEDS["brain_board"].update({
    "ISO9_RAW": ("abs", dict(v=10.8, vt=11.5, why="U30 B0509S-1WR3, an UNREGULATED 9 V module. YLPTEC sheet "
                                                 "(C5369463) p.2: accuracy +-15 % max across the error envelope "
                                                 "at 10-100 % load; p.3: line +-1.2 % per +-10 % in, 0.03 %/C. "
                                                 "Worst 9 x 1.18 = 10.6 V, under the 10.8 / 11.5 kept")),
    "ISO9": ("like", "ISO9_RAW", 0.0, "FB1 from ISO9_RAW"),
    "ISO_LDO_BYP": ("abs", dict(v=1.5, vt=1.5, why="LP2985 BYPASS: its internal ~1.2 V reference node; "
                                                   "1.5 V an assumed bound")),
    "+5V_A": ("abs", dict(v=5.0 * 1.04, vt=5.0 * 1.04 * 1.03,
                          why="U31 LP2985-50 (C74511), non-A grade: +-4 % at 1-150 mA over -40..125 C "
                              "(SLVS522O p.5 s6.5); +3 % transient")),
    # VIN_BRAIN is 4 mR (R112) behind VIN_BUS on this board, so the port clamps D11 / D15 bound it.
    # The brain's BRAIN_VIN (SMF24A at the R1 leads, 37.4 V) does not apply here, and D201 (SMF24A,
    # VBR from 26.7 V) only shares that clamp. Brain manual review M5, 2026-11-29: L202 FXL0630's
    # VW max is 30 V, and the -MV75 part is not stocked.
    "VIN_BRAIN": ("abs", dict(PORT_VIN, why="R112 (4 mR) behind VIN_BUS: " + PORT_VIN["why"])),
    "+3V3_HUB": ("like", "+3V3D", 0.0, "U45 TPS22918 load switch: passes +3V3D to the hub while CM5_3V3 is up"),
    "+3V3_A": ("ldo", "U6", "AP2112K-3.3 from +5V_A: 3.3 V +1.5 %; +3 % transient"),
    **{n: ("like", "+3V3_A", 0.0, "an isolator's audio-side output / input at its +3V3_A VCC2")
       for n in ("I2S_CK_ISO", "I2S_MCK_ISO", "I2S_WS_ISO", "I2S_SDI_ISO", "I2S_SDO_ISO",
                 "POT_SCK_ISO", "POT_SDI_ISO", "POT_CS_ISO", "JACK_MODE_ISO")},
    "+24V_RIB": ("like", "+24V", 0.0, "F204 (PPTC) from +24V, out on the connector ribbon"),
    # USB-C connector side of the common-mode chokes FL1-FL4: the same levels as the board side
    "PA_VBUS_J": ("like", "PA_VBUS", 0.0, "FL1's connector side of PA_VBUS"),
    "PB_VBUS_J": ("like", "PB_VBUS", 0.0, "FL2's connector side of PB_VBUS"),
    **{n: ("abs", dict(v=0.3, vt=1.0, why="the USB-C ground return on the connector side of the "
                                          "CMC: GND plus the choke's IR drop at 5 A; 1 V a "
                                          "ground-bounce bound (assumed)"))
       for n in ("PA_GND_J", "PB_GND_J")},
    **{n: SEEDS["brain_board"]["USBA_DP"] for n in ("USBA_DP_J", "USBA_DM_J", "USBB_DP_J", "USBB_DM_J")},
    # bus B AT THE SWITCHES (lead, 2026-11-14): D219 / D220 (PESD2USB5UX) sit on U209 / U210's arm
    # pins, so an ESD hit reaches them as that clamp's residue, not the arms' ESD5B5.0 breakdown
    **{n: ("abs", dict(v=5.0, vt=5.0, why="bus B with D219 / D220 (PESD2USB5UX) at the switch pins: steady "
                                          "5 V (CAN_B's conservative figure; the nodes are 3.3 V SN65HVD230s); "
                                          "an IEC 8 kV hit is held to 4.32 V by 30 ns (Fig. 10) and 3.3 V at "
                                          "8 A TLP, under the steady figure -- so transient = steady. Its 7.2-11 V "
                                          "trigger is a slow-source figure, and no conductor in the arm cable "
                                          "is above 5 V short of the declared fault"))
       for n in ("CANB_H", "CANB_L", "PED_H", "PED_L", "LEV_H", "LEV_L")},
    # bus A AT ITS SWITCH (bronner, 2026-11-26): brain.py's D22 (D222, PESD2USB5UX) sits on U13's
    # (U213's) ribbon-side pins exactly as D219 / D220 do on bus B. CAN_A's 32 V transient is the
    # NUP2105L's breakdown on motor_ctrl's SERVO42D trunk, a part the merged board does not carry:
    # here bus A ends at the connector board over CONN_RIBBON (ways 3 / 4; check_ways keeps every
    # V24 / V24L way off a signal's neighbours), so a hit reaches U213 as D222's residue. The
    # 24 V conductor in the same cable stays as the declared FAULT level.
    **{n: ("abs", dict(v=5.0, vt=5.0, vf=V24_STEADY,
                       why="bus A with D222 (PESD2USB5UX) at U213's pins: steady 5 V (a 5 V transceiver's "
                           "dominant level, as CAN_A); an IEC 8 kV hit is held to 4.32 V by 30 ns (Fig. 10) and "
                           "3.3 V at 8 A TLP, under the steady figure -- transient = steady; FAULT = a 24 V way of "
                           "CONN_RIBBON shorted on (none is beside ways 3 / 4)"))
       for n in ("CANA_H", "CANA_L", "CANA_T_H", "CANA_T_L")},
    # THE SERVICE PORT AND FLASH MODE (brain_board._service_port, 2026-11-17)
    "SVC_VBUS": ("abs", dict(v=5.5, vt=10.3, why="the service port's VBUS: a PC's 5 V (USB 2.0 / Type-C 5.5 V max) "
                                                "or our own V5_PRE through U36 (TPS259470A eFuse); transient = D25 "
                                                "(SMF6.0A) at 10.3 V")),
    "SVC_VBUS_DET": ("ratio", "SVC_VBUS", 95.0 / (887.0 + 95.0), "R41 into the TUSB321's 95 k pull-down"),
    "SVC_VCAP": ("like", "SVC_VBUS", 13.9, "LM74700 charge pump: VCAP - ANODE turns off at 13.9 V max"),
    "SVC_ORGATE": ("like", "SVC_VBUS", 13.9, "LM74700 GATE: from VCAP, at most ANODE + 13.9 V"),
    "SVC_ILIM": ("abs", dict(v=2.0, vt=2.0, why="U36 TPS259470 ILM: current-monitor output into R43, driven by "
                                               "the part ('Internally Limited', SLVSFC9 s6.1); 2 V an assumed "
                                               "bound, as U221's U21_ILM")),
    "SVC_EN": ("ratio", "V5_PRE", 56.0 / 156.0, "R64 / R65 off V5_PRE into U36 EN/UVLO (Q20 pulls it low)"),
    **{n: ("like", "V5_PRE", 0.0, "service CC: our Rp / VCONN from U35's VDD (V5_PRE); against a PC's Rp "
                                  "the node sits at Rd's ~0.4-2 V")
       for n in ("SVC_CC1", "SVC_CC2")},
    **{n: ("abs", dict(v=3.6, vt=3.6, vf=5.5, why="USB 2.0 data on the service port; FAULT = a cable's VBUS "
                                                 "onto a data way"))
       for n in ("SVC_DP", "SVC_DM", "HUB2_DP", "HUB2_DM")},
    # U46 (2026-11-30) splits the CM5's OTG pair: the lane J202 -> U46 and the legs to U17 and U38.
    # All three are on-board; a cable's VBUS reaches GADP through U17 or GADS through U38 only as a
    # fault, the same 5.5 V the ports' own pairs are judged on
    **{n: ("abs", dict(v=3.6, vt=3.6, vf=5.5, why="USB 2.0 data, the CM5's OTG pair behind U46 (VOH 3.6 V max, "
                                                 "USB 2.0 7.1.1); FAULT = a cable's VBUS onto a data way, "
                                                 "through U17 / U38"))
       for n in ("GADGET_DP", "GADGET_DM", "GADP_DP", "GADP_DM", "GADS_DP", "GADS_DM")},
    **{n: ("like", "+3V3D", 0.0, "U39 (on +3V3D) and its outputs' loads") for n in ("FLASH_MODE", "FLASH_EN_D")},
    # THE BUS A FLASH LANE AND THE +24V OVP (brain.py, 2026-11-24): U214 decodes one flash target
    # at a time onto the TS3USB221As' S pins; R239 / R245 put a fraction of +24V on U215 INB-
    **{n: ("like", "+3V3D", 0.0, "U214 (SN74LVC1G139, on +3V3D) outputs into U209 / U210 / U213 S")
       for n in ("FLSEL_PED_N", "FLSEL_LEV_N", "FLSEL_MOT_N")},
    "OVP_SENSE": ("ratio", "+24V", (10.0 * 1.001) / (649.0 * 0.999 + 10.0 * 1.001),
                  "R239 / R245 (649k / 10k, 0.1 %) into U215 INB-, at the divider's high-side worst case"),
    **{n: ("like", "+3V3D", 0.0, "the CH334P's crystal pins, on its +3V3D") for n in ("HUB_XI", "HUB_XO")},
    # the H743's second link (2026-12-07): U1 PB14 / PB15 to the hub's DS3, board copper only -- no
    # connector and no cable on it, so no VBUS fault reaches it
    **{n: ("abs", dict(v=3.6, vt=3.6, why="USB 2.0 full-speed data between U1 (OTG_HS's own transceiver) and the "
                                         "hub's DS3 (VOH 3.6 V max, USB 2.0 7.1.1); on-board only, no cable"))
       for n in ("MCU2_DP", "MCU2_DM")},
    "V5_ISO": ("like", "V5_PRE", 0.0, "behind U42, the audio supply's switch"),
    "RELAY_COIL": ("like", "V5_PRE", 1.25, "coil turn-off: V5_PRE (the coil is on the charger side) plus "
                                           "D4's forward drop (1.25 V max)"),
})
# the audio domain's rails were renamed when it was isolated (brain_board._isolation)
_ALIAS = {"+5V": "+5V_A", "+3V3": "+3V3_A"}


def _alias_fn(f):
    return f if not callable(f) else (lambda L, R, _f=f: _f(lambda n: L(_ALIAS.get(n, n)), R))


for _T in (RES_MODEL, CAP_ACROSS, FET_VGS):
    _T["brain_board"] = {k: tuple(_alias_fn(x) for x in v) for k, v in _T["brain_board"].items()}


# ── THE CONNECTOR BOARD (lead, 2026-11-14): passive, everything it carries comes down the
# ribbon from the brain board (harness.CONN_RIBBON), so its nets are the brain board's
SEEDS["connector_board"] = {
    # R1 ACTIVE (2026-11-30): ten TMC2209 and a CH32V203 here. The brain makes this 24 V itself
    # (its boost, brain.V24_STACK), so the levels are the stack's: regulation + overshoot 25.37 V
    # steady, and nothing over the on-board clamp's 27.77 V (TL431B + Q1 into 10 ohm) -- taken
    # as the stack's own 28 V ceiling. FAULT = the brain's D3 at its surge figure.
    "+24V": ("abs", dict(v=25.37, vt=28.0, vf=V24_CLAMP,
                         why="the brain's boost: regulation + overshoot 25.37 V (brain.V24_STACK), its OVP at 26.05-26.68 V, "
                             "and this board's active clamp at 27.20-27.77 V -- 28 V is the stack's ceiling at a driver; "
                             "FAULT = the brain's rail TVS at its surge figure")),
    "+24V_LED": ("from", "brain_board", "+24V_LED", "the lights' fused 24 V"),
    "+5V_PED": ("from", "brain_board", "+5V_BUSB_PED", "the pedal arm's 5 V, behind U206"),
    "+5V_LEV": ("from", "brain_board", "+5V_BUSB_LEV", "the lever arm's 5 V, behind U211"),
    "CANA_H": ("from", "brain_board", "CANA_H", "bus A"), "CANA_L": ("from", "brain_board", "CANA_L", "bus A"),
    # the arms' own ESD5B5.0 (D2-D5) sit here, at the connectors: their breakdown is this side's bound
    "PED_H": ("abs", CAN_B), "PED_L": ("abs", CAN_B), "LEV_H": ("abs", CAN_B), "LEV_L": ("abs", CAN_B),
    **{n: ("from", "brain_board", n, "a lighting SPI line, down the ribbon")
       for n in ("SCK", "SDT", "SCK_FOOT", "SDT_FOOT")},
    "+3V3": ("buck", "U2", "R1", "R2", "LMR16006: VFB max x (1 + top/bot), 1 % resistors; "
                                       "+5 % load-release overshoot as the transient"),
    "+3V3_CAN": ("like", "+3V3", 0.0, "the transceiver's 3V3: +3V3 through Q3"),
    "BUCK_SW": ("like", "+24V", 0.0, "buck switch node: VIN while the high side is on"),
    "BUCK_CB": ("like", "+24V", 7.0, "bootstrap: SW plus the LMR16006's 7 V"),
    # U5 joins the pair to PB6 / PB7 only with S low, which is USB mode (the lever board's circuit)
    "USB_DP": ("abs", dict(v=3.6, vt=3.6, vf=5.0, why="USBFS D+ through U5 (VOH 3.6 V max, USB 2.0 7.1.1), joined only in USB "
                                                    "mode; 5 V only with a ribbon fault")),
    "USB_DM": ("abs", dict(v=3.6, vt=3.6, vf=5.0, why="USBFS D- through U5, joined only in USB mode; 5 V only with a ribbon fault")),
    # the clamp (connector_board.py, THE 28 V CLAMP)
    "CLAMP_DIV": ("ratio", "+24V", 499.0 / (10000.0 + 998.0), "the clamp divider's lower tap: R33 of R31 + R32 + R33"),
    "CLAMP_K": ("ratio", "+24V", 36.0 / 136.0, "U3's cathode, behind the cascode Q5: under Q5's gate (R47 of R40 + R47)"),
    "CLAMP_KD": ("like", "+24V", 0.0, "Q5's drain: at VM through R34 + R35 while the clamp is off"),
    "CLAMP_GATE": ("like", "+24V", 0.0, "Q1's gate: at VM through R34 while the clamp is off"),
    "CLAMP_DUMP": ("like", "+24V", 0.0, "Q1's drain: VM while the clamp conducts"),
    "CLAMP_DUMP_MID": ("ratio", "+24V", 0.5, "the middle of the 2s2p load"),
    # each driver's own nets (TMC2209 rev 1.03 pp.9-10)
    **{"M%d_%s" % (m, x): ("like", "+24V", 0.0, "a bridge output: VS while its high side is on")
       for m in range(1, 11) for x in ("A1", "A2", "B1", "B2")},
    **{"M%d_%s" % (m, x): ("abs", dict(v=0.4, vt=1.0, why="sense resistor: 0.325 V at full scale (TMC2209 p.52), "
                                                         "a volt allowed for the commutation spike"))
       for m in range(1, 11) for x in ("BRA", "BRB")},
    **{"M%d_5V" % m: ("abs", dict(v=5.25, vt=5.25, why="the driver's own 5VOUT regulator: 4.65-5.25 V (TMC2209 p.74)"))
       for m in range(1, 11)},
    **{"M%d_CPO" % m: ("abs", dict(v=5.25, vt=5.5, why="charge pump driver output: swings ground to 5VOUT (TMC2209 p.9)"))
       for m in range(1, 11)},
    **{"M%d_%s" % (m, x): ("like", "+24V", 5.5, "charge pump: VS plus one 5VOUT (TMC2209 p.9, VCP tied to VS by 100 nF)")
       for m in range(1, 11) for x in ("CPI", "VCP")},
}
# THE NEW INSTRUMENT'S OPTICAL BOARD (elec/optical_board.py, 2026-12-01): no supply of its own.
# Everything arrives on the brain's 20-way ribbon (harness.OPT_RIBBON): 5 V behind the brain's
# current-limited switch, and 3.3 V logic lanes.
SEEDS["optical_board"] = {
    "+5V": ("from", "brain_board", "+5V_OPT", "the ribbon's 5 V, behind the brain's switch U15"),
    "+5V_A": ("like", "+5V", 0.0, "+5V through the filter resistor R64"),
    **{n: ("from", "brain_board", n, "a 3.3 V logic lane on the ribbon")
       for n in ("SAI_SCK", "SAI_FS", "SAI_SD1", "SAI_SD2", "SAI_SD3", "SAI_SD4", "SAI_SD5", "OPT_EMIT",
                 "I2C2_SDA", "I2C2_SCL")},
    "+3V3D": ("ldo", "U8", "TPS7A2033: 3.3 V +1.5 %; +3 % transient"),
    "+3V3A": ("ldo", "U9", "TPS7A2033: 3.3 V +1.5 %; +3 % transient"),
    # the emitter rail: an adjustable LDO steered by the DAC. 0.8 V x (1 + 30k/8k2 + 30k/27k) =
    # 4.62 V with the DAC at zero; reference +1 % and the 1 % resistors at their worst, 4.74 V.
    # Transient: +3 %. FAULT: the pass device shorted hands on +5V.
    "V_LED": ("abs", dict(v=4.74, vt=4.88, vf=5.43,
                          why="AP7361C adjustable: 0.8 V x (1 + 30k/8k2 + 30k/27k) = 4.62 V with the DAC at zero; "
                              "4.74 V with the reference +1 % and the 1 % resistors at their worst; +3 % transient; "
                              "FAULT = the pass device shorted: +5V")),
    "LED_ROW": ("like", "V_LED", 0.0, "emitter cathodes: float up to the anode rail when Q1 is off"),
    "LED_ADJ": ("abs", dict(v=0.82, vt=1.54, vf=1.61,
                            why="the regulator's feedback node: 0.8 V in regulation; 1.54 V with V_LED at +5V's 5.17 V "
                                "and the DAC at 3.35 V, through 30k / 27k into 8k2")),
    **{"LED_A%d" % i: ("like", "V_LED", 0.0, "an emitter's anode: V_LED through its ballast") for i in range(1, 11)},
    **{"LED_K%d" % i: ("like", "V_LED", 0.0, "an emitter's cathode: floats up to the anode rail when its switch is off")
       for i in range(1, 11)},
    # the amplifier cells: every node sits between +3V3A and ground (the photodiode's anode is ground,
    # the summing node is held at MID, the drain's FET hangs from +3V3A)
    **{"%s_%d%s" % (n, i, sd): ("like", "+3V3A", 0.0, why) for i in range(1, 11) for sd in "AB" for n, why in (
        ("TIA_IN", "summing node: held at MID by the amplifier, bounded by its +3V3A supply"),
        ("DRAIN_G", "sunlight drain's gate: 0.6 of the amplifier's output"),
        ("DRAIN_S", "sunlight drain's source: a follower from +3V3A"))},
}

_RIB5 = ("Single fault, the ribbon's: its 5 V way onto a logic lane (a crushed or mis-crimped IDC ribbon). The "
         "brain's own end carries the same finding; the ribbon is fitted once, inside the instrument.")
REVIEW_NOTES["optical_board"] = {
    **{("U%d" % u, "FAULT"): _RIB5 for u in range(14, 19)},
    ("R36", "FAULT"): _RIB5 + " Here it is the emitter gate's lane, across the 100 ohm gate resistor.",
    **{("R%d" % i, "FAULT"): "Single fault: the emitter rail regulator's pass device shorted, +5V on the rail. 0.6 W in a "
                             "0.5 W ballast and 84 mA in a 100 mA emitter, only while the row is on."
       for i in range(1, 11)},
}
RES_MODEL["optical_board"] = {
    "R64": ("i", 0.175, "both 3.3 V regulators' input: five converters at 23 mA, the amplifiers, the sunlight drains in "
                        "full sun and the logic (optical_board.py power_paths)"),
    "R36": ("i", lambda L, R: L("LED_GATE")["v"] / (R("R36") + R("R38")), "gate series: only R38's pull-down current"),
    "R42": ("i", 0.001, "MID reference: the photodiodes' microamps; 1 mA allowed"),
}

FET_VGS["connector_board"] = {
    "Q1": ("div", "+24V", "R34", "R35", "gate divider: Vgs = -VM x R34/(R34+R35) with the cascode fully on"),
    "Q5": ("fixed", 37.61 * 36.0 / 136.0, "gate on R40 / R47 from VM, source at U3's cathode (above ground): "
                                          "Vgs is under the gate's own level, entered at the rail's FAULT figure"),
}
CAP_ACROSS["connector_board"] = {
    "C9": ("fixed", 7.0, "bootstrap: CB-SW, held by the LMR16006 (abs max 7 V)"),
    **{"C%d" % (100 + 10 * m + 3): ("fixed", 5.5, "VCP to VS: one charge-pump step, the driver's 5VOUT (TMC2209 p.9)")
       for m in range(1, 11)},
    **{"C%d" % (100 + 10 * m + 2): ("fixed", 28.0, "CPO to CPI, the flying capacitor: one VS (TMC2209 p.9 asks 50 V for it)")
       for m in range(1, 11)},
}
RES_MODEL["connector_board"] = {
    "R4": ("v", lambda L, R: PARTS["C22433320"]["vod_max"], "bus A termination, switched in by U5 in CAN mode: TCAN3413 "
                                                         "dominant VOD max 3 V, 100 % dominant"),
    "R31": ("v", lambda L, R: L("+24V")["v"] - 2.48, "clamp divider top: VM less U3's 2.495 V reference, always on"),
    **{r: ("i", lambda L, R: L("+24V")["v"] / (R("R31") + R("R32") + R("R33")), "the clamp divider's lower leg: the string's "
                                                                                 "own current, 2.3 mA") for r in ("R32", "R33")},
    "R34": ("v", 4.5, "Q1's gate-source resistor: while the clamp regulates, Vgs is what 2.8 A needs -- under 4.5 V "
                      "(SQD50P06-15L transfer curve); the divider's full 0.4 x VM is only reached far over the clamp"),
    "R35": ("i", 4.5 / 1000.0, "in series with R34: its current, 4.5 mA while the clamp regulates"),
    **{"R%d" % (100 + 10 * m + k): ("i", 1.77, "coil sense: the driver's full-scale 1.77 A RMS (0.325 V / 0.13 ohm "
                                               "with the 20 mohm inside, TMC2209 p.52), every step of the wave")
       for m in range(1, 11) for k in (0, 1)},
    **{r: ("i", 0.001, "the clamp's load: no current below 27.2 V, and regulation tops out at 25.37 V (brain.V24_STACK); "
                       "a stop's pulse is 0.65 J in 25 ms a resistor (connector_board.py open item, CRCW-HP pulse curve)")
       for r in ("R36", "R37", "R38", "R39")},
}
CODE_FALLBACK["connector_board"] = {
    # J1: PZ1.27-2x15P ZZ has no LCSC code yet: its stocked 2 x 8 sibling, as brain_board's J240
    ("A127M05-0B30P51-H10A40", "PinHeader_2x15_P1.27mm_Vertical_SMD"): "C41427104",
}
CODE_FALLBACK["brain_board"] = {
    # J240, the connector ribbon (harness.CONN_RIBBON): no LCSC code yet; rated as its stocked
    # 2 x 8 sibling, the same HX PZ1.27 family and contacts (as J4 above)
    ("A127M05-0B30P51-H10A40", "PinHeader_2x15_P1.27mm_Vertical_SMD"): "C41427104",
    # J4, the optical ribbon: PZ1.27-2x10P ZZ has no LCSC code yet (brain_board open item);
    # rated as its stocked 2 x 8 sibling, the same HX PZ1.27 family and contacts
    ("PZ1.27-2x10P TP", "PinHeader_2x10_P1.27mm_Vertical_SMD"): "C41376042",
}


# ── netlist + BOM ─────────────────────────────────────────────────────────────────────────
def load_board(elec, board):
    s = io.open(os.path.join(elec, "out", board + ".net"), encoding="utf-8").read()
    comps = {}
    for blk in s[s.index("(components"):s.index("(nets")].split("(comp\n")[1:]:
        ref = re.search(r'\(ref "([^"]+)"', blk).group(1)
        val = re.search(r'\(value "([^"]*)"', blk).group(1)
        fp = re.search(r'\(footprint "([^"]*)"', blk)
        de = re.search(r'\(description "([^"]*)"', blk)
        comps[ref] = dict(value=val, fp=fp.group(1).split(":")[-1] if fp else "",
                          desc=de.group(1) if de else "", pins={}, code=None)
    nets = {}
    for blk in s[s.index("(nets"):].split("(net\n")[1:]:
        name = re.search(r'\(name "([^"]*)"', blk).group(1)
        nodes = re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"\)', blk)
        nets[name] = nodes
        for r, p in nodes:
            comps[r]["pins"][p] = name
    # Which LCSC code each part is ordered as: fab.py's two tables, the ones the fab BOM is
    # itself written from -- so a part changed in a generator is judged as the new part
    # straight away, not after the package has been rebuilt. The BOM on disk is read only
    # for a part the tables do not name (and for another worktree's elec/, as it stands).
    import fab
    for c in comps.values():
        c["code"] = fab.LCSC.get(c["value"]) or fab.PASSIVES.get((c["value"], "Capacitor_SMD:" + c["fp"]))             or fab.PASSIVES.get((c["value"], "Resistor_SMD:" + c["fp"])) or fab.PASSIVES.get((c["value"], c["fp"]))
        c["code"] = c["code"] or CODE_FALLBACK.get(board, {}).get((c["value"], c["fp"]))
    bom = os.path.join(elec, "out", "fab", board, board + "-bom.csv")
    if os.path.exists(bom):
        for row in list(csv.reader(io.open(bom, encoding="utf-8")))[1:]:
            for r in row[1].split(","):
                if r.strip() in comps and not comps[r.strip()]["code"]:
                    comps[r.strip()]["code"] = row[3].strip()
    return comps, nets


def part_of(c):
    return PARTS.get(c["code"]) if c["code"] else None


def kind_of(ref, c):
    p = part_of(c)
    if p:
        return p["kind"]
    if ref.startswith("TP"):
        return "tp"
    if ref.startswith("JP") or is_net_tie(ref):
        return "jumper"                     # a net tie is copper between two nets, like a closed jumper
    return "unknown"


_MULT = {"R": 1.0, "k": 1e3, "K": 1e3, "M": 1e6}


def ohms(ref, c):
    p = part_of(c)
    if p and p.get("ohm") is not None:
        return p["ohm"]
    m = re.match(r"^(\d+)([RkKM])(\d*)", c["value"])
    if m:
        return float(m.group(1) + "." + (m.group(3) or "0")) * _MULT[m.group(2)]
    return None


PASS2 = ("res", "fuse", "bead", "ind")


class Board:
    def __init__(self, elec, name, done):
        self.name = name
        self.comps, self.nets = load_board(elec, name)
        self.done = done                  # boards already resolved, for ("from", ...)
        self.L = {}                       # net -> level dict
        self.unresolved = []
        self.rows = []                    # per-pin rows
        self.finds = []                   # (severity, ref, text)
        self.resolve()

    # -- levels ----------------------------------------------------------------------------
    def R(self, ref):
        return ohms(ref, self.comps[ref])

    def lvl(self, net):
        return self.L[net]

    @staticmethod
    def mk(lo=0.0, v=0.0, vt=None, vf=None, why="", nc=False):
        vt = v if vt is None else max(vt, v)
        vf = vt if vf is None else max(vf, vt)
        return dict(lo=lo, v=v, vt=vt, vf=vf, why=why, nc=nc)

    def from_spec(self, spec):
        """A level dict, or None if it leans on a net not resolved yet."""
        kind = spec[0]
        extra = spec[-1] if isinstance(spec[-1], dict) and kind != "abs" else {}
        why = spec[-2] if extra else spec[-1]
        if kind == "abs":
            d = dict(spec[1])
            return self.mk(**d)
        if kind == "from":
            src = self.done[spec[1]].L[spec[2]]
            return self.mk(lo=src["lo"], v=src["v"], vt=src["vt"], vf=src["vf"],
                           why="%s [%s.%s: %s]" % (spec[3], spec[1], spec[2], src["why"]))
        if kind == "like":
            if spec[1] not in self.L:
                return None
            s, dv = self.L[spec[1]], spec[2]
            return self.mk(lo=0.0, v=s["v"] + dv, vt=s["vt"] + dv,
                           vf=max(s["vf"] + dv, extra.get("vf", 0.0)), why=why + " [= %s%+g]" % (spec[1], dv))
        if kind == "ratio":
            if spec[1] not in self.L:
                return None
            s, k = self.L[spec[1]], spec[2]
            return self.mk(v=s["v"] * k, vt=s["vt"] * k, vf=s["vf"] * k, why=why)
        if kind == "buck":
            ic = part_of(self.comps[spec[1]])
            v = ic["vfb_max"] * (1 + self.R(spec[2]) * 1.01 / (self.R(spec[3]) * 0.99))
            return self.mk(v=v, vt=v * 1.05, vf=extra.get("vf"),
                           why="%s: %.3f V x (1 + %s/%s) -> %.2f V max" % (why, ic["vfb_max"], spec[2], spec[3], v))
        if kind == "ldo":
            ic = part_of(self.comps[spec[1]])
            v = ic["vout"] * (1 + ic["vout_tol"])
            return self.mk(v=v, vt=v * 1.03, why=spec[2])
        raise ValueError(spec)

    def pinspec(self, ref, pin):
        """(spec dict or None, part) for an IC-like pin, with the default and supply rule applied."""
        c = self.comps[ref]
        p = part_of(c)
        if not p or p["kind"] != "ic":
            return None, p
        ps = p["pins"].get(pin)
        if ps is None and "default" in p:
            net = c["pins"].get(pin)
            supnets = {c["pins"].get(sp) for sp in p.get("supply", {}).values()}
            if net in GNDS:
                ps = {"n": "VSS", "gnd": True}
            elif net in supnets:
                ps = {"n": "VDD", "max": p["supply_max"], "rec": p.get("supply_rec")}
            else:
                ps = p["default"]
        return ps, p

    def supply_net(self, ref, name):
        c = self.comps[ref]
        p = part_of(c)
        pin = p.get("supply", {}).get(name)
        return c["pins"].get(pin) if pin else None

    def pass_groups(self, ref):
        p = part_of(self.comps[ref])
        if p and p.get("pass"):
            return p["pass"]
        # a net tie (NT, the Kelvin sense ties of 2026-11-20) is copper: both nets are one level.
        # Unjoined, PA_VCC_K read 0 V and U13.23's "VCC+4" rating came out 4 V -- a false A16 FAIL
        if ref.startswith("JP") or is_net_tie(ref):
            return [sorted(self.comps[ref]["pins"])]
        return []

    def try_auto(self, net, strict):
        nodes = self.nets[net]
        cands, unknown, strong, driven = [], False, False, False
        res_gnd, res_other = [], collections.defaultdict(list)

        soft = []                          # levels that only arrive through a resistor

        def see(other, how, resistive=False):
            nonlocal unknown
            if other in self.L:
                cands.append((self.L[other], how))
                if resistive:
                    soft.append(self.L[other])
            else:
                unknown = True

        for ref, pin in nodes:
            c = self.comps[ref]
            k = kind_of(ref, c)
            if k in PASS2 and len(c["pins"]) == 2:
                other = [n for p_, n in c["pins"].items() if p_ != pin][0]
                if other == net:
                    continue
                if other in GNDS:
                    if k == "res":
                        res_gnd.append(self.R(ref))
                    continue
                if k == "res":
                    res_other[other].append(self.R(ref))
                else:
                    strong = True
                see(other, "through " + ref, k == "res")
            for grp in self.pass_groups(ref):
                if pin in grp:
                    strong = True
                    for q in grp:
                        other = c["pins"].get(q)
                        if q != pin and other and other != net and other not in GNDS:
                            see(other, "through " + ref)
            if k == "ic":
                ps, part = self.pinspec(ref, pin)
                if ps is None:
                    continue
                if "internal" in ps:
                    v = ps["internal"]
                    cands.append((self.mk(lo=min(v, 0.0), v=max(v, 0.0),
                                          why="generated inside %s (%s)" % (ref, ps["n"])), ref))
                    strong = True
                if ps.get("boot"):
                    swn = self.supply_net(ref, "SW")
                    off = float(str(ps["max"]).split("+")[1])
                    if swn in self.L:
                        s = self.L[swn]
                        cands.append((self.mk(v=s["v"] + off, vt=s["vt"] + off,
                                              why="bootstrap: %s + %g V, held by %s" % (swn, off, ref)), ref))
                    else:
                        unknown = True
                    strong = True
                sup = ps.get("drv")
                if not sup and ps.get("ac_in"):
                    sup = re.match(r"[A-Za-z0-9_.]+", str(ps["max"])).group(0)
                if sup:
                    sn = self.supply_net(ref, sup)
                    if sn in self.L:
                        s = self.L[sn]
                        cands.append((self.mk(v=s["v"], vt=s["vt"], vf=s["vf"],
                                              why="%s.%s (%s) can reach its supply %s" % (ref, pin, ps["n"], sn)), ref))
                    else:
                        unknown = True
                    if not ps.get("weak") and not ps.get("ac_in"):
                        strong = True
                        driven = True
        if len(nodes) == 1 and not cands:
            return self.mk(why="not connected", nc=True)
        if res_gnd and len(res_other) == 1 and not strong:
            x = list(res_other)[0]
            if x in self.L:
                rg = 1 / sum(1 / r for r in res_gnd)
                rx = 1 / sum(1 / r for r in res_other[x])
                k = rg / (rg + rx)
                s = self.L[x]
                lv = self.mk(v=s["v"] * k, vt=s["vt"] * k, vf=s["vf"] * k,
                             why="divider off %s: x %.4f" % (x, k))
                lv["rsrc"] = rx
                return lv
            if strict:
                return None
        if unknown and strict:
            return None
        if cands:
            return self.mk(lo=0.0,
                           v=max(c_[0]["v"] for c_ in cands), vt=max(c_[0]["vt"] for c_ in cands),
                           # a FAULT level reaching a DRIVEN net through a resistor is the resistor's
                           # problem (its dissipation is judged), not the net's: the driver holds it
                           vf=max((c_[0]["vt"] if (driven and any(c_[0] is s_ for s_ in soft)) else c_[0]["vf"])
                                  for c_ in cands),
                           why="; ".join(sorted({"%s" % (c_[0]["why"] if c_[1] == "" else
                                                         ("%s" % c_[1] if str(c_[1]).startswith("through") else c_[0]["why"]))
                                                 for c_ in cands}))[:160])
        if res_gnd:
            return self.mk(why="pulled to ground")
        return None

    def resolve(self):
        for g in GNDS:
            if g in self.nets:
                self.L[g] = self.mk(why="ground")
        seeds = dict(SEEDS.get(self.name, {}))
        for net, nodes in self.nets.items():            # pin-pattern seeds
            if net in seeds or net in self.L:
                continue
            for rre, pre, spec in PIN_SEEDS.get(self.name, []):
                if any(re.match(rre, r) and re.match(pre, p) for r, p in nodes):
                    seeds[net] = spec
        for net in seeds:
            if net not in self.nets:
                raise SystemExit("%s: seeded net %s is not in the netlist -- the board changed" % (self.name, net))
        todo = [n for n in self.nets if n not in self.L]
        while todo:
            progress = False
            for strict in (True, False):
                for net in list(todo):
                    lv = self.from_spec(seeds[net]) if net in seeds else self.try_auto(net, strict)
                    if lv is not None:
                        self.L[net] = lv
                        todo.remove(net)
                        progress = True
                        if not strict:
                            break
                if progress:
                    break
            if not progress:
                break
        for net in todo:
            self.unresolved.append(net)
            self.L[net] = self.mk(why="UNRESOLVED: nothing in the netlist sets this net")
            self.L[net]["unres"] = True

    # -- judging ---------------------------------------------------------------------------
    def expr(self, ref, e, field=None):
        """(limit at steady, at transient, at fault). A limit written against the IC's own
        supply ("VIN+0.3") moves with that supply, so each level is judged against its own."""
        if e is None:
            return None
        if isinstance(e, (int, float)):
            return (e, e, e)
        m = re.fullmatch(r"([A-Za-z0-9_.]+)\+([\d.]+)", e)
        s = self.L[self.supply_net(ref, m.group(1))]
        off = float(m.group(2))
        return (s["v"] + off, s["vt"] + off, s["vf"] + off)

    @staticmethod
    def judge(v, vt, vf, mx, rec=None, lo=0.0, mn=None):
        m0, m1, m2 = mx if isinstance(mx, tuple) else (mx, mx, mx)
        if v > m0 + EPS:
            return "FAIL"
        if vt > m1 + EPS:
            return "SUSPECT"
        if rec is not None and v > rec + EPS:
            return "SUSPECT"
        if mn is not None and lo < mn - EPS:
            return "SUSPECT"
        if vf > m2 + EPS:
            return "FAULT"
        return "OK"

    def row(self, ref, pin, name, net, v, vt, vf, rating, rkind, verdict, note="", margin=None):
        c = self.comps[ref]
        p = part_of(c)
        if margin is None and isinstance(rating, (int, float)) and vt is not None:
            margin = rating - vt
        self.rows.append(dict(
            board=self.name, ref=ref, pin=pin, name=name, net=net, v=v, vt=vt, vf=vf,
            rating=rating, rkind=rkind, verdict=verdict, note=note, margin=margin,
            two=(p or {}).get("kind") in ("cap", "res", "diode", "tvs", "zener", "led", "pd"),
            code=c["code"] or "", mpn=(p or {}).get("mpn", c["value"]),
            src=(p or {}).get("src", "no LCSC code / no rating applies")))

    def find(self, sev, ref, text):
        self.finds.append((sev, ref, text))

    def across(self, ref):
        """(v, vt, vf, how) across a two-terminal part."""
        c = self.comps[ref]
        (p1, n1), (p2, n2) = sorted(c["pins"].items())[:2]
        a, b = self.L[n1], self.L[n2]
        ov = CAP_ACROSS.get(self.name, {}).get(ref)
        if ov:
            if ov[0] == "fixed":
                return ov[1], ov[1], ov[1], ov[2]
            if ov[0] == "div":
                k = self.R(ov[2]) / (self.R(ov[2]) + self.R(ov[3]))
                s = self.L[ov[1]]
                return s["v"] * k, s["vt"] * k, s["vf"] * k, ov[4]
        if n1 in GNDS or n2 in GNDS:
            s = b if n1 in GNDS else a
            return max(s["v"], -s["lo"]), max(s["vt"], -s["lo"]), max(s["vf"], -s["lo"]), "to ground"
        f = lambda k: max(a[k] - b["lo"], b[k] - a["lo"])
        return f("v"), f("vt"), f("vf"), "bound: one end at its highest, the other at its lowest"

    def check(self):
        for ref in sorted(self.comps, key=lambda r: (re.sub(r"\d.*", "", r), int(re.sub(r"\D", "", r) or 0), r)):
            c = self.comps[ref]
            k = kind_of(ref, c)
            p = part_of(c)
            getattr(self, "chk_" + k, self.chk_unknown)(ref, c, p)
        self.chk_currents()
        for net in self.unresolved:
            self.find("UNVERIFIED", "-", "net %s is UNRESOLVED (%s): seed it" % (
                net, " ".join("%s.%s" % n for n in self.nets[net])))

    def pins_sorted(self, c):
        return sorted(c["pins"].items(), key=lambda kv: (len(kv[0]), kv[0]))

    def chk_unknown(self, ref, c, p):
        for pin, net in self.pins_sorted(c):
            s = self.L[net]
            sev = "UNVERIFIED" if s["vt"] > 0 else "OK"
            self.row(ref, pin, "", net, s["v"], s["vt"], s["vf"], None, "none", sev,
                     "no rating in voltage_ratings.json for %s (%s)" % (c["code"] or "no LCSC code", c["value"]))
        if any(self.L[n]["vt"] > 0 for n in c["pins"].values()):
            self.find("UNVERIFIED", ref, "%s (%s): no rating entry" % (c["value"], c["code"]))

    def chk_tp(self, ref, c, p):
        for pin, net in self.pins_sorted(c):
            s = self.L[net]
            self.row(ref, pin, "pad", net, s["v"], s["vt"], s["vf"], None, "n/a", "OK", "bare copper")

    chk_jumper = chk_tp

    def chk_xtal(self, ref, c, p):
        for pin, net in self.pins_sorted(c):
            s = self.L[net]
            self.row(ref, pin, "", net, s["v"], s["vt"], s["vf"], None, "n/a", "OK", "no voltage rating applies")

    def chk_cap(self, ref, c, p):
        v, vt, vf, how = self.across(ref)
        rated = p["v"]
        frac = v / rated
        cls2 = p["diel"] in ("X5R", "X7R")
        sev, note = "OK", how
        if v > rated + EPS:
            sev, note = "FAIL", "%.1f V steady across a %g V part" % (v, rated)
        elif vt > rated + EPS:
            sev, note = "SUSPECT", "transient %.1f V across a %g V part" % (vt, rated)
        elif frac > 0.8 or (cls2 and frac > 0.6 and v >= 12):
            sev, note = "SUSPECT", "%.0f %% of rating steady (%s %s %s)" % (frac * 100, p["c"], p["diel"], p["case"])
        elif vf > rated + EPS:
            sev, note = "FAULT", "fault level %.1f V across a %g V part" % (vf, rated)
        if cls2 and frac >= 0.4 and sev == "OK":
            note += "; %s %s at %.0f %% of rating: expect a large DC-bias capacitance loss" % (p["diel"], p["case"], frac * 100)
        for pin, net in self.pins_sorted(c):
            self.row(ref, pin, "across", net, v, vt, vf, rated, "rated V", sev, note)
        if sev != "OK":
            self.find(sev, ref, "%s %s %s %gV (%s) on %s: %s" % (
                p["c"], p["diel"], p["case"], rated, c["code"], "/".join(c["pins"].values()), note))

    def chk_res(self, ref, c, p):
        v, vt, vf, how = self.across(ref)
        r = p["ohm"]
        sev, note = "OK", ""
        model = RES_MODEL.get(self.name, {}).get(ref)
        vt_nets = vt                                    # the fault test below stays on the nets
        if model and model[0] == "v":                   # a declared voltage IS what it sees: a
            val = model[1](self.lvl_fn, self.R) if callable(model[1]) else model[1]   # shunt's
            v = vt = vf = val                           # nets swing 37 V, its element 50 mV
        if vt > p["v"] + EPS:
            sev, note = ("FAIL" if v > p["v"] + EPS else "SUSPECT"), "%.1f V across a %g V element" % (vt, p["v"])
        pw = None
        if r and r > 0:
            bound = v * v / r
            led = self.led_series(ref)
            if led:
                i = led[1]
                pw = i * i * r
                note2 = "LED ballast: %.1f mA at 100 %% duty -> %.0f mW of %.0f mW (%.0f mW at 50 %% duty)" % (
                    i * 1e3, pw * 1e3, p["p"] * 1e3, pw * 500)
            elif model:
                val = model[1](self.lvl_fn, self.R) if callable(model[1]) else model[1]
                pw = (val * val / r) if model[0] == "v" else (val * val * r)
                note2 = "%.1f mW of %.0f mW -- %s" % (pw * 1e3, p["p"] * 1e3, model[2])
            elif bound <= 0.5 * p["p"]:
                pw = bound
                note2 = "<= %.1f mW of %.0f mW (bound: full net swing across it)" % (pw * 1e3, p["p"] * 1e3)
            else:
                note2 = "bound %.0f mW exceeds half the %.0f mW rating and no load model is declared" % (
                    bound * 1e3, p["p"] * 1e3)
                if sev == "OK":
                    sev = "UNVERIFIED"
            if pw is not None:
                if pw > p["p"] + EPS:
                    sev = "FAIL" if not led else "SUSPECT"
                elif pw > 0.8 * p["p"] and sev == "OK":
                    sev = "SUSPECT"
            note = (note + "; " if note else "") + note2
            if sev == "OK" and vf > vt_nets + EPS and (vf * vf / r) > p["p"]:
                sev = "FAULT"
                note += "; under the fault level %.1f V it dissipates up to %.1f W" % (vf, vf * vf / r)
            elif sev == "OK" and vf > p["v"] + EPS:
                sev = "FAULT"
                note += "; the fault level %.1f V is over its %g V element rating" % (vf, p["v"])
        for pin, net in self.pins_sorted(c):
            self.row(ref, pin, "across", net, v, vt, vf, p["v"], "element V", sev, note)
        if sev != "OK":
            self.find(sev, ref, "%s %s %.0f mW (%s) %s-%s: %s" % (
                c["value"], p["case"], p["p"] * 1e3, c["code"], *list(c["pins"].values())[:2], note))

    def lvl_fn(self, net):
        return self.L[net]

    def led_series(self, ref):
        """(led ref, amps) if this resistor feeds exactly one LED from a rail."""
        c = self.comps[ref]
        for pin, net in c["pins"].items():
            others = [(r, q) for r, q in self.nets[net] if r != ref]
            if len(others) == 1 and kind_of(others[0][0], self.comps[others[0][0]]) == "led":
                led = part_of(self.comps[others[0][0]])
                rail = [n for q, n in c["pins"].items() if q != pin][0]
                return others[0][0], (self.L[rail]["v"] - led["vf"]) / self.R(ref)
        return None

    def chk_conn(self, ref, c, p):
        worst = "OK"
        for pin, net in self.pins_sorted(c):
            s = self.L[net]
            if p["v"] is None:
                sev = "UNVERIFIED" if s["vf"] > 0 else "OK"
                self.row(ref, pin, "", net, s["v"], s["vt"], s["vf"], None, "none", sev, "no voltage rating published")
            else:
                pk = p.get("v_peak", p["v"])           # the maker's withstand figure, if it gives one
                sev = self.judge(s["v"], s["vt"], s["vf"], (p["v"], pk, pk))
                self.row(ref, pin, "", net, s["v"], s["vt"], s["vf"], p["v"], "rated V", sev)
            if sev != "OK" and worst == "OK":
                worst = sev
                self.find(sev, ref, "%s (%s) pin %s on %s: %.1f / %.1f / %.1f V (steady/transient/fault) against %s" % (
                    c["value"], c["code"], pin, net, s["v"], s["vt"], s["vf"],
                    ("%g V" % p["v"]) if p["v"] else "no published voltage rating"))

    def chk_fuse(self, ref, c, p):
        for pin, net in self.pins_sorted(c):
            s = self.L[net]
            sev = self.judge(s["v"], s["vt"], s["vf"], p["v"])
            self.row(ref, pin, "", net, s["v"], s["vt"], s["vf"], p["v"], "rated V", sev, "voltage it must interrupt")
            if sev != "OK":
                self.find(sev, ref, "fuse %s on %s: %.1f V against %g V" % (c["value"], net, s["vt"], p["v"]))

    def chk_bead(self, ref, c, p):
        for pin, net in self.pins_sorted(c):
            s = self.L[net]
            self.row(ref, pin, "", net, s["v"], s["vt"], s["vf"], None, "n/a", "OK", "no voltage rating applies; current checked below")

    chk_ind = chk_bead
    chk_cmc = chk_conn       # a common-mode choke: its rated voltage judged as a connector's working voltage

    def chk_switch(self, ref, c, p):
        for pin, net in self.pins_sorted(c):
            s = self.L[net]
            pk = p.get("v_peak", p["v"])               # not switching: its non-switch rating
            sev = self.judge(s["v"], s["vt"], s["vf"], (p["v"], pk, pk))
            self.row(ref, pin, "", net, s["v"], s["vt"], s["vf"], p["v"], "rated V", sev)
            if sev != "OK":
                self.find(sev, ref, "%s on %s: %.1f / %.1f / %.1f V against %g V" % (
                    c["value"], net, s["v"], s["vt"], s["vf"], p["v"]))

    def chk_relay(self, ref, c, p):
        coil = [c["pins"][q] for q in p["coil"]]
        hi = min(self.L[n]["vt"] for n in coil)        # the supply side; the other end is the driver's
        for pin, net in self.pins_sorted(c):
            s = self.L[net]
            if pin in p["coil"]:
                sev = self.judge(hi, hi, hi, p["coil_max"])
                self.row(ref, pin, "coil", net, hi, hi, hi, p["coil_max"], "coil max", sev,
                         "coil sees its supply, %.2f V (the turn-off spike is across the driver, not the coil)" % hi)
            else:
                sev = self.judge(max(s["v"], -s["lo"]), max(s["vt"], -s["lo"]), s["vf"], p["contact_v"])
                self.row(ref, pin, "contact", net, s["v"], s["vt"], s["vf"], p["contact_v"], "switching V", sev)
            if sev != "OK":
                self.find(sev, ref, "relay pin %s on %s: %.1f V" % (pin, net, s["vt"]))

    def k_a(self, c, p):
        inv = {v: k for k, v in p["pins"].items()}
        return c["pins"][inv["K"]], c["pins"][inv["A"]], inv

    def chk_diode(self, ref, c, p):
        kn, an, inv = self.k_a(c, p)
        k, a = self.L[kn], self.L[an]
        v, vt, vf = k["v"] - a["lo"], k["vt"] - a["lo"], k["vf"] - a["lo"]
        sev = self.judge(v, vt, vf, p["vr"])
        note = "reverse voltage, cathode %s to anode %s" % (kn, an)
        if sev == "SUSPECT" and kn in self.L and k["vt"] >= V24_CLAMP - EPS:
            note += "; the rail clamp reaches %g V at about %.1f A of surge" % (p["vr"], tvs_amps_at(p["vr"]))
        for pin, net in self.pins_sorted(c):
            self.row(ref, pin, "K" if pin == inv["K"] else "A", net, v, vt, vf, p["vr"], "VRRM", sev, note)
        if sev != "OK":
            self.find(sev, ref, "%s (%s) VR %g V: %.1f V steady, %.1f V transient -- %s" % (
                c["value"], c["code"], p["vr"], v, vt, note))

    def chk_tvs(self, ref, c, p):
        nets = [n for _, n in self.pins_sorted(c)]
        hot = [n for n in nets if n not in GNDS]
        net = hot[0] if hot else nets[0]
        s = self.L[net]
        v = max(s["v"], -s["lo"]) if p["bidir"] else s["v"]
        sev, note = "OK", "stand-off %g V against the net's steady %.2f V" % (p["vrwm"], v)
        if v > p["vbr_min"] + EPS:
            sev, note = "FAIL", "steady %.2f V is above its minimum breakdown %g V: it conducts continuously" % (v, p["vbr_min"])
        elif v > p["vrwm"] + EPS:
            sev = "SUSPECT"
            note = "steady %.2f V is above its %g V stand-off (breakdown from %g V): leakage%s, no margin" % (
                v, p["vrwm"], p["vbr_min"], (" up to %g uA at stand-off" % p["ir_ua"]) if p.get("ir_ua") else "")
        elif s["vf"] > p["vbr_min"] and s["vf"] > s["vt"] + EPS:
            sev = "FAULT"
            note = ("a sustained %.1f V fault on %s drives it into breakdown with nothing limiting the current "
                    "(rated %s)" % (s["vf"], net, "%g mW continuous" % (p["p_cont"] * 1e3) if p.get("p_cont") else "for pulses only"))
        for pin, n in self.pins_sorted(c):
            self.row(ref, pin, "", n, s["v"], s["vt"], s["vf"], p["vrwm"], "stand-off (vs steady)", sev, note,
                     margin=p["vrwm"] - v)
        if sev != "OK":
            self.find(sev, ref, "%s (%s) on %s: %s" % (c["value"], c["code"], net, note))

    def chk_zener(self, ref, c, p):
        kn, an, inv = self.k_a(c, p)
        feed = ZENER_FEED.get(self.name, {}).get(ref)
        sev, note = "UNVERIFIED", "no feed declared for this zener"
        if feed:
            rs = sum(self.R(r) for r in feed[1])
            s = self.L[feed[0]]
            pw = (s["v"] - p["vz_min"]) / rs * p["vz_max"]
            pwt = (s["vt"] - p["vz_min"]) / rs * p["vz_max"]
            sev = "FAIL" if pw > p["p"] else ("SUSPECT" if pwt > p["p"] else "OK")
            note = "%.0f mW steady, %.0f mW at the transient, of %.0f mW (fed from %s through %.1f k)" % (
                pw * 1e3, pwt * 1e3, p["p"] * 1e3, feed[0], rs / 1e3)
        for pin, net in self.pins_sorted(c):
            s2 = self.L[net]
            self.row(ref, pin, "K" if pin == inv["K"] else "A", net, s2["v"], s2["vt"], s2["vf"], None, "power", sev, note)
        if sev != "OK":
            self.find(sev, ref, "%s: %s" % (c["value"], note))

    def chk_led(self, ref, c, p):
        kn, an, inv = self.k_a(c, p)
        i = None
        for r, q in self.nets[an]:
            if r != ref and kind_of(r, self.comps[r]) == "res":
                rail = [n for q2, n in self.comps[r]["pins"].items() if q2 != q][0]
                i = (self.L[rail]["v"] - p["vf"]) / self.R(r)
        if i is None:
            sev, note = "UNVERIFIED", "no ballast found"
        else:
            sev = "FAIL" if i > p["if"] else ("SUSPECT" if i > 0.8 * p["if"] else "OK")
            note = "%.1f mA of %.0f mA DC, %.0f mW of %.0f mW (VF typ %.1f V)" % (
                i * 1e3, p["if"] * 1e3, i * p["vf"] * 1e3, p["p"] * 1e3, p["vf"])
        for pin, net in self.pins_sorted(c):
            s = self.L[net]
            self.row(ref, pin, "K" if pin == inv["K"] else "A", net, s["v"], s["vt"], s["vf"], None, "IF", sev, note)
        if sev != "OK":
            self.find(sev, ref, "%s: %s" % (c["value"], note))

    def chk_pd(self, ref, c, p):
        kn, an, inv = self.k_a(c, p)
        k, a = self.L[kn], self.L[an]
        v = max(k["vt"] - a["lo"], a["vt"] - k["lo"])
        sev = self.judge(v, v, v, p["vr"])
        for pin, net in self.pins_sorted(c):
            self.row(ref, pin, "K" if pin == inv["K"] else "A", net, v, v, v, p["vr"], "VR", sev,
                     "bound: either net at its highest, the other at 0")
        if sev != "OK":
            self.find(sev, ref, "photodiode reverse %.1f V against %g V" % (v, p["vr"]))

    def chk_fet(self, ref, c, p):
        inv = {v: k for k, v in p["pins"].items()}
        g, d, s = (self.L[c["pins"][inv[x]]] for x in "GDS")
        vds = [max(d[k] - s["lo"], s[k] - d["lo"]) for k in ("v", "vt", "vf")]
        ov = FET_VGS.get(self.name, {}).get(ref)
        if ov and ov[0] == "fixed":                     # a stated gate-source bound
            vgs = [ov[1], ov[1], ov[1]]
            how = ov[2]
        elif ov and ov[0] == "zener":                   # a zener gate-source clamp: its VZ max
            vz = PARTS[self.comps[ov[1]]["code"]]["vz_max"]
            vgs = [vz, vz, vz]
            how = ov[2]
        elif ov:
            kk = self.R(ov[2]) / (self.R(ov[2]) + self.R(ov[3]))
            src = self.L[ov[1]]
            vgs = [src[k] * kk for k in ("v", "vt", "vf")]
            how = ov[4]
        else:
            vgs = [max(g[k] - s["lo"], s[k] - g["lo"]) for k in ("v", "vt", "vf")]
            how = "bound: gate net at its highest with the source at its lowest"
        sd = self.judge(*vds, p["vds"])
        sg = self.judge(*vgs, p["vgs"])
        for pin, net in self.pins_sorted(c):
            nm = p["pins"][pin]
            if nm == "G":
                self.row(ref, pin, "G", net, *vgs, p["vgs"], "VGS", sg, how)
            elif nm == "D":
                self.row(ref, pin, "D", net, *vds, p["vds"], "VDS", sd, "drain-source, either polarity")
            else:
                self.row(ref, pin, "S", net, self.L[net]["v"], self.L[net]["vt"], self.L[net]["vf"], None, "n/a", "OK", "reference terminal")
        if sd != "OK":
            self.find(sd, ref, "%s (%s) VDS %.1f / %.1f V against %g V" % (c["value"], c["code"], vds[0], vds[1], p["vds"]))
        if sg != "OK":
            self.find(sg, ref, "%s (%s) VGS %.1f / %.1f V against +/-%g V -- %s" % (c["value"], c["code"], vgs[0], vgs[1], p["vgs"], how))

    def chk_ic(self, ref, c, p):
        agg = collections.OrderedDict()
        for pin, net in self.pins_sorted(c):
            ps, _ = self.pinspec(ref, pin)
            s = self.L[net]
            if ps is None:
                self.row(ref, pin, "?", net, s["v"], s["vt"], s["vf"], None, "none",
                         "OK" if s.get("nc") else "UNVERIFIED", "pin not in the ratings entry")
                if not s.get("nc"):
                    self.find("UNVERIFIED", ref, "%s pin %s on %s: not in the ratings entry for %s" % (c["value"], pin, net, c["code"]))
                continue
            name = ps.get("n", "")
            if ps.get("gnd") and net in GNDS:
                self.row(ref, pin, name, net, 0.0, 0.0, 0.0, None, "n/a", "OK", "ground")
                continue
            if ps.get("boot"):
                self.row(ref, pin, name, net, s["v"], s["vt"], s["vf"], None, "n/a", "OK",
                         "bootstrap node, rated %s and set by the IC itself" % ps["max"])
                continue
            lim = self.expr(ref, ps.get("max"))
            mx = lim[1] if lim else None
            if mx is None:
                if "internal" in ps or s.get("nc") or name == "NC":
                    self.row(ref, pin, name, net, s["v"], s["vt"], s["vf"], None, "n/a", "OK",
                             "generated inside the IC" if "internal" in ps else "not connected")
                else:
                    self.row(ref, pin, name, net, s["v"], s["vt"], s["vf"], None, "none", "UNVERIFIED", "no rating for this pin")
                    self.find("UNVERIFIED", ref, "%s pin %s (%s) on %s: no rating" % (c["value"], pin, name, net))
                continue
            sev = self.judge(s["v"], s["vt"], s["vf"], lim, ps.get("rec"), s["lo"], ps.get("min"))
            if s.get("unres"):
                sev = "UNVERIFIED"
            note = ""
            if isinstance(ps.get("max"), str):
                note = "abs max %s" % ps["max"]
            if ps.get("rec_only"):
                note = "operating limit (no abs max published)"
            if ps.get("rec") is not None:
                note += ("; " if note else "") + "recommended max %g V" % ps["rec"]
            if ps.get("note"):
                note += "; " + ps["note"]
            if sev in ("SUSPECT", "FAIL") and s["vt"] > mx and s["vt"] >= V24_CLAMP - EPS and mx > V24_SUSTAIN:
                note += "; the rail clamp reaches %g V at about %.1f A of surge" % (mx, tvs_amps_at(mx))
            if sev == "SUSPECT" and s["vt"] <= mx + EPS and ps.get("rec") is not None and s["v"] > ps["rec"]:
                note += "; steady %.2f V is above the recommended maximum" % s["v"]
            if sev != "OK" and s.get("rsrc"):
                over = (s["vf"] - lim[2]) if sev == "FAULT" else (s["vt"] - mx)
                note += "; it arrives through %.0f k, so about %.0f uA into the pin's clamp" % (s["rsrc"] / 1e3, over / s["rsrc"] * 1e6)
            if sev == "SUSPECT" and ps.get("min") is not None and s["lo"] < ps["min"]:
                note += "; net goes to %.1f V, below the %.1f V minimum" % (s["lo"], ps["min"])
            self.row(ref, pin, name, net, s["v"], s["vt"], s["vf"], mx, "abs max" if not ps.get("rec_only") else "operating", sev, note)
            if sev != "OK":
                shown = lim[2] if sev == "FAULT" else mx
                agg.setdefault(sev, []).append("pin %s %s on %s: %.2f steady / %.2f transient%s against %.2f V%s" % (
                    pin, name, net, s["v"], s["vt"], (" / %.2f fault" % s["vf"]) if s["vf"] > s["vt"] + EPS else "",
                    shown, (" (%s)" % note) if note else ""))
        for sev, items in agg.items():
            self.find(sev, ref, "%s (%s) -- %s" % (c["value"], c["code"], "; ".join(items)))

    def chk_currents(self):
        for ref, n, amps, why in CURRENTS.get(self.name, []):
            c = self.comps[ref]
            p = part_of(c)
            k = p["kind"]
            if k == "conn":
                if p["i"] is None:
                    self.find("UNVERIFIED", ref, "%s: no current rating" % c["value"])
                    continue
                lim, what = p["i"] * n, "%d x %g A contact%s" % (n, p["i"], "s" if n > 1 else "")
                thr = 0.8
            elif k == "cmc":
                lim, what, thr = p["i"], "%g A rated per winding" % p["i"], 0.8
            elif k == "fuse":
                lim, what, thr = p["i"], "%g A fuse" % p["i"], 0.75
            elif k == "bead":
                lim, what, thr = p["i"], "%g A rated" % p["i"], 0.8
            elif k == "ind":
                lim, what, thr = min(p["isat"], p["itemp"]), "min(Isat %g, Itemp %g) A" % (p["isat"], p["itemp"]), 0.8
            elif k == "switch":
                lim, what, thr = p["i"], "%g mA non-switch rating (it is set with the bus idle%s)" % (
                    p["i"] * 1e3, "; %g mA while switching" % (p["i_sw"] * 1e3) if p.get("i_sw") else ""), 0.8
            elif k == "fet":
                lim, what, thr = p["id"], "ID %g A" % p["id"], 0.8
            else:
                continue
            frac = amps / lim
            sev = "FAIL" if frac > 1 + EPS else ("SUSPECT" if frac >= thr - EPS else "OK")
            text = "%s (%s) carries %.3g A against %s = %.0f %% -- %s" % (c["value"], c["code"], amps, what, frac * 100, why)
            self.currents.append((ref, amps, lim, frac, sev, text))
            if sev != "OK":
                self.find(sev, ref, "CURRENT: " + text)

    currents = None


# ── report ────────────────────────────────────────────────────────────────────────────────
def fnum(x):
    return "" if x is None else ("%.2f" % x)


def git_head(elec):
    try:
        return subprocess.check_output(["git", "-C", elec, "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


SEV_ORDER = ("FAIL", "SUSPECT", "FAULT", "UNVERIFIED")


def run(elec, names, write):
    done, out = {}, []
    # every board resolves: sinks need sources. Asked for some, load those and the boards their
    # "from" seeds read, nothing else -- a board's check then needs only its own sources' netlists
    need, grow = set(names), list(names)
    while grow:
        for spec in SEEDS.get(grow.pop(), {}).values():
            if spec[0] == "from" and spec[1] not in need:
                need.add(spec[1])
                grow.append(spec[1])
    for name in [n for n in ORDER if n in need]:
        b = Board(elec, name, done)
        b.currents = []
        b.check()
        done[name] = b
    head = git_head(elec)
    W = out.append
    W("# Voltage on every pin against its rating")
    W("")
    W("Generated by `elec/voltage_check.py` from the netlists and fab BOMs in "
      "`%s` at commit `%s`. Ratings: `voltage_ratings.json` (keyed by LCSC code, each with its source). "
      "Do not edit this file; edit the seeds in the script or the ratings and run it again." % (
          os.path.relpath(elec, os.path.join(HERE, "..", "..")).replace("\\", "/"), head))
    W("")
    W("Three levels per net: **steady** worst case (derating is judged on it), **transient** worst case "
      "(absolute maxima are judged on it) and a credible **single fault**. FAIL = steady over a rating. "
      "SUSPECT = transient over a rating, steady over a recommended limit, or under-derated. "
      "FAULT = only the single-fault level is over. UNVERIFIED = no rating could be read.")
    W("")
    W("## The 24 V rail, as assumed")
    W("")
    W("| level | volts | basis |")
    W("|---|---|---|")
    W("| brick, in tolerance | %.2f | %s |" % (V24_BRICK, BRICK["src"]))
    W("| steady worst case | %.1f | 24 V + 10 %% (the brief's figure): tolerance plus regeneration lifting the rail below any clamp |" % V24_STEADY)
    W("| brick OVP ceiling | %.1f | 135 %% of rated, hiccup |" % (BRICK["vnom"] * BRICK["ovp_max_frac"]))
    W("| clamp does nothing below | %.1f to %.1f | the rail clamp's breakdown at 1 mA (D8 on motor_ctrl, D6 on output_panel): regeneration can hold the rail anywhere under this |" % (RAIL_TVS["vbr_min"], RAIL_TVS["vbr_max"]))
    W("| transient worst case | %.1f | %s at %.0f A of surge (a bound: voltage_ratings.json, system.surge). Its catalogue VC is %.1f V at %.1f A (10/1000 us); linear in between, about %.2f A of surge per volt above %.1f V |" % (
        V24_CLAMP, RAIL_TVS["mpn"], SURGE["i"], V24_VC, RAIL_TVS["ipp"], RAIL_TVS["ipp"] / (V24_VC - V24_SUSTAIN), V24_SUSTAIN))
    W("| live plug, undamped | %.1f | twice the brick: only where a connector feeds bare ceramic (output_panel +24V_IN) |" % V24_LIVE_PLUG)
    W("")
    W("## Summary")
    W("")
    W("| board | parts | pins | rated and checked | no rating applies | UNVERIFIED | FAIL | SUSPECT | FAULT |")
    W("|---|---|---|---|---|---|---|---|---|")
    total_fail = 0
    stats = {}
    for name in [n for n in BOARDS if n in done]:
        b = done[name]
        n = len(b.rows)
        unv = sum(1 for r in b.rows if r["verdict"] == "UNVERIFIED")
        na = sum(1 for r in b.rows if r["rkind"] == "n/a")
        chk = n - unv - na
        cnt = collections.Counter(s for s, _, _ in b.finds)
        total_fail += cnt["FAIL"]
        stats[name] = (n, chk, na, unv, cnt)
        W("| %s | %d | %d | %d | %d | %d | %d | %d | %d |" % (
            name, len(b.comps), n, chk, na, unv, cnt["FAIL"], cnt["SUSPECT"], cnt["FAULT"]))
    W("")
    W("\"No rating applies\" is ground pins, bare test pads, crystals, ferrite/inductor terminals (their check is current), "
      "and nodes an IC generates for itself. The FAIL/SUSPECT/FAULT columns count findings (a part, not a pin).")
    W("")
    W("## What this does not cover")
    W("")
    for line in (
        "Pin maps are the netlists' own: a part wired to the wrong pin is rated as if the pin were right (pinout is a separate check).",
        "5 V-tolerant (FT) pins are not credited on either MCU or the hub; every I/O is held to VDD + 0.3 V (CH32V307), 4.0 V (STM32H743) or VDD33 + 0.4 V (CH334).",
        "Below-ground excursions are carried only where seeded (the DAC's ground-centred output, the charge pump, the jack). Ground shift along the motor trunk, ESD and buck switch-node undershoot are not modelled.",
        "Currents are the boards' own declared figures set beside the part's rating; they are not re-derived here.",
        "Bus A's level assumes a 5 V transceiver inside the SERVO42D; the Pi's 3V3 tolerance and its GPIO limits were not looked up; the pickup input is assumed under 5 V peak.",
        "Capacitor value strings understate three parts and the script uses the ordered code, not the string: '22uF/16V' C45783, '10uF/16V' C15850 and '1uF/16V' C52923 are all 25 V parts.",
        "Every 24 V capacitor is a 50 V part: 53 % at the 26.4 V steady case (inside the 60 % line), 74 % at the 36.8 V the clamp allows indefinitely. The X5R/X7R ones lose a large share of their value at that bias, most in 0402 and 0805.",
    ):
        W("- " + line)
    W("")
    used_notes = set()
    for name in [n for n in BOARDS if n in done]:
        b = done[name]
        W("## %s" % name)
        W("")
        for sev in SEV_ORDER:
            items = [(r, t) for s, r, t in b.finds if s == sev]
            W("### %s (%d)" % (sev, len(items)))
            W("")
            if not items:
                W("None.")
            # fold identical findings that differ only in ref
            folded = collections.OrderedDict()
            for r, t in items:
                key = re.sub(r"\b[A-Za-z_$+0-9]*\d+[A-Za-z_0-9]*\b", "#", t)
                folded.setdefault(key, []).append((r, t))
            notes = REVIEW_NOTES.get(name, {})
            said = set()
            for key, grp in folded.items():
                refs = [g[0] for g in grp]
                if len(grp) > 3:
                    W("- **%s** (%d parts: %s ... %s) -- e.g. %s" % (refs[0], len(refs), refs[0], refs[-1], grp[0][1]))
                else:
                    for r, t in grp:
                        W("- **%s** -- %s" % (r, t))
                for r in refs:
                    if (r, sev) in notes and (r, sev) not in said:
                        said.add((r, sev))
                        used_notes.add((name, r, sev))
                        W("  - *note:* %s" % notes[(r, sev)])
            W("")
        W("### Currents")
        W("")
        if b.currents:
            W("| ref | amps | limit | use | verdict | basis |")
            W("|---|---|---|---|---|---|")
            for ref, amps, lim, frac, sev, text in b.currents:
                W("| %s | %.3g | %.3g | %.0f %% | %s | %s |" % (ref, amps, lim, frac * 100, sev, text.split(" -- ", 1)[1]))
        W("")
        W("### Net levels and where they come from")
        W("")
        W("| net | lo | steady | transient | fault | basis |")
        W("|---|---|---|---|---|---|")
        shown = 0
        seeded = set(SEEDS.get(name, {}))
        for net in sorted(b.L, key=lambda n: (-b.L[n]["vt"], n)):
            s = b.L[net]
            if s.get("nc") or net in GNDS:
                continue
            if net not in seeded and s["vt"] < 5.6 and not s.get("unres") and s["lo"] >= 0:
                continue                  # the propagated low-voltage signal nets are in the CSV
            W("| %s | %s | %.2f | %.2f | %s | %s |" % (
                net, ("%.1f" % s["lo"]) if s["lo"] else "", s["v"], s["vt"],
                ("%.2f" % s["vf"]) if s["vf"] > s["vt"] + EPS else "", s["why"].replace("|", "/")))
            shown += 1
        W("")
        W("(seeded nets and every net above 5.6 V; all %d nets are in `voltage_pins_%s.csv`)" % (len(b.L), name))
        W("")
        W("### Smallest margins")
        W("")
        W("Margin = rating minus the TRANSIENT level (a clamp's stand-off: minus the STEADY level). "
          "Two-terminal parts are shown once, with the voltage ACROSS them; identical cases are folded.")
        W("")
        W("| ref | pin | net | steady | transient | fault | rating | kind | margin | verdict | note |")
        W("|---|---|---|---|---|---|---|---|---|---|---|")
        rated = sorted((r for r in b.rows if r["margin"] is not None), key=lambda r: r["margin"])
        groups, seen_ref = collections.OrderedDict(), set()
        for r in rated:
            if r["two"]:
                if r["ref"] in seen_ref:
                    continue
                seen_ref.add(r["ref"])
            sig = (r["mpn"], r["name"], round(r["margin"], 2), r["verdict"], round(r["vt"], 2))
            groups.setdefault(sig, []).append(r)
        for k, grp in enumerate(groups.values()):
            if k >= 40:
                break
            r = grp[0]
            more = (" (+%d alike: %s)" % (len(grp) - 1, ", ".join(sorted({g["ref"] for g in grp[1:]})[:6]) +
                                            (" ..." if len({g["ref"] for g in grp[1:]}) > 6 else ""))) if len(grp) > 1 else ""
            W("| %s | %s | %s | %s | %s | %s | %s | %s | %.2f | %s | %s |" % (
                r["ref"], r["pin"] + (" " + r["name"] if r["name"] else ""), r["net"], fnum(r["v"]), fnum(r["vt"]),
                fnum(r["vf"]) if r["vf"] > r["vt"] + EPS else "", fnum(r["rating"]), r["rkind"], r["margin"],
                r["verdict"], ((r["mpn"] + ": " + r["note"]).replace("|", "/")[:170] + more)))
        W("")
        W("(the 40 tightest distinct cases; the full per-pin table, %d rows sorted by margin, is `voltage_pins_%s.csv`)" % (len(b.rows), name))
        W("")
        if write:
            os.makedirs(OUT, exist_ok=True)
            path = os.path.join(OUT, "voltage_pins_%s.csv" % name)
            with io.open(path, "w", encoding="utf-8", newline="") as fh:
                w = csv.writer(fh)
                w.writerow(["ref", "pin", "pin_name", "net", "v_steady", "v_transient", "v_fault", "rating",
                            "rating_kind", "margin", "verdict", "note", "lcsc", "mpn", "net_basis", "rating_source"])
                for r in sorted(b.rows, key=lambda r: (r["margin"] is None, r["margin"] if r["margin"] is not None else 0)):
                    w.writerow([r["ref"], r["pin"], r["name"], r["net"], fnum(r["v"]), fnum(r["vt"]), fnum(r["vf"]),
                                fnum(r["rating"]), r["rkind"], fnum(r["margin"]), r["verdict"], r["note"], r["code"],
                                r["mpn"], b.L[r["net"]]["why"], r["src"]])
    stale = [(bn, r, sv) for bn, d_ in REVIEW_NOTES.items() if bn in done
             for (r, sv) in d_ if (bn, r, sv) not in used_notes]
    for bn, r, sv in stale:
        print("stale reviewer note: %s %s %s no longer matches a finding -- delete it" % (bn, r, sv))
    return "\n".join(out) + "\n", total_fail, done, stats


# ── A16 acceptances: a PERSON's bounded decision to run one pin over its maker's number ──
# Written into the pin's declaration as cadkit A16's `accepted` (v, by, date, why): the rule
# stays hard, prints it every run, and fails it again past `v`. One pin each; the net's
# conservative model stays for every other pin on it.
ACCEPTED = {
    # brain_board U36.6 (TPS2552 OUT under D25's 10.3 V, lead 2026-11-21) left with the part: U36 is a
    # TPS259470A eFuse since 2026-11-26, OUT rated to 26 V.
    "brain_board": {
    },
}


def declare(b):
    """One board's A16 declarations (cadkit PCB_QUALITY.md A16) from a checked Board:
    {"net_volts": {...}, "pin_volts": {...}}.

    A net gets its steady and transient levels and the reason it has them. A pin gets the
    rating it was judged against, by ref.pin. A16 compares a pin's rating with its NET's
    level to ground, which is the same comparison as this script's for every rating that is
    one to ground. Where it is not -- a bootstrap pin rated to the switch node, a part
    judged on the voltage across it and standing above ground -- the pin is declared to
    have no net-to-ground rating and the `why` carries the stress and the limit it WAS
    judged on here. A pin this script could not rate is left out, so A16 fails on it."""
    def n3(x):
        return round(float(x) + 0.0, 3)
    nets = {}
    for net, s in sorted(b.L.items()):
        if net in GNDS:
            nets[net] = 0
            continue
        if s.get("unres"):
            continue                                   # undeclared: A16 says so
        v = max(s["v"], -s["lo"])
        d = {"v": n3(v), "why": s["why"]}
        if max(s["vt"], -s["lo"]) > v + EPS:
            d["peak"] = n3(max(s["vt"], -s["lo"]))
        nets[net] = d
    pins = {}
    for r in b.rows:
        key = "%s.%s" % (r["ref"], r["pin"])
        s = b.L[r["net"]]
        if r["net"] in GNDS:
            continue                                   # a 0 V net: A16 does not grade it
        nv, npk = max(s["v"], -s["lo"]), max(s["vt"], -s["lo"])
        c = b.comps[r["ref"]]
        p = part_of(c)
        kind = kind_of(r["ref"], c)
        src = "%s (%s): %s" % (r["mpn"], r["code"] or "no LCSC code", r["src"])
        rating = r["rating"]
        if r["verdict"] == "UNVERIFIED" and not isinstance(rating, (int, float)):
            continue
        if kind == "tvs":
            pins[key] = {
                "max": p["vbr_min"], "peak": "none", "src": src,
                "why": "this part IS the clamp on %s: it stands %g V (where its leakage is "
                       "specified) and starts to conduct at %g V, the figure a steady level "
                       "must stay under" % (r["net"], p["vrwm"], p["vbr_min"])}
            continue
        if not isinstance(rating, (int, float)):
            pins[key] = {"max": "none", "src": src,
                         "why": r["note"] or "no voltage rating applies to a %s" % kind}
            continue
        pk = (p or {}).get("v_peak") if kind in ("conn", "switch") else None
        if pk is not None and rating + EPS >= nv:
            pins[key] = {"max": n3(rating), "peak": n3(pk), "src": "%s -- %s" % (r["rkind"], src)}
        elif rating + EPS >= nv and rating + EPS >= npk:
            pins[key] = {"max": n3(rating), "src": "%s -- %s" % (r["rkind"], src)}
        elif r["verdict"] in ("OK", "FAULT"):
            pins[key] = {
                "max": "none", "src": src,
                "why": "its %s limit (%.4g V) is not one to ground: it was judged on %.4g V "
                       "steady, %.4g V transient%s"
                       % (r["rkind"], rating, r["v"], r["vt"],
                          " -- " + r["note"] if r["note"] else "")}
        else:                                          # over: let A16 say so
            pins[key] = {"max": n3(rating), "src": "%s -- %s" % (r["rkind"], src)}
    for key, acc in ACCEPTED.get(b.name, {}).items():
        if key in pins:
            pins[key] = dict(pins[key], accepted=dict(acc))
    # A4's pin roles (cadkit quality._pin_roles): each IC pin's name and ground role as its
    # rating entry reads them off the sheet, so a ground pin off ground or a VOUT on GND
    # fails by name (brain_board U221 pad 8, 2026-11-18)
    roles = {}
    for ref, c in sorted(b.comps.items()):
        p = part_of(c)
        if not p or p.get("kind") != "ic":
            continue
        for pin, spec in (p.get("pins") or {}).items():
            if pin in c["pins"] and isinstance(spec, dict) and spec.get("n"):
                roles["%s.%s" % (ref, pin)] = dict({"n": spec["n"]},
                                                   **({"gnd": True} if spec.get("gnd") else {}))
    return {"net_volts": nets, "pin_volts": pins, "pin_roles": roles}


def declare_diff(old, new):
    """[(key, line, lowered)] for every pin whose declared max changes between two pin_volts maps.
    `lowered`: a numeric max that fell, or one that became "none" / vanished -- A16 then holds the
    pin to less, or to nothing, and that is never a side effect.

    ⚠ A DECLARED MAX FELL 33.088 -> 4.0 V AND NOBODY SAW IT (brain_board, 2026-11-22): the Kelvin
    net ties left PA_VCC_K unresolved, U13.23's "VCC+4" resolved against 0 V, and --declare wrote
    4.0 into volts/brain_board.json inside an unrelated commit; quality A16 then failed both PWR_EN
    pins against 25 V. --declare prints every change and refuses a lowering unless --allow-lower
    names the pin (check_declare_guard.py)."""
    def num(x):
        return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else None
    out = []
    for k in sorted(set(old) | set(new)):
        a = (old.get(k) or {}).get("max")
        b = (new.get(k) or {}).get("max")
        if k in old and k in new and a == b:
            continue
        na, nb = num(a), num(b)
        low = na is not None and (nb is None or nb < na - 1e-9)
        out.append((k, "%s: max %s -> %s%s" % (k, a if k in old else "absent", b if k in new else "absent",
                                               "  (LOWER)" if low else ""), low))
    return out


def main(argv):
    elec = DEFAULT_ELEC
    if "--elec" in argv:
        i = argv.index("--elec")
        elec = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    allow = set()
    if "--allow-lower" in argv:
        i = argv.index("--allow-lower")
        allow = set(argv[i + 1].split(","))
        argv = argv[:i] + argv[i + 2:]
    names = [a for a in argv if not a.startswith("-")] or list(BOARDS)
    write = set(names) == set(BOARDS)
    text, fails, done, stats = run(elec, names, write)
    if write:
        os.makedirs(OUT, exist_ok=True)
        with io.open(os.path.join(OUT, "voltage_ratings.md"), "w", encoding="utf-8") as fh:
            fh.write(text)
    if "--declare" in argv:
        os.makedirs(DECL, exist_ok=True)
        decl, refused = {}, []
        for name in names:
            decl[name] = declare(done[name])
            f = os.path.join(DECL, name + ".json")
            old = json.load(io.open(f, encoding="utf-8")).get("pin_volts", {}) if os.path.exists(f) else {}
            for key, line, low in declare_diff(old, decl[name]["pin_volts"]):
                print("declare %s: %s%s" % (name, line, "  -- allowed" if low and key in allow else ""))
                if low and key not in allow:
                    refused.append("%s %s" % (name, key))
        if refused:
            print("declare REFUSED: %d declared max(es) would fall -- check each, then name it in "
                  "--allow-lower PIN[,PIN]: %s" % (len(refused), ", ".join(refused)))
            return max(fails, 1)
        for name in names:
            with io.open(os.path.join(DECL, name + ".json"), "w", encoding="utf-8", newline="\n") as fh:
                json.dump(decl[name], fh, indent=1, sort_keys=True, ensure_ascii=False)
                fh.write("\n")
    for name in names:
        b = done[name]
        n, chk, na, unv, cnt = stats[name]
        print("%-13s %4d pins: %4d checked, %3d n/a, %3d unverified | FAIL %d  SUSPECT %d  FAULT %d  UNVERIFIED %d" % (
            name, n, chk, na, unv, cnt["FAIL"], cnt["SUSPECT"], cnt["FAULT"], cnt["UNVERIFIED"]))
        if "-v" in argv or not write:
            for sev in SEV_ORDER:
                for s, r, t in b.finds:
                    if s == sev:
                        print("   %-10s %-6s %s" % (s, r, t))
    return fails


if __name__ == "__main__":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
