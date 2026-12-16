"""Connector board R1 -- every field cable lands here, and so do the ten motor drivers. x1.

    python3.12 elec/connector_board.py       # -> elec/out/connector_board.{net,board.json}

WHAT CHANGED (owner, 2026-11-24 / 2026-11-29): the motors are raw NEMA 17s run OPEN LOOP.
Ten TMC2209 drivers and one CH32V203C8T6 sit on this board; the brain sends targets over bus A
(its U2 TCAN3413) and this MCU makes every STEP edge from a hardware timer compare. The board
it replaces was passive (ten 24 V + CAN terminals for SERVO42Ds; in git before this commit).

THE RIBBON IS THE BRAIN'S AS IT STANDS: J1 is harness.CONN_RIBBON way for way. The brain is not
ordered and not frozen (owner, 2026-11-30): a wider ribbon is open if it makes the pair of
boards better. Today this board lives on what the 30 ways carry:
  * +24V on four ways behind the brain's F4 (PPTC, 2 A hold / 4 A trip). It is the drivers'
    VM, and this board's only supply: a small buck makes 3.3 V from it.
  * bus A's pair, which the brain switches between CAN (U2) and the CM5's USB flash lane (U13).
  * both arms (pedal, lever) and both LED drops, passed straight through as before.

THE TEN MOTOR TERMINALS carry the two coils (harness.MOTOR_PHASES) on a 2.54 mm pluggable
screw terminal (DORABO DB2ERC header + DB2EK plug, both stocked). Owner 2026-11-30: "smaller is
better so long as it can handle the necessary gauge and current" -- the leads are 22 AWG at
1.4 A RMS; the 3.5 mm part (28-16 AWG, 8 A) was sized for neither. The 2.54 mm one takes
26-20 AWG at 5 A. ONE PLUG SIZE (owner 2026-12-04): the two LED leads (J4, J5) and the two arm
ports (J2, J3) are the same 2.54 mm part -- the LED lead is 3 A fused on a 5 A contact, and the
silk names every position.

SERVO42D (owner, 2026-11-30): supported as a PLAIN MOTOR only. Its four coil wires leave its
own blue terminal and go into a motor plug here; its driver board stays unpowered. No port
for running it closed loop: that needs 24 V and bus A at a plug, a second connector family on
the board, and the owner ruled it "not worth it". (Sharing a motor plug was looked at and
dropped: the driver's outputs swing 0-24 V on the very ways the CAN pair would use.)

24 V NEVER OVER 28 V AT A DRIVER (brain.V24_STACK): the active clamp is here, at the bulk.
TL431B (0.5 %) on a 0.1 % divider turns on a P-FET into 10 ohm of pulse resistors at 27.5 V.

FLASHING (cadkit PCB_QUALITY M43; the lever boards' way, on the ribbon's 30 ways). The host is the
brain's CM5, over bus A's pair switched to its USB lane. Nothing this MCU's firmware does is in
the path:
  * RESET is hardware: the two LED clocks (SCK, SCK_FOOT) both held HIGH for 0.3 s pull NRST
    low (D8, R20, C31, Q4). They idle low and never stay high together in LED traffic.
  * in reset every MCU pin floats: the pair goes to the MCU's USB pins (U5, S pulled low) and
    the CAN transceiver loses its supply (Q3), so the pair shows only what the brain put on it.
  * U6 reads the pair: a biased CAN bus holds BOOT0 low (the application), a USB host's
    pull-downs let it rise (the ROM loader on PB6 / PB7).
So: brain selects the lane, strobes the clocks, releases them; the loader answers. To leave,
the brain puts the pair back on CAN and strobes again.

FLAT ON THE FLOOR, component side up, mouths -Y, as the passive board was. The outline and the
M4 are PROVISIONAL until placed: see BOARD_NOTES.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = (os.environ.get("CONNECTOR_OUT")
           or os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"))
os.makedirs(OUT_DIR, exist_ok=True)
os.chdir(OUT_DIR)

from skidl import ERC, Net, Part, Pin, generate_netlist  # noqa: E402

import harness                                      # noqa: E402
import netcheck                                     # noqa: E402

P = Pin.types.PASSIVE
C0402, C0805, C1206 = ("Capacitor_SMD:C_0402_1005Metric", "Capacitor_SMD:C_0805_2012Metric",
                       "Capacitor_SMD:C_1206_3216Metric")
R0402, R0603 = "Resistor_SMD:R_0402_1005Metric", "Resistor_SMD:R_0603_1608Metric"
R1210, R2512 = "Resistor_SMD:R_1210_3225Metric", "Resistor_SMD:R_2512_6332Metric"
SOT23, SOT235 = "Package_TO_SOT_SMD:SOT-23", "Package_TO_SOT_SMD:SOT-23-5"
# every field plug (motors, arms, lights): DORABO DB2ERC-2.54-4P-GN header (C2927505) + DB2EK-2.54-4P-GN-S plug (C2927485,
# M1.6 slotted screws, 26-20 AWG, 5 A). The land is from DORABO's drawing (O1.40 holes, 2.54 pitch);
# the courtyard carries the mated plug, 16.2 mm in front of the pin row
TBM = "Steel:DORABO_DB2ERC-2.54-04P_1x04_P2.54mm_Horizontal_Mated"
RIBBON = "Connector_PinHeader_1.27mm:PinHeader_2x15_P1.27mm_Vertical_SMD"
# THE TMC2209's SLUG IS 3.7 +-0.1 SQUARE, NOT THE TMC2208's (datasheet rev 1.03 p.81: "These
# parameters differ to TMC2208 package!"). The board was first routed on KiCad's QFN-28 EP3.35:
# +24V copper and vias ended 1.8 mm from centre, under the rim of a grounded slug with only mask
# between (2026-12-04 pre-order validation). Steel:TMC2209_... is that footprint with the 3.7
# land (0.25 mm corner chamfers, for the corner vias) and the paste squares scaled to it.
TMC_FP = "Steel:TMC2209_QFN-28-1EP_5x5mm_P0.5mm_EP3.7x3.7mm"

MOTORS = 10
# ── THE MCU'S PINS (WCH CH32V203 datasheet V3.0 table 3-1-1 pp.15-17, the LQFP48 column) ────
# STEP is a timer compare output, never a software toggle (TMC2209 13.3: MicroPlyer "only
# works perfectly with a jitter-free STEP frequency"). CAN1 sits on its remap 2 (PB8 / PB9) and
# USBFS on PB6 / PB7, so TIM4 is spent; TIM2 CH3 (PA2) and TIM1 CH2 (PA9) are given to the
# drivers' UARTs. That leaves exactly ten compare pins:
STEP_PIN = ("PA0", "PA1", "PA3", "PA6", "PA7", "PB0", "PB1", "PA8", "PA10", "PA11")
STEP_TIM = ("TIM2_CH1", "TIM2_CH2", "TIM2_CH4", "TIM3_CH1", "TIM3_CH2", "TIM3_CH3", "TIM3_CH4",
            "TIM1_CH1", "TIM1_CH3", "TIM1_CH4")
# DIR is a level set long before the edge (20 ns is asked). PC13-PC15 sink 3 mA and are slow
# (the datasheet's note on the pins): enough for a CMOS input with a pull-down.
DIR_PIN = ("PC15", "PC14", "PC13", "PB11", "PB12", "PB13", "PB14", "PB15", "PA12", "PA15")
# The drivers' single-wire UART: four addresses a line (TMC2209 4.4), so three lines for ten.
# Each is a USART's TX pin in half-duplex (open drain, the pull-up below).
UART_PIN = (("A", "PA2", "USART2_TX", (1, 2, 3, 4)), ("B", "PA9", "USART1_TX", (5, 6, 7, 8)),
            ("C", "PB10", "USART3_TX", (9, 10)))
MCU_PINS = {"VBAT": 1, "PC13": 2, "PC14": 3, "PC15": 4, "OSC_IN": 5, "OSC_OUT": 6, "NRST": 7,
            "VSSA": 8, "VDDA": 9, "PA0": 10, "PA1": 11, "PA2": 12, "PA3": 13, "PA4": 14,
            "PA5": 15, "PA6": 16, "PA7": 17, "PB0": 18, "PB1": 19, "PB2": 20, "PB10": 21,
            "PB11": 22, "VSS_1": 23, "VDD_1": 24, "PB12": 25, "PB13": 26, "PB14": 27,
            "PB15": 28, "PA8": 29, "PA9": 30, "PA10": 31, "PA11": 32, "PA12": 33, "PA13": 34,
            "VSS_2": 35, "VDD_2": 36, "PA14": 37, "PA15": 38, "PB3": 39, "PB4": 40, "PB5": 41,
            "PB6": 42, "PB7": 43, "BOOT0": 44, "PB8": 45, "PB9": 46, "VSS_3": 47, "VDD_3": 48}
# TMC2209-LA (datasheet rev 1.03 pp.9-10, 2.2 Signal Descriptions)
TMC_PINS = {"OB2": 1, "ENN": 2, "GND_3": 3, "CPO": 4, "CPI": 5, "VCP": 6, "SPREAD": 7,
            "5VOUT": 8, "MS1_AD0": 9, "MS2_AD1": 10, "DIAG": 11, "INDEX": 12, "CLK": 13,
            "PDN_UART": 14, "VCC_IO": 15, "STEP": 16, "VREF": 17, "GND_18": 18, "DIR": 19,
            "STDBY": 20, "OA2": 21, "VS_22": 22, "BRA": 23, "OA1": 24, "NC_25": 25, "OB1": 26,
            "BRB": 27, "VS_28": 28, "EP": 29}


def _part(tag, name, value, desc, fp, pins):
    return Part(name=name, ref_prefix=tag.rstrip("0123456789"), ref=tag, tag=tag,
                dest="NETLIST", tool="skidl", value=value, description=desc, footprint=fp,
                pins=pins)


def _named(tag, value, desc, fp, pinmap):
    return _part(tag, value, value, desc, fp,
                 [Pin(num=n, name=nm, func=P) for nm, n in pinmap.items()])


def _two(tag, value, desc, a, b, fp, prefix="C"):
    p = _part(tag, prefix, value, desc, fp, [Pin(num=1, func=P), Pin(num=2, func=P)])
    a += p[1]
    b += p[2]
    return p


def _res(tag, value, desc, a, b, fp=R0402):
    return _two(tag, value, desc, a, b, fp, prefix="R")


def _cap(tag, value, desc, a, b, fp=C0402):
    return _two(tag, value, desc, a, b, fp)


def _ways(tag, value, desc, fp, ways, nets, power, mp=False):
    """A connector in the harness standard: each way to the net its NAME maps to."""
    harness.check_ways(ways, power, ("GND", harness.NC), where=tag)
    pins = [Pin(num=i + 1, name=n, func=P) for i, n in enumerate(ways)]
    if mp:
        pins.append(Pin(num="MP", name="MP", func=P))
    j = _part(tag, value, value, desc, fp, pins)
    for i, n in enumerate(ways):
        nets[n] += j[i + 1]
    if mp:
        nets["GND"] += j["MP"]
    return j


def connector_board():
    n = {k: Net(k) for k in ("GND", "+24V", "+24V_LED", "+3V3", "CANA_H", "CANA_L", "PED_H",
                             "PED_L", "LEV_H", "LEV_L", "+5V_PED", "+5V_LEV", "SCK", "SDT",
                             "SCK_FOOT", "SDT_FOOT")}
    for k in ("GND", "+24V", "+24V_LED", "+3V3", "+5V_PED", "+5V_LEV"):
        n[k].drive = Pin.drives.POWER
    gnd, v24, v24l, v33 = n["GND"], n["+24V"], n["+24V_LED"], n["+3V3"]
    can_h, can_l = n["CANA_H"], n["CANA_L"]

    # ── J1: the ribbon from the brain (brain_board.py J240), the same way order ─────────
    rib = {"V24": v24, "V24L": v24l, "GND": gnd, "CANA_H": can_h, "CANA_L": can_l,
           "PED_H": n["PED_H"], "PED_L": n["PED_L"], "LEV_H": n["LEV_H"], "LEV_L": n["LEV_L"],
           "V5_PED": n["+5V_PED"], "V5_LEV": n["+5V_LEV"], "SCK": n["SCK"], "SDT": n["SDT"],
           "SCK_FOOT": n["SCK_FOOT"], "SDT_FOOT": n["SDT_FOOT"]}
    harness.check_ways_2row(harness.CONN_RIBBON, ("V24", "V24L", "V5_PED", "V5_LEV"), where="J1")
    _ways("J1", "A127M05-0B30P51-H10A40", "the brain ribbon, 30-way 1.27 mm 2x15 IDC "
          "(harness.CONN_RIBBON; LCSC C41427104)", RIBBON, harness.CONN_RIBBON, rib,
          power=("V24", "V24L", "V5_PED", "V5_LEV"))
    _cap("C1", "22uF/50V", "ribbon 24 V bulk at J1 -- the brain's F4 / C122 are 0.3 m away",
         v24, gnd, "Capacitor_SMD:C_2220_5750Metric")

    # ── THE DRIVERS' BULK: two 220 uF 50 V polymers at VM ────────────────────────────────
    # TMC2209 p.10 VS: "Provide filtering capacity near pin"; the ribbon is 0.6 m of 30 AWG
    # behind a PPTC, so a move's current comes from here first. 50 V: the brain's D3 lets the
    # rail reach 37.6 V in a fault (brain.py C113 / C114, the same reasoning). 10 mm tall.
    for tag in ("C5", "C6"):
        _cap(tag, "MA50V220M10x10", "driver VM bulk, 220 uF 50 V polymer, 30 mohm, 3.1 A ripple, "
             "10 x 10 (LCSC C46550473). DO NOT SUBSTITUTE a wet electrolytic: the chopper "
             "ripple of ten drivers lands here", v24, gnd, "Capacitor_SMD:CP_Elec_10x10")

    # ── 24 V -> 3V3: LMR16006XDDCR, the R1 lever board's buck, part for part ─────────────
    # TI SNVSA24 section 6 (SOT-23-6): 1 CB, 2 GND, 3 FB, 4 SHDN, 5 VIN, 6 SW. SHDN floats =
    # enabled (internal pull-up). 60 V input: the fault level (37.6 V) is inside it. Load:
    # MCU ~25 mA, transceiver 17 mA dominant, ten VCC_IO at 30 uA, the rest microamps.
    # ⚠ THE HOLD-UP FOR THE POWER-FAIL SAVE COMES THROUGH THIS: the bulk above keeps VM over the
    # buck's 4 V minimum for seconds once the drivers are off, against a few ms of flash write.
    u2 = _named("U2", "LMR16006XDDCR", "60 V 0.6 A buck, 24 V -> 3V3 (LCSC C87080)",
                "Package_TO_SOT_SMD:SOT-23-6",
                {"CB": 1, "GND": 2, "FB": 3, "SHDN": 4, "VIN": 5, "SW": 6})
    sw, fb, cb = Net("BUCK_SW"), Net("BUCK_FB"), Net("BUCK_CB")
    v24 += u2["VIN"]
    gnd += u2["GND"]
    sw += u2["SW"]
    fb += u2["FB"]
    cb += u2["CB"]
    Net("U2_SHDN_NC").connect(u2["SHDN"])
    _two("L1", "FNR3015S470MT", "buck inductor, 47 uH 0.43 A, 3 x 3 x 1.5 (LCSC C167766)", sw, v33,
         "Inductor_SMD:L_Taiyo-Yuden_NR-30xx", prefix="L")
    d1 = _part("D1", "B5819W", "B5819W", "buck catch diode, Schottky 40 V 1 A (LCSC C8598)",
               "Diode_SMD:D_SOD-123", [Pin(num=1, name="K", func=P), Pin(num=2, name="A", func=P)])
    sw += d1["K"]
    gnd += d1["A"]
    _cap("C7", "4.7uF/50V", "buck input", v24, gnd, C1206)
    _cap("C8", "22uF/10V", "buck output", v33, gnd, C0805)
    _cap("C9", "100nF", "bootstrap, CB to SW", cb, sw)
    # VOUT = 0.765 V x (1 + 100 / 30.1) = 3.31 V
    _res("R1", "100k 1%", "buck feedback, top", v33, fb)
    _res("R2", "30k1 1%", "buck feedback, bottom", fb, gnd)

    # ── THE 28 V CLAMP (brain.V24_STACK "connector-board clamp") ─────────────────────────
    # A braking motor pushes current back into VM and the brain's boost cannot take it. U3
    # (TL431B, 2.495 V 0.5 %) watches VM through R31 over R32 + R33 (10k over 998R, 0.1 %:
    # the stack's 100 / 9.98 ratio at a tenth of the impedance, so the reference pin's 4 uA
    # moves the threshold 0.04 V and not 0.4). Above 27.5 V it pulls Q1's gate down through
    # R35 and Q1 loads VM with R36-R39: 10 ohm, 2.75 A, 76 W at the threshold.
    #   Q1 stays off below it: the TL431's 1 mA of minimum cathode current makes 1.0 V on R34,
    #     under the FET's 1.5 V minimum threshold; fully on, R34 / R35 put 10 V on the gate.
    #   Q5 is a cascode: the TL431's reference moves up to 2.7 mV for every volt on its cathode
    #     (SLVS543 dVref/dVKA), and a cathode left to follow VM (20-25 V) would lower the
    #     threshold by up to 0.55 V -- most of the room over the brain's OVP. Q5's gate sits at
    #     0.265 x VM (R40 / R47: 7.3 V), so the cathode stays at 4.3-6.3 V and the shift is
    #     0.11 V at most (brain.V24_STACK clamp_vka_v).
    #   The energy: brain.regen_energy(), 2.6 J at worst (ten motors stopped at once from top
    #     speed, nothing credited to winding loss), 0.65 J a resistor.
    u3 = _named("U3", "TL431BIDBZR", "VM clamp reference, 2.495 V 0.5 % (LCSC C41283). DO NOT "
                "SUBSTITUTE: the 0.5 % grade and this pin order", SOT23,
                {"CATHODE": 1, "REF": 2, "ANODE": 3})
    q1 = _named("Q1", "SQD50P06-15L", "VM clamp switch, P-channel 60 V (LCSC C3281500, the "
                "brain's Q2). DO NOT SUBSTITUTE: gate threshold 1.5 V minimum", "Package_TO_SOT_SMD:TO-252-2",
                {"G": 1, "D": 2, "S": 3})
    cl_ref, cl_mid, cl_k, cl_g, cl_d, cl_dm = (Net("CLAMP_REF"), Net("CLAMP_DIV"), Net("CLAMP_K"),
                                               Net("CLAMP_GATE"), Net("CLAMP_DUMP"), Net("CLAMP_DUMP_MID"))
    cl_ref += u3["REF"]
    cl_k += u3["CATHODE"]
    gnd += u3["ANODE"]
    q5 = _named("Q5", "2N7002", "clamp cascode: holds U3's cathode near 5 V (LCSC C8545)", SOT23,
                {"G": 1, "S": 2, "D": 3})
    cl_kd, cl_cg = Net("CLAMP_KD"), Net("CLAMP_CASC")
    cl_k += q5["S"]
    cl_kd += q5["D"]
    cl_cg += q5["G"]
    _res("R40", "100k 1%", "cascode gate divider, top", v24, cl_cg)
    _res("R47", "36k 1%", "cascode gate divider, bottom: 7.3 V at the threshold", cl_cg, gnd)
    v24 += q1["S"]
    cl_g += q1["G"]
    cl_d += q1["D"]
    _res("R31", "10k 0.1%", "clamp divider, top. DO NOT SUBSTITUTE: 0.1 % (brain.V24_STACK)",
         v24, cl_ref, R0603)
    _res("R32", "499R 0.1%", "clamp divider, bottom half. DO NOT SUBSTITUTE: 0.1 %", cl_ref, cl_mid, R0603)
    _res("R33", "499R 0.1%", "clamp divider, bottom half. DO NOT SUBSTITUTE: 0.1 %", cl_mid, gnd, R0603)
    _res("R34", "1k", "Q1 gate to source: off unless U3 conducts", v24, cl_g, R0603)
    _res("R35", "1k5", "Q5's drain to Q1's gate: 10 V of drive at most", cl_g, cl_kd, R0603)
    for tag, a, b in (("R36", cl_d, cl_dm), ("R37", cl_d, cl_dm), ("R38", cl_dm, gnd), ("R39", cl_dm, gnd)):
        _res(tag, "CRCW251210R0FKEGHP", "clamp load, 10R 1.5 W pulse-proof thick film (LCSC C2073542); "
             "four make 10 ohm. DO NOT SUBSTITUTE a general-purpose 2512: sized by pulse energy",
             a, b, R2512)

    # ── THE MCU: CH32V203C8T6 LQFP-48 (LCSC C3001172), as on the lever board ─────────────
    u1 = _named("U1", "CH32V203C8T6", "RISC-V MCU: ten STEP timers, CAN, USBFS loader (LCSC C3001172)",
                "Package_QFP:LQFP-48_7x7mm_P0.5mm", MCU_PINS)
    gnd += u1["VSSA"], u1["VSS_1"], u1["VSS_2"], u1["VSS_3"], u1["PB2"]     # PB2 = BOOT1, low
    v33 += u1["VBAT"], u1["VDDA"], u1["VDD_1"], u1["VDD_2"], u1["VDD_3"]
    nrst, boot0 = Net("NRST"), Net("BOOT0")
    osc1, osc2 = Net("OSC_IN"), Net("OSC_OUT")
    swdio, swclk = Net("SWDIO"), Net("SWCLK")
    nrst += u1["NRST"]
    boot0 += u1["BOOT0"]
    osc1 += u1["OSC_IN"]
    osc2 += u1["OSC_OUT"]
    swdio += u1["PA13"]
    swclk += u1["PA14"]
    y1 = _part("Y1", "Crystal", "TAXM8M4RFDCET2T", "HSE 8 MHz, CL 12 pF (LCSC C403948, the lever "
               "board's): CAN bit timing and the step timers want a crystal",
               "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", [Pin(num=i, func=P) for i in (1, 2, 3, 4)])
    osc1 += y1[1]
    osc2 += y1[3]
    gnd += y1[2], y1[4]
    _cap("C20", "15pF", "crystal load", osc1, gnd)
    _cap("C21", "15pF", "crystal load", osc2, gnd)
    _cap("C22", "100nF", "NRST filter", nrst, gnd)
    for tag in ("C23", "C24", "C25", "C26"):
        _cap(tag, "100nF", "MCU decoupling, one per VDD pair and VDDA", v33, gnd)
    _cap("C27", "4.7uF", "MCU bulk", v33, gnd)
    for tag, net, what in (("TP1", swdio, "SWDIO"), ("TP2", swclk, "SWCLK"), ("TP3", gnd, "GND"),
                           ("TP4", nrst, "NRST"), ("TP5", v33, "+3V3")):
        tp = _part(tag, "TestPoint", "debug pad", "debug pad -- %s; bare copper, no component "
                   "(debugging only: flashing is over bus A)" % what,
                   "TestPoint:TestPoint_Pad_D1.0mm", [Pin(num=1, func=P)])
        net += tp[1]

    # ── bus A: transceiver, the USB / CAN switch, the BOOT0 detector (lever_sensor.py's) ──
    # TCAN3413DR SOIC-8 (TI SLLSFS8 table 4-1): 1 TXD, 2 GND, 3 VCC, 4 RXD, 5 VIO, 6 CANL, 7 CANH,
    # 8 STB (pull-up inside; R3 holds it low = normal). It was an SN65HVD230 until 2026-12-04: that
    # part, unpowered, takes 100-350 uA at 7 V on each bus pin (SLOS346 p.8: 20-70 kohm to ground),
    # and in reset it hangs unpowered on the pair the BOOT0 detector reads -- see U6 below.
    can_tx, can_rx, v33_can = Net("CAN_TX"), Net("CAN_RX"), Net("+3V3_CAN")
    usb_dp, usb_dm = Net("USB_DP"), Net("USB_DM")
    usb_sel, xcvr_en_n = Net("USB_SEL"), Net("XCVR_EN_N")
    u4 = _named("U4", "TCAN3413DR", "bus A transceiver, 3.3 V, high impedance unpowered (LCSC C22433320)",
                "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
                {"D": 1, "GND": 2, "VCC": 3, "R": 4, "VIO": 5, "CANL": 6, "CANH": 7, "Rs": 8})
    can_tx += u4["D"], u1["PB9"]
    can_rx += u4["R"], u1["PB8"]
    gnd += u4["GND"]
    v33_can += u4["VCC"], u4["VIO"]
    can_l += u4["CANL"]
    can_h += u4["CANH"]
    rs = Net("U4_RS")
    rs += u4["Rs"]
    _res("R3", "10k", "transceiver STB held low: normal mode", rs, gnd)
    _cap("C28", "100nF", "transceiver decoupling", v33_can, gnd)
    # its supply, OFF until the application turns it on (PB4 low): powered, its receiver bias
    # would hold the pair near 2.3 V and wreck USB's single-ended states. AO3401A: 1 G, 2 S, 3 D
    q3 = _named("Q3", "AO3401A", "transceiver supply switch, off by default (LCSC C15127)", SOT23,
                {"G": 1, "S": 2, "D": 3})
    v33 += q3["S"]
    v33_can += q3["D"]
    xcvr_en_n += q3["G"], u1["PB4"]
    _res("R11", "100k", "holds the transceiver off until firmware", v33, xcvr_en_n)
    # TS3USB221ARSER (TI SCDS277C table 4-1): 1 1D+ 2 1D- 3 2D+ 4 2D- 5 GND 6 OE 7 D- 8 D+ 9 S
    # 10 VCC. D = the pair (CANA_H = D+: the brain's U13 puts the lane's D+ there), 1D = the
    # MCU's USBFS pins, 2D = the terminator. S is pulled LOW: USB until firmware says CAN.
    u5 = _named("U5", "TS3USB221ARSER", "USB / CAN-termination select on bus A's pair (LCSC C128396)",
                "Package_DFN_QFN:Texas_UQFN-10_1.5x2mm_P0.5mm",
                {"1D+": 1, "1D-": 2, "2D+": 3, "2D-": 4, "GND": 5, "OE": 6, "D-": 7, "D+": 8,
                 "S": 9, "VCC": 10})
    term_h, term_l = Net("TERM_H"), Net("TERM_L")
    usb_dp += u5["1D+"], u1["PB7"]
    usb_dm += u5["1D-"], u1["PB6"]
    term_h += u5["2D+"]
    term_l += u5["2D-"]
    can_h += u5["D+"]
    can_l += u5["D-"]
    gnd += u5["GND"], u5["OE"]
    v33 += u5["VCC"]
    usb_sel += u5["S"], u1["PB3"]
    _cap("C29", "100nF", "switch decoupling", v33, gnd)
    _res("R12", "100k", "S pull-down: USB until firmware says CAN", usb_sel, gnd)
    # THIS BOARD ENDS BUS A (the brain's R5 is the other end). 100 mW: a stuck-dominant
    # transceiver holds 3 V across it, 75 mW (lever_sensor.py R4, the same part)
    _res("R4", "120R 100mW", "bus A termination, on the pair only in CAN mode (Panasonic "
         "ERJ2RKF1200X, LCSC C413065)", term_h, term_l)
    # LMV331IDBVR (TI SLCS136V table 4-1): 1 IN+ 2 GND 3 IN- 4 OUT (open drain) 5 VCC.
    # IN- = 0.32 x CANA_H, IN+ = 0.30 V: the pair reads CAN above 0.94 V (0.62-1.01 V with
    # tolerances, offset and bias current). The brain's TCAN3413 holds an UNLOADED recessive bus
    # at 1.5 / 1.9 / 2.25 V behind 13-25 kohm (SLLSFS8 5.8); what loads it is this board's own
    # unpowered transceiver. An SN65HVD230 there pulled the worst case to 0.67 V -- under the
    # threshold: the board would start in the ROM loader at power-up. The TCAN3413 leaks 5 uA at
    # most (ILKG(IOFF)), U6's divider takes 1 uA: 1.3 V at the worst, 1.85 V typical.
    # a USB host's 15k pull-downs, or a floating pair (R14), hold it at 0. Read at reset only,
    # when this board's own transceiver is unpowered.
    u6 = _named("U6", "LMV331IDBVR", "bus-is-USB detector -> BOOT0 (LCSC C34731)", SOT235,
                {"IN+": 1, "GND": 2, "IN-": 3, "OUT": 4, "VCC": 5})
    sense, vth = Net("BUS_SENSE"), Net("BUS_VTH")
    vth += u6["IN+"]
    sense += u6["IN-"]
    boot0 += u6["OUT"]
    gnd += u6["GND"]
    v33 += u6["VCC"]
    _cap("C30", "100nF", "comparator decoupling", v33, gnd)
    _res("R13", "1M", "CANA_H into the detector", can_h, sense)
    _res("R14", "470k", "divides CANA_H; reads a floating pair as USB", sense, gnd)
    _res("R15", "100k", "threshold, 0.30 V", v33, vth)
    _res("R16", "10k", "threshold, 0.30 V", vth, gnd)
    _res("R17", "10k", "BOOT0 pull-up: high unless the bus is CAN", v33, boot0)
    for tag, net in (("D6", can_h), ("D7", can_l)):
        d = _part(tag, "TVS", "LESD5L5.0CT1G", "bus A clamp, pin to GND, 5 V 0.5 pF (LCSC C5274293): "
                  "the pair carries full-speed USB too, and the brain's switch is a 7 V part",
                  "Diode_SMD:D_SOD-523", [Pin(num=1, func=P), Pin(num=2, func=P)])
        net += d[1]
        gnd += d[2]

    # ── THE HARDWARE RESET: both LED clocks high for 0.3 s ──────────────────────────────
    # D8 (BAT54A, common anode) is a wired AND: RST_AND follows the LOWER clock through 1k.
    # R20 charges C31 only while BOTH are high (1M x 100 nF: Q4's 1.0-2.5 V threshold after
    # 20-130 ms); either clock going low empties it in 0.1 ms. In LED traffic a clock is low
    # every microsecond, so the node never leaves a diode drop. R21 / R22 hold the clocks low
    # when the brain's MCU is in reset and lets them float.
    # BAT54A SOT-23: 1, 2 the cathodes, 3 the common anode. 2N7002 SOT-23: 1 G, 2 S, 3 D.
    rst_and, rk1, rk2 = Net("RST_AND"), Net("RST_K1"), Net("RST_K2")
    d8 = _named("D8", "BAT54A", "reset strobe AND: both LED clocks high (LCSC C181199)", SOT23,
                {"K1": 1, "K2": 2, "A": 3})
    rst_and += d8["A"]
    rk1 += d8["K1"]
    rk2 += d8["K2"]
    _res("R18", "1k", "reset strobe: SCK into the AND", n["SCK"], rk1)
    _res("R19", "1k", "reset strobe: SCK_FOOT into the AND", n["SCK_FOOT"], rk2)
    _res("R20", "1M", "reset strobe charge: 0.1 s with both clocks high", v33, rst_and)
    _cap("C31", "100nF", "reset strobe time", rst_and, gnd)
    _res("R21", "100k", "SCK low when the brain lets it float", n["SCK"], gnd)
    _res("R22", "100k", "SCK_FOOT low when the brain lets it float", n["SCK_FOOT"], gnd)
    q4 = _named("Q4", "2N7002", "reset strobe: pulls NRST low (LCSC C8545)", SOT23,
                {"G": 1, "S": 2, "D": 3})
    rst_and += q4["G"]
    gnd += q4["S"]
    nrst += q4["D"]

    # ── VM sense: the power-fail interrupt and the clamp's witness ──────────────────────
    # 100k / 10k: 28 V reads 2.55 V, the 37.6 V fault 3.42 V (PA4 is not 5 V tolerant: VDD + 0.3).
    # The ADC's analog watchdog on this pin is the power-fail detect: drivers off, then save.
    vm_sns = Net("VM_SENSE")
    vm_sns += u1["PA4"]
    _res("R25", "100k 1%", "VM sense, top", v24, vm_sns)
    _res("R26", "10k 1%", "VM sense, bottom", vm_sns, gnd)
    _cap("C32", "100nF", "VM sense filter", vm_sns, gnd)

    # ── THE TEN DRIVERS ─────────────────────────────────────────────────────────────────
    enn, diag_or = Net("DRV_ENN"), Net("DIAG_OR")
    enn += u1["PB5"]
    diag_or += u1["PA5"]
    # "Start with ENN=high!" (TMC2209 p.12): off until the MCU has written every driver
    _res("R23", "4k7", "ENN pull-up: every driver off in reset (ten inputs at 10 uA leakage drop 1.0 V "
         "in 10k: 2.30 V against VIH 2.31 V; 4k7 leaves 2.83 V)", v33, enn)
    _res("R24", "10k", "DIAG_OR pull-down", diag_or, gnd)
    uart = {}
    for k, (g, pin, _fn, _members) in enumerate(UART_PIN):
        tx, line = Net("UART_%s_TX" % g), Net("UART_%s" % g)
        tx += u1[pin]
        # TMC2209 4.3 / figure 4.1: 1k between the MCU and PDN_UART, so a driver's reply
        # overrules the MCU's pin whatever that pin is doing
        _res("R%d" % (41 + k), "1k", "driver UART %s: series, figure 4.1" % g, tx, line)
        _res("R%d" % (44 + k), "10k", "driver UART %s: pull-up for the open-drain (half-duplex) TX" % g,
             v33, tx)
        uart[g] = line
    group = {m: (g, i) for g, _p, _f, members in UART_PIN for i, m in enumerate(members)}
    diags = []
    for m in range(1, MOTORS + 1):
        b = 100 + 10 * m
        u = _named("U%d" % (10 + m), "TMC2209-LA-T", "motor %d driver, step/dir + UART (LCSC C2150710)" % m,
                   TMC_FP, TMC_PINS)
        ph = {x: Net("M%d_%s" % (m, x)) for x in harness.MOTOR_PHASES}
        # way 1 takes OA2 and way 2 OA1: with the driver's bridge side toward the header the
        # four outputs then reach the four ways in order, uncrossed (OA2 is the corner pin).
        # Which end of a coil is "1" only sets the direction, which is firmware's
        ph["A1"] += u["OA2"]
        ph["A2"] += u["OA1"]
        ph["B1"] += u["OB1"]
        ph["B2"] += u["OB2"]
        _ways("J%d" % (10 + m), "DB2ERC-2.54-4P-GN", "motor %d (string %d): the two coils; 2.54 mm "
              "pluggable header, its DB2EK plug takes the wires on M1.6 slotted screws (LCSC "
              "C2927505 / C2927485)" % (m, m), TBM, harness.MOTOR_PHASES, ph, power=())
        v24 += u["VS_22"], u["VS_28"]
        # pin 25 "may be connected to GND for better PCB routing"; CLK to GND = internal clock;
        # STDBY low = awake (standby would lose the microstep counter); SPREAD low = StealthChop
        # until the UART says otherwise
        gnd += u["GND_3"], u["GND_18"], u["EP"], u["NC_25"], u["CLK"], u["STDBY"], u["SPREAD"]
        # VREF at VCC_IO: any level from 2.5 V up is full scale (p.50), and it may not pass
        # VCC_IO by 10 % (p.72)
        v33 += u["VCC_IO"], u["VREF"]
        enn += u["ENN"]
        g, addr = group[m]
        uart[g] += u["PDN_UART"]
        (v33 if addr & 1 else gnd).connect(u["MS1_AD0"])
        (v33 if addr & 2 else gnd).connect(u["MS2_AD1"])
        step, dirn, diag = Net("STEP%d" % m), Net("DIR%d" % m), Net("DIAG%d" % m)
        step += u["STEP"], u1[STEP_PIN[m - 1]]
        dirn += u["DIR"], u1[DIR_PIN[m - 1]]
        diag += u["DIAG"]
        diags.append(diag)
        Net("U%d_INDEX_NC" % (10 + m)).connect(u["INDEX"])
        cpo, cpi, vcp, v5, bra, brb = (Net("M%d_%s" % (m, x)) for x in ("CPO", "CPI", "VCP", "5V", "BRA", "BRB"))
        cpo += u["CPO"]
        cpi += u["CPI"]
        vcp += u["VCP"]
        v5 += u["5VOUT"]
        bra += u["BRA"]
        brb += u["BRB"]
        _cap("C%d" % b, "100nF/50V", "motor %d VS bypass at pin 28" % m, v24, gnd)
        _cap("C%d" % (b + 1), "10uF/50V", "motor %d VS bulk at the driver" % m, v24, gnd, C1206)
        _cap("C%d" % (b + 2), "22nF/50V", "motor %d charge pump, CPO to CPI (p.9)" % m, cpo, cpi)
        _cap("C%d" % (b + 3), "100nF/50V", "motor %d charge pump reservoir, VCP to VS (p.9)" % m, vcp, v24)
        _cap("C%d" % (b + 4), "4.7uF", "motor %d 5VOUT (p.9: 2.2 to 4.7 uF at the pin)" % m, v5, gnd)
        _cap("C%d" % (b + 5), "100nF", "motor %d VCC_IO bypass" % m, v33, gnd)
        # 0.11 ohm: 1.77 A RMS at full scale (p.50 formula, VFS 0.325 V, + 20 mohm inside),
        # 0.34 W there and 0.22 W at the 1.4 A the driver holds; a 0.5 W 1210
        for tag, net, coil in (("R%d" % b, bra, "A"), ("R%d" % (b + 1), brb, "B")):
            _res(tag, "0R11 1% 0.5W", "motor %d coil %s sense, 110 mohm 0.5 W (LCSC C407220). DO NOT "
                 "SUBSTITUTE: the value sets the full-scale current" % (m, coil), net, gnd, R1210)
    # DIAG: high on a driver error or stall. Ten into one pin through five BAV70s (common
    # cathode: 1, 2 the anodes, 3 the cathode); which driver it was is read over the UART.
    for i in range(MOTORS // 2):
        d = _named("D%d" % (11 + i), "BAV70", "DIAG OR, motors %d and %d (LCSC C68978)" % (2 * i + 1, 2 * i + 2),
                   SOT23, {"A1": 1, "A2": 2, "K": 3})
        diags[2 * i] += d["A1"]
        diags[2 * i + 1] += d["A2"]
        diag_or += d["K"]

    # ONE PLUG SIZE (owner 2026-12-04): "for the lever connectors on the connector board we should use the
    # smallest connector we have, the same one on the lever boards. Yes you can plug a lever into a motor
    # slot but you could screw those wires in just as easily. The board layout makes it quite clear", and
    # of the lights, once 22 AWG at 1.70 A (3 A fuse) was shown to fit the 5 A, 26-20 AWG plug: "Let's go
    # one plug size". So J2 - J5 are the motors' header. What that gives up: a 24 V light plug now fits a
    # 5 V arm port and a motor port; only the silk and the layout say which is which.
    # ── J2 / J3: bus B, the pedal and lever arms (5 V), passed through ─
    for tag, h, l, v5n, what, cbk, d_h, d_l in (
            ("J2", "PED_H", "PED_L", "+5V_PED", "PEDAL", "C2", "D2", "D3"),
            ("J3", "LEV_H", "LEV_L", "+5V_LEV", "LEVER", "C3", "D4", "D5")):
        _ways(tag, "DB2ERC-2.54-4P-GN", "bus B, the %s arm -- 5 V, the motors' 2.54 mm pluggable header "
              "at the +Y edge, mouth toward -Y; its DB2EK plug takes the wires on M1.6 slotted screws" % what,
              TBM, harness.PH_PINOUT,
              {"V5": n[v5n], "GND": gnd, "CAN_H": n[h], "CAN_L": n[l]}, power=("V5",))
        _cap(cbk, "10uF/16V", "%s arm bulk at %s" % (what.lower(), tag), n[v5n], gnd, C0805)
        for dt, net in ((d_h, n[h]), (d_l, n[l])):
            d = _part(dt, "ESD5B5.0ST1G", "ESD5B5.0ST1G", "bus B ESD clamp, arm pin to GND "
                      "(LCSC C93623)", "Diode_SMD:D_SOD-523", [Pin(num=1, func=P), Pin(num=2, func=P)])
            net += d[1]
            gnd += d[2]

    # ── J4 / J5: the lights (fused 24 V at the brain), the motors' pluggable terminal ────
    _ways("J4", "DB2ERC-2.54-4P-GN", "to fret_led J1 -- 24 V and SPI (harness.LED_DROP); the motors' 2.54 mm "
          "pluggable header, its DB2EK plug takes the wires on M1.6 slotted screws", TBM,
          harness.LED_DROP, {"V24": v24l, "GND": gnd, "SCK": n["SCK"], "SDT": n["SDT"]},
          power=("V24",))
    _ways("J5", "DB2ERC-2.54-4P-GN", "foot light out -- 24 V and SPI (harness.LED_DROP); the motors' 2.54 mm "
          "pluggable header, its DB2EK plug takes the wires on M1.6 slotted screws", TBM,
          harness.LED_DROP, {"V24": v24l, "GND": gnd, "SCK": n["SCK_FOOT"], "SDT": n["SDT_FOOT"]},
          power=("V24",))
    _cap("C4", "10uF/50V", "lighting 24 V bulk at J4 / J5", v24l, gnd, C1206)


FIRMWARE_NOTES = (
    "STEP edges come from timer compare outputs only: " + ", ".join(
        "M%d %s (%s)" % (i + 1, p, t) for i, (p, t) in enumerate(zip(STEP_PIN, STEP_TIM))) + ".",
    "DIR: " + ", ".join("M%d %s" % (i + 1, p) for i, p in enumerate(DIR_PIN))
    + ". PC13-PC15 are slow 3 mA pins: set DIR at least 1 ms before the first STEP edge.",
    "Driver UARTs, half-duplex on the TX pin, open drain: " + "; ".join(
        "%s on %s (%s), motors %s at addresses 0.." % (g, p, f, "-".join(str(x) for x in (m[0], m[-1])))
        + str(len(m) - 1) for g, p, f, m in UART_PIN) + ".",
    "PB5 = DRV_ENN (high = every bridge off, pulled up). Write GCONF, CHOPCONF and IHOLD_IRUN to "
    "all ten before it goes low. Sense resistors are 0R11: 1.77 A RMS at IRUN 31, vsense 0. KEEP IRUN AT 24 OR UNDER (1.38 A RMS): "
    "the QFN's design guideline is 1.4 A RMS a coil (TMC2209 p.72), and the copper is declared at that.",
    "PA5 = DIAG_OR (any driver's DIAG); read DRV_STATUS over the UART to find which.",
    "PA4 = VM / 11. Arm the ADC analog watchdog as the power-fail detect: on a falling VM raise "
    "ENN, then save position and phase to flash. The bulk holds 3.3 V up for seconds.",
    "CAN1 on remap 2 (PB8 RX / PB9 TX). PB3 high = the pair is CAN (terminator in), PB4 low = "
    "transceiver powered; both float in reset = USB loader pins on the pair.",
    "BRAIN SIDE: the LED clocks (SCK, SCK_FOOT) idle LOW. Both held high for 0.3 s resets this "
    "board's MCU; with bus A's lane on USB it comes up in the ROM loader, on CAN in its application.",
    "THE BRAIN'S F4 HOLDS 2 A: ten motors at 1.4 A RMS standing still are about 35 W (1.5 A). "
    "Drop to a hold current or freewheel between moves, and stagger moves of many strings.",
)

_MOT = list(range(1, MOTORS + 1))
_DRV = ["U%d" % (10 + m) for m in _MOT]
_TI_230 = ("TI SN65HVD230 datasheet SLOS346O (rev. Apr 2018) p.5 D-package top view + Pin Functions table: "
           "1 D, 2 GND, 3 VCC, 4 R, 5 Vref, 6 CANL, 7 CANH, 8 RS")
QUALITY = {
    # A17: where a connector's names are, when they are not all on its own face
    "connector_labels": dict(
        {"J1": {"back_only": "30 ways at 1.27 mm: the 15-line block has no room among J2 / J3, their "
                             "clamps and C1; printed behind J1, way-1 mark on the front"}},
        **{"J%d" % (10 + m): {"back_if_full": "the front row stands at the -Y edge with its plug past it: "
                                              "the band in front of the header, where rows 2 and 3 carry "
                                              "their letters, is off the board, and behind it is the "
                                              "driver. The four letters are in a block; way 1 has its dot"}
           for m in range(1, 6)}),
    "unmatched_ok": {
        "USB_DP": "full speed, 12 Mbit/s, and only for WCH's ROM loader: a bit is 83 ns and U5 -> MCU is "
                  "under 20 mm, 0.1 ns end to end, so no skew it could have is 1 % of a bit (the lever "
                  "board's reasoning, the same parts)",
    },
    # A1 / A26. The motors' 24 V is behind the brain's F204 (PPTC, 2 A hold, 4 A trip): the four
    # ribbon ways share it, 1 A a contact. On this board it lands on the In2 plane at the bulk.
    # A driver's supply current is its coil current at most: 1.77 A RMS at full scale. The clamp
    # carries 27.8 V / 10 ohm = 2.8 A for the 25 ms of a ten-motor stop. The coils are declared at
    # 1.4 A RMS, not the sense resistors' 1.77 A full scale: p.72 gives 1.4 A as the QFN's figure.
    "power_paths": (
        [{"net": "+24V", "from": "J1.%d" % w, "to": ["C1.1"], "amps": 1.0} for w in harness.ribbon_ways("V24")]
        # the trunk at F204's 2 A HOLD, the figure the brain declares for the ribbon (brain_board.py
        # "+24V_RIB": it trips above). The plane round J1 is a field of the ribbon's own vias
        + [{"net": "+24V", "from": "C1.1", "to": ["C5.1", "C6.1"], "amps": 2.0}]
        # a VS pin feeds one bridge, and the bridge chops: its supply current is the coil's times the
        # root of the duty, 1.4 A x sqrt(2.8 V / 24 V) = 0.5 A RMS, the pulses out of C(b) at the pin
        + [{"net": "+24V", "from": "C6.1", "to": ["U%d.%d" % (10 + m, pin)], "amps": 0.7}
           for m in _MOT for pin in (22, 28)]
        + [{"net": "+24V", "from": "C5.1", "to": ["Q1.3"], "amps": 2.8},
           {"net": "CLAMP_DUMP", "from": "Q1.2", "to": ["R36.1", "R37.1"], "amps": 2.8},
           {"net": "CLAMP_DUMP_MID", "from": "R36.2", "to": ["R38.1", "R39.1"], "amps": 2.8},
           {"net": "+24V", "from": "C5.1", "to": ["U2.5"], "amps": 0.1},
           {"net": "BUCK_SW", "from": "U2.6", "to": ["L1.1", "D1.1"], "amps": 0.3},
           # MCU ~25 mA, transceiver 17 mA (52 while it drives), the rest under 5 mA: 0.15 A with margin
           {"net": "+3V3", "from": "L1.2", "to": ["U1.1", "U1.9", "U1.24", "U1.36", "U1.48", "Q3.2", "U5.10", "U6.5"]
            + ["U%d.15" % (10 + m) for m in _MOT], "amps": 0.15},
           {"net": "+3V3_CAN", "from": "Q3.3", "to": ["U4.3", "U4.5"], "amps": 0.06}]
        # each coil way: 1.4 A RMS, the QFN's design guideline (TMC2209 p.72 IRMS) and FIRMWARE_NOTES' IRUN cap
        + [{"net": "M%d_%s" % (m, w), "from": "U%d.%d" % (10 + m, pin), "to": ["J%d.%d" % (10 + m, way)], "amps": 1.4}
           for m in _MOT for w, pin, way in (("A1", 21, 1), ("A2", 24, 2), ("B1", 26, 3), ("B2", 1, 4))]
        + [{"net": "M%d_BR%s" % (m, x), "from": "U%d.%d" % (10 + m, pin), "to": ["R%d.1" % (100 + 10 * m + k)], "amps": 1.4}
           for m in _MOT for x, pin, k in (("A", 23, 0), ("B", 27, 1))]
        # the lights: fused 3 A at the brain (F203, four ways); every zone full white is 1.70 A
        + [{"net": "+24V_LED", "from": "J1.%d" % harness.ribbon_ways("V24L")[0], "to": ["J4.1", "J5.1"], "amps": 3.0}]
        # each arm's 5 V: the brain's limiter on each (U206 / U211) is declared 0.5 A
        + [{"net": "+5V_PED", "from": "J1.%d" % harness.ribbon_ways("V5_PED")[0], "to": ["J2.1"], "amps": 0.5},
           {"net": "+5V_LEV", "from": "J1.%d" % harness.ribbon_ways("V5_LEV")[0], "to": ["J3.1"], "amps": 0.5}]),
    # A13: what the design leaves open, and how many nets each repeated structure is on
    "unconnected": dict(
        {"U2.4": "LMR16006 SHDN: internal pull-up, open = enabled (TI SNVSA24 s7.3.4)"},
        **{u + ".12": "TMC2209 INDEX output (rev 1.03 p.10): the microstep index pulse, not used -- position is the "
                      "MCU's own step count" for u in _DRV}),
    "net_groups": [
        {"name": "ten motor plugs: four coil ways each, all their own", "pins": ["J1[1-9].[1-4]", "J20.[1-4]"],
         "nets": 40, "each": 1},
        {"name": "ten drivers: STEP, DIR and DIAG each their own", "nets_like": "(STEP|DIR|DIAG)[0-9]+", "count": 30,
         "pads": 2},
        {"name": "two LED drops: shared 24 V_LED and GND, each its own SCK / SDT", "pins": ["J[45].[1-4]"], "nets": 6},
        {"name": "two arms: shared GND, each its own 5 V and CAN pair", "pins": ["J[23].[1-4]"], "nets": 7},
    ],
    "waive": dict(
        {"A34:C23/U5": "U5's supply capacitor at its VCC pin (a bypass belongs at the pin it serves); 0.80 mm from "
                       "the UQFN against the recommended 1.00, over the IPC medium-density floor -- JLC's DFM "
                       "review is the check"},
        **{"A2:J%d" % (10 + m): "a motor plug's four ways are the driver's bridge outputs: a capacitor to ground "
                                "on a chopped output is a fault, not a bypass (TMC2209 p.11 application circuit "
                                "has none)" for m in _MOT},
        **{"M32:J%d" % (10 + m): "a motor plug carries the two coils and nothing else: a stepper's windings float, "
                               "they have no ground (harness.MOTOR_PHASES)" for m in _MOT}),
    # A4: each multi-pin part's pin order, against its maker's document
    "pinouts": {
        "A127M05-0B30P51-H10A40": "JXTCONN A127M05-0B30P51-H10A40 drawing (sheet 1/1, revision block blank; LCSC "
                                  "C41427104), read 2026-11-18 for the brain's J240: a plain straight two-row "
                                  "header, the maker numbers nothing -- the numbering is the footprint's (KiCad "
                                  "PinHeader_2x15_P1.27mm_Vertical_SMD: odd pads one row, even the other, 1 / 2 "
                                  "at one end) and the way order is harness.CONN_RIBBON, which the brain's J240 "
                                  "is built from too (IDC ribbon: wire n = pin n)",
        "DB2ERC-2.54-4P-GN": "DORABO drawing DB2ERC-2.54-XXP-C (2022.11.24, sheet 1/1), 'PCB Layout' view: 2.54 "
                             "pitch, O1.40 holes in one row 8.90 behind the open face, 2.20 from each end pin to "
                             "the body's end, no pin numbers; the way order is the board's, pad 1 at -X (pads at "
                             "0 / 2.54 / 5.08 / 7.62). J11-J20: 1 A1 = A+ on the silk (driver OA2), 2 A2 = A- (OA1), 3 B1 = B+ (OB1), 4 B2 = B- "
                             "(OB2) -- one coil on ways 1-2, the other on 3-4 (harness.MOTOR_PHASES). The plug, "
                             "DB2EK-2.54-XXP-C-S (2023.07.05): 26-20 AWG, 5 A, M1.6 screws at 0.1 N.m, strip 5-6 "
                             "mm. Read 2026-11-30 (both drawings are images)",
        "TMC2209-LA-T": "Trinamic TMC2209 datasheet rev 1.03 (2019-06-26) p.9 s2.1 package outline (QFN28 top "
                        "view) and pp.9-10 s2.2 signal descriptions: 1 OB2, 2 ENN, 3 GND, 4 CPO, 5 CPI, 6 VCP, "
                        "7 SPREAD, 8 5VOUT, 9 MS1_AD0, 10 MS2_AD1, 11 DIAG, 12 INDEX, 13 CLK, 14 PDN_UART, "
                        "15 VCC_IO, 16 STEP, 17 VREF, 18 GND, 19 DIR, 20 STDBY, 21 OA2, 22 VS, 23 BRA, 24 OA1, "
                        "25 NC, 26 OB1, 27 BRB, 28 VS, pad GND. Board (U11): 2 DRV_ENN, 4-5 the 22 nF, 6 VCP "
                        "100 nF to VS, 8 its 4.7 uF, 9 / 10 the UART address straps, 11 DIAG, 12 open, 14 the "
                        "UART line, 15 / 17 +3V3, 16 STEP, 19 DIR, 21 / 24 coil A, 26 / 1 coil B, 23 / 27 the "
                        "0R11 sense resistors, 22 / 28 +24V, 3 / 7 / 13 / 18 / 20 / 25 / pad GND. Read 2026-11-30",
        "CH32V203C8T6": "WCH CH32V203 datasheet V3.0 table 3-1-1, the LQFP48 column, read 2026-11-03 (the lever "
                        "board's part): 1 VBAT, 2-4 PC13-PC15, 5 OSC_IN, 6 OSC_OUT, 7 NRST, 8 VSSA, 9 VDDA, "
                        "10-17 PA0-PA7, 18-19 PB0-PB1, 20 PB2 = BOOT1, 21-22 PB10-PB11, 23 / 35 / 47 VSS, "
                        "24 / 36 / 48 VDD, 25-28 PB12-PB15, 29-33 PA8-PA12, 34 PA13 = SWDIO, 37 PA14 = SWCLK, "
                        "38 PA15, 39-41 PB3-PB5, 42 PB6 = USBFS_DM, 43 PB7 = USBFS_DP, 44 BOOT0, 45 PB8 = "
                        "CAN1_RX_2, 46 PB9 = CAN1_TX_2. Board: MCU_PINS in this file -- ten STEP on timer "
                        "compare pins, ten DIR, three UART lines, PA4 VM sense, PA5 DIAG_OR, PB3 pair select, "
                        "PB4 transceiver supply, PB5 DRV_ENN, PB2 and the VSS pins GND",
        "LMR16006XDDCR": "TI LMR16006 datasheet SNVSA24 s6 pin configuration, SOT-23-6 (DDC) top view: 1 CB, "
                         "2 GND, 3 FB, 4 SHDN, 5 VIN, 6 SW. Board: 1 BUCK_CB, 3 BUCK_FB, 4 open (enabled), "
                         "5 +24V, 6 BUCK_SW -- the R1 lever board's circuit. Read 2026-10-04",
        "TL431BIDBZR": "TI TL431 datasheet SLVS543 p.3 Pin Functions table, the TL431 DBZ column: CATHODE 1, "
                       "REF 2, ANODE 3 (the TL432 swaps 1 and 2: DO NOT SUBSTITUTE). Board: 1 CLAMP_K, "
                       "2 CLAMP_REF, 3 GND. Read 2026-11-30",
        "SQD50P06-15L": "Vishay SQD50P06-15L datasheet p.1, TO-252 drawing: 1 G, 2 (tab) D, 3 S. Board (Q1): "
                        "1 CLAMP_GATE, tab CLAMP_DUMP, 3 +24V -- the brain's Q2 land. Read 2026-10-04",
        "AO3401A": "AOS AO3401A datasheet Rev 3.1 (December 2023) p.1, SOT23 top-view drawing: 1 G, 2 S, 3 D. Q3: S +3V3, D +3V3_CAN, G XCVR_EN_N",
        "2N7002": "CJ (JSCJ) 2N7002 datasheet J, Sep 2016 (LCSC C8545) p.1 SOT-23 pin legend: 1 GATE, 2 SOURCE, "
                  "3 DRAIN; pads as KiCad's SOT-23 -- Q4: 1 RST_AND, 2 GND, 3 NRST; Q5: 1 CLAMP_CASC, "
                  "2 CLAMP_K, 3 CLAMP_KD (read 2026-11-18)",
        "BAT54A": "Hottech BAT54/A/C/S sheet p.1 (LCSC C181199), SOT-23 drawing and the BAT54A (KL2) circuit: "
                  "two Schottkys, pins 1 and 2 the cathodes, 3 the common anode. Board (D8): 1 RST_K1, "
                  "2 RST_K2, 3 RST_AND. Read 2026-11-30 (the drawing is an image)",
        "BAV70": "JSCJ BAW56 / BAV70 / BAV99 sheet p.1 (LCSC C68978), the BAV70 circuit: pins 1 and 2 the "
                 "anodes, 3 the common cathode. Board (D11): 1 DIAG1, 2 DIAG2, 3 DIAG_OR. Read 2026-11-30 "
                 "(the drawing is an image)",
        "TCAN3413DR": "TI TCAN3413 data sheet SLLSFS8 (ZHCSRW5A, Nov 2023) p.3 table 4-1, D package: 1 TXD, 2 GND, "
                      "3 VCC, 4 RXD, 5 VIO, 6 CANL, 7 CANH, 8 STB; pads as KiCad's SOIC-8 -- U4: 1 CAN_TX, 3 and 5 "
                      "+3V3_CAN, 4 CAN_RX, 6 CANA_L, 7 CANA_H, 8 to GND through R3 (read 2026-12-04)",
        "TS3USB221ARSER": "TI SCDS277C table 4-1, RSE: 1 1D+, 2 1D-, 3 2D+, 4 2D-, 5 GND, 6 OE, 7 D-, 8 D+, 9 S, "
                          "10 VCC; table 7-1 truth table. KiCad Texas_UQFN-10_1.5x2mm_P0.5mm (RSE0010A) numbers "
                          "the same. Board: 1 USB_DP, 2 USB_DM, 3 TERM_H, 4 TERM_L, 5 / 6 GND, 7 CANA_L, "
                          "8 CANA_H, 9 USB_SEL, 10 +3V3. Read 2026-11-03",
        "LMV331IDBVR": "TI SLCS136V table 4-1, DBV: 1 IN+, 2 GND, 3 IN-, 4 OUT, 5 VCC+. Board: 1 BUS_VTH, "
                       "2 GND, 3 BUS_SENSE, 4 BOOT0, 5 +3V3. Read 2026-11-03",
        "TAXM8M4RFDCET2T": "Yajingxin TAXM8M4RFDCET2T sheet (LCSC C403948, 1 page, no revision printed; page 1), "
                           "'Connection' drawing: crystal between 1 and 3, 2 and 4 marked GND; pads 1-4 "
                           "counter-clockwise from bottom-left as KiCad Crystal_SMD_3225-4Pin. Board: 1 OSC_IN, "
                           "3 OSC_OUT, 2 / 4 GND (read 2026-11-18)",
    },
}
SUPPLY_PINS = dict(
    {"U1": {"1": "VBAT", "9": "VDDA", "24": "VDD", "36": "VDD", "48": "VDD"},
     "U2": {"5": "VIN"}, "U4": {"3": "VCC", "5": "VIO"}, "U5": {"10": "VCC"}, "U6": {"5": "VCC"}},
    **{u: {"15": "VCC_IO", "22": "VS", "28": "VS"} for u in _DRV})


# THE MANUAL REVIEW, 2026-11-30 (bronner). Each entry is the evidence, not a tick. The entries
# that need the routed board (M3, M11, M13, M24, M25, M31, M38) and the order-time ones (M12, M29,
# M30, M37, M42) are signed where the board is finished, not here.
MANUAL = {
    "M1": "One cable to another board: J1 to the brain's J240 on a Samtec FFSD-15-D-24.00-01-N (30-way 1.27 mm "
          "IDC, socket to socket; Samtec's FFSD print rev AW: a plain -D lead is straight, wire n = pin n at both "
          "ends). Both headers are built from harness.CONN_RIBBON way for way (30 of 30 nets agree, brain_manual "
          "M32). Neither header is shrouded (none stocked at 1.27 mm), so the plug can go on turned: the way order "
          "is a palindrome in kind (harness.py asserts it) -- 24 V meets 24 V, ground ground, the arms' 5 V swap, "
          "signals only meet signals -- so a turned plug does not work and does no damage. Pin 1 is on the silk at "
          "both ends and the cable has its red wire. The field plugs: J2 / J3 are harness.PH_PINOUT (5 V, GND, "
          "CAN_H, CAN_L), the lever boards' order, the same 2.54 mm screw plug at both ends of the lead; J4 / J5 are harness.LED_DROP on that plug too; "
          "J11-J20 are the motor's two coils, ways 1-2 one coil and 3-4 the other, and a coil pair swapped end "
          "for end only reverses the direction (firmware's sign).",
    "M4": "Buck U2: 4.7 uF 50 V at VIN and 22 uF at the output, the R1 lever board's values (TI SNVSA24 s9.2.2 "
          "design example, pp.11-12: ceramic capacitors, 10 uF at the output). Each driver: 100 nF 50 V at VS pin 28, 10 uF 50 V at "
          "pin 22, 4.7 uF on 5VOUT, 100 nF on VCC_IO, 22 nF 50 V CPO-CPI and 100 nF VCP-VS (TMC2209 rev 1.03 "
          "p.11 application circuit and pp.9-10). Bulk for the current steps: 2 x 220 uF 50 V polymer (30 mohm, "
          "3.1 A ripple each) for ten drivers. That is 44 uF a driver against p.11's 'minimum capacity of 100 uF "
          "near the driver ... for best performance', UNDER the recommendation: it is judged on ripple instead -- "
          "twenty bridges chopping 1.4 A are about 2.2 A RMS uncorrelated, a third of the pair's 6.2 A rating, "
          "33 mV across their 15 mohm -- and scoped on the first board (open item). Ratings: every capacitor on the 24 V rail is 50 V (2x); voltage_check.py judges each against "
          "its net (0 FAIL, 0 SUSPECT).",
    "M5": "voltage_check.py connector_board: 725 pins checked, 0 FAIL, 0 SUSPECT, 0 unverified. The declared "
          "worst case of the 24 V rail is the brain's own stack (brain.V24_STACK): regulation + overshoot 25.37 V, "
          "the brain's OVP 26.05-26.68 V, this board's clamp 27.20-27.77 V, against the TMC2209's 29 V operating "
          "and 32 V absolute limit. What the clamp does NOT cover is listed as FAULT rows: a brain regulator "
          "failed high past its OVP puts up to 34.4 V on VS (2.4 V over the absolute maximum) until the brain's "
          "TVS and fuse act. Currents: a coil is 1.4 A RMS by FIRMWARE_NOTES' IRUN cap against the bridge's 2 A "
          "RMS / 2.8 A peak; the sense resistors carry 1.77 A at most, 0.34 W of 0.5 W.",
    "M6": "Nothing here is a clocked parallel bus or above a few MHz: STEP is 100 kHz at most, the driver UARTs "
          "115 kbit/s, CAN FD 5 Mbit/s as declared pairs (match: CANA, PED, LEV), the LED SPI lines pass straight "
          "through between J1 and J4 / J5.",
    "M7": "TMC2209 (rev 1.03 p.11 application circuit, pp.9-10 pins): sense resistors 0R11 to ground at BRA / "
          "BRB; CPO-CPI 22 nF; VCP 100 nF to VS; 5VOUT 4.7 uF; VCC_IO 3.3 V; CLK grounded = internal clock; STDBY "
          "grounded = awake; SPREAD grounded; MS1 / MS2 strapped as the UART address (s4.4, p.18); PDN_UART is the "
          "single-wire UART; VREF at 3.3 V -- p.51: 'a voltage of 2.5 V (or any voltage between 2.5 V and 5 V) "
          "gives the same current', and under VCC_IO + 10 % (p.72); the pad on ground. LMR16006 (SNVSA24): "
          "0.765 V x (1 + 100k / 30k1) = 3.31 V, 47 uH at 700 kHz, SHDN open = enabled, 100 nF bootstrap. CH32V203: "
          "8 MHz crystal with 15 pF loads, 100 nF a VDD pin + 4.7 uF, NRST 100 nF. TCAN3413: STB to ground "
          "through R3 (normal mode), VIO on VCC's switched rail. TL431B: 10k over 2 x 499R from VM, cathode through the cascode (the "
          "clamp's arithmetic is brain.V24_STACK). TS3USB221A / LMV331: the lever board's circuit, value for value.",
    "M8": "NRST: internal pull-up, 100 nF, Q4 pulls it low only on the strobe (its gate held low by D8 unless "
          "both LED clocks are high, the clocks pulled down by R21 / R22). BOOT0: driven by the LMV331 from the "
          "pair's level, pulled by R17. PB2 (BOOT1) to ground. DRV_ENN pulled up by R23: every bridge off until "
          "firmware writes the drivers. XCVR_EN_N pulled up by R11: the transceiver unpowered in reset. USB_SEL "
          "pulled by R12 to the USB side in reset. Each driver UART line 10k to 3V3. MS1 / MS2 hard-strapped. "
          "DIAG_OR pulled down by R24.",
    "M9": "TP1 SWDIO, TP2 SWCLK, TP3 GND, TP4 NRST, TP5 +3V3: 1.0 mm bare pads by the MCU, each with the probe "
          "room A33 measures. Flashing needs none of them (M43). VM is read by the MCU itself (PA4) and at any "
          "motor plug's neighbour C5 / C6; the coil outputs are at their screw terminals.",
    "M10": "Every way a cable reaches: the bus A pair has D6 / D7 (LESD5L5.0) at the ribbon; each arm's CAN pair "
           "its ESD5B5.0 pair (D2-D5) at J2 / J3; the arms' 5 V is limited at the brain (TPS2553, 0.565 A) and "
           "the lights' 24 V fused there (3 A); the motors' 24 V comes through the brain's PPTC (2 A hold). The "
           "motor ways are the drivers' own outputs: short to ground, short to supply and open load are the "
           "TMC2209's own protections (s15.2, p.65). No power input on this board faces a hand: it is fed by the ribbon, "
           "inside the body. Reverse polarity cannot arise on a keyed-by-layout ribbon (M1).",
    "M14": "Buck: 3.3 V out of 24-28 V at 700 kHz into 47 uH: ripple = 3.3 x (1 - 3.3 / 28) / (47e-6 x 7e5) = "
           "88 mA peak to peak; load 0.15 A at most, so the peak is 0.2 A against FNR3015S470MT's 0.43 A (JLC's "
           "attribute table gives 430 / 440 mA and does not say which is Isat: the lower is taken for both). The "
           "LMR16006's current limit (1.2 A typical) is above the inductor's Isat: a shorted 3V3 saturates L1 "
           "inside the limit -- the lever board carries the same pair.",
    "M15": "LMR16006 is internally compensated for ceramic outputs (SNVSA24 p.1 'internal compensation'; s9.2.2.3 output capacitor selection); 22 uF 25 V X5R 0805 at "
           "3.3 V keeps most of its value. Dissipation: 0.5 W out at about 75 % is 0.17 W in a SOT-23-6. The "
           "drivers' 5VOUT regulators carry only their own logic (no external load): (24 - 5) V x 10 mA = 0.19 W "
           "each, inside the 0.5 W the datasheet allows (p.72).",
    "M16": "The 24 V arrives over 0.6 m of 30 AWG ribbon behind the brain's PPTC, into 22 uF ceramic (C1) with "
           "2 x 220 uF polymer at 30 mohm beside it: the polymers damp the ceramic (their ESR is the series R). "
           "The ribbon is not a hot-plug joint -- it is inside the body and made before power -- and the brain's "
           "boost input soft-starts behind BRAIN_EN (brain_board.py). 2 x 25.4 V = 51 V would be over the drivers' 32 V; the clamp holds the rail "
           "at 27.8 V for the energy a ring carries (0.5 x 1 uH x (4 A)^2 = 8 uJ against 0.65 J).",
    "M18": "This board has no supply of its own: its 3V3 is made from the brain's 24 V, so it is down only when "
           "the brain's 24 V is. Lines that can be driven then: the bus A pair (the transceiver is unpowered by "
           "Q3 and high impedance, TCAN3413 (5 uA at most); U5's I/O leak 2 uA at most with VCC at 0 V, SCDS277C p.5 I(OFF)); the LED clocks "
           "(they reach only D8's cathodes through 1k and the pull-downs, and pass on to the LED boards); the "
           "arms' and lights' lines pass through with no part of this board's logic on them.",
    "M19": "Q1 SQD50P06-15L: driven by the TL431 through R34 / R35, up to 0.4 x VM = 11 V of gate drive; "
           "Rds(on) 20 mohm at -4.5 V (datasheet p.1), gate threshold 1.5 V minimum (p.2) against the 1 V the TL431's "
           "1 mA bias drops in R34, so it is off below the clamp level; Vgs 15 V at the rail's fault level, under "
           "20 V. Q5 2N7002 cascode: gate at 0.265 x VM, 7.4 V at most. Q3 AO3401A: gate to ground for on, "
           "-3.3 V, rated at -2.5 V (under 85 mohm, AOS p.1); off in reset by R11. Q4 2N7002: gate RST_AND, up to 3.3 V less "
           "nothing (2.5 V threshold maximum) and it only sinks NRST's pull-up; held off by D8.",
    "M20": "Bus A is point to point between the brain and this board: the brain's terminator at its "
           "transceiver, this board's R4 (120 R) switched in by U5 whenever the pair is CAN. The arms' buses "
           "pass through unterminated here (their terminators are at the far boards). The three driver UART "
           "lines have one 10k pull-up each. No I2C. The LED lines are driven at the brain through its 68R series resistors "
           "(harness.py, R40-R43).",
    "M23": "No USB receptacle here: the pair is the brain's flash lane over the ribbon (the lever boards' "
           "scheme). The clamps D6 / D7 are at J1, ahead of U5. D+'s pull-up is the CH32V203's internal one, "
           "as on the lever board. Full speed only: 12 Mbit/s over the ribbon, the arithmetic in "
           "quality.unmatched_ok.",
    "M26": "CAN_TX: PB9 (CAN1_TX remap 2) to U4 pin 1 D, the transceiver's driver input; CAN_RX: U4 pin 4 R to "
           "PB8 (CAN1_RX). The driver UARTs are single-wire: one MCU pin (USART TX in half-duplex) through 1k to "
           "PDN_UART of its group. STEP / DIR are outputs to inputs. DIAG is each driver's output, OR-ed by "
           "the BAV70s into PA5.",
    "M27": "NRST carries C22, Q4's drain and TP4. BOOT0 carries U6's output and R17. SWDIO / SWCLK go to TP1 / "
           "TP2 only. PB2 (BOOT1) is grounded. Nothing else is on a strap or debug net.",
    "M28": "The pin order of every multi-pin part is cited in quality.pinouts against the document of the exact "
           "part number in fab.py. The three-pin parts whose order varies by maker: TL431BIDBZR (not the TL432, "
           "which swaps cathode and reference), BAT54A (common anode), BAV70 (common cathode), AO3401A and "
           "2N7002 (G, S, D), SQD50P06 (tab = drain = CLAMP_DUMP, on its own copper).",
    "M33": "24 V: ten drivers behind the brain's 2 A-hold PPTC. Standing at full run current is about 35 W "
           "(1.5 A); with the hold current reduced (FIRMWARE_NOTES) well under 1 A; a ten-string move is over 2 A "
           "for its 50 ms, which a PPTC rides and the bulk partly supplies -- measured on the first instrument "
           "(open item). The ribbon's four ways are 1 A contacts: 4 A, the PPTC's trip. 3V3: 0.15 A of the "
           "buck's 0.6 A. The arms and lights pass through at the brain's limits (0.565 A, 3 A) on contacts "
           "rated 5 A (DB2ERC / DB2EK, every field plug), the lights on four 1 A ribbon ways. A motor way is 1.4 A RMS on a "
           "contact rated 5 A (DB2ERC / DB2EK).",
    "M34": "All logic here is 3.3 V: VCC_IO is 3V3, so the drivers' inputs take the MCU's levels and DIAG / "
           "PDN_UART return them. ENN is active low (TMC2209 p.9: '0: motor enable'): DRV_ENN high = off, "
           "pulled up. SHDN open = on. XCVR_EN_N low = transceiver powered (P-FET). USB_SEL: S low joins the "
           "pair to the USB pins, high to the terminator (SCDS277C table 7-1). CANA_H to CANH, CANA_L to CANL "
           "at U4 and at U5. NRST is pulled low by an N-FET (open drain on its internal pull-up). The LMV331's "
           "output is open drain with R17.",
    "M35": "WCH publishes no errata sheet for the CH32V203 (its product page lists the datasheet and the "
           "reference manual only; read 2026-10-05 for the lever board). TMC2209: no errata sheet found at "
           "Analog Devices or Trinamic (searched 2026-11-30); the datasheet read here is rev 1.03, the current "
           "one is rev 1.08 -- its revision table was not compared. TI publishes none for the LMR16006, "
           "SN65HVD230, TS3USB221A, LMV331 or TL431 that I found; not searched part by part.",
    "M36": "This board makes no supply that leaves it. What leaves is the brain's: each arm's 5 V behind its "
           "own TPS2553 (0.565 A), the lights' 24 V behind a 3 A fuse. The motor ways are current-regulated "
           "outputs with the drivers' short protection.",
    "M39": "MCU: every pin has a function (MCU_PINS). Drivers: INDEX is an unused OUTPUT, left open; CLK, "
           "STDBY, SPREAD and pin 25 are tied to ground as p.10 allows. U4 has no unused pin. "
           "U2's SHDN is open by design. The LMV331 and TS3USB221A have no unused sections.",
    "M40": "Every value is a stocked part with its LCSC code in fab.py. Marked DO NOT SUBSTITUTE in the "
           "generator, each with its reason: the 0.1 % clamp divider (R31-R33), the TL431B grade and pin order, "
           "Q1's gate threshold, the pulse-proof CRCW-HP load resistors, the polymer bulk (not a wet "
           "electrolytic). Q1's tab is live (CLAMP_DUMP) and says so.",
    "M43": "Flashed from the brain's CM5 over a permanent link: the bus A pair on the ribbon, which the brain "
           "switches to its USB flash lane. Both LED clocks held high 0.3 s reset this MCU in hardware; in reset "
           "the transceiver is unpowered, U5 joins the pair to PB6 / PB7 and the LMV331 reads the pair as USB "
           "and raises BOOT0, so the ROM's USB loader enumerates on the CM5 whatever the application was doing. "
           "The brain is itself flashable by this rule (its service port). No firmware here takes part. Not "
           "bench-proven on this board: two first-board checks are in open_items.",
}


# THE LAYOUT HALF OF THE SIGN-OFF: measured on the routed board of run cb16 (2026-12-01, the 0.3 mm vias and the
# 2.54 mm motor plugs), elec/out/connector_board.kicad_pcb, with pcbnew. Re-measure after any
# re-route: every number below is of that copper.
MANUAL.update({
    "M2": "Measured on run cb16. KiCad's Diode_SMD pad 1 is the cathode and CP_Elec pad 1 is +. D1 B5819W "
          "(SOD-123, the buck's catch diode): pad 1 on BUCK_SW, pad 2 on GND -- cathode to the switch node, as "
          "TI's LMR16006 circuit draws it. C5 / C6 MA50V220M10x10 (polymer, polarised): pad 1 on +24V, pad 2 on "
          "GND; the can's marked side is the negative one (maker's sheet p.2). D2-D5 ESD5B5.0ST1G and D6 / D7 "
          "LESD5L5.0CT1G are bidirectional, either way round. D8 (BAT54A) and D11-D15 (BAV70) are three-pin "
          "parts, their order cited in quality.pinouts. No LED is on this board.",
    "M3": "Measured on run cb16. In1 is one unbroken GND island of 8962 mm2 under the whole board (no signal is "
          "routed on it), In2 one +24V island of 8792 mm2: every supply current and its return are a plane pair "
          "0.2 mm apart, joined to the parts by 224 GND and 104 +24V vias. Each driver's return: its exposed pad "
          "has nine 0.3 mm vias into In1, its GND pins 3 and 18 reach that pad on declared 0.2 mm F.Cu links, and "
          "its two sense resistors' ground ends drop into the plane beside the chip, so a coil's current loop "
          "(VS capacitor - bridge - sense resistor - ground) closes inside the driver's own cell. The ribbon's "
          "ground ways and the bulk capacitors' negative pads are on the same plane; nothing forces a return "
          "round a slot (A15: ok). The buck's loop is in M13. HAND COPPER on the kept board (elec/kept, not the "
          "generator's): with 0.3 mm vias the router fitted two barrels where cb15 had three at the bulk "
          "capacitors, so seven +24V vias were laid after the route -- two inside each of C1.1, C5.1 and C6.1, "
          "one beside Q1.3 -- with 1.0 mm of F.Cu joining the three vias at Q1.3 to its pad; power gate "
          "0 FAIL after. A re-route must lay them again.",
    "M11": "THE PLUGS' WAY IN (owner 2026-12-08: a plug must be able to come in, not only sit; tall parts first). A DB2EK plug is 13.15 long with 5.85 inside the header, so it starts 13.15 in front of the mouth. Read from the kept board with pcbnew 2026-12-08: under the width of every inner plug (the five back-row motor plugs J16-J20, FRET LED J4, FOOT LED J5) the strip from the seated plug to the start of the stroke now holds only 0402 capacitors (0.5 tall) and that port's TMC2209 (QFN, 0.85); the VS bulk capacitors (1206, 1.6 tall) that stood there are turned and stand midway between two plug columns, and J5 stands 5.2 from J4 so motor 6's capacitor fits between the two light plugs. The arm plugs J2 / J3 and the front-row motor plugs come in from past the board edge over nothing. Not yet proven on a sample plug: that a plug tilting out clears the 0.85 mm QFN (the plug's underside height is not dimensioned on DORABO's drawing). Measured on run cb16. Outline 100.00 x 100.00, one M4 clearance hole at board (40.0, -20.0); the "
           "nearest copper to its centre is a GND via 10.3 mm away and the nearest part pad C151.2 at 10.3 mm, so "
           "a 7 mm head and its washer land on bare laminate. Branner's two hook patches on the -X edge (board y "
           "-35..-27 and 42..50, 2.5 mm inboard) hold no courtyard and no top copper; the nearest copper to the "
           "-X edge is 0.92 mm in (asked: 0.5). The four rest spots (board (-24.6, -33.4), (8.6, -33.4), (-24.6, "
           "0.6), (8.6, 0.6)) are 8.1 mm from the nearest through-hole pad. Tallest parts: the motor plugs 10.5, "
           "the two LED plugs 11.1, the polymers C5 / C6 10.5 at board (-10.6, 23.8) and (-25.9, 35.6) -- under "
           "the headroom branner gave (nothing below z -80.2 over a floor at z -107.2). THE FRONT ROW CHANGED WITH THE 2.54 mm PLUGS: the header's mouth "
           "now stands 1.9 mm PAST the -Y board edge (it was 1.1 inside) and the plug's wire face 9.2 mm past it "
           "(was 9.5); pin rows unchanged at board y -42.95 / -9.0 / 25.0. Sent to branner with the submission; "
           "the gate model is theirs to re-run. elec/cad_geom_check.py connector_board (2026-12-01): 189 / 189 "
           "routed parts where the CAD draws them, the cutout matches, 124 / 124 labels. Assembly: every part on "
           "the front; A34 chip spacing ok (182 parts); the fifteen through-hole connectors are hand-soldered by "
           "the fab after reflow.",
    "M13": "Measured on run cb16 against TI's LMR16006 layout guidance (SNVSA24: input capacitor at VIN and GND, "
           "the catch diode and inductor at SW, feedback away from the switch node). U2 with its parts placed as "
           "one cell: C7 (4.7 uF) 24 V pad 1.20 mm from VIN pin 5 on a direct F.Cu track; D1's cathode 2.15 mm "
           "from SW pin 6 and L1 0.60 mm from D1; the whole switch node is 5.5 mm of F.Cu track with no via; the "
           "bootstrap C9 0.74 mm from pins 1 and 6; the divider R1 / R2 0.72 / 0.42 mm from FB pin 3, on the far "
           "side of the part from SW, 2.2 mm of track, no via. The ground side is the weaker half: U2's GND pin 2 "
           "is on the opposite side of the SOT-23-6 from VIN, so C7's ground pad is 4.06 mm from it and D1's "
           "anode 4.00 mm from C7's ground, joined through the F.Cu pour and four GND vias into the In1 plane "
           "0.2 mm below. Accepted for this load: 0.15 A out of a 0.6 A part, the same circuit and values as the "
           "lever board. Output ripple is a first-board measurement (open_items).",
    "M21": "The only converter is the MCU's ADC reading VM_SENSE (the 24 V monitor, R25 100k / R26 10k "
           "with C32 at pin 14); it is a housekeeping reading, not a measurement the instrument plays from. Its "
           "ground is the unbroken In1 plane (M3) and the MCU's analog supply pins are decoupled at the pins "
           "(A2: ok). The ten drivers' current sensing is inside each TMC2209 against its own BRA / BRB resistor, "
           "which sits in the driver's cell with its ground end on a via beside the chip; no sense signal leaves "
           "a cell.",
    "M22": "No op-amp on this board. Its two analog comparing parts, for the record: U6 LMV331 has IN+ on a "
           "0.30 V divider (R15 / R16) and IN- on 0.32 x CANA_H, which the bus clamps hold under 1.6 V -- both "
           "inputs within 1.6 V of ground on a 3.3 V supply, the lever board's circuit value for value; its "
           "open-drain output is pulled to 3.3 V by R17. U3 TL431B's bias and cathode limits are in M19.",
    "M24": "Y1 TAXM8M4RFDCET2T, 8 MHz, CL 12 pF. C20 = C21 = 15 pF: 7.5 pF in series plus about 4.5 pF of pin "
           "and track = 12 pF -- the crystal and capacitors of the lever board, motor_ctrl and output_panel. "
           "Measured on run cb16, the crystal placed as a cell at the MCU's pins: OSC_IN 5.0 mm of track from Y1.1 to "
           "U1.5, OSC_OUT 2.5 mm from Y1.3 to U1.6 (A9), both on F.Cu with no via; each load capacitor 0.49 mm "
           "from its crystal pad; Y1's two case pads on GND.",
    "M25": "Measured on run cb16. Each TMC2209's 3.35 mm exposed pad is on GND with NINE 0.3 mm vias into the "
           "In1 plane (the datasheet asks for 'as many as possible vias', p.10; A8 needs one). Loss per driver "
           "at the declared 1.4 A RMS in both coils: 2 x 1.4^2 x 0.34 ohm (high side + low side, 170 mohm each "
           "typical at 25 C, datasheet p.1) = 1.3 W while a string is being moved; the firmware's hold current "
           "is a fraction of that (FIRMWARE_NOTES). The junction temperature at a sustained ten-string hold is "
           "NOT calculated here: measure the hottest driver on the first board (open_items; the drivers report "
           "their own over-temperature pre-warning over the UART). A14: ok -- the six +24V vias laid by hand in the lands of C1, C5 and C6 "
           "(two each, see M3) take under a quarter of each land's paste. Q1 (TO-252, the clamp) conducts only while the rail is over 27.2 V, into R37-R40; "
           "U2 has no pad.",
    "M29": "A12 on run cb16 (quality 2026-12-01, 0 FAIL) against JLCPCB's standard 4-layer 1 oz table: "
           "narrowest track 0.141 mm (minimum 0.09), smallest via 0.3 mm hole / 0.6 mm pad (the fab's no-surcharge size, M30), 687 "
           "vias all through-hole (679 at 0.3 / 0.6, eight larger), 4343 segments. The motor "
           "headers' through-holes are 1.40 mm in 1.8 x 3.0 mm pads at 2.54 mm pitch: 0.74 mm between pads, a "
           "0.2 mm ring across the row. Silk 1.5 mm text, 0.15 mm lines; A18: all 646 silk objects print as "
           "drawn. The fab's page was last read 2026-11-30 for the brain board (6 layers); the 4-layer figures "
           "are the tool's table of 2026-10-04 -- re-read on order day (open_items).",
    "M31": "On run cb16, every designator is on F.Fab (owner 2026-11-30: label selectively) and the silk "
           "carries: the board's name and revision; 'STR1' .. 'STR10' at 1.8 mm, each in the gap on the way-1 side of "
           "its motor plug and in sight with the plug in (the first of each row flat over its own pins: the edge "
           "leaves 2.1 mm), with a way-1 mark front and back and ONE key for all ten in the -Y +X corner (MOTOR "
           "PLUG 1 A+, 2 A-, 3 B+, 4 B-, STR: STRING; the motor maker's lead names, colours in INSTALL_NOTES) -- owner 2026-12-01, replacing 'STRING n' "
           "and a letter at every way; 'FRET LED' beside J4's pins, 'FOOT' at J5's way 1 (the full name has no "
           "site within 14 mm of its pins; one name a plug, owner 2026-12-01); one LED PLUG key (1 24V, "
           "2 GND, 3 CLOCK, 4 DATA) for J4 / J5 "
           "in place of their two pinout blocks; J1's pinout on the back and a way-1 mark at J1; PEDAL over J2 and LEVER under J3 with one PEDAL / LEVER PLUG key "
           "(1 5V, 2 GND, 3 CAN H, 4 CAN L), 1 2 3 4 at J2's ways and 1 at J3's (owner 2026-12-04), and their names and ways on the back; "
           "the five test pads' signals (SWDIO, SWCLK, GND, NRST, +3V3); a designator beside 14 of the 16 ICs "
           "(U2 and U6 found no site). Polarity marks are the footprints' own silk: D1's cathode bar, the "
           "polymers' + corner, each IC's pin-1 mark outside its body. A17 0 FAIL, A18 0 clipped.",
    "M32": "Pad 1 against the makers' drawings, each looked at as an image. J11-J20 DORABO DB2ERC-2.54-4P: the "
           "drawing (2022.11.24) numbers no pin; the land is drawn from its 'PCB Layout' view (2.54 pitch, O1.40, "
           "pin row 8.90 behind the open face, 2.20 past each end pin) and measures 2.54 on the board; pad 1 is "
           "the -X end looking down with the mouth toward the viewer, and the plug cannot be turned over, so "
           "the way order is fixed by which end the lead's first wire is screwed into -- the silk key (A A "
           "B B) are symmetric end for end on purpose: a lead built mirror-image swaps the two coils, which "
           "reverses nothing a stepper cares about but direction, and direction is the firmware's. J2-J5 are the "
           "same DORABO DB2ERC-2.54-4P, pad 1 the footprint's and numbered on the silk: J4 / J5 harness.LED_DROP, J2 / J3 harness.PH_PINOUT, as the lever and pedal boards. J1 2x15 1.27 mm header: "
           "pad-for-pad the brain's J240 through harness.CONN_RIBBON (30 of 30). Contact ratings against the "
           "declared currents: motor ways 1.4 A on 5 A, LED ways 3 A fused on 5 A, arm ways 0.565 A on 5 A, ribbon "
           "1 A a way. NOT DONE, and cannot be before parts exist: a 1:1 print offered to the real DORABO pair "
           "(open_items, with the 2.0 mm blade check).",
    "M38": "Measured on run cb16. One M4 holds the board on branner's boss, with two hook lips over the -X edge; "
           "nothing else touches it. No ceramic of 0805 or larger is within 9.7 mm of an edge (C4, a 1206, is "
           "the nearest); the nearest part to any edge is R39 (2512) at 2.4 mm, lying along the edge. Plug "
           "force: each motor header is four through-hole joints with its body resting on the board for 8.2 mm "
           "(front row) or all 10.1 mm (second row); the plugs are pulled along the board, not off it. Reach: "
           "all fifteen connectors are worked from above with the board in the instrument (branner's envelope); "
           "the front row's screws face up past the board edge. The five test pads pass A33 (the tightest, TP1, "
           "0.87 mm from U1 against 0.75). No indicator on this board (owner: test pads or USB).",
    "M30": "IN THE CART 2026-12-08 night (owner's request; saved to the cart as connector_board_Y36, not checked out, not paid; the older line Y32 deleted), 5 boards, THIS package: the board re-placed the same day so every plug has a way in past tall parts. Form: detected a 4 layer board of 100 x 100 mm, 5 boards, 1.6 mm, FR4 TG135, HASL with lead, 0.3 mm via, Remove Mark, confirm production file and parts placement both on and not automatic, Economic, top side, tooling holes by JLCPCB. BOM 44 of 44 matched, every row ticked, no shortfall. PREVIEW, 2D: every part on its lands; the VS bulk capacitors stand between the plug columns, nothing but small parts and the drivers in front of a mouth. QUOTE for 5: PCB $9.05, assembly $270.79 (parts $173.67, extended-part fees $71.07), total $279.84 before shipping. Before that: walked 2026-12-08 on JLCPCB's order page with the package before it (the key reading PEDAL / LEVER PLUG and J5 named FOOT LED), as far as the quote, nothing saved to the cart or paid. Form: detected a 4 layer board of 100 x 100 mm, 5 boards, 1.6 mm, FR4 TG135, HASL with lead, 0.3 mm via, Remove Mark, confirm production file (not automatic) and confirm parts placement on, Economic, top side, tooling holes added by JLCPCB. BOM: 44 of 44 rows matched from the package's own file, every row ticked, no shortfall; 25 extended and 19 basic types. PREVIEW: J2 / J3 against the +Y edge with 1 2 3 4 and 1 past their wire faces, J4 / J5 and the ten motor sockets as before; C5 / C6 show the black (negative) half away from the silk +; the lettering reads FRET LED, FOOT LED, PEDAL, LEVER and the key PEDAL / LEVER PLUG 1 5V 2 GND 3 CAN H 4 CAN L. QUOTE for 5 before shipping: PCB $26.25 (offer $8.00, production file check $1.05, and a 4-wire Kelvin test at $17.20 that this board does not need: the form carried it over from the lever board walked just before, ORDER.txt's carry-over line, so set Kelvin test No on order day and the PCB is about $9), assembly $270.95 (parts $173.83 for 44 lines, extended-part fees $71.07, setup $8.24, stencil $1.55, SMT $6.67, placement check $0.45, hand soldering $3.61, manual assembly $4.62, nitrogen reflow $0.91), total $297.20; build 3 days PCB + 3-4 days assembly. THE WALK BEFORE THAT: Walked 2026-12-04 evening on JLCPCB's order page with THIS package (run cb21 with the key renamed PEDAL PLUG; every arm and LED port the 2.54 mm plug, J2 / J3 at the +Y edge), as far as the quote, nothing saved to the cart or paid. Form: 4 layers detected at 100 x 100, 10 boards, 1.6 mm, HASL with lead, 0.3 mm via, Remove Mark, confirm production file (not automatic) and confirm parts placement on, Economic, top side. BOM: 44 of 44 rows matched, every row ticked, no shortfall. PREVIEW: J2 / J3 and J4 / J5 sit as the motor sockets do (pin row toward +Y, mouths toward -Y), J2 / J3 against the +Y edge with 1 2 3 4 and 1 past their wire faces; C5 / C6 show the black (negative) half away from the silk +; the key reads PEDAL PLUG. QUOTE for 10 before shipping: PCB $15.05, assembly $396.67 (parts $289.22 for 44 lines, extended-part fees $71.07, SMT $12.75, setup $8.24, stencil $1.55, hand soldering $3.61, manual assembly $9.24, nitrogen reflow $0.99), total $411.72; build 3 days PCB + 3-4 days assembly. After that walk the five hand +24V patches were replaced by power_vias' own joins (39 short +24V tracks on F.Cu, same parts, same places, same BOM and placement file; the gerbers in this package are the re-finished board, not re-walked). On 2026-12-08 the key was reworded PEDAL/LEVER PLUG (owner: there is room), then spaced PEDAL / LEVER PLUG the same day (owner: 'a bit too tight') and FOOT became FOOT LED, set 1.6 mm inboard at 1.55 mm letters, and the re-finish laid two more short +24V joins; parts, places, BOM and placement file as walked; that package was walked on 2026-12-08, above. EARLIER WALKS (previous boards): Walked again 2026-12-04 after the arm ports changed to DB2ERC-3.81-4P (C2938681), up to the placement preview, nothing saved to the cart: 4 layers, 100 x 100, Economic, top side; the BOM matched 46 of 46 rows, every row ticked, no shortfall. J2 / J3 sit with four legs on four pads and their mouths past the +X edge, the silk 1 to 4 beside the ways. The quote was not re-read (two parts changed). Before that: "
           "JLCPCB's order page walked 2026-12-01 with run cb15's package, up to the quote, nothing saved to the "
           "cart. Gerbers read as 4 layers, 100 x 100. Economic PCBA, top side, 10 boards: the BOM matched 45 of "
           "45 rows, every row ticked, none 'do not place', no shortfall; Economic accepted the board (its "
           "extended-type limit was not tripped). Placement preview against the board (pad 1 from pcbnew): U1, "
           "U4, Y1, Q1, U2 and the ten TMC2209 show their pin-1 dot where pad 1 is; C5 / C6 show the can's "
           "black (negative) half away from the silk +; the fifteen connectors sit on their lands with the "
           "motor headers' mouths toward -Y, the front row past the edge. The two-pin and SOT-23 parts are too "
           "small in the preview to read a mark from: they rest on elec/fab.py's ROTATION-CHECK. Quote for 10: "
           "PCB $54.91, assembly $394.17 (parts $287.32 of which the drivers $171.34, extended-part fees $71.07, "
           "hand soldering and manual assembly $11.60), total $449.08 before shipping. Of the PCB price $39.86 "
           "is the 0.25 mm via: choosing 0.25 / 0.4 forces Tg155 ($3.80), the 4-wire Kelvin test ($17.86) and "
           "the via charge ($18.20); with 0.3 mm vias the bare board reads $12.48. Run cb16 was re-routed for that "
           "(every via 0.3 / 0.6 or larger): same parts, same places, so the BOM and placement walk stands; "
           "the 0.3 mm quote was read from the form (PCB $12.48), not walked to the last page again.",
})


def _silk_fixed():
    """[text, x, y, face, size, angle] in the BOARD FILE's mm (KiCad: origin top left, y down; the
    board is x, y 50..150, so the -Y edge is y 150 and the +X edge x 150)."""
    out = []
    for m in range(1, MOTORS + 1):
        # in the 4 mm gap on the way-1 side of each plug (beside its "1"), reading up the board,
        # level with the pins: in sight with every plug in, on clear mask and not among the
        # drivers' pads. The first plug of a row has only 2.1 mm to the board's -X edge
        px = 54.99 + 16.6 * ((m - 1) % 5)
        if m % 5 == 1:
            # ...but 2.1 mm, with the edge clearance, takes nothing over 1.2: the first plug of each
            # row carries its name flat over its own pins instead, the one free site at this size
            # (probed 2026-12-01)
            out.append(["STR%d" % m, 58.0, 139.0 if m <= 5 else 105.25, "front", 1.8, 0.0])
            continue
        # 1.35 off its own plug's outline, 2.6 off the neighbour's: nearer the plug it names
        out.append(["STR%d" % m, px - 3.85, 145.0 if m <= 5 else 111.5, "front", 1.8, 90.0])
    out += [
        # A+ A- B+ B- (owner 2026-12-01: "design around the motor we plan to buy ... labeling coil A+
        # and coil A- and then in documentation we can explain which wire color is A+ and A-"):
        # the motor maker's own lead names, so the install notes map colours to them once
        ["MOTOR PLUG\n1 A+\n2 A-\n3 B+\n4 B-\nSTR: STRING", 141.0, 138.0, "front", 1.5, 0.0],
        # the three keys stand in one column at the +X edge (the intent keeps parts out of it): every
        # field plug is the same 2.54 mm part since 2026-12-04, so a key and a name at each group is
        # all that tells a light lead from an arm lead from a motor lead
        ["LED PLUG\n1 24V\n2 GND\n3 CLOCK\n4 DATA", 143.6, 93.0, "front", 1.5, 0.0],
        # over J4, clear of its bulk cap and pull-down
        ["FRET LED", 56.8, 67.5, "front", 1.5, 0.0],
        # behind J5's pins: its name, and the light plugs' way numbers (owner 2026-12-04: "for a given
        # rotation we should have at least one connector feature 1,2,3,4 labels to make it clear how
        # the legend applies")
        ["FOOT LED", 75.6, 69.45, "front", 1.5, 0.0],     # the full name (owner 2026-12-08), was FOOT
        ["1", 70.85, 71.85, "front", 1.3, 0.0], ["2", 73.39, 71.85, "front", 1.3, 0.0],    # with J5, 5.2 off J4 since 2026-12-08
        ["3", 75.93, 71.85, "front", 1.3, 0.0], ["4", 78.47, 71.85, "front", 1.3, 0.0],
        # the arms' plugs at the +Y edge: way numbers in front of the header, under the mated
        # plug (read whenever it is out; 15 mm from the pins they were not taken as J3's
        # way-1 mark, cb20), names past the plugs' wire faces
        ["PEDAL", 93.65, 71.5, "front", 1.5, 0.0],
        ["LEVER", 106.35, 71.5, "front", 1.5, 0.0],
        ["1", 89.84, 63.5, "front", 1.3, 0.0], ["2", 92.38, 63.5, "front", 1.3, 0.0],
        ["3", 94.92, 63.5, "front", 1.3, 0.0], ["4", 97.46, 63.5, "front", 1.3, 0.0],
        ["1", 102.54, 63.5, "front", 1.3, 0.0],
        ["PEDAL / LEVER PLUG\n1 5V\n2 GND\n3 CAN H\n4 CAN L", 141.2, 106.2, "front", 1.55, 0.0],   # 1.55: the "/" inks 0.148 at 1.5, under the fab's 0.15
        # every field plug is the same part the same way round, so J2's row of four numbers stands
        # for all of them; each motor plug keeps its own "1" (the row that was at STR3 lost its 1
        # and 4 to the plug's own mark and C130 on run cb19)
        # one name a plug (owner 2026-12-01: "I see two fret led labels, we only need one"): the
        # second pair, under the plugs' mouths, is gone
    ]
    return out


SILK_FIXED = _silk_fixed()

BOARD_NOTES = {
    # HOW THE BOARD IS HELD (quality A35, owner 2026-12-03): plastic first, then a neighbouring part
    # with its own screws, then one screw through the board.
    "mounting": {
        "into": "the body floor at the nut end, flat, parts up (src/direct_bench.py CB_*)",
        "locate": {
            "x": {"by": "two hook posts' faces on the -X edge, and the M4 in its hole", "play": 0.3},
            "y": {"by": "the M4 in its 4.5 hole; no plastic feature locates this axis", "play": 0.25},
            "z": {"by": "the M4 boss's top and four rest posts under the board; the hooks' ramps "
                        "over the -X edge and the screw's head over the +X end", "play": 0.3},
        },
        "retain": [
            {"by": "plastic", "what": "two hooks over the -X edge"},
            {"by": "screw", "what": "one M4 button head into a heat-set insert in the floor boss",
             "xy": (40.0, -20.0),
             "why": "the board lies flat on the open floor with nothing over it, and the motor "
                    "leads pull up on its terminal blocks: the hooks hold one edge, the screw "
                    "holds the other and sets y"},
        ],
    },
    # every mated plug (DB2EK in DB2ERC) is 10.50 tall (DORABO drawings); the polymers are 10.0
    "part_heights": dict({"J%d" % k: 10.5 for k in list(range(11, 21)) + [2, 3, 4, 5]}, C5=10.0, C6=10.0),
    # ONE-SIDED, THREE ROWS OF PLUGS INSIDE THE OUTLINE (branner, 2026-11-30, read off the cached
    # build): the cavity is free over x -627.3..-522 and y -88..+62 (3 off each wall), floor flat
    # at z -107.2, nothing over the board below z -80.2 (motor 4, x > -529.2) and z -41 elsewhere.
    # 100 x 100 (owner: inside JLCPCB's price step): instrument x -622.65..-522.65, y -64..+36;
    # the front row's plugs hang 10 mm past the -Y edge (to y -74), their wire bend to y -86.
    # Rows at board y -43, -9, 25 (the pin rows),
    # mouths -Y; each motor's driver sits behind its header.
    "outline_mm": (100.0, 100.0),
    "frame": {"instrument_x": "board x - 572.65", "instrument_y": "board y - 14.0",
              "underside_z": -102.2, "faces": "+Z", "by": "bronner 2026-11-30, in branner's free box"},
    # THE M4: in the clear strip at +X of the two motor rows, 3.5 mm short of motor 4's shadow
    # (x > 43.45) so the key comes straight down. Between the rows (cb5) its head sat on motor
    # 3's bulk capacitor and under row 2's plugs.
    "cutouts": [{"xy": (40.0, -20.0), "d": 4.5, "head_d": 9.0, "head_side": "front"}],
    "mount_screw": "M4 x 6 ISO 7380 button head (2.5 mm hex) + ISO 7089 M4 washer into the boss's heat-set (branner)",
    # THE -X EDGE SLIDES UNDER TWO HOOKED POSTS (branner, 2026-11-30): lips 2 thick reach 2 mm
    # over the board at the two patches, the one M4 at +X does the rest. Patches 8 x 2.5, no
    # part and no plug body: board y -35..-27 and 42..50 = instrument y -49..-41 and 28..36
    # (connector_board_intent.py keeps parts out). The edge rubs on the posts going in: no
    # copper within 0.5 of it.
    "hook_patches": [{"x": (-50.0, -47.5), "y": (-35.0, -27.0)}, {"x": (-50.0, -47.5), "y": (42.0, 50.0)}],
    "rule_areas": [{"poly": [[-50.0, -50.0], [-49.5, -50.0], [-49.5, 50.0], [-50.0, 50.0]], "layers": "all",
                    "why": "the -X edge slides past branner's hook posts: copper 0.5 back from it"}],
    # under the board, clear of every through-hole tail: 6 mm rest-post spots (branner picks)
    "rest_spots": [(-24.6, -33.4), (8.6, -33.4), (-24.6, 0.6), (8.6, 0.6)],
    # A SENSE PIN'S LAND IS THE NECK: BRA / BRB leave a 0.25 mm QFN land between VS and a coil
    # output and widen as soon as they are clear of the row
    "declared_necks": [dict(key="sense-%d%s" % (m, x), net="M%d_BR%s" % (m, x), frm="U%d.%d" % (10 + m, pin),
                            to="R%d.1" % (100 + 10 * m + k), min_w=0.2, max_len=1.0,
                            why="the TMC2209's own 0.25 mm land at 0.5 mm pitch: a millimetre at 1.4 A RMS, "
                                "sunk into the land and the 1210's pad either end")
                       for m in range(1, MOTORS + 1) for x, pin, k in (("A", 23, 0), ("B", 27, 1))],
    "layers": 4,
    "zones": [("GND", "F.Cu", 0.3), ("GND", "In1.Cu", 0.3), ("+24V", "In2.Cu", 0.3), ("GND", "B.Cu", 0.3)],
    "stitch_nets": ("GND",),
    # A DRIVER'S GROUND PINS REACH ITS EXPOSED PAD BY A TRACK, NOT A VIA (the lever board's way,
    # its stitch_exceptions): a via beside each of pins 3, 7, 18, 20 fenced DIR, ENN and VCP in at
    # 0.5 mm pitch (run cb4: 31 open), and with no via at all the pour left pins on islands (cb7:
    # 4 unconnected). "stitch_exceptions" and "tracks" are filled in below from the netlist.
    # In2 is the drivers' 24 V and nothing else: with signals allowed on it (run cb7) 1155 mm of
    # track cut the pour to a 0.7 mm neck between the bulk and the drivers
    "plane_layers": ("In1.Cu", "In2.Cu"),
    # the drivers are 0.5 mm pitch QFNs with 0.25 mm lands: 0.15 tracks leave a pin between its
    # neighbours (the lever board's figure, JLC's 4-layer capability). Everything that carries
    # a coil's current is widened by name below.
    "track_mm": 0.15,
    "via_mm": (0.60, 0.30),
    # a coil is 1.4 A RMS (1.77 at full scale): 0.6 mm on an outer layer, about 15 C of rise;
    # the necks are the driver's own 0.25 mm lands, a millimetre long
    "net_widths": dict(
        [("M%d_%s" % (m, x), 0.6) for m in range(1, MOTORS + 1) for x in ("A1", "A2", "B1", "B2", "BRA", "BRB")],
        **{"+24V_LED": 1.5, "+5V_PED": 0.5, "+5V_LEV": 0.5, "CLAMP_DUMP": 1.5,
           "CLAMP_DUMP_MID": 1.5, "BUCK_SW": 0.4}),
    "match": [{"name": nm, "max_skew_mm": 100.0, "same_layer": False, "max_vias": None,
               "nets": [nm + "_H", nm + "_L"],
               "why": "CAN: a differential pair, side by side over the GND plane; 100 mm skew is "
                      "0.6 ns of a 200 ns CAN FD bit"}
              for nm in ("CANA", "PED", "LEV")],
    # the silkscreen is for what a person reads: which plug is which string, the pinouts, the test
    # pads, and a designator for the ICs only (owner 2026-11-30, of the brain: "too crowded ... we
    # need to be more selective"). Every designator is on F.Fab, the assembly drawing
    "refs_on_fab": True,
    "silk_refs": ["U"],
    # OWNER 2026-12-01: "The silkscreen labels for the motor connectors are not clear enough ... We
    # can use STR1 as a shorthand ... for the connector pin order we can use the -y +x corner of the
    # board to have a legend for the order since it's consistent for all of them. We should also try
    # to get the floor led label closer to the connector. The fret led label is good. Where the J5
    # label is currently we can put a legend for the LED connector pinout". So: every plug's name
    # has a place of its own (SILK_FIXED, below), the ways are keyed once, and the plugs carry
    # only their way-1 mark.
    "silk_pinout": ["J1"],
    "silk_bare": dict({"J%d" % (10 + m): {"name": "STR%d" % m, "key": "MOTOR PLUG"} for m in range(1, MOTORS + 1)},
                      J4={"name": "FRET LED", "key": "LED PLUG"}, J5={"name": "FOOT LED", "key": "LED PLUG"},
                      J2={"name": "PEDAL", "key": "PEDAL / LEVER PLUG"}, J3={"name": "LEVER", "key": "PEDAL / LEVER PLUG"}),
    "silk_fixed": SILK_FIXED,
    "silk_mark_in_body": {"J%d" % k: "mated plug: the pin-1 dot in front of the header, "
                                      "under the plug's overhang -- read whenever the plug is out"
                          for k in list(range(11, 21)) + [2, 3, 4, 5]},
    "firmware_notes": list(FIRMWARE_NOTES),
    "qty_per_instrument": 1,
    "open_items": [
        "OUTLINE 100 x 100 AND THE M4 at board (40.0, -20.0) = instrument (-532.65, -34.0): to branner once the board routes, with the tallest-part map, for the boss and the gate model",
        "BULK IS 2 x 220 uF POLYMER FOR TEN DRIVERS, under the TMC2209 sheet's 100 uF a driver (p.11): scope VM ripple with ten motors running at 1.4 A (budget: 33 mV on the polymers' 15 mohm); a third 10 x 10 land is the fix if it is not met",
        "THE CLAMP IS NOT BENCH-PROVEN: on the first board ramp a current-limited supply into VM with the ribbon out and read where it holds (27.31-27.77 V) and that it does not sing; scope VM on a ten-motor stop",
        "CRCW2512-HP pulse rating: 0.65 J in about 25 ms a resistor is taken from Vishay's pulse curve by eye -- read the curve's number",
        "FIRST-BOARD CHECK, heat: a ten-string hold at the firmware's hold current, then repeated moves at 1.4 A -- the hottest TMC2209's case temperature and its own over-temperature pre-warning flag (M25 has the loss, not the rise)",
        "FIRST-BOARD CHECK, the 3.3 V buck: output ripple and the switch node on a scope (M13: the ground side of the loop is 4 mm long)",
        "FIRST-BOARD CHECK, the reset strobe: both LED clocks high 0.3 s resets U1; LED traffic at the fastest clock does not (scope RST_AND: under 0.6 V)",
        "FIRST-BOARD CHECK, the loader: lane on USB + strobe = the ROM loader enumerates on the CM5; lane on CAN + strobe = the application",
        "THE BRAIN'S F4 (2 A hold) against ten drivers: measured SERVO42D draw was the budget; a ten-string move at 1.4 A is over it for the move's 50 ms (a PPTC rides that) -- measure on the first instrument",
        "J2-J5, J11-J20 DB2ERC + DB2EK (2.54 mm): the mated depth (16.2 mm from the pin row), the 10.5 height and the pin tail (3.50 +/- 0.30 below the housing: 2.2 at most under a 1.6 board) are read off two drawings, not a sample -- check one pair, and that the instrument's 2.0 mm blade seats in the M1.6 slot",
        "J1 (JXTCONN A127M05-0B30P51-H10A40, C41427104): JLC publishes no drawing -- confirm the SMD land in the order preview; NOT shrouded, so pin 1 is marked on the silk and the cable stripe",
        "ONE PLUG SIZE: any 2.54 mm lead enters any of the fourteen headers. A lever bus lead in a motor header puts chopped 24 V on the arm's 5 V and its pair; an LED lead in an arm port puts 24 V on the 5 V arm rail. The owner accepts this (2026-12-04: the layout and the silk names make the position clear) -- label the leads at build",
        "42CM06 lead colours against A / A / B / B: not read; a swapped pair only reverses the direction, a split pair (one wire of each coil) does not turn -- meter the pairs (OPENLOOP_BENCH.md)",
    ],
    # A2: U4's two supply pins are on opposite rows of the SOIC-8; C28 is at pin 3
    "quality": dict(QUALITY, manual=MANUAL, decoupling={"exempt": {
        "U4.5": "TCAN3413 VIO, the TXD / RXD level shifter's supply (a few mA): the same net as VCC "
                "(pin 3), whose 100 nF (C28) is at that pin and 7 mm of track from this one"}}),
    # A21: the slug may arrive 3.8 mm square (TMC2209 rev 1.03 p.81, J / K 3.6 / 3.7 / 3.8); no via of
    # another net stands under that
    "slug_max": {u: [3.8, "Trinamic TMC2209 datasheet rev 1.03 p.81: exposed die pad J / K 3.6 / 3.7 / 3.8"]
                 for u in _DRV},
    "supply_pins": SUPPLY_PINS,
    "zone_clearance": 0.3,
}


# WHERE THE DRIVERS STAND (board frame: centre origin, +Y up). connector_board_intent.py places
# from these; the ground links below are drawn from them.
PLUG_ROWS = (-43.0, -9.0, 25.0)                         # the pin rows; mouths -Y
PLUG_COLS = tuple(-41.2 + 16.6 * i for i in range(5))
# a driver behind its header, turned 180. The FRONT row stands 1.2 further back: its plugs hang
# past the board edge, so its way letters can only go between the header and the sense
# resistors, and at 9.6 that band is 0.6 mm (run cb13: no letter found a site)
DRIVER_DY = (10.8, 9.6)
DRIVER_XY = {"U%d" % (10 + m): (PLUG_COLS[(m - 1) % 5], round(PLUG_ROWS[(m - 1) // 5] + DRIVER_DY[(m - 1) // 5], 4))
             for m in range(1, MOTORS + 1)}


def _tmc_pin_xy(k):
    """Pad centre of TMC2209 pin k, driver at the origin turned 180 (board axes, +Y up)."""
    if k <= 7:
        return (2.45, -1.5 + 0.5 * (k - 1))
    if k <= 14:
        return (1.5 - 0.5 * (k - 8), 2.45)
    if k <= 21:
        return (-2.45, 1.5 - 0.5 * (k - 15))
    return (-1.5 + 0.5 * (k - 22), -2.45)


def driver_ground_links(net_path):
    """(stitch_exceptions, tracks): every driver pin on GND, and a 0.2 mm F.Cu track from its
    land to 0.2 inside the 3.35 mm exposed pad (which has the vias)."""
    import re
    body = open(net_path, encoding="utf-8").read()
    body = body[body.index("(nets"):]
    gnd = [b for b in re.split(r"\(net\s+\(code", body)[1:] if re.search(r'\(name\s+"GND"\)', b)][0]
    exc, tracks, vias = [], [], []
    for ref, (ox, oy) in DRIVER_XY.items():
        # eight more vias in the exposed pad beside the stitcher's centre one: "as many as possible
        # vias for heat transfer to GND plane" (TMC2209 p.10) -- 1.3 W a driver at 1.4 A RMS
        vias += [("GND", round(ox + dx, 4), round(oy + dy, 4)) for dx in (-1.1, 0.0, 1.1) for dy in (-1.1, 0.0, 1.1)
                 if dx or dy]
    for ref, pin in re.findall(r'\(node\s+\(ref\s+"([^"]+)"\)\s*\(pin\s+"([^"]+)"\)', gnd):
        if ref in DRIVER_XY and pin.isdigit() and int(pin) <= 28:
            x, y = _tmc_pin_xy(int(pin))
            ex, ey = ((1.45 if x > 0 else -1.45), y) if abs(x) > 2 else (x, (1.45 if y > 0 else -1.45))
            ox, oy = DRIVER_XY[ref]
            exc.append("%s.%s" % (ref, pin))
            tracks.append(("GND", "F.Cu", 0.2, [(round(ox + x, 4), round(oy + y, 4)), (round(ox + ex, 4), round(oy + ey, 4))]))
    return sorted(exc), tracks, vias


if __name__ == "__main__":
    connector_board()
    ERC()
    net_path = os.path.join(OUT_DIR, "connector_board.net")
    generate_netlist(file_=net_path)
    netcheck.no_orphan_pins(net_path)
    try:
        import volts_decl                   # A16: generated by voltage_check.py --declare connector_board
        volts_decl.into(BOARD_NOTES, "connector_board")
    except Exception as e:                  # the declaration is rebuilt once the netlist settles
        print("volts_decl:", e)
    BOARD_NOTES["stitch_exceptions"], BOARD_NOTES["tracks"], BOARD_NOTES["vias"] = driver_ground_links(net_path)
    BOARD_NOTES.update(plug_rows=PLUG_ROWS, plug_cols=PLUG_COLS, driver_xy=DRIVER_XY)
    import part_alternates
    part_alternates.stamp(BOARD_NOTES)    # cadkit M42: alternates + waivers, one table
    with open(os.path.join(OUT_DIR, "connector_board.board.json"), "w") as f:
        json.dump(BOARD_NOTES, f, indent=2)
    print("connector_board netlist written; %d open items" % len(BOARD_NOTES["open_items"]))
