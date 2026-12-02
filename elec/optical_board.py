"""Optical board R2 -- the direct-drive instrument's optical pickup: ten strings, twenty photodiodes,
no processor.

    py -3.12 elec/optical_board.py            # -> elec/out/optical_board.{net,board.json}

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
EMIT_PORTS = ("P00", "P01", "P03", "P04", "P06", "P07", "P13", "P14", "P16", "P17")   # string 1..10
# TLV320ADC3140 (SBAS993B Pin Functions), as R1 wired it
ADC_PINS = {"AVDD": 1, "AREG": 2, "VREF": 3, "AVSS": 4, "MICBIAS": 5, "IN1P": 6, "IN1M": 7,
            "IN2P": 8, "IN2M": 9, "IN3P": 10, "IN3M": 11, "IN4P": 12, "IN4M": 13, "SHDNZ": 14,
            "ADDR1": 15, "ADDR0": 16, "SCL": 17, "SDA": 18, "IOVDD": 19, "GPIO1": 20,
            "SDOUT": 21, "BCLK": 22, "FSYNC": 23, "DREG": 24, "EP": 25}
# converter k (0..4): (bus branch, ADDR1:ADDR0). Four addresses exist (0x4C..0x4F), so the fifth
# converter is alone on the switch's second branch.
ADC_BUS = ((0, 0), (0, 1), (0, 2), (0, 3), (1, 0))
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
    "I2C2, this board: U3 expander 0x20, U5 DAC 0x60, U6 bus switch 0x70. Converters U14-U17 are "
    "0x4C-0x4F behind the switch's channel 0, U18 is 0x4C behind channel 1: enable ONE channel at a time",
    "U3 emitter enables, strings 1-10 in order: P00, P01, P03, P04, P06, P07, P13, P14, P16, P17 (high = on; "
    "pulled down, so every emitter is off until the port is written). P12 = SHDNZ of all five converters "
    "(drive low to shut them down; left as an input it releases 10 ms after the 3.3 V rail; one converter "
    "sleeps by its own I2C register). P11 = emitter rail enable (high = on; pulled down). P02, P05, P10, "
    "P15 are spare and open: set them as outputs driven low at start-up (as each converter's unused "
    "GPIO1, by its GPIO register)",
    "Emitter rail: V = 4.62 - 1.11 x Vdac (U5 on 3.3 V). Emitter current = (V - 1.35) / 51 ohm: "
    "about 62 mA at Vdac 0, 0 below about 1.3 V of rail (Vdac 3.0 V). The DAC powers up at mid-scale "
    "from its EEPROM (about 30 mA) with the rail still disabled",
    "TWO MODES, firmware's choice. STEADY: hold OPT_EMIT high, converters at 48 or 96 kHz with channel "
    "gain up (the 1 uF coupling blocks the resting level): the quiet mode, but room light that flickers in "
    "the infrared (incandescent, halogen) comes through. SWITCHED: R1's lock-in below, immune to room "
    "light, noisier (the converter's floor at the carrier)",
    "The gate OPT_EMIT is 48 kHz, 50 %, locked to FSYNC (R1's lock-in). Level can also be trimmed by "
    "the gate's on-time: the fundamental goes as sin(pi x duty)",
    "A stuck-high gate with the rail at maximum puts 0.20 W in each 0.25 W ballast and 84 mW in "
    "each emitter (160 mW rating): no damage, but firmware should drop P11 when it stops the gate",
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
    led_adj, dac_out, led_en = Net("LED_ADJ"), Net("LED_DAC"), Net("LED_EN")
    u4 = _named("U4", "AP7361C-Y5-13", "emitter rail regulator, adjustable, 1 A (LCSC C507885; tab = GND)",
                "Package_TO_SOT_SMD:SOT-89-5", LDOADJ_PINS)
    v5 += u4["IN"]
    gnd += u4["GND"]
    vled += u4["OUT"]
    led_adj += u4["ADJ"]
    led_en += u4["EN"]
    _cap("C9", "10uF", "U4 input", v5, gnd, C0603)
    for k in range(3):
        # the 10 V part (2026-12-01): the 6.3 V one stood at 82 % of its rating on a 4.74 V rail
        # (voltage_check). Still an 0603, for the height under the strings (see C0603 above)
        _cap("C%d" % (10 + k), "22uF/10V", "emitter rail bulk: ten emitters at 62 mA for 10 us droop it "
             "about 0.3 V", vled, gnd, C0603)
    _res("R60", "30k 1%", "emitter rail feedback, top", vled, led_adj)
    _res("R61", "8k2 1%", "emitter rail feedback, bottom", led_adj, gnd)
    _res("R62", "27k 1%", "the DAC's arm into the feedback node", dac_out, led_adj)
    _res("R63", "100k", "emitter rail off until the expander says so", led_en, gnd)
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
    led_en += u3["P11"]
    u6 = _named("U6", "TCA9543APWR", "2-channel I2C switch: converters U14-U17 on channel 0, U18 on "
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
    for port in ("P02", "P05", "P10", "P15"):
        Net("U3_%s_NC" % port).connect(u3[port])
    adcs = []
    for kk in range(5):
        tag = kk + 1
        u = _named("U%d" % (14 + kk), "TLV320ADC3140IRTWT", "4-channel audio converter: strings %d and "
                   "%d (LCSC C1852021)" % (2 * kk + 1, 2 * kk + 2), ADC_FP, ADC_PINS)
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
# EXT_X is 10.0 of the 10.618 the plate reserves today (8.0 left the converters no column: a 4 x 4 QFN
# with its escape room wants 7.3 beside the amplifiers); that number is about to change (M3 screws,
# owner) -- it is one constant here and the placement follows it.
# Board frame: centre origin, +X = instrument +X, +Y = instrument +Y.
EXT_X = 10.0
BOARD_X = (-32.16 - EXT_X, -20.75)
BOARD_Y = (-49.0, 64.5)
ORIGIN_INSTRUMENT = ((BOARD_X[0] + BOARD_X[1]) / 2.0, (BOARD_Y[0] + BOARD_Y[1]) / 2.0)
SENSOR_X = -28.0
STRING_Y = tuple(4.682 + 9.3635 * k for k in (4, 3, 2, 1, 0)) + tuple(-4.682 - 9.3635 * k for k in range(5))
# THE STRING IS 4.0 mm ABOVE THE BOARD TOP, AND THE PHOTODIODES 3.05 OUT (2026-12-01, 3-D ray trace,
# scratchpad optray3d/). At 2.2 mm / 3.6 mm -- the first R2 geometry -- both signals pass through
# zero near a 0.76 mm string; from 3.0 to 5.0 mm the sum of the pair answers vertical motion at about
# 1.8 % of its resting level per 50 um for every gauge, and the difference keeps one sign. branner
# sets optical_pickup.PCB_TOP = 12.00 for it (strings' undersides 16.0). 3.05: the model's best is
# 2.9-3.1; at 3.05 the lands clear the emitter hole's ring by 0.24 and the next string's by 0.33.
STRING_GAP = 4.0
PD_OFFSET = 3.05         # photodiode centre from its string's line, along Y; one number, every string
J4_INSTRUMENT = (-26.46, 54.0)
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
    # EIGHT LAYERS (owner 2026-12-02: "We can go with 8 layers"; six was 2026-12-01). On six the four
    # signal layers closed every signal net only with the rails fenced in behind them, and long rail
    # runs borrowed from the +3V3A plane's layer cut that plane into islands (run ob71: 34 open).
    # JLCPCB's quote page, 10 boards of this size, 2026-12-02: $36.40 on six, $103.30 on eight.
    #   F.Cu  parts, the summing nodes, short signals     In1  GND plane
    #   In2   signals                                      In3  signals
    #   In4   the rails as wide tracks: emitter supply and row return, +3V3D, +5V, MID
    #   In5   signals / rails overflow                     In6  +3V3A plane (amplifiers, AVDD)
    #   B.Cu  emitters, switches, signals, GND pour
    "layers": 8,
    "zones": [["GND", "F.Cu", 0.3], ["GND", "In1.Cu", 0.3], ["+3V3A", "In6.Cu", 0.3], ["GND", "B.Cu", 0.3]],
    "plane_layers": ["In1.Cu", "In6.Cu"],
    "stitch_nets": ["GND"],
    # 0.3 mm pour to other copper: the connector board's figure, the fab's table has room
    "zone_clearance": 0.3,
    # each converter's three ground pins (4, 15, 16) run 0.2 mm inward into its own grounded exposed
    # pad on the top layer, and that pad's vias reach the plane (as on R1, elec/optical.py)
    # ...and the ribbon header's pin 10: the only site for its via is under the rail's ferrite, and a
    # keep-clear there splits the +X strip so the rail's parts no longer seat (place_init, 2026-12-01).
    # It reaches ground through the back pour in the 1.5 mm lane between the header's rows, to pins 7
    # and 13 across the lane; the header's seven other ground pins keep their vias
    "stitch_exceptions": tuple("U%d.%d" % (u, p) for u in range(14, 19) for p in (4, 15, 16)) + ("J4.10", "Cg5B.2")
    # each converter's VREF capacitor: its ground pad lies on pin 4 itself (AVSS, which runs into the
    # exposed pad), and the site its own via had is the IN1P capacitor's since 2026-12-01
    + tuple("Cs%d5.2" % k for k in range(1, 6))
    # the input row's four ground pads and the three supply capacitors on the +Y face: their vias are
    # laid here (converter_fans), where they leave the signal pads beside them a way out
    + tuple("Cm%d%d.2" % (k, s) for k in range(1, 6) for s in range(1, 5))
    + tuple("Cs%d%d.2" % (k, j) for k in range(1, 6) for j in (1, 6, 8))
    # the expander's ground pin and its three ground-strapped address pins run inward into its own
    # grounded exposed pad, as the converters' do (expander_fan): its ring of vias leaves them no site
    + ("U3.9", "U3.18", "U3.23", "U3.24")
    # pads whose stitching site the pre-laid tracks crowd: the pre-lay file carries each one's own
    # stub and ground via (copied from the placed board it was drawn on) and lists the pads
    + _prelaid_stitched(),
    "track_mm": 0.15,
    "via_mm": (0.60, 0.30),
    "order_options": {
        "soldermask": "black, as R1 -- functional: less of the emitter's light comes back off the board "
                      "into the photodiodes. Keep src/board_geom.MASK in step.",
        "silkscreen": "white (default)",
    },
    "refs_on_fab": True,
    "silk_refs": ["U"],
    "firmware_notes": list(FIRMWARE_NOTES),
    "qty_per_instrument": 1,
    "open_items": [
        "photodiode rotation in the fab's placement preview: land 5 (the anode) is the +X land of the "
        "+Y row on every one; the VEMD8081's tape orientation has not been read",
        "the two small FETs' rotation in the fab's placement preview (Qd*: gate and source toward -X; "
        "Q1: the long drain land)",
        "MECHANICAL, branner: filter strip (infrared-pass acrylic, cut-on about 900 nm, 1 mm) on the "
        "photodiodes and a black comb of tilted tunnels over it; neither changes the board",
        "emitter footprint polarity against the fab's placement preview",
        "placement, routing, quality block",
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
           # 100 mm at a 50 mV drop -- about 0.4 mm to each of 51 pins on a rail that is a PLANE (In6)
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
         "U3.15": "XL9535 P15, spare port pin (as P02)",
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
        "TLV320ADC3140IRTWT": "TI SBAS993B pp.4-5 RTW pinout + Pin Functions: 1 AVDD, 2 AREG, 3 VREF, 4 AVSS, 5 MICBIAS, "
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


def row_switch_gate():
    """Q1's gate pad gets its way out before anything is routed: a 0.75 mm stub toward -X and a via,
    level with the part so the drain's track still has 0.69 mm to pass on the +Y side.

    Routed free (ob38, 2026-12-01) the drain's track left its pad, went round the +Y side of the
    part to a via at -X, and with the source's ground stitch on the -Y side the 0.4 x 0.25 gate pad
    was sealed: LED_GATE stayed open. Q1 stands at (sensor_x + 6.1, string 5 + 1.7), rot 0, gate pad
    at (-0.233, +0.225) from its centre (the intent's figures; the two must move together)."""
    qx, qy = BOARD_NOTES["sensor_x"] + 6.1, BOARD_NOTES["string_y"][4] + 1.7
    pad, via = (round(qx - 0.233, 4), round(qy + 0.225, 4)), (round(qx - 0.955, 4), round(qy - 0.032, 4))
    # ...and string 5's B gate capacitor, moved 0.35 toward its photodiode to make that site, gets
    # its ground via laid too (the stitcher found none beside it, ob41): pad 2 at (sensor_x + 4.33,
    # string 5 + 1.35), the via 0.75 away toward -Y +X, over the bare middle of Q15 underneath
    cg = (round(qx - 1.77, 4), round(qy - 0.35, 4))
    gv = (round(qx - 1.355, 4), round(qy - 0.982, 4))
    # (level out of the pad first: straight to the via it passed 0.14 mm from the source pad)
    return ([("LED_GATE", "F.Cu", 0.2, [pad, (round(qx - 0.65, 4), round(qy + 0.225, 4)), via]), ("GND", "F.Cu", 0.25, [cg, gv])],
            [("LED_GATE",) + via, ("GND",) + gv])


def drain_cells():
    """THE SUNLIGHT DRAIN'S COPPER, LAID: one cell, twenty times (2026-12-02).

    Routed free, every full run left a different handful of these two- and four-pad nets open under
    the board (DRAIN_S / DRAIN_G / TIA_IN / LED_K, ob38-ob45: 9-17 unconnected), each a 3 mm hop
    between parts that never move. Figures are board x and dy from the string's line, s = +1 for
    the B channel (+Y of its string), -1 for A; read off a routed cell (ob45, string 3 B) and the
    intent's placements, which they must move with:
      Rg  pads at x 1.395 (TIA_OUT) / 2.415 (DRAIN_G), dy s4.18          (rot 0)
      Rd  pads at x 3.495 (TIA_IN) / 4.515 (DRAIN_S), dy s4.18           (rot 180)
      Qd  gate / source at x 6.175, dy fld -/+ 0.5 (fld = s3.48), drain at x 7.465  (rot 0: NOT mirrored)
      Rk  gate-side pad at (8.605, s2.97)
      the emitter's lead pads at (3.455, +/-2.5), 0.75 x 1.7; its switch's drain at (7.155, +1.25)
      Cg  gate-side pad on top at (sx + 3.72, s1.35) for B, (sx + 4.68, s1.35) for A
    TIA_IN comes down on a via under the photodiode, between lands 3 and 6, clear of the emitter's
    lead pad underneath; DRAIN_G crosses on top under the photodiode's body (between the via and
    the inner row of lands) and comes down again +X of the photodiode."""
    T, V = [], []
    sx = BOARD_NOTES["sensor_x"]
    for i, y in enumerate(BOARD_NOTES["string_y"], 1):
        for side, s in (("A", -1.0), ("B", 1.0)):
            n = "%d%s" % (i, side)
            P = lambda x, dy: (round(x, 4), round(y + s * dy, 4))
            tin, ds, dg = "TIA_IN_" + n, "DRAIN_S_" + n, "DRAIN_G_" + n
            # the summing node: via under the photodiode, stub to the outer row's land, track to Rd
            V.append((tin,) + P(4.395, 3.05))
            T.append((tin, "F.Cu", 0.25, [P(4.395, 3.05), P(4.395, 4.19)]))
            T.append((tin, "B.Cu", 0.15, [P(4.395, 3.05), P(4.395, 3.3), P(4.07, 3.62), P(3.7, 3.62), P(3.495, 3.95)]))
            # the drain's gate node: Rg -> via -> top, under the photodiode -> via -> Qd, Rk, and Cg on top
            V.append((dg,) + P(2.5, 3.05))
            V.append((dg,) + P(6.895, 2.64))
            T.append((dg, "B.Cu", 0.15, [P(2.415, 4.18), P(2.415, 3.6), P(2.5, 3.05)]))
            T.append((dg, "F.Cu", 0.15, [P(2.5, 3.05), P(3.1, 2.45), P(6.3, 2.45), P(6.895, 2.64)]))
            T.append((dg, "B.Cu", 0.15, [P(6.895, 2.64), P(8.145, 2.64), P(8.4, 2.9), P(8.605, 2.97)]))
            if side == "B":
                cgx = sx + (3.85 if n == "5B" else 4.2) - 0.48
                T.append((dg, "F.Cu", 0.15, [P(6.895, 2.64), P(cgx, 2.2), P(cgx, 1.6)]))
                T.append((dg, "B.Cu", 0.15, [P(6.895, 2.64), P(6.5, 2.8), P(6.175, 2.98)]))
                T.append((ds, "B.Cu", 0.15, [P(4.515, 4.18), P(5.6, 4.18), P(5.92, 3.98), P(6.175, 3.98)]))
            else:
                T.append((dg, "F.Cu", 0.15, [P(6.895, 2.64), P(7.7, 2.64), P(sx + 4.68, 2.2), P(sx + 4.68, 1.6)]))
                T.append((dg, "B.Cu", 0.15, [P(6.895, 2.64), P(6.82, 3.2), P(6.82, 3.98), P(6.175, 3.98)]))
                T.append((ds, "B.Cu", 0.15, [P(4.515, 4.18), P(5.3, 3.4), P(5.72, 2.98), P(6.175, 2.98)]))
        # the emitter's cathode to its switch
        T.append(("LED_K%d" % i, "B.Cu", 0.2, [(3.455, round(y + 2.3, 4)), (6.45, round(y + 2.3, 4)),
                                                (6.9, round(y + 1.85, 4)), (7.155, round(y + 1.69, 4))]))
    return T, V


def converter_fans():
    """The eight input pins of each converter to their capacitors' pads, laid (see the intent's
    INPUT CAPACITORS note; the two files' figures move together). Offsets from the converter's
    centre, board axes; Texas RTW pads: the -Y row at y -1.962, x -1.25..1.25, pins 6 / 13 at
    (-/+1.963, -1.25)."""
    out = []
    ax = -BOARD_NOTES["outline_mm"][0] / 2.0 + 3.8
    sy = BOARD_NOTES["string_y"]
    for k in range(5):
        cy = (sy[2 * k] + sy[2 * k + 1]) / 2.0
        P = lambda dx, dy: (round(ax + dx, 4), round(cy - dy, 4))      # underneath: mirrored in Y
        for j, name in enumerate(("IN1M", "IN2P", "IN2M", "IN3P", "IN3M", "IN4P")):
            xp, xc = -1.25 + 0.5 * j, -2.85 + 0.95 * j
            out.append(("ADC%d_%s" % (k + 1, name), "B.Cu", 0.15,
                        [P(xp, -1.962), P(xp, -2.5), P(xc, -2.5 - abs(xc - xp)), P(xc, -4.52)]))
        out.append(("ADC%d_IN1P" % (k + 1), "B.Cu", 0.15, [P(-1.963, -1.25), P(-2.6, -1.25), P(-2.87, -1.52), P(-3.1, -1.52)]))
        out.append(("ADC%d_IN4M" % (k + 1), "B.Cu", 0.15, [P(1.963, -1.25), P(2.85, -1.25), P(2.85, -4.52)]))
    return out


def converter_escapes():
    """EVERY OTHER PIN OF THE CONVERTER CELL GETS ITS VIA HERE, one design, five times (2026-12-02).

    A single-net router run on the EMPTY placed board (scratch maze3.py, shortest span first) could
    not reach SAI_FS at any converter, SHDNZ at four, a bus pin at three, nor one input capacitor in
    five: the stitcher's ground vias and the first tracks laid take the only sites. Offsets from
    the converter's centre, board axes; the capacitors' places are the intent's (ADC_CELL, the
    input row at dy -5.0), and the two files move together.
      * the input row: one via 0.75 below each of the seven outer pads (ground, output, ground ...),
        0.95 apart, and one below IN1P's capacitor;
      * the +Y face's three capacitors: ground vias above the two -X ones and BESIDE the +X one,
        which leaves the lane between them open;
      * SDOUT / BCLK / FSYNC (pins 21-23) go up that lane as three tracks, turn +X over the
        capacitors and come down on three vias +X of the cell, under the next amplifier's body
        (a via row above the lane would stand where the expander's own vias are, at converter 3);
      * SDA / SCL / SHDNZ (18, 17, 14) each end on a via 0.75 past the +X face."""
    T, V = [], []
    ax = -BOARD_NOTES["outline_mm"][0] / 2.0 + 3.8
    sy = BOARD_NOTES["string_y"]
    for k in range(5):
        cy = (sy[2 * k] + sy[2 * k + 1]) / 2.0
        P = lambda dx, dy: (round(ax + dx, 4), round(cy - dy, 4))      # underneath: mirrored in Y

        def out(ch):
            return "TIA_OUT_%d%s" % (ch // 2 + 1, "A" if ch % 2 == 0 else "B")
        for j in range(7):
            x = -2.85 + 0.95 * j
            net = "GND" if j % 2 == 0 else out(4 * k + (j + 1) // 2)
            T.append((net, "B.Cu", 0.25 if net == "GND" else 0.15, [P(x, -5.48), P(x, -6.23)]))
            V.append((net,) + P(x, -6.23))
        T.append((out(4 * k), "B.Cu", 0.15, [P(-3.1, -2.48), P(-3.1, -3.23)]))
        V.append((out(4 * k),) + P(-3.1, -3.23))
        for x in (-2.25, -1.25):
            T.append(("GND", "B.Cu", 0.25, [P(x, 4.23), P(x, 5.07)]))
            V.append(("GND",) + P(x, 5.07))
        T.append(("GND", "B.Cu", 0.25, [P(1.25, 4.23), P(2.055, 4.23)]))
        V.append(("GND",) + P(2.055, 4.23))
        T.append(("SAI_FS", "B.Cu", 0.15, [P(-0.75, 1.962), P(-0.75, 2.45), P(-0.6, 2.6), P(-0.6, 5.45),
                                           P(3.85, 5.45), P(4.15, 5.15), P(4.15, 5.0)]))
        V.append(("SAI_FS",) + P(4.15, 5.0))
        T.append(("SAI_SCK", "B.Cu", 0.15, [P(-0.25, 1.962), P(-0.25, 2.45), P(-0.15, 2.55), P(-0.15, 5.125),
                                            P(3.3, 5.125), P(3.45, 4.975), P(3.45, 4.3)]))
        V.append(("SAI_SCK",) + P(3.45, 4.3))
        sd = "SAI_SD%d" % (k + 1)
        T.append((sd, "B.Cu", 0.15, [P(0.25, 1.962), P(0.25, 2.45), P(0.3, 2.5), P(0.3, 4.8),
                                     P(2.65, 4.8), P(2.8, 4.65), P(2.8, 3.9)]))
        V.append((sd,) + P(2.8, 3.9))
        b = 0 if k < 4 else 1
        T.append(("ADC_SDA%d" % b, "B.Cu", 0.15, [P(1.963, 1.25), P(2.6, 1.25), P(2.87, 1.52), P(3.0, 1.65), P(3.155, 1.65)]))
        V.append(("ADC_SDA%d" % b,) + P(3.155, 1.65))
        T.append(("ADC_SCL%d" % b, "B.Cu", 0.15, [P(1.963, 0.75), P(2.7, 0.75), P(2.85, 0.9), P(3.155, 0.9)]))
        V.append(("ADC_SCL%d" % b,) + P(3.155, 0.9))
        T.append(("SHDNZ", "B.Cu", 0.15, [P(1.963, -0.75), P(3.105, -0.75)]))
        V.append(("SHDNZ",) + P(3.105, -0.75))
        # THE DIGITAL SUPPLY'S OWN VIAS (2026-12-02). With every signal net laid, an address pin
        # strapped high (15, 16) had no way out between the SCL and SHDNZ vias, and IOVDD (19) with
        # its capacitor none between the capacitor and the clock lane: seven of them stayed open
        # on five boards' worth of tries. One via in the pocket between those two vias, one between
        # pin 19 and its capacitor; the rail joins them on an inner layer (tools/prelay).
        a1, a0 = divmod(ADC_BUS[k][1], 2)
        for pin_dy, high in ((-0.25, a1), (0.25, a0)):
            if high:
                T.append(("+3V3D", "B.Cu", 0.15, [P(1.963, pin_dy), P(2.6, pin_dy), P(3.055, 0.075)]))
        if a1 or a0:
            V.append(("+3V3D",) + P(3.055, 0.075))
        T.append(("+3V3D", "B.Cu", 0.2, [P(1.25, 1.963), P(1.2, 2.7), P(1.2, 3.25)]))
        V.append(("+3V3D",) + P(1.2, 2.7))
    return T, V


def amplifier_links():
    """Each amplifier's two reference inputs (pins 3 and 5, MID) joined under its own body, with the
    via the rail arrives on (2026-12-02). Left to the router, the first channel's input track went
    from pin 2 round over pins 3 and 4 to its photodiode and pin 3 was sealed: no lane fits between
    the pin row and the feedback parts below it, so the link has to be there first. The amplifier
    stands 5.16 +X of the converter column on its string's line (the intent's figures)."""
    T, V = [], []
    ax = -BOARD_NOTES["outline_mm"][0] / 2.0 + 3.8 + 5.16
    for cy in BOARD_NOTES["string_y"]:
        A = lambda dx, dy: (round(ax + dx, 4), round(cy - dy, 4))      # underneath: mirrored in Y
        T.append(("MID", "B.Cu", 0.15, [A(0.325, -1.7), A(0.325, -1.3), A(0.745, -0.81), A(0.975, -0.58),
                                        A(0.975, 1.7)]))
        V.append(("MID",) + A(0.745, -0.81))
    return T, V


def expander_fan():
    """The expander's twelve port pins and its two bus pins, each to its own via (see EMIT_PORTS).
    The part stands at (converter column, converter 3 + 8.9), unturned (the intent's figures): pins
    1-6 down its -X face, 7-12 along -Y, 13-18 up +X, 19-24 back along +Y, 0.5 apart, pad centres
    1.94 from the middle."""
    T, V = [], []
    cx = -BOARD_NOTES["outline_mm"][0] / 2.0 + 3.8
    sy = BOARD_NOTES["string_y"]
    c3 = (sy[4] + sy[5]) / 2.0 - 8.9
    P = lambda dx, dy: (round(cx + dx, 4), round(c3 - dy, 4))      # underneath: mirrored in Y
    net = {}
    for i, port in enumerate(EMIT_PORTS, 1):
        net[XL_PINS[port]] = "EMIT_EN%d" % i
    net[XL_PINS["P11"]], net[XL_PINS["P12"]] = "LED_EN", "SHDNZ"
    for n, off in ((1, 0.12), (2, -0.12), (4, 0.12), (5, -0.12)):          # -X face
        y = 1.25 - 0.5 * (n - 1)
        T.append((net[n], "B.Cu", 0.15, [P(-1.94, y), P(-2.5, y), P(-2.62, y + off), P(-2.9, y + off)]))
        V.append((net[n],) + P(-2.9, y + off))
    for n, off in ((13, -0.12), (14, 0.12), (16, -0.12), (17, 0.12)):      # +X face
        y = -1.25 + 0.5 * (n - 13)
        T.append((net[n], "B.Cu", 0.15, [P(1.94, y), P(2.5, y), P(2.62, y + off), P(2.9, y + off)]))
        V.append((net[n],) + P(2.9, y + off))
    for n, off in ((7, -0.12), (8, 0.12), (11, -0.12), (12, 0.12)):        # -Y face
        x = -1.25 + 0.5 * (n - 7)
        T.append((net[n], "B.Cu", 0.15, [P(x, -1.94), P(x, -2.5), P(x + off, -2.62), P(x + off, -2.9)]))
        V.append((net[n],) + P(x + off, -2.9))
    # +Y face: SCL (19, the corner pin) and SDA (20)
    T.append(("I2C2_SCL", "B.Cu", 0.15, [P(1.25, 1.94), P(1.25, 2.45), P(1.48, 2.68), P(1.48, 2.75)]))
    V.append(("I2C2_SCL",) + P(1.48, 2.75))
    T.append(("I2C2_SDA", "B.Cu", 0.15, [P(0.75, 1.94), P(0.75, 2.75)]))
    V.append(("I2C2_SDA",) + P(0.75, 2.75))
    # ground (pin 9) and the address straps (18, 23, 24) inward to the exposed pad (1.3 from the middle)
    for a, b in ((P(-0.25, -1.94), P(-0.25, -1.15)), (P(1.94, 1.25), P(1.15, 1.25)),
                 (P(-0.75, 1.94), P(-0.75, 1.15)), (P(-1.25, 1.94), P(-1.25, 1.15))):
        T.append(("GND", "B.Cu", 0.2, [a, b]))
    # the supply pin (21): out between the bus vias and the strapped pins to its own via, and on
    # along the +Y face to its capacitor (C14, the intent's place) -- with the bus laid first it
    # had no way out (2026-12-02)
    T.append(("+3V3D", "B.Cu", 0.2, [P(0.25, 1.94), P(0.25, 2.5), P(-0.05, 2.8), P(-0.25, 2.85), P(-2.12, 2.85)]))
    V.append(("+3V3D",) + P(-0.25, 2.85))
    return T, V


BOARD_NOTES["tracks"] += converter_fans()
for _f in (converter_escapes, expander_fan, amplifier_links):
    _t, _v = _f()
    BOARD_NOTES["tracks"] += _t
    BOARD_NOTES["vias"] += _v
_t, _v = drain_cells()
BOARD_NOTES["tracks"] += _t
BOARD_NOTES["vias"] += _v
_t, _v = row_switch_gate()
BOARD_NOTES["tracks"] += _t
BOARD_NOTES["vias"] += _v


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
        hit = [v for v in vias if v[0] == n and near(v[1:], p)]
        assert len(hit) == 1, ("prelaid: no declared via", n, p)
        vias.remove(hit[0])
    segs += [(n, lay, w, [tuple(p) for p in pts]) for n, lay, w, pts in pre["tracks"]]
    vias += [(n, x, y) for n, x, y in pre["vias"]]
    BOARD_NOTES["tracks"], BOARD_NOTES["vias"] = segs, vias


prelaid()


if __name__ == "__main__":
    optical_board()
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
