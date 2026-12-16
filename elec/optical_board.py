"""Optical board R2 -- the direct-drive instrument's optical pickup: ten strings, twenty photodiodes,
no processor.

    python3.12 elec/optical_board.py            # -> elec/out/optical_board.{net,board.json}

THIS IS A NEW BOARD, NOT elec/optical.py (the R1 board, which carried its own STM32H743, USB PHY
and buck). Since 2026-11-13 the brain board's STM32H743 reads the converters over a 20-way ribbon
(harness.OPT_RIBBON, brain J4), so this board is sensors, emitters, amplifiers, five converters,
two quiet regulators and the ribbon header. The amplifier and converter circuits are R1's, value
for value; what changed is everything branner's bench report on R1 named
(docs/optical-r1-bench-findings.md, 2026-11-21):

  * THE SIDE LEAK. On R1 about 98 % of each photodiode's light was its own emitter, sideways
    across a 0.35 mm gap, and every amplifier sat on its rail. Here the emitter is UNDER the board
    (Vishay VSMB2000X01, reverse gullwing, +-12 deg) and shines up through a PLATED hole on its
    string's line: the copper barrel is the wall. The photodiodes (Vishay TEMD7100X01, 0.85 tall)
    stay on top and stand 3.6 mm from the hole, where the rim shadows them from the dome.
    That makes the board two-sided for assembly (owner 2026-12-01: approved).
  * NO FIRMWARE CONTROL. R1 had one gate for all ten emitters and resistors for current. Here,
    over the ribbon's I2C bus: each string's emitter on or off (U3, a 16-bit expander, one FET a
    string), the emitter rail's voltage and so every emitter's current (U5, a DAC steering U4's
    feedback: 0.9 to 4.6 V), each converter's shutdown line, and each converter at its own
    address (U6, a 2-way bus switch: four converters on one branch, the fifth on the other), so
    gain is set per string.
  * NOTHING TO PROBE. A test pad on every amplifier output.

GAUGE AGNOSTIC (owner 2026-12-01: "all strings can be our max or min supported"): every string's
parts and values are identical. What a string needs is set by firmware after a strum: converter
gain per channel, and one emitter level for the row.

The 48 kHz emitter gate is the brain's (OPT_EMIT on the ribbon), as are both audio clocks.
"""
from __future__ import annotations

import json
import os
import sys

_ELEC_DIR = os.path.dirname(os.path.abspath(__file__))      # before the chdir below
sys.path.insert(0, os.path.dirname(_ELEC_DIR))
OUT_DIR = (os.environ.get("OPTICAL_BOARD_OUT")
           or os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"))
os.makedirs(OUT_DIR, exist_ok=True)
os.chdir(OUT_DIR)

from skidl import ERC, Net, Part, Pin, generate_netlist  # noqa: E402

import harness                                      # noqa: E402
import netcheck                                     # noqa: E402

P = Pin.types.PASSIVE
# Bulk capacitors are 0603 (0.9 tall), not 0805 (1.25): under the strings nothing on top may pass
# 1.10, and as 0805s they all had to stand in the +Y end, which then had no room (2026-12-01).
# A 22 uF 0603 at 4.6 V keeps roughly a third of its value: the emitter rail carries three, and
# its droop inside one 10 us pulse (about 0.3 V at full current) repeats every cycle, so it is
# part of the waveform the lock-in sees, not noise.
C0402, C0603 = "Capacitor_SMD:C_0402_1005Metric", "Capacitor_SMD:C_0603_1608Metric"
R0402, R1206 = "Resistor_SMD:R_0402_1005Metric", "Resistor_SMD:R_1206_3216Metric"
SOT23, SOT235, SOT236 = ("Package_TO_SOT_SMD:SOT-23", "Package_TO_SOT_SMD:SOT-23-5",
                         "Package_TO_SOT_SMD:SOT-23-6")
EMITTER_FP = "Steel:Vishay_VSMB2000_ReverseGullwing_Hole2.3mm"
# (the hole's ring is under solder mask on the side the light leaves by -- the footprint's own back, the
# board's TOP once the part is flipped underneath: the user, 2026-12-02, saw the bare ring round each hole
# in the view and asked whether it reflects. It stood inside its own chimney, but black is better.)
PD_FP = "Steel:Vishay_VEMD8081_4.8x2.5mm"       # VEMD8081: 4.8 x 2.5 x 0.48, 5.4 mm2 (Vishay 80218)
# seven cathode lands and one anode (pin 5), Vishay 80218 p.3
PD_PINS = {"K1": 1, "K2": 2, "K3": 3, "K4": 4, "A": 5, "K6": 6, "K7": 7, "K8": 8}
PD_OPTICAL_DX = -0.25      # the sensitive area's centre from the body's, toward pin 1's end
RIBBON_FP = "Connector_PinHeader_1.27mm:PinHeader_2x10_P1.27mm_Vertical_SMD"
ADC_FP = "Package_DFN_QFN:Texas_RTW_WQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm"

STRINGS = 10
EMIT_PORTS = ("P00", "P01", "P03", "P04", "P06", "P07", "P17", "P16", "P14", "P13")   # string 1..10: the pin nearest
# the edge lanes drives the nearest string (tools/prelay/narrow/trunks.py), so the ten run out side by side
# TLV320ADC3140 (SBAS993B Pin Functions), as R1 wired it
ADC_PINS = {"AVDD": 1, "AREG": 2, "VREF": 3, "AVSS": 4, "MICBIAS": 5, "IN1P": 6, "IN1M": 7,
            "IN2P": 8, "IN2M": 9, "IN3P": 10, "IN3M": 11, "IN4P": 12, "IN4M": 13, "SHDNZ": 14,
            "ADDR1": 15, "ADDR0": 16, "SCL": 17, "SDA": 18, "IOVDD": 19, "GPIO1": 20,
            "SDOUT": 21, "BCLK": 22, "FSYNC": 23, "DREG": 24, "EP": 25}
# converter k (0..4): (bus branch, ADDR1:ADDR0). Four addresses exist (0x4C..0x4F), so the fifth
# converter is alone on the switch's second branch: the one beside the switch (U14, +Y end), so that branch is
# a few millimetres long and only one converter bus runs the board's length (2026-12-03)
ADC_BUS = ((1, 0), (0, 0), (0, 1), (0, 2), (0, 3))
# XL9535QF24 (XINLUDA datasheet rev 2.4 Table 2, QFN column)
XL_PINS = dict({"P0%d" % i: 1 + i for i in range(8)}, GND=9,
               **dict({"P1%d" % i: 10 + i for i in range(8)},
                      A0=18, SCL=19, SDA=20, VCC=21, INT=22, A1=23, A2=24, EP=25))
# TCA9543APWR (TI SCPS206, Pin Functions, TSSOP-14)
SW_PINS = {"A0": 1, "A1": 2, "RESET": 3, "INT0": 4, "SD0": 5, "SC0": 6, "GND": 7, "INT1": 8,
           "SD1": 9, "SC1": 10, "INT": 11, "SCL": 12, "SDA": 13, "VCC": 14}
# AP7361C-Y5 (Diodes DS37274 rev 5-2 p.1, SOT89-5 top view, looked at as an image): tab = GND
LDOADJ_PINS = {"EN": 1, "GND": 2, "ADJ": 3, "IN": 4, "OUT": 5}
# MCP4725 (Microchip DS22039D p.1, SOT-23-6) -- to be re-read against the drawing before an order
DAC_PINS = {"VOUT": 1, "VSS": 2, "VDD": 3, "SDA": 4, "SCL": 5, "A0": 6}
# TPS7A2033PDBVR (TI SBVS338, DBV): R1's regulator
LDO_PINS = {"IN": 1, "GND": 2, "EN": 3, "NC": 4, "OUT": 5}

FIRMWARE_NOTES = (
    "I2C2, this board: U3 expander 0x20, U5 DAC 0x60, U6 bus switch 0x70. Converters U15-U18 are "
    "0x4C-0x4F behind the switch's channel 0, U14 is 0x4C behind channel 1: enable ONE channel at a time",
    "U3 emitter enables, strings 1-10 in order: P00, P01, P03, P04, P06, P07, P17, P16, P14, P13 (high = on; "
    "pulled down, so every emitter is off until the port is written). P12 = SHDNZ of all five converters "
    "(drive low to shut them down; left as an input it releases 10 ms after the 3.3 V rail; one converter "
    "sleeps by its own I2C register); the same line enables the emitter rail's regulator, so the rail is up "
    "whenever the converters are awake. P02, P05, P10, P11, "
    "P15 are spare (P15 is tied to ground on the board: an input, or low): set the open ones as outputs driven low at start-up (as each converter's unused "
    "GPIO1, by its GPIO register)",
    "Emitter rail: V = 4.62 - 1.11 x Vdac (U5 on 3.3 V). Emitter current = (V - 1.35) / 51 ohm: "
    "about 62 mA at Vdac 0, 0 below about 1.3 V of rail (Vdac 3.0 V). The DAC powers up at mid-scale "
    "from its EEPROM (a rail of about 2.8 V, 30 mA an emitter) and the rail comes up with SHDNZ, 10 ms after "
    "the 3.3 V rail: no emitter lights until its own enable is written",
    "TWO MODES, firmware's choice. STEADY: hold OPT_EMIT high, converters at 48 or 96 kHz with channel "
    "gain up (the 1 uF coupling blocks the resting level): the quiet mode, but room light that flickers in "
    "the infrared (incandescent, halogen) comes through. SWITCHED: R1's lock-in below, immune to room "
    "light, noisier (the converter's floor at the carrier)",
    "The gate OPT_EMIT is 48 kHz, 50 %, locked to FSYNC (R1's lock-in). Level can also be trimmed by "
    "the gate's on-time: the fundamental goes as sin(pi x duty)",
    "A stuck-high gate with the rail at maximum puts 0.20 W in each 0.25 W ballast and 84 mW in "
    "each emitter (160 mW rating): no damage, but firmware should drop the emitter enables when it stops the gate",
)


def _part(tag, name, value, desc, fp, pins):
    return Part(name=name, ref_prefix=tag.rstrip("0123456789AB"), ref=tag, tag=tag,
                dest="NETLIST", tool="skidl", value=value, description=desc, footprint=fp,
                pins=pins)


def _named(tag, value, desc, fp, pinmap):
    return _part(tag, value, value, desc, fp,
                 [Pin(num=n, name=nm, func=P) for nm, n in pinmap.items()])


def _two(tag, value, desc, a, b, fp, prefix="C"):
    p = Part(name=prefix, ref_prefix=prefix, ref=tag, tag=tag, dest="NETLIST", tool="skidl",
             value=value, description=desc, footprint=fp, pins=[Pin(num=1, func=P), Pin(num=2, func=P)])
    a += p[1]
    b += p[2]
    return p


def _res(tag, value, desc, a, b, fp=R0402):
    return _two(tag, value, desc, a, b, fp, prefix="R")


def _cap(tag, value, desc, a, b, fp=C0402):
    return _two(tag, value, desc, a, b, fp)


def _fet(tag, desc, g, s, d):
    q = Part(name="Q_NMOS", ref_prefix="Q", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
             value="AO3400A", description=desc + " (LCSC C20917)", footprint=SOT23,
             pins=[Pin(num=1, name="G", func=P), Pin(num=2, name="S", func=P), Pin(num=3, name="D", func=P)])
    g += q[1]
    s += q[2]
    d += q[3]
    return q


def _tp(tag, value, net):
    t = Part(name="TestPoint", ref_prefix="TP", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
             value=value, description="test pad, " + value,
             footprint="TestPoint:TestPoint_Pad_D1.0mm", pins=[Pin(num=1, func=P)])
    net += t[1]
    return t


def optical_board():
    gnd = Net("GND")
    v5, v5a, v3d, v3a, vled = Net("+5V"), Net("+5V_A"), Net("+3V3D"), Net("+3V3A"), Net("V_LED")
    for n in (gnd, v5, v3d, v3a):
        n.drive = Pin.drives.POWER
    mid = Net("MID")
    sda, scl = Net("I2C2_SDA"), Net("I2C2_SCL")
    sai_sck, sai_fs = Net("SAI_SCK"), Net("SAI_FS")
    sai_sd = [Net("SAI_SD%d" % (k + 1)) for k in range(5)]
    opt_emit = Net("OPT_EMIT")

    # ── J4: the ribbon, brain J4's ways pin for pin (a straight IDC ribbon: wire n = pin n) ────
    ways = harness.OPT_RIBBON
    rib = {"V5": v5, "GND": gnd, "SAI_SCK": sai_sck, "SAI_FS": sai_fs, "OPT_EMIT": opt_emit,
           "I2C2_SDA": sda, "I2C2_SCL": scl}
    rib.update({"SAI_SD%d" % (k + 1): sai_sd[k] for k in range(5)})
    j4 = _part("J4", "PZ1.27-2x10P TP", "PZ1.27-2x10P TP",
               "ribbon to the brain board's J4: 5 V in, the converters' clocks and five data lanes, "
               "the emitter gate, I2C2 (1.27 mm 2x10 vertical SMD, HX PZ1.27; on the UNDERSIDE, "
               "src/deck_v2_region.py)", RIBBON_FP,
               [Pin(num=i + 1, name=w, func=P) for i, w in enumerate(ways)])
    for i, w in enumerate(ways):
        rib[w] += j4[i + 1]

    # ── power: 5 V from the brain (its TPS2553 limits it to 1.6 A) ───────────────────────────
    # 10 uF / 10 V (2026-12-01): the 22 uF 0603 was a 6.3 V part at 82 % of its rating on 5.17 V
    _cap("C1", "10uF", "5 V entry bulk, at J4", v5, gnd, C0603)
    _cap("C2", "100nF", "5 V entry bypass, at J4", v5, gnd)
    # the analog and logic regulators sit behind a 2.2 ohm resistor, the pulsed emitter rail in
    # front of it. A RESISTOR, NOT R1's BEAD (2026-12-01, manual review M17): the BLM18KG601 is
    # about 1.6 uH below 1 MHz, and against the ~5 uF these capacitors keep at 5 V it resonates
    # near 56 kHz with a Q of about 3 -- it would LIFT the 48 kHz emitter carrier by some 10 dB
    # on its way to the regulators (R1 damped it with 1 ohm + 10 uF more; no room for those here).
    # 2.2 ohm into the same capacitors is a plain 14 kHz corner: 11 dB down at 48 kHz, no peak.
    # 0.175 A worst case (below) drops 0.39 V and burns 67 mW of its 100 mW; the regulators keep
    # 1.0 V of headroom at 4.75 V in. The brain board filters its own analog feed the same way.
    _res("R64", "2R2", "RC filter with C3: the regulators' 5 V, behind the emitter rail's pulses "
         "(LCSC C22939, 0603, 100 mW)", v5, v5a, "Resistor_SMD:R_0603_1608Metric")
    _cap("C3", "10uF", "filtered-side bulk for both 3.3 V regulators", v5a, gnd, C0603)
    u8 = _named("U8", "TPS7A2033PDBVR", "3.3 V logic regulator: converter IOVDD, expander, DAC, bus "
                "switch (LCSC C2862740)", SOT235, LDO_PINS)
    v5a += u8["IN"], u8["EN"]
    gnd += u8["GND"]
    v3d += u8["OUT"]
    Net("U8_NC").connect(u8["NC"])
    _cap("C4", "1uF", "U8 input", v5a, gnd)
    _cap("C5", "1uF", "U8 output", v3d, gnd)
    u9 = _named("U9", "TPS7A2033PDBVR", "3.3 V analog regulator, 7 uVrms: amplifiers, converter AVDD, "
                "MID (LCSC C2862740)", SOT235, LDO_PINS)
    v5a += u9["IN"]
    v3d += u9["EN"]            # the analog rail follows the logic rail up, as on R1
    gnd += u9["GND"]
    v3a += u9["OUT"]
    Net("U9_NC").connect(u9["NC"])
    _cap("C6", "1uF", "U9 input", v5a, gnd)
    _cap("C7", "1uF", "U9 output", v3a, gnd)
    _cap("C8", "10uF", "analog rail bulk", v3a, gnd, C0603)

    # ── MID: the amplifiers' virtual earth, R1's circuit (0.33 V, buffered, isolated from its bypass) ──
    mid_raw, mid_buf = Net("MID_RAW"), Net("MID_BUF")
    _res("R34", "9k09 1%", "MID divider, top: 0.33 V", v3a, mid_raw)
    _res("R35", "1k 1%", "MID divider, bottom", mid_raw, gnd)
    _cap("C114", "1uF", "MID divider bypass", mid_raw, gnd)
    u11 = _part("U11", "TLV9061", "TLV9061IDBVR", "MID buffer (LCSC C398358, SOT-23-5 / DBV pinout)",
                SOT235, [Pin(num=1, name="OUT", func=P), Pin(num=2, name="V-", func=P),
                         Pin(num=3, name="IN+", func=P), Pin(num=4, name="IN-", func=P),
                         Pin(num=5, name="V+", func=P)])
    mid_raw += u11["IN+"]
    mid_buf += u11["OUT"], u11["IN-"]
    gnd += u11["V-"]
    v3a += u11["V+"]
    _cap("C115", "100nF", "U11 supply bypass", v3a, gnd)
    _res("R42", "100R", "isolates the buffer from MID's bypass (feedback taken before it)", mid_buf, mid)
    _cap("C133", "10uF", "MID bypass: 0.33 ohm at the 48 kHz carrier", mid, gnd, C0603)

    # ── the emitter rail: 0.9 to 4.6 V by I2C ──────────────────────────────────────────────
    # U4's feedback node gets a third resistor from the DAC: V = 0.8 (1 + R1/R2) + (0.8 - Vdac) R1/R3
    # = 4.62 - 1.11 Vdac with 30k / 8k2 / 27k. The regulator's own loop does the regulating; the
    # DAC only moves its set point.
    led_adj, dac_out = Net("LED_ADJ"), Net("LED_DAC")
    u4 = _named("U4", "AP7361C-Y5-13", "emitter rail regulator, adjustable, 1 A (LCSC C507885; tab = GND)",
                "Package_TO_SOT_SMD:SOT-89-5", LDOADJ_PINS)
    v5 += u4["IN"]
    gnd += u4["GND"]
    vled += u4["OUT"]
    led_adj += u4["ADJ"]
    _cap("C9", "10uF", "U4 input", v5, gnd, C0603)
    for k in range(3):
        # the 10 V part (2026-12-01): the 6.3 V one stood at 82 % of its rating on a 4.74 V rail
        # (voltage_check). Still an 0603, for the height under the strings (see C0603 above)
        _cap("C%d" % (10 + k), "22uF/10V", "emitter rail bulk: ten emitters at 62 mA for 10 us droop it "
             "about 0.3 V", vled, gnd, C0603)
    _res("R60", "30k 1%", "emitter rail feedback, top", vled, led_adj)
    _res("R61", "8k2 1%", "emitter rail feedback, bottom", led_adj, gnd)
    _res("R62", "27k 1%", "the DAC's arm into the feedback node", dac_out, led_adj)
    u5 = _named("U5", "MCP4725A0T-E/CH", "12-bit I2C DAC: the emitter rail's set point (LCSC C144198, "
                "address 0x60)", SOT236, DAC_PINS)
    dac_out += u5["VOUT"]
    gnd += u5["VSS"], u5["A0"]
    v3d += u5["VDD"]
    sda += u5["SDA"]
    scl += u5["SCL"]
    _cap("C13", "100nF", "U5 supply bypass", v3d, gnd)
    _tp("TP21", "V_LED", vled)

    # ── I2C: pull-ups here (the J4 contract), the expander, the bus switch ────────────────────
    _res("R50", "4k7", "I2C2 SCL pull-up (one pair per bus, on this end)", scl, v3d)
    _res("R51", "4k7", "I2C2 SDA pull-up", sda, v3d)
    u3 = _named("U3", "XL9535QF24", "16-bit I2C expander: emitter enables, converter shutdowns, emitter "
                "rail enable (LCSC C5444301, address 0x20)",
                "Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm", XL_PINS)
    v3d += u3["VCC"]
    gnd += u3["GND"], u3["EP"], u3["A0"], u3["A1"], u3["A2"]
    scl += u3["SCL"]
    sda += u3["SDA"]
    Net("U3_INT_NC").connect(u3["INT"])
    _cap("C14", "100nF", "U3 supply bypass", v3d, gnd)
    u6 = _named("U6", "TCA9543APWR", "2-channel I2C switch: converters U15-U18 on channel 0, U14 on "
                "channel 1 (LCSC C2653307, address 0x70)", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm", SW_PINS)
    v3d += u6["VCC"], u6["RESET"], u6["INT0"], u6["INT1"]
    gnd += u6["GND"], u6["A0"], u6["A1"]
    scl += u6["SCL"]
    sda += u6["SDA"]
    Net("U6_INT_NC").connect(u6["INT"])
    _cap("C15", "100nF", "U6 supply bypass", v3d, gnd)
    branch = []
    for b in range(2):
        bs, bc = Net("ADC_SDA%d" % b), Net("ADC_SCL%d" % b)
        bs += u6["SD%d" % b]
        bc += u6["SC%d" % b]
        _res("R%d" % (52 + 2 * b), "4k7", "converter bus branch %d SCL pull-up" % b, bc, v3d)
        _res("R%d" % (53 + 2 * b), "4k7", "converter bus branch %d SDA pull-up" % b, bs, v3d)
        branch.append((bs, bc))

    # ── the emitter row: rail -> ballast -> emitter -> that string's enable FET -> the gated row ──
    led_row, gate = Net("LED_ROW"), Net("LED_GATE")
    # Q1 is a DMN2300UFB4 in a 1.0 x 0.6 package, not an AO3400A in SOT-23 (2026-12-01): the gap the
    # SOT-23 had under the board is two channels' sunlight drains now, and no other gap underneath
    # or on top takes one. 1.3 A, 0.175 ohm at 4.5 V (Diodes DS35269 p.2): ten emitters at the rail's
    # maximum are 0.62 A, under 0.1 W of its 0.5 W. Pads by position against the datasheet's top
    # view (p.1, read as an image): library pad 1 = gate, 2 = source, 3 (the long one) = drain.
    q1 = _named("Q1", "DMN2300UFB4-7B", "emitter row switch: the brain's 48 kHz gate (LCSC C154728, "
                "X2-DFN1006-3)", "Package_DFN_QFN:Diodes_DFN1006-3", {"G": 1, "S": 2, "D": 3})
    gate += q1["G"]
    gnd += q1["S"]
    led_row += q1["D"]
    _res("R36", "100R", "row switch gate series", opt_emit, gate)
    _res("R38", "100k", "emitters off while the brain is in reset or the ribbon is out", gate, gnd)
    for i in range(1, STRINGS + 1):
        # THE PORTS IN PAIRS WITH A SPARE PIN BETWEEN (2026-12-02): a 0.5 mm pin row takes one 0.6 mm
        # via per 0.73 mm, so six used pins side by side had sites for four -- the expander's enables
        # were open on every route (ob38-ob47). Two used, one spare, two used on each of three faces:
        # the pair's vias stand 0.74 apart in one row 0.55 past the pads (expander_fan below).
        port = EMIT_PORTS[i - 1]
        en, a, k = Net("EMIT_EN%d" % i), Net("LED_A%d" % i), Net("LED_K%d" % i)
        en += u3[port]
        # 51 ohm on a 0.25 W 1206: 62 mA and 0.20 W at the rail's maximum with the gate stuck on.
        # THE SAME VALUE ON EVERY STRING (gauge agnostic): level is firmware's
        # a 0.5 W 1206 (2026-12-01): at the rail's worst-case maximum (4.74 V, a 1.15 V emitter) the
        # ballast carries 70 mA = 0.25 W, the whole rating of the plain 0.25 W part (voltage_check)
        _res("R%d" % i, "51R/0.5W", "emitter ballast, string %d: (V_LED - 1.35) / 51" % i, vled, a, R1206)
        d = _part("D%d" % i, "LED_IR", "VSMB2000X01",
                  "IR emitter 940 nm, +-12 deg, reverse gullwing: under the board, dome up through "
                  "a plated hole on string %d's line (LCSC C5137034)" % i, EMITTER_FP,
                  [Pin(num=1, name="K", func=P), Pin(num=2, name="A", func=P),
                   Pin(num=3, name="BARREL", func=P)])
        a += d["A"]
        k += d["K"]
        gnd += d["BARREL"]         # the plated hole: the light block, and a shield
        _fet("Q%d" % (10 + i), "emitter enable, string %d" % i, en, led_row, k)
        _res("R%d" % (10 + i), "10k", "string %d's emitter off until the expander is written" % i, en, gnd)

    # ── twenty amplifiers: one dual a string, R1's circuit and values ─────────────────────────
    # Photodiode at zero bias: anode on MID, cathode on the summing node, so the output rises
    # from MID with light.
    # 47k / 10 pF, NOT R1's 249k / 2.2 pF (2026-12-01): the VEMD8081 collects 18-20 times the light of
    # the 0805 part (ray trace, scratchpad optray3d/report_bigpd.txt: 2.6-7.8 uA at rest at 20 mA with
    # the string 4.0 above the board). Worst case to the rail: 62 mA emitter, tin-plated heavy string,
    # board 1 mm high: about 45 uA, plus 5 uA of room light = 50 uA x 47k = 2.35 V of the 2.9 V above
    # MID. 47k's own noise (0.59 pA/rtHz) is under the light's shot noise from 0.55 uA up, so every
    # gauge is shot-limited. 10 pF: the 50 pF photodiode (0 V) and a 10 MHz amplifier need about
    # 4.5 pF for 45 deg; 10 pF puts the pole at 339 kHz, clear of the 48 kHz carrier's 3rd harmonic.
    tia_out = {}
    for i in range(1, STRINGS + 1):
        u = _part("U%d" % (20 + i), "TLV9062", "TLV9062IDGKR",
                  "dual op-amp, the two amplifiers of string %d (LCSC C398356)" % i,
                  "Package_SO:VSSOP-8_3x3mm_P0.65mm", [Pin(num=n, func=P) for n in range(1, 9)])
        v3a += u[8]
        gnd += u[4]
        _cap("Cd%d" % i, "100nF", "string %d amplifier supply bypass" % i, v3a, gnd)
        # (underneath since 2026-12-02, the cell mirrored in Y: pins 5-7 are the -Y row there)
        for side, (o, inn, inp) in (("A", (7, 6, 5)), ("B", (1, 2, 3))):
            n = "%d%s" % (i, side)
            summing, out = Net("TIA_IN_" + n), Net("TIA_OUT_" + n)
            pd = _named("PD" + n, "VEMD8081", "PIN photodiode, 5.4 mm2, string %d side %s: on top, %.2f mm "
                        "from the emitter's hole, long side along the string (LCSC C3001848)"
                        % (i, side, PD_OFFSET), PD_FP, PD_PINS)
            mid += pd["A"], u[inp]
            summing += u[inn], *[pd[k] for k in PD_PINS if k != "A"]
            out += u[o]
            _res("Rf" + n, "47k 1%", "amplifier feedback, string " + n, summing, out)
            _cap("Cf" + n, "10pF", "amplifier feedback, string %s: C0G, 339 kHz pole" % n, summing, out)
            # THE SUNLIGHT DRAIN (2026-12-01, the user: daylight must not blind the pickup, a cover over
            # the strings is not wanted, and indoor performance comes first). Daylight is a steady
            # photocurrent far over the 50 uA the amplifier has room for (estimates: open shade
            # 150 uA, direct sun 1.6 mA). An N-FET follower from +3V3A feeds that steady current into
            # the summing node through Rd; its gate is 0.6 of the amplifier's own output (Rg / Rk),
            # held by Cg, so the loop only acts below about 10 Hz and the string's signal still sees
            # the full 47k. It removes the steady current, NOT its shot noise.
            # THE 0.6 DIVIDER keeps the FET off indoors. Scratchpad drain/sim2.py (subthreshold model,
            # Vth 0.5-1.0 V, Diodes DS35101 p.2): with the gate on the whole output a low-threshold
            # FET already drains 21 % of an 8 uA resting current (+0.7 dB noise) and half of 16 uA
            # (+1.6 dB); at 0.6 it drains nothing at 8 uA and 0-8 % at 16 uA (+0.3 dB at worst), and
            # with Rd 470 the output still rests at 2.8-3.6 V at 1.6 mA (clear of the rail at 1.0 mA
            # for every threshold, at 1.6 mA for Vth up to 0.75). Passing through the turn-on region
            # costs up to 1.7 dB against the light's own shot noise, less above it.
            # 200k / 300k: 120k at the gate, 0.12 V for the protected gate's 1 uA worst-case leak.
            # 10 uF: corner (1 + T) / (2 pi 120k Cg) with T = 0.6 x 47k / 470 = 60 is 8 Hz, about
            # 12 Hz once the capacitor has sagged under bias -- and only while the FET is on.
            dg, dsrc = Net("DRAIN_G_" + n), Net("DRAIN_S_" + n)
            qd = _named("Qd" + n, "DMG1012T-7", "sunlight drain, string %s: N-FET follower, Vth 0.5-1.0 V "
                        "(LCSC C20512, SOT-523)" % n, "Package_TO_SOT_SMD:SOT-523", {"G": 1, "S": 2, "D": 3})
            dg += qd["G"]
            dsrc += qd["S"]
            v3a += qd["D"]
            _res("Rd" + n, "470R", "sunlight drain's source resistor, string " + n, dsrc, summing)
            _res("Rg" + n, "200k 1%", "sunlight drain's gate divider, top, string " + n, out, dg)
            _res("Rk" + n, "300k 1%", "sunlight drain's gate divider, bottom, string " + n, dg, gnd)
            _cap("Cg" + n, "10uF", "sunlight drain's gate filter, string %s: 8 Hz corner" % n, dg, gnd)
            # NO PROBE PAD on the output (2026-12-01; R1 and the first R2 draft had twenty, TP1-TP20,
            # +X of the photodiodes): each one dragged its output across the photodiode column, and
            # every output is already seen whole through its converter over USB (the project's rule:
            # a probe pad OR USB). A scope tip still lands on Rf's output-side land.
            tia_out[(i, side)] = out
    _tp("TP22", "MID", mid)
    _tp("TP23", "GND", gnd)

    # ── five converters, R1's circuit (SBAS993B Fig 165 less the four 100 nF) ─────────────────
    # ONE shutdown line for the five (2026-12-01): five lines down a 7.5 mm column were five of the
    # tracks the first route had no room for, and each converter still sleeps on its own over I2C
    shdnz = Net("SHDNZ")
    shdnz += u3["P12"]
    _res("Rs11", "10k", "converters' SHDNZ pull-up", shdnz, v3d)
    _cap("Cs19", "1uF", "SHDNZ release delay: 10 ms after the logic rail (SBAS993B Fig 169)", shdnz, gnd)
    # THE EMITTER RAIL'S ENABLE IS THIS LINE TOO (2026-12-09, the six-layer board): its own line from the
    # expander (LED_EN, P11, with a 100k pull-down R63) was 107 mm from one end of the board to the other and
    # the one net six layers had no room for. Converters awake = rail on, the same sense; the emitters stay
    # off at power-up by their own enables' pull-downs, and firmware still has those, the DAC and this line.
    shdnz += u4["EN"]
    for port in ("P02", "P05", "P10", "P11"):
        Net("U3_%s_NC" % port).connect(u3[port])
    # P15 IS GROUNDED (2026-12-03): the ground via for string 10's gate parts (Cg10A, Rk10A) stands in this
    # spare pin's land, the one spot there that is clear on every layer. An input at reset, so a grounded
    # pin draws nothing; FIRMWARE: leave P15 an input or drive it LOW, never high.
    gnd += u3["P15"]
    adcs = []
    for kk in range(5):
        tag = kk + 1
        # TLV320ADC5140 since 2026-12-09 (owner: cheaper parts are welcome if well stocked and as good). The ADC3140
        # C1852021 had 235 at the fab against the 25 an order of five boards takes; the ADC5140 has 1,299 and costs a
        # little less. TI's device comparison table (ADC5140 datasheet p.3) calls the ADC3140 / 5140 / 6140 pin, package
        # and control-register compatible, direct replacements for each other; dynamic range 108 dB against 106.
        # Same pin table and absolute maximum ratings, read side by side. No copper or firmware change.
        u = _named("U%d" % (14 + kk), "TLV320ADC5140IRTWR", "4-channel audio converter: strings %d and "
                   "%d (LCSC C2876368; the ADC3140 C1852021 is the same pinout)" % (2 * kk + 1, 2 * kk + 2), ADC_FP, ADC_PINS)
        adcs.append(u)
        areg, vref, dreg = Net("ADC%d_AREG" % tag), Net("ADC%d_VREF" % tag), Net("ADC%d_DREG" % tag)
        v3a += u["AVDD"]
        areg += u["AREG"]
        vref += u["VREF"]
        gnd += u["AVSS"], u["EP"]
        Net("ADC%d_MICBIAS_NC" % tag).connect(u["MICBIAS"])
        Net("ADC%d_GPIO1_NC" % tag).connect(u["GPIO1"])
        shdnz += u["SHDNZ"]
        b, addr = ADC_BUS[kk]
        a1, a0 = divmod(addr, 2)
        (v3d if a1 else gnd).__iadd__(u["ADDR1"])
        (v3d if a0 else gnd).__iadd__(u["ADDR0"])
        bs, bc = branch[b]
        bc += u["SCL"]
        bs += u["SDA"]
        v3d += u["IOVDD"]
        sai_sd[kk] += u["SDOUT"]
        sai_sck += u["BCLK"]
        sai_fs += u["FSYNC"]
        dreg += u["DREG"]
        for j, val, net in ((1, "1uF", v3a), (3, "10uF", areg), (5, "1uF", vref), (6, "10uF", dreg),
                            (8, "10uF", v3d)):
            _cap("Cs%d%d" % (tag, j), val, "U%d supply / reference bypass (SBAS993B Fig 165)" % (14 + kk),
                 net, gnd)
    # COUPLING 1 uF, NOT R1's 10 nF (2026-12-01). 10 nF into the converter's 2.5-20 k input passes
    # the 48 kHz carrier and nothing below about 800 Hz: the board could only run switched, and
    # R1's bench floor there (3 counts of 30 k, docs/optical-r1-bench-findings.md) caps the string
    # at 46-58 dB however much light there is, because the resting level fills the converter and the
    # string moves it 2-8 %. With 1 uF (8 Hz at 20 k) firmware may also hold the emitters ON: the
    # capacitor then blocks the resting level, the converter's gain lifts the string signal, and
    # it works in the audio band where it is rated 106 dB. Switched mode still passes. The
    # capacitor carries almost no audio voltage (corner 8 Hz), so X5R's voltage coefficient and
    # microphony stay out of the signal.
    for ch in range(20):
        i, side = ch // 2 + 1, "A" if ch % 2 == 0 else "B"
        kk, s_in = ch // 4, ch % 4 + 1
        pos, neg = Net("ADC%d_IN%dP" % (kk + 1, s_in)), Net("ADC%d_IN%dM" % (kk + 1, s_in))
        _cap("Ci%d%d" % (kk + 1, s_in), "1uF", "string %d%s -> U%d IN%dP" % (i, side, 14 + kk, s_in),
             tia_out[(i, side)], pos)
        pos += adcs[kk]["IN%dP" % s_in]
        _cap("Cm%d%d" % (kk + 1, s_in), "1uF", "U%d IN%dM -> GND (single-ended, TI Fig 31)"
             % (14 + kk, s_in), neg, gnd)
        neg += adcs[kk]["IN%dM" % s_in]
    _tp("TP24", "3V3A", v3a)
    _tp("TP25", "3V3D", v3d)


# Board, instrument frame. OWNER 2026-12-01: "you can make the call for how the plastic should be
# designed to fit our ideal optical board ... The optical pickup top panel and pcb can extend into
# that space [the 10.6 mm the pickup plate reserves for its screw] and sit on top of the panel
# installed there". So the board grows -X by EXT_X over the neighbouring panel instead of growing at
# the -Y end, which is under the picking hand (lead, branner):
#   x -32.16 - EXT_X .. -20.75, y -49.0 .. +64.5; the sensor row at x -28.0, string lines at
#   y +-4.682, +-14.045, +-23.409, +-32.772, +-42.135 (string 1 at +42.135).
#   One trench under the ORIGINAL strip only, x -30.66..-22.25, 3.0 deep, stopping 2.0 short of each
#   end: back-side parts up to 2.5 tall inside it; the rest of the underside is bare (it rests on
#   plastic). Top side: 1.10 under the strings (y < 47), 2.0 at the +Y end.
#   J4 on the underside at the +Y end, centre (-26.46, +54.0), pin 1 toward -Y (lead).
# THE NARROW BOARD (owner 2026-12-02, evening): "we only really need 1.6mm +x of the pickup cavity
# opening versus the 10.618 we have now ... the optical board only extend 1.6mm over the neighboring
# top panel towards -x. I'm thinking we should deprioritize room for picks and let components go on
# top", and "we could also extend the board +x and have it overlap the endplate ... That would let us
# grow the board +x by about 3.25mm". So EXT_X is 1.6 (it was 10.0) and the +X edge lies OVER_ENDPLATE
# over the endplate: 16.26 wide. Top-side parts stand under the comb's walled lid (src/optical_comb.py);
# the underside carries parts from the -X edge to x -20.5 (the endplate's face is at -20.2) and rests on
# the endplate from there to the +X edge. What stands where: elec/optical_board_placement.json (the
# column plan is in tools/prelay/narrow_place.py, which wrote it).
# Board frame: centre origin, +X = instrument +X, +Y = instrument +Y.
EXT_X = 1.6
OVER_ENDPLATE = 4.55        # TRIAL 2026-12-09 (was 3.25): 0.5 short of the bridge bearing
BOARD_X = (-32.16 - EXT_X, -20.75 + OVER_ENDPLATE)
# THE MOUNT (quality A35, owner 2026-12-03: "placement is critical ... if we can't get well defined
# plastic retention we may need two screws"). A pocket round the outline cannot hold it: the routed
# edge is +-0.2 and a printed sliding fit wants 0.20-0.35 a side (brenner). So the board is located by
# TWO HOLES on printed pins in the plinth -- round at the +Y end (x and y), a slot long in Y at the -Y
# end (rotation only) -- and held down by the comb lid, which takes a screw ear past each end
# (src/optical_comb.py). No screw passes through the board. The routed board had no clear spot for a
# hole on either face at either end, so it grows MOUNT_EXT past each old end (y -49.0 and +64.5); the
# same at both, so the board's centre, and every coordinate laid in its frame, stays where it was.
# The -Y end is under the picking hand, which is why the board did not grow there before (above):
# 5.5 of board and a lid ear is what the mount costs there (brenner: only the plinth is past it).
MOUNT_EXT = 3.8                   # past the old -Y end: a 3.00 hole with 1.25 of board either side
# THE +Y END IS 2.0 SHORTER (owner 2026-12-04: "for the screw that holds the comb we should move that to
# the +y side so we can keep the -y side more clear for the picking hand"). The lid's one screw stands
# outside the board at +Y and needs 8.2 mm of plastic there (branner: seat gap, wall, insert, wall)
# where the deck had 6.25; so the board ends at instrument y 68.0, not 70.0, and the round hole moves
# 2.0 toward the middle (instrument y 65.25, still 2.75 from the end). The -Y end carries the lid's
# hook instead of a screw. The board's centre moves 1.0 toward -Y with it: every coordinate laid in
# the board's frame (placement and pre-laid copper) was shifted +1.0 in y on the same day.
# THE 2.0 CAME BACK 2026-12-09 (owner: "instead of a plastic nub and then an M3 further +y ... just have the M3 go
# through the board directly"): the lid's screw now passes through the board's round hole, so the ear and its
# 8.2 mm of plastic past the board are gone, and the hole has to stand clear of J4's ribbon socket underneath
# (Samtec FFSD, 2.05 longer than the header at each end): at instrument y 65.25 the screw's insert would have
# opened into the socket's end. The board ends at instrument y 70.0 again and the hole is at 67.25, 2.75 from
# the end. The board's centre moves 1.0 back toward +Y: placement and pre-laid copper shifted -1.0 in y that day.
MOUNT_EXT_PY = -0.96                # past the old +Y end
MOUNT_HOLE_D = 3.00               # the -Y slot's width: 3.00 for a 2.80 printed pin (brenner)
# THE +Y HOLE TAKES THE LID'S M3 (owner 2026-12-09: "instead of a plastic nub and then an M3 further +y ... just have
# the M3 go through the board directly"). One screw through the lid's ear, this hole and into the insert in the
# plinth under it: it holds the lid, clamps the board and is the board's x / y locator in place of the +Y pin.
# 3.10: an M3 thread is 2.87-2.98 over its crests and the fab drills an unplated hole to +-0.05, so the screw
# always passes and the board has at most 0.14 of play a side on it (the printed pin had 0.10 plus its print error).
# Nothing but ground pour within 3.2 mm of its centre on any layer (read from run ob198 before the move).
MOUNT_SCREW_D = 3.10
MOUNT_SLOT_L = 3.5                # the -Y slot along Y. 4.0 until 2026-12-10: on the short board the port expander's
#                                   lands stood 0.01 mm from a 4.0 slot's +Y end. It is the lid screw's clearance
#                                   now (the edge notch locates), 3.4 wide, so +-0.25 along Y matches +-0.2 across
OLD_Y = (-49.0, 64.5)
BOARD_Y = (OLD_Y[0] - MOUNT_EXT, OLD_Y[1] + MOUNT_EXT_PY)
ORIGIN_INSTRUMENT = ((BOARD_X[0] + BOARD_X[1]) / 2.0, (BOARD_Y[0] + BOARD_Y[1]) / 2.0)
SENSOR_X = -28.0
_HY = (BOARD_Y[1] - BOARD_Y[0]) / 2.0
PIN_INSTRUMENT_Y = 60.74       # TRIAL: the +Y pin hole, -Y of the turned ribbon header (owner 2026-12-09)
MOUNT_PIN_XY = (0.0, round(PIN_INSTRUMENT_Y - ORIGIN_INSTRUMENT[1], 3))            # board frame: the round hole, +Y end
MOUNT_SLOT_XY = (0.0, round(-_HY + 2.6, 3))         # ...and the slot's centre, -Y end


def _slot(cx, cy, d, length, n=8):
    """An obround d wide and `length` long in Y as one closed outline, and its box for the router."""
    import math
    r, h = d / 2.0, (length - d) / 2.0
    top = [(cx + r * math.cos(math.pi * k / n), cy + h + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    bot = [(cx - r * math.cos(math.pi * k / n), cy - h - r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    return {"poly": [[round(x, 4), round(y, 4)] for x, y in top + bot],
            # grown 0.35: with layout's own 0.15 that keeps copper 0.5 back from the slot (brenner)
            "rects": [[cx - r - 0.35, cy - length / 2.0 - 0.35, cx + r + 0.35, cy + length / 2.0 + 0.35]]}


MOUNT_SLOT = _slot(MOUNT_SLOT_XY[0], MOUNT_SLOT_XY[1], MOUNT_HOLE_D + 0.4, MOUNT_SLOT_L)
# TRIAL 2026-12-09: THE -Y END IS LOCATED BY A NOTCH IN THE BOARD'S END EDGE on a printed tooth of the plinth (the
# owner's "C cut out at the board edge", used for the locator: it costs no length). The screw's slot above is then
# plain clearance (3.4 wide). The tooth stops the board turning about the +Y pin; open toward -Y, so the 106 mm
# between the two takes no tolerance.
NOTCH_X, NOTCH_W, NOTCH_D = 4.5, 3.0, 1.2        # board frame: its middle, width, depth
_HXB = (BOARD_X[1] - BOARD_X[0]) / 2.0
OUTLINE_POLY = [[-_HXB, -_HY], [NOTCH_X - NOTCH_W / 2.0, -_HY], [NOTCH_X - NOTCH_W / 2.0, -_HY + NOTCH_D],
                [NOTCH_X + NOTCH_W / 2.0, -_HY + NOTCH_D], [NOTCH_X + NOTCH_W / 2.0, -_HY], [_HXB, -_HY],
                [_HXB, _HY], [-_HXB, _HY]]
OUTLINE_POLY = [[round(x, 4), round(y, 4)] for x, y in OUTLINE_POLY]
STRING_Y = tuple(4.682 + 9.3635 * k for k in (4, 3, 2, 1, 0)) + tuple(-4.682 - 9.3635 * k for k in range(5))
# THE STRING IS 4.0 mm ABOVE THE BOARD TOP, AND THE PHOTODIODES 3.05 OUT (2026-12-01, 3-D ray trace,
# scratchpad optray3d/). At 2.2 mm / 3.6 mm -- the first R2 geometry -- both signals pass through
# zero near a 0.76 mm string; from 3.0 to 5.0 mm the sum of the pair answers vertical motion at about
# 1.8 % of its resting level per 50 um for every gauge, and the difference keeps one sign. branner
# sets optical_pickup.PCB_TOP = 12.00 for it (strings' undersides 16.0). 3.05: the model's best is
# 2.9-3.1; at 3.05 the lands clear the emitter hole's ring by 0.24 and the next string's by 0.33.
STRING_GAP = 4.0
PD_OFFSET = 3.05         # photodiode centre from its string's line, along Y; one number, every string
J4_INSTRUMENT = (ORIGIN_INSTRUMENT[0] + 1.9, 52.14)   # TRIAL: turned 90 degrees, last at the +Y end
def _prelaid_list(key):
    """a list out of the pre-lay file (none without the file)"""
    path = os.environ.get("OPTICAL_PRELAID", os.path.join(_ELEC_DIR, "optical_board_prelaid.json"))
    if os.environ.get("OPTICAL_NO_PRELAID") or not os.path.isfile(path):
        return ()
    return tuple(json.load(open(path)).get(key, ()))


def _prelaid_stitched():
    """pads the pre-lay file stitches itself (its "stitched" list); none without the file"""
    path = os.environ.get("OPTICAL_PRELAID", os.path.join(_ELEC_DIR, "optical_board_prelaid.json"))
    if os.environ.get("OPTICAL_NO_PRELAID") or not os.path.isfile(path):
        return ()
    return tuple(json.load(open(path)).get("stitched", ()))


BOARD_NOTES = {
    "name": "optical_board",
    "silk_name": "OPTICAL BOARD", "silk_rev": "r2",
    # footprint graphics moved to the fab layer (cadkit A18): no ink round the optics, and the
    # converters' and the DAC's own outlines lie on the capacitors that stand at their pins
    "strip_silk": ("D", "PD", "U14", "U15", "U16", "U17", "U18", "U5"),
    # ...but ink only has to keep out of the comb's cells: the photodiodes stand in black walls, and
    # everything else on top is under the comb's guard or the endplate's shelf (elec/silk.py)
    "silk_dark": ("PD",), "silk_optics_clr": 1.5,
    # the ribbon header's way-1 dot may stand inside its own courtyard: under the board the trench
    # is as wide as the header, and every site beside way 1 is inside that outline
    "silk_mark_in_body": {"J4": "the header fills the trench's width: no site beside way 1 outside its own courtyard"},
    "outline_mm": (round(BOARD_X[1] - BOARD_X[0], 3), round(BOARD_Y[1] - BOARD_Y[0], 3)),
    # the two locating holes, on the board's centre line, 2.75 in from each end
    "cutouts": [{"xy": MOUNT_PIN_XY, "d": MOUNT_HOLE_D}],
    "outline_slots": [MOUNT_SLOT],
    "outline_poly": OUTLINE_POLY,
    "mounting": {
        "into": "the optical panel's plinth, flat, with its +X strip on the +X endplate's seat "
                "(src/deck_v2_region.py); the comb lid on top (src/optical_comb.py)",
        "locate": {
            "x": {"by": "the lid's M3 in the round hole at +Y (3.10 hole, thread 2.87-2.98 over its crests) "
                        "and the -Y printed pin in its slot (2.80 pin, 3.00 slot)", "play": 0.14},
            "y": {"by": "the lid's M3 in the round hole alone; the -Y slot leaves y free",
                  "play": 0.14},
            "z": {"by": "the plinth, its posts and the endplate's seat under the board; the comb "
                        "lid's feet on its top face"},
        },
        "retain": [{"by": "part", "what": "the comb lid: one M3 through the lid and the board's round hole "
                                          "at +Y into a heat-set insert in the plinth, and a tab under a "
                                          "printed lip past the -Y end (owner 2026-12-09)"}],
        # across the strings each photodiode sits 3.05 from its string and the ray trace's best band
        # is 2.9-3.1; along them the photodiode is 4.8 long. Firmware calibrates per string, so above
        # all it must not move.
        "critical_mm": 0.15,
    },
    "board_x_instrument": list(BOARD_X), "board_y_instrument": list(BOARD_Y),
    "origin_instrument": list(ORIGIN_INSTRUMENT),
    "sensor_x": round(SENSOR_X - ORIGIN_INSTRUMENT[0], 3),
    "string_y": [round(y - ORIGIN_INSTRUMENT[1], 4) for y in STRING_Y],
    "pd_offset": PD_OFFSET,
    "pd_optical_dx": PD_OPTICAL_DX,
    "string_gap": STRING_GAP,
    "j4_xy": [round(J4_INSTRUMENT[0] - ORIGIN_INSTRUMENT[0], 3), round(J4_INSTRUMENT[1] - ORIGIN_INSTRUMENT[1], 3)],
    "trench": {"x": [round(-30.66 - ORIGIN_INSTRUMENT[0], 3), round(-22.25 - ORIGIN_INSTRUMENT[0], 3)], "end_margin": 2.0,
               "max_height": 2.5},
    # SIX LAYERS (owner 2026-12-09: "get the board routed with only 6 layers", after eight since 2026-12-02).
    # What made six close: the ten emitter enables -- static lines, a third of the eight-layer board's inner
    # copper -- run in the +X strip of the +3V3A plane's own layer, where no part draws from that plane (every
    # +3V3A pin is at board x < 4; the strip is x >= 4.2, over the endplate's seat), and the board is 1.3 mm
    # wider there. JLCPCB's quote page, 10 boards of this size, 2026-12-02: $36.40 on six, $103.30 on eight.
    #   F.Cu  parts, the summing nodes, short signals     In1  GND plane
    #   In2   signals                                      In3  signals
    #   In4   +3V3A plane; in its +X strip the emitter enables
    #   B.Cu  emitters, amplifiers, converters, signals, GND pour
    # Both faces lie 0.1 mm from a plane (JLC06161H-3313: 0.10 / 0.55 / 0.11 / 0.55 / 0.10), so the summing
    # nodes on F and the amplifiers' and converters' pins on B are screened from the two signal layers.
    "layers": 6,
    "zones": [["GND", "F.Cu", 0.2], ["GND", "In1.Cu", 0.2], ["+3V3A", "In4.Cu", 0.2], ["GND", "B.Cu", 0.2]],
    # In4 is NOT declared a plane layer: the flow's router leaves a declared plane's tracks out of its picture,
    # and read the enables there as unrouted. It is a signal layer that carries the +3V3A pour.
    "plane_layers": ["In1.Cu"],
    "stitch_nets": ["GND"],
    # 0.2 mm pour to other copper: 414 signal vias stand in the ground plane, and at 0.3 their rings merge into
    # six slots over 4 mm (longest 7.2); at 0.2 none is over 3.4 (measured 2026-12-03)
    "zone_clearance": 0.2,
    # the ribbon header's pin 10: the only site for its via is under the rail's ferrite, and a
    # keep-clear there splits the +X strip so the rail's parts no longer seat (place_init, 2026-12-01).
    # It reaches ground through the back pour in the 1.5 mm lane between the header's rows, to pins 7
    # and 13 across the lane; the header's seven other ground pins keep their vias
    #
    # the pre-lay file's "pour_only" lands (narrow board, 2026-12-03): ground lands of top-side parts with no
    # via site beside them -- the sunlight drains' gate dividers and gate capacitors (300k, and a filter
    # capacitor behind 120k), the emitter enables' 100k pull-downs, all over or beside the via-free +X edge
    # corridor, and four more over the ribbon header's lands (R35, R38, Q1.2). Microamp loads (R35: the
    # MID divider's 1.6 mA); they reach ground through the top pour, which runs unbroken down the corridor.
    # Six layers (2026-12-09) adds: the B siblings of those gate dividers and capacitors (the enables' lanes on
    # In4 take the via sites under them); U11.2, the MID buffer's supply return (0.5 mA, on the top pour); and
    # J4.3 / J4.5, two of the ribbon header's eight ground pins, whose lands lie in the back pour between
    # pins that keep their vias (7, 13, 15, 17, 20). The board's own connectivity check still has to find
    # every one of them joined.
    "stitch_exceptions": ("J4.10",) + _prelaid_list("pour_only")
    # pads whose stitching site the pre-laid tracks crowd: the pre-lay file carries each one's own
    # stub and ground via (copied from the placed board it was drawn on) and lists the pads
    + _prelaid_stitched(),
    "track_mm": 0.15,
    # 0.45 pad / 0.20 hole: the narrow board runs out of via SITES long before it runs out of track room
    # (2026-12-03: at 0.60 the inner layers stood nearly empty and one converter pair's cell would not
    # close; at 0.45 a via fits between the photodiode's rows and beside the 0.5 mm pins). JLCPCB's own
    # limit for no surcharge: a 0.2 or 0.25 hole costs more only under a 0.45 pad (capabilities page,
    # read 2026-12-03); 1.6 mm board, 8:1 aspect.
    # 2026-12-10 (owner: try 0.3): THE HOLE IS 0.30 IN THE SAME 0.45 LAND. The order page charges for any hole
    # under 0.3 whatever the land (17.57 USD on five, and the form then adds a Kelvin test and TG155: 38 USD in
    # all), so the sentence above about "only under a 0.45 pad" is the capabilities page, not the bill. No copper
    # moved for it: the ring is 0.075 (the fab asks the land 0.1 over the hole, prefers 0.15: this is 0.15) and
    # the nearest foreign copper to a hole is 0.203 (the fab asks 0.20; 130 places are under 0.25). KiCad's own
    # defaults are 0.10 and 0.25, so DRU below restates both at what the fab publishes, for vias only.
    "via_mm": (0.45, 0.30),
    "order_options": {
        "soldermask": "green, the fab's default (owner 2026-12-10). Black until then, as R1, to send less of the "
                      "emitter's light back off the board; with each emitter in its own chimney, each photodiode in "
                      "its own black-walled cell and the filter above, the mask's share was judged not worth 33 USD. In green the page offers Economic assembly: keep Standard, the board has parts on both sides.",
        "silkscreen": "white (default)",
        "finish": "ENIG (the page opens on OSP; both HASL choices are greyed out for this board, read 2026-12-10, and would not be wanted: fine-pitch lands and filled vias). 17-19 USD on ten boards.",
        "min_via": "0.3 mm / (0.4 / 0.45 mm), the page's default and free: every via is a 0.30 hole in a 0.45 land (since 2026-12-10; the 0.2 mm hole cost 17.57 USD on five and brought a Kelvin test and TG155 with it).",
        "via_covering": "Epoxy Filled & Capped (POFV) -- REQUIRED: sixteen-odd ground and supply vias stand in solder lands (quality.fab via_in_pad); open, they wick the joint. No charge at JLCPCB on six layers and over.",
    },
    "refs_on_fab": True,
    "silk_refs": ["U"],
    "firmware_notes": list(FIRMWARE_NOTES),
    "qty_per_instrument": 1,
    "open_items": [
        "EMITTER LINKS BESIDE THE SUMMING NODES (left as placed, 2026-12-04): on the finished board "
        "tools/prelay/eco/couple.py reads 14.1 mm of LED_K / LED_A copper and 9.1 mm of LED_ROW within 0.6 mm of an "
        "amplifier input, closest 0.15 mm (LED_K2 / 4 / 6 / 8, 3.1 mm each beside a cathode land); SAI is down to "
        "2.5 mm at 0.40 and I2C to 0. Why it is left: these nets switch WITH the carrier (rail to ground, about "
        "3.6 V, 48 kHz), so what they put into an input is a fixed charge at each edge, the same every cycle -- "
        "an offset on the carrier, not noise. Size, with a pessimistic 0.03 pF a mm of side-by-side copper: "
        "0.09 pF x 3.6 V = 0.33 pC an edge = 31 nA averaged over the lit half-cycle, against a photocurrent "
        "of tens of uA (0.1-0.3 %); the lock-in turns it into DC, which the audio path does not pass. Only its "
        "variation is noise: the rail's ripple and jitter, parts in a thousand of 31 nA, under the 0.36 nA of "
        "shot noise that 20 uA makes in 20 kHz. The capacitance is an estimate, not extracted. FIRST-BOARD "
        "CHECK: emitters gated with the photodiodes covered -- the output at the carrier is this feedthrough; "
        "more than 1 % of a string's lit level means the cell is re-placed",
        "the VEMD8081's and VSMB2000X01's TAPE orientation has not been read; their rotation was read in "
        "the fab's preview 2026-12-03 (optical_manual M2) and the fab confirms placement before the run",
        "the ten TLV9062's rotation was NOT seen in the fab's preview (no model drawn): look at the fab's "
        "placement confirmation for U21-U30, pin-1 dot on our pad 1",
        "MECHANICAL: filter strip (infrared-pass acrylic, 1 mm: elec/prices.json filter_strip_ir) over the "
        "photodiodes in the black comb lid (src/optical_comb.py); neither changes the board",
        "BENCH, not a board change: the pair's difference signal (sideways motion, the noise-cancelling "
        "mix) changes sign with string gauge in the ray trace, null gauge unknown. Both photodiodes of "
        "every string are digitised separately, so firmware picks the mix per string at calibration and "
        "uses the sum where a gauge sits at the null. Measure on R2 by swapping gauges on one string; "
        "moving the photodiodes (PD_OFFSET) is the next-revision fix if a common gauge lands on the null",
    ],
}


# ── cadkit's quality declarations (PCB_QUALITY.md) ──────────────────────────────────────────────
_AMP = ["U%d" % (20 + i) for i in range(1, STRINGS + 1)]
_ADC = ["U%d" % (14 + k) for k in range(5)]
_CH = ["%d%s" % (i, sd) for i in range(1, STRINGS + 1) for sd in "AB"]
QUALITY = {
    # A36 (owner 2026-12-04: the board must make the best signal layout can give). The twenty
    # photodiode summing nodes are the board's whole job: a few pF to a 48 kHz, 4.6 V edge is a
    # visible tone in the output. Emitter drive, its rail and the audio clocks get NO track inside
    # 0.6 mm on the node's layer. The enables are static while sampling and I2C only runs at set-up:
    # those limits are bronner's judgement, not the owner's ruling.
    # Met since 2026-12-08 (owner: "go, do the re-place"): tools/prelay/eco/emit_rework.py took the
    # row current's second loop out of the analog side and moved the even strings' cathode links off
    # the top face between the photodiode rows (cathode via in the converter's corner pocket, bias
    # via 1.3 mm toward -X, link on In2 under the In1 ground plane). No part moved.
    "coupling": [{
        "victims": "^TIA_IN",
        "why": "photodiode summing nodes (high impedance, into the transimpedance stage)",
        "band": 0.6, "max_len": 0.0, "min_gap": 0.15,
        "aggressors": {
            "emitter row drive (48 kHz, 0.64 A)": "LED_ROW$",
            "emitter anode / cathode lines (48 kHz, 64 mA)": "LED_[KA]\\d+$",
            "emitter gate (48 kHz edge)": "LED_GATE$|OPT_EMIT$",
            "emitter rail (48 kHz ripple)": "V_LED$",
            "audio clocks and data": "SAI_",
            "I2C": {"nets": "I2C2_|ADC_S[CD][AL]\\d", "max_len": 5.0,
                    "why": "runs at set-up only, idle while sampling"},
            "static enables": {"nets": "EMIT_EN|SHDNZ", "max_len": 40.0,
                               "why": "set once and held while sampling: no edge to couple"},
        },
    }],
    # A1 / A26. +5 V arrives on two ribbon ways from the brain. The emitters are the big load: ten at
    # the rail's maximum are 10 x (4.62 - 1.35) / 51 = 0.64 A, all of it through U4, the ballasts,
    # the enable switches and the row switch. The analog side: ten dual op-amps (0.54 mA a channel,
    # SBOS839), five converters (about 10 mA of AVDD each, SBAS993B), and the twenty sunlight drains
    # at 1.6 mA each in full sun = 32 mA. 0.18 A declared (2026-12-01; the first figure, 0.1 A,
    # took 10 mA a converter: SBAS993B p.107 gives over 23 mA with the PLL on and four channels at
    # 48 kHz, so five are 0.12 A, the amplifiers 0.011 A, the drains 0.032 A in sun = 0.165 A, 55 % of
    # U9's 300 mA; indoors 0.133 A). Digital: 0.05 A.
    "power_paths": (
        [{"net": "+5V", "from": "J4.%d" % w, "to": ["U4.4", "R64.1"], "amps": 0.45} for w in (1, 2)]
        + [{"net": "+5V_A", "from": "R64.2", "to": ["U8.1", "U9.1"], "amps": 0.2},
           # THE 3.3 V RAILS ARE DECLARED PER LOAD, each at what that pin draws (2026-12-01). As one
           # path at the rail's total, the router sized every pin's track for the whole 0.18 A over
           # 100 mm at a 50 mV drop -- about 0.4 mm to each of 51 pins on a rail that is a PLANE (In4 since six layers)
           # -- and the board went from 11 open to 29. Converter AVDD 25 mA (SBAS993B p.107: over
           # 23), a dual amplifier 1.1 mA, a drain 1.6 mA in full sun, IOVDD 0.1 mA (p.10).
           {"net": "+3V3D", "from": "U8.5", "to": ["U3.21", "U5.3", "U6.14"], "amps": 0.01},
           {"net": "+3V3D", "from": "U8.5", "to": [u + ".19" for u in _ADC], "amps": 0.001},
           {"net": "+3V3A", "from": "U9.5", "to": [u + ".1" for u in _ADC], "amps": 0.025},
           {"net": "+3V3A", "from": "U9.5", "to": ["U11.5"] + [u + ".8" for u in _AMP]
            + ["Qd%s.3" % n for n in _CH], "amps": 0.002},
           # the two emitter trunks are tapped ten times along the board ("split": a uniformly
           # tapped trunk drops what half its current would), and their drop is no supply budget:
           # the rail is set by the DAC, and 150 mV along it is 3 mA of 64 on the far emitter,
           # inside what the per-string gain calibration takes out. Unsplit at the default 50 mV
           # the router drew them 1.00 / 0.95 mm and left 46 nets open (ob33, 2026-12-01).
           # 300, not 150: the router's own sizing does not halve a split path (router.model.
           # power_width charges the whole current to the far end), so 300 there is 150 real.
           {"net": "V_LED", "from": "U4.5", "to": ["R%d.1" % i for i in range(1, STRINGS + 1)], "amps": 0.64,
            "split": True, "max_drop_mv": 300},
           {"net": "LED_ROW", "from": "Q1.3", "to": ["Q%d.2" % (10 + i) for i in range(1, STRINGS + 1)], "amps": 0.64,
            "split": True, "max_drop_mv": 300}]
        + [{"net": "LED_A%d" % i, "from": "R%d.2" % i, "to": ["D%d.2" % i], "amps": 0.064} for i in range(1, STRINGS + 1)]
        + [{"net": "LED_K%d" % i, "from": "D%d.1" % i, "to": ["Q%d.3" % (10 + i)], "amps": 0.064}
           for i in range(1, STRINGS + 1)]),
    # A31: which pins on a power net are supplies (the rest are straps and enables)
    "supply_pins": dict(
        {"U3": {"21": "VCC"}, "U4": {"4": "IN"}, "U5": {"3": "VDD"}, "U6": {"14": "VCC"},
         "U8": {"1": "IN"}, "U9": {"1": "IN"}, "U11": {"5": "V+"}},
        **{u: {"1": "AVDD", "19": "IOVDD"} for u in _ADC},
        **{u: {"8": "V+"} for u in _AMP}),
    # A13: what the design leaves open
    "unconnected": dict(
        {"U3.3": "XL9535 P02, spare port pin: firmware sets the four spares as outputs driven low (FIRMWARE_NOTES)",
         "U3.6": "XL9535 P05, spare port pin (as P02)", "U3.10": "XL9535 P10, spare port pin (as P02)",
         "U3.11": "XL9535 P11, spare since 2026-12-09 (was LED_EN; the emitter regulator's enable is SHDNZ now)",
         "U3.22": "XL9535 INT, an open-drain output: nothing on this board changes an input",
         "U6.11": "TCA9543A INT, an open-drain output: no interrupt is routed through the switch",
         "U8.4": "the maker's NC pin", "U9.4": "the maker's NC pin"},
        **{u + ".5": "TLV320ADC3140 MICBIAS output: powered down at reset and never enabled (the photodiodes "
                    "are biased from MID)" for u in _ADC},
        **{u + ".20": "TLV320ADC3140 GPIO1: left at its reset function and unused; firmware sets it as a "
                     "driven-low output (FIRMWARE_NOTES)" for u in _ADC}),
    "waive": dict(
        {"A32:R%d V_LED>LED_A%d" % (i, i): "V_LED is the trunk to all ten ballasts (0.64 A, split); this "
                                           "ballast passes its own emitter's tenth of it" for i in range(1, STRINGS + 1)},
        # the converters' supply and reference capacitors stand at their pins (TI SBAS993B s11.1
        # Layout Guidelines, p.114: "decoupling capacitors for the power supplies must be placed
        # close to the device pins"), 0.41-0.92 mm from the QFN against JLC's recommended 1.00 and
        # over the IPC medium-density floor; JLC's DFM review is the check
        **{"A34:Cs%d%d/U%d" % (k, j, 13 + k): "a converter's supply / reference capacitor at its pin (TI SBAS993B s11.1 "
                                             "Layout Guidelines p.114); over the IPC medium-density floor -- JLC's DFM "
                                             "review is the check" for k in range(1, 6) for j in (1, 3, 5, 6, 8)},
        **{"A34:%s/U%d" % (c % k, 13 + k): "a converter's input capacitor at its pin (TI SBAS993B s11.1 Layout "
                                           "Guidelines p.114); over the IPC medium-density floor -- JLC's DFM review "
                                           "is the check" for k in range(1, 6) for c in ("Ci%d1",)},
        **{"A34:" + pair: "the row switch (a 1.0 x 0.6 DFN) stands in the 2 mm of the +X strip between string 5's "
                          "pull-down and string 4's ballast: 0.6-0.7 mm to each neighbour against the recommended "
                          "1.00, over the IPC medium-density floor (0.40) -- JLC's DFM review is the check"
           for pair in ("Cg5B/Q1", "Q1/R15")},
        **{"A34:" + pair: "the row switch (a 1.0 x 0.6 DFN) 0.72-0.74 mm from its gate resistors against the recommended "
                          "1.00, over the IPC medium-density floor (0.40): moved further off, its ground land loses the "
                          "only via site it has -- JLC's DFM review is the check" for pair in ("Q1/R38", "Q1/R55")},
        # A17: an IDC ribbon is pressed whole, wire n = way n, with the same constant
        # (harness.OPT_RIBBON) at both ends: nobody crimps or probes it by a way's name
        **{"A17:J4 ways": "a 20-way 1.27 mm IDC ribbon header under the board, in the trench: the ribbon is pressed "
                          "whole (wire n = way n, harness.OPT_RIBBON at both ends), nothing is crimped by name, and "
                          "neither face has room for twenty words; way 1 is marked and the way order is in "
                          "INSTALL_NOTES"}),
    "net_groups": [
        {"name": "twenty summing nodes: seven cathode lands, the amplifier's input, Rf, Cf and the drain's Rd",
         "nets_like": "TIA_IN_[0-9]+[AB]", "count": 20, "pads": 11},
        {"name": "twenty amplifier outputs: the output pin, Rf, Cf, the drain's Rg and the converter's capacitor",
         "nets_like": "TIA_OUT_[0-9]+[AB]", "count": 20, "pads": 5},
        {"name": "twenty sunlight drains: gate node (FET, two divider resistors, capacitor)",
         "nets_like": "DRAIN_G_[0-9]+[AB]", "count": 20, "pads": 4},
        {"name": "twenty sunlight drains: source node (FET and Rd)", "nets_like": "DRAIN_S_[0-9]+[AB]",
         "count": 20, "pads": 2},
        {"name": "ten emitters: anode from its ballast, cathode to its enable switch, the switch's gate",
         "nets_like": "(LED_A|LED_K|EMIT_EN)[0-9]+", "count": 30},
    ],
    # A4: each multi-pin part's pin order, against its maker's document
    "pinouts": {
        "VSMB2000X01": "Vishay 81930 rev 1.5 p.4 (drawing 6.544-5391.02-4), read as an image 2026-12-01: seen from the "
                       "dome side the cathode is on the left; the footprint is seen from the body side, so pad 1 "
                       "(cathode) is at +X, pad 2 anode, pad 3 the plated hole on GND. To be checked against the "
                       "fab's placement preview (open_items)",
        "PZ1.27-2x10P TP": "HX PZ1.27 family drawing (as the brain's PZ1.27-2x8P ZZ, LCSC C22438123, p.1; this is "
                           "the family's SMD TP, C41376042): a plain straight two-row header, the maker numbers "
                           "nothing -- the numbering is KiCad's PinHeader_2x10_P1.27mm_Vertical_SMD (odd pads one "
                           "row, even the other, 1 / 2 at one end) and the way order is the brain's optical "
                           "ribbon (IDC: wire n = pin n)",
        "VEMD8081": "Vishay 80218 rev 1.0 p.3, read as an image 2026-12-01: pin 1 bottom left seen from the top, 1-4 "
                    "along the bottom, 8-5 along the top; pin 5 anode, the other seven and the exposed pad cathode. "
                    "Footprint Steel:Vishay_VEMD8081_4.8x2.5mm drawn from the same page",
        "DMN2300UFB4-7B": "Diodes DS35269 p.1 top view, read as an image 2026-12-01: the long land is the drain, of "
                          "the two short ones the upper is the source and the lower the gate; turned 180 deg that "
                          "is KiCad's Diodes_DFN1006-3 with pad 1 gate, 2 source, 3 (long) drain",
        "AO3400A": "AOS AO3400A datasheet rev 3 p.1, package drawing: 1 G, 2 S, 3 D. Read 2026-09-30",
        "DMG1012T-7": "Diodes DS35101 p.1 top view, read as an image 2026-12-01: gate bottom left, source bottom "
                      "right, drain alone on top = SOT-523 pads 1 G, 2 S, 3 D",
        "TLV9061IDBVR": "TI SBOS839N p.5 Figure 5-1 + Table 5-1, DBV: 1 OUT, 2 V-, 3 IN+, 4 IN-, 5 V+ (read 2026-11-18)",
        "TLV9062IDGKR": "TI SBOS839N p.6 Figure 5-6 + Table 5-3, DGK: 1 OUT1, 2 IN1-, 3 IN1+, 4 V-, 5 IN2+, 6 IN2-, "
                        "7 OUT2, 8 V+ (read 2026-11-18)",
        "TLV320ADC5140IRTWR": "TI TLV320ADC5140 datasheet p.4 RTW pinout + Pin Functions, the same table as the ADC3140's SBAS993B pp.4-5 (read side by side 2026-12-09): 1 AVDD, 2 AREG, 3 VREF, 4 AVSS, 5 MICBIAS, "
                              "6-13 IN1P..IN4M, 14 SHDNZ, 15 ADDR1, 16 ADDR0, 17 SCL, 18 SDA, 19 IOVDD, 20 GPIO1, "
                              "21 SDOUT, 22 BCLK, 23 FSYNC, 24 DREG, pad VSS (read 2026-11-18)",
        "XL9535QF24": "XINLUDA XL9535 datasheet rev 2.4 Table 2, QFN column: 1-8 P00-P07, 9 GND, 10-17 P10-P17, 18 A0, "
                      "19 SCL, 20 SDA, 21 VCC, 22 INT, 23 A1, 24 A2 (the generator's XL_PINS)",
        "AP7361C-Y5-13": "Diodes DS37274 rev 5-2 p.1, SOT89-5 top view, looked at as an image: 1 EN, 2 GND (and the "
                         "tab), 3 ADJ, 4 IN, 5 OUT",
        "MCP4725A0T-E/CH": "Microchip DS22039D p.1, SOT-23-6: 1 VOUT, 2 VSS, 3 VDD, 4 SDA, 5 SCL, 6 A0 (checked "
                           "against the drawing 2026-12-01)",
        "TCA9543APWR": "TI TCA9543A datasheet (ZHCSC97B) p.3, PW top view + Pin Functions, read 2026-12-01 (TSSOP-14): 1 A0, 2 A1, 3 RESET, 4 INT0, 5 SD0, 6 SC0, 7 GND, "
                       "8 INT1, 9 SD1, 10 SC1, 11 INT, 12 SCL, 13 SDA, 14 VCC (the generator's SW_PINS)",
        "TPS7A2033PDBVR": "TI SBVS338 fig. 5-4, DBV: 1 IN, 2 GND, 3 EN, 4 N/C, 5 OUT. Read 2026-10-04",
    },
}
import optical_manual                               # noqa: E402  (the M rules' evidence)
QUALITY["manual"] = dict(optical_manual.MANUAL)
# A12 / A14: the vias in the drain transistors' supply lands (and any other land) are ordered filled and
# capped, as brain_board's are: JLCPCB does that on six layers and over at no charge, and the cell has no
# other site for them (tools/prelay/cell_pre.py).
QUALITY["fab"] = dict(QUALITY.get("fab") or {}, via_in_pad=True)
# A15 (six layers, 2026-12-10): the eight-layer board's In5 waivers went with In5. What is declared here is
# written from the routed board's own measurement and names static lines only (the emitter enables in their
# In4 lanes beside the +3V3A pour); a clocked line that straddles a cut is re-laid, not declared.
_EN_LANE = ("a static emitter enable (set once by the port expander, no edge in service) in its In4 lane beside "
            "the +3V3A pour; the rule measures it against the bottom face's ground pour, which the parts there "
            "break up. Every clocked line on this board measures under 1.5 mm")
QUALITY["return_slot_ok"] = {n: {"mm": mm, "why": _EN_LANE} for n, mm in (
    ("EMIT_EN4", 20.01), ("EMIT_EN1", 18.82), ("EMIT_EN7", 10.77))}
# A16: the converters' address straps (ADDR1 15, ADDR0 16) are tied to IOVDD itself where they are high
QUALITY["pin_volts"] = {"U1[4-8].1[56]": {
    "max": 3.6, "src": "TI SBAS993B p.6: digital input (except INxP_GPIx) 0 .. IOVDD recommended, IOVDD 3.6 max "
                       "(absolute maximum IOVDD + 0.3, IOVDD 3.9); read 2026-12-03",
    "why": "an address strap tied to the IOVDD pin's own net"}}
# A2: the port expander's bypass capacitor stands 5.3 mm from its supply pin, 0.3 over the rule. Its two
# faces at the -Y end are full (the converter's capacitors on one side, the ribbon of emitter enables on the
# other: tools/prelay/narrow_place.py), and the part switches ten enable lines and five shutdown lines at
# human rates, 400 kHz I2C.
QUALITY["waive"]["A2:U3.21"] = ("XL9535 bypass C14 at 5.3 mm against 5.0: no nearer seat on either face at the "
                                "-Y end; a slow port expander (static outputs, 400 kHz I2C)")
BOARD_NOTES["quality"] = QUALITY
BOARD_NOTES["supply_pins"] = QUALITY["supply_pins"]


def photodiode_links():
    """BOARD_NOTES["tracks"]: each photodiode's seven cathode lands joined under its own body.

    The seven lands and the exposed pad are one cathode (Vishay 80218 p.3), and routed one by one
    they were 10 joins a summing node on the board's most crowded strip (23 nets open, 2026-12-01).
    Laid: one track along the row of lands 1-4, one along lands 8-6 (it stops short of land 5, the
    anode, at the row's +X end), and a link between the rows at the -X end. Under the body, where no
    other part's copper can be; the router then has ONE piece to reach per photodiode. Board frame,
    as the placements: lands 1-4 are the -Y row."""
    out, vias = [], []
    cx = BOARD_NOTES["sensor_x"] - PD_OPTICAL_DX
    for i, y in enumerate(BOARD_NOTES["string_y"], 1):
        for side, sgn in (("A", -1.0), ("B", 1.0)):
            net, cy = "TIA_IN_%d%s" % (i, side), y + sgn * PD_OFFSET
            r = lambda dx, dy: (round(cx + dx, 4), round(cy + dy, 4))
            out.append((net, "F.Cu", 0.25, [r(0.69, 1.14), r(-2.0, 1.14), r(-2.0, -1.14), r(2.0, -1.14)]))
    return out, vias


BOARD_NOTES["tracks"], BOARD_NOTES["vias"] = photodiode_links()


def prelaid():
    """THE SIGNAL COPPER LAID BEFORE THE ROUTER RUNS (2026-12-02): elec/optical_board_prelaid.json.

    Six full runs of the flow's router (ob38-ob47) each left 9-17 connections open, a different set
    every time: a pin it reached late was already walled in by its neighbours' tracks. The file is
    a route of the signal nets made on the PLACED board (this generator's placements and the copper
    declared above, plus the stitcher's ground vias) in shortest-span-first order, by a single-net
    maze router (scratch maze3.py; the tool is to move into the repo with the board). It holds
    segments to add, vias to add, and the declared segments it re-laid (taken out of the lists
    above here). IT BELONGS TO ONE PLACEMENT: after any move in optical_board_intent.py, delete it,
    run the flow once to get the placed board, and make it again. OPTICAL_NO_PRELAID=1 skips it."""
    path = os.environ.get("OPTICAL_PRELAID", os.path.join(_ELEC_DIR, "optical_board_prelaid.json"))
    if os.environ.get("OPTICAL_NO_PRELAID") or not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as fh:
        pre = json.load(fh)
    near = lambda p, q: abs(p[0] - q[0]) < 0.002 and abs(p[1] - q[1]) < 0.002
    segs = [(n, lay, w, [tuple(a), tuple(b)]) for n, lay, w, pts in BOARD_NOTES["tracks"]
            for a, b in zip(pts, pts[1:])]
    for n, lay, a, b in pre.get("remove_tracks", []):
        hit = [s for s in segs if s[0] == n and s[1] == lay and near(s[3][0], a) and near(s[3][1], b)]
        assert len(hit) == 1, ("prelaid: no declared segment", n, lay, a, b)
        segs.remove(hit[0])
    vias = list(BOARD_NOTES["vias"])
    for n, p in pre.get("remove_vias", []):
        hit = [v for v in vias if v[0] == n and near(v[1:3], p)]
        assert len(hit) == 1, ("prelaid: no declared via", n, p)
        vias.remove(hit[0])
    segs += [(n, lay, w, [tuple(p) for p in pts]) for n, lay, w, pts in pre["tracks"]]
    vias += [tuple(v) for v in pre["vias"]]          # (net, x, y[, drill, diameter]): the flow lays a bare one 0.3 / 0.6
    BOARD_NOTES["tracks"], BOARD_NOTES["vias"] = segs, vias


prelaid()


# DRC at the fab's published figures for a via (capabilities page, read 2026-12-10: land 0.1 over the hole,
# "Via hole to Track 0.2mm"). Written beside the board; KiCad reads <board>.kicad_dru by itself.
DRU = """(version 1)
(rule "via hole to foreign copper, the fab's 0.20"
  (condition "A.Type == 'Via'")
  (constraint hole_clearance (min 0.2mm)))
(rule "via ring 0.075: a 0.45 land on a 0.30 hole"
  (condition "A.Type == 'Via'")
  (constraint annular_width (min 0.075mm)))
"""


if __name__ == "__main__":
    optical_board()
    with open(os.path.join(OUT_DIR, "optical_board.kicad_dru"), "w", encoding="utf-8", newline="\n") as f:
        f.write(DRU)
    ERC()
    net_path = os.path.join(OUT_DIR, "optical_board.net")
    generate_netlist(file_=net_path)
    netcheck.no_orphan_pins(net_path)
    try:
        import volts_decl                   # A16: generated by voltage_check.py --declare optical_board
        volts_decl.into(BOARD_NOTES, "optical_board")
    except Exception as e:                  # the declaration is rebuilt once the netlist settles
        print("volts_decl:", e)
    import part_alternates
    part_alternates.stamp(BOARD_NOTES)    # cadkit M42: alternates + waivers, one table
    with open(os.path.join(OUT_DIR, "optical_board.board.json"), "w") as f:
        json.dump(BOARD_NOTES, f, indent=2)
    print("optical_board netlist written; %d open items" % len(BOARD_NOTES["open_items"]))
