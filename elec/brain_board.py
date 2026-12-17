"""Brain board -- the direct-drive instrument's audio, optical processing and USB-C power. x1.

    python3.12 elec/brain_board.py       # -> elec/out/brain_board.{net,board.json}

⚠ NOT A BOARD TO ORDER ANY MORE (2026-11-13, the split). As one 68 x 100 board it did not
route (ob10: 30 nets open after the full finish, 0.54 fill). It is now TWO boards stacked
face to face in the same box -- output_power.py and output_signal.py -- and THIS FILE IS
STILL THEIR CIRCUIT: output_split.py builds brain_board() and keeps one half of it, with
a board-to-board connector on the nets that cross (harness.OUTPUT_LINK). Change the
circuit here; change which half a part is on in output_split.py. Running this file alone
still writes the whole netlist, which is useful for checks and nothing else.

A NEW BOARD for branner's direct_bench instrument (user, 2026-11-12). output_panel.py is
the old instrument's board, is shipped, and is NOT touched by anything here; the audio
chain below is COPIED from its R2 (by tools in the bronner scratchpad, 2026-11-12), so a
fix to one does not reach the other. What is new, and why:

  * IT STANDS ON ITS EDGE. The board lies in the instrument's X-Z plane in the +X -Y
    corner (a box ~68 x 37 x 113), and its ports run VERTICALLY along the +X edge, out
    through the new thin +X endplate. The deck underside (z -3.2) is its top limit.
  * THE OPTICAL PROCESSING MOVED HERE (user), AND THE OPTICAL BOARD'S CONVERTERS TALK TO IT
    DIRECTLY (user, 2026-11-13: no forwarder MCU -- cost, and the STM32U5A5's stock -- "ribbon
    cable is fine"). The optical board is sensors, emitters, TIAs, its five TLV320ADC3140s and
    a quiet LDO; a 16-way 1.27 mm ribbon (J4) carries their TDM lanes, their I2C, the emitter
    gate and 5 V. This board's MCU is the old optical board's STM32H743IIT6 on the SAME SAI
    map it used there (SAI1 A/B + SAI2 A/B + SAI3 A, all on SAI1's clocks), so the lock-in
    firmware carries over; no USB3300, no ULPI. It is a FULL-SPEED DEVICE to the brain board's
    CM5 (J9, OTG_FS on PA11/PA12), and since 2026-12-07 a SECOND full-speed device through the
    hub (OTG_HS's own transceiver, PB14/PB15 -> U37 DS3): ten strings at 24 bit need both. It also REPLACES THE CH32V307: it clocks both audio
    converters (SAI4, PF6-PF9 + PB2), drives the relay, the jack mode and the gain pot. The hub (CH334F) and the CH340
    flash path are gone: the H743's ROM DFU loader lives on OTG_FS, so the CM5 flashes
    it over J9 (USB-only firmware rule); BOOT0 has a pad for recovery.
  * DUAL USB-C POWER + DATA (work item R2-6). J1 and J2 each sink USB PD (5-20 V; EPR is
    not enabled) through an STUSB4500 (2026-12-04, for 100 W; the HUSB238 before it, the AP33772S until 2026-11-30), and LM74700 ideal diodes OR the two onto VIN_BUS,
    so a second charger can be plugged or pulled while playing. The OR-ed 5-20 V goes to
    the brain board on J10 + J12, two 4-way XH leads in parallel sized for the two-charger
    worst case (10 A, 22 AWG), measured by U16, with the logic on J11
    (harness.BRAIN_POWER / BRAIN_SIGNAL); the 24 V boost is THERE,
    beside the motors it feeds and away from this board's pickup preamp (see J10). Each
    port's USB 2.0 data reaches the CM5's gadget port through a TS3USB221 (U17 -> J3). No
    barrel jack, no brick.
  * THE MCU AND THE AUDIO START BEFORE THE 24 V, AND THAT ORDER IS THE POINT. VSTBY is
    either port's VBUS through a Schottky (D14/D16) -- vSafe5V is there the moment a
    charger is attached, before any PD contract -- and feeds U5 -> +5V -> U21 -> +3V3D.
    So the H743 is running before anything big is: it reads BOTH chargers' offers over
    I2C, picks the contract and the power mode (R2-6: full / reduced / minimal), and only
    then raises BRAIN_EN (low at rest) and, for a weak charger, LOW_PWR. "Never cut a
    running Pi" becomes "never START one on a contract that cannot hold it."
  * THE MAGNETIC PICKUP (J8, slotted screw terminals, user: "accessible if possible") and
    the TRS jack (J5) keep R2's analog chain exactly. Its notes are copied with it and
    still read true -- except that "U1" in them was the CH32V307 and is the H743 here.

OPEN ITEMS (in BOARD_NOTES["open_items"] too, so they print with the board):
  - (2026-11-30) the port chip is the HUSB238 and the port switch a P-FET (DMP4015SPS-13): pad 11 (EP) is
    GND on the HUSB238 (datasheet p.4 table 1), the FET is 1-3 S, 4 G, 5-8 D = the tab. Citations in
    PD_PINOUTS below.
  - The brain board takes the boost (LM5122, SNVS954H 8.2 values; inrush behind BRAIN_EN)
    and the power button: it is designed to harness.BRAIN_POWER / BRAIN_SIGNAL.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# BRAIN_BOARD_OUT points a trial layout/route at a COPY (never mid-run over elec/out)
OUT_DIR = (os.environ.get("BRAIN_BOARD_OUT")
           or os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"))
os.makedirs(OUT_DIR, exist_ok=True)
os.chdir(OUT_DIR)

import json  # noqa: E402

from skidl import ERC, Net, Part, Pin, generate_netlist  # noqa: E402

import harness                                      # noqa: E402
import netcheck                                     # noqa: E402
import buck_cell as BC                              # noqa: E402
import cm5_mech as CM5                              # noqa: E402

# The analog chain below is output_panel's R2, copied with its REV switches in place; this
# board is R2's chain and only that, so REV is a constant here, not an environment knob.
REV = 2
# ⚠ brain_board IS R1 UNTIL ONE IS ORDERED (user, 2026-11-20): a revision number goes up only
# when a board has been ordered and a new version of it is designed. The Kelvin net-ties
# below are an R1 DESIGN OPTION, not a revision: BRAIN_KELVIN_TIES=1 puts them in the netlist.
# Default off only because W48w seed 1 was routed without them (its Kelvin paths are a
# scripted ECO); a fresh placement/route should turn them on.
KELVIN_TIES = os.environ.get("BRAIN_KELVIN_TIES", "0") == "1"
# BRAIN_POWER_SIZING=1 (R1 design option, lead 2026-11-20): the power copper sized from AUDITED
# amps. ws1 (W48w seed 1) failed the widepath gate on 29 of 48 power paths -- 10 A of VIN on a
# 0.38 mm In2 track -- because declared amps were stacked budgets and the router drew power at
# 1.0 mm on any layer. With the option: every quality.power_paths amps value carries its source
# (1 = a rating or limit the copper must carry, 2 = a measured / datasheet load, 3 = a guess)
# and a citation (_AMPS_AUDIT); the router draws power up to 4.0 mm (power_w_max) and keeps
# every power_paths net on F.Cu / B.Cu (net_layers, never relaxed -- the 0.5 oz inner layers
# ask 5.2x the outer width); and brain.py's R113 (R313 here) limits the CM5 at 3.85 A.
POWER_SIZING = os.environ.get("BRAIN_POWER_SIZING", "0") == "1"
CM5_PROTECT = os.environ.get("BRAIN_CM5_PROTECT", "efuse")       # brain.py U21: "efuse" | "fuse_crowbar"

P = Pin.types.PASSIVE

USBC_FP = "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12"
# ⚠ NMJ6HCD2, NOT NMJ4HCD2: the 4 is the TS part and the 6 is its TRS sibling.
# Same body, same bushing, same panel cut-out, same mounting -- the TRS simply adds the
# RING and RING_N lands, and its pad set is a strict SUPERSET of the TS one (checked pad
# by pad, 2026-09-30). So the mechanical work already done against the TS part -- the
# 3.0 mm panel clamp, TS_SHOULDER_DEPTH, the endplate counterbore, _FRONT["J5"] -- all
# still holds, and the change costs a footprint name.
TRS_FP = "Connector_Audio:Jack_6.35mm_Neutrik_NMJ6HCD2_Horizontal"
# Kycon KPJX-4S-S, the 4-pin snap-and-lock power jack (user, 2026-10-01). The supply is
# a Mean Well GST160A24-R7B desktop adapter, 6.67 A, and its lead ends in a Kycon KPPX-4P;
# the PJ-102AH barrel jack that stood here is rated 5 A and does not take that plug.
# 7.5 A per pin, two pins per rail. Footprint drawn from Kycon's own land pattern:
# elec/footprints/Steel.pretty.
DC_FP = "Steel:Kycon_KPJX-4S-S"
XH_FP = "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical"
# SIDE ENTRY since the split (2026-11-13): the two brain boards face each other ~15 mm
# apart, so a vertical plug would point into the other board. Every internal lead now
# enters from the -X edge, as the brain board's do (its S6B-XH-SM4-TB, the same part).
XH6_FP = "Connector_JST:JST_XH_S6B-XH-SM4-TB_1x06-1MP_P2.50mm_Horizontal"
PH6_FP = "Connector_JST:JST_PH_S6B-PH-SM4-TB_1x06-1MP_P2.00mm_Horizontal"
TERM_FP = "TerminalBlock:TerminalBlock_MaiXu_MX126-5.0-02P_1x02_P5.00mm"
TERM_FP_R2 = "Steel:MaiXu_MX128-5.0-02P_1x02_P5.00mm"     # slotted: no second tool (R2-3)
TERM_FP_PLUG2 = "Steel:DORABO_DB2ERC-2.54-02P_1x02_P2.54mm_Horizontal_Mated"   # J8, pluggable; the 2.54 mm pair since 2026-12-01
MCU_FP = "Package_DFN_QFN:QFN-68-1EP_8x8mm_P0.4mm_EP5.2x5.2mm"
ADC_FP = "Package_SO:TSSOP-14_4.4x5mm_P0.65mm"     # PCM1808PWR is a 14-pin TSSOP
DAC_FP = "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm"
HUB_FP = "Package_DFN_QFN:HVQFN-24-1EP_4x4mm_P0.5mm_EP2.5x2.5mm"
# DPDT signal relay, 5 V coil. Only ONE pole switches audio (the tip); an
# unbalanced output has nothing for the second pole to do, and a DPDT in this
# package is what is stocked.
RELAY_FP = "Relay_SMD:Relay_DPDT_Omron_G6K-2F-Y"


# ⚠ THE REF IS PINNED FROM THE TAG. Every call passes a tag that spells the intended
# ref, and without ref= that agreement is a COINCIDENCE of CREATION ORDER, not a
# mechanism. On lever_sensor, adding a single resistor in the middle of the file consumed
# R5 and pushed every later resistor up one -- and BOARD_NOTES["placements"] is keyed by
# ref, so parts silently referred to refs that no longer existed while a new one with no
# placement would have landed on the board ORIGIN. ERC passed and the netlist was valid.
# This board had the same latent fault; pinning the ref makes creation order irrelevant.
def _r(tag, value, desc, fp="Resistor_SMD:R_0402_1005Metric"):
    return Part(name="R", ref_prefix="R", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
                value=value, description=desc, footprint=fp,
                pins=[Pin(num=1, func=P), Pin(num=2, func=P)])


def _c(tag, value, desc, fp="Capacitor_SMD:C_0402_1005Metric"):
    return Part(name="C", ref_prefix="C", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
                value=value, description=desc, footprint=fp,
                pins=[Pin(num=1, func=P), Pin(num=2, func=P)])


# ⚠ AND _d WAS THE ONE THAT NEVER GOT THE FIX. The note above says a ref that agrees
# with its tag "without ref= ... is a COINCIDENCE of CREATION ORDER" -- and _r and _c were
# both pinned while the diode helper was left as it was, so the fault the note describes
# was still live in this file. Adding D7 for the ring's phantom guard BEFORE D6 in the
# source proved it: the netlist came out with "D7" carrying +24V and PWR_GND, which are
# D6's nets, because skidl had numbered them by creation order and the placement dict --
# keyed by ref -- then put each part at the other one's coordinates. DRC found it as a
# solder-mask bridge between parts that should not have been near each other.
# Caught in one route. It would have been much harder to see in a year.
def _bind(part, ways, nets):
    """Join each of `part`'s ways to the net its harness NAME maps to, and hold the order
    to the standard (harness.py). By name, never by way number."""
    harness.check_ways(ways, ("V24", "V5"), ("GND", harness.NC), where=part.ref)
    for i, n in enumerate(ways):
        if n in nets:
            nets[n] += part[i + 1]


def _d(tag, value, desc, fp="Diode_SMD:D_SOD-523"):
    return Part(name="D", ref_prefix="D", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
                value=value, description=desc, footprint=fp,
                pins=[Pin(num=1, func=P), Pin(num=2, func=P)])


def _usbc(tag, desc, value="TYPE-C-31-M-12"):
    pins = ([Pin(num=n, func=P) for n in
             ("A1", "A4", "A5", "A6", "A7", "A8", "A9", "A12",
              "B1", "B4", "B5", "B6", "B7", "B8", "B9", "B12")]
            + [Pin(num="SH", func=P)])
    return Part(name="USB_C_Receptacle", ref_prefix="J", ref=tag, tag=tag, dest="NETLIST",
                tool="skidl", value=value, description=desc,
                footprint=USBC_FP, pins=pins)


def _fix(tag, value, desc, fp, pins):
    """A part whose pins are numbers only; the ref is pinned from the tag (see _r)."""
    return Part(name=value, ref_prefix=tag.rstrip("0123456789"), ref=tag, tag=tag,
                dest="NETLIST", tool="skidl", value=value, description=desc, footprint=fp,
                pins=[Pin(num=i, func=P) for i in pins])


def _cap(tag, value, desc, a, b, fp="Capacitor_SMD:C_0402_1005Metric"):
    c = _c(tag, value, desc, fp)
    a += c[1]
    b += c[2]
    return c


def _res(tag, value, desc, a, b, fp="Resistor_SMD:R_0402_1005Metric"):
    r = _r(tag, value, desc, fp)
    a += r[1]
    b += r[2]
    return r


C0402, C0805 = "Capacitor_SMD:C_0402_1005Metric", "Capacitor_SMD:C_0805_2012Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
# Pinout citations for the PD parts, read 2026-11-13 against the maker's sheets AND the KiCad
# footprints' pad numbering (output_split's power half and the brain cite them from here).
PD_PINOUTS = {
    "WSD40120DN56G": "Winsok WSD40120DN56G datasheet Dec.2014 (LCSC C507088) p.1 'DFN5X6-8 Pin "
                     "Configuration' photo + schematic: S S S G on the four separate leads from the "
                     "pin-1 dot (1-3 S, 4 G), drain the tab side. The sheet has no outline drawing; "
                     "the land is the common DFN5x6 one (NCE NCEP4090GU V4.0 p.5, the part it "
                     "replaced). KiCad TDSON-8-1: pads 1-4 the leads, pad 5 the tab spanning 5-8",
    "STUSB4500QTR": "ST DS12499 (rev 5, LCSC C2678061's copy) p.3 fig. 2 QFN-24 top view + p.4 table 1: "
                    "1 CC1DB, 2 CC1, 3 NC, 4 CC2, 5 CC2DB, 6 RESET, 7 SCL, 8 SDA, 9 DISCH, 10 GND, 11 ATTACH, "
                    "12 ADDR0, 13 ADDR1, 14 POWER_OK3, 15 GPIO, 16 VBUS_EN_SNK, 17 A_B_SIDE, 18 VBUS_VS_DISCH, "
                    "19 ALERT, 20 POWER_OK2, 21 VREG_1V2, 22 VSYS, 23 VREG_2V7, 24 VDD, EP ground. p.32 table "
                    "23: 4 x 4, 0.5 pitch, pad 2.70 (2.55-2.80) -- KiCad QFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm, "
                    "pads 1-24 counter-clockwise from pin 1, pad 25 the EP. Read 2026-12-04",
    "DMP4015SPS-13": "Diodes DMP4015SPS datasheet (LCSC C155290) p.1 PowerDI5060-8 top view + "
                     "internal schematic: 1-3 S, 4 G, 5-8 D. KiCad TDSON-8-1: pads 1-4 the "
                     "leads, pad 5 the drain tab spanning 5-8 (as the WSD40120DN56G beside it)",
    "PTCFW-H22A-005": "YUWENFA PTCFW-H22A-005 drawing P-TCF-003 rev A0 (LCSC C54829820) sheet 2/3, "
                      "PIN ASSIGNMENTS: A1/A12/B1/B12 GND, A4/A9/B4/B9 VBUS, A5 CC1, B5 CC2, A6/B6 D+, "
                      "A7/B7 D-, A8/B8 SBU; its recommended layout (component side) puts A1/B12 at the "
                      "left end and A12/B1 at the right, 8.64 slot span, 4.18 / 5.79, two 0.65 pegs -- "
                      "TYPE-C-31-M-12's land, which KiCad's USB_C_Receptacle_HRO_TYPE-C-31-M-12 numbers "
                      "by the same names (read 2026-11-13)",
    "LM74700QDBVRQ1": "TI SNOSD17G p.3 Figure 5-1 / Table 5-1, DBV (SOT-23-6): 1 VCAP, 2 GND, 3 EN, "
                      "4 CATHODE, 5 GATE, 6 ANODE (the DDF table 5-2 differs); FET source on ANODE, "
                      "drain on CATHODE. KiCad SOT-23-6 pads 1-6 as numbered",
}
C1206, C1210 = "Capacitor_SMD:C_1206_3216Metric", "Capacitor_SMD:C_1210_3225Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
# WSD40120DN56G, DFN5x6-8, 40 V 1.8 mR at 10 V / 2.6 mR at 4.5 V max (LCSC C507088). The usual
# PowerPAK SO-8 land: pads 1-3 source, 4 gate, 5 the drain tab -- confirmed against Winsok's
# sheet p.1 on 2026-12-04 (PD_PINOUTS).
FET_FP = "Package_TO_SOT_SMD:TDSON-8-1"


# PCB_QUALITY M40: the FET every power switch on the board shares, and why it may not change
NFET_DNS = ("DO NOT SUBSTITUTE without re-checking: WSD40120DN56G -- 40 V, +-20 V gate (the LM74700's "
            "charge pump puts up to 15 V on it), RDS(on) specified at a 4.5 V gate, 45 nC (the LM5122's "
            "drive loss); the NCEP4090GU it replaced on 2026-12-04 (out of stock) fits the same land")


def _nfet(tag, desc, value="WSD40120DN56G"):
    if value == "WSD40120DN56G":
        desc = desc + ". " + NFET_DNS
    return Part(name="Q_NMOS", ref_prefix="Q", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
                value=value, description=desc, footprint=FET_FP,
                pins=[Pin(num=1, name="S1", func=P), Pin(num=2, name="S2", func=P),
                      Pin(num=3, name="S3", func=P), Pin(num=4, name="G", func=P),
                      Pin(num=5, name="D", func=P)])


# The port switches are P-channel since the HUSB238 (2026-11-30): its GATE is an open drain that
# pulls a P-FET's gate down. DMP4015SPS-13 (LCSC C155290): -40 V, +-25 V gate, 15 mR max at
# -4.5 V (the 5 V contract's drive through 49k9 / 5k1), 11 mR at -10 V; PowerDI5060-8 on the
# land the N-FETs use (PD_PINOUTS).
def _pfet(tag, desc):
    return Part(name="Q_PMOS", ref_prefix="Q", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
                value="DMP4015SPS-13", description=desc + ". DO NOT SUBSTITUTE: DMP4015SPS-13 "
                "-- 40 V, RDS(on) specified at a -4.5 V gate, +-25 V gate rating",
                footprint=FET_FP,
                pins=[Pin(num=1, name="S1", func=P), Pin(num=2, name="S2", func=P),
                      Pin(num=3, name="S3", func=P), Pin(num=4, name="G", func=P),
                      Pin(num=5, name="D", func=P)])


# ── THE MCU: STM32H743IIT6, LQFP-176 -- the optical board's part and pin map ─────────────
# The optical board's map (optical.PIN, derived from KiCad's STM32H743IITx symbol and checked
# by re-deriving the LQFP144 map from its own symbol) plus the pins this board adds, read the
# same way from MCU_ST_STM32H7.kicad_sym (KiCad 10, 2026-11-12). PA4 = 50 and PB4 = 162 agree
# between the two reads.
MCU_VDD = (15, 23, 36, 49, 62, 72, 82, 91, 103, 127, 136, 149, 159, 172)
MCU_VSS = (14, 22, 48, 61, 71, 90, 102, 113, 126, 135, 148, 158)
PIN = {
    "PA0": 40, "PA1": 41, "PA2": 42, "PA3": 47, "PA4": 50, "PA5": 51,
    "PA6": 52, "PA7": 53, "PA13": 124, "PA14": 137,
    "PB0": 56, "PB1": 57, "PB3": 161, "PB4": 162, "PB5": 163,
    "PB10": 79, "PB11": 80, "PB12": 92, "PB13": 93, "PB14": 94, "PB15": 95,
    "PC0": 32, "PI11": 13, "PH4": 45, "PH0": 29, "PH1": 30,
    "PE2": 1, "PE3": 2, "PE4": 3, "PE5": 4, "PE6": 5,
    "PF0": 16, "PF1": 17,
    "NRST": 31, "BOOT0": 166, "PDR_ON": 171,
    "VBAT": 6, "VDDA": 39, "VSSA": 37, "VREF+": 38, "VDD33_USB": 114,
    "VCAP1": 81, "VCAP2": 125,
    # new on this board
    "PA11": 122, "PA12": 123, "PB6": 164, "PB7": 165, "PH7": 84, "PH8": 85,
    "PD8": 96, "PD9": 97, "PD10": 98, "PD11": 99, "PD12": 100, "PD13": 101, "PD3": 145, "PD4": 146,
    "PG2": 106, "PG3": 107, "PG6": 110, "PG7": 111, "PG8": 112,
    "PE7": 68, "PE8": 69, "PE11": 74, "PE12": 75, "PE14": 77,
    # the optical lanes' and SAI4's (KiCad 10 MCU_ST_STM32H7.kicad_sym, STM32H743IITx, its
    # pins' alternate-function lists, read 2026-11-13)
    "PF6": 24, "PF7": 25, "PF8": 26, "PF9": 27, "PB2": 58, "PI6": 175, "PD1": 143,
}
# Everything else this board asks of the MCU: net name -> port. AF in the comment.
MCU_IO = {
    # THE OPTICAL LANES, exactly the optical board's map (optical.py SAI_CLK / SAI_SD): 192 kHz,
    # BCLK 12.288 MHz, one lane per converter, SAI2 and SAI3 synchronous slaves of SAI1
    "SAI_SCK": "PE5",       # SAI1_SCK_A
    "SAI_FS": "PE4",        # SAI1_FS_A
    "SAI_SD1": "PE6",       # SAI1_SD_A   <- optical U15
    "SAI_SD2": "PE3",       # SAI1_SD_B   <- U16
    "SAI_SD3": "PA0",       # SAI2_SD_B   <- U17
    "SAI_SD4": "PI6",       # SAI2_SD_A   <- U18
    "SAI_SD5": "PD1",       # SAI3_SD_A   <- U19
    "OPT_EMIT": "PB3",      # TIM2_CH2: the emitter gate, frequency-locked to FSYNC (optical.py)
    # SAI4 for the 48 kHz audio converters, its own clock domain: block B master-transmit to
    # the DAC, block A synchronous to block B receiving the ADC (SAI4's A clock pins are
    # PE4/PE5 only, which the optical lanes hold)
    "I2S_CK": "PF8",        # SAI4_SCK_B
    "I2S_WS": "PF9",        # SAI4_FS_B
    "I2S_SDO": "PF6",       # SAI4_SD_B   -> PCM5102A DIN
    "I2S_SDI": "PB2",       # SAI4_SD_A   <- PCM1808 DOUT
    "I2S_MCK": "PF7",       # SAI4_MCLK_B
    "MCU_DM": "PA11",       # OTG_FS_DM -> J9, the brain board's CM5
    "MCU_DP": "PA12",       # OTG_FS_DP
    # THE SECOND LINK (owner 2026-12-07: keep the H743, two full-speed links). The H743's other USB
    # core (OTG_HS) has its own on-chip FULL-SPEED transceiver on PB14 / PB15 (DS12110 Table 9, p.75:
    # pin 94 PB14 OTG_HS_DM, pin 95 PB15 OTG_HS_DP), no ULPI and no part. It goes to the hub's DS3.
    "MCU2_DM": "PB14",      # OTG_HS_DM (embedded FS PHY) -> U37 DS3
    "MCU2_DP": "PB15",      # OTG_HS_DP
    # three I2C buses: the two port chips keep a bus each (both STUSB4500 at 0x28), as the HUSB238s had
    "PDA_SCL": "PB6", "PDA_SDA": "PB7",          # I2C1 AF4 -> U13, port J1
    "PDB_SCL": "PH7", "PDB_SDA": "PH8",          # I2C3 AF4 -> U14, port J2
    "I2C2_SDA": "PF0", "I2C2_SCL": "PF1",        # I2C2 AF4 -> J4, the optical board's converters only
    # the gain pot on SPI4 (or bit-banged: three plain outputs)
    "POT_CS": "PE11", "POT_SCK": "PE12", "POT_SDI": "PE14",
    "RELAY": "PD8", "JACK_MODE": "PD9",
    # (PD10 / PD11 were the AP33772S's INT lines; the STUSB4500's ALERT is left open and the chip polled -- free)
    "INA_ALERT_N": "PD12",
    "OPT_VBUS_EN": "PD13", "OPT_FAULT_N": "PG2",
    "DATA_SEL": "PG3",      # U17: low = J1's pair to the CM5, high = J2's
    # the brain-board signal lead, J11 (harness.BRAIN_SIGNAL)
    "BRAIN_EN": "PE7",      # high = the brain board may start its boost and 24 V
    "LOW_PWR": "PG7",       # high = MINIMAL mode: the brain board leaves the CM5 off
    # PWR_BTN IS DEBOUNCED IN FIRMWARE, ON PURPOSE (manual review M41, 2026-11-30): the path
    # SW_SENSE -> R257 -> Q212 -> PWR_BTN (R117 10k up) carries no capacitor. PE8 is level-read
    # by polling and believed after 20 ms stable; it is never an EXTI, wake or reset source
    # (FIRMWARE_NOTES). The power path itself is debounced in hardware (R255 / C250 at Q203,
    # C248 at Q202's gate).
    "PWR_BTN": "PE8",       # the power button, from the brain board (open drain)
    "BRAIN_PG": "PG8",      # the brain board's 24 V is good (open drain)
    "PWR_LEAD1_N": "PD3",   # J10 power lead present (LOW); its way 3 is GND at the brain
    "PWR_LEAD2_N": "PD4",   # J12 power lead present (LOW)
}


# THE BRAIN BOARD IS THE BRAIN (user, 2026-11-13): brain.py's circuit is built onto this one
# (its field connectors replaced by the connector-board ribbon). False = the two-board design.
MERGED = True
# copper layers: 6 since 2026-11-23 (user); BRAIN_LAYERS=4 rebuilds the 4-layer board to compare
LAYERS = int(os.environ.get("BRAIN_LAYERS", "6"))
assert LAYERS in (4, 6), LAYERS


# THE H743 TAKES THE CH32's JOB (user, 2026-11-13: "unify more work onto a single processor").
# The CH32V307's signals, onto free H743 ports -- every one read from KiCad 10's
# MCU_ST_STM32H7.kicad_sym (STM32H743IITx, pin numbers + alternate functions, 2026-11-13) and
# checked unused by the merged netlist. FDCAN2 RX/TX on PB12/PB13 is the H743's own pair; FDCAN1
# on PH13/PH14 (PA11/PA12 is OTG_FS). USART1 on PA9/PA10 is one of the H74x ROM loader's ports
# (ST AN2606); PA9's OTG_FS VBUS-sense alternate stays off (firmware). The CH32's BTN_IN /
# LOW_PWR_IN / BRAIN_PG_N copies go: this MCU drives LOW_PWR and reads PWR_BTN already, and
# reads +24V itself on SENSE_24V.
FOLD = MERGED
FOLD_IO = {
    "CAN1_TX": "PH13", "CAN1_RX": "PH14",       # FDCAN1 -> U202 TCAN3413, bus A (motors)
    "CAN2_TX": "PB13", "CAN2_RX": "PB12",       # FDCAN2 -> U203 SN65HVD230, bus B (arms)
    "MCU_TX": "PA9", "MCU_RX": "PA10",          # USART1 <-> CM5 UART4 (R230 / R231), ROM loader
    "SENSE_24V": "PA4", "SENSE_5V": "PA5",      # ADC1_INP18 / ADC1_INP19, the brain's dividers
    "PG_5V": "PG0",                             # U205's power-good
    "BUSB_FAULT_N": "PG1",                      # the arm 5 V switches' fault (open drain)
    "EN_PED": "PE13", "EN_LEV": "PE15",         # the arm 5 V switches
    "PWR_HOLD": "PG4",                          # holds Q202 on through the CM5's shutdown
    "CM5_ON": "PG5",                            # CM5_3V3 is up
    "CM5_PWRBTN": "PG9",                        # -> Q214 -> the CM5's PWR_Button
}
FOLD_PINS = {"PH13": 128, "PH14": 129, "PB12": 92, "PB13": 93, "PA9": 120, "PA10": 121,
             "PA4": 50, "PA5": 51, "PG0": 66, "PG1": 67, "PE13": 76, "PE15": 78, "PG4": 108,
             "PG5": 109, "PG9": 152}
# THE LINES FLASH MODE CLAMPS LOW, each behind a 2k2 from its MCU pin (PCB_QUALITY M43: no
# firmware on any part may close the flashing path, and power and enables are part of it).
# With a PC on the service port and U1 running ANY image: BRAIN_EN would start the 24 V boost
# off the PC's 5 V, LOW_PWR would hold the CM5 off (Q215), CM5_PWRBTN held 5 s forces it off,
# and the rest are loads the PC's port cannot carry. Line -> its series resistor.
FLASH_CLAMPED = {"BRAIN_EN": "R48", "LOW_PWR": "R49", "CM5_PWRBTN": "R50", "OPT_VBUS_EN": "R51",
                 "EN_PED": "R52", "EN_LEV": "R53", "RELAY": "R54"}
# THE J4 CONTRACT: what this board asks of whatever is on the far end of the optical ribbon
# (harness.OPT_RIBBON). The optical board is being redesigned and has no netlist yet, so its end
# is DECLARED, here, and the records that depend on it quote this text (manual review M1 / M18 /
# M20 / M34, 2026-11-29 and 2026-11-30).
J4_CONTRACT = (
    "J4 contract (harness.OPT_RIBBON, a straight 20-way IDC ribbon, wire n = way n at both ends): "
    "the optical board's logic supply IOVDD is 3.3 V, made on the optical board from the ribbon's "
    "5 V (ways 1 / 2, +5V_OPT, switched and limited by U15); every signal on the ribbon is 3.3 V "
    "logic against that IOVDD. THE OPTICAL BOARD KEEPS THE I2C2 PULL-UPS: one pair, SDA (way 18) "
    "and SCL (way 19) to its own 3.3 V IOVDD, and this board fits none -- so nothing drives the "
    "converters' I2C pins while +5V_OPT is off. The value is the optical board's to choose: 2k2 "
    "keeps fast mode available, 4k7 holds the bus to 100 kHz (FIRMWARE_NOTES). SAI_SCK (way 4) "
    "and SAI_FS (way 6) arrive through 33R at this board's MCU (R332 / R333); the five data "
    "lanes are driven by the optical board's converters")
if FOLD:
    for _k, _v in FOLD_PINS.items():
        assert PIN.get(_k, _v) == _v, _k
    PIN.update(FOLD_PINS)
    MCU_IO.update(FOLD_IO)
    del MCU_IO["BRAIN_PG"]                      # nobody reports +24V good to itself

# PIN SWAPPING (user, 2026-11-23: "make the pipeline do what the human would"): an engineer
# picks each plain-GPIO line's pin by where its wire goes. BRAIN_PINSWAP names a json
# {"pins": {signal: [port, pin number]}} written for a placement (scratch fz/pinswap.py: an
# exact assignment, interrupt inputs kept on distinct EXTI lines, SWD/JTAG/RTC/clock pins
# left alone). Only plain GPIO moves; every peripheral pin stays where its AF puts it.
_PINSWAP = os.environ.get("BRAIN_PINSWAP")
if _PINSWAP:
    for _sig, (_port, _num) in json.load(open(_PINSWAP, encoding="utf-8"))["pins"].items():
        assert _sig in MCU_IO, _sig
        assert PIN.setdefault(_port, _num) == _num, (_port, _num)
        MCU_IO[_sig] = _port
    assert len(set(MCU_IO.values())) == len(MCU_IO), "two signals on one pin"


def _circuit_parts():
    from builtins import default_circuit         # skidl 2.x keeps it there
    return list(default_circuit.parts)


def _renumber(parts, offset):
    """REF n -> REF n+offset for the parts another file built (brain.py's, +200): one board,
    one set of refs. A ref with no trailing number is refused rather than guessed."""
    import re as _re
    for pt in parts:
        m = _re.match(r"^([A-Z]+)(\d+)(?:_\d+)?$", pt.tag or pt.ref)
        assert m, "cannot renumber %r" % (pt.tag or pt.ref)
        old = pt.tag or pt.ref
        pt.ref = pt.tag = "%s%d" % (m.group(1), int(m.group(2)) + offset)
        for pin in pt.pins:                  # its "<ref>_NC_<n>" nets follow the ref
            for net in pin.nets:
                nm = _re.match(r"^%s_NC_(\d+)(?:_\d+)?$" % _re.escape(old), net.name)
                if nm:
                    net.name = "%s_NC_%s" % (pt.ref, nm.group(1))
    # ⚠ A DESCRIPTION'S REFS ARE RENUMBERED TOO (mP0 A2 audit, 2026-11-15): brain.py's C238
    # says "U10 switch decoupling" -- its U10, the board's U210 -- and on the merged board U10
    # is the AD8402, so auto_decaps read the cap as someone else's and U210.10 went without.
    # Every ref of a renumbered part named in a description moves with it.
    moved = {}
    for pt in parts:
        m = _re.match(r"^([A-Z]+)(\d+)$", pt.ref)
        if m:
            moved["%s%d" % (m.group(1), int(m.group(2)) - offset)] = pt.ref
    sub = lambda t: _re.sub(r"(?<![A-Za-z0-9])([A-Z]+\d+)(?![0-9])",
                            lambda g: moved.get(g.group(1), g.group(1)), t)
    for pt in parts:
        if getattr(pt, "description", None):
            pt.description = sub(pt.description)
        for k, v in list((getattr(pt, "fields", None) or {}).items()):
            if isinstance(v, str):
                pt.fields[k] = sub(v)


# the signals that cross the audio isolation barrier (U32-U34): MCU -> audio unless noted
XING = ("I2S_MCK", "I2S_CK", "I2S_WS", "I2S_SDO", "I2S_SDI", "POT_CS", "POT_SCK", "POT_SDI",
        "JACK_MODE")
# the audio section, grown from these over every net but the barrier's (_audio_parts)
AUDIO_SEEDS = ("U2", "U3", "U6", "U7", "U8", "U9", "U10", "U11", "U12", "J5", "J8")
BARRIER = ("U30", "U32", "U33", "U34")        # one side each: wired explicitly
QSOP16 = "Package_SO:QSOP-16_3.9x4.9mm_P0.635mm"


def _isolation(gnd, agnd, v5_pre, v3d, v3v3, v5, iso9_raw, iso9, io, iso):
    """The barrier: U30 (power) and U32-U34 (logic). Pinouts READ, not remembered, except
    where an open item says otherwise:
      ISO7741 / ISO7740, DBQ (QSOP-16): TI SLLSEP4K Table 4-1 -- 1 VCC1 2 GND1 3 INA 4 INB
        5 INC 6 OUTD (7741) / IND (7740) 7 EN1 (7741) / NC (7740) 8 GND1 9 GND2 10 EN2
        11 IND (7741) / OUTD (7740) 12 OUTC 13 OUTB 14 OUTA 15 GND2 16 VCC2. Non-F parts
        output HIGH on an open input or an unpowered side 1 (Table 7-2): POT_CS idles high
        (deselected), as R39 / R40 wanted.
      ISO7710F, D (SOIC-8): TI SLLSER9E -- 1 VCC1 2 IN 3 VCC1 4 GND1 5 GND2 6 OUT 7 NC 8 VCC2;
        F = LOW on an open input: JACK_MODE reads balanced through the MCU's reset.
      LP2985-50, DBV: TI SLVS522S Table 4-1 -- 1 VIN 2 GND 3 ON/OFF 4 BYPASS 5 VOUT; 16 V max
        in (legacy die), 2.2 uF ceramic out, 10 nF bypass (7.1.3).
      B0509S-1WR3 (YLPTEC, SIP-4, LCSC C5369463): 1 -Vin 2 +Vin 3 -Vout 4 +Vout -- READ off the
        pin-definition table and drawing of YLPTEC's B_S-1WR3 sheet rev A2.1 (2024-07-19) p.4,
        2026-11-14 (the MEE1 pattern, as assumed). Its minimum load is 10 % of rated (p.4 s3)."""
    p = Pin.types.PASSIVE
    u30 = Part(name="DCDC_ISO", ref_prefix="U", ref="U30", tag="U30", dest="NETLIST", tool="skidl",
               value="B0509S-1WR3", description="1 W isolated DC-DC, 5 -> 9 V unregulated, "
               "1.5 kV: the audio section's power, across the barrier (YLPTEC). Loaded to 88-89 mA "
               "of its 111 mA on summed datasheet maxima (80 %), 44 % on typicals: accepted, M33 "
               "2026-11-30, measured on the first board",
               footprint="Converter_DCDC:Converter_DCDC_Murata_MEE1SxxxxSC_THT",
               pins=[Pin(num=i, func=p) for i in range(1, 5)])
    gnd += u30[1]
    v5_pre += u30[2]
    agnd += u30[3]
    iso9_raw += u30[4]
    # 9 V, not 5: the module is unregulated (its output climbs at light load), so it feeds
    # a low-noise LDO with headroom rather than the converters directly -- and the LDO's
    # PSRR is the module's ripple filter, after FB1
    u31 = Part(name="LDO_5V", ref_prefix="U", ref="U31", tag="U31", dest="NETLIST", tool="skidl",
               value="LP2985-50DBVR", description="the audio's +5V: low-noise LDO, 150 mA, "
               "16 V in, from the isolated 9 V (TI SLVS522S)",
               footprint="Package_TO_SOT_SMD:SOT-23-5",
               pins=[Pin(num=i, func=p) for i in range(1, 6)])
    byp = Net("ISO_LDO_BYP")
    iso9 += u31[1], u31[3]
    agnd += u31[2]
    byp += u31[4]
    v5 += u31[5]
    for tag, val, a, b, why, fp in (
            ("C160", "4.7uF/10V", v5_pre, gnd, "U30 input", C0805),
            ("C161", "4.7uF/25V", iso9_raw, agnd, "U30 output, before FB1", C0805),
            ("C162", "10uF/25V", iso9, agnd, "U31 input, after FB1 (10 uF: manual review M4, 2026-11-30)", C0603),
            ("C163", "10nF C0G", byp, agnd, "U31 noise bypass (SLVS522S 7.1.3)", C0402),
            ("C164", "4.7uF/10V", v5, agnd, "U31 output: 2.2 uF minimum effective", C0805)):
        _cap(tag, val, "isolated supply: " + why, a, b, fp)
    # R60, THE MINIMUM LOAD (lead, 2026-11-14): U30 wants >= 10 % of its 111 mA (YLPTEC p.4 s3).
    # Running, the audio side draws ~41 mA typ / ~80 max -- PCM1808 8.6 + 5.9 (11 + 8 max,
    # SBAS379), PCM5102A 7 + 11 at zero data (13 + 32 max, SLAS859C), the isolators' side 2
    # ~8, four TLV9061 2.2. With the clocks halted both converters power down (0.15 / 0.7 mA)
    # and what is left -- isolators at DC (SLLSEP4K 5.12: 2.0 + 1.9 typ) + ISO7710 + op-amps
    # + pull-ups -- is ~8 mA typ, UNDER 11, and no minimum is published for any of it. 1k2 on
    # the module's output adds 7.5 mA at 9 V: >= 11 even at half the typical rest, 88 mA at
    # the running maximum. 82 mW at 9.9 V in a 250 mW 1206
    # ACCEPTED AT 80 % ON SUMMED MAXIMA (manual review M33, 2026-11-30). The rule's first-board
    # margin is sum <= rating / 1.5 (74 mA of 111); the audio side's 80 mA of summed datasheet
    # maxima plus R60's 7.5-8.8 mA is 88-89 mA = 80 %, and 44 % on typicals. Accepted: a 1 W
    # module rated for continuous full load. Measure the running draw on the first board
    # (open_items). U10 adds its TTL-level supply current to the +5V_A side, 0.9 mA typ / 4 mA
    # max (AD8402 Rev E p.4): its SPI inputs idle at 3.3 V on a 5 V part.
    _res("R60", "1k2 1206", "U30 minimum load: 7.5 mA at 9 V, the B0509S's 10 % with the "
         "converters' clocks halted", iso9_raw, agnd, "Resistor_SMD:R_1206_3216Metric")

    def iso_chip(tag, value, fp, side1, side2, desc):
        """side1 / side2: {pin: net}; the supplies and grounds added here."""
        u = Part(name="ISO", ref_prefix="U", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
                 value=value, description=desc, footprint=fp,
                 pins=[Pin(num=n, func=p) for n in sorted(set(side1) | set(side2))])
        for k, net in list(side1.items()) + list(side2.items()):
            net += u[k]
        return u

    # U32: the converters' clocks out, the ADC's data back
    iso_chip("U32", "ISO7741DBQR", QSOP16,
             {1: v3d, 2: gnd, 3: io["I2S_MCK"], 4: io["I2S_CK"], 5: io["I2S_WS"], 6: io["I2S_SDI"],
              7: v3d, 8: gnd},
             {9: agnd, 10: v3v3, 11: iso["I2S_SDI"], 12: iso["I2S_WS"], 13: iso["I2S_CK"],
              14: iso["I2S_MCK"], 15: agnd, 16: v3v3},
             "4-ch digital isolator 3F/1R, 100 Mbps: MCLK, BCK, LRCK out, the ADC's data back (TI)")
    # U33: the DAC's data and the pot's SPI
    iso_chip("U33", "ISO7740DBQR", QSOP16,
             {1: v3d, 2: gnd, 3: io["I2S_SDO"], 4: io["POT_CS"], 5: io["POT_SCK"], 6: io["POT_SDI"],
              8: gnd},
             {7: Net("U33_NC_7"), 9: agnd, 10: v3v3, 11: iso["POT_SDI"], 12: iso["POT_SCK"],
              13: iso["POT_CS"], 14: iso["I2S_SDO"], 15: agnd, 16: v3v3},
             "4-ch digital isolator 4F: the DAC's data, the gain pot's SPI (TI)")
    # U34: the jack mode bit, default LOW (balanced)
    iso_chip("U34", "ISO7710FDR", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
             {1: v3d, 2: io["JACK_MODE"], 3: v3d, 4: gnd},
             {5: agnd, 6: iso["JACK_MODE"], 7: Net("U34_NC_7"), 8: v3v3},
             "1-ch digital isolator, F = low on an open input: JACK_MODE (TI). DO NOT SUBSTITUTE: "
             "the F variant (ISO7710F: output LOW on an open or unpowered input; the plain "
             "ISO7710 defaults high)")
    for tag, a, b, why in (("C165", v3d, gnd, "U32 VCC1"), ("C166", v3v3, agnd, "U32 VCC2"),
                           ("C167", v3d, gnd, "U33 VCC1"), ("C168", v3v3, agnd, "U33 VCC2"),
                           ("C169", v3d, gnd, "U34 VCC1"), ("C170", v3v3, agnd, "U34 VCC2")):
        _cap(tag, "100nF", "isolator bypass, " + why, a, b, C0402)


def _audio_parts():
    """Every part of the audio section: grown from AUDIO_SEEDS over every net except GND,
    the barrier's other side and the relay coil -- so a part added to the chain later is
    in it without a list to keep."""
    from builtins import default_circuit         # skidl 2.x keeps it there
    stop = {"GND", "AGND", "PWR_GND", "V5_PRE", "V5_ISO", "+3V3D", "RELAY_COIL"} | set(XING)
    seen, todo = set(AUDIO_SEEDS), list(AUDIO_SEEDS)
    parts = {pt.ref: pt for pt in default_circuit.parts}
    while todo:
        for pin in parts[todo.pop()].pins:
            for net in pin.nets:
                if net.name in stop:
                    continue
                for q in net.pins:
                    r = q.part.ref
                    if r not in seen and r not in BARRIER:
                        seen.add(r)
                        todo.append(r)
    return seen


def _move_audio_grounds(gnd, agnd):
    """The chain was written on one ground (output_panel's R2); every GND pin of an audio
    part goes to AGND here, in one place, and nothing of the audio may be left on GND."""
    audio = _audio_parts()
    moved = 0
    for pin in list(gnd.pins):
        if pin.part.ref in audio:
            pin.disconnect()
            agnd += pin
            moved += 1
    left = sorted({q.part.ref for q in gnd.pins} & audio)
    assert not left, "audio parts still on GND: %s" % left
    # and the other way: NOTHING outside the audio section and the barrier touches AGND (R60
    # did, 2026-11-13 -- written against `agnd` when that was GND's alias, it tied PWR_GND
    # straight onto the isolated ground and no check saw it)
    stray = sorted({q.part.ref for q in agnd.pins} - audio - set(BARRIER) - {"U31"})
    assert not stray, "parts outside the audio section on AGND: %s" % stray
    return audio, moved


TS3USB221_FP = "Package_DFN_QFN:Texas_UQFN-10_1.5x2mm_P0.5mm"
# PCB_QUALITY M40 (manual review, 2026-11-30): a part chosen for a critical parameter says so
# where it is defined, with the parameter and "DO NOT SUBSTITUTE". The table of parts is the
# build review's (docs/brain_manual_review); brain.py carries its own parts' lines.
_TS3_DNS = ("DO NOT SUBSTITUTE: the TS3USB221 as ordered (C130085), not the TS3USB221A that "
            "U209 / U210 / U213 carry on the same land: two different parts")
# the service port's parts, read 2026-11-17 (quality: every IC's pin map cites its sheet)
SERVICE_PINOUTS = {
    'USBLC6-2SC6': (
        'ST USBLC6-2 Doc ID 11265 Rev 5 (Oct 2011) p.1 Figure 1 functional diagram (top view), '
        'SOT23-6L: 1 I/O1, 2 GND, 3 I/O2, 4 I/O2, 5 VBUS, 6 I/O1; KiCad SOT-23-6 as numbered -- '
        'U44: 1/6 SVC_DP, 3/4 SVC_DM, 2 GND, 5 V5_PRE (read 2026-11-26)'),
    'TUSB321RWBR': (
        'TI SLLSEO6C (TUSB321, rev. Aug 2018) p.3 s5 Pin Functions, RWB X2QFN-12: 1 CC1, 2 CC2, 3 '
        'CURRENT_MODE, 4 PORT (NC = DRP), 5 VBUS_DET, 6 VCONN_FAULT (OD), 7 OUT1, 8 OUT2, 9 ID '
        '(OD), 10 GND, 11 DIR, 12 VDD; Steel:Texas_RWB0012A pads 1-12 match the RWB0012A example '
        'board layout (4221631/B p.23) by number and position -- U35: 1/2 SVC_CC1/2, 3 GND, 4 '
        'open (DRP), 5 SVC_VBUS_DET, 9 SVC_ID, 10 GND, 12 V5_PRE (read 2026-11-18)'),
    'CH334P': (
        'WCH CH334/CH335 datasheet V2.91 p.2 Figure 1-1 (CH334P, QFN16 3x3): 1 XO, 2 XI, 3 DM4, 4 '
        'DP4, 5 DM3, 6 DP3, 7 DM2, 8 DP2, 9 DM1, 10 DP1, 11 DMU, 12 DPU, 13 RESET#/CDP, 14 PGANG, '
        '15 V5, 16 VDD33, EP GND; functions Table 1-3 pp.4-5; s5.1 p.21 package as KiCad '
        'WCH_QFN-16-1EP_3x3mm (EP = pad 17) -- U37: 11/12 HUBU_DM/DP (upstream), 9/10 '
        'FLASH_DM/DP, 7/8 HUB2_DM/DP, 15/16 +3V3_HUB (U45\'s switched 3.3 V, up only while CM5_3V3 '
        'is), 13/14 open (internal pull-ups) (read 2026-11-18; the rail renamed 2026-11-29)'),
    '74LVC1G17GV,125': (
        'Nexperia 74LVC1G17 product data sheet Rev. 16 (12 July 2024; LCSC C6076) p.3 s6.1 pinning '
        'drawing + Table 3 Pin description, GV = SOT753 (SC-74A): 1 n.c., 2 A, 3 GND, 4 Y, 5 VCC; '
        'p.11 Fig. 11 outline (5 leads, e 0.95, HE 2.5-3.0, D 2.7-3.1, E 1.3-1.7) on KiCad SOT-23-5 '
        'as numbered -- U39: 1 open (U39_NC), 2 FLASH_SNS, 4 FLASH_MODE, 5 +3V3D (read 2026-11-30)'),
    '74LVC1G17W5-7': (
        'Diodes 74LVC1G17 DS35124 Rev. 8-2 (April 2021; LCSC C151394) p.1 Pin Assignments drawing, '
        'SOT25 top view: 1 NC, 2 A, 3 GND, 4 Y, 5 Vcc (read as an image 2026-12-08); SOT25 on KiCad '
        'SOT-23-5 as numbered -- U39: 1 open (U39_NC), 2 FLASH_SNS, 4 FLASH_MODE, 5 +3V3D'),
    'SN74LVC1G17DBVR': (
        'TI SCES351Y p.3 s4 Pin Functions, DBV SOT-23-5: 1 NC, 2 A, 3 GND, 4 Y, 5 VCC; KiCad '
        'SOT-23-5 as numbered -- U39: 2 FLASH_SNS, 4 FLASH_MODE, 5 +3V3D (read 2026-11-18)'),
    'SN74LVC1G17DBVT': (
        'TI SCES351Y p.3 s4 Pin Functions, DBV SOT-23-5: 1 NC, 2 A, 3 GND, 4 Y, 5 VCC; KiCad '
        'SOT-23-5 as numbered -- U39: 2 FLASH_SNS, 4 FLASH_MODE, 5 +3V3D (read 2026-11-18; DBVT is the '
        "same part on the 250-piece reel; U39's named alternate since 2026-11-30, when the Nexperia "
        '74LVC1G17GV,125 became the part ordered)'),
    'SN74LVC06APWR': (
        'TI SCAS596N p.1 PW pin diagram (top view), TSSOP-14: 1 1A, 2 1Y, 3 2A, 4 2Y, 5 3A, 6 3Y, '
        '7 GND, 8 4Y, 9 4A, 10 5Y, 11 5A, 12 6Y, 13 6A, 14 VCC; KiCad TSSOP-14 as numbered -- '
        'U40: every A on FLASH_MODE; Y to BRAIN_EN, LOW_PWR, CM5_PWRBTN, OPT_VBUS_EN, EN_PED, '
        'EN_LEV (read 2026-11-18)'),
    'SN74LVC2G06DBVR': (
        'TI SCES307J p.3 s5 Pin Functions, DBV SOT-23-6: 1 1A, 2 GND, 3 2A, 4 2Y (OD), 5 VCC, 6 '
        '1Y (OD); KiCad SOT-23-6 as numbered -- U41: 1/3 FLASH_MODE, 4 ISO_ON, 6 RELAY, 5 +3V3D '
        '(read 2026-11-18)'),
    'TPS22918DBVR': (
        'TI SLVSD76C p.3 s5 Pin Functions, DBV SOT-23-6: 1 VIN, 2 GND, 3 ON (do not float), 4 CT, '
        '5 QOD, 6 VOUT; KiCad SOT-23-6 as numbered -- U42: 1 V5_PRE, 3 ISO_ON (R47 10k up), 4/5 '
        'open, 6 V5_ISO (read 2026-11-18)'),
    'X322512MOB4SI': (
        'YXC YSX321SL family sheet p.1 (no revision printed; LCSC C9002 / C70565, one sheet) Top View Crystal '
        'Connection: 1 / 3 the crystal, 2 / 4 GND; KiCad Crystal_SMD_3225-4Pin pads at the same '
        'corners -- Y2: 1 HUB_XI, 3 HUB_XO, 2/4 GND (read 2026-11-18)'),
}


def _service_port(gnd, pgnd, v3d, v5_pre, vstby, vin, io, gad_dp, gad_dm, flash_mode, iso_on):
    """THE BOTTOM SERVICE PORT AND FLASH MODE (lead, 2026-11-17, adopted from the user's
    proposal; cadkit PCB_QUALITY M43, ideal pass).

    J7 is an inside USB-C receptacle; a panel-mount USB-C extension (M3 ears into heat-sets
    in the chassis bottom, near the +X -Y body adapter) plugs its male end in. Two jobs:
      * NORMAL: a later expansion board (headphone jack + two XLR inputs) on the +X -Y body
        adapter. We are the SOURCE: U35 (TUSB321, DRP) sees its Rd and pulls ID low; ID
        enables U36 (eFuse, 1.03 A min current-limited 5 V) and the data rides the CH334P hub (_hub) on
        the CM5's lever-flash lane.
      * FLASH: a PC. Its Rp and VBUS make us the SINK, ID stays released, and FLASH_MODE =
        (service VBUS present) AND (ID released), debounced ~60 ms. FLASH_MODE then
          - hands the service pair to the CM5's OTG pins (U38), U17 lets go (OE#),
          - turns the CM5's supply on (brain D221 into U205's EN), power-cycles it once
            (Q216), and holds nRPIBOOT low (Q217): the ROM's usbboot, whatever the eMMC holds,
          - clamps every MCU line that could close the path or overload the PC (U40 / U41,
            FLASH_CLAMPED), and switches the audio's isolated supply off (U42).
        A PC alone powers it: service VBUS -> U43 / Q8 (an ideal diode, nothing leaks back
        to make a false VBUS) -> VIN_BUS -> D24 -> VSTBY, so the logic, the hub and the CM5's
        buck-boost (4-20 V in) all run from the PC. With a charger in a panel port too, the
        charger carries it (the higher VIN_BUS wins the OR).
    STATED CASE (M43): flashing = a PC on the bottom service port, with any expansion board
    unplugged first. The CM5's flasher image then programs the H743 over SWD (CM5 GPIO8/9,
    brain R315/R316) with its NRST held (GPIO25): no firmware on any part closes the path.

    Pinouts READ, 2026-11-17:
      TUSB321RWBR (LCSC C139392), TI ZHCSDT2A Pin Functions: 1 CC1, 2 CC2, 3 CURRENT_MODE,
        4 PORT (NC = DRP), 5 VBUS_DET (900 k from VBUS), 6 VCONN_FAULT, 7 OUT1, 8 OUT2, 9 ID
        (open drain, low = attached as SOURCE), 10 GND, 11 DIR, 12 VDD (4.5-5.5 V). Unpowered
        it presents Rd (9.3, Initialization: "configured internally in UFP mode with Rds") --
        the PC turns its VBUS on into a dead board. NOT the TUSB320: its DRP needs an I2C
        write after power-up to present Rp (SLLSEN9F 7.4.3), firmware on the path.
      TPS259470ARPWR (LCSC C3662799), TI SLVSFC9: 1 EN/UVLO, 2 OVLO (active-low enable), 3 AUXOFF,
        4 FLT, 5 IN, 6 OUT, 7 DVDT, 8 GND, 9 ILM, 10 ITIMER; OUT to min(28, VIN + 21) V, reverse
        blocking BFET (replaced the TPS2552 on 2026-11-26: OUT 7 V abs max under D25's 10.3 V).
      LM74700QDBVRQ1: PD_PINOUTS (as the panel ports'). EN: 2.6 V max VIH, 0.5 V min VIL.
      TS3USB221: as U17 -- D+ (8) pairs with 1 / 3, D- (7) with 2 / 4; 6 OE#, 9 S, 10 VCC.
      74LVC1G17GV (SN74LVC1G17DBV the same): 1 NC, 2 A, 3 GND, 4 Y, 5 VCC. SN74LVC06APW: nA = 1/3/5/9/11/13, nY =
        2/4/6/8/10/12, 7 GND, 14 VCC. SN74LVC2G06DBV: 1 1A, 2 GND, 3 2A, 4 2Y, 5 VCC, 6 1Y.
    """
    svbus, sdp, sdm = Net("SVC_VBUS"), Net("SVC_DP"), Net("SVC_DM")
    svbus.drive = Pin.drives.POWER
    cc1, cc2, sid = Net("SVC_CC1"), Net("SVC_CC2"), Net("SVC_ID")
    j = _usbc("J7", "service port (inside): the panel-mount extension's male end; a PC for "
              "flashing or the expansion board -- 5 V, data (LCSC C165948)")
    pgnd += j["A1"], j["A12"], j["B1"], j["B12"], j["SH"]
    svbus += j["A4"], j["B4"], j["A9"], j["B9"]
    cc1 += j["A5"]
    cc2 += j["B5"]
    sdp += j["A6"], j["B6"]
    sdm += j["A7"], j["B7"]
    # SBU1 / SBU2 (A8 / B8) unconnected, as J1 / J2's
    d = _d("D25", "SMF6.0A", "service VBUS clamp, 200 W, 6 V stand-off over USB's 5.5 V (LCSC C178260). "
           "DO NOT SUBSTITUTE: the 6 V stand-off and its clamp, chosen for SVC_VBUS",
           "Diode_SMD:D_SOD-123F")
    svbus += d[1]
    pgnd += d[2]
    # ⚠ ONE FLOW-THROUGH ARRAY, NOT TWO CLAMPS BESIDE THE PAIR (lead, 2026-11-18): D26 / D27
    # (LESD5L5.0CT1G, SOD-523 each) were seated 3 mm off J7's pin row, the global plan's worst
    # square on every placement mV25-mV45 (J7/D26/D27, overflow 1.0): D26's GND pad across
    # the D+/D- exits, D27 on the far side from U38. USBLC6-2SC6 (ST, LCSC C7519, as optical's
    # U10) has each line on BOTH sides -- 1 IO1, 2 GND, 3 IO2, 4 IO2, 5 VBUS, 6 IO1 -- so the
    # pair runs straight across its pads at the connector.
    # ⚠ VBUS (5) GOES TO V5_PRE, NOT SVC_VBUS (lead, 2026-11-26): pin 5 is the array's own 6 V
    # breakdown diode to GND (ST DocID11265 p2), so on SVC_VBUS it conducted beside D25 at its
    # 10.3 V clamp and took an unrated share of a surge. ST's application ties VBUS to the
    # protected circuit's supply (p4-5); V5_PRE is the board's 5 V, up whenever the pair is live.
    # TPD2E2U06 (DRL) was the other candidate: both IOs on one side, no pass-through.
    u44 = _fix("U44", "USBLC6-2SC6", "service D+/D- ESD array, flow-through, at J7 (LCSC C7519)",
               "Package_TO_SOT_SMD:SOT-23-6", range(1, 7))
    sdp += u44[1], u44[6]
    gnd += u44[2]
    sdm += u44[3], u44[4]
    v5_pre += u44[5]
    # the clamp's own rail: a rail-to-rail array dumps an ESD strike into VBUS, so ST asks the
    # track from VCC to the VBUS pin "as short as possible" (DocID11265 Rev 5 p5 s2.3). V5_PRE's
    # nearest cap was C50, 12.9 mm off (quality A2, p11 2026-11-26): this one sits at pin 5.
    _cap("C68", "100nF", "U44 VBUS bypass: the ESD clamp's return to V5_PRE at the pin", v5_pre, gnd)

    # U35: the CC logic, DRP, default current (CURRENT_MODE low)
    u35 = _fix("U35", "TUSB321RWBR", "service port CC logic: DRP, GPIO only, no firmware "
               "(LCSC C139392)", "Steel:Texas_RWB0012A_X2QFN-12_1.6x1.6mm_P0.4mm", range(1, 13))
    vdet = Net("SVC_VBUS_DET")
    cc1 += u35[1]
    cc2 += u35[2]
    pgnd += u35[3], u35[10]                    # CURRENT_MODE low: default USB current
    Net("U35_NC_PORT").connect(u35[4])         # PORT floating: DRP
    vdet += u35[5]
    for k, nm in ((6, "VCONN_FAULT"), (7, "OUT1"), (8, "OUT2"), (11, "DIR")):
        Net("U35_NC_" + nm).connect(u35[k])
    sid += u35[9]
    v5_pre += u35[12]
    # RVBUS 891 / 900 / 909 k (TUSB321, LCSC C139392 p.4 recommended conditions). No E96 1 % value
    # stays inside: 887k is under it and 909k 1 % reaches 918k (manual review M7, 2026-11-29). 900k
    # 0.1 % thin film, 1206 (200 V, for VBUS up to 28 V): 899.1-900.9 k
    _res("R41", "900k 0.1%", "VBUS_DET: RVBUS 891-909 k (TUSB321 p.4). DO NOT SUBSTITUTE: 900k "
         "0.1 % -- no 1 % E96 value stays inside the 891-909 k window", svbus, vdet,
         "Resistor_SMD:R_1206_3216Metric")
    _res("R42", "10k", "ID pull-up to U35's own VDD (non-failsafe pin, ZHCSDT2A)", sid, v5_pre)
    _cap("C48", "100nF", "U35 VDD bypass", v5_pre, pgnd)

    # U36: 5 V OUT to the expansion board, only while ID is low (we are the source)
    # ⚠ AN eFUSE, NOT THE TPS2552 (user, 2026-11-26; lead's option b): SVC_VBUS's transient is D25's
    # 10.3 V clamp (a hot-plug ring or a hit on the port), over the TPS2552's 7 V OUT abs max. The
    # TPS259470A (U221's part, no new BOM line) rates OUT to min(28, VIN + 21) V and blocks reverse
    # current with its BFET (SLVSFC9 p6, p9, p21), so a PC's 5 V or the clamp on OUT is inside rating
    # while it is off. +$0.72 per instrument at 10; the user's terms: drop back to the TPS2552 if it
    # ever blocks routing or ordering.
    #   EN/UVLO (1) is the enable, through Q20 (2N7002, gate on SVC_ID): ID released (high, R42 to
    #     V5_PRE) turns Q20 on and holds EN low -- off; the TUSB321 pulling ID low turns Q20 off and
    #     R64 / R65 (100 k / 56 k off V5_PRE, k 0.359) lift EN to 1.70-1.97 V at V5_PRE 4.75-5.5 V:
    #     over VUVLO(R) 1.223 V max (SLVSFC9 p8), under the 5 V recommended (p7).
    #     ⚠ NOT OVLO AS THE ENABLE (lead check, 2026-11-26): OVLO on ID through a divider held only
    #     17 mV over VOV(R) max at V5_PRE 4.75 V, and on the power-up ramp EN crossed UVLO at ~2.45 V
    #     while OVLO stayed under VOV(R) until ~4.5 V -- the eFuse sourced 2.5-4.5 V into the port for
    #     the length of the ramp. Here EN's divider cannot cross 1.183 V before V5_PRE reaches 3.3 V,
    #     and Q20's gate (ID = V5_PRE) passes its 2.5 V Vgs(th) max (CJ 2N7002 p.1) first.
    #     Below the TUSB321's own supply (VDD 4.5 V min, ZHCSDT2A p4) ID still reads RELEASED: it
    #     is an open-drain output asserted low only "when the CC pins detect device attachment" as
    #     a source (p3 pin table), and after POR the part comes up as Unattached.SNK (p11 s8.4.1,
    #     p14 power-up steps 2-3), so its pull-down is off and R42 (10 k to V5_PRE) holds Q20's gate
    #     at V5_PRE through the ramp. An unpowered open-drain NMOS has no gate drive to sink with.
    #     If ID did read low early, that needs an attached sink -- the case where sourcing is wanted --
    #     and EN still waits for V5_PRE ~3.3 V. No added part: R42 is Q20's gate pull-up.
    #   OVLO (2): to GND -- no overvoltage lockout on a regulated 5 V input (must not float, p4).
    #   ILM (9): 2k74 1% -> ILIM 1.03 / 1.22 / 1.39 A (p8: 3.32 k gives 0.850 / 1.007 / 1.150 A;
    #     scaled by 3.32 / 2.74), over the TPS2552's 1.03 A min it replaces.
    #   AUXOFF (3) / FLT (4): open-drain outputs, unused; DVDT (7) open: fastest rise into C51's
    #     4.7 uF; ITIMER (10) open: default blanking (as U221).
    u36 = _fix("U36", "TPS259470ARPWR", "service port 5 V source eFuse: 1.03 A min limit, OVLO as "
               "active-low enable on ID, OUT rated to 26 V (LCSC C3662799). DO NOT SUBSTITUTE: the "
               "TPS259470A as ordered (adjustable OVLO, auto-retry; OUT rated 26 V)",
               "Steel:Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm", range(1, 11))
    ilim = Net("SVC_ILIM")
    sen = Net("SVC_EN")
    sen += u36[1]
    pgnd += u36[2]                             # OVLO to GND: no OV lockout (above)
    Net("U36_NC_AUXOFF").connect(u36[3])
    Net("U36_NC_FLT").connect(u36[4])
    v5_pre += u36[5]
    svbus += u36[6]
    Net("U36_NC_DVDT").connect(u36[7])
    pgnd += u36[8]
    ilim += u36[9]
    Net("U36_NC_ITIMER").connect(u36[10])
    _res("R43", "2k74 1%", "U36 ILM: ILIM 1.03 / 1.22 / 1.39 A (SLVSFC9 p8, scaled from 3.32 k). "
         "DO NOT SUBSTITUTE: 2k74 1 % sets U36's current limit (the audited SVC_VBUS amps)",
         ilim, pgnd)
    _res("R64", "100k", "U36 EN/UVLO divider top off V5_PRE: 1.70-1.97 V with Q20 off", v5_pre, sen)
    _res("R65", "56k", "U36 EN/UVLO divider bottom: on above V5_PRE ~3.3-3.4 V", sen, pgnd)
    q20 = _fix("Q20", "2N7002", "U36 enable: ID high (released) holds EN low (LCSC C8545)", SOT23, (1, 2, 3))
    sid += q20[1]                              # CJ 2N7002 p.1: 1 G, 2 S, 3 D
    pgnd += q20[2]
    sen += q20[3]
    _cap("C50", "100nF", "U36 IN bypass", v5_pre, pgnd)
    _cap("C51", "4.7uF/25V", "service VBUS bulk -- small, so the bleeder empties it at detach; "
         "25 V for D25's 10.3 V clamp", svbus, pgnd, C0805)
    _res("R44", "4k7", "service VBUS bleeder: 4.7 uF to under 1 V in ~40 ms after the "
         "expansion board leaves, so FLASH_MODE never sees our own 5 V", svbus, pgnd)

    # U43 + Q8: the PC's VBUS IN, as an ideal diode -- a Schottky here would leak back from a
    # 20 V VIN_BUS (mA hot) onto an idle port and fake a PC. EN on ID: off while WE source
    # (U36's 5 V must not feed VIN_BUS); the body diode starts it cold (V5_PRE, ID's pull-up,
    # comes up from the PC's own power through it).
    u43 = _fix("U43", "LM74700QDBVRQ1", "service port ideal-diode controller: the PC's 5 V "
               "into VIN_BUS (LCSC C2941042)", "Package_TO_SOT_SMD:SOT-23-6", range(1, 7))
    vcap, sgate = Net("SVC_VCAP"), Net("SVC_ORGATE")
    vcap += u43[1]
    pgnd += u43[2]
    sid += u43[3]
    vin += u43[4]
    sgate += u43[5]
    svbus += u43[6]
    _cap("C67", "100nF/25V", "U43 charge-pump cap, VCAP to ANODE", vcap, svbus)
    if POWER_SIZING:
        # U43's ANODE is its declared supply pin (bias): its own HF cap there (quality A2, 2026-11-21:
        # C51 serves J7 / U44 at the port, 25 mm away -- moving it to U43 left the port bare)
        _cap("C98", "100nF/25V", "U43 ANODE (bias supply) HF cap, at the pin", svbus, pgnd)
    q8 = _nfet("Q8", "service port OR-ing FET: source to the port, drain to VIN_BUS")
    svbus += q8["S1"], q8["S2"], q8["S3"]
    vin += q8["D"]
    sgate += q8["G"]
    d = _d("D24", "SS34", "VIN_BUS -> VSTBY: the logic runs from a PC on the service port "
           "(LCSC C8678)", "Diode_SMD:D_SMA")
    vstby += d[1]                              # pad 1 = K
    vin += d[2]

    # FLASH_MODE: VBUS present (R45 / R46: 3.0 V at 5 V) AND ID released (D28), ~60 ms RC,
    # squared by U39's Schmitt input. ID low (we source) or V5_PRE down holds it at ~0.3 V.
    sns = Net("FLASH_SNS")
    _res("R45", "100k", "FLASH_MODE sense, top", svbus, sns)
    _res("R46", "150k", "FLASH_MODE sense, bottom", sns, gnd)
    _cap("C49", "1uF", "FLASH_MODE debounce: 60 k x 1 uF; our own 5 V's decay peaks under "
         "0.7 V on it at a detach (R44)", sns, gnd)
    d = _d("D28", "BAT54WS", "FLASH_SNS -> ID: a source attach (ID low) holds flash mode off "
           "(LCSC C124205)", "Diode_SMD:D_SOD-323")
    sid += d[1]                                # pad 1 = K
    sns += d[2]
    # Diodes 74LVC1G17W5-7 C151394 since 2026-12-08 (the Nexperia part was down to 4 at the fab, the TI
    # ones to 1 and 0; 10,538 of this one). DS35124 Rev. 8-2 p.4-5 at VCC 3.0 V, -40..125 C: VT+ 1.50-2.00 V,
    # VT- 0.80-1.30 V, hysteresis 0.35-1.00 V -- the 3.0 V high clears VT+ max (about 2.30 V at 3.6 V,
    # interpolated to the 4.5 V row's 2.74 V); the 0.3 V low sits under VT- min 0.80 V and the 0.7 V detach
    # bump under VT+ min 1.50 V. Input 0-5.5 V at any VCC, IOFF +-10 uA at VCC = 0 (p.3, p.4; abs max
    # -0.5..6.5 V, p.2). II +-5 uA is the 125 C limit: 0.30 V across the 60 k divider at the very worst,
    # which still leaves high 2.7 V over 2.30 V, low 0.6 V under 0.80 V and the bump 1.0 V under 1.50 V.
    # SOT25 on the SOT-23-5 land, same pin numbers (p.1). BEFORE THAT:
    # Nexperia 74LVC1G17GV,125 since 2026-11-30 (the TI part was down to 16 at the fab; 2,302 of
    # this one). Rev. 16 p.6 Table 8 at VCC 3.0 V, -40..125 C: VT+ 1.26-1.71 V, VT- 0.88-1.27 V,
    # VH 0.25-0.64 V -- the 3.0 V high clears VT+ max (about 1.97 V at 3.6 V, interpolated to the
    # 4.5 V row's 2.36 V), the 0.3 V low and the 0.7 V detach bump sit under VT- min 0.88 V and
    # VT+ min 1.26 V. Input 0-5.5 V at any VCC, IOFF +-2 uA at VCC = 0 (p.5 Tables 6 / 7; abs
    # max -0.5..6.5 V, p.4 Table 5): a PC's VBUS may arrive before +3V3D. II +-1 uA = 0.06 V
    # across the 60 k divider. SOT753 (SC-74A) on the SOT-23-5 land, same pin numbers (p.3, p.11).
    u39 = _fix("U39", "74LVC1G17W5-7", "FLASH_MODE buffer, Schmitt, push-pull 3.3 V; 5.5 V-"
               "tolerant input (LCSC C151394, Diodes, SOT25 on the SOT-23-5 land; alternate Nexperia "
               "74LVC1G17GV,125 C6076, same pinout and land)", "Package_TO_SOT_SMD:SOT-23-5", range(1, 6))
    Net("U39_NC").connect(u39[1])
    sns += u39[2]
    gnd += u39[3]
    flash_mode += u39[4]
    v3d += u39[5]
    _cap("C56", "100nF", "U39 VCC bypass", v3d, gnd)

    # the clamps: open-drain, input FLASH_MODE, output the line (FLASH_CLAMPED, 2k2 behind)
    u40 = _fix("U40", "SN74LVC06APWR", "flash-mode line clamps, hex open drain (LCSC C7807)",
               "Package_SO:TSSOP-14_4.4x5mm_P0.65mm", range(1, 15))
    lines = ("BRAIN_EN", "LOW_PWR", "CM5_PWRBTN", "OPT_VBUS_EN", "EN_PED", "EN_LEV")
    for (a, y), k in zip(((1, 2), (3, 4), (5, 6), (9, 8), (11, 10), (13, 12)), lines):
        flash_mode += u40[a]
        io[k] += u40[y]
    gnd += u40[7]
    v3d += u40[14]
    _cap("C57", "100nF", "U40 VCC bypass", v3d, gnd)
    u41 = _fix("U41", "SN74LVC2G06DBVR", "flash-mode clamps: RELAY, and U42's ON (LCSC C402162)",
               "Package_TO_SOT_SMD:SOT-23-6", range(1, 7))
    flash_mode += u41[1], u41[3]
    gnd += u41[2]
    iso_on += u41[4]
    v3d += u41[5]
    io["RELAY"] += u41[6]
    _cap("C61", "100nF", "U41 VCC bypass", v3d, gnd)

    # U38: the service pair -> the hub (S low) or the CM5's OTG pins (flash)
    hub2_p, hub2_m = Net("HUB2_DP"), Net("HUB2_DM")
    u38 = _fix("U38", "TS3USB221RSER", "service port data: the hub normally, the CM5's OTG "
               "(rpiboot) in flash mode (LCSC C130085). " + _TS3_DNS, TS3USB221_FP, range(1, 11))
    hub2_p += u38[1]
    hub2_m += u38[2]
    gad_dp += u38[3]
    gad_dm += u38[4]
    gnd += u38[5], u38[6]                      # OE# low: always on
    sdm += u38[7]
    sdp += u38[8]
    flash_mode += u38[9]
    v3d += u38[10]
    _cap("C55", "100nF", "U38 VCC bypass", v3d, gnd)
    return {"hub2": (hub2_p, hub2_m), "svbus": svbus}


def _hub(gnd, v3d, up, lane, svc, link2):
    """U37, CH334P: a fixed-function USB 2.0 hub, no firmware and no EEPROM (WCH CH334/CH335
    datasheet V2.91, Table 1-1: CH334P MTT, custom config optional, crystal-free optional).
    On the CM5's USB3-1 pair (the lever-flash lane): DS1 -> the arms' flash switches
    (U209 / U210, unchanged), DS2 -> the service port (U38), DS3 -> the H743's SECOND USB device
    (PB15 / PB14, full speed; owner 2026-12-07 -- see _match_groups). A lever's CH32 enumerates
    through it as before -- full speed behind an MTT hub; nothing in the path runs code.
    Pins (Figure 1-1, CH334P QFN16 3x3): 1 XO, 2 XI, 3 DM4, 4 DP4, 5 DM3, 6 DP3, 7 DM2,
    8 DP2, 9 DM1, 10 DP1, 11 DMU, 12 DPU, 13 RESET#/CDP (internal pull-up: float), 14 PGANG
    (internal pull-up: float), 15 V5, 16 VDD33, pad 0 GND (KiCad pad 17). Powered from
    +3V3D on both V5 and VDD33 (6.1 note 3: external 3.3 V, internal LDO bypassed). A
    12 MHz crystal, NOT crystal-free: that option is "not enabled by default on some
    packages" (6.2); XI / XO carry ~16 pF internally, no load caps (3.x)."""
    u37 = _fix("U37", "CH334P", "USB 2.0 4-port hub, MTT, fixed function (LCSC C5373042)",
               "Package_DFN_QFN:WCH_QFN-16-1EP_3x3mm_P0.5mm_EP1.8x1.8mm", range(1, 18))
    xo, xi = Net("HUB_XO"), Net("HUB_XI")
    xo += u37[1]
    xi += u37[2]
    for k in (3, 4, 13, 14):
        Net("U37_NC_%d" % k).connect(u37[k])
    for (dp, dm), (pp, pm) in ((link2, (6, 5)), (svc, (8, 7)), (lane, (10, 9)), (up, (12, 11))):
        dp += u37[pp]
        dm += u37[pm]
    # ⚠ THE HUB IS POWERED ONLY WHILE THE CM5 IS (brain manual review M18, 2026-11-29). Its upstream
    # port carries a built-in 1.5 k pull-up on DPU (CH334P p.1) and the part has no VBUS sense: on
    # +3V3D it held the off CM5's USB3-1 D+ (J202.63) at 3.3 V for every hour of minimal mode,
    # against "no external voltage applied to any pin" (CM5 datasheet 4.2.1 p.23). The hub is
    # useless without the CM5 (it is the upstream; flash mode powers the CM5 too), so U45 switches
    # +3V3D to it on CM5_3V3 itself (ON: VIH 1 V, 0.1 uA -- TPS22918 p.4/5). Not CM5_3V3 as the
    # supply: the UI board's 375 mA on U212 + the hub's ~85 mA would crowd the module's 600 mA.
    # The downstream side then meets an unpowered hub only through U38 / U209 / U213 (Ioff, and a
    # host's 15 k pull-downs or the CAN position), which drive nothing into it.
    v_hub = Net("+3V3_HUB")
    u45 = _fix("U45", "TPS22918DBVR", "U37's 3.3 V switch: on only while CM5_3V3 is (LCSC C131941)",
               "Package_TO_SOT_SMD:SOT-23-6", range(1, 7))
    v3d += u45[1]
    gnd += u45[2]
    Net.fetch("CM5_3V3").connect(u45[3])
    Net("U45_NC_CT").connect(u45[4])
    v_hub += u45[5], u45[6]                 # QOD tied to VOUT: the internal RPD drops the rail fast
    _cap("C332", "1uF/10V", "U45 VIN bypass (TPS22918 CIN 1 uF)", v3d, gnd, C0402)
    v_hub += u37[15], u37[16]
    gnd += u37[17]
    # ⚠ CL 12 pF, NOT 20 (brain manual review M24, 2026-11-29). The CH334P has ~16 pF on XI and on
    # XO (C5373042: "XI和XO引脚已内置约16pF振荡电容"); in series the crystal sees 16 x 16 / 32 = 8 pF
    # plus 3-5 pF of pin and trace stray: CL ~11-13 pF. C9002 (X322512MSB4SI) is the 20 pF part
    # (JLCPCB catalogue record), ~+40-80 ppm off with C0 <= 3 pF (YSX321SL p.1) -- inside USB
    # high speed's 500 ppm, but not the crystal the hub's capacitors are for. C70565 is the 12 pF
    # part of the same YSX321SL family: same land, same pinout.
    y2 = _fix("Y2", "X322512MOB4SI", "12 MHz, the hub's clock, CL 12 pF: the CH334's ~16 pF a "
              "pin in series + stray (LCSC C70565). DO NOT SUBSTITUTE: the 12 pF-load part; the "
              "same maker's X322512MSB4SI (C9002) is 20 pF and looks identical",
              "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", range(1, 5))
    xi += y2[1]
    xo += y2[3]
    gnd += y2[2], y2[4]
    _cap("C52", "100nF", "U37 V5 bypass", v_hub, gnd)
    _cap("C53", "1uF", "U37 VDD33 bypass (datasheet: 1 uF or 0.1 + 10)", v_hub, gnd)


def brain_board():
    # ⚠ ONE SIGNAL GROUND, PWR_GND SEPARATE, R60 THE STAR -- output_panel's rule, kept. The
    # power path (both USB-C inlets, the ideal diodes, VIN_BUS and J10) is PWR_GND: the
    # brain board's motor current returns through it to the chargers and never crosses GND. The buck U5 stands on GND as on R2, so its input current (<= ~1.3 A
    # on a 5 V contract) is what R60 carries -- an 0603 then, 1206 here.
    gnd = Net("GND")
    # ⚠ THE AUDIO IS ISOLATED (user, 2026-11-13: "I like all three as a bulletproof
    # solution" -- the hum fix). AGND is the audio section's own ground: the pickup (J8),
    # the jack (J5), both converters, the buffers, the pot, the mode switch and +5V / +3V3
    # (which feed nothing else). It has NO copper path to GND: power crosses in U30 (an
    # isolated DC-DC), the converters' and the pot's logic in U32-U34 (digital isolators),
    # and the relay's coil-to-contact gap is the barrier at K1. A two-prong charger's Y-cap
    # leakage, or a computer on the USB data, then has no path to the jack's sleeve -- the
    # hum it makes through an earthed amp is designed out, not filtered.
    agnd = Net("AGND")
    # the AUDIO rails, isolated (U30 / U31 / U6) and named so: +5V / +3V3 are the brain's
    v5, v3v3 = Net("+5V_A"), Net("+3V3_A")     # +3V3_A: U6, the converters' rail, as on R2
    v3d = Net("+3V3D")                         # U21: the MCU, the PHY, the logic
    # ONE GROUND ON THE MERGED BOARD (2026-11-13): PWR_GND was kept apart, joined at R60, so the
    # chargers' and the brain's return current never crossed the AUDIO's reference. The audio is
    # galvanically isolated now (AGND), so that reason is gone -- and on one board a split between
    # the CM5 / CH32 / boost and the H743 would cost more than it saves. Placement keeps the big
    # currents apart instead: chargers and the boost along the bottom and the far end, the boost's
    # hot loop on its own local pours.
    pgnd = gnd if MERGED else Net("PWR_GND")
    vstby, vin = Net("VSTBY"), Net("VIN_BUS")
    for n in (gnd, agnd, v5, v3v3, v3d, pgnd, vstby, vin):
        n.drive = Pin.drives.POWER
    io = {k: Net(k) for k in MCU_IO}           # every MCU signal net, by name
    relay = io["RELAY"]                        # the relay COIL stays on GND (see K1)
    # the audio parts below connect to the ISOLATED side of each crossing; U32-U34 join
    # them to the MCU's io nets
    iso = {k: Net(k + "_ISO") for k in XING}
    jack_mode = iso["JACK_MODE"]
    pot_cs, pot_sck, pot_sdi = iso["POT_CS"], iso["POT_SCK"], iso["POT_SDI"]
    i2s_ck, i2s_ws = iso["I2S_CK"], iso["I2S_WS"]
    i2s_sdo, i2s_sdi, mclk = iso["I2S_SDO"], iso["I2S_SDI"], iso["I2S_MCK"]
    osc_in, osc_out, nrst, boot0 = Net("OSC_IN"), Net("OSC_OUT"), Net("NRST"), Net("MCU_BOOT0")

    # ── J1/J2: THE PANEL USB-C PORTS -- each one power IN and data, either one alone runs it ──
    # Per port (owner 2026-11-30: a PD controller JLCPCB keeps on its shelf; the AP33772S it
    # replaces had 21 pieces there). ST STUSB4500 figure 9 (DS12499 p.25) since 2026-12-04, a
    # P-channel switch on its open-drain VBUS_EN_SNK, then the ideal diode as before:
    #   J VBUS --choke-- VBUS node --Q(P-FET switch, EN_SNK via 5k1)-- VOUT node
    #          --Q(ideal diode, LM74700)-- VIN_BUS --> U16's shunt
    # and, off the VBUS node, a Schottky to VSTBY for the logic (see the module note).
    # NO PER-PORT CURRENT OR TEMPERATURE: the shunt, its Kelvin ties and the NTC went with the
    # AP33772S. U16 measures the two ports' sum on VIN_BUS; the owner (2026-11-30): tracking
    # the draw is "helpful but not strictly necessary".
    # The pair's D+/D- go to U17: the STUSB4500 has no data pins.
    # Each port chip has a bus to itself, both at 0x28 (ADDR0 / ADDR1 grounded).
    usb_pair = {}
    for side, j_ref, u_ref, qs, qd, ui, rs, rt, refs_r, refs_c, d_tvs, d_stb, d_esd, clamp_refs, fl_p, fl_d in (
            ("A", "J1", "U13", "Q4", "Q6", "U18", "R70", "RT1",
             ("R71", "R72", "R73", "R74"), ("C80", "C81", "C82", "C83", "C84", "C85"),
             "D11", "D14", None, ("D20", "D21"), "FL1", "FL3"),
            ("B", "J2", "U14", "Q5", "Q7", "U19", "R75", "RT2",
             ("R76", "R77", "R78", "R79"), ("C86", "C87", "C88", "C89", "C90", "C91"),
             "D15", "D16", ("D12", "D13"), ("D22", "D23"), "FL2", "FL4")):
        # ⚠ A 48 V (EPR-class) RECEPTACLE, not the HRO TYPE-C-31-M-12 (lead ruling 2026-11-13):
        # HRO's drawing rates that one 20 V, under the PD contract's 21 V; YUWENFA's
        # PTCFW-H22A-005 is rated 48 V / 5 A on its own drawing (p.1/3) on the same land
        # (p.2/3: 8.64 slots, 4.18 / 5.79, two 0.65 pegs), at the same price
        j = _usbc(j_ref, "panel USB-C %s: USB PD power in (5-20 V) + USB 2.0 data to the "
                  "CM5's gadget port; 48 V receptacle (LCSC C54829820). DO NOT SUBSTITUTE: the "
                  "48 V / 5 A-rated receptacle on the HRO land, not the 20 V TYPE-C-31-M-12 that J7 "
                  "uses" % side, "PTCFW-H22A-005")
        vbus, vout = Net("P%s_VBUS" % side), Net("P%s_VOUT" % side)
        dp, dm = Net("USB%s_DP" % side), Net("USB%s_DM" % side)
        # COMMON-MODE CHOKES AT THE PORT (user, 2026-11-13, the hum fix part 2): a charger's
        # switching hash rides VBUS, GND and the shield together. The power pair (VBUS, GND)
        # goes through one choke and the data pair through another, so the cable's
        # common-mode current meets the choke on EVERY conductor that reaches the board --
        # a choke on the power alone would let it return round the data lines' ground.
        # The shield lands on the CONNECTOR side, with the TVS.
        vbus_j, gnd_j = Net("P%s_VBUS_J" % side), Net("P%s_GND_J" % side)
        dp_j, dm_j = Net("USB%s_DP_J" % side), Net("USB%s_DM_J" % side)
        gnd_j += j["A1"], j["A12"], j["B1"], j["B12"], j["SH"]
        vbus_j += j["A4"], j["B4"], j["A9"], j["B9"]
        dp_j += j["A6"], j["B6"]
        dm_j += j["A7"], j["B7"]
        for tag, value, fp, (a1, a2), (b1, b2), why in (
                # ACM90V-701 (owner 2026-12-09: swap if the board stays high quality): TDK, 8 A to
                # 85 C against the 5 A port (the Wurth stood AT its 5 A rating), 80 V, 10 mOhm max
                # (the Wurth 5.5: 0.11 W more a winding at 5 A), 500 ohm min at 100 MHz as before,
                # AEC-Q200; the same terminal numbering and windings, a smaller and lower body
                (fl_p, "ACM90V-701-2PL-TL00", "Steel:L_CommonModeChoke_TDK_ACM90V",
                 (vbus_j, vbus), (gnd_j, pgnd), "power pair: TDK ACM90V-701, 8 A / 80 V"),
                (fl_d, "ACM2012-900-2P-T002", "Inductor_SMD:L_CommonModeChoke_Coilank_ACM2012",
                 (dp_j, dp), (dm_j, dm), "USB 2.0 data pair: 90 ohm common mode, passes HS")):
            fl = Part(name="CMC", ref_prefix="FL", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
                      value=value, description="port %s common-mode choke, %s; windings 1-4 and "
                      "2-3 (read off the maker's sheet, 2026-11-14)" % (side, why), footprint=fp,
                      pins=[Pin(num=i, func=P) for i in range(1, 5)])
            a1 += fl[1]
            a2 += fl[4]
            b1 += fl[2]
            b2 += fl[3]
        usb_pair[side] = (dp, dm)
        cc1, cc2 = Net("P%s_CC1" % side), Net("P%s_CC2" % side)
        cc1 += j["A5"]
        cc2 += j["B5"]
        # QFN-24 4 x 4, EP 2.7 (ST DS12499 table 1 p.4, the pin list; PD_PINOUTS). THE STUSB4500
        # SINCE 2026-12-04 (owner: 100 W, 20 V / 5 A a port, decided from documents and not a
        # bench test): its sink PDOs are settable to 20 V / 5 A (DS12499 3.3.1; UM2650 1.4), where
        # the HUSB238's request tops at 3.25 A (its datasheet p.10) and its 5 A behaviour over
        # I2C is not written down anywhere.
        u = _fix(u_ref, "STUSB4500QTR", "USB PD sink controller, port %s, I2C 0x28: ST "
                 "STUSB4500QTR (LCSC C2678061). Firmware writes the 20 V / 5 A and 20 V / 3 A "
                 "sink PDOs at every attach (FIRMWARE_NOTES); with none it asks 20 V at 1 A" % side,
                 "Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm", range(1, 26))
        pgnd += u[25], u[10]                   # EP and pin 10 GND
        # VDD THROUGH 10 R, WITH ITS CAP AT THE PIN: VDD is rated 28 V absolute (table 20 p.27)
        # and the port's SMCJ22A clamps a live plug at 27.8 V at most; the RC keeps the edge off the pin.
        # ST's figure 9 ties VDD to VBUS with 1 uF.
        vin_pin = Net("P%s_VIN" % side)
        vin_pin += u[24]
        _res(refs_r[3], "10R", "port %s STUSB4500 VDD series: with the pin's cap, an RC under "
             "the 28 V rating at a 27.8 V clamp" % side, vbus, vin_pin)
        # DEAD BATTERY: CC1DB / CC2DB on CC1 / CC2 (2.2.2 p.5), so the 5k1 pull-downs are there
        # with the chip unpowered and a charger turns its 5 V on into a dead instrument
        cc1 += u[2], u[1]
        cc2 += u[4], u[5]
        Net("%s_NC_3" % u_ref).connect(u[3])   # pin 3: "NC ... Floating" (table 1)
        io["PD%s_SCL" % side] += u[7]
        io["PD%s_SDA" % side] += u[8]
        # RESET (active high), ADDR0, ADDR1 to ground: address 0x28 on each port's own bus
        # (4.1 p.17); a reset is the register's, never the pin's (it drops the port)
        pgnd += u[6], u[12], u[13]
        # ATTACH, POWER_OK3, GPIO, A_B_SIDE, ALERT, POWER_OK2: open drains, not used (figure 9
        # leaves them open); the chip is polled, as the HUSB238 was
        for k in (11, 14, 15, 17, 19, 20):
            Net("%s_NC_%d" % (u_ref, k)).connect(u[k])
        gdrv = Net("P%s_GDRV" % side)
        gdrv += u[16]                          # VBUS_EN_SNK: HV open drain, low = switch on
        # VBUS_VS_DISCH (pin 18): the chip's VBUS monitor and its receptacle-side discharge.
        # ST's figure 9 network, value for value: 470 R from VBUS to a node held by a diode and
        # 1 uF (a peak hold: a dip under load does not read as a detach), 1 k on to the pin --
        # 1.47 k in the discharge path, 14 mA at 21 V against the pin's 50 mA (2.2.12 p.9)
        vs_n, vs_p = Net("P%s_VS" % side), Net("P%s_VS_PIN" % side)
        vs_p += u[18]
        _res(refs_r[2], "470R", "port %s VBUS monitor / discharge series (ST DS12499 fig. 9 "
             "R1)" % side, vbus, vs_n)
        # THE DISCHARGE'S HEAT: on for 288 ms by default (table 18 TDISUSBPDO) with the source
        # still at up to 21 V: 14.3 mA, 96 mW in the 470 R (0402, 62.5 mW) and 0.2 W in the 1 k
        # (0603, 0.1 W) for that third of a second -- inside thick film's short-time overload
        # (2.5 x rated voltage for 5 s, UniOhm's sheet), nothing on average.
        _res(rs, "1k", "port %s VBUS monitor node to pin 18 (ST fig. 9 R4); 0603 for the "
             "discharge pulse" % side, vs_n, vs_p, "Resistor_SMD:R_0603_1608Metric")
        dv = _d("D223" if side == "A" else "D224", "1N4148WT", "port %s VBUS monitor peak hold, "
                "anode on VBUS (ST fig. 9 D4; LCSC C917006)" % side)
        vs_n += dv[1]                          # pad 1 = K
        vbus += dv[2]
        _cap("C334" if side == "A" else "C335", "2.2uF", "port %s VBUS monitor hold cap (ST "
             "fig. 9 C4, 1 uF: 2.2 uF 50 V leaves that at 20 V)" % side, vs_n, pgnd, C0805)
        # DISCH (pin 9): the switched side's discharge. ST's fig. 9 has 1 k (R2); 4k7 here, so
        # the pulse is 94 mW in an 0402 and not 0.44 W: 4.5 mA at 21 V against the pin's 500 mA
        # (2.2.5 p.6), and the 10 uF on VOUT still falls from 21 V to vSafe0V's 0.8 V in 155 ms
        dis = Net("P%s_DISCH" % side)
        dis += u[9]
        _res("R335" if side == "A" else "R336", "4k7", "port %s switched-side discharge into "
             "DISCH (ST fig. 9 R2's place; 4k7 for the pulse's heat)" % side, vout, dis)
        # the two internal regulators' caps: "1 uF typ. (0.5 uF min., 10 uF max.)" (2.2.13 / 2.2.15)
        for k, tag, nm in ((21, refs_c[1], "VREG_1V2"), (23, refs_c[2], "VREG_2V7")):
            n = Net("P%s_%s" % (side, nm))
            n += u[k]
            _cap(tag, "1uF", "port %s STUSB4500 %s decoupling, at the pin (1 uF typ.)" % (side, nm),
                 n, pgnd)
        # VSYS ON +3V3D: an unplugged port's chip is then still powered, so it answers on its
        # bus and does not load it (ST DS12499 rev 8 table 3 warning: SCL / SDA are pulled down
        # with neither VDD nor VSYS present -- on I2C1 that would take U16 with it). 3.0-5.5 V
        # (table 21); VDD stays on VBUS, which the voltage monitor needs (6.1.1 p.23).
        # ...through 10 R, so pin 22 and its capacitor are a net of their own at signal width:
        # +3V3D is drawn 0.55 mm wide and cannot enter a 0.5 mm-pitch row. 0.21 mA idle
        # (table 22): 2 mV.
        vsys = Net("P%s_VSYS" % side)
        vsys += u[22]
        _res("R337" if side == "A" else "R338", "10R", "port %s STUSB4500 VSYS feed from +3V3D "
             "(its own RC; keeps the 0.55 mm rail out of the pin row)" % side, v3d, vsys)
        _cap(refs_c[3], "100nF", "port %s STUSB4500 VSYS bypass, at pin 22" % side, vsys, pgnd)
        q = _pfet(qs, "port %s VBUS switch, P-channel, driven by %s GATE" % (side, u_ref))
        vbus += q["S1"], q["S2"], q["S3"]
        vout += q["D"]
        gate = Net("P%s_GATE" % side)
        gate += q["G"]
        # THE GATE: 49k9 to the source holds it off; GATE (open drain) pulls it down through
        # 5k1, the sheet's two values (p.12). That alone is VGS = -18.1 V at 20 V and -22.7 V
        # at the 25 V over-voltage trip, so a 12 V zener sits across gate-source: under
        # ~14 V in the divider sets VGS (-4.5 V at 5 V: the FET's 15 mR rating point), over it
        # the zener holds 12.7 V and 5k1 carries (21 - 12.7) / 5k1 = 1.6 mA into GATE (10 mA
        # max on the HUSB238; the STUSB4500's VOL is given at 3 mA, DS12499 table 22).
        _res(refs_r[0], "5k1", "port %s switch gate resistor, VBUS_EN_SNK to gate (1.6 mA "
             "into the pin at 21 V; VOL is given at 3 mA, DS12499 table 22)" % side, gdrv, gate)
        _res(refs_r[1], "49k9", "port %s switch gate-source resistor: holds the P-FET off "
             "(ST fig. 9 R10's place)" % side, vbus, gate)
        z = _fix(clamp_refs[0], "BZT52C12T-7", "port %s switch gate-source clamp, 12 V "
                 "(LCSC C507911): cathode on the source" % side, "Diode_SMD:D_SOD-523", (1, 2))
        vbus += z[1]                           # KiCad diode land: pad 1 = K
        gate += z[2]
        for tag, val, a, why, fp in (
                (refs_c[0], "10uF/35V", vbus, "VBUS bulk -- USB-C's 10 uF limit for a sink", C1206),
                (refs_c[4], "10uF/35V", vout, "switched VOUT bulk, at %s" % ui, C1206)):
            _cap(tag, val, "port %s %s" % (side, why), a, pgnd, fp)
        # VDD's own cap, at pin 24 (ST fig. 9 C3, 1 uF).
        # 2.2 uF 50 V X5R 0805: ~1 uF left at a 20 V contract's DC bias
        _cap("C330" if side == "A" else "C331", "2.2uF", "port %s STUSB4500 VDD (pin 24) bypass, at the "
             "pin -- ST's 1 uF, after DC bias" % side,
             vin_pin, pgnd, C0805)
        # the ideal diode: ANODE = this port's VOUT, CATHODE = the shared bus
        ui_p = _fix(ui, "LM74700QDBVRQ1", "port %s ideal-diode controller, SOT-23-6 "
                    "(LCSC C2941042)" % side, "Package_TO_SOT_SMD:SOT-23-6", range(1, 7))
        vcap, dgate = Net("P%s_VCAP" % side), Net("P%s_ORGATE" % side)
        vcap += ui_p[1]
        pgnd += ui_p[2]
        vout += ui_p[3], ui_p[6]               # EN tied to ANODE: always on
        vin += ui_p[4]
        dgate += ui_p[5]
        _cap(refs_c[5], "100nF/25V", "port %s LM74700 charge-pump cap, VCAP to ANODE" % side,
             vcap, vout)
        qo = _nfet(qd, "port %s OR-ing FET: source to the port, drain to VIN_BUS" % side)
        vout += qo["S1"], qo["S2"], qo["S3"]
        vin += qo["D"]
        dgate += qo["G"]
        # ⚠ SMCJ22A SINCE THE STUSB4500 (2026-12-04): its VDD, VBUS_VS_DISCH, DISCH and
        # VBUS_EN_SNK are 28 V absolute (DS12499 table 20 p.27), where the HUSB238's were 30 V.
        # EIC Semicon SMCJ series p.2 (the same figures as Littelfuse's): SMCJ22A breaks down at 24.4-26.9 V and clamps 35.5 V at
        # 42.3 A (1.5 kW), so at the live plug's 4.3 A (voltage_check) it is at most
        # 26.9 + 4.3 x (35.5 - 26.9) / 42.3 = 27.8 V; the 600 W SMBJ22A that was here reaches
        # 29.1 V on the same sum. NOT a 20 V part (SMBJ20A, 26.3 V): its 20 V stand-off is under
        # the contract's 21 V. On top of the clamp every one of those pins has resistance in
        # front of it: VDD 10 R and its cap, pin 18 470 R + 1 k and the hold cap, DISCH 4k7,
        # VBUS_EN_SNK 55 k with the switch off.
        d = _d(d_tvs, "SMCJ22A", "port %s VBUS clamp, 1.5 kW, 22 V stand-off over the 21 V "
               "contract, 27.8 V at most at a live plug (LCSC C3015346, EIC Semicon; Littelfuse's C2760752 has no footprint in the fab's library, so its placement could not be previewed). DO NOT "
               "SUBSTITUTE a 600 W part: the SMBJ22A reaches 29.1 V, over the STUSB4500's "
               "28 V" % side, "Diode_SMD:D_SMC")
        vbus_j += d[1]                         # at the connector, ahead of the choke
        gnd_j += d[2]
        if POWER_SIZING:
            # the socket's HF cap (quality A2: J1 / J2's VBUS pins had none), behind the TVS. Its
            # size is the USB-C sink bulk budget's: cSnkBulk is 1-10 uF on an unattached sink's
            # VBUS (USB Type-C spec, as TI TUSB422 and TPS25740B 'VBUS capacitance' quote it),
            # and C80 / C86's 10 uF behind the choke, ahead of the load switch, already spends it
            # (their DC-bias derating at 5 V keeps the 10.1 uF nominal sum inside). 100 nF, so
            # the cap is for the socket's edge, not bulk (lead 2026-11-21).
            # PAD 1 ON THERMAL SPOKES, WITH THE VBUS TRACKS CROSSING THE PAD: ACCEPTED (manual
            # review M29, 2026-11-30). The pad sits in the socket's VBUS copper; the relief is set
            # on the pad, and the 1.0 mm VBUS tracks that cross it do most of the heat-sinking.
            _cap("C94" if side == "A" else "C95", "100nF/50V", "port %s socket VBUS HF cap, at "
                 "the connector behind the TVS; inside the cSnkBulk 10 uF budget. Pad 1 on "
                 "thermal spokes with the VBUS tracks crossing the pad: accepted, M29 "
                 "2026-11-30" % side,
                 vbus_j, gnd_j)      # 0402: C307331 (50 V X7R, basic) as C230; no 0603 100 nF is stocked in fab.py
        d = _d(d_stb, "SS34", "port %s -> VSTBY Schottky, 40 V 3 A: the logic runs from "
               "vSafe5V before any contract (LCSC C8678)" % side, "Diode_SMD:D_SMA")
        vstby += d[1]                          # pad 1 = K
        vbus += d[2]
        if d_esd:
            # ON THE CONNECTOR SIDE OF THE CHOKE (manual review M10, 2026-11-30): the clamp meets a
            # strike before FL4's winding does, and hangs no stub on the hub side of the pair
            # ...and returns to the RECEPTACLE's ground (gnd_j), as the VBUS clamp above does: the
            # strike's way home is the cable's ground pins and shell, not through FL2's winding
            for tag, net in zip(d_esd, (dp_j, dm_j)):
                d = _d(tag, "LESD5L5.0CT1G", "port %s data-line clamp, 0.5 pF -- D2/D3's "
                       "twins (LCSC C5274293)" % side)
                net += d[1]
                gnd_j += d[2]
    # D2/D3 (copied below) clamp J1's pair under their old names
    thru_dp, thru_dm = usb_pair["A"]
    for bus, refs in (("PDA", ("R80", "R81")), ("PDB", ("R82", "R83"))):
        for net, ref in zip((io[bus + "_SCL"], io[bus + "_SDA"]), refs):
            _res(ref, "10k", "%s pull-up to +3V3D, 10k (the port chip is powered from VSYS "
                 "whether or not its port is plugged)" % net.name,
                 net, v3d)

    # ── J3: the panel data to the CM5's gadget port; J9: this MCU to a CM5 host port ──
    gad_dp, gad_dm = Net("GADGET_DP"), Net("GADGET_DM")
    if not MERGED:
        j3 = _usbc("J3", "to the brain board's CM5 USB OTG (gadget) port, stock C-to-C lead")
        gnd += j3["SH"], j3["A1"], j3["A12"], j3["B1"], j3["B12"]
        Net("J3_VBUS_NC").connect(j3["A4"], j3["B4"], j3["A9"], j3["B9"])   # dead, as R2's J2
        gad_dp += j3["A6"], j3["B6"]
        gad_dm += j3["A7"], j3["B7"]
        for tag, pin in (("R3", "A5"), ("R4", "B5")):
            _res(tag, "5k1", "J3 CC Rd: this end is the device side", j3[pin], gnd)
    u17 = _fix("U17", "TS3USB221RSER", "which panel port's data reaches the CM5 "
               "(LCSC C130085). " + _TS3_DNS, "Package_DFN_QFN:Texas_UQFN-10_1.5x2mm_P0.5mm", range(1, 11))
    (a_dp, a_dm), (b_dp, b_dm) = usb_pair["A"], usb_pair["B"]
    # ⚠ U17 RUNS THE DATASHEET PIN ORDER ON THE MERGED BOARD (bronner 2026-11-27, fold13):
    # the two-board design wired all three pairs mirrored (1D- / 1D+ on 1 / 2, D+ on 7), and
    # every hop through U17 had the same pin order at both ends -- a coupled pair cannot make
    # that hop on one layer (place_flow TWIST GADGET U38 -> U17, USBA FL3 -> U17, USBB FL4 ->
    # U17). The switch is symmetric (SCDS277C: the "+" and "-" sides are the same pass FETs);
    # on its "+" pins 1 / 3 / 8 the order flips at U17 and all three hops run straight. Each
    # signal still meets its own rail at J1 / J2 / the CM5.
    # INTENDED, NOT A WIRING SLIP: do not put U17 back on the mirrored pins (the twists return).
    # Merged only: the two-board design's output board is locked.
    pos, neg = (1, 2) if MERGED else (2, 1)
    a_dp += u17[pos]                           # 1D+ / 1D-: J1, S low (at rest)
    a_dm += u17[neg]
    b_dp += u17[pos + 2]                       # 2D+ / 2D-: J2
    b_dm += u17[neg + 2]
    gnd += u17[5]
    # OE#: FLASH_MODE (merged) -- in flash mode the CM5's OTG pair belongs to the bottom
    # service port (U38), so the panel ports' switch lets go of it
    flash_mode = Net("FLASH_MODE") if MERGED else gnd
    flash_mode += u17[6]
    # ⚠ U46: NEITHER LEG OF THE CM5's OTG PAIR IS EVER A STUB (manual review M23; user 2026-11-30:
    # "reliability is very important"). The pair was one net J202 -> U38 and J202 -> U17: in flash
    # mode U17 lets go (OE#) and its 133 mm run hung on the lane as an open stub -- about 1 ns
    # one way against a 2.08 ns bit at 480 Mbps, on the path a PC's rpiboot flashes the CM5 by --
    # and in normal use U38's 57 mm leg hung on the panel path. A third TS3USB221 at J202 gives
    # the lane to ONE leg at a time: S = FLASH_MODE, low = 1D (the panel switch U17), high = 2D
    # (the service switch U38); OE# grounded. U38 still chooses hub / OTG for the service port
    # and U17 still lets go in flash mode.
    # PIN ORDER, INTENDED (as U17 above): D- of all three pairs is on the part's "+" pins
    # (8 / 1 / 3) and D+ on its "-" pins (7 / 2 / 4). The switch is symmetric, and J202's pair
    # leaves the connector with D- on the north side, which is pin 8's side at U46's seat.
    if MERGED:
        gadp_dp, gadp_dm = Net("GADP_DP"), Net("GADP_DM")
        gads_dp, gads_dm = Net("GADS_DP"), Net("GADS_DM")
        u46 = _fix("U46", "TS3USB221RSER", "the CM5's OTG pair to the panel switch (U17) or, in "
                   "flash mode, the service switch (U38): no stub on either (LCSC C130085). " + _TS3_DNS,
                   TS3USB221_FP, range(1, 11))
        gadp_dm += u46[1]
        gadp_dp += u46[2]
        gads_dm += u46[3]
        gads_dp += u46[4]
        gnd += u46[5], u46[6]                  # OE# low: always on
        gad_dp += u46[7]
        gad_dm += u46[8]
        flash_mode += u46[9]
        v3d += u46[10]
        _cap("C333", "100nF", "U46 VCC bypass", v3d, gnd)
        for n_ in (gadp_dp, gadp_dm, gads_dp, gads_dm):
            n_.fixed_name = True
    else:
        gadp_dp, gadp_dm = gad_dp, gad_dm
    gadp_dp += u17[8 if MERGED else 7]         # D+ / D-: the CM5's gadget pair (see above)
    gadp_dm += u17[7 if MERGED else 8]
    io["DATA_SEL"] += u17[9]
    v3d += u17[10]
    _res("R92", "100k", "DATA_SEL down: J1 is the data port until the MCU says", io["DATA_SEL"], gnd)
    _cap("C117", "100nF", "U17 VCC bypass", v3d, gnd)

    if not MERGED:
        j9 = _usbc("J9", "to a brain-board CM5 host port: this MCU's OTG_FS device, stock "
                   "C-to-C lead")
        gnd += j9["SH"], j9["A1"], j9["A12"], j9["B1"], j9["B12"]
        Net("J9_VBUS_NC").connect(j9["A4"], j9["B4"], j9["A9"], j9["B9"])   # powered here
        io["MCU_DP"] += j9["A6"], j9["B6"]
        io["MCU_DM"] += j9["A7"], j9["B7"]
        for tag, pin in (("R1", "A5"), ("R2", "B5")):
            _res(tag, "5k1", "J9 CC Rd: a device", j9[pin], gnd)

    # ── J4: the RIBBON to the optical board -- this board powers and clocks it ───────────
    # 20 ways, 1.27 mm, vertical SMD (a THT 2 x 10 at 1.27 traps its inner row: 0.27 mm between
    # pads, oneB_j0 left all eight lanes open), an IDC ribbon (wire n = pin n): eleven signals, 5 V on two
    # wires, and SEVEN grounds so that every 12.288 MHz line has a ground beside it and the
    # bit clock has one on each side. Sixteen ways left I2C SDA no wire.
    opt_5v = Net("+5V_OPT")
    j4 = Part(name="Conn_02x10", ref_prefix="J", ref="J4", tag="J4", dest="NETLIST",
              tool="skidl", value="PZ1.27-2x10P TP",
              description="ribbon to the optical board: five TDM lanes + clocks, I2C, emitter "
              "gate, 5 V (1.27 mm 2x10 vertical, HX PZ1.27 family as J5 on the brain)",
              footprint="Connector_PinHeader_1.27mm:PinHeader_2x10_P1.27mm_Vertical_SMD",
              pins=[Pin(num=n, func=P) for n in range(1, 21)])
    # 33R IN SERIES AT THE MCU on the two clocks that cross the ribbon (manual review M20,
    # 2026-11-30): PE5 / PE4 drive 30 mm of board, 95 mm of ribbon (elec/harness_runs.json) and
    # five converters; the resistor with the
    # pin's ~20 ohm makes a source termination for the ~50-70 ohm line. Data lanes come the other
    # way (the converters drive them) and are terminated, if at all, on the optical board.
    sck_j, fs_j = Net("SAI_SCK_J"), Net("SAI_FS_J")
    _res("R332", "33R", "SAI_SCK source termination, at U1 PE5", io["SAI_SCK"], sck_j)
    _res("R333", "33R", "SAI_FS source termination, at U1 PE4", io["SAI_FS"], fs_j)
    # THE WAY ORDER IS harness.OPT_RIBBON (manual review M1, 2026-11-30): one constant for this
    # header and the optical board's end (src/deck_v2_region.py OPT_J4_PINOUT is the same tuple).
    # Way n = pin n. The names that are not this board's net names map here; every other name is
    # an MCU_IO net.
    _j4_net = {"V5": opt_5v, "GND": gnd, "SAI_SCK": sck_j, "SAI_FS": fs_j}
    assert len(harness.OPT_RIBBON) == 20
    for pin, way in enumerate(harness.OPT_RIBBON, start=1):
        net = _j4_net[way] if way in _j4_net else io[way]
        net += j4[pin]
    # J4 IS NOT KEYED, by record (brain manual review M1 / M32, 2026-11-29). The HX PZ1.27 family has
    # no shrouded or keyed 2x10 (JLC lists the PZ pin headers and PM sockets only); a box header
    # exists in another family (BH127VS-20P-H49, C42462829, 2791 on 2026-11-29: not adopted -- its
    # land and shroud are not drawn yet, and the optical board's end would change with it). A plug
    # turned 180 deg puts ways 1/2 (+5V_OPT) on 20 (GND) and 19 (SCL): this side survives it (U15's
    # 1.61-1.80 A limit with OPT_FAULT_N; PF1 is FT_f, DS12110 pin table), the OPTICAL side does not
    # (5 V on converter SCL pins rated to IOVDD + 0.3 V). Relied on instead: the ribbon is assembled
    # once, inside the instrument, both ends marked -- J4's silk pinout block (silk_pinout) and the
    # cable's pin-1 stripe -- and the optical board is plugged before the first power-up.
    # J4 CONTRACT (brain manual review M18 / M20, 2026-11-29; IOVDD and the pull-ups' owner stated
    # 2026-11-30): the text is J4_CONTRACT above, and it goes into the board's notes (the A7 I2C2
    # waiver and FIRMWARE_NOTES quote it). The optical board pulls SDA / SCL (ways 18 / 19) up to
    # ITS OWN IOVDD, 3.3 V, once, and this board has none -- so nothing drives the converters' I2C
    # pins while +5V_OPT is off. SAI_SCK / SAI_FS / OPT_EMIT are MCU outputs that stay analog
    # until the rail is up (FIRMWARE_NOTES).
    # the ribbon's 5 V at the HEADER as well as at the switch (C119): quality A9 found the
    # nearest capacitor to J4's 5 V ways 40 mm off (oneG_j6, 2026-11-13); the optical board's
    # 1.8 A of converter and emitter current steps through this pair of wires
    _cap("C153", "10uF/16V", "J4 ribbon 5 V, at the header", opt_5v, gnd, C0805)
    # ── J5: the 1/4 in jack. PCB-MOUNT, so no hand-soldered lug. ─────────────
    # BOM.md already specifies this Neutrik; it is a PCB part with a panel bushing,
    # and mounting it as a free-floating panel jack was what implied hand-soldered
    # lugs. Its nut clamps the endplate, so the PANEL takes the cable-yank load
    # rather than the PCB.
    # ⚠ THREE MODES OUT OF ONE JACK, AND THE PLUG PICKS BETWEEN TWO OF THEM MECHANICALLY.
    #   1. TS mono, "DIRECT"  -- a TS plug SHORTS RING TO SLEEVE. Nothing switches, nothing
    #      is told, and nothing has to detect the plug: the ring driver simply finds itself
    #      driving ground through its 220R series resistor, which is what that resistor is
    #      for. The tip carries the pickup through the relay's de-energised contact, so the
    #      instrument plays with no Pi, no firmware and no DAC.
    #   2. TRS stereo         -- tip = DAC left, ring = DAC RIGHT.
    #   3. TRS balanced mono  -- tip = +signal, ring = -signal.
    # ⚠⚠ THE JACK MODE AND THE SOURCE ARE INDEPENDENT AXES, AND AN EARLIER VERSION OF
    # THIS BLOCK CONFLATED THEM (corrected by the user, 2026-09-30). It read "balanced is a
    # processed mode", because it was cheaper: if balanced only ever happens when the Pi is
    # in the path, the Pi can emit -L on the right channel and the board needs no inverter.
    # That is true and it is the wrong shape. The two settings are:
    #
    #     jack     unbalanced mono | balanced mono | unbalanced stereo
    #     source   magnetic pickup (DIRECT) | optical pickup | MIDI
    #
    # and every combination is meant to work -- including BALANCED + DIRECT, which no amount
    # of Pi-side arithmetic can reach, because the direct path exists precisely so the Pi is
    # not in it. So the balancing lives HERE, in analog, and is source-agnostic by
    # construction. One code path instead of two, and the cold leg is correct even with the
    # firmware stopped.
    #
    # ⚠ THE SOURCE AXIS NEEDS NO NEW HARDWARE AT ALL, which is worth saying because it
    # looks like it should. "Optical pickup" and "MIDI" are both THE Pi VIA THE DAC -- they
    # differ in what the Pi computes, not in what arrives on this board -- so K1's existing
    # direct/processed throw already covers all three sources, and the Pi chooses between
    # the latter two internally.
    #
    # ⚠ AND STEREO + DIRECT COSTS NOTHING EITHER, BECAUSE K1 HAS A SPARE POLE. Pole B was
    # unused (it showed up in ERC as K1_NC_6 / K1_NC_7). Wiring its NC contact to the SAME
    # `direct` net as pole A, and its NO contact to the attenuated DAC right, makes pole B's
    # common mean "the right-hand signal, whatever the source": the pickup when direct, DAC
    # right when processed. Duplicating the mono pickup across both channels therefore falls
    # out of the relay that already selects the source, with no part and no second control.
    # The DAC's right channel already existed and was being thrown away -- it was literally
    # Net("DAC_OUT_R_NC").
    outp, ringp = Net("JACK_TIP"), Net("JACK_RING")
    j5 = Part(name="NMJ6HCD2", ref_prefix="J", ref="J5", tag="J5", dest="NETLIST", tool="skidl",
              value="NMJ6HCD2", description="1/4 in TRS output, PCB mount, panel bushing",
              footprint=TRS_FP,
              pins=[Pin(num="T", name="TIP", func=P), Pin(num="TN", name="TIP_N", func=P),
                    Pin(num="R", name="RING", func=P), Pin(num="RN", name="RING_N", func=P),
                    Pin(num="S", name="SLEEVE", func=P), Pin(num="SN", name="SLEEVE_N", func=P)])
    outp += j5["T"]
    ringp += j5["R"]
    # The switched contacts go to ground rather than floating: an open switch lug
    # beside an audio contact is an antenna, and nothing here needs to sense a plug.
    agnd += j5["S"], j5["TN"], j5["SN"], j5["RN"]

    # ── J8: the magnetic pickup, on SCREW TERMINALS (user) ───────────────────
    # It is the most likely thing anyone ever rewires -- swapping a pickup is a
    # normal thing to do to a guitar -- so it is the one field connection that is
    # neither soldered nor crimped. A pickup arrives as two bare tinned leads; a
    # screw terminal takes them as they are.
    pk_hot = Net("PICKUP_HOT")
    j8 = Part(name="SCREW_2", ref_prefix="J", ref="J8", tag="J8", dest="NETLIST", tool="skidl",
              # ONE BLADE FOR EVERY SCREW (user, 2026-11-13: "the motors use a small flat head so
              # for the screw terminals we should use a flathead as well so a single tool can do
              # both"): the SERVO42D's terminals take a 2.0 mm blade; the MX128's M2.5 slot wants
              # a wider one. So J8 is the connector board's 3.5 mm M2-slotted block, 2-way.
              # PLUGGABLE since 2026-11-14 (user: "if space allows we could use it for the
              # magnetic pickup connector on the brain board" -- plug-style screw terminals are
              # preferred where space allows): MAX MX15EDGRC-3.5-02P header + its MX15EDGK plug,
              # the motors' and LED leads' family. A pickup swap is now unplug, rewire on the
              # bench, plug back.
              # 2.54 mm SINCE 2026-12-01 (user: "smaller is better so long as it can handle the
              # necessary gauge and current", then "Update the brain board to use the new
              # connector"): DORABO DB2ERC-2.54-2P-GN header (C2927503, 9,472 in stock) + its
              # DB2EK-2.54-2P-GN-S plug (C2927483, 9,121), the motor plugs' pair in 2 ways. 26-20
              # AWG, 5 A; a pickup lead thinner than 26 AWG is doubled back before it goes under
              # the screw. PAD 1 STAYS where the 3.5 mm header had it and pad 2 moves 0.96 mm toward
              # it: ADC_IN runs on the front between the two pads, 1.07 mm from pad 1's axis, so
              # a header centred on the old pair put pad 1 on that track (tried, 18 DRC errors).
              # PICKUP_HOT's track is carried 1.3 mm on to the moved pad (hand copper on the kept
              # board: F.Cu 0.2 mm, KiCad (73.95, 76.36) -> (74.91, 75.46)). The mated plug runs
              # 16.2 from the pin row (the 3.5 mm pair ran 16.5).
              value="DB2ERC-2.54-2P-GN",
              description="magnetic pickup in, 2.54 mm pluggable header; its DB2EK plug takes the "
                          "leads on M1.6 slotted screws (26-20 AWG, as the motors' plugs on the "
                          "connector board)",
              footprint=TERM_FP_PLUG2,
              pins=[Pin(num=1, name="HOT", func=P), Pin(num=2, name="RET", func=P)])
    # R2 TURNS J8 180 DEGREES (lead, 2026-10-29): on the dropped board its +Y entry sat in
    # string 10's clamp sweep, so the wires come in from -Y, over the board. Turned about
    # its pad row, pin 1 lands in pin 2's hole and pin 2 in pin 1's, so the two NETS swap
    # pins and every track stays where it was routed. Either screw takes either core.
    if REV == 1:
        pk_hot += j8[1]
        agnd += j8[2]         # the coil's return IS the analog reference
    else:
        pk_hot += j8[2]
        agnd += j8[1]

    # ── U1: STM32H743IIT6 -- the optical board's processor, moved here (user) ──────────
    # Everything the optical board proved about this part carries: the LQFP-176, the 25 MHz
    # HSE crystal, the 2.2 uF VCAPs, the SAI map to the five converters. What is new: the
    # converters are at the far end of a ribbon, and USB is full speed only (to the CM5).
    mcu_pins = range(1, 177)
    # STM32H753IIT6 SINCE 2026-12-08 night (owner: swap to the H753): the H743 (C89597) went from 319 to 0 at JLCPCB
    # within hours of the cart line being saved. The H753 is the H743 with the CRYP / HASH block added: same
    # LQFP-176, the same 176 pin names in the same order (ST H753 datasheet Fig 7 p.52 against DS12110 Rev 10 Fig 9
    # p.59; only VCAP1 / VCAP2 are lettered VCAP on the newer sheet) and the same 1,141 alternate functions pin for
    # pin (KiCad 10 MCU_ST_STM32H7.kicad_sym, STM32H743IITx against STM32H753IITx, compared by script that night).
    # Absolute maximum ratings the same (H753 Table 20 p.97: supplies 4.0 V, BOOT0 9.0 V, other pins 4.0 V).
    # BACK TO THE STM32H743IIT6 2026-12-09 (owner that evening: cheaper parts are welcome if well stocked and as
    # good): the fab restocked it within a day, 1,281 at 10.10 each against 82 of the H753 at 15.83. Nothing on
    # this board uses CRYP / HASH. The H753 C146558 stays the named alternate: the same land, pins and firmware.
    u1 = Part(name="STM32H743IIT6", ref_prefix="U", ref="U1", tag="U1", dest="NETLIST",
              tool="skidl", value="STM32H743IIT6",
              description="MCU, LQFP-176: SAI1-3 TDM from the optical board's five converters, "
              "OTG_FS device to the CM5, SAI4 to the audio converters (LCSC C89597; the H753 C146558 is the same pinout)",
              footprint="Package_QFP:LQFP-176_24x24mm_P0.5mm",
              pins=[Pin(num=n, func=P) for n in mcu_pins])
    for n in MCU_VDD:
        v3d += u1[n]
    for n in MCU_VSS:
        gnd += u1[n]
    gnd += u1[PIN["VSSA"]]
    v3d += (u1[PIN["VDDA"]], u1[PIN["VREF+"]], u1[PIN["VBAT"]], u1[PIN["VDD33_USB"]],
            u1[PIN["PDR_ON"]])
    osc_in += u1[PIN["PH0"]]
    osc_out += u1[PIN["PH1"]]
    nrst += u1[PIN["NRST"]]
    boot0 += u1[PIN["BOOT0"]]
    swdio, swclk = Net("SWDIO"), Net("SWCLK")
    swdio += u1[PIN["PA13"]]
    swclk += u1[PIN["PA14"]]
    vcap1, vcap2 = Net("VCAP1"), Net("VCAP2")
    vcap1 += u1[PIN["VCAP1"]]
    vcap2 += u1[PIN["VCAP2"]]
    for name, port in MCU_IO.items():
        if MERGED and name in FLASH_CLAMPED:
            # 2k2 between the pin and the line: U40 / U41 hold the line low in flash mode
            # against whatever this pin drives, 1.5 mA at 3.3 V (see the service port)
            at_pin = Net(name + "_MCU")
            at_pin += u1[PIN[port]]
            _res(FLASH_CLAMPED[name], "2k2", "%s series: flash mode's clamp overrules the MCU "
                 "through it" % name, at_pin, io[name])
            continue
        io[name] += u1[PIN[port]]
    used = (set(MCU_VDD) | set(MCU_VSS)
            | {PIN[k] for k in ("VSSA", "VDDA", "VREF+", "VBAT", "VDD33_USB", "PDR_ON", "PH0",
                                "PH1", "NRST", "BOOT0", "PA13", "PA14", "VCAP1", "VCAP2")}
            | {PIN[p] for p in MCU_IO.values()})
    for n in mcu_pins:
        if n not in used:
            Net("U1_NC_%d" % n).connect(u1[n])
    # SWCLK idles LOW whatever the CM5's GPIO8 does at power-up (manual review M34, 2026-11-30)
    _res("R334", "10k", "SWCLK down: a defined idle while the CM5's GPIO8 floats or pulls up", swclk, gnd)
    for ref, net, what in (("TP1", swdio, "SWDIO"), ("TP2", swclk, "SWCLK"),
                           ("TP3", nrst, "NRST"), ("TP4", gnd, "GND"),
                           ("TP5", v3d, "+3V3D"),
                           ("TP6", boot0, "BOOT0 -- hold HIGH at reset for the ROM loader")):
        tp = Part(name="TestPoint", ref_prefix="TP", ref=ref, dest="NETLIST", tool="skidl",
                  value="SWD", description="SWD pad -- %s; bare copper, no component" % what,
                  footprint="TestPoint:TestPoint_Pad_D1.5mm", pins=[Pin(num=1, func=P)])
        net += tp[1]
    for k in range(14):                        # one per VDD pin, as the optical board
        _cap("C%d" % (120 + k), "100nF", "MCU VDD decoupling", v3d, gnd)
    _cap("C134", "2.2uF", "H7 core regulator cap VCAP1 -- REQUIRED, not optional",
         vcap1, gnd, C0805)
    _cap("C135", "2.2uF", "H7 core regulator cap VCAP2", vcap2, gnd, C0805)
    _cap("C136", "1uF", "VDDA / VREF+ bulk", v3d, gnd)
    _cap("C137", "100nF", "VDD33_USB bypass -- OTG_FS's transceiver", v3d, gnd)
    _cap("C138", "10uF", "+3V3D bulk at the MCU", v3d, gnd, C0805)
    # ⚠ THE OTHER SUPPLY PINS' OWN CAPS (mP0 quality A2, lead ruling 2026-11-15: each pin as
    # its datasheet asks). ST DS12110 Rev 11 p.102 Fig. 15 / AN4938 Rev 7 p.12 s2.2: VBAT
    # tied to VDD through 100 nF; VDDA 100 nF + 1 uF, and with VREF+ tied to VDDA one 1 uF //
    # 100 nF serves both (DS12110 p.170 Fig. 41); VDD33USB 100 nF + 1 uF. C136 is VDDA's 1 uF,
    # C137 VDD33USB's 100 nF; these are the rest. (Pin 171, PDR_ON, is a strap: no cap.)
    _cap("C139", "100nF", "VBAT bypass (AN4938 p.12: VBAT to VDD through 100 nF)", v3d, gnd)
    _cap("C140", "100nF", "VDDA / VREF+ 100 nF (DS12110 p.170 Fig. 41)", v3d, gnd)
    _cap("C141", "1uF", "VDD33_USB 1 uF (DS12110 p.102 Fig. 15)", v3d, gnd)
    _res("R7", "10k", "BOOT0 pull-down -- run from flash unless deliberately held", boot0, gnd)
    _res("R6", "10k", "NRST pull-up", nrst, v3d)
    _cap("C54", "100nF", "NRST filter -- ST's recommended reset-pin capacitor", nrst, gnd)

    # 25 MHz HSE -- the optical board's crystal, CL 10 pF, 12 pF C0G each side
    y1 = Part(name="Crystal", ref_prefix="Y", ref="Y1", tag="Y1", dest="NETLIST", tool="skidl",
              value="TAXM25M4RDBCCT2T",
              description="MCU HSE 25 MHz, CL 10 pF, ESR <= 30 ohm (LCSC C403946). DO NOT "
              "SUBSTITUTE: CL 10 pF and ESR 30 ohm max -- C15 / C16 (12 pF) and the oscillator "
              "margin at the H743 are worked for them (M24)",
              footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
              pins=[Pin(num=n, func=P) for n in range(1, 5)])
    osc_in += y1[1]
    osc_out += y1[3]
    gnd += y1[2], y1[4]
    _cap("C15", "12pF", "HSE crystal load -- C0G", osc_in, gnd)
    _cap("C16", "12pF", "HSE crystal load -- C0G", osc_out, gnd)

    # ── U15: the optical board's 5 V, switched and limited (R2's J1 switch, re-used) ──────
    # The optical board is powered from here over the ribbon and in MINIMAL mode it is OFF
    # (R2-6), so its 5 V is a switch the MCU owns: off through reset (R88), 1.6-1.8 A (R86).
    u15 = _fix("U15", "TPS2553DBVR", "optical-board 5 V switch, 1.6-1.8 A, reverse-"
               "blocking (LCSC C55266)", "Package_TO_SOT_SMD:SOT-23-6", range(1, 7))
    v5_pre = Net("V5_PRE")
    v5_pre += u15[1]
    gnd += u15[2]
    io["OPT_VBUS_EN"] += u15[3]
    io["OPT_FAULT_N"] += u15[4]
    ilim = Net("U15_ILIM")
    ilim += u15[5]
    opt_5v += u15[6]
    _res("R86", "15k 1%", "U15 ILIM: 1.61 to 1.80 A", ilim, gnd)
    _res("R87", "4k7", "U15 FAULT# up", io["OPT_FAULT_N"], v3d)
    _res("R88", "100k", "OPT_VBUS_EN down: the optical board is off until the MCU says",
         io["OPT_VBUS_EN"], gnd)
    _cap("C118", "100nF", "U15 IN bypass", v5_pre, gnd)
    _cap("C119", "10uF/16V", "J4 ribbon 5 V output, at U15 (the switch)", opt_5v, gnd, C0805)

    # ── U21: +3V3D, the logic's own LDO -- the optical board's U8 and its input resistor ──
    # From V5_PRE (the buck side of FB1), as on the optical board, so the MCU's current never
    # crosses the audio side of the bead.
    u21 = Part(name="AP2114H-3.3", ref_prefix="U", ref="U21", tag="U21", dest="NETLIST",
               tool="skidl", value="AP2114H-3.3TRG1",
               description="3V3 DIGITAL LDO, SOT-223 tab, ceramic-stable (LCSC C150716). DO NOT "
               "SUBSTITUTE: the H pin order, 1 GND / 2 VOUT (the tab) / 3 VIN; the AP2114HA swaps "
               "pins. The tab is +3V3D, electrically live",
               footprint="Package_TO_SOT_SMD:SOT-223-3_TabPin2",
               pins=[Pin(num=1, name="GND", func=P), Pin(num=2, name="VO/TAB", func=P),
                     Pin(num=3, name="VI", func=P)])
    u21_in = Net("U21_VIN")
    gnd += u21[1]
    v3d += u21[2]
    u21_in += u21[3]
    _res("R98", "FRC2512F1R20TS", "U21 input series resistor, 1.2 R 1 % 1 W -- takes ~0.4 W "
         "off the LDO, as optical's R54 (LCSC C2960682)", v5_pre, u21_in,
         "Resistor_SMD:R_2512_6332Metric")
    _cap("C151", "10uF/16V", "U21 input bulk", u21_in, gnd, C0805)
    _cap("C152", "10uF", "U21 output -- AP2114H asks 4.7 uF ceramic", v3d, gnd, C0805)

    # NO STATUS LED (owner 2026-11-30: "it's hidden inside the instrument and I'd rather debug
    # information be provided via test pads or when possible over USB"). D18 / R97 and PG6's
    # STATUS_LED went; what the user is told goes on the UI's OLED (FIRMWARE_NOTES, short supply).
    # ── U2: PCM1808PWR, TSSOP-14 -- the magnetic channel's ADC ──────────────
    #   1 VREF 2 AGND 3 VCC(5 V) 4 VDD(3V3) 5 DGND 6 SCKI 7 LRCK 8 BCK 9 DOUT
    #   10 MD0 11 MD1 12 FMT 13 VINL 14 VINR
    # MD1 = MD0 = low: SLAVE mode, SCKI auto-detected at 256/384/512 fS, so the MCU owns BCK
    # and LRCK and the ADC and DAC share one clock. FMT low = I2S.
    # SCKI is the MCU's I2S2_MCK (PC6) -- a real 256 fS master clock. It was tied to BCK
    # (64 fS), which the part cannot run from.
    pk_buf, adc_in, vref = Net("PICKUP_BUF"), Net("ADC_IN"), Net("ADC_VREF")
    u2 = Part(name="PCM1808PWR", ref_prefix="U", ref="U2", tag="U2", dest="NETLIST", tool="skidl",
              value="PCM1808PWR", description="24-bit 99 dB 96 kHz stereo ADC",
              footprint=ADC_FP,
              pins=[Pin(num=i + 1, name=n, func=P) for i, n in enumerate(
                  ("VREF", "AGND", "VCC", "VDD", "DGND", "SCKI", "LRCK", "BCK", "DOUT",
                   "MD0", "MD1", "FMT", "VINL", "VINR"))])
    vref += u2["VREF"]
    agnd += u2["AGND"]
    v5 += u2["VCC"]
    v3v3 += u2["VDD"]
    gnd += u2["DGND"], u2["MD0"], u2["MD1"], u2["FMT"]
    mclk += u2["SCKI"]
    i2s_ws += u2["LRCK"]
    i2s_ck += u2["BCK"]
    i2s_sdi += u2["DOUT"]
    # BOTH inputs take the one buffered pickup (one coil), through ONE coupling cap: the ADC
    # biases its own inputs at VREF (0.5 VCC), 60k each, so the cap is the input HPF --
    # TI's 1 uF gives 2.7 Hz into one input; into the two in parallel, 5.3 Hz.
    adc_in += u2["VINL"], u2["VINR"]

    # ── U3: PCM5102APWR, TSSOP-20 -- the Pi's processed audio, made analog again ──
    #   1 CPVDD 2 CAPP 3 CPGND 4 CAPM 5 VNEG 6 OUTL 7 OUTR 8 AVDD 9 AGND 10 DEMP
    #   11 FLT 12 SCK 13 BCK 14 DIN 15 LRCK 16 FMT 17 XSMT 18 LDOO 19 DGND 20 DVDD
    # EVERY SUPPLY IS 3.3 V (AVDD/CPVDD/DVDD abs max 3.9 V). FLT, DEMP, FMT low: normal
    # latency, no de-emphasis, I2S. SCK takes the same 256 fS MCLK as the ADC (4-wire), so
    # the DAC's clock does not depend on its PLL locking to BCK. XSMT high = un-muted.
    proc = Net("AUDIO_PROC")
    capp, capm = Net("DAC_CAPP"), Net("DAC_CAPM")
    vneg, ldoo = Net("DAC_VNEG"), Net("DAC_LDOO")
    u3 = Part(name="PCM5102APWR", ref_prefix="U", ref="U3", tag="U3", dest="NETLIST", tool="skidl",
              value="PCM5102APWR", description="112 dB stereo DAC, 2.1 Vrms ground-centred out",
              footprint=DAC_FP,
              pins=[Pin(num=i + 1, name=n, func=P) for i, n in enumerate(
                  ("CPVDD", "CAPP", "CPGND", "CAPM", "VNEG", "OUTL", "OUTR", "AVDD", "AGND",
                   "DEMP", "FLT", "SCK", "BCK", "DIN", "LRCK", "FMT", "XSMT", "LDOO", "DGND",
                   "DVDD"))])
    v3v3 += u3["CPVDD"], u3["AVDD"], u3["DVDD"], u3["XSMT"]
    gnd += u3["CPGND"], u3["AGND"], u3["DGND"], u3["DEMP"], u3["FLT"], u3["FMT"]
    capp += u3["CAPP"]
    capm += u3["CAPM"]
    vneg += u3["VNEG"]
    ldoo += u3["LDOO"]
    mclk += u3["SCK"]
    i2s_ck += u3["BCK"]
    i2s_sdo += u3["DIN"]
    i2s_ws += u3["LRCK"]
    proc += u3["OUTL"]
    # ⚠ OUTR IS UNCONNECTED ON PURPOSE AND THAT IS NOW A DECISION, NOT AN OMISSION.
    # The user's call: the PI DOES THE STEREO->MONO SUM IN SOFTWARE. It already
    # chooses what to send here, so it can fold down for the jack while the
    # computer gets full stereo over the gadget port -- two different mixes from
    # one stream.
    # ⚠ THIS USED TO BE Net("DAC_OUT_R_NC") -- the right channel existed and was
    # discarded, because the Pi summed to mono for a TS jack. With a TRS jack the ring
    # IS that channel, so the whole of modes 2 and 3 is already sitting on this pin.
    proc_r = Net("DAC_OUT_R")
    proc_r += u3["OUTR"]


    # ── U5: VSTBY -> 5 V. R2's buck cell, fed from the chargers' raw 5-20 V, NOT from 24 V ──
    # Same LMR33630 cell as R2 (3.8-36 V in). Moving its input off the 24 V does two things:
    # the logic and the audio run before the boost does (see the module note), and the 5 V
    # no longer shares a rail with ten stepper drivers. At a bare 5 V contract it runs near
    # dropout (~4.8 V out) -- only until the MCU has asked for 9 V or more.
    sw, boot, fb = Net("SW"), Net("BOOT"), Net("FB")
    bgnd = gnd
    u5 = Part(name="LMR33630", ref_prefix="U", ref="U5", tag="U5", dest="NETLIST",
              tool="skidl",
              # MERGED: the ONE logic 5 V (the brain's +5V_AUX folded in, user 2026-11-13): optical
              # 1.8 A + the H743 0.58 + the isolated audio 0.3 + the CH32 side and both arms ~0.45
              # = ~3.1 A, past the 3 A part -- the 4 A sibling. ⚠ THE LMR33640 IS MADE ONLY IN THE
              # DDA HSOIC-8 (SNVSB99C p.3 Device Comparison: ADDA 400 kHz, DDDA 1000 kHz; no RNX).
              # Picked 2026-11-17: LMR33640DDDAR, 1 MHz (LCSC C1852154, 2,358 in stock) -- at 400
              # kHz the inductor would be 2.5x the value. VREF 1.0 V as the LMR33630: the FB
              # divider stands. L1 FXL0630-4R7-M stands too: Isat 9 A > ISC max 6.2 A (p.6), and
              # ripple 5 x (1 - 5/20) / (4.7 uH x 1 MHz) = 0.80 A = 20 % of 4 A at the 20 V worst.
              value="LMR33640DDDAR" if MERGED else BC.U_VALUE,
              description="VSTBY (5-20 V) -> 5 V synchronous buck, %s" % (
                  "1 MHz, 4 A: every logic 5 V on the board (LCSC C1852154)" if MERGED
                  else "1.4 MHz, 3 A (LCSC %s)" % BC.U_LCSC),
              footprint=("Steel:Texas_DDA0008_HSOP-8-1EP_3.9x4.9mm_P1.27mm" if MERGED else BC.U_FP),
              pins=[Pin(num=n, func=P) for n in range(1, 10 if MERGED else 13)])
    buck_vcc = Net("BUCK_VCC")
    if MERGED:
        # SNVSB99C p.4 Table 6-1 (DDA): 1 PGND 2 VIN 3 EN 4 PG 5 FB 6 VCC 7 BOOT 8 SW, the
        # thermal pad = AGND (KiCad pad 9). EN tied to VIN, as the RNX cell had it.
        bgnd += u5[1], u5[9]
        vstby += u5[2], u5[3]
        Net("BUCK_PG_NC").connect(u5[4])
        fb += u5[5]
        buck_vcc += u5[6]
        boot += u5[7]
        sw += u5[8]
    else:
        bgnd += u5[1], u5[11], u5[6]
        vstby += u5[2], u5[10], u5[9]
        sw += u5[3], u5[12]
        boot += u5[4]
        buck_vcc += u5[5]
        fb += u5[7]
        Net("BUCK_PG_NC").connect(u5[8])
    # ── U6: 5 -> 3.3 V for the MCU, the hub and the converters' digital side ─
    u6 = Part(name="LDO_3V3", ref_prefix="U", ref="U6", tag="U6", dest="NETLIST", tool="skidl",
              value="AP2112K-3.3TRG1", description="5 V -> 3V3, AFTER the bead",
              footprint="Package_TO_SOT_SMD:SOT-23-5",
              pins=[Pin(num=i, func=P) for i in range(1, 6)])
    v5 += u6[1], u6[3]        # IN and EN; EN tied on
    gnd += u6[2]
    Net("LDO_NC").connect(u6[4])
    v3v3 += u6[5]

    # ── U7/U8: the two analog buffers ────────────────────────────────────────
    # ⚠ BOTH BUFFERS RUN AT MID-RAIL NOW (2026-09-21). They sit on 0..5 V, and neither
    # signal they carry is: the pickup is AC about 0 V and the DAC's OUTL is GROUND-CENTRED
    # (its charge pump makes the negative rail). Each op-amp input is AC-coupled and biased
    # at VMID = 2.5 V, so the whole waveform fits the rail instead of the bottom half
    # clipping at ground.
    sel, buf = Net("AUDIO_SEL"), Net("BUF_OUT")
    # The ring side's nets, declared together and BEFORE anything reaches for them.
    # They are used across three blocks that do not appear in signal order -- K1 wires
    # pole B, U12 selects, U10 attenuates -- and a net created where it is first
    # mentioned makes that order load-bearing for no reason.
    ring_in = Net("RING_BUF_IN")
    ring_buf = Net("RING_BUF_OUT")
    ring_blocked = Net("RING_BLOCKED")
    ring_gain = Net("RING_GAIN")
    ring_att = Net("RING_ATT")
    dac_r_filt = Net("DAC_R_FILT")
    u7_in, pk_in, vmid = Net("OUT_BUF_IN"), Net("PICKUP_IN"), Net("VMID")
    # TLV9061IDBVR x4 (U7, U8, U9, U11). Pins off TI SBOS839N Table 5-1, SOT-23 column,
    # read 2026-09-30: 1 OUT  2 V-  3 IN+  4 IN-  5 V+. (The SC70 and X2SON columns differ.)
    u7 = Part(name="OPAMP", ref_prefix="U", ref="U7", tag="U7", dest="NETLIST", tool="skidl",
              value="TLV9061IDBVR", description="output buffer -- drives the TS jack",
              footprint="Package_TO_SOT_SMD:SOT-23-5",
              pins=[Pin(num=1, name="OUT", func=P), Pin(num=2, name="V-", func=P),
                    Pin(num=3, name="IN+", func=P), Pin(num=4, name="IN-", func=P),
                    Pin(num=5, name="V+", func=P)])
    buf += u7[1], u7[4]       # unity-gain follower
    agnd += u7[2]
    tip_gain = Net("TIP_GAIN")
    tip_gain += u7[3]         # the pot's W1 wiper -- see U10
    v5 += u7[5]
    # ⚠ U8 IS NEW WITH THE PICKUP, AND IT IS WHAT MAKES ONE COIL FEED TWO THINGS.
    # The ADC and the relay's direct contact both want the pickup, and a magnetic
    # pickup's tone IS its loading -- hang two inputs straight on the coil and you
    # have changed the instrument's sound. One buffer, two taps off its output, so
    # the coil sees a single high impedance whichever mode is selected.
    u8 = Part(name="OPAMP", ref_prefix="U", ref="U8", tag="U8", dest="NETLIST", tool="skidl",
              value="TLV9061IDBVR", description="pickup buffer -- feeds BOTH the "
              "relay's direct contact and the ADC, so the coil sees one load",
              footprint="Package_TO_SOT_SMD:SOT-23-5",
              pins=[Pin(num=1, name="OUT", func=P), Pin(num=2, name="V-", func=P),
                    Pin(num=3, name="IN+", func=P), Pin(num=4, name="IN-", func=P),
                    Pin(num=5, name="V+", func=P)])
    pk_buf += u8[1], u8[4]
    agnd += u8[2]
    pk_in += u8[3]            # the coil through C37, biased at VMID through R8 (1M)
    v5 += u8[5]

    # ── U9: the RING buffer. Third instance of a part already on this board. ─────
    # TLV9061 again rather than a dual: U7 and U8 are already this SKU, so the ring leg
    # adds a line to the reel count and not a new part to buy, place and stock. A dual
    # would have saved one package and cost a SKU, and on a board that already carries
    # two singles that is the wrong way round.
    # ⚠ AND IT MUST BE THE SAME PART FOR AN ELECTRICAL REASON TOO, not just a purchasing
    # one. In balanced mode the tip and ring are a differential pair, and the receiver
    # rejects common-mode noise only as well as the two legs MATCH. Identical amplifier,
    # identical topology, identical 220R series and identical 2.2 uF block is what makes
    # the two legs the same impedance; a different op-amp on the cold leg would be a
    # CMRR fault that measures fine on a bench and hums in a room.
    u9 = Part(name="OPAMP", ref_prefix="U", ref="U9", tag="U9", dest="NETLIST",
              tool="skidl", value="TLV9061IDBVR",
              description="ring buffer -- the TRS cold leg, matched to U7",
              footprint="Package_TO_SOT_SMD:SOT-23-5",
              pins=[Pin(num=1, name="OUT", func=P), Pin(num=2, name="V-", func=P),
                    Pin(num=3, name="IN+", func=P), Pin(num=4, name="IN-", func=P),
                    Pin(num=5, name="V+", func=P)])
    ring_buf += u9[1], u9[4]      # unity-gain follower, exactly as U7
    agnd += u9[2]
    u9_in = Net("RING_BUF_SEL")
    u9_in += u9[3]            # U12 picks what this is: the inverted tip, or the right channel
    v5 += u9[5]

    # ── U11: THE INVERTER. This is what "balanced" actually costs. ─────────────
    # A fourth TLV9061 -- the same SKU as U7, U8 and U9, so the balancing capability adds a
    # line to the reel count and no new part to buy or stock.
    # ⚠ ITS INPUT IS U7's OUTPUT, NOT THE POT WIPER, AND THAT IS THE WHOLE POINT. The two
    # legs of a balanced pair have to carry the same magnitude at EVERY volume setting. A
    # pot wiper's source impedance varies with position -- up to a quarter of the track,
    # 2.5k on a 10k part -- and that impedance sits in series with R26, so an inverter fed
    # from the wiper would have a gain that CHANGES AS THE VOLUME MOVES. Taking `buf`
    # instead puts an op-amp output (milliohms) in front of R26, so the gain is R27/R26 and
    # nothing else, and the cold leg tracks the hot one exactly.
    # ⚠ AND R26/R27 ARE 0.1%, NOT 1%. The receiver's common-mode rejection is set by how
    # well the two legs match: a 1% pair allows 2% of gain error, which is about 34 dB of
    # CMRR, and 0.1% buys roughly 54 dB. That is the difference between a balanced output
    # that measures balanced and one that merely has three contacts. The parts cost cents.
    inv_n, inv_out = Net("INV_IN_N"), Net("INV_OUT")
    u11 = Part(name="OPAMP", ref_prefix="U", ref="U11", tag="U11", dest="NETLIST",
               tool="skidl", value="TLV9061IDBVR",
               description="unity INVERTER -- makes the balanced cold leg in analog, so "
               "balanced works with the DIRECT source too",
               footprint="Package_TO_SOT_SMD:SOT-23-5",
               pins=[Pin(num=1, name="OUT", func=P), Pin(num=2, name="V-", func=P),
                     Pin(num=3, name="IN+", func=P), Pin(num=4, name="IN-", func=P),
                     Pin(num=5, name="V+", func=P)])
    inv_out += u11[1]
    agnd += u11[2]
    vmid += u11[3]            # it inverts ABOUT VMID, which is this board's signal zero
    inv_n += u11[4]
    v5 += u11[5]

    # ── U12: which of the two the ring carries. ONE BIT, and mode 1 needs none. ────
    # ⚠ UNBALANCED MONO IS NOT A SETTING HERE. A TS plug shorts ring to sleeve, so mode 1
    # is selected by the CABLE and this switch can be in either position. That is why three
    # jack modes need one control line and not two.
    # ⚠ THE SWITCH IS ON THE BUFFER'S INPUT, NOT ITS OUTPUT, and that is deliberate: an
    # analog switch's on-resistance varies with signal voltage, so passing CURRENT through
    # one is what turns it into distortion. U9's input draws picoamps, so Ron modulation has
    # nothing to act on.
    # ⚠ TS5A3159, NOT THE SN74LVC1G3157 THAT STOOD HERE (2026-10-04, the level review).
    # The switch runs on 5 V because the audio swings 0..5 V through it, and its control
    # pin is driven by a 3.3 V MCU output. The LVC part's control threshold is 0.7 x VCC
    # (SCES424 p.6): 3.48 V at this rail, ABOVE anything a 3.3 V pin can reach -- it would
    # have worked on most parts on most days. The TS5A3159 is the same SC-70-6 with the
    # same pin for pin function (TI SCDS174 p.3: 1 NO, 2 GND, 3 NC, 4 COM, 5 V+, 6 IN;
    # IN high joins COM to NO) and reads 2.4 V as high at 4.5-5.5 V (p.4). 1 ohm instead
    # of 6, same rail-to-rail signal range. Pin NAMES below are still the LVC part's:
    # B2 = NO, B1 = NC, A = COM, S = IN.
    u12 = Part(name="TS5A3159", ref_prefix="U", ref="U12", tag="U12", dest="NETLIST",
               tool="skidl", value="TS5A3159DCKR",
               description="SPDT analog switch, 2.4 V logic at a 5 V supply (LCSC C46388) "
               "-- ring = inverted tip (balanced) or the right-hand channel (stereo)",
               footprint="Package_TO_SOT_SMD:SOT-363_SC-70-6",
               # ⚠ READ OFF TI'S OWN TABLE 4-1 (SCES424O, rev June 2025), NOT REMEMBERED.
               # It was remembered first, as 1 B1 / 3 A / 4 B2, and ALL THREE SIGNAL PINS
               # WERE WRONG: the real order is 1 B2, 2 GND, 3 B1, 4 A, 5 VCC, 6 S. A route
               # was already running against the wrong netlist when the datasheet arrived.
               # This is the second time in one sitting that this file's rule -- "it is
               # checked here or it is not checked at all" -- has earned its keep, and the
               # first was the MCU pin four lines of comment away.
               pins=[Pin(num=1, name="B2", func=P), Pin(num=2, name="GND", func=P),
                     Pin(num=3, name="B1", func=P), Pin(num=4, name="A", func=P),
                     Pin(num=5, name="VCC", func=P), Pin(num=6, name="S", func=P)])
    # B1 conducts with S LOW and B2 with S HIGH (Table 4-1), which fixes the polarity of
    # JACK_MODE rather than leaving it to firmware to discover: 0 = balanced, 1 = stereo.
    inv_out += u12[3]         # B1, S low  -- balanced: the inverted tip
    agnd += u12[2]
    ring_gain += u12[1]       # B2, S high -- stereo: pole B's signal, after P1
    u9_in += u12[4]           # A: the common, into U9
    v5 += u12[5]
    jack_mode += u12[6]
    # ✅ AND THE PART IS RIGHT FOR THE JOB, from the same datasheet: "Audio signal
    # routing" is a listed application, Ron is ~6 ohm, and it is rail-to-rail on signals up
    # to VCC -- which matters because this board's audio is VMID-centred and swings most of
    # 0..5 V, so a switch that only passed a logic-level window would clip the loud half.

    # ── U10: THE GAIN, AND IT IS AN ATTENUATOR IN FRONT OF THE BUFFERS ─────────
    # AD8402ARZ10: dual 10k digital pot, SPI, 256 steps, SOIC-14, 2.7 to 5.5 V. Pinout off
    # Analog Devices AD8400/AD8402/AD8403 Rev. C (the order review read the current Rev. E
    # and found the pinout and logic levels the same), the pin configuration drawing and the pin
    # function table, which agree (read 2026-10-08):
    #   1 AGND  2 B2  3 A2  4 W2  5 DGND  6 SHDN  7 CS
    #   8 SDI   9 CLK 10 RS 11 VDD 12 W1  13 A1  14 B1
    # ⚠ WHY A POT AND NOT A GAIN THE Pi APPLIES IN SOFTWARE: BECAUSE OF MODE 1.
    # The user asked for gain control in the DIRECT mode -- the one whose whole point is
    # that the pickup reaches the jack without the Pi in the path. A software gain is by
    # definition unavailable there. This is an ANALOG attenuator, so it works in every
    # mode including the one with no firmware running, and it adds ZERO samples of
    # latency because there is no sample: it is a resistor divider that a wiper moves.
    # ⚠ AND IT SITS BEFORE THE BUFFER, WHICH IS THE WHOLE TRICK. Signal -> wiper ->
    # buffer -> jack. Put the pot AFTER the buffer and the jack sees 10k of source
    # impedance that varies with the setting; in front of a unity follower the jack
    # always sees the op-amp. The low end of each track goes to VMID rather than ground
    # because VMID IS the AC ground here (C40 is 10 uF across it) -- and because both
    # ends of the track then sit at the same DC as the wiper, so moving the wiper moves
    # no charge and the volume change does not click.
    # ⚠ 3.3 V LOGIC INTO A 5 V PART, CHECKED RATHER THAN ASSUMED: input-high is 2.4 V at
    # VDD = 5 V, and the MCU drives 3.3 V. It runs off V5 and not V3V3 because
    # the AUDIO has to fit between its rails -- the signal is VMID-centred and swings the
    # full 0..5 V, which a 3.3 V-powered pot would clip against its own substrate diodes.
    # ⚠⚠ WHY THIS PART, AND WHAT IT ASKS OF THE BOARD (user, 2026-10-08). It was chosen on
    # stock: 2,460 at the fab (C578716) where the EEPROM pots of the MCP42x1 family stood
    # under 100. Three things about it are on this board:
    #   1. NO MEMORY. Its latches are
    #      volatile. FIRMWARE: keep the gain in the MCU's flash and write BOTH channels at
    #      boot (and save a moment after the last change, not on every step).
    #   2. NO POWER-ON PRESET OF ITS OWN. The sheet promises midscale only through RS
    #      ("resets to midscale by asserting the RS pin, simplifying initial conditions at
    #      power up"), and Rev. E says outright that without it the wiper "can be at any
    #      random position at power-up" (p. 20, as the order review read it). So RS has a
    #      power-on network, R38 100k to +5V and C62 100 nF to ground: a 10 ms time
    #      constant, RS crossing 0.8 V at 1.7 ms and 2.4 V at 6.5 ms, released at about
    #      5 ms (tRS is 50 ns). With no firmware at all both wipers stand at midscale,
    #      80H, about -6 dB -- which is what the direct mode plays at until the MCU writes.
    #      ⚠ THE NETWORK FIRES ONCE PER CLEAN POWER-UP. A rail that stalls near 3 V (a
    #      bench supply in current limit) lets RS release while CS, at 0.6 x VDD, sits on
    #      its threshold: a stray CS edge then latches zeros into the tip channel, and
    #      raising the limit afterwards does not reset it. A debugger or NRST reset does
    #      not return the pot to midscale either. Only a power cycle does (off 2 s).
    #      FIRMWARE: PA5 high in the output register BEFORE it is made an output; never
    #      a CS pulse without a full word; POT_SCK / POT_SDI driven low early (floating
    #      mid-rail the part draws up to about 5 mA); both channels written 30 ms or more
    #      after +5V; and 00H around a relay release, 100 ms, then the level back
    #      (DIRECT_AC floats while the relay is energised: up to 2.4 V of step).
    #   ⚠ THE TERMINALS LEAVE 0..VDD BY A JUNCTION DROP, BRIEFLY, AND THAT IS ACCEPTED
    #      (order review, 2026-10-08): for milliseconds at switch-on with strings ringing,
    #      at every switch-off (C40 holds VMID while +5V collapses, 1 to 3 mA) and on
    #      clipping. Peaks 6 mA or less against 20 mA pulsed; continuous ratings are 5 mA
    #      at the wiper and 2.1 mA A to B for the 10k part, the board runs 0.31 mA. The
    #      same topology stood with the earlier pot.
    #   3. NO PULL-UPS ON ITS INPUTS. With the MCU erased or in
    #      reset CS would float, and a floating CS with a floating clock loads noise
    #      into the latches. R39 / R40 hold it high: 100k to +5V over 150k to ground is
    #      3.0 V (2.85 to 3.15 over the rail's 5 %), above the part's 2.4 V input-high
    #      and inside the MCU pin's 3.6 V -- PA5 is not a 5 V-tolerant pin, which is why
    #      it is a divider and not a plain pull-up to the pot's own rail. CLK and SDI need
    #      no pull: on this board they are U33's (ISO7740) push-pull outputs, so they never
    #      float, in reset or out of it, and with CS high the part ignores them (corrected
    #      2026-11-30, manual review M7: the text said they float in reset).
    # THE WORD, on three MCU pins (it is 10 bits, two address then
    # eight data, MSB first, clocked on the rising edge and latched when CS rises: a
    # bit-banged write either way), 3.3 V logic into a 5 V part (VIH 2.4 V at 5 V), the
    # terminals' range (0 to VDD) and the sense of the wiper (FFH is the A end, full
    # level). THD 0.003 % at 1 V rms, 1 kHz.
    u10 = Part(name="AD8402ARZ10", ref_prefix="U", ref="U10", tag="U10",
               dest="NETLIST", tool="skidl", value="AD8402ARZ10",
               description="dual 10k SPI digital pot -- the OUTPUT GAIN, analog so it "
               "works in the direct mode too (LCSC C578716). DO NOT SUBSTITUTE: the 10k part "
               "in SOIC-14 (ARZ10); never accept 'do not place' -- without U10 there is no sound "
               "in any mode (fab.PART_NOTES)",
               footprint="Package_SO:SOIC-14_3.9x8.7mm_P1.27mm",
               pins=[Pin(num=n, func=P) for n in range(1, 15)])
    agnd += u10[1], u10[5]    # AGND and DGND: one ground on this board
    v5 += u10[11]
    # SHDN is tied INACTIVE rather than left to float: SHDN low opens the A terminal and
    # puts the wiper on B, which mutes the instrument -- the one failure nobody would
    # debug quickly.
    v5 += u10[6]
    pot_cs += u10[7]
    pot_sdi += u10[8]
    pot_sck += u10[9]
    pot_rs = Net("POT_RS")
    pot_rs += u10[10]
    r38 = _r("R38", "100k", "U10 RS power-on reset to midscale, with C62 (10 ms)")
    v5 += r38[1]
    pot_rs += r38[2]
    r39 = _r("R39", "100k", "POT_CS held high in reset: top of the 3.0 V divider")
    pot_cs += r39[1]
    v5 += r39[2]
    r40 = _r("R40", "150k", "POT_CS held high in reset: bottom of the 3.0 V divider")
    pot_cs += r40[1]
    agnd += r40[2]
    # RDAC 1 = the TIP path, which is BOTH modes' hot leg and therefore the direct path too
    u7_in += u10[13]          # A1: the relay common, AC-coupled and VMID-biased
    tip_gain += u10[12]       # W1 -> U7
    vmid += u10[14]           # B1: AC ground
    # RDAC 2 = the RING path. Same 10k, same code written to both, so the two legs track
    # and a balanced pair stays balanced at every volume setting (channel match 1 %).
    ring_in += u10[3]         # A2: pole B, attenuated, AC-coupled, VMID-biased
    ring_gain += u10[4]       # W2 -> U9
    vmid += u10[2]            # B2

    # ── K1/Q1: direct vs processed. DE-ENERGISED IS DIRECT. ──────────────────
    # With no power, no Pi and no firmware the magnetic pickup reaches the jack
    # through a mechanical contact, so the instrument is still a guitar when
    # everything clever about it is off.
    # ⚠ AND IT IS NOT LATCHING, WHICH CORRECTS ME: I wrote on the optical board
    # that latching was required because "a held coil hums at the audio it is
    # switching". Wrong -- the coil is driven with DC and a static field does not
    # hum. The real cost of holding it is ~30 mA, which this rail has.
    # OMRON G6K-2F-Y-DC5 (LCSC C47190, the tape-and-reel listing fab.py orders; the tube
    # listing C326376 ran down to 44), off Omron's own terminal arrangement (TOP VIEW,
    # datasheet p.6): coil 1 (+) / 8 (-); pole A COM 3, NC 2, NO 4; pole B COM 6, NC 7, NO 5.
    # It replaces an "FRT5-class" part numbered 1..10 with no datasheet behind it -- the
    # FRT5's own maker publishes no pin diagram that could be found, and its SMD variant is
    # not stocked where this board is built. Pole B is spare.
    # BOTH THROWS ARE AC-COUPLED (C38 on the direct side, the DAC is ground-centred already),
    # and the common is held at 0 V by R15 -- so switching between them moves no DC and
    # makes no click.
    coil, direct, dac_att = Net("RELAY_COIL"), Net("DIRECT_AC"), Net("DAC_ATT")
    ring_sel = Net("RING_SEL")   # pole B common: the right-hand signal, whichever source
    k1 = Part(name="G6K-2F-Y", ref_prefix="K", tag="K1", dest="NETLIST", tool="skidl",
              value="G6K-2F-Y-DC5", description="true-bypass select; DE-ENERGISED = DIRECT "
              "(LCSC C47190). DO NOT SUBSTITUTE the listing: the 5 V-coil part as the REEL listing "
              "C47190; the tube listing C326376 is 'Standard only' at the fab",
              footprint=RELAY_FP, pins=[Pin(num=i, func=P) for i in range(1, 9)])
    v5_pre += k1[1]            # the COIL is on the charger side (V5_PRE / GND, Q1); the
    coil += k1[8]              # contacts are in the audio: G6K coil-contact 1.5 kV
    sel += k1[3]
    direct += k1[2]
    dac_att += k1[4]
    # ── POLE B: the right-hand signal, and it costs NOTHING because the pole existed ──
    # Pole A answers "what does the TIP carry"; pole B answers the same question for the
    # RING, off the same coil and therefore always in agreement with it. NC is direct and
    # NO is processed on both poles, so:
    #     direct   -> pole B carries the PICKUP, the same signal as the tip. That IS
    #                 "stereo + direct duplicates the mono pickup across both channels",
    #                 and it needs no control of its own.
    #     processed-> pole B carries the DAC's RIGHT channel, which the Pi is free to make
    #                 genuinely different from the left.
    # ⚠ BOTH NC CONTACTS SHARE ONE NET AND ONE COUPLING CAP. k1[7] joins `direct`, which
    # C38 already feeds from the pickup buffer -- the two poles want the identical signal,
    # so a second cap would only add a second high-pass corner to mismatch against the
    # first. U8 buffers the coil precisely so it can be tapped more than once.
    direct += k1[7]
    ring_att += k1[5]
    ring_sel += k1[6]
    # AO3400A SOT-23: 1 G  2 S  3 D -- AOS datasheet rev 3 p.1 package drawing (D alone on
    # its side, G at the pin-1 dot), read 2026-09-30. K1 re-read the same day off Omron's
    # G6K-2F-Y terminal diagram (p. B-83): matches the list above, contact for contact.
    q1 = Part(name="Q_NMOS", ref_prefix="Q", ref="Q1", tag="Q1", dest="NETLIST", tool="skidl",
              value="AO3400A", description="relay coil driver (LCSC C20917)",
              footprint="Package_TO_SOT_SMD:SOT-23",
              pins=[Pin(num=1, name="G", func=P), Pin(num=2, name="S", func=P),
                    Pin(num=3, name="D", func=P)])
    gnd += q1[2]
    coil += q1[3]

    # ── L1 / FB1: the buck's output, and the ONE place the rails join ────────
    l1 = Part(name="L", ref_prefix="L", ref="L1", tag="L1", dest="NETLIST", tool="skidl",
              # ⚠ A PART, CHOSEN FOR SATURATION AT THE IC'S LIMIT (2026-10-05). TI SNVSA24
              # 9.2.2.2: "Using a rating near 1.6 A will enable the LMR16006 to current
              # limit without saturating the inductor. This is preferable to the LMR16006
              # going into thermal shutdown mode and the possibility of damaging the
              # inductor if the output is shorted". The limit is 1.2 A typical, 1.7 max.
              # APV PNR3015 (its sheet, 2023-12; guaranteed / typical, 30 % drop):
              #   47 uH  0.65 / 0.88 A saturation, 0.45 / 0.58 A rms   <- what was here
              #   22 uH  1.15 / 1.40,  0.75 / 0.90
              #   15 uH  1.40 / 1.80,  1.00 / 1.20                     <- this
              #   10 uH  1.50 / 2.00,  1.50 / 2.00 (10,880 in stock: the alternate)
              # 15 uH is the largest value whose GUARANTEED saturation clears the typical
              # limit, and its typical clears the maximum. Same series, same land.
              # Ripple 5 x (1 - 5 / 24) / (15 uH x 700 kHz) = 0.38 A, so the 0.257 A worst
              # load peaks at 0.45 A. LCSC C19634062, 3 x 3 x 1.5.
              # MERGED: L1 carries every logic 5 V (~3.1 A, voltage_check FAIL on the 3 A
              # SWPA5040). Changjiang FXL0630-4R7-M, 4.7 uH (TI's value at 1.4 MHz, as the
              # cell), 6 A rated / 9 A saturation, 33 mohm, 6.45 x 6.6 x 2.8 (JLC listing
              # C167220, 149k stock; read which figure is Isat on cjiang's sheet). The 5.4 x
              # 5.2 FXL0530 saturates at 5 A -- not above the LMR33640's low-side limit, which
              # TI's rule (SNVSAN3F 9.2.2.4, the cell's) asks the inductor to clear.
              value="PNR3015-150M" if REV == 1 else ("FXL0630-4R7-M" if MERGED else BC.L1_VALUE),
              description=("15 uH buck output inductor, Isat 1.4 A, SHIELDED -- it sits on "
                           "the same board as a magnetic pickup's preamp"
                           if REV == 1 else (
                               "buck output inductor, 4.7 uH +-20 % shielded molded, 6 A / 9 A, "
                               "33 mohm, 6.45 x 6.6 x 2.8 (LCSC C167220). DO NOT SUBSTITUTE: Isat "
                               "7.5 / 9.0 A and the 30 V working voltage (cjiang p.14)"
                               if MERGED else BC.L1_DESC)),
              # APV's own land (its sheet's a 1.0, b 1.1, c 2.7): pads 1.1 x 2.7 with 1.0
              # between them. The Taiyo Yuden NR-30xx land this used is 0.8 x 2.7 with 1.4,
              # which left the part's 0.9 mm terminals 0.25 mm short of pad on each inner side
              footprint="Steel:L_APV_PNR3015" if REV == 1 else (
                  "Inductor_SMD:L_Changjiang_FXL0630" if MERGED else BC.L1_FP),
              pins=[Pin(num=1, func=P), Pin(num=2, func=P)])
    sw += l1[1]
    v5_pre += l1[2]
    # ⚠ V5_PRE BECOMES +5V THROUGH A BEAD, NOT A WIRE. The buck's return stays on
    # PWR_GND and the board's 5 V rides the signal ground; the bead is where the two
    # domains meet, deliberately and in one identifiable place. Route it as the
    # single crossing it is -- if copper joins the rails anywhere else, this part
    # is decoration.
    # ⚠ "FB1" IS A 2R2 RESISTOR NOW, ON THE BEAD'S PADS (manual review M17, 2026-11-30). The bead
    # (BLM18KG601, ~1.5 uH at low frequency, 0.15 ohm) and C162 made an undamped LC at U31's input:
    # Q about 9 at ~170 kHz with 1 uF, still about 3.6 at ~60 kHz with C162's 10 uF -- where U30's
    # switching ripple can sit and the LP2985 rejects little. 2R2 with C162 is an RC (corner about
    # 16 kHz at 4.5 uF under bias) that cannot ring; 0.26 V and 32 mW at U30's 0.12 A, and U31 keeps
    # over 3 V of headroom. The ref stays FB1 so the seat and the copper do.
    fb1 = _r("FB1", "2R2", "isolated 9 V filter with C162: RC, no resonance (was a ferrite bead; "
             "LCSC C22939, 0603 100 mW, 32 mW here)", "Resistor_SMD:R_0603_1608Metric")
    # NOW THE ISOLATED SUPPLY'S FILTER: U30's raw 9 V -> FB1 -> U31 (the audio's 5 V LDO)
    iso9_raw, iso9 = Net("ISO9_RAW"), Net("ISO9")
    iso9_raw += fb1[1]
    iso9 += fb1[2]
    v5_iso = v5_pre
    if MERGED:
        # U42: THE AUDIO'S ISOLATED SUPPLY OFF IN FLASH MODE (M43: the PC's port carries the
        # flash, and U30 is always-on -- ~0.1 A idle at 5 V, ~0.25 A loaded, whatever U1's
        # image does with the audio). ON is pulled up and U41 pulls it low in flash mode.
        # TI SLVSD76C Pin Functions, DBV: 1 VIN, 2 GND, 3 ON (1.0 V VIH; do not float), 4 CT
        # (may float), 5 QOD (floating: no discharge), 6 VOUT. 2 A, 0.25 A here.
        v5_iso = Net("V5_ISO")
        v5_iso.drive = Pin.drives.POWER
        iso_on = Net("ISO_ON")
        u42 = _fix("U42", "TPS22918DBVR", "U30's 5 V switch: off in flash mode (LCSC C131941)",
                   "Package_TO_SOT_SMD:SOT-23-6", range(1, 7))
        v5_pre += u42[1]
        gnd += u42[2]
        iso_on += u42[3]
        Net("U42_NC_CT").connect(u42[4])
        Net("U42_NC_QOD").connect(u42[5])
        v5_iso += u42[6]
        _res("R47", "10k", "U42 ON up to +3V3D: U30 runs unless flash mode", iso_on, v3d)
        _cap("C66", "1uF/10V", "U42 VIN bypass", v5_pre, gnd, C0402)
    _isolation(gnd, agnd, v5_iso, v3d, v3v3, v5, iso9_raw, iso9, io, iso)

    # ── diodes ───────────────────────────────────────────────────────────────
    # 60 V, not 40: its cathode is the switch node, which stands at VIN, and the rail
    # clamp's catalogue point is 38.9 V -- 1.1 V under a 40 V part before any ring.
    if REV == 1:
        d1 = _d("D1", "DSS16", "buck catch diode, 60 V 1 A -- the LMR16006 is ASYNCHRONOUS, so "
                "this is required, not optional", "Diode_SMD:D_SOD-123")
        sw += d1[1]
        pgnd += d1[2]
    # merged board: on J1's side of the choke FL3, as D12 / D13 on J2's (manual review M10, 2026-11-30)
    for tag, net in (("D2", Net.fetch("USBA_DP_J") if MERGED else thru_dp),
                     ("D3", Net.fetch("USBA_DM_J") if MERGED else thru_dm)):
        d = _d(tag, "LESD5L5.0CT1G", "panel USB data-line clamp, 0.5 pF, bidirectional "
               "(LCSC C5274293) -- J1 is the port a stranger plugs into")
        net += d[1]
        if MERGED:
            Net.fetch("PA_GND_J").connect(d[2])     # the receptacle's ground, as D12 / D13 on J2
        else:
            gnd += d[2]
    # ⚠ PAD 1 IS THE CATHODE AND IT GOES TO +5V (2026-10-04). It was drawn the other way
    # round -- cathode on the FET's drain, anode on the rail -- which is a diode forward
    # across the supply every time the relay is switched on: 5 V through a 150 mA diode
    # into a FET that is fully enhanced. Nothing in the build could see it (two nets, two
    # pads, either way round routes clean); the manual polarity review did.
    d4 = _d("D4", "1N4148WT", "coil flyback, cathode to V5_PRE (LCSC C917006) -- the coil is "
            "an inductor and the FET is not")
    v5_pre += d4[1]
    coil += d4[2]
    # D5 IS THE PHANTOM GUARD'S CLAMP and it sits INSIDE the DC block: a blocking
    # capacitor stops the 48 V but passes the insertion edge straight through.
    blocked = Net("OUT_BLOCKED")
    # TPD1E10B06, NOT ESD5B5.0 (lead, 2026-11-14): the node swings to +5V_A's top, 5.12 V,
    # over the ESD5B5.0's 5.0 V stand-off. TI SLLSEB1G: 5.5 V stand-off, 6 V minimum
    # breakdown, 10 V at 1 A, 12 pF -- sold for audio lines. What it protects survives it:
    # the phantom edge comes through 6.81k (48 V: 7 mA at most), and U7 behind R9 takes it
    # on an output rated for a continuous short (SBOS839N 6.1)
    d5 = _d("D5", "TPD1E10B06DYARQ1", "bidirectional 5.5 V TVS, 12 pF (TI, LCSC C3013901): "
            "catches the insertion edge C1 passes through. The node idles at VMID and swings "
            "0..5.12 V, inside its 5.5 V stand-off. DO NOT SUBSTITUTE: 5.5 V stand-off, "
            "bidirectional (the phantom guard)")
    blocked += d5[1]
    agnd += d5[2]
    # ⚠ D7 IS NOT OPTIONAL, AND FINDING THAT OUT IS THE REASON THE RING TOOK MORE THAN
    # A BUFFER. On a TRS-to-XLR cable the RING IS PIN 3, and a desk with phantom power on
    # puts +48 V down pin 3 through 6.81k exactly as it does down pin 2. The tip has been
    # guarded since this board was drawn -- R9, C1 and D5 -- and a ring added without the
    # same three parts would be a brand-new 48 V path onto a brand-new op-amp. So the cold
    # leg is a part-for-part mirror of the hot one, which the matching argument at U9 wants
    # anyway: R20 for R9, D7 for D5, C41 for C1, R21 for R10.
    d7 = _d("D7", "TPD1E10B06DYARQ1", "RING phantom-guard clamp -- the mirror of D5. A TRS "
            "plug's ring lands on XLR pin 3, which carries +48 V through 6.81k just like "
            "pin 2, and C41 blocks the DC but passes the insertion edge. DO NOT SUBSTITUTE: 5.5 V "
            "stand-off, bidirectional (the phantom guard)")
    ring_blocked += d7[1]
    agnd += d7[2]
    # ⚠ A 24 V CLAMP, AND THE 1.5 kW ONE (motor_ctrl.py's D8 has the table). It breaks
    # down at 26.7 to 29.5 V and its voltage then rises with the current it is handed, to
    # 38.9 V at its rated pulse -- and that pulse is 10.3 A for an SMAJ, 38.6 A for this
    # SMCJ. Behind it are the optical board's LMR33630 (36 V operating, 38 V absolute),
    # which has no clamp of its own, and both bucks' switch nodes; the SMCJ reaches 36 V at
    # 26.7 A of surge and 38 V at 34.9 A, where the SMAJ did at 7.1 and 9.3 A -- under what
    # a brick limiting at 150 % can hand it. The brick is 24 V +-3 % (24.72 V), two volts
    # under the lowest breakdown. If the brick ever sat at its over-voltage threshold
    # (105 to 135 %: 25.2 to 32.4 V) instead of tripping, this part would conduct
    # continuously and fail SHORT, which hiccups the supply: a brick fault ends as a dead
    # rail, not as 32 V on everything.


    # ── R2's relay, jack-mode, input and buck passives (output_panel's resistor list) ─────
    _res("R5", "100R", "relay gate series", relay, q1[1])
    _res("R36", "100k", "relay gate pull-down -- off through reset", q1[1], gnd)
    _res("R37", "100k", "JACK_MODE pull-down -- balanced through reset: on the MCU side, "
         "where the pin floats; U34 is the F part, LOW on an open input", io["JACK_MODE"], gnd)
    _res("R8", "1M", "pickup input bias to VMID -- and the LOAD the pickup sees, which "
         "sets its tone: 1M is a typical amplifier input", pk_in, vmid)
    _res("R9", "220R", "output series -- bounds a phantom-power fault and C1's inrush",
         buf, blocked)
    _res("R10", "100k", "output bleed -- stops the DC block thumping on unplug", outp, agnd)
    # LMR33630: VFB 1.0 V, so 100k / 24k9 is 5.02 V, as R2 and the optical board's U13
    _res("R11", "100k", "buck feedback divider, top", v5_pre, fb)
    _res("R12", "24k9 1%", "buck feedback divider, bottom", fb, bgnd)
    _cap("C1", "2.2uF/100V", "OUTPUT DC BLOCK -- the phantom guard, see above. DO NOT SUBSTITUTE: "
         "the 100 V rating (48 V phantom)", blocked, outp,
         C1210)
    _cap("C2", "10uF/50V", "buck input bulk (VSTBY, 5-20 V) -- 1206 for the DC-bias "
         "derating", vstby, bgnd, C1206)
    # U5's CHF IS 2 x 100 nF, NOT ONE 220 nF, BY DECISION (manual review M4 / M7, 2026-11-30). TI
    # asks a small-case 220 nF at VIN / PGND (ZHCSKF5C p.22); C3 + C18 are 2 x 100 nF 50 V 0402 at
    # the pins (1.9 / 3.2 mm), 200 nF nominal and two parts' inductance in parallel.
    # (C3's description names no ref on purpose: place_intent.auto_decaps reads a capacitor's
    # description for the part it serves.)
    _cap("C3", "100nF/50V", "buck input HF bypass; one of the two 100 nF fitted where TI names "
         "one 220 nF (ZHCSKF5C p.22): accepted, M4 2026-11-30", vstby, bgnd)
    _cap("C17", "10uF/50V", "buck input bulk, the second (U5.2 VIN)", vstby, bgnd, C1206)
    _cap("C18", "100nF/50V", "buck input HF bypass, the second (U5.2 VIN / U5.1 PGND)", vstby, bgnd)
    _cap("C63", "1uF/25V", "buck VCC bypass", buck_vcc, bgnd)
    _cap("C4", "100nF/50V", "buck bootstrap", boot, sw)
    for tag in ("C5", "C6", "C64"):
        # 1206 25 V (manual review M4 / M15, 2026-11-30): three 0805 read ~33 uF at 5 V bias
        # against the ~40 uF the LMR33640's stability section asks for
        _cap(tag, "22uF/25V", "5 V bulk at L1, BUCK SIDE of the bead", v5_pre, bgnd, C1206)
    _cap("C65", "100nF/50V", "U5 buck output HF bypass, at L1", v5_pre, bgnd)
    if not MERGED:                     # merged: one ground, no star tie
        _res("R60", "0R", "ground tie, PWR_GND to GND -- the instrument's star point. 1206: it "
             "carries the buck's input current home (<= ~1.3 A on a 5 V contract)",
             pgnd, gnd, "Resistor_SMD:R_1206_3216Metric")   # GND: AGND is isolated
    for tag, val, net, ref, desc in (
            ("C7", "10uF", v5, agnd, "5 V audio bulk, at U31 VOUT (the rail's source)"),
            ("C8", "100nF", v5, agnd, "5 V audio HF bypass, at U31 VOUT"),
            ("C9", "10uF", v3v3, gnd, "3V3 (converters) bulk"),
            ("C58", "1uF", v5, gnd, "U6 LDO input -- AP2112 asks for 1 uF at IN"),
            ("C59", "100nF", v5, agnd, "U8 bypass"),
            ("C60", "100nF", v5, agnd, "U7 bypass"),
            ("C13", "100nF", v5, agnd, "ADC analog bypass, at U2 VCC"),
            ("C14", "100nF", v3v3, agnd, "DAC AVDD bypass -- 3V3, never 5 V (abs max 3.9)")):
        _cap(tag, val, desc, net, ref, C0805 if val == "10uF" else C0402)

    # ── J10: THE BRAIN BOARD'S POWER -- AND THE BOOST IS THERE, NOT HERE (2026-11-12) ───────
    # The first draft carried R2-6's LM5122 boost on this board, and the board came out at
    # 0.70 courtyard fill against 0.41-0.47 for the dense boards that route at the bar
    # (output_panel 0.47, motor_ctrl 0.41): it would not have routed. The boost was ~1000 mm2
    # of it -- a 17 mm inductor, two 10 mm polymers, twelve 1210s, the controller, two power
    # FETs -- and EVERY watt it makes is spent on the brain board (ten motors, the CM5, the
    # lights). It is also a 15 A-peak, 250 kHz switcher, and this is the board with the
    # magnetic pickup's preamp on it. So it moved to the brain board with the 24 V switch,
    # and this board hands over the chargers' OR-ed 5-20 V, measured, plus four logic ways
    # (harness.BRAIN_SIGNAL): BRAIN_EN and LOW_PWR out, PWR_BTN and BRAIN_PG back.
    #   BRAIN_EN low (reset, R94) -> the brain board's boost and 24 V stay off, so nothing
    #     big starts until this MCU has read both chargers and accepted a contract.
    #   LOW_PWR high              -> MINIMAL mode: the brain board leaves the CM5 off
    #     (R2-6). A wire, so it works with the CM5 down -- which USB could not.
    #   PWR_BTN                   -> the power button, read on the brain board (the UI
    #     station hangs beside it now) and passed here, so "off" can quiet this board too.
    #   BRAIN_PG                  -> the brain board's 24 V is good.
    # ⚠ THE POWER IS ON TWO 6-WAY XH LEADS IN PARALLEL, J10 + J12, SIZED FROM THE WORST CASE
    # (lead, 2026-11-13). PD caps CURRENT, not power (3 A below 20 V; 5 A only at 20 V on a
    # 5 A cable), so a lower voltage never means more amps; but two ports at the SAME voltage
    # share through the ideal diodes: 6.5 A from two 65 W chargers, up to 10 A from two 5 A
    # contracts. At <= 2.5 A a way that is 4 VIN + 4 GND ways: two VIN and two GND on each
    # of two 6-way XH leads (harness.BRAIN_POWER; the first cut had ONE VIN way a lead), 22 AWG -- the two-gauge rule (user, 11-01) allows no other wire, so a
    # VH 2-way on 18 AWG tried first was reverted. Firmware also keeps ONE port carrying (the
    # other asked for a lower voltage, so its diode blocks): one charger is <= 5 A, 1.25 A a
    # way. A missing lead is SENSED on way 3 (below), so the double fault -- one lead out,
    # two 5 A chargers sharing, 5 A a way -- is caught by firmware, not an install note.
    # ⚠ AND THE COPPER: J1/J2 -> Q4..Q7 -> R112 -> J10/J12 is a 10 A path, pour it, do not trace it.
    # ⚠ INRUSH IS THE BRAIN BOARD'S TO LIMIT: VIN reaches its input the moment a port's
    # switch closes, so its boost input sits behind a soft-start switch gated by BRAIN_EN.
    vin_brain = Net("VIN_BRAIN")
    vin_brain.drive = Pin.drives.POWER
    link = {"GND": gnd}
    for k in ("BRAIN_EN", "LOW_PWR", "PWR_BTN", "BRAIN_PG"):
        link[k] = Net("LINK_" + k)
    if MERGED:
        # THE BRAIN, BUILT ON THIS BOARD (user, 2026-11-13: "the brain board becomes the brain
        # board"). On PWR_GND -- the ground its leads landed on (J10/J12 ways 2/5), so the 24 V
        # boost's and the motors' return currents reach the chargers without crossing GND, and
        # the R60 star stays the one place the two meet. Its parts are renumbered +200 (U1 ->
        # U201) so the two circuits' refs never meet.
        import brain as BR
        from builtins import default_circuit
        svc = _service_port(gnd, pgnd, v3d, v5_pre, vstby, vin, io, Net.fetch("GADS_DP"),
                            Net.fetch("GADS_DM"), flash_mode, iso_on)     # U46's 2D leg
        before = {id(pt) for pt in _circuit_parts()}
        ours = {n.name for n in default_circuit.nets}
        nets0 = {id(n) for n in default_circuit.nets}
        mg = {"gnd": pgnd, "vin": vin_brain, "v5a": v5_pre, "flash": flash_mode, "hub": True}
        if FOLD:
            mg["v33"] = v3d
            mg["mcu"] = dict({k: io[k] for k in FOLD_IO}, NRST=nrst, BOOT0=boot0,
                             SWDIO=swdio, SWCLK=swclk)
        bn = BR.brain(mg)
        # the brain's own nets that share a name with this board's (its CH32's NRST, OSC_IN,
        # SWDIO ... beside the H743's) get a B_ prefix: two nets, two names
        # a trailing number is skidl's collision suffix (NRST1) UNLESS brain.py itself wrote
        # that name (SW5, FB5: its U5 buck's) -- read from its Net("...") literals
        import re as _re2
        declared = set(_re2.findall(r'Net\("([^"%]+)"\)', open(BR.__file__, encoding="utf-8").read()))
        for n in list(default_circuit.nets):
            if id(n) in nets0 or (n.name in declared and n.name not in ours):
                continue
            if n.name.rstrip("0123456789") in ours | {x + "_" for x in ours}:
                base = n.name
                while base and base[-1].isdigit() and base[:-1] in ours:
                    base = base[:-1]
                if base in ours:
                    n.name = "B_" + base
        _renumber([pt for pt in _circuit_parts() if id(pt) not in before], 200)
        for k in ("BRAIN_EN", "LOW_PWR", "PWR_BTN", "BRAIN_PG"):
            link[k] += bn["link"][k]
        gad_dp += bn["gadget"][0]
        gad_dm += bn["gadget"][1]
        io["MCU_DP"] += bn["oblink"][0]
        io["MCU_DM"] += bn["oblink"][1]
        _hub(gnd, v3d, bn["hubu"], bn["flash_lane"], svc["hub2"], (io["MCU2_DP"], io["MCU2_DM"]))
        for k, pu in (("PWR_LEAD1_N", "R120"), ("PWR_LEAD2_N", "R122")):
            _res(pu, "10k", "%s: no lead any more (merged) -- held HIGH, firmware ignores it" % k,
                 io[k], v3d)
    else:
        j10 = Part(name="S6B-XH-SM4-TB", ref_prefix="J", ref="J10", tag="J10", dest="NETLIST",
                   tool="skidl", value="S6B-XH-SM4-TB",
                   description="to the brain board: the chargers' 5-20 V, lead 1 of 2 in parallel "
                               "(harness.BRAIN_POWER)",
                   footprint=XH6_FP,
                   pins=[Pin(num=i + 1, name=n, func=P) for i, n in enumerate(harness.BRAIN_POWER)]
                   + [Pin(num="MP", name="MP", func=P)])
        j12 = Part(name="S6B-XH-SM4-TB", ref_prefix="J", ref="J12", tag="J12", dest="NETLIST",
                   tool="skidl", value="S6B-XH-SM4-TB",
                   description="to the brain board: the chargers' 5-20 V, lead 2 of 2 in parallel "
                               "(harness.BRAIN_POWER)",
                   footprint=XH6_FP,
                   pins=[Pin(num=i + 1, name=n, func=P) for i, n in enumerate(harness.BRAIN_POWER)]
                   + [Pin(num="MP", name="MP", func=P)])
        harness.check_ways(harness.BRAIN_POWER, ("VIN",), ("GND", harness.NC), where="J10/J12")
        # WAY 3 IS A PRESENCE LOOP (lead, 2026-11-13): the brain board straps it to GND, so a lead
        # that is in reads LOW. Either one HIGH and firmware caps the input at ONE charger's
        # contract (the other asked for a lower voltage, its diode blocks) or holds BRAIN_EN off --
        # the unplugged-lead double fault, sensed instead of written in INSTALL_NOTES.
        for j, k, ser, pu in ((j10, "PWR_LEAD1_N", "R119", "R120"),
                              (j12, "PWR_LEAD2_N", "R121", "R122")):
            vin_brain += j[1], j[6]
            pgnd += j[2], j[5]
            loop = Net("%s_LOOP" % j.ref)
            loop += j[3]
            Net("%s_NC_4" % j.ref).connect(j[4])
            _res(ser, "1k", "%s presence loop in from the cable" % j.ref, loop, io[k])
            _res(pu, "10k", "%s presence pull-up: HIGH = lead missing" % j.ref, io[k], v3d)
        j11 = Part(name="S6B-PH-SM4-TB", ref_prefix="J", ref="J11", tag="J11", dest="NETLIST",
                   tool="skidl", value="S6B-PH-SM4-TB",
                   description="to the brain board: enable, low-power mode out; button, "
                               "power-good in (harness.BRAIN_SIGNAL)",
                   footprint=PH6_FP,
                   pins=[Pin(num=i + 1, name=n, func=P) for i, n in enumerate(harness.BRAIN_SIGNAL)]
                   + [Pin(num="MP", name="MP", func=P)])
        for i, w in enumerate(harness.BRAIN_SIGNAL):
            link[w] += j11[i + 1]
    if FOLD:
        # one board, one MCU: no cable to bound, so the link lines are the MCU's own nets; the
        # brain section's R252 / R261 are the pull-downs, R117 the button's pull-up
        for k in ("BRAIN_EN", "LOW_PWR", "PWR_BTN"):
            io[k] += link[k]
        _res("R117", "10k", "PWR_BTN pull-up: Q212 drives it open-drain", io["PWR_BTN"], v3d)
    else:
        for k, ref in (("BRAIN_EN", "R113"), ("LOW_PWR", "R114")):
            _res(ref, "1k", "%s out to the cable -- bounds a short on 300 mm of wire" % k,
                 io[k], link[k])
        for k, ref, pu in (("PWR_BTN", "R115", "R117"), ("BRAIN_PG", "R116", "R118")):
            _res(ref, "1k", "%s in from the cable" % k, link[k], io[k])
            _res(pu, "10k", "%s pull-up: the brain board drives it open-drain" % k, io[k], v3d)
        _res("R94", "100k", "BRAIN_EN down: the brain board stays off through reset",
             io["BRAIN_EN"], gnd)
        _res("R93", "100k", "LOW_PWR down: full mode unless firmware says otherwise",
             io["LOW_PWR"], gnd)
    if not MERGED:                     # merged: the brain's own inlet clamp (D201) is it
        d = _d("D19", "SMF24A", "VIN_BRAIN clamp at the cable, 200 W (LCSC C169430)",
               "Diode_SMD:D_SOD-123F")
        vin_brain += d[1]
        pgnd += d[2]
    for k in range(2):
        # 35 V ON THE 21 V RAIL = 1.67x, UNDER THE RULE's 2x: ACCEPTED (manual review M4,
        # 2026-11-30). Bulk only -- no regulator's minimum capacitance depends on them -- and
        # 35 V clears the 27.8 V the port clamps (D11 / D15) allow at a live plug.
        _cap("C%d" % (92 + k), "22uF/35V", "VIN_BUS bulk -- the brain board's boost carries "
             "its own input caps. 35 V on the 21 V rail (1.67x) accepted, M4 2026-11-30: bulk "
             "only, no regulator minimum depends on it, 35 V clears the 27.8 V clamp peak",
             vin, pgnd, C1210)
    _cap("C96", "100nF/50V", "VIN_BUS HF bypass", vin, pgnd)
    _cap("C97", "100nF/50V", "VIN_BRAIN HF bypass at J10", vin_brain, pgnd)

    # ── U16: INA226 on VIN_BRAIN -- everything the brain board draws (R2-4 / R2-6) ───────
    # The only current measurement on the board since the HUSB238 (2026-11-30): this is the brain
    # board's share, at the cable, and its ALERT is wired (R2-6: a sag acted on in
    # microseconds, not at the next poll).
    # ⚠ ON I2C1 (PDA), NOT I2C2 (brain manual review M18, 2026-11-29). I2C2 runs over J4 to the
    # optical board's five TLV320ADC3140, whose digital inputs are rated -0.3 to IOVDD + 0.3 V
    # (C882863 7.1): with +5V_OPT off (minimal mode, and through reset) their IOVDD is 0 V, and
    # this INA226 -- the minimal-mode power monitor -- sat on that bus with 4k7 pull-ups to +3V3D:
    # 3.3 V into five dead converters, and a clamped bus the monitor could not be read over. On
    # I2C1 it shares the bus with U13 (0x28; 0x40 here), an STUSB4500, whose I/O pins are rated
    # 6 V absolute (DS12499 table 20) and whose VSYS is on +3V3D, so the chip is powered and off
    # the bus with its port empty. First-board check: with J1 empty and J2 powering the board,
    # I2C1 idles high and both U13 and U16 answer (open_items).
    u16 = _fix("U16", "INA226AIDGSR", "brain-board volts and amps, I2C1 (PDA bus) at 0x40 (LCSC C49851)",
               "Steel:MSOP-10_3x3mm_P0.5mm_Tight", range(1, 11))
    gnd += u16[1], u16[2], u16[7]              # A1, A0 low: 0x40; GND
    io["INA_ALERT_N"] += u16[3]
    io["PDA_SDA"] += u16[4]
    io["PDA_SCL"] += u16[5]
    v3d += u16[6]
    vin_brain += u16[8], u16[9]                # VBUS, IN-: the load side
    vin += u16[10]                             # IN+: the supply side
    # ⚠ 2512, NOT 0805 (output_power finish, 2026-11-13): VIN_BUS and VIN_BRAIN are In2 pours
    # carrying up to 10 A, and an 0805's 1.0 x 1.4 mm lands cannot take the via array that joins
    # a land to them -- the router's single via was the path's choke point (quality A1). The
    # brain's own 4 mohm 2512 (R109) lands take one; 10 A is 40 mV of the INA226's 81.9 and
    # 0.4 W of its 2 W. FIRMWARE: the INA226 calibration is for 4 mohm, not 5.
    _res("R112", "4mR 1W", "brain-board shunt, 4 mohm 2512 (C326588, as brain R109): 10 A is 40 mV "
         "of the INA226's 81.9, 0.4 W", vin, vin_brain, "Resistor_SMD:R_2512_6332Metric")
    _cap("C116", "100nF", "U16 VS bypass", v3d, gnd)
    # I2C2 has NO pull-ups on this board: they belong to the optical board, to its own IOVDD
    # (J4 contract, below), so the bus is at 0 V whenever the converters are unpowered
    _res("R91", "4k7", "INA_ALERT_N pull-up", io["INA_ALERT_N"], v3d)
    # ── the analog rewrite's parts (2026-09-21) ────────────────────────────────
    dac_filt = Net("DAC_FILT")
    for tag, val, a, b, desc, fp in (
            # U2, PCM1808: VREF, VCC and VDD each 0.1 uF + 10 uF (TI 10.1.4 / 8.2 C3-C5);
            # C13 is VCC's 0.1 uF
            ("C19", "100nF", vref, agnd, "ADC VREF", None),
            ("C20", "10uF", vref, agnd, "ADC VREF bulk", C0805),
            ("C21", "10uF", v5, agnd, "ADC VCC bulk", C0805),
            ("C22", "100nF", v3v3, gnd, "ADC VDD", None),
            ("C23", "10uF", v3v3, gnd, "ADC VDD bulk", C0805),
            ("C24", "1uF", pk_buf, adc_in, "ADC input coupling (TI's 1 uF)", C0805),
            # U3, PCM5102A, Figure 33: AVDD / CPVDD / DVDD / LDOO each 0.1 + 10 uF, the charge
            # pump's flying cap and VNEG 2.2 uF each; C14 is AVDD's 0.1 uF
            ("C25", "10uF", v3v3, agnd, "DAC AVDD bulk", C0805),
            ("C26", "100nF", v3v3, gnd, "DAC CPVDD", None),
            ("C27", "10uF", v3v3, gnd, "DAC CPVDD bulk", C0805),
            ("C28", "100nF", v3v3, gnd, "DAC DVDD", None),
            ("C29", "10uF", v3v3, gnd, "DAC DVDD bulk", C0805),
            ("C30", "100nF", ldoo, gnd, "DAC LDOO", None),
            # C31 is the 0402 (6.3 V, on a 1.8 V pin): the 0805 stood in the mouth of the
            # channel the inlet's full current leaves by, and no other site clears both the
            # DAC's pins and the inlet's body
            ("C31", "10uF", ldoo, gnd, "DAC LDOO bulk", None),
            ("C32", "2.2uF", capp, capm, "DAC charge-pump flying cap", C0805),
            ("C33", "2.2uF", vneg, gnd, "DAC VNEG", C0805),
            ("C34", "2.2nF C0G", dac_filt, agnd, "DAC output filter, with R13 "
             "(TI's recommended 470R + 2.2 nF)", None),
            # U4, CH334F: V5 >= 1 uF, VDD33 0.1 + 10 uF (C12 is the 0.1)
            # the buffers
            ("C37", "100nF C0G", pk_hot, pk_in, "pickup input coupling -- 1.6 Hz into R8's "
             "1M. C0G: a coupling cap in the coil's own path must not have a voltage "
             "coefficient. DO NOT SUBSTITUTE: C0G (no microphonics, no bias shift)",
             "Capacitor_SMD:C_1206_3216Metric"),
            # 10 uF, not 1 (pre-order review, 2026-10-06): 1 uF into 10 k is 16 Hz, which
            # is 0.26 dB down and 14 degrees of lead at the low C (65 Hz) on THIS throw only
            # -- the relay's other throw is the DAC, flat to DC, so switching sources moved
            # the bass. 1.6 Hz moves nothing audible, and a class-II part with almost no
            # signal across it has no voltage coefficient to distort with.
            ("C38", "10uF", pk_buf, direct, "direct-path coupling to the relay -- 1.6 Hz into "
             "R15's 10k, flat through the lowest string (C2, 65 Hz)", C0805),
            ("C39", "10uF", sel, u7_in, "output buffer input coupling: 10 uF, 1.75 Hz into R16 || U10's 10k track "
             "(1 uF read 17.5 Hz, -0.3 dB at 65 Hz: manual review M7, 2026-11-30)", C0805),
            ("C40", "10uF", vmid, agnd, "VMID reservoir", C0805),
            # ── the RING leg ─────────────────────────────────────────
            ("C41", "2.2uF/100V", ring_blocked, ringp, "RING DC BLOCK -- C1's mirror, and a "
             "safety part for the same reason: 100 V is the RATING, because it sits charged "
             "to 48 V for the duration of a phantom fault. DO NOT SUBSTITUTE: the 100 V rating",
             "Capacitor_SMD:C_1210_3225Metric"),
            ("C42", "10uF", ring_sel, ring_in, "ring path coupling, off K1 POLE B -- "
             "C39's mirror on the other pole", C0805),
            ("C43", "100nF", v5, agnd, "U9 bypass", None),
            # AD8402 Rev. E (Table 8 p.12: pin 11 VDD, the only supply pin) states no decoupling
            # value anywhere in its 32 pages: 100 nF at the pin by convention
            ("C44", "100nF", v5, agnd, "U10 VDD bypass -- ADI gives no value; 100 nF by "
             "convention. The pot's supply is also the reference its wiper divides, so it gets "
             "its own", None),
            ("C62", "100nF", pot_rs, agnd, "U10 RS power-on reset, with R38: holds RS low "
             "for about 5 ms after the rail stands (10 ms time constant), so both wipers start at midscale", None),
            ("C45", "2.2nF C0G", dac_r_filt, agnd, "DAC right output filter, with R23 -- "
             "C34's mirror", None),
            ("C46", "100nF", v5, agnd, "U11 bypass", None),
            ("C47", "100nF", v5, agnd, "U12 bypass", None)):
        c = _c(tag, val, desc, fp) if fp else _c(tag, val, desc)
        a += c[1]
        b += c[2]
    for tag, val, a, b, desc in (
            ("R13", "470R", proc, dac_filt, "DAC output filter, with C34"),
            ("R14", "10k", dac_filt, dac_att, "DAC -6 dB with R15: 2.1 Vrms (5.9 Vpp) is "
             "more than a 5 V rail carries; 1.86 Vpp after this (x 0.313 with the load on the "
             "node)"),
            ("R15", "10k", sel, agnd, "relay common to 0 V -- no DC step when it switches"),
            ("R16", "100k", u7_in, vmid, "output buffer bias to VMID"),
            ("R17", "100k", v5, vmid, "VMID divider, top"),
            ("R18", "100k", vmid, agnd, "VMID divider, bottom"),
            # ── the RING leg: every one of these is the mirror of a TIP part ─────────
            ("R20", "220R", ring_buf, ring_blocked, "ring output series -- R9's mirror, and "
             "the part that makes a TS PLUG SAFE: it shorts ring to sleeve, so this resistor "
             "is what the ring buffer drives in mode 1"),
            ("R21", "100k", ringp, agnd, "ring output bleed -- R10's mirror"),
            ("R22", "100k", ring_in, vmid, "ring buffer bias to VMID -- R16's mirror"),
            ("R23", "470R", proc_r, dac_r_filt, "DAC right output filter, with C45 -- R13's "
             "mirror. The right channel needs TI's filter for the same reason the left does"),
            ("R24", "10k", dac_r_filt, ring_att, "DAC right -6 dB with R28 -- R14's mirror. "
             "2.1 Vrms is more than a 5 V rail carries on EITHER channel"),
            ("R25", "1M", ring_att, agnd, "holds the node at 0 V so nothing steps when the DAC "
             "starts. 1M, not 10k (2026-12-04): R28 on pole B is already the divider's bottom "
             "as R15 is the left's, and a second 10k here left the right channel 2.5 dB low"),
            ("R26", "10k 0.1%", buf, inv_n, "inverter input -- 0.1% because this pair IS "
             "the balanced output's CMRR (1% would be ~34 dB, 0.1% ~54 dB)"),
            ("R27", "10k 0.1%", inv_n, inv_out, "inverter feedback -- the other half of "
             "that pair, and it must be the SAME tolerance and ideally the same reel"),
            ("R28", "10k", ring_sel, agnd, "pole B common to 0 V -- R15's mirror, so the "
             "ring throw makes no DC step either")):
        r = _r(tag, val, desc)
        a += r[1]
        b += r[2]
    if MERGED:
        # nets joined across the two circuits keep ONE stable name (skidl picks either side's,
        # and the A16 / quality declarations key on it)
        # (skidl's merge_names honours fixed_name)
        for net in (gad_dp, gad_dm, io["MCU_DP"], io["MCU_DM"], io["MCU2_DP"], io["MCU2_DM"]) + (
                tuple(io[k] for k in ("BRAIN_EN", "LOW_PWR", "PWR_BTN")) if FOLD else ()):
            net.fixed_name = True
    audio, moved = _move_audio_grounds(gnd, agnd)
    print("audio isolated: %d parts, %d ground pins moved to AGND" % (len(audio), moved))


# ── the board ────────────────────────────────────────────────────────────────────────────
# ONE BOARD (user, 2026-11-13: "I want a single brain board"), 120.3 x 100, DROPPED IN AND
# SLID HOME (user, 2026-11-13: "slide in down -z and then over +x"). The board stands in the
# instrument's X-Z plane, its back at y -87.5 (component face -85.9: branner moved it +1.7 so
# UNCLIPPED 3.4 mm THT tails clear the -Y wall's inner face at -91.7 by 0.8) and its parts
# facing +Y. It drops down -Z with the deck off, then slides +X 19 into a pocket fitted to it
# in the +X endplate (branner). USB INSET 1.6 (user, 2026-11-13: "keeping the USB fully on
# the PCB and then having 1.6mm of plastic, so the plug is 1.6mm inset and there is 1.6mm of
# plastic holding the PCB in place"): the board's panel edge stops against a 1.6 wall.
# FLUSH PANEL (user, 2026-11-23, superseding the 1.6 inset): the USB-C shells OVERHANG that
# edge by 1.5 (panel overhang 1.5; the front shell slots' copper stays 0.35 inside the edge,
# over the 0.3 rule; 1.6 would leave 0.25) and pass the 1.6 wall in shell-sized openings, mouths
# 0.15 behind the outer face. J5's stub tip sits 1.55 back on the board (overhang -1.55): its
# shoulder 4.55 back meets a 4.0 clamp wall and the nut head sinks in a 15.6 x 2.15 face
# counterbore, level with the USB mouths. (The 11-13 note had J5's SHOULDER 2.4 back; the
# panel rule places the F.Fab front, the stub tip, so the shoulder was really 5.4 back.)
# Its nut clamps it (src/board_geom.py PANEL; the board edge runs on under it in a slot).
#   +X  FINAL instrument x 0.43 = 2.03 - 1.6 wall
#   -X  final -167.3 (user, 2026-11-19: "it wouldn't be so bad if we had to take the endplate
#       off to replace the brain board ... extend the board all the way to x=-168.1"). It was
#       -150.4, set by the drop-and-slide (dropped at x - 19 it had to clear the anchor
#       screws). With the endplate off for a board swap it drops at its final x and needs no
#       slide. -168.1 was the user's figure, but branner measured the real envelope the same
#       day: M4 axis -172.7, head rim -168.9, and the printed spacer boss (head + 1 bead, the
#       head's seat margin -- it does not shrink) reaches -168.1, so -168.1 had 0.0 to the
#       boss over the whole drop. -167.3 = 0.8 clear: +16.9 mm, +11 % area, for the routing
#       congestion (seeds swung one placement 2..21 unconnected). It grows at the BOARD's +X
#       end; the panel edge and the board origin stay put (X0 / X1 below).
#       (src/direct_bench.py _anchor_screw_at: x -174.2, heads to -170.4, standing off the
#       -Y wall to y -84.7, into the board's band). The UI station is IGNORED for now (user,
#       2026-11-13): its clamp (to x -147) is in the drop path and moves later
#   z   -108.24 .. -8.24 (the bottom edge in a floor groove, the top under the deck)
# SEEN FROM ITS COMPONENT SIDE (+Y, looking -Y) the instrument's +X is on the LEFT, so:
#   board x = -(instrument x + 74.985), board y = instrument z + 58.24
# The PANEL is the board's -X edge: J1, J2 (power + data in), J5 (the jack); J8 (the pickup's
# screws) is on the TOP edge under the open deck; the internal leads (J3, J9 to the CM5,
# J4 the optical ribbon, J10-J12 to the brain) come off the +X end. The parts inside the
# endplate pocket: elec/brain_board.pocket.json (what branner cuts the pocket from).
# NO MOUNT SCREW (user, 2026-11-30: "ideally we don't need any screws because the endplate screwing
# on should hold it in place"): the M4 that was on hold is dropped; the slide-in fit holds the board
# (frame.install below, src/direct_bench._ob_channel).
# THE OUTLINE IS NOT CENTRED ON THE ORIGIN (2026-11-19): X0 the panel edge (instrument 0.43),
# X1 the far end (instrument -167.3). The origin stayed where the 150.83 board's centre was, so
# the frame below and every board coordinate drawn before the widening (the audio corner, the
# service notch, the CM5's holes, J8, the intent's held parts) keep their meaning.
# TRIMMED 1.3 AT THE FAR END (owner 2026-12-10: "minimize it to give just the clearance we need"): X1 was 92.315
# (instrument -167.3), set 2026-11-19 for routing room. On the routed board the strip past the CM5 was 5.32 bare;
# the body's U holds the last 2.4 and wants 4.0 clear of parts (src/direct_bench._ob_channel), so the end is now
# instrument -166.0: the CM5's edge 4.02 from it, J202's courtyard 4.58, D203's 4.64, the nearest track 3.9.
# AND 3.4 MORE THE SAME DAY (owner 2026-12-10: "We are planning on changing the board retention so it slides -x and
# then up +z so we don't want that lip on the -x side" ... "don't worry about plastic just make the board as slim
# as it can go while keeping within the recommended PCB clearance for components"). The end is instrument -162.6.
# What sets it: the MCU_DP track (F.Cu), 0.53 from the edge (the fab asks 0.3 of a routed edge; 0.5 kept). Behind
# it: the CM5's own edge 0.62 inside, D203's courtyard 1.24, J202's pads 1.72, the CM5 holes' rims 2.8.
X0, X1 = -75.415, 87.615
# A SPARE M3 HOLE beside the CM5 (owner 2026-12-10: 'in case we want to use it for mounting ... such that we
# can fit an M3 socket screw head'). Board frame (36.5, 45.5) = KiCad (142.6, 54.5), level with the CM5's
# holes: 3.2 NPTH, copper kept out from under a 5.5 head on both faces. The head's rim is 1.65 from the
# module's edge, 1.75 from the board's, 1.2 from C151; no track or via was within 4.3 mm. Nothing uses it yet.
SPARE_M3 = {"xy": [36.5, 45.5], "d": 3.2, "head_d": 5.5, "head_side": "both",
            "what": "spare M3 mounting hole (socket head cap screw), unused"}
BOARD_W, BOARD_L = X1 - X0, 100.0          # 163.03
XC, ZC = -74.985, -58.24                   # instrument x of board x = 0 (NOT the outline's centre)
XL = 57.315                     # the brain-lead band: the last ~35 mm (the placement intent); where it was before the 1.3 trim
# PWR_GND under the power section: the chargers at the panel end (-X), the buck and the brain
# leads along the bottom
POWER_POLY = [[X0, -50], [X1, -50], [X1, 0], [XL, 0], [XL, -10],
              [-20, -10], [-20, 0], [X0, 0]]
# THE ISOLATED AUDIO CORNER: the panel end's top (J5, J8 above it), AGND's own pour; GND and
# PWR_GND stop MOAT short of it all round, so the barrier is a 1 mm copper-free gap that only
# U30, U32-U34 and K1 straddle. The placement intent's "analog" region is this rectangle.
AUDIO_X1, AUDIO_Y0, MOAT = -14.0, 6.0, 1.0
# ...LESS THE PANEL-SIDE NOTCH (lead 2026-11-17, from the user's look at the mV25 render): the
# corner's bottom-left, between J5 and J1, held no audio part -- the chain packs along the
# barrier and under J5 -- so it was AGND fill that bought nothing while the rest of the board
# routed congested. The isolated region fits its parts: x < AUDIO_NX below y AUDIO_NY is
# handed back to the panel's chargers (the placement's "pd" region). The moat stays ONE closed
# 1 mm gap round the new outline, still crossed only by U30, U32-U34 and K1; J5 stays on the
# panel edge inside it, and the corner nearest the boost (AUDIO_X1, AUDIO_Y0) does not move.
AUDIO_NX, AUDIO_NY = -48.0, 24.0
# THE SERVICE PORT'S NOTCH (user, 2026-11-17). The top edge sits just under the deck, so a plug
# cannot enter there: J7 sits on the floor of a notch, mouth +Z, and the extension's RIGHT-ANGLE
# male end goes in downward, its overmold inside the notch and below the deck, the cable leaving
# out of the board face (+Y) and down to the chassis bottom. Where: the clear stretch of the top
# edge between the H743's crystal / LDO and J205 (user's pick on the mV18 render), x +3..+31 --
# beside J202, so the hub's upstream pair stays short. Width = the overmold's width plus
# clearance, depth = its height above the receptacle mouth plus clearance: PROVISIONAL (a
# typical 90-degree USB-C overmold, ~12 x 9 above the mouth) until the chosen cable's drawing
# is read. The +X edge was looked at first and is full: the CM5 to y -6, the boost's hot loop below.
SVC_NOTCH_X, SVC_NOTCH_W, SVC_NOTCH_D = 17.0, 15.0, 11.0
# THE UI CLAMP NOTCH (lead / branner gate, 2026-11-19): the widened board's top corner at the +X
# end met ui_panel.clamp's -Y bar, which in the build (direct_bench shifts the UI station ~14.9
# +Y) ends at instrument x -166.55, y down to -89.2, z -15.9..-12.7 -- the bar only; branner
# measured every other ui_* part >= 3 mm from the CM5, its plugs and this board. The board gives
# way: its top edge drops to z -16.4 (0.5 under the bar) from instrument -166.0 (bar end + 0.55)
# to the +X end, ~1.3 x 8.2 off the corner. (A larger notch and a CM5 move came from reading
# ui_panel's standalone frame; reverted the same day.)
UIC_NOTCH_X0, UIC_NOTCH_Y0 = round(166.0 + XC, 3), round(-16.4 - ZC, 3)   # board x (91.015), y (41.84)
AUDIO_POLY = [[X0, AUDIO_NY], [AUDIO_NX, AUDIO_NY], [AUDIO_NX, AUDIO_Y0],
              [AUDIO_X1, AUDIO_Y0], [AUDIO_X1, BOARD_L / 2], [X0, BOARD_L / 2]]
GND_POLY = [[X0, -BOARD_L / 2], [X1, -BOARD_L / 2], [X1, BOARD_L / 2],
            [AUDIO_X1 + MOAT, BOARD_L / 2], [AUDIO_X1 + MOAT, AUDIO_Y0 - MOAT],
            [AUDIO_NX - MOAT, AUDIO_Y0 - MOAT], [AUDIO_NX - MOAT, AUDIO_NY - MOAT],
            [X0, AUDIO_NY - MOAT]]
# the band between the two: AUDIO_POLY's open edge walked out, GND_POLY's walked back
MOAT_POLY = [[X0, AUDIO_NY - MOAT], [AUDIO_NX - MOAT, AUDIO_NY - MOAT],
             [AUDIO_NX - MOAT, AUDIO_Y0 - MOAT], [AUDIO_X1 + MOAT, AUDIO_Y0 - MOAT],
             [AUDIO_X1 + MOAT, BOARD_L / 2], [AUDIO_X1, BOARD_L / 2], [AUDIO_X1, AUDIO_Y0],
             [AUDIO_NX, AUDIO_Y0], [AUDIO_NX, AUDIO_NY], [X0, AUDIO_NY]]
# FIRMWARE RULES the fold makes (one H743: optical SAI1-3, audio SAI4, FDCAN1/2, the motor loop)
FIRMWARE_NOTES = [
    "Interrupt handlers stay SHORT -- the SAI DMA half/complete ISRs only flag a block, the FDCAN "
    "ISR only moves frames between the message-RAM FIFOs and a queue. The DSP (lock-in, audio "
    "mix) and the lever -> motor mapping run outside interrupt context, the DSP lowest. Then no "
    "order of the two ISRs can underrun audio (DMA moves the samples without the CPU; a block "
    "is ~167 us at 32 samples / 192 kHz) or overflow CAN (FDCAN RX FIFOs hold up to 64 frames). "
    "Priority, highest first: SAI DMA, FDCAN, USB, then the deferred work (lead 2026-11-13 asked "
    "SAI DMA above CAN; with short ISRs that order costs CAN a few microseconds).",
    "DMA buffers in non-cacheable RAM (MPU) or with explicit cache maintenance: the H7's "
    "classic stale-data fault.",
    "No interrupts-off critical sections around the motor weight table: swap a pointer.",
    # ES0392 Rev 16 (STM32H742/743/750/753 errata, read 2026-11-29, brain manual review M35): the
    # limitations its Table 3 marks for silicon rev V in what THIS board uses. Rev Y/W-only items
    # (2.2.13 OTG_FS PHY drive, 2.2.14 I/O leakage above VDD, 2.2.21 no 480 MHz) do not apply to rev V;
    # no SAI limitation is listed for rev V.
    "STM32H743 errata (ES0392 Rev 16, rev V): FDCAN 2.24.3 -- keep edge filtering OFF (CCCR.EFBI = 0); "
    "2.24.4 -- use the Tx FIFO alone, or give dedicated Tx buffers no higher priority than the FIFO. "
    "USART1 2.20.3 -- a sub-half-bit glitch in the stop bit can corrupt a byte: frame the CM5 link "
    "with a CRC and retry; 2.20.4 -- see the DMA-stream note there if USART1 uses DMA. I2C 2.19.4 "
    "-- clear a spurious BERR in controller mode and carry on; 2.19.9 -- keep the I2C kernel clock "
    "out of the APB/kernel ratio 1.5-3, or pre-load TXDR; 2.19.3 -- an I2C kernel clock period shorter "
    "than the bus's minimum tSU;DAT (250 ns standard, 100 ns fast mode: above 10 MHz). ADC1 2.9.2-2.9.6 / 2.9.12-13 concern "
    "injected conversions, context queues and dual mode: use regular single-ADC conversions only. "
    "TIM 2.16.2 -- do not change a compare value to one that matches on the very next counter tick "
    "(OPT_EMIT's TIM2_CH2). USB device 2.25.6 (false CIDSCHG after reset: check the mode before "
    "acting) and 2.25.7 (zero-length packets: the sheet's DIEPCTL sequence) if the OTG core shows "
    "them. 2.2.32 -- VBAT is tied to +3V3D: the backup domain is not used; if it ever is, erase it "
    "in the boot code after a power-on reset.",
    "The optical ribbon (J4): PF0/PF1 (I2C2), the SAI1-3 clock and data pins and OPT_EMIT stay "
    "analog until OPT_VBUS_EN (PD13, U15 EN) is high and +5V_OPT is up (OPT_FAULT_N, PG2, high), and "
    "go back to analog before it is switched off -- the converters' inputs are rated to IOVDD + "
    "0.3 V and their IOVDD is 0 V with the rail off (TLV320ADC3140 7.1). The INA226 (U16) is on "
    "I2C1 with U13, not I2C2 (brain manual review M18, 2026-11-29).",
    # manual review M20 (2026-11-30): the rate was written down nowhere
    "I2C RATES: I2C1 (PB6 / PB7: U13 + U16) and I2C3 (PH7 / PH8: U14) run at 100 kHz, standard "
    "mode. Their pull-ups are 10k (R80-R83) and the PD bus on I2C1 is 98 mm long with two parts on "
    "it, about 30-40 pF: 0.8473 x 10k x 40 pF = 339 ns of rise -- inside standard mode's 1000 ns "
    "(limit 118 pF), outside fast mode's 300 ns. I2C2 (the optical ribbon, J4) has no pull-up on "
    "this board: it runs at 100 kHz unless the optical board fits 2k2. " + J4_CONTRACT + ".",
    # manual review M27 (2026-11-30)
    "NEVER ENABLE SWO (TRACESWO): PB3 is OPT_EMIT (TIM2_CH2), the optical board's emitter gate. "
    "Debug is SWDIO / SWCLK only (PA13 / PA14).",
    # manual review M7 / M34 (2026-11-30): U205's PG is open drain and the board fits no pull-up
    "PG_5V (U205.3, open drain -> PG0, U1.66): configure PG0 as an input WITH THE INTERNAL PULL-UP. "
    "There is no pull-up resistor on PG_5V; without the internal one the pin floats and reads "
    "nothing.",
    # manual review M41 (2026-11-30)
    "PWR_BTN (PE8, from Q212, R117 10k up): level-read by POLLING and debounced in firmware -- "
    "believed after 20 ms stable. Never an EXTI, wake or reset source: the path has no capacitor "
    "(the power path itself is debounced in hardware: R255 / C250, C248).",
    # manual review M27 (2026-11-30). Pin functions: CM5 datasheet Table 1 (GPIO8 = SPI0 CE0,
    # GPIO7 = SPI0 CE1); the overlay's behaviour is general Raspberry Pi knowledge, not re-read.
    "CM5 IMAGE, PIN FUNCTIONS: enable SPI0 WITHOUT chip selects. A stock dtparam=spi=on claims "
    "GPIO8 (CE0) and GPIO7 (CE1) and idles them high: GPIO7 is SEL_LEV (U214.2), and high puts "
    "the lever arm on the flash lane and off CAN in normal running; GPIO8 is CM5_SWCLK (R315 -> "
    "U1's SWCLK). Never mux GPIO4 (SEL_PED), GPIO7 (SEL_LEV), GPIO8 (CM5_SWCLK), GPIO9 "
    "(CM5_SWDIO), GPIO19 (CM5_MCU_BOOT) or GPIO25 (CM5_MCU_RST) to a peripheral.",
    # manual review M7 analog (2026-11-30): C39 + C42 went from 1 uF to 10 uF
    "VMID settles in about 1.5 s after power-on (50k x 30 uF: C40 and, through 9.1k each, C39 + "
    "C42): mute and relay timing must allow for it.",
    # brain manual review M18 (2026-11-29): the CM5 must see no voltage on any pin while it is off
    # (CM5 datasheet 4.2.1 p.23). NRST and SWDIO are gated in hardware (Q230 / Q231); these are not.
    "While CM5_ON (PG5) is low -- minimal mode, and every power-up until the module is up -- PA9 "
    "(USART1_TX -> R231 -> CM5_RX) stays analog (Hi-Z), PA10 (USART1_RX) has no pull-up, and "
    "OTG_FS stays soft-disconnected (DCTL.SDIS, no D+ pull-up on PA12 -> J202.34). Configure "
    "them only after CM5_ON rises and put them back before the CM5 is turned off (LOW_PWR, "
    "CM5_PWRBTN). An idle-high TX puts ~2.7 mA into a dead CM5 through R231's 1k; the sheet "
    "says the module 'might not power up again'.",
    "Measure the lock-in loop's cycles (DWT) at bring-up; the 10-17 % CPU estimate is paper.",
    # owner 2026-12-07: keep the H743, two full-speed links
    "TWO USB AUDIO LINKS TO THE CM5: OTG_FS (PA11 / PA12 -> J202, direct) and OTG_HS IN FULL-SPEED "
    "MODE on its embedded transceiver (PB14 DM / PB15 DP -> hub U37 DS3; GUSBCFG.PHYSEL = 1, no "
    "ULPI clock). Modes, chosen at start-up (re-enumerate to change): ONE LINK, 44.1 kHz, 16 bit -- "
    "ten strings in + stereo out on OTG_FS, OTG_HS left soft-disconnected; TWO LINKS, 48 kHz, 24 "
    "bit -- strings 1-5 in + stereo out on OTG_FS, strings 6-10 in on OTG_HS. Both links run from "
    "the one audio clock, so they never drift; put the same running frame counter in both streams "
    "so the CM5 lines them up. OTG_HS follows the OTG_FS rule above: soft-disconnected (no D+ "
    "pull-up on PB15) and PB14 / PB15 analog until CM5_ON is high -- the hub is unpowered with the "
    "CM5 off (U45) and its port must see no voltage. VBUS sensing off on both cores. The ROM "
    "loader uses OTG_FS only (AN2606); the second link plays no part in flashing.",
    # M43 flash mode (lead 2026-11-17): a PC on the bottom service port (brain_board
    # _service_port). No boot timing is in the path any more: the hardware, not a timer,
    # decides, so a slow boot cannot land a healthy board in flash mode.
    "BOOT_ORDER: never put RPIBOOT (USB device boot) in the CM5's EEPROM BOOT_ORDER -- it has no "
    "timeout. Flash mode holds nRPIBOOT in hardware (Q217); nothing else should send the ROM to USB.",
    "5 V ONLY (a 5 V-only charger, or a PC's port outside flash mode): run the low-power mode -- "
    "the CM5, the optical board and the lights OFF. The CM5 is off by hardware there (its supply's "
    "UVLO is 6.53 V on VIN_SW), so BRAIN_EN may stay high and the BOOST MAY RUN (its UVLO is 4.49 V "
    "and the loop was checked at 5 V in): owner 2026-12-04, keep the levers and the motors alive on "
    "5 V if the source can carry them -- cap the motor current from the measured input (about 8-10 W "
    "is left of a 5 V 3 A charger), and drop the boost if VIN sags toward 4.5 V. With the boost off U5 carries "
    "~1.3 A, inside the 3 A a 5 V contract gives a port and D14 / D16's (SS34) 3 A; full load "
    "(~3.1 A) needs a 9 V or higher contract (lead 2026-11-17). "
    "The one exception is hardware flash mode, which powers the CM5 by design (budget below). "
    "LIMITS AT A 5 V INPUT (manual review M15, 2026-11-30): the regulators have no headroom "
    "there. Keep +3V3D at or under 0.38 A in low-power mode; the audio supply (U30) and the relay "
    "(K1) are not guaranteed at a 5 V input, nor is the service port's TUSB321 (U35) with V5_PRE "
    "under 4.5 V.",
    # ...and the flash-mode current budget only holds at a PC port's 1.5 A if the CM5's
    # peak and U1's never overlap: U1 at 400 MHz, all peripherals on, Tj 85 C is 400 mA max
    # (DS12110 Rev 3 Table 29; +~20 % at 480 MHz) against the CM5's 900 mA operating figure.
    "FLASHER IMAGE (the CM5 image the PC serves over rpiboot in flash mode): FIRST hold U1 in "
    "reset (GPIO25 -> NRST low) before raising its own clocks or the eMMC writes, and release U1 "
    "only under SWD connect-under-reset, so U1's core stays halted at reset clocks while it is "
    "flashed. Peak CM5 and running U1 never overlap at the port.",
    # U13 / U14 are ST STUSB4500 since 2026-12-04 (owner: 100 W a port, decided from documents).
    # Registers from ST UM2650 rev 3 "The STUSB4500 software programming guide" (sections in
    # brackets) and DS12499; the study with page numbers is quoted in docs/board-behaviour-validation.md.
    "PD CONTROLLERS ARE STUSB4500 (I2C 0x28, one per bus: U13 on I2C1, U14 on I2C3; ALERT not "
    "wired, poll every 10 ms). First access no sooner than 30 ms after the chip powers (DS12499 "
    "TLOAD); wait 500 ms after an attach before trusting the status (UM2650 1.7). THE SINK PDOs "
    "ARE WRITTEN BY FIRMWARE AT EVERY ATTACH, to the volatile registers, never to the NVM (1000 "
    "write cycles, byte map not published): PDO count 3 to DPM_PDO_NUMB (0x70); PDO2 (0x89-0x8C, "
    "little-endian) = 20 V / 3 A = 0x0006412C; PDO3 (0x8D-0x90) = 20 V / 5 A = 0x000641F4 (bits "
    "19:10 volts in 50 mV, 9:0 amps in 10 mA; UM2650 1.4). Writing them negotiates nothing: when "
    "PE_FSM (0x29) reads 0x18 (sink ready) send a PD soft reset -- 0x0D to TX_HEADER_LOW (0x51), "
    "then 0x26 to PD_COMMAND_CTRL (0x1A) (UM2650 1.5) -- and read the result back from "
    "RDO_REG_STATUS (0x91-0x94: object position 31:28, operating current 19:10, maximum 9:0, "
    "10 mA units; UM2650 1.8). The chip matches its highest PDO first and only a source PDO of "
    "the SAME voltage with AT LEAST the sink PDO's current (DS12499 3.3.2): 100 W charger on a "
    "5 A cable -> PDO3, 5 A; 60 / 65 W charger or a 3 A cable -> PDO2, 3 A; a charger with no "
    "20 V PDO matches neither and stays at 5 V with the mismatch flag (object position 1) -- "
    "then rewrite PDO2 to the best the charger listed (15 V, then 9 V; its offer is in the RX "
    "buffer 0x31-0x4E right after negotiation, UM2650 1.9) and soft-reset again. The chip "
    "reloads its NVM defaults whenever it loses BOTH supplies; VSYS is on +3V3D, so that is "
    "only a full power-down, but write the PDOs on every attach all the same. Never use "
    "RESET_CTRL (0x23) on the port that is carrying the board: it drops VBUS for about a second.",
    "WITH NO FIRMWARE the STUSB4500 negotiates by itself at attach from its factory NVM (5 V / "
    "1.5 A, 15 V / 1.5 A, 20 V / 1.0 A; DS12499 table 18): 20 V from a 60 W or 100 W charger "
    "with an operating current of 1.0 A, and it turns the port switch (Q4 / Q5) on at attach, "
    "at 5 V, before any contract (POWER_ONLY_ABOVE_5V = 0). UNTIL THE RDO READS BACK, BUDGET "
    "THE PORT AT 20 W: the boost and the motors stay off (BRAIN_EN low) until firmware has "
    "written the PDOs, renegotiated and read the request. It opens the switch itself outside "
    "its VBUS window (contract -20 % / +10 % by default).",
    "A PORT CARRIES 5 A AT MOST (100 W at 20 V) and only on a contract whose RDO reads 5 A -- "
    "the charger offers 5 A only on a 5 A-marked cable; never budget a port above the RDO in "
    "force (J1 / J2 are rated 5 A, FL1 / FL2 8 A, the switch and the copper are sized for 5 A). "
    "ONE PORT CARRIES: with two chargers keep the second on a lower voltage so its ideal diode "
    "blocks; the trunk and the boost input stay capped at 6.5 A. A CHARGER PULLED WHILE PLAYING: "
    "the other port carries the load at "
    "once (the ideal diodes); U16's ALERT (PD12) is the fast signal, the 10 ms poll the slow one "
    "-- shed the lights first, then act on the owner's order (motors and sensors, the service "
    "port's device, the UI, the lights).",
    # owner 2026-11-30, the short-supply sequence
    "SHORT SUPPLY (owner 2026-11-30): what the user is told goes on the UI's OLED, which is the "
    "CM5's. So when the offer cannot run everything: the CM5 first, it shows the message and waits "
    "for the user to confirm on the encoder, then shuts down cleanly (LOW_PWR / CM5_PWRBTN, wait, "
    "CM5_ON low) and the motors get the power. A bigger charger later: turn the CM5 back on. A "
    "5 V-only supply cannot run the CM5 at all (owner 2026-12-04: that is fine, no message is owed there).",
    "MCU UPDATES WITH THE CM5 UP (validation 2026-12-04): an MCU reset lets BRAIN_EN fall and the CM5 loses "
    "its supply about 150 ms later. The first code after reset drives BRAIN_EN high, and in-place updates go "
    "through a resident boot stage that keeps it there; until that exists, flash over the service port with the CM5 off.",
    "MOTOR MOVES (validation 2026-12-04): the open-loop drivers draw their set current whatever the load. Stagger or "
    "current-limit moves of many strings against the measured input, and hold at a reduced current; the sub-second "
    "peak is still to be measured on the first board (F204).",
]


BOARD_NOTES = {
    # HOW THE BOARD IS HELD (quality A35, owner 2026-12-03): plastic first, then a neighbouring part
    # with its own screws, then one screw through the board.
    "mounting": {
        "into": "the body floor's groove beside the -Y wall, on edge, parts facing +Y; -X end in a "
                "printed U, +X end in the +X endplate's pocket (src/direct_bench.py)",
        "locate": {
            "x": {"by": "a fin past the board's -X end, and the +X endplate cover's inner face",
                  "play": 0.5},
            "y": {"by": "the floor groove along the bottom edge, the U and its post at the -X end, "
                        "the endplate's slot at the +X end", "play": 0.4},
            "z": {"by": "the groove's floor under the bottom edge; the endplate's slot and the "
                        "deck panel's rib over the top edge", "play": 0.4},
        },
        "retain": [{"by": "part", "what": "the +X endplate, held by its own four M3 x 20 into the "
                                          "wall bars: it closes the pocket the board slid into; J5's "
                                          "panel nut clamps the endplate's boss to the jack"}],
    },
    "outline_mm": (BOARD_W, BOARD_L),
    # place_flow's channel-swap plan leaves these out (cadkit 03cb248): FL3 / FL4's winding swap lost
    # W48k's A/B (2026-11-19) and esc13's 2-seed A/B (2026-11-22, rPS_13s1/s2 vs 13c1/c2)
    "swap_rejected": [{"refs": ["FL3", "FL4"],
                       "why": "esc13 2-seed route A/B: USBA / USBB_J hard FAILs 2 vs 0 (s1) and 2 vs 1 (s2); "
                              "W48k lost too"}],
    "audio_poly": AUDIO_POLY,
    # the service port's notch in the top edge (SVC_NOTCH_*): J7 on its floor; the UI clamp's
    # notch at the +X end's top corner (UIC_NOTCH_*)
    # NO UI CLAMP NOTCH (user, 2026-11-29: "I'd rather avoid the small cut out"): the +X end's top
    # corner is square again, and the clamp gives way instead -- ui_panel.clamp's +X column tab,
    # which ended at instrument x -166.55 (0.75 inside this board's end at -167.3, z -15.9..-12.7),
    # is to be cut back to x <= -167.8. UIC_NOTCH_* above are kept as the record of where it was.
    "outline_poly": [[X0, -50], [X1, -50], [X1, 50],
                     [SVC_NOTCH_X + SVC_NOTCH_W / 2, 50], [SVC_NOTCH_X + SVC_NOTCH_W / 2, 50 - SVC_NOTCH_D],
                     [SVC_NOTCH_X - SVC_NOTCH_W / 2, 50 - SVC_NOTCH_D], [SVC_NOTCH_X - SVC_NOTCH_W / 2, 50],
                     [X0, 50]],
    "frame": {"instrument_x": "-(board x) - 74.985", "instrument_z": "board y - 58.24",
              "component_face_y": -85.9, "faces": "+Y", "by": "branner 2026-11-13",
              "install": "NO SCREW (user 2026-11-30): +X endplate OFF, the board slides -X along the body floor's groove, parts facing +Y, until its -X end is in the U off the -Y wall (src/direct_bench._ob_channel: a stop 0.4 past the end, 0.4 off each face over the last 2.4 mm, floor to z -17); the endplate goes back on over the +X end and holds it there. The last 4 mm of the board at its -X end carry no part (measured on kept v6: keep it so)",
              "x_extent_instrument": [-162.6, 0.43]},
    # SIX LAYERS (user, 2026-11-23): JLC quoted 168 x 100 x10 at $45.80 on 4 layers, $54.70 on 6
    # (standard build), and the routes stall on room, not rules. Stackup:
    #   F.Cu  parts, signals, the power_paths (1 oz outer; net_layers keeps power off the inners)
    #   In1   GND / AGND reference plane (as on 4 layers)
    #   In2   signals + the In2 power pours (as on 4 layers)
    #   In3   signals, referenced to In4
    #   In4   GND / AGND reference plane: In3's return, and a second plane for the stitching
    #   B.Cu  signals + GND / AGND pours (as on 4 layers)
    # BRAIN_LAYERS=4 builds the old board for comparison.
    "layers": LAYERS,
    # In1 IS A SOLID REFERENCE PLANE, NO SIGNALS (2026-11-16): routed, U1's and J201's fan-out
    # cut its GND pour into fragments and the tightened decaps' join vias landed in them --
    # mS0 router-alone 0 open / 5 pairs / 19 islands, 13 of them GND. The same placement with
    # In1 a plane: 0 / 6 / 4, no GND island left (the 4 are VIN_BUS's, as on mP0), and the
    # USB HS pairs and the audio get an unbroken return path under them.
    "plane_layers": ["In1.Cu"] + (["In4.Cu"] if LAYERS == 6 else []),
    "zones": [*([] if MERGED else [{"net": "PWR_GND", "layer": "In1.Cu", "inset": 0.3, "poly": POWER_POLY, "priority": 1}]),
              *[z for L in (["In1.Cu"] + (["In4.Cu"] if LAYERS == 6 else []))
                for z in ({"net": "GND", "layer": L, "inset": 0.3, "poly": GND_POLY},
                          {"net": "AGND", "layer": L, "inset": 0.3, "poly": AUDIO_POLY})],
              {"net": "GND", "layer": "B.Cu", "inset": 0.3, "poly": GND_POLY},
              {"net": "AGND", "layer": "B.Cu", "inset": 0.3, "poly": AUDIO_POLY}],
    "stitch_nets": ("GND", "AGND") if MERGED else ("PWR_GND", "GND", "AGND"),
    # exposed pads only before routing; the router takes the rest (cadkit 72d70a5: brain 14 -> 1 open)
    "stitch_scope": "exposed",
    "qty_per_instrument": 1,
    "panel_edge": "-X",
    # A17: the ribbon headers have unnamed 1.27 mm ways -- the labeller prints a pinout block beside each
    "silk_pinout": ["J4", "J205", "J240"],
    # THE NAME ON THE BOARD does not follow the file stem (a kept board routed as `output_board`
    # printed "OUTPUT BOARD r1"), and the two LEDs and the bring-up pads say what they are (manual
    # review M31, 2026-11-30). TP207's net CM5_nRPIBOOT is over the labeller's ten characters.
    # WHAT PRINTS: "ACT" at TP208 (the CM5's activity line, a pad since the LEDs went, owner
    # 2026-11-30) where the labeller finds a site. It finds none at the legible size for TP1-TP6's
    # words or TP207's "RPIBOOT", so those pads print their REFERENCE only ("TP207" at TP207) --
    # the recorded no-site decision (TP1-TP6, JP201), with TP207 added to it 2026-11-30. The words stay here: they are the names the
    # bring-up guide uses (docs/board-bringup-diagnostics.md) and what the labeller prints if a
    # later placement frees a site.
    "silk_name": "BRAIN BOARD",
    "silk_rev": "r1",
    # WHAT THE SILKSCREEN IS FOR (owner 2026-11-30: "too crowded, we don't have room to label
    # everything so we need to be more selective"). It carried a designator for all 458 parts,
    # 329 of them resistors and capacitors, and the labels a person actually reads had no site
    # (TP1-TP6's words, TP207's). Now: every designator on F.Fab (the assembly drawing; the fab
    # places from the position file), and the labeller prints the connectors' names and
    # pinouts, the test pads' nets, and a designator only for the parts a person finds by name
    # at bring-up -- the ICs, the fuses, the relay, the jumper.
    "refs_on_fab": True,
    "silk_refs": ["U", "F", "K", "JP"],
    "silk_labels": {"TP208": "ACT", "TP1": "SWDIO", "TP2": "SWCLK", "TP3": "NRST",
                    "TP4": "GND", "TP5": "3V3", "TP6": "BOOT0", "TP207": "RPIBOOT"},
    # J8 is NOT an edge part any more (2026-11-16): the pickup terminals sit down the board
    # face, pads centre (-24.3, 24.54) rot 180, plug +Y to board y 41.5 (instrument z -16.7)
    "edge_parts": {"-X": ["J1", "J2", "J5"], "+X": ["J3", "J9"]},
    "placements": {},
    # THE CM5's FOUR M2.5 HOLES (CM5IO; elec/cm5_mech.py, which also checks the routed board)
    "cutouts": (CM5.cutouts() + [SPARE_M3]) if MERGED else [],
    "firmware_notes": FIRMWARE_NOTES,
    # THE MOAT, sealed on every layer: no track, via or fill crosses between the audio corner
    # and the rest -- only the barrier parts' pads straddle it (cadkit A25 checks the result)
    "rule_areas": [{"poly": MOAT_POLY, "layers": "all",
                    "why": "the isolated audio corner's 1 mm moat (lead 2026-11-13)"}] if MERGED else [],
    "open_items": [
        "brain board: the 24 V boost and the power button move there (harness.BRAIN_POWER / BRAIN_SIGNAL); its VIN input soft-starts behind BRAIN_EN",
        "U13 / U14 are STUSB4500QTR (ST, C2678061; owner 2026-12-04, for 100 W, chosen from documents). FIRST-BOARD CHECKS: (1) a 100 W charger on a 5 A cable -- after firmware's PDO write and soft reset RDO_REG_STATUS reads object position of the 20 V / 5 A PDO and 500 in the current field; on a 3 A cable, and on a 65 W charger, 300; (2) a 5 V-only, a 9 V and a 15 V charger each end on the contract FIRMWARE_NOTES says; (3) with J1 (or J2) empty that port's chip still answers at 0x28 (VSYS on +3V3D) and the other bus is untouched; (4) before firmware acts the port sits at 20 V with the load under 1 A; (5) a soft reset sent outside sink-ready is reported ignored by users -- confirm the PE_FSM 0x18 gate; (6) a charger listing two 20 V PDOs (3 A and 5 A): confirm it lands on 5 A. docs/board-bringup-diagnostics.md, 'PD sinks first-board checks'",
        "J4 / J240 ribbon headers sourced 2026-11-17 (HX PZ1.27-2x10P TP C41376042, JXTCONN A127M05-0B30P51-H10A40 C41427104), both SMD as their lands, NOT shrouded (none stocked at 1.27 mm): J240's pinout is rotation-safe instead (harness.CONN_RIBBON -- a turned plug lands every rail on itself); keep the pin-1 silk. The optical board's end mirrors J4's pinout",
        "J4 ribbon: 12.288 MHz BCLK + five lanes over the ribbon -- keep it short (optical top panel to this board) and series-terminate the clock at its source (SAI1 SCK pin)",
        "the +X endplate pocket (branner) is cut from elec/brain_board.pocket.json: regenerate it whenever the parts within 19 mm of the panel edge move",
        "A16 voltage declarations: voltage_check has output_power / output_signal seeds; merge them into one brain_board entry",
        "F204 (2920L200/60GR, 2 A hold / 4 A trip, approved 2026-11-14): measure the motors' sub-second step peaks on the first board (output-side INA226 or a scope) -- the hold was chosen on the ~0.4 A ten motors draw moving",
        "Q4 / Q5 gate drive (M19): the P-FET (DMP4015SPS-13) is pulled on by the STUSB4500's open-drain VBUS_EN_SNK through 5k1 against 49k9 gate-source, clamped by a 12 V zener: Vgs is 0.91 x VBUS up to the clamp -- 4.5 V on a 5 V charger (15 mohm rated at -4.5 V; Vth -1.5..-2.5 V), 8.2 V at 9 V, 12 V from 15 V up. Measure PA_VBUS - PA_GATE (and PB) on a 5 V charger at the load firmware allows there, and on a 20 V one at 5 A: >= 4 V and 10..13 V pass",
        "boost bulk counts (2 in, 5 out at 22uF/50V 2220) assume 50 % DC-bias retention at 24 V, 70 % at 20 V: PSA publishes no curve -- measure one part",
        "audio isolation: B0509S-1WR3 (YLPTEC) 11..111 mA: R60 (1k2) holds the 10 % minimum with the converters' clocks halted; measure the clock-halted audio-side draw on the first board (no maker publishes a MINIMUM for it), and the RUNNING draw: accepted at 88-89 mA of 111 mA on summed datasheet maxima, 44 % on typicals (M33, 2026-11-30)",
        "Q202 during a PD voltage step (M16, 2026-11-30): C249 (470 nF, gate-drain) and C248 (1 uF, gate-source) divide a VIN_BRAIN rise onto the gate (0.32 x dV, 147 ms decay), so a 5 -> 20 V step can turn Q202 partly on with BRAIN_EN low. Scope VIN_SW during the first 20 V request with BRAIN_EN low, and the port current at switch-on with the connector board attached (3.2 A nominal for 13 ms against a 3.25 A contract)",
        "U5's output bank at bias (M15, 2026-11-30): C5 / C6 / C64 3 x 22 uF 25 V 1206 were signed on a class figure (Samsung's DC-bias curve was not obtainable as text); measure the 5 V rail's ripple and load step on the first board. U31's output ESR sits near the floor of LP2985 Fig. 20: check +5V_A for oscillation with a scope",
        "USB data chokes FL3 / FL4: ACM2012-900-2P-T002 is marked 'not recommended for new design' on TDK's catalogue (20220113); ordered as T-CND's C55213549. Windings 1-4 / 2-3 READ off TDK's circuit diagram, pads match KiCad's Coilank footprint",
        "audio isolation: the board is meant to be measured (pickup into an amp: no charger / phone charger / laptop charger / two chargers / a computer on the data) against R1",
        "the UI station's clamp (to x -147) is in this board's drop path (to x -169.4): ignored for now (user 2026-11-13), it moves -X later",
    ],
    "zone_clearance": 0.5,      # inherited KiCad default, unreviewed
}


# (net, from-prefix or None, to-prefix or None) -> (amps or None = keep, source class, citation).
# First match wins. Refs are the merged board's (brain.py's +200).
_PD = ("PD request up to 5 A a port (owner 2026-12-04: 100 W, 20 V / 5 A; STUSB4500 sink PDO 20 V "
       "/ 5 A, DS12499 3.3.1), PD's ceiling for a fixed 20 V PDO; 9 V and 15 V PDOs are 3 A at most")
# +5V_CM5 AT THE MODULE'S CONNECTOR (manual review M32, 2026-11-30): the declared 4.0 A enters
# the CM5 over six DF40 contacts, 0.67 A each, and the catalogue rates a DF40C contact at 0.3 A.
# That is the module's own pin allocation, not a choice this board makes.
_CM5_5V_PINS = (
    "At J201 the 4.0 A ceiling is 0.67 A on each of the SIX contacts the CM5 gives its 5 V input "
    "(pins 77 / 79 / 81 / 83 / 85 / 87, '5V (Input)': CM5 datasheet RP-008180-DS-8 Rel 4 Table 4, "
    "PDF p.20), against the DF40C's 0.3 A a contact (JLC catalogue C597931): that is the CM5's "
    "own pin allocation -- a carrier cannot add 5 V contacts to the module's connector -- not "
    "this board's choice (M32, 2026-11-30); the budgeted load is 3.2 A, 0.53 A a contact")
_AMPS_AUDIT = [
    ("PA_VBUS_J", None, None, (5.0, 1, _PD + "; the socket's four VBUS pins are one end")),
    ("PB_VBUS_J", None, None, (5.0, 1, _PD + "; the socket's four VBUS pins are one end")),
    ("PA_VBUS", None, None, (5.0, 1, _PD)), ("PB_VBUS", None, None, (5.0, 1, _PD)),
    ("PA_VOUT", None, None, (5.0, 1, _PD)), ("PB_VOUT", None, None, (5.0, 1, _PD)),
    ("VIN_BUS", "Q6.", None, (5.0, 1, _PD + ": port A's share into the OR")),
    ("VIN_BUS", "Q7.", None, (5.0, 1, _PD + ": port B's share into the OR")),
    ("VIN_BUS", "Q8.", "R112", (1.5, 1, "the service port's PC 5 V: the Type-C 1.5 A Rp advertisement we accept")),
    ("VIN_BUS", "Q8.", "D24", (0.5, 3, "the standby feed's share: declared, unmeasured")),
    ("SVC_VBUS", "J7.", None, (1.5, 1, "Type-C 1.5 A Rp advertisement accepted from a PC")),
    ("SVC_VBUS", "U36.", None, (1.4, 1, "U36 TPS259470A ILM R43 2k74: ILIM max 1.39 A (SLVSFC9 p8, scaled)")),
    ("VIN_BRAIN", None, None, (6.5, 1, "the boost's input cap (U220, VIN_SW): one port carries at a time (FIRMWARE_NOTES), 5 A at most, plus the service port's share -- " + _PD)),
    ("VIN_SW", None, "R309", (6.5, 1, "the boost's input: all of VIN_BRAIN")),
    ("VIN_SW", None, "R308", (None, 2, "LM5122 VIN filter: microamps")),
    ("+24V", None, "F204", (2.0, 1, "F204 2920L200/60GR PPTC: 2 A HOLD (it trips above; 4 A is the trip)")),
    ("+24V_RIB", None, None, (2.0, 1, "F204 2 A hold, split over the ribbon's four ways")),
    ("+24V", None, "F203", (3.0, 1, "F203 JFC1206-1300FS 3 A: kept (choice B withdrawn 2026-11-20 -- the "
                                    "lights draw 1.70 A full white, docs/lighting-bus.md s3; 2 A would run a "
                                    "fuse at 85 % against its 75 % derating)")),
    ("+24V_LED", None, None, (3.0, 1, "F203 3 A, split over the ribbon's four ways; load 1.70 A full white")),
    ("VIN_CM5", None, None, (2.5, 1, "U205 limited at 3.85 A (R313 13 mR) x 5.2 V / 0.9 at a 9 V contract")),
    ("+5V_BB", None, None, (4.0, 1, "R313 13 mR 1 %: U205 ISP-ISN limit 48 / 50 / 52 mV (SLVSGT7 s6.5) -> 3.69 / 3.85 / 4.04 A; 4.0 A, its max")),
    ("+5V_RAW", None, None, (4.0, 1, "R313 13 mR 1 %: U205 ISP-ISN limit 48 / 50 / 52 mV (SLVSGT7 s6.5) -> 3.69 / 3.85 / 4.04 A; 4.0 A, its max")),
] + ([
    ("+5V_CM5", None, None, (4.0, 1, "U221 TPS259470A eFuse (BRAIN_CM5_PROTECT efuse): U205's R313 limit "
                                     "governs, 52 mV max / 12.87 mR = 4.04 A (SLVSGT7 s6.5) -- 4.0 A; RILM 750 R "
                                     "-> ILIM 3.96 A min (SLVSFC9C s6.5) sits above the typical 3.85 A; the "
                                     "CM5 and its USB peripherals share it (16.7 W budget, motor-power-measured). "
                                     + _CM5_5V_PINS)),
] if CM5_PROTECT == "efuse" else [
    # ⚠ +5V_SW CARRIES ALL OF +5V_CM5's CURRENT (lead 2026-11-22): U221 sits in series between
    # +5V_RAW and F202, and the power gate judges the path from BOTH VOUT pins together
    # (U221.7+U221.8 > F202.1), so "half on each pin" read as 2 A on the whole leg -- a 0.51 mm
    # leg under 4 A. The ceiling is the chain's lowest: R313's 3.85 A limit, copper to F202's
    # 4 A (TPS22965 has no current limit: IMAX 6 A continuous, SLVSBJ0F p.5).
    ("+5V_SW", None, None, (4.0, 1, "U221 in series: all of +5V_CM5 -- R313 13 mR 3.85 A limit; copper to "
                                    "F202's 4 A (TPS22965 IMAX 6 A, no limit: SLVSBJ0F p.5)")),
    ("+5V_CM5", None, None, (4.0, 1, "F202 JFC1206-1400FS 4 A; the CM5 and its USB peripherals share it "
                                     "(16.7 W budget, motor-power-measured)")),
]) + [
    ("V5_PRE", None, "U15", (1.8, 1, "U15 ILIM R86 15k: 1.61-1.80 A; the optical board's real draw unmeasured")),
    ("+5V_OPT", None, None, (1.8, 1, "U15 ILIM R86 15k: 1.61-1.80 A")),
    ("V5_PRE", None, "U36", (1.4, 1, "U36 TPS259470A ILM: 1.39 A max. BUDGET (M33, 2026-11-30): V5_PRE "
                                     "carries 2.57 A of U5's 4 A with nothing on the service port's 5 V "
                                     "output, so an expansion board on J7 may draw 0.10 A at the 50 % "
                                     "first-board margin; 0.9 A leaves 13 %")),
    ("V5_PRE", None, "U206", (0.57, 1, "U206 TPS2553 limit 0.565 A; measured load 0.255 A (pedal arm)")),
    ("V5_PRE", None, "U211", (0.57, 1, "U211 TPS2553 limit 0.565 A; measured load 0.30 A (lever arm)")),
    ("+5V_BUSB_PED", None, None, (0.57, 1, "U206 TPS2553 limit 0.565 A")),
    ("+5V_BUSB_LEV", None, None, (0.57, 1, "U211 TPS2553 limit 0.565 A")),
    ("V5_PRE", None, "R98", (None, 3, "declared, unmeasured")),
    ("V5_PRE", None, "U42", (None, 2, "B0509S-1WR3 input at its 1 W rating")),
    ("V5_ISO", None, None, (None, 2, "B0509S-1WR3 input at its 1 W rating")),
    ("VSTBY", None, None, (None, 3, "declared, unmeasured")),
    ("+3V3D", None, "U1.", (None, 3, "declared; STM32H743 at 480 MHz is ~0.3 A typical (DS12110)")),
    ("+3V3D", None, None, (None, 2, "transceiver / switch supply currents")),
    ("+5V_A", None, None, (None, 2, "audio LDO load")),
    ("+3V3_A", None, None, (None, 2, "audio 3V3 load")),
    ("+3V3_UI", None, None, (None, 2, "UI board load")),
    ("+3V3_HUB", None, None, (None, 2, "CH334P hub supply, ~85 mA with two ports up (the U45 note in _hub)")),
]


# Inductor-current nets, sized at the inductor's RMS current at the limit the copper must carry
# (amps_src 1), I_rms = sqrt(I_dc^2 + dI^2 / 12) at the worst-ripple input. Peak current is the
# inductor's saturation check, not a copper-heating figure (lead 2026-11-21).
# switch_node: F.Cu only, no vias, as short as the width allows (an EMI antenna; quality gates
# the length at SWITCH_NODE_MM). BST_LMID is NOT a switch node: inductor current at a quiet
# potential -- width at RMS, normal power layers, vias allowed.
_L202 = ("U205 TPS552892 buck-boost, R313 13 mR limit 3.85 A; L202 4.7 uH at 400 kHz (R312 49k9): "
         "dI = 5.19 x (1 - 5.19/20) / (4.7 uH x 400 kHz) = 2.04 A at 20 V in; I_rms = sqrt(3.85^2 + "
         "2.04^2/12) = 3.90 A (TI SLVSGT7 8.2.2); a 4-switch buck-boost carries L current through "
         "both SW nodes")
_L1 = ("U5 LMR33640 4 A rated output (TI SNVSB99C); L1 4.7 uH at 1 MHz: dI = 5 x (1 - 5/20) / "
       "(4.7 uH x 1 MHz) = 0.80 A at 20 V in; I_rms = sqrt(4^2 + 0.80^2/12) = 4.01 A")
_L204 = ("U220 LM5122 boost, input capped at 6.5 A (VIN_SW; one 5 A PD contract is the most a port brings); L204 "
         "10 uH at 250 kHz (R300 36k5): dI = Vin D / (L f), worst at Vin = 12 V, D = 0.5: 2.4 A; "
         "I_rms = sqrt(6.5^2 + 2.4^2/12) = 6.54 A (TI SNVS954H 8.2.2)")
_ISO = ("U30 B0509S-1WR3: 1 W at 9 V out = 0.111 A (Mornsun datasheet, rated output); the load is "
        "88-89 mA on summed datasheet maxima (audio side 80 mA + R60 7.5-8.8 mA) = 80 % of the "
        "rating, 44 % on typicals -- over the first-board rating / 1.5 and ACCEPTED (manual review "
        "M33, 2026-11-30): a 1 W module rated for continuous full load, measured on the first board")
_SWITCH_PATHS = [
    {"net": "SW5_1", "from": "U205.8", "to": ["L202.1"], "amps": 3.9, "amps_src": 1, "amps_cite": _L202,
     "switch_node": True},
    {"net": "SW5_2", "from": "U205.10", "to": ["L202.2"], "amps": 3.9, "amps_src": 1, "amps_cite": _L202,
     "switch_node": True},
    {"net": "SW", "from": "U5.8", "to": ["L1.1"], "amps": 4.01, "amps_src": 1, "amps_cite": _L1,
     "switch_node": True},
    {"net": "BST_SW", "from": "L204.2", "to": ["Q208.5"], "amps": 6.54, "amps_src": 1, "amps_cite": _L204,
     "switch_node": True},
    {"net": "BST_SW", "from": "L204.2", "to": ["Q209.1", "Q209.2", "Q209.3"], "amps": 6.54, "amps_src": 1,
     "amps_cite": _L204, "switch_node": True, "split": True},
    {"net": "BST_LMID", "from": "R309.2", "to": ["L204.1"], "amps": 6.54, "amps_src": 1, "amps_cite": _L204},
    {"net": "ISO9_RAW", "from": "U30.4", "to": ["FB1.1"], "amps": 0.12, "amps_src": 1, "amps_cite": _ISO},
    {"net": "ISO9", "from": "FB1.2", "to": ["U31.1"], "amps": 0.12, "amps_src": 1, "amps_cite": _ISO},
]
# a gate drive is not a copper-heating path; it is gated on its own rule (quality gate_drives)
_GATE_DRIVES = [
    # HO 12 mm (lead 2026-11-21): in the boost cell Q209's gate pin sits on its switch-node side, so
    # the drive runs the channel between the FETs -- 8.36 mm pin to pin, ~12 mm routed (celltool cells_v2)
    # 14.5 (bronner 2026-11-29, kept board v5): measured on the routed board the drive is 14.1 mm.
    # U220.19's only via site is at the pad's far (south) end -- C299 sits on the pin's north end
    # and +24V runs under it on B.Cu -- and the shortest inner-layer run from there to Q209.4's
    # via is 12.4 mm. Both vias have a GND via within 1.5 mm and the run is over unbroken In1.
    {"net": "BST_HO", "driver": "U220.19", "gate": "Q209.4", "max_mm": 14.5, "return": "GND",
     "why": "boost cell geometry: Q209 gate on its SW side, 8.36 mm pin to pin; routed 14.1 mm -- the "
            "driver pin's one via site is at the pad's south end (C299 and the +24V bottom track close "
            "the north end) and the shortest inner run between the two via sites is 12.4 mm"},
    {"net": "BST_LO", "driver": "U220.16", "gate": "Q208.4", "max_mm": 10.0, "return": "GND"},
]
_POWER_EXEMPT = {g["net"]: "gate drive: quality gate_drives (driver to gate <= %.0f mm, return over "
                           "unbroken %s)" % (g["max_mm"], g["return"]) for g in _GATE_DRIVES}


def _audit_amps(paths):
    """Each power path's amps from the audit, with its source class and citation beside it."""
    out, miss = [], []
    for x in paths:
        to = " ".join(map(str, x["to"]))
        hit = next((r for n, f, t, r in _AMPS_AUDIT
                    if x["net"] == n and (f is None or str(x["from"]).startswith(f))
                    and (t is None or t in to)), None)
        if hit is None:
            miss.append("%s %s>%s" % (x["net"], x["from"], to))
            out.append(dict(x, amps_src=3, amps_cite="NOT AUDITED"))
            continue
        a, src, cite = hit
        out.append(dict(x, amps=x["amps"] if a is None else a, amps_src=src,
                        amps_cite=cite + "; copper sized at a 20 C rise (quality.temp_rise_c)"))
    if miss:
        print("  amps audit: %d power path(s) not audited: %s" % (len(miss), "; ".join(miss)))
    return out


def _merged_quality(paths, q):
    """The merged board's declarations: the output side's, with what pointed at the brain leads
    (J10 / J12) re-aimed at the brain's own power switch and the audio rails under their new
    names, plus brain.py's own (refs +200) minus everything that now lives on the connector
    board (the motor / arm / LED headers) -- re-aimed at the ribbon header J240."""
    import re as _re
    import brain as BR
    out = []
    for x in paths:
        if any(str(t).startswith(("J10.", "J12.")) for t in x["to"]):
            continue
        x = dict(x)
        if x["net"] == "+5V" and x["from"] == "FB1.2":
            x["from"], x["net"] = "U31.5", "+5V_A"         # the isolated LDO, not the bead
        elif x["net"] == "+3V3":
            x["net"] = "+3V3_A"
        out.append(x)
    out.append({"net": "VIN_BRAIN", "from": "R112.2", "to": ["Q202.3"], "amps": 10.0})

    def rn(t):
        m = _re.match(r"^([A-Z]+)(\d+)(\..*)?$", t)
        return "%s%d%s" % (m.group(1), int(m.group(2)) + 200, m.group(3) or "") if m else t
    field = _re.compile(r"^J(1[0256]|2\d|30|3|4)\.")
    for x in BR.BOARD_NOTES["quality"]["power_paths"]:
        if field.match(str(x["from"])) or any(field.match(str(t)) for t in x["to"]):
            continue
        x = dict(x, **{"from": rn(x["from"]), "to": [rn(t) for t in x["to"]]})
        # the brain's +5V_AUX buck (U207 / L203) is gone: its loads hang on V5_PRE (U5 / L1)
        x["to"] = [t for t in x["to"] if not t.startswith("U207.")]
        if not x["to"]:
            continue
        if FOLD:
            # the CH32 (U201) and its LDO (U208) are gone: the transceivers / switches hang on
            # +3V3D from U21
            x["to"] = [t for t in x["to"] if not t.startswith(("U201.", "U208."))]
            if not x["to"]:
                continue
            if x["from"].startswith("U208."):
                x = dict(x, net="+3V3D", **{"from": "U21.2"})
        if x["net"] == "+5V_AUX":
            x = dict(x, net="V5_PRE", **{"from": "L1.2"})
        out.append(x)
    out += [
        # the ribbon (harness.CONN_RIBBON, rotation-safe): the motors' fused 24 V on four ways,
        # the lights' on four, each arm's 5 V on one -- the way numbers are the harness's
        {"net": "+24V", "from": "Q209.5", "to": ["F204.1"], "amps": 4.0},
        {"net": "+24V_RIB", "from": "F204.2", "to": ["J240.%d" % w for w in harness.ribbon_ways("V24")],
         "amps": 4.0, "split": True},
        {"net": "+24V_LED", "from": "F203.2", "to": ["J240.%d" % w for w in harness.ribbon_ways("V24L")],
         "amps": 3.0, "split": True},
        {"net": "+5V_BUSB_PED", "from": "U206.6", "to": ["J240.%d" % w for w in harness.ribbon_ways("V5_PED")], "amps": 0.5},
        {"net": "+5V_BUSB_LEV", "from": "U211.6", "to": ["J240.%d" % w for w in harness.ribbon_ways("V5_LEV")], "amps": 0.5},
    ]
    bq = BR.BOARD_NOTES["quality"]
    q = dict(q)
    q["not_power"] = dict(q["not_power"], **bq.get("not_power", {}))
    unc = dict(q["unconnected"])
    cm5_used = set()
    if FOLD:                           # the CM5 GPIOs the fold puts to work (SEL_PED / SEL_LEV)
        cm5_used = {str(BR.GPIO[g]) for g in (4, 7, 8, 9)}     # + SWD on GPIO8 / GPIO9
    for k, v in bq.get("unconnected", {}).items():
        m = _re.match(r"^([A-Z]+\d+)(\.\w+)?$", k)
        if not m or field.match(m.group(1) + "."):
            continue
        if rn(m.group(1)) == "U207" or (FOLD and rn(m.group(1)) in ("U201", "U208")):
            continue
        if m.group(1) == "J1" and isinstance(v, dict) and cm5_used:
            v = dict(v, pins=" ".join(x for x in v["pins"].split() if x not in cm5_used))
        unc[rn(m.group(1)) + (m.group(2) or "")] = v
    for k in [k for k in unc if k.startswith(("J1[02]", "J11"))]:
        del unc[k]                     # the brain leads (J10 / J12 / J11): on-board now
    # cadkit A25: the audio domain is reached from AGND only through the barrier (the DC-DC,
    # the three isolators, the relay's coil-to-contact gap) and keeps the moat on every layer.
    # No creepage figure is declared: the barrier breaks a hum loop at a few volts, it is not
    # a safety barrier (B0509S 1.5 kV test, ISO774x 5 kV, as bought, not relied on)
    q["isolation"] = {"ground": "AGND", "barrier": ["U30", "U32", "U33", "U34", "K1"],
                      "moat_mm": MOAT, "why": "the isolated audio domain (user 2026-11-13: the "
                      "hum fix, 'all three, bulletproof'); brain_board._isolation"}
    # the USB-C grounds on the connector side of FL1 / FL2 (the CMCs): grounds, by another name
    q["ground_nets"] = sorted(set(q.get("ground_nets", ())) | {"PA_GND_J", "PB_GND_J"})
    unc["U33.7"] = "ISO7740 DBQ pin 7 is NC (TI SLLSEP4K Table 4-1; the ISO7741's EN1)"
    unc["U34.7"] = "ISO7710F D pin 7 is NC (TI SLLSER9E pin table)"
    q["unconnected"] = unc
    q["pinouts"] = dict(bq.get("pinouts", {}), **q["pinouts"])
    q["pinouts"]["PESD2USB5UX"] = (
        "Nexperia PESD2USB5UX datasheet (LCSC C3709087's PDF) Table 2 pinning: 1 K1, 2 K2 "
        "(cathodes, the two lines), 3 CA common anode (GND); SOT23 pads 1 / 2 / 3 as KiCad's -- "
        "D219 / D220: 1 = bus B H, 2 = bus B L, 3 = GND (read 2026-11-14)")
    q["pinouts"]["ACM90V-701-2PL-TL00"] = (
        "TDK ACM90V datasheet (cmf_automotive_power_acm90v_en, 20241101; LCSC C87510's PDF) p.3 "
        "Shape & Dimensions and Circuit Diagram: terminals 1 / 2 on one end, 4 / 3 on the other, "
        "windings 1-4 and 2-3, no polarity; Steel:L_CommonModeChoke_TDK_ACM90V numbers its pads the "
        "same way -- FL1 / FL2: 1-4 VBUS connector -> board, 2-3 GND connector -> board (read 2026-12-09)")
    # the merged board's own ICs, each read against its TI sheet 2026-11-18 (pads from the mV55
    # netlist; KiCad / Steel footprint pad positions checked against the package drawing)
    q["pinouts"].update(IC_PINOUTS)
    q["pinouts"]["STM32H753IIT6"] = (
        "ST STM32H753xI datasheet Fig 7 p.52 (LQFP176 pinout): the 176 pin names in the same order as the STM32H743IIT6's "
        "(DS12110 Rev 10 Fig 9 p.59, the sheet this board's map was read from pin by pin; only VCAP1 / VCAP2 are lettered "
        "VCAP there), and KiCad 10 MCU_ST_STM32H7.kicad_sym STM32H753IITx equal to STM32H743IITx on all 176 pins and "
        "1,141 alternate functions -- both compared by script 2026-12-08")
    if FOLD:
        # the manual checks that hold, with their evidence (brain_manual.py, reviewed 2026-11-29 on
        # the fold's netlist); the rest stay OPEN until the board or the record changes
        import brain_manual
        q["manual"] = dict(q.get("manual", {}), **brain_manual.MANUAL)
        q["manual"] = dict(q.get("manual", {}), M43=(
            "ONE programmable part on this board apart from the CM5: U1, the STM32H743 (the CH32 "
            "folded into it, 2026-11-13). (a) The host is the CM5 ON THIS BOARD (J201/J202), "
            "reached over its own USB-C (gadget) or the network: its UART4 (GPIO12/13) -> R230 / "
            "R231 1k -> U1 USART1 PA10 RX / PA9 TX. (b) ST's ROM loader, AN2606 Rev 61 Table 113: "
            "STM32H74x USART1 on PA9/PA10 (the same table optical.py's M43 cites). (c) The CM5 "
            "drives GPIO19 -> R233 1k -> MCU_BOOT0 (R7 10k down at rest) and GPIO25 -> R232 1k "
            "-> NRST (R6 10k up, C54): BOOT0 high, pulse NRST, the loader answers -- no firmware "
            "of U1's and no hand on the board, so first flash, update and recovery are one path. "
            "The CM5 itself: nRPIBOOT / rpiboot over its USB-C, the Raspberry Pi way. "
            "STATED CASE (lead, 2026-11-17), IDEAL PASS: flashing = a PC on the bottom service "
            "port (J7, through the panel-mount extension), with any expansion board unplugged "
            "first. The PC's VBUS with ID released is FLASH_MODE (U39): it powers the board "
            "through U43/Q8 -> VIN_BUS, power-cycles the CM5 (Q216) with nRPIBOOT held (Q217) "
            "and its OTG pair on the port (U38, U17 off), clamps every U1 line that could close "
            "the path (U40/U41, FLASH_CLAMPED) and switches the audio supply off (U42) -- whatever "
            "firmware the CM5's eMMC or U1 holds. The PC serves the CM5 a flasher image over "
            "rpiboot; it programs U1 over SWD (CM5 GPIO8/9 -> R315/R316 -> PA14/PA13) under "
            "connect-under-reset (GPIO25 holds NRST): a pin remap cannot shut it out, and an "
            "RDP level-1 lock is regressed to level 0 (mass erase) over the same SWD (the ROM "
            "loader is the normal path above). "
            "R232/R233 are 1k so a CM5 GPIO left as an input never fights R6/R7. An unpowered "
            "CM5 sees no voltage on these pins (CM5 datasheet 4.2.1 p.23, re-signed 2026-11-29 "
            "after manual review M18): GPIO25 and GPIO9 reach NRST / SWDIO through BSS138 pass "
            "gates Q230 / Q231, gate on CM5_3V3 (R330 / R331 10k to CM5_3V3 on the CM5 side); "
            "GPIO19 and GPIO8 meet R7 and PA14's pull-DOWN; PA9 stays analog while CM5_ON is low "
            "(FIRMWARE_NOTES). The USB hub U37 is powered through U45 only while CM5_3V3 is up. "
            "TP1-TP6 (SWD, NRST, BOOT0) stay for dead hardware "
            "(M9). NOT YET PROVEN ON A BOARD."))
    return out, q



# A4: the merged board's ICs, each pinout read against the maker's sheet (2026-11-18). U221's
# reading found pad 8 (VOUT) on GND -- fixed in brain.py the same day.
IC_PINOUTS = {
    "BSS138-7-F": (
        "Diodes Inc. BSS138 DS30144 (LCSC C40912) p.1 SOT23 Top View: D alone on one side, G and S "
        "on the two-lead side, G on the left -- JEDEC SOT-23 numbers the two-lead side 1, 2 and the "
        "single lead 3, so 1 G, 2 S, 3 D; KiCad SOT-23 as numbered -- Q230: 1 CM5_3V3 (gate), 2 "
        "CM5_MCU_RST (source, the CM5 side), 3 CM5_MCU_RST_G (drain, the MCU side); Q231 the same "
        "on CM5_SWDIO (read 2026-11-29)"),
    "SN74LVC1G139DCTR": (
        "TI SN74LVC1G139 ZHCSHF2E (Jan 2018, the Chinese edition of SCES602E) p.3 s5 DCT SM8 Top View "
        "+ Pin Functions: 1 A, 2 B, 3 Y3, 4 GND, 5 Y2, 6 Y1, 7 Y0, 8 VCC; KiCad "
        "SSOP-8_2.95x2.8mm_P0.65mm as numbered -- U214: 1 SEL_PED, 2 SEL_LEV, 3 FLSEL_MOT_N, 4 GND, "
        "5 FLSEL_LEV_N, 6 FLSEL_PED_N, 7 open (Y0 = none), 8 +3V3D (read 2026-11-26)"),
    "TLV6700DDCR": (
        "TI TLV6700 ZHCSHH1B (Nov 2019, the Chinese edition of SNVSAV2B) p.3 s6 DDC SOT-23-6 Top View "
        "+ Pin Functions: 1 OUTA (OD), 2 GND, 3 INA+, 4 INB-, 5 VDD, 6 OUTB (OD); KiCad TSOT-23-6 as "
        "numbered -- U215: 1 open (OUTA unused), 2 GND, 3 INA+ held at VDD, 4 OVP_SENSE, 5 V5_PRE, "
        "6 BST_UVLO (read 2026-11-26)"),
    "ISO7710FDR": (
        "TI ISO7710 datasheet SLLSER9E (Dec 2024) p.3 s4 Fig 4-2 (D, SOIC-8) + Pin Functions: 1 VCC1, "
        "2 IN, 3 VCC1, 4 GND1, 5 GND2, 6 OUT, 7 NC, 8 VCC2; pads as KiCad's SOIC-8 -- U34: 1/3 +3V3D, "
        "2 JACK_MODE, 4 GND, 5 AGND, 6 JACK_MODE_ISO, 7 NC, 8 +3V3_A (read 2026-11-18)"),
    "ISO7740DBQR": (
        "TI ISO774x datasheet SLLSEP4K p.4 Fig 4-1 (ISO7740 DBQ) + p.5 Table 4-1: 1 VCC1, 2 GND1, "
        "3-6 INA-IND, 7 NC, 8 GND1, 9 GND2, 10 EN2, 11-14 OUTD-OUTA, 15 GND2, 16 VCC2; pads as "
        "KiCad's QSOP-16 -- U33: 3->14 I2S_SDO, 4->13 POT_CS, 5->12 POT_SCK, 6->11 POT_SDI, "
        "10 EN2 +3V3_A (read 2026-11-18)"),
    "ISO7741DBQR": (
        "TI ISO774x datasheet SLLSEP4K p.4 Fig 4-2 (ISO7741 DBQ) + p.5 Table 4-1: 1 VCC1, 2 GND1, "
        "3-5 INA-INC, 6 OUTD, 7 EN1, 8 GND1, 9 GND2, 10 EN2, 11 IND, 12-14 OUTC-OUTA, 15 GND2, "
        "16 VCC2; pads as KiCad's QSOP-16 -- U32: 3->14 I2S_MCK, 4->13 I2S_CK, 5->12 I2S_WS, "
        "11 I2S_SDI_ISO->6 I2S_SDI, 7 EN1 +3V3D, 10 EN2 +3V3_A (read 2026-11-18)"),
    "LM5122MHX/NOPB": (
        "TI LM5122 datasheet SNVS954H p.4 s5 PWP pinout + pp.5-6 Pin Functions (20-pin): 1 SYNCOUT, "
        "2 OPT, 3 CSN, 4 CSP, 5 VIN, 6 UVLO, 7 SS, 8 SYNCIN/RT, 9 AGND, 10 FB, 11 COMP, 12 SLOPE, "
        "13 MODE, 14 RES, 15 PGND, 16 LO, 17 VCC, 18 SW, 19 HO, 20 BST, EP to ground; pads as "
        "KiCad's Texas_PWP0020A (EP = 21) -- U220: 2 OPT on GND (master: fsw is half the RT "
        "oscillator, p.24), 13 MODE floating (internal 0.15 V, diode emulation), 16 LO Q208, "
        "19 HO Q209, 20 BST C299 to SW (read 2026-11-18)"),
    "LMR33640DDDAR": (
        "TI LMR33640 datasheet SNVSB99C p.4 s6 Fig 6-1 + Table 6-1 (DDA): 1 PGND, 2 VIN, 3 EN, 4 PG, "
        "5 FB, 6 VCC, 7 BOOT, 8 SW, thermal pad AGND; pads as Steel:Texas_DDA0008_HSOP-8-1EP (EP = "
        "9) -- U5: 2/3 VSTBY (EN on VIN), 5 FB R11/R12, 6 BUCK_VCC C63, 7 BOOT C4 to SW, 8 SW L1, "
        "1/9 GND (read 2026-11-18)"),
    "LP2985-50DBVR": (
        "TI LP2985 datasheet SLVS522S p.3 s4 Fig 4-1 (DBV) + Table 4-1: 1 VIN, 2 GND, 3 ON/OFF, "
        "4 BYPASS, 5 VOUT; pads as KiCad's SOT-23-5 -- U31: 1/3 ISO9 (EN on VIN), 2 AGND, "
        "4 C163 10 nF, 5 +5V_A (read 2026-11-18)"),
    "TPS259470ARPWR": (
        "TI TPS25947 datasheet SLVSFC9C (May 2026) p.5 s5 Fig 5-1 (RPW top view) + Table 5-1: 1 EN/UVLO, "
        "2 OVLO, 3 AUXOFF, 4 FLT, 5 IN, 6 OUT, 7 DVDT, 8 GND, 9 ILM, 10 ITIMER; pads as "
        "Steel:Texas_RPW0010A (p.73 land pattern 4225183/A) -- U221: 1 EN5, 2 U21_OVLO, 3 U21_AUXOFF, "
        "4 FLT open, 5 +5V_RAW, 6 +5V_CM5, 7 DVDT open, 8 GND, 9 U21_ILM, 10 ITIMER open (read 2026-11-22); "
        "U36: 1 SVC_EN (Q20 off SVC_ID), 2 OVLO to GND, 3 AUXOFF open, 4 FLT open, "
        "5 V5_PRE, 6 SVC_VBUS, 7 DVDT open, 8 GND, 9 SVC_ILIM, 10 ITIMER open (read 2026-11-26)"),
    "TPS22965DSGR": (
        "TI TPS22965 datasheet SLVSBJ0F p.4 s6 (DSG top view) + Pin Functions: 1/2 VIN, 3 ON, "
        "4 VBIAS, 5 GND, 6 CT, 7/8 VOUT, thermal pad GND; pads as KiCad's Texas_DSG0008A (EP = 9) "
        "-- U221: 1/2 +5V_RAW, 3 EN5, 4 +3V3D, 5/9 GND, 6 CT floating, 7/8 +5V_SW (pad 8 was on "
        "GND until this reading) (read 2026-11-18)"),
    "TPS552892QWRYQRQ1": (
        "TI TPS552892-Q1 datasheet SLVSGT7 p.3 s5 Fig 5-1 + pp.3-4 Table 5-1: 1 EN/UVLO, 2 MODE, "
        "3 PG, 4 CC, 5 DITH/SYNC, 6 FSW, 7 VIN, 8 SW1, 9 PGND, 10 SW2, 11 VOUT, 12 ISP, 13 ISN, "
        "14 FB, 15 COMP, 16 CDC, 17 AGND, 18 VCC, 19 BOOT2, 20 BOOT1, 21 EXTVCC; pads as "
        "Steel:Texas_RYQ0021B against the p.37 land pattern -- U205: 2 MODE GND (auto PFM), "
        "5 DITH GND, 11/12 +5V_BB, 13 +5V_RAW (sense R between ISP/ISN), 18/21 VCC5, "
        "19/20 BOOT caps to SW2/SW1 (read 2026-11-18)"),
    "A127M05-0B30P51-H10A40": (
        "JXTCONN A127M05-0B30P51-H10A40 drawing (sheet 1/1, revision block blank; LCSC C41427104): "
        "a plain 1.27 mm 2xN SMD header, the maker numbers nothing -- pads follow KiCad's "
        "PinHeader_2x15_P1.27mm_Vertical_SMD (odd column -X, 1 / 2 across, n+-2 along) and J240's "
        "way n = pad n = ribbon wire n per harness.CONN_RIBBON; netlist matches all 30 ways "
        "(read 2026-11-18)"),
    "ACM2012-900-2P-T002": (
        "CND-tek ACM2012-900-2P-T002 T-CND datasheet p.1 (LCSC C55213549) schematic: windings 1-4 "
        "and 2-3, no polarity; top view 1/2 one end, 4/3 the other, as KiCad's "
        "L_CommonModeChoke_Coilank_ACM2012 -- FL3 / FL4: 1-4 D+ connector -> U17, 2-3 D- "
        "connector -> U17, each line through its own winding (read 2026-11-18; TDK's own sheet "
        "not fetched)"),
    "B0509S-1WR3": (
        "YLPTEC B_S-1WR3 datasheet rev A2.1 (2024-07-19) p.4 pin table: 1 -Vin, 2 +Vin, 3 -Vout, "
        "4 +Vout, pin 1 dotted, 2.54 pitch; the same order as Murata KDC_MEE1 p.14, pads as KiCad's "
        "Converter_DCDC_Murata_MEE1SxxxxSC_THT (pad 1 rect) -- U30: 1 GND, 2 V5_ISO, 3 AGND, "
        "4 ISO9_RAW. The sheet says the part's own label wins: check it on the first part in "
        "(read 2026-11-18)"),
    "DF40C-100DS-0.4V(51)": (
        "Raspberry Pi Compute Module 5 datasheet RP-008180-DS-8, Release 4 (build 19/11/2026), "
        "s4.2 Table 4, PDF pp.18-23: pins 1-100 "
        "on one connector, 101-200 on the other, odd / even across; pads as KiCad's "
        "Hirose_DF40C-100DS-0.4V_2x50_P0.4mm (pads 1 / 2 across) -- J201 pad n = CM5 pin n, "
        "J202 pad n = pin n+100: all 51 GND and 6 5V pins on GND / +5V_CM5, 84/86 3V3 and 78 "
        "GPIO_VREF on CM5_3V3, 103/105 GADGET, 134/136 MCU, 163/165 HUBU, 92 PWR_Button, "
        "93 nRPIBOOT; pin-1 placement from CM5IO via cm5_mech.py (read 2026-11-18; the citation "
        "corrected 2026-11-30 -- it named Release 3 and RP-008370-DS, which is the RP1's document)"),
}

def quality_notes(net_path):
    """The split's two declaration sets as ONE board's: J20 is gone, so every path, waiver and
    group that crossed it is restated end to end on this board."""
    import output_split as OS
    qp, qs = OS.quality("power", net_path), OS.quality("signal", net_path)
    q = {"pinouts": dict(qp["pinouts"], **qs["pinouts"])}
    q["pinouts"]["PZ1.27-2x10P TP"] = (
        "HX PZ1.27 family drawing (as the brain's PZ1.27-2x8P ZZ, LCSC C22438123, p.1; this is the "
        "family's SMD TP, C41376042): a plain straight two-row header, the maker numbers nothing -- the numbering is the footprint's "
        "(KiCad PinHeader_2x10_P1.27mm_Vertical_SMD: odd pads one row, even the other, 1 / 2 at "
        "one end) and the way order is this file's J4 block, which the optical board's end "
        "mirrors (IDC ribbon: wire n = pin n)")
    if MERGED:
        q["pinouts"].update(SERVICE_PINOUTS)
    # J8 (manual review M1, 2026-11-30): it had no record. The maker numbers nothing, as the
    # connector board's -04P record found, so the numbering is the footprint's and the board
    # prints a word at each pin.
    q["pinouts"]["DB2ERC-2.54-2P-GN"] = (
        "DORABO drawing DB2ERC-2.54-XXP-C, 2022.11.24, sheet 1/1, 'PCB Layout' view, as read for the "
        "4-way on the connector board (connector_board.py, 2026-11-30; the drawing is the series', "
        "XX = pin count): 2.54 pitch, 1.40 holes in one row, no pin "
        "numbers -- the numbering is the footprint's, Steel:DORABO_DB2ERC-2.54-02P_1x02_P2.54mm_"
        "Horizontal_Mated, pads 1 / 2 at 2.54 mm. J8: pad 1 AGND (the coil's return), pad 2 "
        "PICKUP_HOT; J8 is turned 180 deg on this board (on the kept board pad 1 is at KiCad "
        "(77.45, 75.46), pad 2 at (74.91, 75.46)). The silk says it: '1' at pad 1 on the front, '1 AGND' / '2 PICKUP_HOT' under the pins on the back "
        "(recorded 2026-11-30)")
    for k in [k for k in q["pinouts"] if "2x12_P1.27mm" in k]:
        del q["pinouts"][k]
    unc = dict(qp["unconnected"], **qs["unconnected"])
    for k in [k for k in unc if k.startswith("J[49]") or k.startswith("J[123]") or k == "U4"]:
        del unc[k]
    unc["J[1239].[AB]8"] = "USB-C sideband (SBU): USB 2.0 does not use it"
    if MERGED:
        # the service port and the merged power parts (A13, mV22/23: each idle on purpose)
        unc["J7.[AB]8"] = "service port USB-C sideband (SBU): USB 2.0 does not use it"
        unc["U35.4"] = "TUSB321 PORT floating = DRP (ZHCSDT2A pin table)"
        unc["U35.6"] = "TUSB321 VCONN_FAULT: no VCONN on a USB 2.0 port"
        unc["U35.7"] = "TUSB321 OUT1: current advertisement unread (U36 sets the limit)"
        unc["U35.8"] = "TUSB321 OUT2: as OUT1"
        unc["U35.11"] = "TUSB321 DIR: plug orientation unread (USB 2.0 needs none)"
        unc["U36.3"] = "TPS259470 AUXOFF: open drain, unused (SLVSFC9 Table 6-1)"
        unc["U36.4"] = "TPS259470 FLT: open drain, unused; the eFuse limits by itself"
        unc["U36.7"] = "TPS259470 DVDT open: fastest rise into C51 (SLVSFC9 Table 6-1)"
        unc["U36.10"] = "TPS259470 ITIMER open: default blanking (as U221)"
        unc["U37.[34]"] = "CH334P DS4 (DM4 DP4): one downstream port unused (DS3 is the H743's second link)"
        unc["U37.1[34]"] = "CH334P RESET#/CDP and PGANG: internal pull-ups, float (WCH V2.91 Fig 1-1)"
        unc["U39.1"] = "74LVC1G17W5-7 pin 1 is NC (Diodes DS35124 Rev. 8-2 p.1 Pin Assignments)"
        unc["U42.4"] = "TPS22918 CT floating: fastest rise"
        unc["U45.4"] = "TPS22918 CT floating: fastest rise (U37's hub rail, C52 / C53 only)"
        unc["U42.5"] = "TPS22918 QOD floating: no output discharge needed on U30's input"
        unc["U5.4"] = "LMR33640 PG: unread"
        unc["U205.4"] = "TPS552892 CC flag: unused"
        unc["U205.16"] = "TPS552892 CDC floating: no cable-droop lift (SLVSGT7 6.5)"
        if CM5_PROTECT == "efuse":
            unc["U221.4"] = "TPS259470 FLT: open drain, unused (SLVSFC9C Table 5-1)"
            unc["U221.7"] = "TPS259470 DVDT open: fastest rise, tR 0.17-0.35 ms (SLVSFC9C s6.7)"
            unc["U221.10"] = "TPS259470 ITIMER open: default blanking (SLVSFC9C s6.5 test condition)"
        else:
            unc["U221.6"] = "TPS22965 CT floating: fastest rise"
    q["unconnected"] = unc
    q["decoupling"] = qp["decoupling"]
    q["not_power"] = dict(qp["not_power"], **qs["not_power"])
    paths = [x for x in qp["power_paths"] if not str(x.get("from", "")).startswith("J20")
             and not any(str(t).startswith("J20") for t in x["to"])]
    paths += [x for x in qs["power_paths"] if not str(x.get("from", "")).startswith("J20")
              and x["net"] != "VBUS_OPT"]
    paths += [
        # the 5 V buck's output to its three loads, on this board now (the split sent it over J20)
        {"net": "V5_PRE", "from": "L1.2", "to": ["U15.1"], "amps": 1.8},
        {"net": "V5_PRE", "from": "L1.2", "to": ["R98.1"], "amps": 0.6},
        {"net": "V5_PRE", "from": "L1.2", "to": ["U30.2"], "amps": 0.3},
    ]
    if MERGED:
        paths[-1] = {"net": "V5_PRE", "from": "L1.2", "to": ["U42.1"], "amps": 0.3}
        paths += [
            {"net": "V5_ISO", "from": "U42.6", "to": ["U30.2"], "amps": 0.3},
            # the hub's switched 3.3 V (U45, manual review M18): U37's two supply pins
            {"net": "+3V3_HUB", "from": "U45.6", "to": ["U37.15", "U37.16"], "amps": 0.1, "split": True},
            # the service port (_service_port): the PC's 5 V in through the ideal diode, and
            # the expansion board's 1 A out through U36
            {"net": "SVC_VBUS", "from": "J7.A4", "to": ["Q8.1", "Q8.2", "Q8.3"], "amps": 1.5,
             "split": True},
            {"net": "VIN_BUS", "from": "Q8.5", "to": ["R112.1"], "amps": 1.5},
            {"net": "VIN_BUS", "from": "Q8.5", "to": ["D24.2"], "amps": 0.5},
            {"net": "VSTBY", "from": "D24.1", "to": ["U5.2", "U5.3"], "amps": 0.5,
             "split": True},
            {"net": "V5_PRE", "from": "L1.2", "to": ["U36.5"], "amps": 1.4},
            {"net": "SVC_VBUS", "from": "U36.6", "to": ["J7.A4"], "amps": 1.4},
        ]
    paths += [
        {"net": "+5V_OPT", "from": "U15.6", "to": ["J4.1", "J4.2"], "amps": 1.8, "split": True},
        {"net": "+3V3D", "from": "U21.2", "to": ["U17.10", "U16.6"], "amps": 0.005},
    ]
    # the port chokes (FL1 / FL2) sit between the connector's VBUS pins and the sense resistor
    chk = {"PA_VBUS": ("PA_VBUS_J", "FL1"), "PB_VBUS": ("PB_VBUS_J", "FL2")}
    keep = []
    for x in paths:
        if x["net"] in chk and str(x["from"]).startswith(("J1.", "J2.")):
            jn, fl = chk[x["net"]]
            keep.append(dict(x, net=jn, to=[fl + ".1"]))
        elif x["net"] in ("PA_VCC", "PB_VCC"):
            continue        # the shunt's far side: gone with the AP33772S (HUSB238, 2026-11-30)
        elif x["net"] in ("PA_VOUT", "PB_VOUT"):
            # the port switch is a P-FET now: source (1-3) on VBUS, DRAIN (5, the tab) on VOUT
            keep.append(dict(x, **{"from": str(x["from"]).replace(".1", ".5")}))
        elif MERGED and x["net"] == "VSTBY" and "U5.9" in x["to"]:
            # the split's U5 was the RNX VQFN (VIN on 2, 9, 10); the merged U5 is the DDA
            # HSOIC-8: VIN on 2, EN (tied to VIN) on 3, pad 9 is the thermal pad on GND
            keep.append(dict(x, to=["U5.2", "U5.3"]))
        else:
            keep.append(x)
    paths = keep + [{"net": n, "from": fl + ".4", "to": [r + ".1"], "amps": 5.0}
                    for n, fl, r in (("PA_VBUS", "FL1", "Q4"), ("PB_VBUS", "FL2", "Q5"))]
    if MERGED:
        paths, q = _merged_quality(paths, q)
    # ⚠ TWO 5 V RAILS WHOSE NAMES DO NOT SAY SO (bronner 2026-11-29). quality A1 allows a rail
    # 2 % of the volts in its NAME and 50 mV when the name has none: V5_PRE (the 5 V buck's
    # output) and VSTBY (the buck's input, 5 V at its least -- a PC's USB) were held to 50 mV
    # where +5V_x rails get 100. Stated here, the same 2 %.
    for x in paths:
        if x["net"] in ("V5_PRE", "VSTBY"):
            x.setdefault("max_drop_mv", 100.0)
    q["power_paths"] = _audit_amps(paths) if POWER_SIZING else paths
    # THE BUDGET (manual review M33, 2026-11-30; rule: sum <= rating / 1.5 on a first board):
    #   V5_PRE (U5, 4 A)       optical 1.08 + R98 / +3V3D 0.66 + U30 input 0.227 + arms 0.255 + 0.30
    #                          + relay, U35, U215, dividers 0.05 = 2.57 A, 64 %: holds, with nothing
    #                          on the service port's 5 V output
    #   +3V3D (U21, 1 A)       U1 0.48 + CAN 0.07 + hub 0.085 + logic 0.02 = 0.66 A, 66 %: holds, just
    #   U30 (111 mA)           audio side 80 mA max (41 typ) + R60 7.5-8.8 = 88-89 mA, 80 % (44 %
    #                          typical): MISSES the margin -- ACCEPTED (the note at R60, _ISO)
    #   +5V_A (U31, 150 mA)    about 80 mA max, 53 %: holds
    #   +3V3_A (U6, 600 mA)    about 60 mA, 10 %: holds
    #   +5V_CM5 (U205)         CM5 + its USB 16.7 W = 3.2 A against the 3.69 A minimum limit (R313):
    #                          87 % of the LIMIT, under half of the converter's 7 A switch rating
    #   +24V (boost, 4.5 A)    lights 1.70 A + motors about 0.4 A = 2.1 A, 47 %: holds
    # THE BUDGET's TWO CORRECTIONS (manual review M33, 2026-11-30). R98 carries the sum of the +3V3D
    # paths declared behind it (0.58 + 0.005 + 0.03 + 0.1 = 0.715 A, not 0.6); a panel port's diode
    # feeds U5 its input at a 9 V contract with the board's 2.57 A of 5 V load:
    # 2.57 x 5.02 / 0.9 / 8.5 = 1.69 A, not 1.5.
    for x in q["power_paths"]:
        if x["net"] == "V5_PRE" and x.get("to") == ["R98.1"]:
            x["amps"] = max(x["amps"], 0.72)
        elif x["net"] == "VSTBY" and x.get("from") in ("D14.1", "D16.1"):
            x["amps"] = max(x["amps"], 1.7)
    if POWER_SIZING and MERGED:
        # ⚠ THE SWITCH NODES WERE NOT POWER (brain_board fg/9m, 2026-11-21): no inductor net was in
        # power_paths, so SW5_1 routed 20.7 mm of 0.2 mm track through In2, SW5_2 never routed at
        # all, and L202 sat 10 mm from U205's SW bars. powercov (quality) now FAILs any net on an
        # inductor, power FET, shunt, fuse or connector power pin that is neither here nor exempt.
        q["power_paths"] += _SWITCH_PATHS
        q["power_exempt"] = dict(_POWER_EXEMPT)
        q["gate_drives"] = [dict(g) for g in _GATE_DRIVES]
        # the HF cap of each hot loop against its pins, on the IC's layer (quality A28; TI SLVSGT7
        # 8.4.1 for U205 -- both loops of a buck-boost switch; SNVSB99C 11.1 for U5; SNVS954H 11.1:
        # the boost's loop is the output cap across the two FETs)
        q["hot_loops"] = [
            {"name": "U205 VIN loop", "cap": "C218", "pins": ["U205.7", "U205.9"], "max_mm": 2.0},
            {"name": "U205 VOUT loop", "cap": "C230", "pins": ["U205.11", "U205.9"], "max_mm": 2.0},
            {"name": "U5 VIN loop", "cap": "C3", "pins": ["U5.2", "U5.1"], "max_mm": 2.0},
            {"name": "boost output loop", "cap": "C315", "pins": ["Q209.5", "Q208.1"], "max_mm": 2.0},
        ]
    # the port chip's supply net is P*_VIN since the HUSB238 (2026-11-30); P*_VCC, the far side of
    # the AP33772S's shunt, is gone -- still eight nets a port
    q["net_groups"] = [dict(g, nets_like=g["nets_like"].replace("VBUS|VCC|", "VBUS|VIN|"))
                       if "nets_like" in g else g for g in qp["net_groups"]]
    match = [m for m in qp["match"] + qs["match"] if m["name"] != "OPT"]
    if MERGED:
        import brain as BR
        fl = next(m for m in BR.BOARD_NOTES["match"] if m["name"] == "FLASH")
        # ⚠ THE FLASH LANE IS NOT A COUPLED PAIR (bronner 2026-11-29, kept board v1). Every target
        # on it is a CH32V203 -- full speed, 12 Mbps, 83 ns a bit, 4-20 ns edges -- and the lane
        # leaves the board on a ribbon. It taps three switches (U213, U210, U209) and twists
        # between the hub and the first; held to one layer and equal vias it never routed in any
        # fold or seed (FLASH_DP carried no copper). The router also couples ANY two-net match
        # group, so the lane is in neither diff_pairs nor a same-layer group: two plain nets, the
        # skew budget 60 mm (0.4 ns of an 83 ns bit; the kept board measures 26 mm), ten vias a
        # rail (it measures nine on FLASH_DM: three taps and the layer changes between them).
        match.append(dict(fl, same_layer=False, equal_vias=False, max_vias=10, max_skew_mm=60.0,
                          why="the hub's DS1 (U37) -> U213 / U210 / U209, the arm-flashing "
                          "switches: USB full speed only (CH32V203 targets, 12 Mbps, 83 ns a "
                          "bit) -- skew budgeted, not coupled, layer changes allowed"))
        for n, w in (("HUBU", "the CM5's USB3-1 2.0 lane -> the hub's upstream (U37)."),
                     ("HUB2", "the hub's DS2 (U37) -> the service-port switch (U38)."),
                     ("SVC", "the service port J7 -> U38: the expansion board, or a PC's "
                      "rpiboot in flash mode.")):
            match.append(dict(fl, name=n, nets=[n + "_DP", n + "_DM"], why=w + " " + BR._USB_HS))
        # the USB-C pairs' connector side, J1 / J2 -> FL3 / FL4: the same pair, a few mm long
        base = {m["name"]: m for m in match}
        for n in ("USBA", "USBB"):
            if n in base:
                match.append(dict(base[n], name=n + "_J", nets=[n + "_DP_J", n + "_DM_J"],
                                  why="%s's connector side, before its common-mode choke" % n))
    # 4 vias a rail: 2 was output_panel's short hub pairs; these hops run 65-116 mm on 4 layers (lead, 2026-11-17)
    match = [dict(m, max_vias=4, equal_vias=True, return_via_mm=1.0)
             if m.get("same_layer") and m.get("max_vias") == 2 and len(m.get("nets", ())) == 2 else m
             for m in match]
    # The long and the twisted high-speed pairs run F.Cu + In2.Cu, both over In1 (bronner 2026-11-29,
    # kept board v5): GADGET crosses the board under U1, USBB and SVC are twisted by their end
    # parts' pin order and untwist at a paired layer change. run_layers tells the router's pair
    # search which layers the pair may use; verify.py still holds the rails to one layer set, equal
    # vias and the same layer sequence.
    # U46 splits the CM5's OTG pair in three: the lane (GADGET, J202 -> U46) and its two legs
    _gad = next((m for m in match if m.get("name") == "GADGET"), None)
    if _gad is not None:
        match += [dict(_gad, name="GADP", nets=["GADP_DP", "GADP_DM"],
                       why="U46 -> U17, the panel leg of the CM5's gadget port. " + BR._USB_HS),
                  dict(_gad, name="GADS", nets=["GADS_DP", "GADS_DM"],
                       why="U46 -> U38, the service-port (flash) leg of the CM5's gadget port. " + BR._USB_HS)]
        _gad["why"] = "J202 -> U46, the lane of the CM5's gadget port, all on F.Cu. " + BR._USB_HS
    match = [dict(m, run_layers=["F.Cu", "In2.Cu"]) if m.get("name") in ("GADP", "USBB", "SVC") else m
             for m in match]
    # ⚠ THE H743's LINK TO THE CM5 IS FULL SPEED (bronner 2026-11-29, kept board v4). MCU_DP / MCU_DM
    # land on PA12 / PA11, OTG_FS: the H743 has no high-speed PHY without ULPI and none is fitted,
    # so the lane is 12 Mbps -- 83 ns a bit, 4-20 ns edges, a wavelength in metres. It was held
    # to the 480 Mbps budget (one layer, equal vias, a GND via within 1 mm of every layer change)
    # and failed A3 on four layer changes in the MCU-CM5 column where no return via fits. Skew
    # budgeted (60 mm is 0.4 ns), layer changes allowed, as the flash lane.
    match = [dict({k: v for k, v in m.items() if k != "return_via_mm"}, same_layer=False,
                  equal_vias=False, max_vias=8, max_skew_mm=60.0,
                  why="J202 (the CM5's USB3-0 2.0 lane) -> U1 PA11 / PA12, OTG_FS: USB full speed "
                      "only (12 Mbps, 83 ns a bit) -- skew budgeted, not coupled, layer changes allowed")
             if m.get("name") == "MCU" else m for m in match]
    # ⚠ THE SECOND LINK (owner 2026-12-07). One full-speed link cannot carry ten strings at 24 bit
    # (1440 bytes a 1 ms frame; a full-speed isochronous endpoint tops out at 1023), and ten at
    # 16 bit plus a stereo return is about 1 % over the periodic allowance. The H743's OTG_HS core
    # in full-speed mode (PB14 / PB15, its own transceiver) is a second device on the hub's DS3:
    # five strings + the return on MCU, five strings on MCU2 (about 800 and 570 us of 900). One
    # link at 44.1 kHz, 16 bit still works alone; the choice is firmware's. Full speed, so the
    # same budget as MCU.
    _mcu = next((m for m in match if m.get("name") == "MCU"), None)
    if _mcu is not None and MERGED:
        match.append(dict(_mcu, name="MCU2", nets=["MCU2_DP", "MCU2_DM"],
                          why="the hub's DS3 (U37.6 / .5) -> U1 PB15 / PB14, OTG_HS in full-speed "
                              "mode on its own transceiver: the second audio link to the CM5 (12 Mbps, "
                              "83 ns a bit) -- skew budgeted, not coupled, layer changes allowed"))
    return q, match


if __name__ == "__main__":
    brain_board()
    ERC()
    net_path = os.path.join(OUT_DIR, "brain_board.net")
    generate_netlist(file_=net_path)
    # CHANNEL SWAPS A ROUTE A/B ACCEPTED (pcbflow swaps.py, 2026-11-22): place_flow proposes them
    # in flow/pin_swaps.json; `swaps.py accept` records one in elec/pin_swaps_accepted.json and it
    # is applied to the written netlist here -- never hand-carried into the code above.
    _acc = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pin_swaps_accepted.json")
    if os.path.exists(_acc) and (json.load(open(_acc, encoding="utf-8")) or {}).get("brain_board"):
        try:
            from cadkit.pcbflow.swaps import apply_accepted
        except ImportError:
            raise SystemExit("brain_board: elec/pin_swaps_accepted.json lists swaps but the vendored "
                             "cadkit has no pcbflow/swaps.py -- sync cadkit")
        for _ln in apply_accepted(net_path, "brain_board", _acc):
            print(_ln)
    if not MERGED:
        netcheck.grounds_meet(net_path)        # R60 joins GND and PWR_GND
    netcheck.no_orphan_pins(net_path)
    notes = dict(BOARD_NOTES)
    q, match = quality_notes(net_path)
    notes["match"], notes["quality"] = match, q
    # the copper we ORDER (JLCPCB 6-layer: 1 oz outer, 0.5 oz inner = 0.035 / 0.0152 mm finished,
    # jlcpcb.com/impedance), stated here so quality's defaults never decide a power width. A
    # 1 oz inner order is a fab cost change -- the user's call; nothing needs it (lead 2026-11-25).
    q["copper_oz"], q["inner_oz"] = 1.0, 0.5
    # ASSEMBLY SPACING, ACCEPTED EXCEPTION (quality A34; lead ruling 2026-11-25). JLC RECOMMENDS
    # 1.0 mm between an 0402 / 0603 and a QFN, and QFN to QFN, extent to extent (jlcpcb.com/help/
    # article/minimum-spacing-for-smd-components, 2026-09-09) -- room for AOI and hand rework. These
    # pairs are under it on purpose: datasheet HF-loop placement, the cap at the pin (each IC's
    # layout section below, tools/datasheet.py). JLC's 1.0 mm is a recommendation; JLC's DFM review
    # is the check, and a part it flags moves. Spacings measured on q6c (2026-11-25). A34's HARD
    # floor -- IPC-7351B medium density, JLC's assembly terms -- has no exception and none is needed:
    # brain_board reads 0 under it (U13 / C82 is 0.83 by polygon; 0.35 was a bounding-box artefact).
    _a34 = "datasheet HF-loop placement; JLC 1.0 mm is a recommendation; JLC DFM review is the check, and a flagged part moves"
    q["waive"] = dict(q.get("waive") or {}, **{"A34:" + k: "%s (%s) -- %s" % (v[0], v[1], _a34) for k, v in {
        "C230/U205": ("0.56 mm", "TPS552892 VOUT HF 0402 at the VOUT bar, SLVSGT7 8.4.1 item 1, fig. 8-13"),
        "C220/U205": ("0.61 mm", "TPS552892 BOOT1 cap 'close to the IC', SLVSGT7 8.4.1 item 5"),
        "C323/U205": ("0.61 mm", "TPS552892 BOOT2 cap 'close to the IC', SLVSGT7 8.4.1 item 5"),
        "C315/Q208": ("0.64 mm", "LM5122 output HF cap in the primary switching loop, SNVS954H 10.1 p.44"),
        "Q208/Q209": ("0.61 mm", "LM5122 power MOSFETs in the primary switching loop, SNVS954H 10.1 p.44 / SNVU197 figs. 12-15"),
        "C329/U221": ("0.79 mm", "TPS259470A input ceramic bypass, SLVSFC9 p.58"),
        "C48/U35": ("0.84 mm", "TUSB321 '100-nF capacitor ... as close as possible to the VDD pin', p.14 item 2"),
        "C52/U37": ("0.81 mm", "CH334P 0.1 uF + 10 uF decoupling at the supply pin, datasheet p.4 pin table"),
        "C55/U38": ("0.79 mm", "TS3USB221 bypass 'as close as possible to the supply pin VCC', SCDS220 p.15"),
        "C117/U17": ("0.80 mm", "TS3USB221 bypass 'as close as possible to the supply pin VCC', SCDS220 p.15"),
        "C238/U210": ("0.80 mm", "TS3USB221A bypass 'as close to VCC pin as possible', SCDS277 p.16"),
        "C237/U209": ("0.80 mm", "TS3USB221A bypass 'as close to VCC pin as possible', SCDS277 p.16"),
        "C262/U213": ("0.80 mm", "TS3USB221A bypass 'as close to VCC pin as possible', SCDS277 p.16"),
        "C50/U36": ("0.79 mm", "TPS25947 IN bypass 'closest to the IN and GND terminals', minimum loop "
                               "area, SLVSFC9 p.60 s11.1 (p11, 2026-11-26)"),
    }.items()})
    # A7: I2C2 leaves on the optical ribbon (J4) and is pulled up at the far end -- one pair a bus.
    # (reworded 2026-11-30, manual review M20: it cited elec/optical.py R50 / R51, the OLD
    # self-contained optical board, which is not the far end of this ribbon)
    _i2c2 = ("the one pair of pull-ups is on the other end of the bus, by the J4 contract: "
             + J4_CONTRACT)
    q["waive"]["A7:I2C2_SCL"] = _i2c2
    q["waive"]["A7:I2C2_SDA"] = _i2c2
    # A22, as brain.py's J1 (lost in the merge's renumbering, 2026-11-26): the CM5 fixes J201's
    # way order, and its 3V3 outputs sit between its 5 V inputs.
    q["waive"]["A22:J201"] = ("the CM5's own pinout (RP-008180-DS-7): its 3V3 OUTPUT pins (78, 84, "
                              "86) sit beside its 5 V inputs on the module, and a carrier cannot "
                              "reorder a DF40 it mates with")
    # A17: the CM5's two DF40 sockets are a board-to-board mate, not a plug a person wires.
    _df40 = ("Hirose DF40 board-to-board socket: the CM5 module mates it, nobody plugs a wire into "
             "it. The module seats one way only, on its four M2.5 holes (cm5_mech.py checks every "
             "pad against them), so neither the way names nor the way-1 end is read off the silk")
    # The three 1.27 mm two-row ribbon headers (silk_pinout): a word per way does not fit at
    # 1.27 pitch, so the labeller prints each pinout block on the back (kicad_silk "on the back
    # for choice") and the way-1 mark on the part's own side -- read on p11 (2026-11-26):
    # "J205 pinout (back), J240 pinout (back), J4 pinout (back)", every way-1 mark front.
    _ribbon = ("1.27 mm two-row ribbon header: a word per way cannot be printed legibly at 1.27 mm "
               "pitch, so the pinout block is on the back (kicad_silk, silk_pinout) and the way-1 "
               "mark is on this side, which is what the person seating the ribbon needs; the "
               "way names are harness.py's way lists (J4 OPT_RIBBON, J205 UI_RIBBON, J240 "
               "CONN_RIBBON)")
    q["connector_labels"] = dict(q.get("connector_labels") or {},
                                 J201={"standard": _df40}, J202={"standard": _df40},
                                 **{r: {"back_only": _ribbon} for r in ("J4", "J205", "J240")})
    if LAYERS == 6:
        # VIA IN PAD (user decision 2026-11-23): the pins' congestion is decongested by dropping
        # each pin's via INTO its own land and spreading the escapes over the layers. JLC fills and
        # caps vias (POFV) free on 6+ layer boards, so a via in a land no longer wicks paste --
        # quality's via-in-pad checks accept it under fab.via_in_pad, and the router lifts the
        # own-land via ban from this same note (router.model via_in_pad).
        q["fab"] = dict(q.get("fab") or {}, via_in_pad=True)
        notes["order_options"] = dict(notes.get("order_options") or {},
                                      via_covering="Epoxy Filled & Capped (POFV) -- REQUIRED: vias in pads "
                                                   "(free on 6+ layers at JLC)")
        # WHAT THE ORDER FORM MUST SAY, so ORDER.txt states the stack-up the checks assumed (manual
        # review M12 / M29 / M37, 2026-11-30). quality.copper_oz / inner_oz are 1 / 0.5; HASL is not
        # offered at 6 layers; the tier test reads the mask colour; nothing here is impedance
        # CONTROLLED -- the USB 2.0 pairs are 0.2 / 0.2 mm on F.Cu and In2.Cu over In1, about 81 and
        # 98 ohm by the reviewer's field solver (uncalibrated), inside 90 ohm +-15 % on this stack-up.
        notes["order_options"].update(
            layers="6",
            thickness="1.6 mm",
            copper="1 oz outer, 0.5 oz inner",
            # (corrected 2026-11-30, manual review M12 / M30: it said "the fab's standard")
            stackup="JLC06161H-3313 (on JLC's impedance page for 6 layers, 1.6 mm: 3313 / 2116 / "
                    "3313 prepreg, 0.035 mm outer and 0.0152 mm inner copper; the page does not "
                    "mark a default -- if naming it makes the order a special stack-up, leave the "
                    "form's stack-up at its default: nothing here is impedance controlled)",
            finish="ENIG (HASL is not offered at 6 layers)",
            soldermask="green",
            impedance_control="none",
            # (2026-11-30, manual review M38: C64 became a 1206 and is now the nearest part)
            panel="no V-cut across the board: C64 (a 1206, 0.66 mm from the bottom edge, "
                  "perpendicular to it), C29 (0.76 mm, top edge), C6 (a 1206, 0.81 mm, bottom edge) "
                  "and C201 stand near its long edges; rails joined by mouse-bites only. J1 / J2 "
                  "overhang the -X edge by 2 mm: confirm on the order page before dropping edge "
                  "rails")
        # STANDARD, not Economic (order page, 2026-11-30): all parts are on the front and the
        # mask is green, but Economic takes at most 80 extended part types and this board has
        # 111. The page refused to go on until the tier was changed.
        q["assembly_tier"] = "standard"
    if POWER_SIZING:
        # ⚠ THE DESIGN RISE IS 20 C, NOT THE 10 C DEFAULT (lead 2026-11-20): the audited amps are
        # PD-contract and fuse CEILINGS, not continuous draw (the motors measure ~1 W), and a
        # 20 C rise at the ceiling is normal IPC-2152 practice in a vented instrument. At 10 C
        # the 6.5 A VIN asked 3.97 mm on outer copper; rPS_h1/h2 (held W48w seats) could not fit
        # it and left 46 nets open. 2 oz outer is the reserve, not adopted (a fab cost).
        q["temp_rise_c"] = 20.0
        q["temp_rise_cite"] = ("20 C at the audited ceilings (lead 2026-11-20): amps are contract / "
                               "fuse limits, not continuous draw; IPC-2152 practice, vented instrument")
        # power drawn at its IPC width (up to 4 mm) and on outer copper only
        notes["power_w_max"] = 4.0
        notes["net_layers"] = {x["net"]: ["F.Cu", "B.Cu"] for x in q["power_paths"]}
        # a switch node stays on its parts' layer: F.Cu only, so no via is possible (lead 2026-11-21)
        notes["net_layers"].update({x["net"]: ["F.Cu"] for x in q["power_paths"] if x.get("switch_node")})
    # The USB pairs routed COUPLED (router coupled.py) and priced as corridors in placement
    # (cadkit PCBFLOW_PAIR_CORRIDOR). As match groups only they were negotiated as loose nets:
    # A3 failed on layer sets and via counts (mV8). Each chain is the parts that carry both rails,
    # in order (lead, 2026-11-17; brain_board mV16 / mV16b).
    notes["diff_pairs"] = [
        {"nets": [n + "_DP" + j, n + "_DM" + j], "chain": ch, "width": 0.2, "gap": 0.2}
        for n, j, ch in (("GADGET", "", ["J202", "U46"]), ("GADP", "", ["U46", "U17"]),
                         ("GADS", "", ["U46", "U38"]), ("USBA", "", ["FL3", "U17"]),
                         ("USBB", "", ["FL4", "U17"]),      # MCU: full speed (_match_groups)
                         ("HUBU", "", ["J202", "U37"]),      # FLASH: full speed, not coupled (above)
                         ("HUB2", "", ["U37", "U38"]), ("SVC", "", ["J7", "U38"]),
                         ("USBA", "_J", ["FL3", "J1"]), ("USBB", "_J", ["FL4", "J2"]))]
    notes["pair_corridor"] = True      # placement prices each pair hop's corridor (cadkit place_init)
    if KELVIN_TIES:
        # Kelvin sense pairs run COUPLED, side by side to the shunt's ties (lead 2026-11-21). The
        # port chips' pairs went with the AP33772S (the HUSB238 has no shunt); U205's ISP5/ISN5 are
        # declared copper in the intent (its pins sit inside +5V_BB's frozen band). quality
        # sense_pairs gates every pair's separation along its length.
        notes["quality"]["sense_pairs"] = [
            {"nets": n, "max_sep_mm": 0.5, "end_mm": 1.2, "why": "Kelvin sense pair: coupled to the shunt"}
            for n in (["ISP5", "ISN5"], ["BST_CSP_K", "BST_CSN_K"])]
    # a small pour land's via array goes beside it, bridged: Q202.3 fed VIN_BRAIN's 10 A to In2 through one via (mV16)
    notes["pour_spill_small"] = True
    # The ICs' datasheet supply pins, by name (cadkit auto_decaps / quality A2, 2026-11-15): a
    # cap goes to the pin its description names, and a strap tied to a rail is not judged as a
    # supply. Pin tables: ST DS12110 Rev 11 Table 9 pp.64-87 (U1; pin 171 PDR_ON is a strap);
    # TI SLAS859C p.5 (U3; 17 XSMT is a strap, p.16); TI SLLSEP4K Table 4-1 p.5 (U32 ISO7741,
    # U33 ISO7740: 7 EN1 / 10 EN2 are straps, 0.1 uF at each VCC p.34 s8.3); ADI AD8400/8402
    # Rev. E Table 8 p.12 (U10: 6 is SHDN, a strap); Diodes DS39724 p.2 (U6 AP2112K: 3 EN is a
    # strap); TI SCDS277C Table 4-1 p.3 (U210 TS3USB221A, 0.1 uF at VCC p.14).
    u1 = {str(n): "VDD" for n in MCU_VDD}
    u1.update({"6": "VBAT", "38": "VREF+", "39": "VDDA", "114": "VDD33_USB"})
    notes["supply_pins"] = {
        "U1": u1,
        "U3": {"1": "CPVDD", "8": "AVDD", "20": "DVDD"},
        "U32": {"1": "VCC1", "16": "VCC2"},
        "U33": {"1": "VCC1", "16": "VCC2"},
        "U10": {"11": "VDD"},
        "U6": {"1": "VIN", "5": "VOUT"},
        "U210": {"10": "VCC"},
        # the service port (2026-11-17). U43 LM74700 is biased from ANODE (6); its CATHODE (4)
        # is VIN_BUS but only a sense input -- undeclared, auto_decaps ruled C96 (VIN_BUS HF
        # bypass, held by U16) and both VIN_BUS bulks at U43.4, 55 mm off (mV20). TUSB321
        # ZHCSDT2A: 12 VDD. TPS259470A SLVSFC9: 5 IN. CH334P: 15 V5, 16 VDD33. TS3USB221: 10
        # VCC. LVC1G17 (Nexperia Rev. 16 p.3 Table 3) / LVC2G06 SCES307J: 5 VCC. LVC06A SCAS596N: 14 VCC.
        # TPS22918: 1 VIN.
        "U43": {"6": "ANODE"},
        # USBLC6-2SC6 (ST DS5009): 5 VBUS is the array's rail reference; pins 1/3/4/6 are I/O and
        # 2 GND (quality A31 found U44 undeclared, so every SVC_VBUS pin counted, 2026-11-21)
        "U44": {"5": "VBUS"},
        "U35": {"12": "VDD"},
        "U36": {"5": "IN"},
        "U37": {"15": "V5", "16": "VDD33"},
        "U38": {"10": "VCC"},
        "U39": {"5": "VCC"},
        "U40": {"14": "VCC"},
        "U41": {"5": "VCC"},
        "U42": {"1": "VIN"},
        "U45": {"1": "VIN"},              # TPS22918 (U37's switch; ON on CM5_3V3 is a strap)
        # batch 1 (2026-11-17, read from the datasheets' pin tables). TLV9061 SBOS839N p.5
        # Table 5-1 (DBV): 5 V+ -- U11's pin 3 on VMID is IN+, not a supply. TPS2553 SLVS841G
        # p.4 Table 5-1 (DBV): 1 IN, "0.1 uF or greater ... as close to the IC as possible";
        # U212's pin 3 on CM5_3V3 is EN, a strap. LM74700-Q1 SNOSD17G p.3 Table 5-1: 6 ANODE
        # "anode of the diode and input power"; 4 CATHODE (VIN_BUS) and 3 EN (tied to ANODE)
        # are not supplies. INA226 SBOS547C p.3 Table 4-1: 6 VS; 8 VBUS, 9 IN-, 10 IN+ are
        # sense inputs. TS3USB221 SCDS220M p.3 (RSE): 10 VCC.
        "U7": {"5": "V+"}, "U8": {"5": "V+"}, "U9": {"5": "V+"}, "U11": {"5": "V+"},
        "U15": {"1": "IN"}, "U206": {"1": "IN"}, "U211": {"1": "IN"}, "U212": {"1": "IN"},
        "U18": {"6": "ANODE"}, "U19": {"6": "ANODE"},
        "U16": {"6": "VS"},
        "U17": {"10": "VCC"}, "U46": {"10": "VCC"}, "U209": {"10": "VCC"},
        # brain.py's U13 / U14 / U15 (2026-11-24) as merged. TS3USB221 SCDS220M p.3: 10 VCC.
        # SN74LVC1G139 ZHCSHF2E p.3: 8 VCC. TLV6700 ZHCSHH1B p.3: 5 VDD ("0.1-uF ceramic
        # capacitor close to this pin"); U215.3 on V5_PRE is INA+ held high, a strap.
        "U213": {"10": "VCC"}, "U214": {"8": "VCC"}, "U215": {"5": "VDD"},
        # batch 2 (2026-11-17). TS5A3159 SCDS174D p.3: 5 V+. TCAN3413 SLLSFS8A p.3 Table 4-1
        # (D): 3 VCC, 5 VIO. SN65HVD230 SLOS346O p.5: 3 VCC. LP2985 SLVS522S p.3 Table 4-1
        # (DBV): 1 VIN (>= 1 uF), 5 VOUT (>= 2.2 uF); 4 BYPASS is a noise cap, not a supply.
        # ISO7710 SLLSER9E p.3 (D): 1 and 3 VCC1, 8 VCC2. TPS22965 SLVSBJ0F p.4: 1-2 VIN
        # ("input bypass capacitor recommended"), 4 VBIAS; 7 / 8 VOUT are the switched output.
        # LM5122 SNVS954H pp.5-6 (20-pin PWP): 5 VIN, 17 VCC ("locally decouple to PGND").
        "U12": {"5": "V+"},
        "U202": {"3": "VCC", "5": "VIO"},
        "U203": {"3": "VCC"},
        "U31": {"1": "VIN", "5": "VOUT"},
        "U34": {"1": "VCC1", "3": "VCC1", "8": "VCC2"},
        **({"U221": {"5": "IN"}} if CM5_PROTECT == "efuse" else    # TPS25947 SLVSFC9C Table 5-1
           {"U221": {"1": "VIN", "2": "VIN", "4": "VBIAS"}}),
        "U220": {"5": "VIN", "17": "VCC"},
        # batch 3 (2026-11-17) -- every IC on a rail is now declared. STUSB4500 DS12499 table 1:
        # 24 VDD (through 10R, 2.2uF at the pin), 22 VSYS (+3V3D, 100 nF). PCM1808 SLES177B p.3: 3 VCC (5 V analog), 4 VDD
        # (3.3 V digital); 1 VREF is a reference decoupling node, not a supply. TPS552892-Q1
        # SLVSGT7 pp.3-4 Table 5-1: 7 VIN, 11 VOUT (the boost side's output caps close the
        # hot loop), 18 VCC ("more than 4.7 uF"); 12 ISP / 13 ISN are sense. AP2114H BCD Rev.
        # 2.2 p.3 (SOT-223 H): 3 VIN, 2 VOUT. B0509S-1WR3 YLPTEC B_S-1WR3 rev A2.1 p.4: 2 +Vin,
        # 4 +Vout. U5 LMR33640DDDAR (DDA) SNVSB99C p.4 Table 6-1: 2 VIN, 6 VCC (1 uF); 3 EN
        # on VSTBY is a strap.
        # STUSB4500 DS12499 p.4 table 1: 24 VDD, 22 VSYS (fig. 9: 1 uF at VDD)
        "U13": {"24": "VDD", "22": "VSYS"},
        "U14": {"24": "VDD", "22": "VSYS"},
        "U2": {"3": "VCC", "4": "VDD"},
        "U205": {"7": "VIN", "11": "VOUT", "18": "VCC"},
        "U21": {"3": "VIN", "2": "VOUT"},
        "U30": {"2": "+Vin", "4": "+Vout"},
        "U5": {"2": "VIN", "6": "VCC"},
    }
    import volts_decl                   # A16: generated by voltage_check.py --declare brain_board
    volts_decl.into(notes, "brain_board")
    import part_alternates
    part_alternates.stamp(notes)        # cadkit M42: alternates + waivers, one table (manual review 2026-11-30)
    with open(os.path.join(OUT_DIR, "brain_board.board.json"), "w") as f:
        json.dump(notes, f, indent=2)
    print("brain_board netlist written; %d open items" % len(BOARD_NOTES["open_items"]))
