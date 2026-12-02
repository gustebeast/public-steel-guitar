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

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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
C0402, C0805 = "Capacitor_SMD:C_0402_1005Metric", "Capacitor_SMD:C_0603_1608Metric"
R0402, R1206 = "Resistor_SMD:R_0402_1005Metric", "Resistor_SMD:R_1206_3216Metric"
SOT23, SOT235, SOT236 = ("Package_TO_SOT_SMD:SOT-23", "Package_TO_SOT_SMD:SOT-23-5",
                         "Package_TO_SOT_SMD:SOT-23-6")
EMITTER_FP = "Steel:Vishay_VSMB2000_ReverseGullwing_Hole2.3mm"
PD_FP = "Steel:Vishay_VEMD8081_4.8x2.5mm"       # VEMD8081: 4.8 x 2.5 x 0.48, 5.4 mm2 (Vishay 80218)
# seven cathode lands and one anode (pin 5), Vishay 80218 p.3
PD_PINS = {"K1": 1, "K2": 2, "K3": 3, "K4": 4, "A": 5, "K6": 6, "K7": 7, "K8": 8}
PD_OPTICAL_DX = -0.25      # the sensitive area's centre from the body's, toward pin 1's end
RIBBON_FP = "Connector_PinHeader_1.27mm:PinHeader_2x10_P1.27mm_Vertical_SMD"
ADC_FP = "Package_DFN_QFN:Texas_RTW_WQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm"

STRINGS = 10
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
    "U3 P00-P07 = emitter enable strings 1-8, P10 / P11 = strings 9 / 10 (high = on; pulled down, so "
    "every emitter is off until the port is written). P12 = SHDNZ of all five converters (drive low to "
    "shut them down; left as an input it releases 10 ms after the 3.3 V rail; one converter sleeps "
    "by its own I2C register). P13-P16 spare. P17 = emitter rail "
    "enable (high = on; pulled down)",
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
    "each emitter (160 mW rating): no damage, but firmware should drop P17 when it stops the gate",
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
    _cap("C1", "22uF", "5 V entry bulk, at J4", v5, gnd, C0805)
    _cap("C2", "100nF", "5 V entry bypass, at J4", v5, gnd)
    # the analog and logic regulators sit behind a bead, the pulsed emitter rail in front of it
    # (R1's arrangement and its part: 600 ohm at 100 MHz, 1.3 A)
    _two("FB1", "BLM18KG601SN1D", "bead: the regulators' 5 V, behind the emitter rail's pulses "
         "(LCSC C85833, R1's)", v5, v5a, "Inductor_SMD:L_0603_1608Metric", prefix="FB")
    _cap("C3", "10uF", "bead-side bulk for both 3.3 V regulators", v5a, gnd, C0805)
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
    _cap("C8", "10uF", "analog rail bulk", v3a, gnd, C0805)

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
    _cap("C133", "10uF", "MID bypass: 0.33 ohm at the 48 kHz carrier", mid, gnd, C0805)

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
    _cap("C9", "10uF", "U4 input", v5, gnd, C0805)
    for k in range(3):
        _cap("C%d" % (10 + k), "22uF", "emitter rail bulk: ten emitters at 62 mA for 10 us droop it "
             "0.1 V", vled, gnd, C0805)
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
    led_en += u3["P17"]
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
        port = "P0%d" % (i - 1) if i <= 8 else "P1%d" % (i - 9)
        en, a, k = Net("EMIT_EN%d" % i), Net("LED_A%d" % i), Net("LED_K%d" % i)
        en += u3[port]
        # 51 ohm on a 0.25 W 1206: 62 mA and 0.20 W at the rail's maximum with the gate stuck on.
        # THE SAME VALUE ON EVERY STRING (gauge agnostic): level is firmware's
        _res("R%d" % i, "51R", "emitter ballast, string %d: (V_LED - 1.35) / 51" % i, vled, a, R1206)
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
        for side, (o, inn, inp) in (("A", (1, 2, 3)), ("B", (7, 6, 5))):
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
    for port in ("P13", "P14", "P15", "P16"):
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
BOARD_NOTES = {
    "name": "optical_board",
    "silk_name": "OPTICAL BOARD", "silk_rev": "r2",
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
    # SIX LAYERS (owner 2026-12-01: "we can do 6 layer if need be"). On four, with In1 ground and In2
    # the analog rail, every signal had F.Cu and B.Cu only and the first route left 136 of 158 nets
    # open in the converter column. JLCPCB priced the step at about $9 an order on the brain board.
    #   F.Cu  parts, the summing nodes, short signals     In1  GND plane
    #   In2   signals                                      In3  signals
    #   In4   +3V3A plane (amplifiers, converters' AVDD)   B.Cu emitters, switches, signals, GND pour
    "layers": 6,
    "zones": [["GND", "F.Cu", 0.3], ["GND", "In1.Cu", 0.3], ["+3V3A", "In4.Cu", 0.3], ["GND", "B.Cu", 0.3]],
    "plane_layers": ["In1.Cu", "In4.Cu"],
    "stitch_nets": ["GND"],
    # 0.3 mm pour to other copper: the connector board's figure, the fab's table has room
    "zone_clearance": 0.3,
    # each converter's three ground pins (4, 15, 16) run 0.2 mm inward into its own grounded exposed
    # pad on the top layer, and that pad's vias reach the plane (as on R1, elec/optical.py)
    # ...and the ribbon header's pin 10: the only site for its via is under the rail's ferrite, and a
    # keep-clear there splits the +X strip so the rail's parts no longer seat (place_init, 2026-12-01).
    # It reaches ground through the back pour in the 1.5 mm lane between the header's rows, to pins 7
    # and 13 across the lane; the header's seven other ground pins keep their vias
    "stitch_exceptions": tuple("U%d.%d" % (u, p) for u in range(14, 19) for p in (4, 15, 16)) + ("J4.10",),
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


def photodiode_links():
    """BOARD_NOTES["tracks"]: each photodiode's seven cathode lands joined under its own body.

    The seven lands and the exposed pad are one cathode (Vishay 80218 p.3), and routed one by one
    they were 10 joins a summing node on the board's most crowded strip (23 nets open, 2026-12-01).
    Laid: one track along the row of lands 1-4, one along lands 8-6 (it stops short of land 5, the
    anode, at the row's +X end), and a link between the rows at the -X end. Under the body, where no
    other part's copper can be; the router then has ONE piece to reach per photodiode. Board frame,
    as the placements: lands 1-4 are the -Y row."""
    out = []
    cx = BOARD_NOTES["sensor_x"] - PD_OPTICAL_DX
    for i, y in enumerate(BOARD_NOTES["string_y"], 1):
        for side, sgn in (("A", -1.0), ("B", 1.0)):
            net, cy = "TIA_IN_%d%s" % (i, side), y + sgn * PD_OFFSET
            r = lambda dx, dy: (round(cx + dx, 4), round(cy + dy, 4))
            out.append((net, "F.Cu", 0.25, [r(0.69, 1.19), r(-2.0, 1.19), r(-2.0, -1.19), r(2.0, -1.19)]))
    return out


BOARD_NOTES["tracks"] = photodiode_links()


if __name__ == "__main__":
    optical_board()
    ERC()
    net_path = os.path.join(OUT_DIR, "optical_board.net")
    generate_netlist(file_=net_path)
    netcheck.no_orphan_pins(net_path)
    with open(os.path.join(OUT_DIR, "optical_board.board.json"), "w") as f:
        json.dump(BOARD_NOTES, f, indent=2)
    print("optical_board netlist written; %d open items" % len(BOARD_NOTES["open_items"]))
