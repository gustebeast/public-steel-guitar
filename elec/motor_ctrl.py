"""Motor controller — the head of both CAN buses, x1.

    python3.12 elec/motor_ctrl.py         # -> elec/out/motor_ctrl.{net,board.json}

ONE JOB (user): read the lever and pedal angles off bus B, apply the saved travel
offsets, and command the SERVO42Ds on bus A. Audio, pitch detection, the OLED and
the joystick all live on the Raspberry Pi; the Pi computes what the offsets should
be during tuning and writes them down here, and this board then runs without it.

IT REPLACES THREE THINGS: the Teensy 4.1 ($31.50), its SGTL5000 audio shield
($9.80) and the teensy_ifc carrier. The Teensy's value was the Audio Library, USB
high-speed and the codec -- all irrelevant once no audio touches this board. What
could NOT be deleted is the pair of CAN TRANSCEIVERS: no general-purpose MCU
integrates one, because a transceiver has to survive bus faults and cannot share a die
with 3.3 V logic (bus A's is the +-58 V part; bus B's 5 V bus has nothing above 5 V on it). So the board was always going to exist; the only
question was whether an MCU sat on it too.

CAPACITY, checked rather than assumed. On a pedal steel one pedal changes several
strings, so "a few controls moving" IS the ten-motor case:
    bus A, 10 motors, 8-byte frames, command + drive reply
      500 kbps @ 100 Hz -> 52%       500 kbps @ 200 Hz -> 104%  (over)
      1 Mbps   @ 200 Hz -> 52%
    bus B, 11 sensor boards, 2-byte frames @ 500 Hz
      500 kbps -> 79.2%  (OVER)      1 Mbps -> 39.6%
⚠ BUS B AT 500 kbps IS NO LONGER VIABLE, and that is a consequence of the control
count, not of the respin. This table was written for EIGHT sensor boards (57.6%);
the real count is ELEVEN -- 6 knee levers + 5 pedals -- and the load is linear in
it, so the same bus reads 79.2%. That is past the 52% target and well into the
region where low-priority frames wait on arbitration. BUS B MUST RUN AT 1 Mbps
(39.6%), or its frame rate has to come down. Nothing on the board changes for
this -- both transceivers and the MCU's controllers are good for 1 Mbps, and R5's
slope-control note already assumes short cable -- but the FIRMWARE bitrate is now
a requirement rather than a preference.
52% is the target, not 90%: CAN arbitrates by priority, so high utilisation
delays low-priority frames unpredictably -- the headroom buys latency, not just
throughput. Worth confirming the SERVO42Ds will run 1 Mbps; it doubles the margin.
The MCU is nowhere near the limit -- ~6,000 frames/s across both buses is
single-digit percent of a 144 MHz core with two HARDWARE CAN controllers.

⚠ CAN1 IS REMAPPED, AND THAT IS A LAYOUT DECISION, NOT A FIRMWARE ONE. CAN1's
default pins are PA11/PA12 -- which are also OTG_FS_DM/DP. This board needs USB
to the Pi AND both buses, so bus A's transceiver goes on CAN1's REMAP, PB8/PB9
(pins 64/65). Wire it to PA11/PA12 and no firmware setting can rescue it.
R2 has no USB on the MCU (J4 is U7's, a CH340C on USART1), so R2 takes CAN1 home again:
PA11 = CAN1_RX, PA12 = CAN1_TX, pins 46/47 on the north row right under U2, where
the remap's west-row pins had to climb past the lever-flash lines (route of 2026-11-04).

EVERY PIN NUMBER IS OFF THE DATASHEET, parsed from WCH's own QFN-68 column
(CH32V303/305/307/317 datasheet V3.9, table 3-1), not trusted to a library symbol.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

OUT_DIR = (os.environ.get("MOTOR_CTRL_OUT")   # a trial or R1 rebuild goes to a COPY, never mid-run
           or os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"))
os.makedirs(OUT_DIR, exist_ok=True)
os.chdir(OUT_DIR)

import json  # noqa: E402

from skidl import ERC, Net, Part, Pin, generate_netlist, subcircuit  # noqa: E402

import harness                                      # noqa: E402
import netcheck                                     # noqa: E402

P = Pin.types.PASSIVE
I, O, PWR = Pin.types.INPUT, Pin.types.OUTPUT, Pin.types.PWRIN

# ⚠ THIS USED TO BE ITS OWN COPY, annotated "same order as every other board" --
# a claim with nothing checking it. It is now the same OBJECT as every other board.
XH_PINOUT = harness.XH_PINOUT
# the USB lead's PH, in the same order as every other lead: power, GND, data, data
USB_WAYS = ("VBUS", "GND", "D-", "D+")
MCU_FP = "Package_DFN_QFN:QFN-68-1EP_8x8mm_P0.4mm_EP5.2x5.2mm"
XH_FP = "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical"


# ⚠ THE REF IS PINNED FROM THE TAG. Every call passes a tag that spells the intended
# ref, and without ref= that agreement is a COINCIDENCE of CREATION ORDER, not a
# mechanism. On lever_sensor, adding a single resistor in the middle of the file consumed
# R5 and pushed every later resistor up one -- and BOARD_NOTES["placements"] is keyed by
# ref, so parts silently referred to refs that no longer existed while a new one with no
# placement would have landed on the board ORIGIN. ERC passed and the netlist was valid.
# This board had the same latent fault; pinning the ref makes creation order irrelevant.
def _r(tag, value, desc, pkg="Resistor_SMD:R_0402_1005Metric"):
    return Part(name="R", ref_prefix="R", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
                value=value, description=desc, footprint=pkg,
                pins=[Pin(num=1, func=P), Pin(num=2, func=P)])


def _c(tag, value, desc, pkg="Capacitor_SMD:C_0402_1005Metric"):
    return Part(name="C", ref_prefix="C", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
                value=value, description=desc, footprint=pkg,
                pins=[Pin(num=1, func=P), Pin(num=2, func=P)])


def _usb_c(gnd, vbus, dm, dp):
    """R2's J4 (work items R2 backlog 0; user 2026-10-15 and 10-31: USB on a real socket and
    a stock cable from R2 on, never on a hand-crimped JST). A VERTICAL receptacle, so the plug
    still goes in where R1's PH did -- world +X, the mating direction this board's J4 has
    always had -- and the lead to the Pi is a stock USB-C to USB-A cable.

    ⚠ VERTICAL USB-C PARTS STOCKED AT JLC ARE MOSTLY SMD FOR A 0.8 BOARD (SHOU HAN TYPE-C 16P
    LTH6.8 / 16PLT-H6.5: "RECOMMENDED PCB THICKNESS 0.8"); this board is 1.6. hanxia's H10.0
    is through hole throughout, tails 2.1 under the seat, 1,765 in stock at $0.34 (2026-11-03).

    The board is a USB DEVICE and runs off its own 24 V, so: CC1 and CC2 each 5.1k to ground
    (Rd), which a USB-C host needs to see before it drives the port, and harmless on a C-to-A
    cable; VBUS lands on nothing, as R1's way 1 did; both rows' D+ and D- joined (either
    plug orientation); the shell to ground."""
    j4 = Part(name="USB_C_Receptacle", ref_prefix="J", tag="J4", ref="J4", dest="NETLIST",
              tool="skidl", value="HX-TYPE-C 16P 180 LC-B H10.0",
              footprint="Steel:Hanxia_HX-TYPE-C-16P-180-LC-B-H10.0_Vertical",
              description="USB 2.0 device to the Pi on a stock USB-C to USB-A cable, vertical "
                          "receptacle, LCSC C49261584",
              pins=[Pin(num=n, func=P) for n in
                    ("A1", "A4", "A5", "A6", "A7", "A8", "A9", "A12",
                     "B1", "B4", "B5", "B6", "B7", "B8", "B9", "B12")]
                   + [Pin(num="SH", func=P)])
    gnd += j4["A1"], j4["A12"], j4["B1"], j4["B12"], j4["SH"]
    vbus += j4["A4"], j4["A9"], j4["B4"], j4["B9"]
    dp += j4["A6"], j4["B6"]
    dm += j4["A7"], j4["B7"]
    Net("J4_NC_A8").connect(j4["A8"])     # SBU1: USB 2.0 uses neither SBU
    Net("J4_NC_B8").connect(j4["B8"])
    for tag, pin, net in (("R24", "A5", "CC1"), ("R25", "B5", "CC2")):
        r = _r(tag, "5k1", "J4 %s to ground: Rd, a USB-C device's pull-down" % net)
        cc = Net(net)
        cc += j4[pin], r[1]
        gnd += r[2]


def _flash_path(gnd, v33, dm, dp, u1, nrst, boot0):
    """R2: J4's USB is U7, a CH340C, and the MCU talks over USART1 behind it (cadkit M43; work
    items "REV 2 RULE": first flash, updates and recovery from the Pi, hands-free, no
    firmware of ours involved). WCH's ROM loader answers on USART1 PA9 / PA10 with BOOT0 high
    through reset and BOOT1 (PB2) low, as on output_panel R2.

    ⚠ NOT output_panel's two parts. There the bridge is a second device, opened only to
    flash; here it IS the link, open all the time, and Linux raises DTR# and RTS# together
    the moment a port opens. Wired as on the panel (DTR# -> BOOT0, RTS# -> NRST each on its
    own) the MCU would sit in reset whenever the Pi has the link open. So the two lines are
    CROSSED, the auto-reset every ESP32 board carries, turned over for a BOOT0 that is
    active high: something happens only when DTR# and RTS# DIFFER.
      DTR# high, RTS# low:  Q2 on, NRST low (reset).
      DTR# low,  RTS# high: Q1 on, BOOT0 high from RTS#.
      both low / both high: nothing (a port opening, closing, or at rest).
    The flash sequence: reset (DTR# 1 / RTS# 0), then BOOT0 (0 / 1): BOOT0 is up at once
    while NRST climbs on C6 and the internal pull-up, so the ROM loader starts. Then 1 / 1."""
    u7 = Part(name="CH340C", ref_prefix="U", ref="U7", tag="U7", dest="NETLIST", tool="skidl",
              value="CH340C", description="USB-serial: the Pi link and the ROM loader's way in "
                                          "(LCSC C84681)",
              footprint="Package_SO:SOIC-16_3.9x9.9mm_P1.27mm",
              pins=[Pin(num=i, func=P) for i in range(1, 17)])
    tx, rx = Net("LINK_TX"), Net("LINK_RX")
    dtr, rts = Net("LINK_DTR_N"), Net("LINK_RTS_N")
    gnd += u7[1]
    tx += u7[2], u1["PA10"]                     # bridge TXD -> USART1 RX
    rx += u7[3], u1["PA9"]                      # USART1 TX -> bridge RXD
    v33 += u7[4], u7[16]                        # V3 tied to VCC at 3.3 V (WCH V3C p.3)
    dp += u7[5]
    dm += u7[6]
    dtr += u7[13]
    rts += u7[14]
    for k in (7, 8, 9, 10, 11, 12, 15):
        Net("U7_NC_%d" % k).connect(u7[k])
    c = _c("C34", "100nF", "U7 VCC bypass")
    v33 += c[1]
    gnd += c[2]
    # BOOT0 side: a P-FET whose source is RTS#, gate DTR#. On only for DTR# low, RTS# high;
    # then it sources R7's 0.33 mA from RTS#, inside the CH340C's 2 mA (DS V3C s6.2)
    q1 = Part(name="AO3401A", ref_prefix="Q", ref="Q1", tag="Q1", dest="NETLIST", tool="skidl",
              value="AO3401A", description="BOOT0 from DTR# and RTS# (LCSC C15127)",
              footprint="Package_TO_SOT_SMD:SOT-23", pins=[Pin(num=i, func=P) for i in (1, 2, 3)])
    dtr += q1[1]
    rts += q1[2]
    boot0 += q1[3]
    # NRST side: an NPN whose emitter is RTS#, base DTR# through R26. On only for DTR# high,
    # RTS# low: 0.26 mA of base, and C6 discharged through it
    q2 = Part(name="MMBT3904", ref_prefix="Q", ref="Q2", tag="Q2", dest="NETLIST", tool="skidl",
              value="MMBT3904", description="NRST from DTR# and RTS# (LCSC C20526)",
              footprint="Package_TO_SOT_SMD:SOT-23", pins=[Pin(num=i, func=P) for i in (1, 2, 3)])
    qb = Net("Q2_B")
    r = _r("R26", "10k", "Q2 base from DTR#")
    dtr += r[1]
    qb += r[2], q2[1]
    rts += q2[2]
    nrst += q2[3]


def _ts3usb221a(tag, what):
    """TI TS3USB221A, SCDS277C table 4-1 (RSE): 1 1D+ 2 1D- 3 2D+ 4 2D- 5 GND 6 OE 7 D- 8 D+ 9 S
    10 VCC; table 7-1: OE low enables, S low D = 1D, S high D = 2D (as on the lever board)."""
    return Part(name="TS3USB221A", ref_prefix="U", ref=tag, tag=tag, dest="NETLIST",
                tool="skidl", value="TS3USB221ARSER", description=what + ", LCSC C128396",
                footprint="Package_DFN_QFN:Texas_UQFN-10_1.5x2mm_P0.5mm",
                pins=[Pin(num=1, name="1D+", func=P), Pin(num=2, name="1D-", func=P),
                      Pin(num=3, name="2D+", func=P), Pin(num=4, name="2D-", func=P),
                      Pin(num=5, name="GND", func=PWR), Pin(num=6, name="OE", func=I),
                      Pin(num=7, name="D-", func=P), Pin(num=8, name="D+", func=P),
                      Pin(num=9, name="S", func=I), Pin(num=10, name="VCC", func=PWR)])


def _link_select(gnd, v33, dm, dp, sel):
    """R2, lever flashing (docs/lever-usb-flash.md): J4's pair is U7's (the link) or the arms'
    flash lane, by U8. D = J4, 1D = U7 (LINK_DP / LINK_DM), 2D = FLASH_DP / FLASH_DM. S IS
    PULLED LOW: the link, whenever this board's MCU is blank, in reset or in WCH's ROM, so the
    board's own first flash and recovery (M43) never meet the switch's other side.
    ⚠ THE LINK DROPS FOR THE LENGTH OF ONE FLASH. A hub (CH334R, port 1 the link and port 2 the
    lane) would have kept it, and was drawn first; it did not fit. Its QSOP-16 and 12 MHz
    crystal need ~11 x 6 mm, and every bare patch on this board is crossed by a declared
    track (the 24 V run at y 16.1, the lights' 24 V at y 25, the 5 V bar at x -19.2). So the
    firmware owns the window instead: 'U <arm> <ms>' (firmware/motor_ctrl/main.c) hands the
    lane over for ms and takes it back by itself, the arm to CAN and its power cycled, with
    nothing from the Pi -- which has no link to say it with until then."""
    u8 = _ts3usb221a("U8", "J4's pair: the link (U7) or the arms' flash lane")
    l_dm, l_dp = Net("LINK_DM"), Net("LINK_DP")
    f_dm, f_dp = Net("FLASH_DM"), Net("FLASH_DP")
    dp += u8["D+"]; dm += u8["D-"]
    l_dp += u8["1D+"]; l_dm += u8["1D-"]
    f_dp += u8["2D+"]; f_dm += u8["2D-"]
    gnd += u8["GND"], u8["OE"]
    v33 += u8["VCC"]; sel += u8["S"]
    c = _c("C35", "100nF", "U8 switch decoupling")
    v33 += c[1]; gnd += c[2]
    r = _r("R32", "100k", "U8 S pull-down: J4 is the link unless firmware says otherwise")
    sel += r[1]; gnd += r[2]
    return (l_dm, l_dp), (f_dm, f_dp)


def _arm_switches(gnd, v33, b_h, b_l, f_dm, f_dp, arms):
    """R2, lever flashing: each bus B arm is its own pair behind a TS3USB221A (_ts3usb221a).
    D = the arm, 1D = U3's CANB pair, 2D = the flash lane (U8's 2D).
    S IS PULLED LOW, so the arms are CAN unless firmware says otherwise; an arm goes to USB
    only for the length of one flash (docs/lever-usb-flash.md step 3). The two arms must be
    split, not just the transceiver cut off as on the lever board: with one pair on both
    arms, the arm not being flashed would hang 1.5 m and four boards of stub off the USB lane.
    CAN through the switch: 6 ohm max under 3.6 V (SCDS277C 5.5 note 1), and an HVD230 bus
    never leaves 0-3.3 V."""
    for tag, (ah, al), sel, ctag, rtag, what in arms:
        u = _ts3usb221a(tag, "%s arm: CAN (U3) or the flash lane (U8's 2D)" % what)
        b_h += u["1D+"]; b_l += u["1D-"]
        f_dp += u["2D+"]; f_dm += u["2D-"]
        ah += u["D+"]; al += u["D-"]
        gnd += u["GND"], u["OE"]
        v33 += u["VCC"]; sel += u["S"]
        c = _c(ctag, "100nF", "%s switch decoupling" % tag)
        v33 += c[1]; gnd += c[2]
        r = _r(rtag, "100k", "%s S pull-down: the %s arm is CAN until firmware says USB" % (tag, what))
        sel += r[1]; gnd += r[2]


def _bind(part, ways, nets):
    """Join each of `part`'s ways to the net its harness NAME maps to, and hold the order
    to the standard (harness.py). By name, never by way number."""
    harness.check_ways(ways, ("V24", "V5", "VBUS"), ("GND", harness.NC), where=part.ref)
    for i, n in enumerate(ways):
        if n in nets:
            nets[n] += part[i + 1]


def _xh(tag, desc):
    return Part(name="B4B-XH-A", ref_prefix="J", tag=tag, ref=tag, dest="NETLIST", tool="skidl",
                value="B4B-XH-A", description=desc, footprint=XH_FP,
                pins=[Pin(num=i + 1, name=n, func=P) for i, n in enumerate(XH_PINOUT)])


# ⚠ BUS B'S CONNECTOR IS THE 8-WAY TRUNK PART, NOT A 4-WAY DROP (user, 2026-09-22,
# topology option B). The controller MOVED TO THE MIDDLE of bus B: the pedals arrive from
# the leg at the -X end and the lever chain arrives at -X too, so both plug into this board
# instead of one chain looping back through the body. A mid-bus node is a PASS-THROUGH by
# construction -- bus in on ways 1-4, out on 5-8 -- which is the same S8B-PH-SM4-TB, the
# same crimps and the same pin order every other bus-B node already uses (lever_sensor J1).
# It is the VERTICAL 8-way, not the sensor boards' side-entry S8B-PH-SM4-TB. The harness
# contract is identical either way -- every S8B/B8B mates the same PHR-8 housing on the same
# SPH-002T-P0.5S crimps in the same pin order -- so what the variant buys is board fit: this
# board's connectors are top-entry and mid-board (J1 is), it already had the 4-way vertical
# PH here, and the side-entry part needs a board EDGE with its mouth off it. Placed at J2's
# existing site the side-entry body took C10's stitching-via room and layout refused it.
# ⚠ AND THE 4-WAY SIDE-ENTRY PAIR THAT REPLACED IT (user, 2026-09-25). See _ph4.
PH4_FP = "Connector_JST:JST_PH_S4B-PH-SM4-TB_1x04-1MP_P2.00mm_Horizontal"


def _ph4(tag, desc):
    """Bus B's trunk, as TWO 4-way side-entry PH instead of one 8-way vertical.

    ⚠ THE REASON IS SERVICE, NOT ELECTRONICS (user, 2026-09-25): "instead of having an
    8 pin which is locked inaccessible inside the instrument I'd like to put two 4 pin
    JSTs on the board such that we can drop the board down z, cut a hole in the instrument
    and have access to plug (and unplug) the 4 pins in from below".

    The tray STANDS: electronics.stand() rotates it +90 deg about Y, which maps the board's
    flat +X edge to world -Z. So the flat +X edge is the one facing the instrument's
    underside, and a SIDE-ENTRY connector there -- mouth off that edge -- mates straight
    down. A vertical part on the same edge would mate along world +X, into the instrument,
    which is exactly the connector nobody can reach.

    Splitting is free electrically because bus B was ALREADY a pass-through: ways 1-4 in,
    5-8 out, the same four nets on both halves. Two 4-ways are the same two harnesses with
    the same crimps in the same order; what changes is that each can be unplugged on its
    own. The 8-way's own note argued for one part on the grounds that a mid-bus node is a
    pass-through by construction -- true, and it is why this costs nothing to undo.

    S4B-PH-SM4-TB (LCSC C265102, 28.9k in stock) is the 4-way of the S8B-PH-SM4-TB the
    eleven lever boards already use: same family, same PHR housing, same SPH-002T-P0.5S
    crimps, same pin order. 11.9 mm of board edge each.
    """
    return Part(name="S4B-PH-SM4-TB", ref_prefix="J", tag=tag, ref=tag, dest="NETLIST", tool="skidl",
                value="S4B-PH-SM4-TB", description=desc, footprint=PH4_FP,
                pins=[Pin(num=i + 1, name=n, func=P)
                      for i, n in enumerate(harness.PH_PINOUT)])


def _xcvr(tag, desc):
    """SN65HVD230DR, SOIC-8: 1 D, 2 GND, 3 VCC, 4 R, 5 Vref, 6 CANL, 7 CANH, 8 Rs.

    TI SLOS346O section 7 "Pin Functions", read 2026-09-30."""
    return Part(name="SN65HVD230DR", ref_prefix="U", tag=tag, dest="NETLIST", tool="skidl",
                value="SN65HVD230DR", description=desc,
                footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
                pins=[Pin(num=1, name="D", func=I), Pin(num=2, name="GND", func=PWR),
                      Pin(num=3, name="VCC", func=PWR), Pin(num=4, name="R", func=O),
                      Pin(num=5, name="Vref", func=O), Pin(num=6, name="CANL", func=P),
                      Pin(num=7, name="CANH", func=P), Pin(num=8, name="Rs", func=I)])


def _xcvr_fp(tag, desc):
    """TCAN3413DR, SOIC-8: 1 TXD, 2 GND, 3 VCC, 4 RXD, 5 VIO, 6 CANL, 7 CANH, 8 STB.

    TI SLLSFP9 "Pin Configuration and Functions" (D package), read 2026-10-06. The
    SN65HVD230's footprint and its eight pins' places, with two differences: pin 5 is the
    logic supply VIO (the 230 has a reference OUTPUT there) and pin 8 is STB, low = normal,
    with a pull-up inside (the 230 has its slope resistor there).

    BUS A ONLY, AND THE BUS FAULT IS WHY: -58..58 V on CANH / CANL against the 230's
    -4..16 V. Bus A's lead carries 24 V in the same four-wire cable as the pair, all the
    way round ten motors and into each driver's screw terminals; a pinched lead or a
    strand at a terminal puts the trunk on a bus pin. (At the JST housings ground stands
    between them: harness.py.) The 230 survived that only for as long as a 200 mW clamp
    took to fail."""
    return Part(name="TCAN3413DR", ref_prefix="U", tag=tag, dest="NETLIST", tool="skidl",
                value="TCAN3413DR", description=desc,
                footprint="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
                pins=[Pin(num=1, name="D", func=I), Pin(num=2, name="GND", func=PWR),
                      Pin(num=3, name="VCC", func=PWR), Pin(num=4, name="R", func=O),
                      Pin(num=5, name="VIO", func=PWR), Pin(num=6, name="CANL", func=P),
                      Pin(num=7, name="CANH", func=P), Pin(num=8, name="Rs", func=I)])


def _LMR33630_DDA_PINS():
    """The LMR33630's HSOIC-8 (DDA) pinout, from TI SNVSAN3F Table 6-1 -- READ, not recalled.

    ⚠⚠ THIS BOARD CARRIED A PINOUT WITH SEVEN OF EIGHT PINS WRONG UNTIL 2026-09-30, on both
    U5 (the Pi's 5 V) and U6 (the LED 5 V):

        pin   TI            what was here
         1    PGND          VIN      <- +24 V on the power-ground pin
         2    VIN           EN
         3    EN            "NC"     <- the part has no NC on this package
         4    PG            FB
         5    FB            GND
         6    VCC           SW
         7    BOOT          BOOT     (the one that was right)
         8    SW            VCC

    It carried no datasheet citation, unlike the LMR16006 forty lines up ("TI SNVSA24
    section 6"), and it routed, passed DRC and passed ERC: every check in this pipeline
    compares the board to the NETLIST, and the netlist was the thing that was wrong. As
    built, F1 would have blown at first power and neither 5 V rail would ever have come up.
    The VQFN instances (optical U13, fret_led/foot_led U10) were checked against the same
    table the same day and are correct.

    Found while asking what a first-article board would need for DIAGNOSIS -- the "NC" on
    a part whose feature list includes a power-good flag was the thread. The cheapest
    diagnostic there is turns out to be reading the pin table before the board is made.

    Connections are made BY NAME below so the numbers live in exactly one place. PG (4) is
    open-drain and "can be left open when not used"; it is the hook for a rail-status
    pad -- see docs/board-bringup-diagnostics.md."""
    return [Pin(num=1, name="PGND", func=Pin.types.PWRIN), Pin(num=2, name="VIN", func=Pin.types.PWRIN),
            Pin(num=3, name="EN", func=Pin.types.PASSIVE), Pin(num=4, name="PG", func=Pin.types.PASSIVE),
            Pin(num=5, name="FB", func=Pin.types.PASSIVE), Pin(num=6, name="VCC", func=Pin.types.PASSIVE),
            Pin(num=7, name="BOOT", func=Pin.types.PASSIVE), Pin(num=8, name="SW", func=Pin.types.PASSIVE),
            Pin(num=9, name="AGND", func=Pin.types.PWRIN)]


@subcircuit
def motor_ctrl():
    gnd, v24, v33 = Net("GND"), Net("+24V"), Net("+3V3")
    for n in (gnd, v24, v33):
        n.drive = Pin.drives.POWER

    # ── the two buses ────────────────────────────────────────────────────────
    # This board is the END of each bus, not a pass-through, so one 4-way each --
    # the 8-way in/out pattern belongs to the tees and lever boards in the middle.
    a_h, a_l = Net("CANA_H"), Net("CANA_L")
    b_h, b_l = Net("CANB_H"), Net("CANB_L")
    # ⚠ J1 CARRIES BUS A'S WHOLE CURRENT ON ONE 3 A CONTACT, and BOM.md has the analysis
    # -- see "The bottleneck moves rather than disappears" in the 24 V bus section. In
    # short: J3 below was doubled because its ways were idle, and doing the same here is
    # not free because ways 3 and 4 carry CAN. The BOM's own conclusion is that the answer
    # is probably a firmware slew cap rather than a connector change, since Tr8x2 is
    # self-locking and the bus carries essentially nothing at rest.
    # This pointer exists because the netlist is where someone meets this connector, and
    # the analysis lives three files away.
    j1 = _xh("J1", "bus A out -- the ten motor tees")
    # ⚠ J2 IS PH AND CARRIES 5 V, NOT 24 V (user, 2026-09-21). The lever boards run off a
    # 5 V bus now (their buck is gone -- elec/lever_sensor.py), and their trunk is PH, a
    # different family from the 24 V XH motor tees so no harness can cross them. J2's +V
    # comes off this board's own +5V (the Pi rail, after F2) -- wired further down, once
    # that net exists.
    j2 = _ph4("J2", "bus B IN -- from the pedals at the leg, 5 V, JST PH side entry")
    # ⚠ J6, AND NOT J5, WHICH THIS BOARD ALREADY USES (the Pi's 5 V XH). Taking a
    # ref that exists does not collide loudly -- SKiDL renumbers the OTHER part, so
    # the Pi's two connectors silently became J8 and J9 and their placements stopped
    # matching. The only symptom was "no placement given for: J8, J9".
    # Every connector here now passes ref= as well as tag=, which is the fix
    # lever_sensor.py already documents: "passing ref= makes the tag authoritative,
    # so where a part is CREATED stops mattering."
    j6 = _ph4("J6", "bus B OUT -- to the lever chain, 5 V, JST PH side entry")
    # ⚠ J3 IS A 6-WAY, AND WAYS 5 AND 6 ARE THE POWER BUTTON (user, 2026-10-04: "let's avoid
    # a new cable between the output and motor and just put the power switch signal on the
    # same cable carrying power from the brain board to the motor board"). The button is on
    # the UI board; its two throws come down the 16-way ribbon to pi_cap, across the lights
    # cable to J7 below, over this board on copper, and out here to output_panel J10, where
    # the switch element on the 24 V inlet is. This board does not read them and puts
    # nothing on them: the pull-up lives on the output panel (the switch is a 12 V / 0.3 A
    # part), so with this board dark the lines still work -- which they must, because they
    # are what turns it on.
    # The ways are the instrument's one order (harness.py): 24 V, GND, the two switch lines
    # where a 4-way has its data, then GND and the second 24 V on ways 5 and 6. The two
    # 24 V contacts are doubled (3 A per XH contact) and are the outside ways, 12.5 mm
    # apart, so the tie runs round the other four posts on B.Cu. A 6-way plug cannot enter
    # any 4-way header on the instrument.
    j3 = Part(name="B6B-XH-A", ref_prefix="J", tag="J3", ref="J3", dest="NETLIST",
              tool="skidl", value="B6B-XH-A",
              description="24 V in from output_panel J10 + the power button's two throws out",
              footprint="Connector_JST:JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical",
              pins=[Pin(num=i + 1, name=n, func=P) for i, n in enumerate(
                  # harness.PWR_LINK: the same list output_panel J10 is built from
                  tuple({"V24": "+24V"}.get(w, w) for w in harness.PWR_LINK))])
    # the inlet had no capacitor within 28 mm; this is its HF bypass
    c29 = _c("C29", "100nF/50V", "24 V HF bypass at the inlet J3")
    v24 += c29[1]; gnd += c29[2]
    sw_up, sw_dn = Net("PWR_SW_UP"), Net("PWR_SW_DN")
    _bind(j3, harness.PWR_LINK, {"GND": gnd, "V24": v24, "PWR_SW_UP": sw_up,
                                 "PWR_SW_DN": sw_dn})
    _bind(j1, XH_PINOUT, {"GND": gnd, "V24": v24, "CAN_H": a_h, "CAN_L": a_l})
    # bus B still passes THROUGH -- it is now two connectors rather than two halves of
    # one, which is the same node with a service joint in the middle of it
    if REV == 1:
        for j in (j2, j6):
            _bind(j, harness.PH_PINOUT, {"GND": gnd, "CAN_H": b_h, "CAN_L": b_l})
    else:
        # R2: each arm is its own pair, joined to bus B's CANB only through its switch
        # (_arm_switches): J2 the pedals, J6 the levers
        ped_h, ped_l = Net("PED_H"), Net("PED_L")
        lev_h, lev_l = Net("LEV_H"), Net("LEV_L")
        _bind(j2, harness.PH_PINOUT, {"GND": gnd, "CAN_H": ped_h, "CAN_L": ped_l})
        _bind(j6, harness.PH_PINOUT, {"GND": gnd, "CAN_H": lev_h, "CAN_L": lev_l})
    # ⚠ J3 NOW DOUBLES ITS CONTACTS, AND IT IS A RATING FIX RATHER THAN TIDINESS. This
    # is the sink end of the instrument's whole 24 V trunk. BOM.md sizes that bus at
    # under 5 A and XH is rated 3 A per contact, which is exactly why the SOURCE (the
    # output panel's J7) puts two contacts on each rail -- and this end was taking all
    # of it through one. A doubled source into a single-contact sink is not doubled.
    # The cavities were previously left empty on the reasoning that wiring the CAN pair
    # to a power-only connector would hang an unterminated stub; that reasoning was
    # right about CAN and does not apply to power, which is what they carry now. Pin
    # order is the instrument's standard: 1=GND 2=+24V 3=+24V 4=GND.
    #
    # ⚠ AND THE BOTTLENECK MOVES RATHER THAN DISAPPEARS -- FLAGGED, NOT FIXED. J1 and
    # J2 are the bus outputs, and on a four-wire CAN-plus-power bus (GND, +24V, H, L --
    # the user's colour scheme) the 24 V rides ONE conductor and one contact. Bus A
    # feeds ten SERVO42D drivers, so very nearly the whole <5 A passes through a single
    # 3 A contact at J1. Doubling here is free because J3's spare ways were idle; doing
    # the same at J1/J2 is not, because those ways carry CAN. Resolving it means a
    # wider shell, a separate power bus, or a measured slew budget showing the staggered
    # peak is genuinely under 3 A -- a motor-controller decision, recorded in BOM.md.

    # ── 24 V -> 3V3, LMR16006XDDCR (LCSC C87080), same part as the lever board ─
    # TI SNVSA24 section 6: 1 CB, 2 GND, 3 FB, 4 SHDN, 5 VIN, 6 SW. SHDN floats =
    # enabled. Asynchronous, so the catch diode is required, not optional.
    u4 = Part(name="LMR16006XDDCR", ref_prefix="U", tag="U4", dest="NETLIST", tool="skidl",
              value="LMR16006XDDCR", description="60 V 0.6 A buck, 24 V -> 3V3",
              footprint="Package_TO_SOT_SMD:SOT-23-6",
              pins=[Pin(num=1, name="CB", func=P), Pin(num=2, name="GND", func=PWR),
                    Pin(num=3, name="FB", func=I), Pin(num=4, name="SHDN", func=I),
                    Pin(num=5, name="VIN", func=PWR), Pin(num=6, name="SW", func=O)])
    sw, fb, cb = Net("SW"), Net("FB"), Net("CB")
    v24 += u4["VIN"]; gnd += u4["GND"]; sw += u4["SW"]; fb += u4["FB"]; cb += u4["CB"]
    l1 = Part(name="L", ref_prefix="L", tag="L1", dest="NETLIST", tool="skidl",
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
              # Ripple 3.3 x (1 - 3.3 / 24) / (15 uH x 700 kHz) = 0.27 A, so the 0.25 A load
              # peaks at 0.39 A. LCSC C19634062, 3 x 3 x 1.5.
              # ITS OWN LAND (2026-10-06): APV's sheet asks 1.1 x 2.7 pads with a 1.0 gap;
              # the Taiyo Yuden NR-30xx land this used is 0.8 x 2.7 with 1.4, which left the
              # 0.9 mm terminals no toe.
              value="PNR3015-150M", description="15 uH buck inductor, Isat 1.4 A",
              footprint="Steel:L_APV_PNR3015",
              pins=[Pin(num=1, func=P), Pin(num=2, func=P)])
    sw += l1[1]; v33 += l1[2]
    # 60 V, not 40: its cathode is the switch node, which stands at VIN, and the rail
    # clamp's catalogue point is 38.9 V -- 1.1 V under a 40 V part before any ring.
    d1 = Part(name="DSS16", ref_prefix="D", tag="D1", ref="D1", dest="NETLIST", tool="skidl",
              value="DSS16", description="buck catch diode (Schottky, 60 V 1 A)",
              footprint="Diode_SMD:D_SOD-123",
              pins=[Pin(num=1, name="K", func=P), Pin(num=2, name="A", func=P)])
    sw += d1["K"]; gnd += d1["A"]
    cin = _c("C1", "4.7uF/50V", "buck input bulk -- 50 V part on a 24 V rail",
             "Capacitor_SMD:C_1206_3216Metric")
    v24 += cin[1]; gnd += cin[2]
    # ⚠ AND U1 HAD NO HF INPUT BYPASS AT ALL until 2026-09-19 -- only C1, which its own
    # description calls "input bulk", 11.50 mm from the VIN pin through 15.94 mm of
    # copper and two vias. Bulk at that distance is a DC reservoir; it cannot supply a
    # switching edge, because the path to it is ~10-15 nH and most of that is the B.Cu
    # stretch, a full core thickness from the plane. C21 is the part that actually holds
    # VIN up during the edge, and the only thing it has to be is CLOSE.
    c_hf = _c("C23", "100nF/50V", "buck input HF bypass -- must sit at U1's VIN/GND pins")
    v24 += c_hf[1]; gnd += c_hf[2]
    cout = _c("C2", "10uF/16V", "buck output bulk", "Capacitor_SMD:C_0805_2012Metric")
    v33 += cout[1]; gnd += cout[2]
    cboot = _c("C3", "100nF", "bootstrap, CB to SW")
    cb += cboot[1]; sw += cboot[2]
    r1 = _r("R1", "100k", "feedback divider, top")     # VOUT = 0.765 x (1 + R1/R2)
    r2 = _r("R2", "30k1", "feedback divider, bottom")
    v33 += r1[1]; fb += r1[2], r2[1]; gnd += r2[2]

    # ── the two transceivers ─────────────────────────────────────────────────
    a_tx, a_rx = Net("CAN1_TX"), Net("CAN1_RX")
    b_tx, b_rx = Net("CAN2_TX"), Net("CAN2_RX")
    u2 = _xcvr_fp("U2", "bus A -- the motors; +-58 V bus fault")
    u3 = _xcvr("U3", "bus B -- the levers and pedals")
    for u, (tx, rx, ch, cl), rtag, what in (
            # U2's pin 8 is STB: low is normal mode, and its pull-up sources 20 uA at
            # most (SLLSFS8A 5.8, IIL), so 10 k holds it at 0.2 V against a 0.99 V threshold
            (u2, (a_tx, a_rx, a_h, a_l), "R3", "bus A transceiver STB, held low = normal"),
            # U3's is Rs: a resistor to GND sets slope control. 10 k slews the edges, which
            # is right on a metre of cable in a box full of motors
            (u3, (b_tx, b_rx, b_h, b_l), "R4", "transceiver slope control")):
        tx += u["D"]; rx += u["R"]
        gnd += u["GND"]; v33 += u["VCC"]
        ch += u["CANH"]; cl += u["CANL"]
        rs = _r(rtag, "10k", what)
        u["Rs"] += rs[1]; gnd += rs[2]
    v33 += u2["VIO"]                       # the logic side is the MCU's 3.3 V
    # VIO is a supply pin of its own and wants its own capacitor (SLLSFS8A 8.4: 100 nF at
    # VCC and at VIO). The SN65HVD230 this replaced had Vref on pin 5, which wants nothing.
    c33 = _c("C33", "100nF", "U2 VIO bypass"); v33 += c33[1]; gnd += c33[2]

    # TERMINATION -- BUS A ONLY (user, 2026-09-22). A 120 ohm terminator is an END-OF-BUS
    # part, and since the controller moved to the MIDDLE of bus B it is no longer an end of
    # it. Terminating a mid-bus node puts a third 120 ohm across the pair: the two real
    # ends already load it to 60, a third drops it to 40 and the transceivers drive a load
    # they are not specified into. Bus B's two terminators now live where the bus actually
    # ends -- the +X-end lever board and the far-end pedal board, on the JP1 + R4 each
    # lever/pedal board already carries, so exactly two jumpers are closed in the
    # instrument and every board in between stays open.
    # Bus A: this board IS one end of it in every build, so its 120 ohm is wired straight
    # across the pair with nothing to close. The last motor tee is the other end.
    rt = _r("R5", "120R", "CAN termination, bus A, 1%", "Resistor_SMD:R_0603_1608Metric")
    a_h += rt[1]
    a_l += rt[2]

    # BUS-PIN CLAMPS.
    # BUS A: ONE 24 V CAN CLAMP, BECAUSE ITS TRANSCEIVER NOW SURVIVES WHAT THE CLAMP LETS
    # THROUGH (pre-order review, 2026-10-06). The pair of 5 V parts that stood here could
    # do ESD and nothing else: a 24 V conductor shares bus A's lead, and a sustained
    # contact drove a 200 mW clamp into breakdown across an unfused 6.67 A supply. It
    # failed, the bus went down, and until it failed the transceiver sat past its 16 V.
    # NUP2105L is the part made for this: two lines to a common pin, 24 V stand-off (so
    # the trunk held on a bus pin draws nanoamps), 26.2-32 V breakdown, 44 V at 8 A --
    # every figure inside the TCAN3413's +-58 V. onsemi NUP2105L/D p.1: pins 1 and 2 are
    # the lines, pin 3 the common.
    d2 = Part(name="NUP2105L", ref_prefix="D", tag="D2", ref="D2", dest="NETLIST",
              tool="skidl", value="NUP2105LT1G",
              description="bus A clamp: CAN_H and CAN_L to GND, 24 V stand-off",
              footprint="Package_TO_SOT_SMD:SOT-23",
              pins=[Pin(num=1, func=P), Pin(num=2, func=P), Pin(num=3, func=P)])
    a_h += d2[1]; a_l += d2[2]; gnd += d2[3]
    # BUS B: separate bidirectional 5 V parts. Its supply is 5 V, so nothing on its lead
    # can hold a pin above what the SN65HVD230 stands (-4..16 V); what reaches it is the
    # leg's spring pins being touched, and for that the house ESD part fits: 5 V stand-off
    # (the bus sits at 2.3 V, +-1 V of drive), about 10 V clamp. A 2-pin bidirectional
    # device is symmetric, so there is no pinout to get wrong. (D3 is not used.)
    # R2: the clamps go on the arms, at the connectors, outside the switches
    clamps = ((("D4", b_h), ("D5", b_l)) if REV == 1 else
              (("D4", ped_h), ("D5", ped_l), ("D10", lev_h), ("D11", lev_l)))
    for tag, net in clamps:
        d = Part(name="TVS", ref_prefix="D", tag=tag, ref=tag, dest="NETLIST", tool="skidl",
                 value="ESD5B5.0ST1G", description="bidirectional ESD clamp, bus pin to GND",
                 footprint="Diode_SMD:D_SOD-523",
                 pins=[Pin(num=1, func=P), Pin(num=2, func=P)])
        net += d[1]; gnd += d[2]

    # ── MCU, CH32V307WCU6 QFN-68 (LCSC C5142795) ─────────────────────────────
    # Pins off WCH's CH32V303/305/307/317 datasheet V3.9, table 3-1, QFN68 column:
    #   69 VSS (exposed pad -- KiCad numbers that land 69)
    #   5 OSC_IN  6 OSC_OUT  7 NRST  12 VSSA  13 VDDA  63 BOOT0
    #   18/49 VSS   32/50/68 VDD   17/31/51/67 VIO   (this part has a SEPARATE
    #     I/O supply, which the CH32V203 on the lever board does not)
    #   64 PB8 = CAN1_RX_2 , 65 PB9 = CAN1_TX_2   <- bus A, THE REMAP
    #   35 PB12 = CAN2_RX  , 36 PB13 = CAN2_TX    <- bus B
    #   46 PA11 = OTG_FS_DM, 47 PA12 = OTG_FS_DP  <- the Pi link
    #   48 PA13 = SWDIO    , 52 PA14 = SWCLK
    #   1 VBAT -- tied to 3V3 (2026-09-21)
    #
    # ⚠ VBAT (PIN 1) WAS NEVER CONNECTED, on this board AND the brain board, both "checked
    # against the QFN68 column". The check covered the pins that were WIRED; nothing asked
    # which pins of the package were not. VBAT feeds the backup domain (RTC, backup
    # registers) and WCH, like every part in this family, wants it tied to VDD when no
    # battery is fitted -- floating, the backup domain's supply is undefined. Found by
    # listing Table 3-1's QFN68 column whole (.ins/ch32v307_qfn68.json) against the netlist.
    #
    # ⚠ ALL TWENTY-FOUR CHECKED AGAINST THE QFN68 COLUMN, 2026-09-17, ZERO MISMATCHES --
    # numbers AND names, including every power pin, read with per-word coordinates so the
    # value taken is the one standing in the QFN68 column rather than whichever number
    # happens to be on the line. A wrong pin number here is invisible to everything
    # downstream: SKiDL connects a net to a pin NUMBER, layout places the pad it names,
    # and DRC agrees the copper matches the netlist. The board would simply not run.
    #
    # ⚠ AND THE DIRECTION OF THE CAN1 REMAP IS THE PART WORTH RE-READING. PB8 is RX and
    # PB9 is TX; an automated pass over the alternate-function table said PB8 = CAN1_TX_2,
    # which would have meant the bus-A transceiver wired backwards and a dead bus. It was
    # the extraction, not the datasheet: that table splits CAN1_RX_2 across two lines as
    # "CAN1_RX_" and "2", and the rows are close enough together that the tail of one
    # lands beside its neighbour. Read by eye off page 53, PB8 is RX. The remap exists at
    # all because CAN1's home pins are PA11/PA12, which USB is using.
    dm, dp = Net("USB_DM"), Net("USB_DP")
    nrst, boot0 = Net("NRST"), Net("BOOT0")
    osc1, osc2 = Net("OSC_IN"), Net("OSC_OUT")
    swdio, swclk = Net("SWDIO"), Net("SWCLK")
    pins = [(69, "VSS_PAD", PWR), (5, "OSC_IN", I), (6, "OSC_OUT", O), (7, "NRST", I),
            (12, "VSSA", PWR), (13, "VDDA", PWR), (18, "VSS_1", PWR), (49, "VSS_2", PWR),
            (32, "VDD_1", PWR), (50, "VDD_2", PWR), (68, "VDD_3", PWR),
            (17, "VIO_4", PWR), (31, "VIO_1", PWR), (51, "VIO_2", PWR), (67, "VIO_3", PWR),
            (35, "PB12", I), (36, "PB13", O), (46, "PA11", P), (47, "PA12", P),
            (48, "PA13", P), (52, "PA14", P), (63, "BOOT0", I),
            (64, "PB8", I), (65, "PB9", O), (1, "VBAT", PWR),
            # bring-up sense pins (docs/board-bringup-diagnostics.md 2.2, 2.3). Numbers off
            # the same QFN68 column (.ins/ch32v307_qfn68.json): 20 PA4, 21 PA5, 22 PA6,
            # 39 PC6. All three sense lines are on the part's EAST row, which opens onto
            # clear board; pins 8 and 9 (PC0, PC1), where two of them used to be, face the
            # crystal and could only leave under the part (see slug_max in the notes).
            (20, "PA4", I), (21, "PA5", I), (22, "PA6", I),
            (39, "PC6", I),
            # BOOT1. With BOOT0 high the part boots its ROM loader only if this reads low;
            # floating, it could as well boot from RAM. Tied to the belly land beside it.
            (28, "PB2", I)]
    if REV != 1:            # R2: USART1, the link and WCH's ROM loader (_flash_path)
        pins += [(44, "PA9", O), (45, "PA10", I)]
        # R2, lever flashing: 34 PD9 / 33 PD8 the arms' switches (high = USB), 56 PC12 /
        # 57 PD2 the arms' 5 V (high = on), 19 PA3 J4's pair (high = the flash lane). Numbers
        # off the QFN68 column (.ins/ch32v307_qfn68.json). Not the free north pins 37-42:
        # those face U2 / U3 and the B.Cu 24 V that rings them, and five lines more could not
        # get out through that gap (route of 2026-11-04: 11 unconnected). The two selects take
        # the EAST row's +Y corner, which faces U9 / U10 between J2 and J6 (from the west row
        # SEL_LEV crossed the whole board and failed twice); the 5 V enables and the lane
        # leave by the west row, between C13 and C11, toward U6 / U11; the lane's select by the
        # east row's -Y end, onto the column between Q2 and U7 down to U8 (from the west row
        # it crossed under the part's CAN1 pins, and from the south row it met Q1 / Q2: both
        # failed, routes of 2026-11-04).
        pins += [(34, "PD9", O), (33, "PD8", O), (56, "PC12", O), (57, "PD2", O), (19, "PA3", O)]
        # R2, PG_5V: 66 PE0 on the west row's -Y end, which faces U5, in place of 22 PA6 on the
        # east row (2026-11-07). From pin 22 the buck's power-good crossed the whole board,
        # 33 mm between two declared vias, and a nudge of C15 left it to close_last at 1.52x
        # (quality A23). PE0 is FT; its alternates are TIM4_ETR, FSMC_NBL0 and UART4_TX by
        # remap (CH32V20x_30x datasheet, pin table), none of which this board uses -- not SWD,
        # USB, CAN, the flash lane or a BOOT strap. It has its own EXTI line (PA6 shared
        # line 6 with BUSB_FAULT_N's PC6). Number off the QFN68 column.
        pins = [_p for _p in pins if _p[0] != 22] + [(66, "PE0", I)]
    u1 = Part(name="CH32V307WCU6", ref_prefix="U", tag="U1", dest="NETLIST", tool="skidl",
              value="CH32V307WCU6", description="RISC-V MCU, 2x hardware CAN",
              footprint=MCU_FP,
              pins=[Pin(num=n, name=nm, func=f) for n, nm, f in pins])
    gnd += u1["VSS_PAD"], u1["VSS_1"], u1["VSS_2"], u1["VSSA"]
    v33 += (u1["VDD_1"], u1["VDD_2"], u1["VDD_3"], u1["VDDA"],
            u1["VIO_1"], u1["VIO_2"], u1["VIO_3"], u1["VIO_4"], u1["VBAT"])
    nrst += u1["NRST"]; boot0 += u1["BOOT0"]
    gnd += u1["PB2"]
    osc1 += u1["OSC_IN"]; osc2 += u1["OSC_OUT"]
    b_rx += u1["PB12"]; b_tx += u1["PB13"]
    if REV == 1:
        a_rx += u1["PB8"]; a_tx += u1["PB9"]     # CAN1 REMAPPED -- see the header
        dm += u1["PA11"]; dp += u1["PA12"]
    else:                                       # R2: J4's pair is U7's, see _flash_path;
        a_rx += u1["PA11"]; a_tx += u1["PA12"]  # CAN1 on its home pins (header)
    swdio += u1["PA13"]; swclk += u1["PA14"]

    y1 = Part(name="Crystal", ref_prefix="Y", tag="Y1", dest="NETLIST", tool="skidl",
              # A PART, not a frequency (LCSC C403948, Yajingxin): CL 12 pF, ESR 250 ohm
              # max, C0 5 pF max, 100 uW. Lands 1 / 3 are the crystal, 2 / 4 the can.
              value="TAXM8M4RFDCET2T",
              description="8 MHz HSE, CL 12 pF -- CAN bit timing wants a crystal",
              footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
              pins=[Pin(num=i + 1, func=P) for i in range(4)])
    osc1 += y1[1]; osc2 += y1[3]; gnd += y1[2], y1[4]
    for tag, net in (("C4", osc1), ("C5", osc2)):
        # 15 pF each: CL = 15 / 2 + ~4 pF of pin and track = 11.5 pF against the
        # crystal's 12. (They were 12 pF, which is 10 pF of load and ~25 ppm fast.)
        c = _c(tag, "15pF", "crystal load"); net += c[1]; gnd += c[2]
    c_n = _c("C6", "100nF", "NRST filter"); nrst += c_n[1]; gnd += c_n[2]

    # ⚠ SWDIO AND SWCLK REACHED THE MCU AND STOPPED. Single-node nets: layout drops them
    # as unplaceable, so no copper is ever laid and DRC then compares a clean board
    # against a netlist that never asked for anything. Found 2026-09-17 by running the
    # orphan-pin check across the whole fleet after the optical board had the same fault.
    #
    # THIS BOARD IS NOT AS BAD AS THE LEVER BOARD, which had no way in at all. Here the
    # CH32V307's USB reaches a connector, so WCH's ROM bootloader is reachable in
    # principle -- but BOOT0 goes only to a pull-down and the MCU pin, so entering it
    # means tack-soldering onto a resistor pad, and SWD debugging would be unavailable
    # for the life of the board. Five pads cost nothing and remove both problems.
    for _ref, _net, _what in (("TP1", swdio, "SWDIO"), ("TP2", swclk, "SWCLK"),
                              ("TP3", nrst, "NRST"), ("TP4", gnd, "GND"),
                              # ⚠ TP5 IS FOR THE METER, NOT FOR THE PROBE. It was called
                              # "target sense", which is what an ST-Link's pin 1 is; the
                              # WCH-LinkE's 3V3 and 5V pins are power OUTPUTS, side by
                              # side. No probe wire lands here while 24 V is on, and
                              # never the 5V pin (bring-up review, 2026-10-07).
                              ("TP5", v33, "+3V3, a meter point: no probe wire")):
        _tp = Part(name="TestPoint", ref_prefix="TP", ref=_ref, dest="NETLIST",
                   tool="skidl", value="SWD",
                   description="SWD pad -- %s; bare copper, no component" % _what,
                   footprint="TestPoint:TestPoint_Pad_D1.5mm",
                   pins=[Pin(num=1, func=P)])
        _net += _tp[1]

    r_b = _r("R7", "10k", "BOOT0 pull-down"); boot0 += r_b[1]; gnd += r_b[2]
    # ...and a pad on it. BOOT0 went only to R7 and the pin, so reaching WCH's ROM loader
    # meant tacking a wire onto an 0402. Held to TP5 (3V3) through reset, with BOOT1 low
    # above, the part starts its loader. SWD stays the path the first board depends on.
    _tp6 = Part(name="TestPoint", ref_prefix="TP", ref="TP6", tag="TP6", dest="NETLIST",
                tool="skidl",
                value="BOOT0", description="BOOT0 pad -- to 3V3 through reset for the ROM "
                "loader; bare copper, no component",
                footprint="TestPoint:TestPoint_Pad_D1.0mm",
                pins=[Pin(num=1, func=P)])
    boot0 += _tp6[1]
    # Eight supply pins want their own decoupling; one bulk holds the rail up.
    for tag in ("C7", "C8", "C9", "C10", "C11", "C12", "C13", "C14"):
        c = _c(tag, "100nF", "MCU supply decoupling"); v33 += c[1]; gnd += c[2]
    c_bulk = _c("C15", "10uF", "MCU bulk", "Capacitor_SMD:C_0805_2012Metric")
    v33 += c_bulk[1]; gnd += c_bulk[2]

    # ── the link to the Pi: USB 2.0 on a top-entry XH, NOT a USB-C receptacle ──────
    # ⚠ THE USB-C COULD NOT BE PLUGGED IN (2026-09-21). It sat on the board's -Y edge with
    # its mouth facing the -Y rail, and standing on the keyhead endplate that edge is 5.5 mm
    # from the wall -- no USB-C plug, straight or right-angle, fits in front of it, let alone
    # goes in. Every other edge is as tight (9 mm to the deck, 10 to the floor, 8 to the Pi).
    # The only direction with room is straight off the board's face into the bay, which is
    # the direction every OTHER lead on this board already leaves by: a top-entry XH.
    # So the link is a USB-A lead ending in a 4-way PH housing, plugged into the Pi's
    # USB-A like the old cable was. Nothing here needed USB-C: no CC (a USB-A host has
    # none, so R8/R9 went with it), no orientation, and full speed is all the link uses.
    # ⚠ PH, IN THE INSTRUMENT'S ONE ORDER (harness.py: XH carries 24 V, PH carries 5 V; ways
    # are power, GND, data, data), not USB's own order (VBUS, D-, D+, GND). As a 4-way PH
    # the only header it can enter by mistake is a bus-B drop (5 V, GND, CAN_H, CAN_L):
    # the bus's 5 V on a VBUS way that joins nothing here, ground on ground, and a 3.3 V
    # CAN pair on the data lines. An XH in USB's order would have been a fourth thing a
    # 4-way XH plug could be, and the worst one: seated in a motor-bus drop it puts the
    # bus's 24 V on the Pi's VBUS and D-.
    # VBUS IS DELIBERATELY UNCONNECTED, as it was on the USB-C: the board runs off the 24 V
    # rail, and taking VBUS as well would leave the Pi's supply and the instrument's
    # arguing over who holds the rail. It is a landing for a future VBUS-present sense.
    vbus = Net("VBUS_NC")
    if REV == 1:
        usb = Part(name="B4B-PH-K-S", ref_prefix="J", tag="J4", ref="J4", dest="NETLIST",
                   tool="skidl",
                   value="B4B-PH-K-S",
                   footprint="Connector_JST:JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical",
                   description="USB 2.0 link to the Pi (USB-A -> PH lead): VBUS n/c, GND, D-, D+, "
                               "LCSC C131334",
                   pins=[Pin(num=i + 1, name=n, func=P) for i, n in enumerate(USB_WAYS)])
        _bind(usb, USB_WAYS, {"GND": gnd, "VBUS": vbus, "D-": dm, "D+": dp})
    else:
        _usb_c(gnd, vbus, dm, dp)
        sel_link = Net("SEL_LINK")
        sel_link += u1["PA3"]
        (l_dm, l_dp), (f_dm, f_dp) = _link_select(gnd, v33, dm, dp, sel_link)
        _flash_path(gnd, v33, l_dm, l_dp, u1, nrst, boot0)
        sel_ped, sel_lev = Net("SEL_PED"), Net("SEL_LEV")
        sel_ped += u1["PD9"]; sel_lev += u1["PD8"]
        _arm_switches(gnd, v33, b_h, b_l, f_dm, f_dp,
                      ((("U9"), (ped_h, ped_l), sel_ped, "C37", "R27", "pedal"),
                       (("U10"), (lev_h, lev_l), sel_lev, "C38", "R28", "lever")))
    # ── 24 V -> 5 V FOR THE Pi, AND THE CROWBAR THAT MATTERS MORE ────────────
    # THE POWER BOARD IS GONE AND THIS IS IT (user, 2026-09-15). It was its own
    # PCB in the tray; merging it here deletes a board, a connector and a cable --
    # but the real reason is that it deletes a JUNCTION. The 24 V trunk had to
    # feed both boards at the keyhead and the power board had only a 4-way INLET,
    # so that branch was a SPLICE, the only one in the instrument without a board
    # behind it. One board at the end of the chain needs no branch at all.
    #
    # THE MOTOR CURRENT NEVER COMES THROUGH HERE. The chain runs output panel ->
    # tees -> keyhead and every motor taps at its own tee, so what reaches this
    # board is its own draw plus the Pi's 5 V worth -- about 0.7 A at 24 V.
    #
    # ⚠ THE CROWBAR IS THE POINT, NOT THE BUCK. The Pi is fed through its GPIO
    # header, and on a Pi 4B the USB-C VBUS pin and the GPIO 5 V pins are the SAME
    # NODE with no polyfuse between them -- so that path skips every input
    # protection the Pi has. If U5 ever fails SHORT, 24 V lands on the 5 V rail and
    # takes the Pi, the OLED and the joystick with it. D9 conducts, F2 opens, and
    # the damage stops at a $0.30 part.
    v5, v5_raw = Net("+5V"), Net("+5V_RAW")
    # F1 fuses ONLY the buck's feed. The bus connectors keep their unfused 24 V --
    # fusing the trunk here would put this board in series with every motor.
    #
    # ⚠ 1.5 A, SIZED FOR THE Pi THE BOM BUDGETS. BOM.md specifies a "Pi buck >=3 A", i.e.
    # 15 W at 5 V, and U5 is a 3 A part chosen to match. Referred to 24 V through this fuse:
    #
    #     Pi draw    eff 90%    eff 85%    eff 80%
    #       3.0 A     0.694 A    0.735 A    0.781 A     46 / 49 / 52 % of F1
    #       1.5 A     0.347      0.368      0.391       23 / 25 / 26 %
    #
    # and 0.92 A (61 %) at U5's 18.1 V turn-on threshold with the 5 V rail fully loaded.
    # A fuse is run at 75 % of rating or less continuously; a 1 A part sat at 69-92 % here
    # and would have opened on a sagging rail with the Pi's ports loaded. The job is still
    # fault containment -- a shorted U5 must not feed the fault back into the trunk -- and
    # 1.5 A against a brick good for 6.67 A does that as surely as 1 A did. The copper
    # behind it is 0.6 mm (1.6 A at a 10 C rise).
    # ⚠ THE FUSE'S RESISTANCE IS PART OF THE INPUT FILTER, so it is chosen WITH the rail
    # clamp (D8) and not on its own: see the live-plug note below.
    v24_buck = Net("+24V_BUCK")
    f1 = Part(name="Fuse", ref_prefix="F", tag="F1", dest="NETLIST", tool="skidl",
              value="JFC1206-1150FS", description="1.5 A 63 V: 24 V fuse for the buck -- a shorted U5 "
              "must not feed the fault back out into the trunk",
              footprint="Fuse:Fuse_1206_3216Metric",
              pins=[Pin(num=1, func=P), Pin(num=2, func=P)])
    # ⚠ J3 PLUGGED IN LIVE: F1, D8 AND R23 ARE ONE DECISION. U5's input bank is ceramic --
    # about 9 uF at 24 V of bias -- and a live lead is an inductor: the bank rings toward
    # twice the supply through it, on a current set by the lead and the bank, not by the
    # brick's limit. What stands in the bank's branch is F1's cold resistance, and what
    # holds the rail is D8. Worked as lead inductance into C1 (2.2 uF at bias, D8 across
    # it) and through the fuse into the bank, from 26.4 V over leads of 0.3 to 2 uH and
    # 30 to 120 mohm (JDT JFC1206FS table p.2: 1.0 A 490 mohm, 1.5 A 240, 2.0 A 132):
    #
    #     F1        D8          rail      U5 VIN    in D8     fuse I2t
    #     1.0 A     SMAJ24A     34.3 V    31.1 V     5.3 A    7 % of pre-arc
    #     1.5 A     SMAJ24A     37.7      36.5       9.0      9 %
    #     1.5 A     SMCJ24A     34.1      33.4      18.9      9 %      <- this board
    #     2.0 A     SMCJ24A     35.6      35.3      24.9      5 %
    #
    # U5 operates to 36 V (38 absolute). The larger fuse alone would have taken VIN past
    # 36 V; with the 1.5 kW clamp it stays 2.6 V under. 2 A buys nothing the load needs
    # and spends most of that margin.
    # R23 is a 0 ohm link in the same branch: the board is routed through it, and it is
    # the land for a damper if a bench plug-in ever shows more ring than this. (A thick-
    # film 1206 has no published rating for the 40 A, 10 us pulse it would see, which is
    # why the damping is the fuse's and not a resistor's.)
    v24_f = Net("+24V_F")
    r23 = _r("R23", "0R", "link in U5's input branch; a damper's land if one is wanted -- see note",
             "Resistor_SMD:R_1206_3216Metric")
    v24 += r23[2]
    v24_f += r23[1], f1[1]
    v24_buck += f1[2]
    sw5, boot5, vcc5, fb5, en5 = (Net("SW5"), Net("BOOT5"), Net("VCC5"),
                                  Net("FB5"), Net("EN5"))
    for n in (v5, v5_raw):
        n.drive = Pin.drives.POWER
    # LMR33630: 3.8-36 V in, 3 A, SYNCHRONOUS (no catch diode), HSOIC-8 with a
    # thermal pad. 36 V of absolute maximum against a 24 V rail shared with ten
    # stepper drivers is the headroom that matters; the 24 V-max parts in this
    # class have none at all.
    u5 = Part(name="LMR33630ADDAR", ref_prefix="U", tag="U5", ref="U5", dest="NETLIST",
              tool="skidl", value="LMR33630ADDAR",
              description="36 V 3 A synchronous buck, 24 V -> 5 V for the Pi",
              footprint="Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm",
              pins=_LMR33630_DDA_PINS())
    v24_buck += u5["VIN"]
    en5 += u5["EN"]
    fb5 += u5["FB"]
    # The exposed pad is the ground connection AND the only heat path off the die.
    gnd += u5["PGND"], u5["AGND"]
    sw5 += u5["SW"]
    boot5 += u5["BOOT"]
    vcc5 += u5["VCC"]
    l2 = Part(name="L", ref_prefix="L", tag="L2", dest="NETLIST", tool="skidl",
              # ⚠ A PART, CHOSEN FOR SATURATION (2026-10-04; TDK, LCSC C415364). At 400 kHz the
              # ripple is 5 x (1 - 5/24) / (6.8 uH x 400 kHz) = 1.46 A, so 3 A of load peaks
              # at 3.73 A, and TI asks for a saturation current at or above the high-side
              # limit (4.5 A typ, SNVSAN3F 9.2.2.4). The Bourns SRN6028 this said, and the
              # 6028-size parts on its land, saturate at 2.6 A -- under the PEAK.
              # This one: 4.7 A saturation, 3.6 A rms, 36 mOhm, 6.0 x 6.0 x 4.5.
              # Do not substitute a 6028. Nearest alternate: Sunlord SWPA6045S6R8MT
              # (4.3 A, C57254), whose land is 0.15 mm wider each end.
              value="VLS6045EX-6R8M",
              description="6.8 uH 5 V buck inductor, Isat 4.7 A, shielded 6x6x4.5",
              footprint="Inductor_SMD:L_TDK_VLS6045EX_VLS6045AF",
              pins=[Pin(num=1, func=P), Pin(num=2, func=P)])
    sw5 += l2[1]
    v5_raw += l2[2]
    # 1206 for the DC-BIAS derating, not merely the voltage rating: an 0805 50 V
    # part loses most of its capacitance at 24 V bias.
    for tag, val in (("C16", "10uF/50V"), ("C17", "10uF/50V")):
        c = _c(tag, val, "5 V buck input bulk", "Capacitor_SMD:C_1206_3216Metric")
        v24_buck += c[1]; gnd += c[2]
    # 220 nF in an 0603, which is what TI asks by name: "a small case size, 220-nF ceramic
    # capacitor must be used at the input, as close a possible to the regulator"
    # (SNVSAN3F 9.2.2.6). It was 100 nF.
    c18 = _c("C18", "220nF/50V", "5 V buck input HF bypass -- across VIN / PGND at the pins",
             "Capacitor_SMD:C_0603_1608Metric")
    v24_buck += c18[1]; gnd += c18[2]
    c19 = _c("C19", "1uF", "5 V buck VCC bypass")
    vcc5 += c19[1]; gnd += c19[2]
    c20 = _c("C20", "100nF", "5 V buck bootstrap -- BOOT to SW")
    boot5 += c20[1]; sw5 += c20[2]
    for tag in ("C21", "C22", "C31", "C32"):
        # FOUR, which is the table's row (SNVSAN3F table 9-2, 400 kHz / 5 V: 4 x 22 uF). There
        # were two, and the converter is compensated inside for the table's bank.
        # 1206 / 25 V, for what is LEFT at 5 V of bias: about 15 uF each, so about 60 uF
        # on the node before the fuse, against the 72 uF the worked example arrives at and
        # equation 6's 37.5 uF for a 1.5 A step inside 250 mV.
        c = _c(tag, "22uF/25V", "5 V output bulk", "Capacitor_SMD:C_1206_3216Metric")
        v5_raw += c[1]; gnd += c[2]
    # Feedback from the RAW node, BEFORE the fuse: regulating after F2 would put
    # the fuse's resistance inside the loop and let a warm fuse move the rail.
    r10 = _r("R10", "100k", "5 V feedback divider, top")
    # 24k9: VREF is 1.0 V (LMR33630 datasheet SNVSAN3), so RFBB = RFBT / (VOUT/VREF - 1)
    # = 100k / 4 = 25k, and TI's own 5 V example in that datasheet uses 100k / 24.9k.
    r11 = _r("R11", "24k9 1%", "5 V feedback divider, bottom -- 5.02 V with R10")
    v5_raw += r10[1]; fb5 += r10[2], r11[1]; gnd += r11[2]
    # EN divider: hold the converter off until the 24 V rail is up, so it does not
    # try to start into a sagging supply and chatter.
    # The EN pin has a PRECISION threshold -- 1.231 V typ, 1.2 to 1.26 over temperature
    # (LMR33630 datasheet, VEN-H) -- which is what makes an external divider a real UVLO
    # rather than a pull-up. For turn-on at 18 V the divider must be 18/1.231 = 14.6:1,
    # so 137k over 10k (147k total) trips at 18.1 V typical and 17.6 to 18.5 V across the
    # threshold's own spread. Enable leakage is 0.2 nA, so a 147k divider is not loaded.
    r12 = _r("R12", "137k 1%", "5 V EN/UVLO divider, top -- turn-on at 18.1 V")
    r13 = _r("R13", "10k 1%", "5 V EN/UVLO divider, bottom")
    v24 += r12[1]; en5 += r12[2], r13[1]; gnd += r13[2]

    f2 = Part(name="Fuse", ref_prefix="F", tag="F2", dest="NETLIST", tool="skidl",
              value="JFC1206-1400FS", description="4 A 63 V: 5 V output fuse -- the element D9 blows when "
              "U5 fails short", footprint="Fuse:Fuse_1206_3216Metric",
              pins=[Pin(num=1, func=P), Pin(num=2, func=P)])
    v5_raw += f2[1]; v5 += f2[2]
    # 5 V out on TWO contacts and GND on two. It is a PH because it is 5 V (harness.py:
    # XH carries 24 V, PH carries 5 V) and a 6-way because PH is 2 A per contact and the
    # design draw is 3 A: ways 1 and 6 carry 1.5 A each, ways 3 and 4 carry nothing.
    j5 = Part(name="B6B-PH-K-S", ref_prefix="J", tag="J5", ref="J5", dest="NETLIST",
              tool="skidl",
              value="B6B-PH-K-S",
              description="5 V to the Pi's GPIO pins 2/4 + 6/9, LCSC C131342",
              footprint="Connector_JST:JST_PH_B6B-PH-K_1x06_P2.00mm_Vertical",
              pins=[Pin(num=i + 1, name=n, func=P)
                    for i, n in enumerate(                 # = pi_cap J2, one list
                        {"V5": "+5V"}.get(w, w) for w in harness.PI_5V_LINK)])
    _bind(j5, harness.PI_5V_LINK, {"GND": gnd, "V5": v5})
    # THE LEVER BUS'S 5 V. Eleven boards at ~30 mA each (CH32V203 + SN65HVD230 + MT6701,
    # through each board's own AP2112K) is ~0.33 A on U5, which is a 3 A part sized for
    # the Pi. At a typical Pi draw (0.6-1.5 A) that is comfortable; at the full 3 A the
    # BOM budgets for the Pi it is 11 % over U5's rating -- the same "the Pi's USB ports
    # are not a free expansion slot" limit F1's note already names. And a D9 crowbar
    # event now also drops the lever bus, which is the right way round: nothing senses
    # while the Pi is dark anyway.
    # ⚠ AND IT IS BEHIND A CURRENT-LIMITED SWITCH NOW (2026-10-04). The wiring notes and
    # src/leg_pogo.py have always said bus B runs "behind a current-limited switch"; this
    # netlist tied J2 / J6's 5 V way straight to +5V, behind nothing but F2's 4 A. Bus B's 5 V
    # is the one rail on this board that leaves the instrument's inside: it crosses the leg
    # joints on spring pins a hand or a dropped tool can bridge, and a short there pulled
    # the Pi's rail down with it until a 4 A fuse opened.
    # TPS2553 (TI SLVS841F): constant-current, 2 us to a short, reverse blocking, 85 mOhm.
    # RILIM 49.9k -> 475 / 520 / 565 mA (p.7, the datasheet's own row, -40..125 C). The
    # load is 0.33 A, so the MINIMUM limit is 44 % over it and the maximum is a sixth of
    # what F2 passes. Drop at 0.33 A: 28 mV typical, 45 mV hot (135 mOhm).
    # Constant-current and NOT the -1 latch-off part: eleven boards' input capacitors are
    # a start-up into a capacitive load, which a latching part can refuse for ever.
    # EN (active high on the 2553, p.5) is tied to IN: the bus is up whenever 5 V is.
    # FAULT is open-drain, active low; PC6 reads it with its INTERNAL pull-up, the same
    # arrangement as PG_5V on PA6, so "bus B is shorted" is something the board can say
    # over USB. ⚠ FIRMWARE: PC6 must be an input WITH PULL-UP.
    v5_b = Net("+5V_BUSB")
    v5_b.drive = Pin.drives.POWER
    u6 = Part(name="TPS2553DBVR", ref_prefix="U", tag="U6", ref="U6", dest="NETLIST",
              tool="skidl", value="TPS2553DBVR",
              description="bus B 5 V current-limited switch, 0.52 A (LCSC C55266)",
              footprint="Package_TO_SOT_SMD:SOT-23-6",
              pins=[Pin(num=1, name="IN", func=P), Pin(num=2, name="GND", func=P),
                    Pin(num=3, name="EN", func=P), Pin(num=4, name="FAULT", func=P),
                    Pin(num=5, name="ILIM", func=P), Pin(num=6, name="OUT", func=P)])
    gnd += u6["GND"]
    v5_b += u6["OUT"]
    if REV == 1:
        v5 += u6["IN"], u6["EN"]
        for j in (j2, j6):
            _bind(j, harness.PH_PINOUT, {"V5": v5_b})
    else:
        # R2, lever flashing: one limiter per arm, each switchable, so this board can
        # power-cycle an arm (docs/lever-usb-flash.md: the first board of an arm, and step
        # 5). U6 is now the pedals' (J2), U11 the levers' (J6), the same part and limit:
        # the lever arm is six boards at 80 mA peak, 0.48 A, under the 475 mA minimum only
        # at every board's peak at once. EN (active high, VIH 2 V, p.6) from PC7 / PC8, and
        # pulled UP: with this board's MCU blank or in reset the arms are on, as R1's were.
        # FAULT: both open drains on PC6, wire-ORed; which arm it is, firmware finds by EN.
        v5 += u6["IN"]
        v5_lev = Net("+5V_BUSB_LEV")
        v5_lev.drive = Pin.drives.POWER
        _bind(j2, harness.PH_PINOUT, {"V5": v5_b})
        _bind(j6, harness.PH_PINOUT, {"V5": v5_lev})
        u11 = Part(name="TPS2553DBVR", ref_prefix="U", tag="U11", ref="U11", dest="NETLIST",
                   tool="skidl", value="TPS2553DBVR",
                   description="lever arm 5 V current-limited switch, 0.52 A (LCSC C55266)",
                   footprint="Package_TO_SOT_SMD:SOT-23-6",
                   pins=[Pin(num=1, name="IN", func=P), Pin(num=2, name="GND", func=P),
                         Pin(num=3, name="EN", func=P), Pin(num=4, name="FAULT", func=P),
                         Pin(num=5, name="ILIM", func=P), Pin(num=6, name="OUT", func=P)])
        v5 += u11["IN"]; gnd += u11["GND"]; v5_lev += u11["OUT"]
        en_ped, en_lev = Net("EN_PED"), Net("EN_LEV")
        en_ped += u6["EN"], u1["PC12"]
        en_lev += u11["EN"], u1["PD2"]
        for tag, net, what in (("R30", en_ped, "U6"), ("R31", en_lev, "U11")):
            r = _r(tag, "100k", "%s EN pull-up: the arm is powered unless firmware says off" % what)
            v33 += r[1]; net += r[2]
        ilim_l = Net("BUSB_LEV_ILIM")
        r29 = _r("R29", "49k9 1%", "lever arm current limit: 520 mA typ (TPS2553 p.7)")
        ilim_l += u11["ILIM"], r29[1]; gnd += r29[2]
        c39 = _c("C39", "1uF/16V", "TPS2553 OUT bypass (U11), at the pin")
        v5_lev += c39[1]; gnd += c39[2]
        c40 = _c("C40", "100nF", "TPS2553 IN bypass (U11), at the pin (p.5)")
        v5 += c40[1]; gnd += c40[2]
        c41 = _c("C41", "10uF/16V", "lever arm 5 V bulk at J6, after the limit (as C28 at J2)",
                 "Capacitor_SMD:C_0805_2012Metric")
        v5_lev += c41[1]; gnd += c41[2]
    ilim = Net("BUSB_ILIM")
    r22 = _r("R22", "49k9 1%", "bus B current limit: 520 mA typ (TPS2553 p.7)")
    ilim += u6["ILIM"], r22[1]; gnd += r22[2]
    busb_flt = Net("BUSB_FAULT_N")
    busb_flt += u6["FAULT"], u1["PC6"]
    if REV != 1:
        busb_flt += u11["FAULT"]
    c25 = _c("C25", "100nF", "TPS2553 IN bypass -- 0.1 uF or more, at the pin (p.5)")
    v5 += c25[1]; gnd += c25[2]
    # the fused 5 V had no capacitor of its own: every one sat on +5V_RAW, the other side
    # of F2. This is J5's and U6's local bulk.
    c27 = _c("C27", "10uF/16V", "+5V local bulk after F2, for J5 and U6",
             "Capacitor_SMD:C_0805_2012Metric")
    v5 += c27[1]; gnd += c27[2]
    c28 = _c("C28", "10uF/16V", "bus B 5 V bulk at J2 / J6, after the limit",
             "Capacitor_SMD:C_0805_2012Metric")
    v5_b += c28[1]; gnd += c28[2]
    # ...and the switch's own output capacitor, at the pin: C28 is the bus's bulk and sits
    # 36 mm away at the connectors, which is no bypass for the limiter's output.
    c30 = _c("C30", "1uF/16V", "TPS2553 OUT bypass, at the pin")
    v5_b += c30[1]; gnd += c30[2]

    for tag, net in (("D6", dp), ("D7", dm)):
        d = Part(name="TVS", ref_prefix="D", tag=tag, ref=tag, dest="NETLIST", tool="skidl",
                 # 0.5 pF, 5 V stand-off, bidirectional (LRC, LCSC C5274293)
                 value="LESD5L5.0CT1G", description="USB data-line ESD clamp",
                 footprint="Diode_SMD:D_SOD-523",
                 pins=[Pin(num=1, func=P), Pin(num=2, func=P)])
        net += d[1]; gnd += d[2]

    # ⚠ THESE TWO ARE CREATED LAST ON PURPOSE. SKiDL numbers a ref_prefix group by
    # CREATION order and ignores the tag, so building them beside the buck -- where
    # they belong logically -- handed them D6/D7 and pushed the USB clamps to D8/D9.
    # The placement dict and the CAD table both key on the ref, so the names have to
    # follow the parts, not the narrative.
    # ⚠ A 24 V CLAMP, AND THE 1.5 kW ONE. What matters behind it is U5: 36 V operating,
    # 38 V absolute. A clamp's voltage rises with the current it is handed, from its
    # breakdown (26.7-29.5 V for every 24 V part) to its catalogue VC (38.9 V) at its
    # rated pulse -- and that pulse is 10.3 A for an SMAJ, 15.5 A for an SMBJ and 38.6 A
    # for an SMCJ. So the package sets how much surge it takes to reach U5's limits:
    #
    #              36 V at     38 V at
    #     SMAJ24A    7.1 A       9.3 A
    #     SMBJ24A   10.7 A      14.0 A
    #     SMCJ24A   26.7 A      34.9 A      <- this board
    #
    # The brick limits at up to about 10 A and the ten drivers return what their windings
    # held, so the small part had no margin worth the name. A 30 V clamp (breakdown
    # 33.3-36.8 V, 48.4 V at its pulse) could not hold the rail inside U5's operating range
    # at all.
    # WHAT IT COSTS: it stands off 24 V, and the supply is 24 V +-3 % (24.72 V). Under
    # breakdown it leaks microamps. If motor regeneration or a failing supply holds the
    # rail above 26.7 V it CONDUCTS, and no pulse part can do that for long: it fails
    # short and the supply hiccups. That is the right way round -- the alternative was the
    # converter failing instead. Whether the rail ever sits there is a bench question (one
    # scope trace during the fastest all-motor stop).
    d8 = Part(name="D_TVS", ref_prefix="D", tag="D8", ref="D8", dest="NETLIST", tool="skidl",
              value="SMCJ24A", description="24 V rail clamp, 1.5 kW -- the trunk is shared "
              "with ten stepper drivers", footprint="Diode_SMD:D_SMC",
              pins=[Pin(num=1, func=P), Pin(num=2, func=P)])
    v24 += d8[1]; gnd += d8[2]

    d9 = Part(name="D_TVS", ref_prefix="D", tag="D9", ref="D9", dest="NETLIST", tool="skidl",
              value="SMBJ5.0A", description="THE CROWBAR: clamps the 5 V rail and "
              "draws enough through F2 to open it", footprint="Diode_SMD:D_SMB",
              pins=[Pin(num=1, func=P), Pin(num=2, func=P)])
    v5 += d9[1]; gnd += d9[2]

    # â”€â”€ THE LED STRIP'S 5 V: A SECOND BUCK, NOT A BIGGER ONE (user, 2026-09-28) â”€â”€â”€â”€â”€â”€
    # The strip is 36 RGBW LEDs over four sections and draws 2.2 A at full white. Feeding
    # it from U5 was considered and does not fit: U5 is a 3 A part already budgeted at 3 A
    # for the Pi, and F1 -- a 1 A fuse on the 24 V side -- already sits at 69-78 % of
    # rating at that draw. Pi + strip is 5.2 A on a 3 A buck and ~1.27 A through a 1 A
    # fuse. F1's own note names this exact limit ("the Pi's ports are not a free expansion
    # slot"), so the answer is a separate converter rather than a larger shared one.
    #
    # âš  AND SEPARATE IS BETTER THAN SHARED HERE FOR TWO MORE REASONS, not just current.
    # A shared rail would put the strip's PWM current steps on the Pi's supply, and it
    # would mean a crowbar event on either one taking out the other. Two bucks off the
    # same 24 V trunk keep those faults apart, and cost one IC: the part is the SAME
    # LMR33630ADDAR as U5, so this adds a placement and not an SKU.
    #
    # âš  THE RAIL IS +5V_LED AND IT NEVER MEETS +5V. It leaves on J7, crosses to pi_cap's
    # J4, and pi_cap passes it to the strip on J3 beside the SPI pair -- so ONE cable
    # reaches the strip carrying both, which is what pi_cap was built for. The two 5 V
    # rails share only GND.
    # ⚠ SUPERSEDED 2026-09-30 (docs/lighting-bus.md 3-4): THERE IS NO LED BUCK ANY MORE.
    # Everything above this line is the history of U6, a second LMR33630 that made 5 V for
    # one LED strip. The strip is gone; the lights are now the two fret boards and the foot
    # strip, and EVERY lit board carries its own buck (a made rail sent down 600 mm of cable
    # drops a third of the sink headroom, and drops more the brighter it gets). So what this
    # board owes the lights is 24 V AND NOTHING ELSE: a fuse, local bulk, and J7.
    # Gone with U6: L3, C25, C27-C31, R14-R17, F4, D10 and the PG_LED line into PC6.
    # 1.70 A with every zone of all three boards at full white (software-capped worst case),
    # so 3 A: 57 % of rating, inside the 75 % continuous rule. Same SKU as F2. D8 already
    # clamps the trunk this branches from.
    v24_led = Net("+24V_LED")
    v24_led.drive = Pin.drives.POWER
    f3 = Part(name="Fuse", ref_prefix="F", ref="F3", tag="F3", dest="NETLIST",
              tool="skidl", value="JFC1206-1300FS",
              description="24 V fuse for the lighting bus -- a short on a 600 mm LED "
                          "cable must not take the motor trunk down",
              footprint="Fuse:Fuse_1206_3216Metric",
              pins=[Pin(num=1, func=P), Pin(num=2, func=P)])
    v24 += f3[1]; v24_led += f3[2]
    c24 = _c("C24", "10uF/50V", "lighting-bus local bulk, after the fuse",
             "Capacitor_SMD:C_1206_3216Metric")
    v24_led += c24[1]; gnd += c24[2]
    c26 = _c("C26", "100nF/50V", "lighting-bus HF bypass at J7")
    v24_led += c26[1]; gnd += c26[2]
    # ONE contact each way since 2026-10-04: 1.70 A is 57 % of an XH contact's 3 A, and
    # ways 3 and 4 are the power button's two throws, arriving from pi_cap J4 and leaving
    # on J3. See J3.
    j7 = Part(name="B4B-XH-A", ref_prefix="J", ref="J7", tag="J7", dest="NETLIST",
              tool="skidl", value="B4B-XH-A",
              description="24 V to the lights via pi_cap J4, + the power button's throws in",
              footprint=XH_FP,
              pins=[Pin(num=i + 1, name=n, func=P)
                    for i, n in enumerate(                 # = pi_cap J4, one list
                        {"V24": "+24V_LED"}.get(w, w) for w in harness.LIGHTS_LINK)])
    _bind(j7, harness.LIGHTS_LINK, {"GND": gnd, "V24": v24_led, "PWR_SW_UP": sw_up,
                                    "PWR_SW_DN": sw_dn})

    # ── BRING-UP SENSE: the board reports its own rails (2026-09-30) ─────────────────────
    # docs/board-bringup-diagnostics.md 2.2 and 2.3. No LEDs: the MCU reads these and says
    # so over USB, which works with the board shut inside the keyhead.
    # PG is OPEN-DRAIN and each line uses the MCU's INTERNAL pull-up, so power-good costs
    # two tracks and no parts. (Until the pinout fix both PG pins were listed "NC".)
    # ⚠ FIRMWARE: PA6 (R1) / PE0 (R2) must be an input WITH PULL-UP, or it reads low for ever.
    pg5 = Net("PG_5V")
    pg5 += u5["PG"], u1["PA6" if REV == 1 else "PE0"]
    # Rail sense into two ADC pins, side by side. PA4 = ADC4 (24 V), PA5 = ADC5 (5 V) --
    # in the order their dividers stand east of the row: the 24 V one is the further and
    # its lane goes round the south of the 5 V one, so it takes the southern pin --
    # read off the CH32V307WCU6 pin drawing in WCH's datasheet V3.4 ("20 PA4/ADC4/DAC0",
    # "21 PA5/ADC5/DAC1", "22 PA6/ADC6"), 2026-10-07.
    #   +24V: 100k / 10k -> 2.18 V at 24 V, 2.73 V at a 30 V overshoot: inside 3.3 V always.
    #   +5V : 10k / 10k  -> 2.50 V.
    # A sagging trunk under motor load is the fault no static meter reading shows.
    sense24, sense5 = Net("SENSE_24V"), Net("SENSE_5V")
    r20 = _r("R20", "100k", "+24V sense divider, top")
    r21 = _r("R21", "10k", "+24V sense divider, bottom")
    v24 += r20[1]; sense24 += r20[2], r21[1], u1["PA4"]; gnd += r21[2]
    r18 = _r("R18", "10k", "+5V sense divider, top")
    r19 = _r("R19", "10k", "+5V sense divider, bottom")
    v5 += r18[1]; sense5 += r18[2], r19[1], u1["PA5"]; gnd += r19[2]


# ── the board ────────────────────────────────────────────────────────────────
# 40 x 35, sized by its own contents like the TRRS adapter and NOT by a housing:
# it replaces teensy_ifc in the electronics tray, whose 18 x 13 footprint was for
# two transceivers and three headers. The tray has the room -- deleting the Teensy
# and its audio shield freed far more than this needs -- but the tray must be
# rebuilt around this outline rather than the other way round.
# ⚠ 10 mm LONGER IN +Y (user, 2026-09-25: "feel free to make the PCB larger given the need
# for this extra space"). Reserving the -Y edge for the bus-B pair left J4 with NO legal
# site anywhere above y -12 -- sitesearch returned 984 legal sites and not one of them
# clear of the band the JSTs now own. The board was simply full.
# +Y and not +X, because board +X IS the downward edge, so growing
# there would lengthen the very edge we shortened by rotating. board +Y is world UP, which
# costs nothing -- the bay has headroom once the board drops to the chassis floor.
# ⚠ AUTHORED IN THE ORIENTATION IT IS BUILT IN, WITH NO ROTATION APPLIED LATER (user
# rule, standing: "we shouldn't define one orientation and then a rotation, we should just
# define the proper orientation from the start"). This board hangs in the keyhead endplate
# with its +X EDGE FACING THE CHASSIS FLOOR -- electronics.stand() maps flat +X to world
# -Z -- and that edge carries the two bus-B JSTs and nothing else, because anything on it
# would have its cable pointing down through the service hole.
# So the +X EDGE is the 46 mm one (the narrow edge: a shorter downward edge sterilises
# less of the board), which makes BOARD_W the 68 mm span ACROSS the board and BOARD_L
# the 46 mm edge itself. The ear is at the -X end, which stands at the TOP.
# It was briefly written the other way up with electronics.MCTRL_ROT = 90 and a swap
# branch; that is the mapping-bolted-on-the-end this rule exists to prevent, and it is
# gone -- MCTRL_ROT with it.
# ⚠ THE DOWNWARD EDGE IS SET BY THE JST FACE, NOT BY A ROUND NUMBER (user, 2026-09-25:
# "there appears to be a fair amount of PCB -z of the JST connectors ... we would want the
# PCB to extend at most to the edge of the connector and perhaps sit a touch back").
# At 68.0 the +X edge stood at x 34.00 while J2/J6's bodies ended at 28.30 -- 5.70 mm of
# bare laminate hanging below the plugs, with nothing on it (D6/D7, the next parts out,
# stop at 25.00). That is 5.70 mm of extra hole the chassis floor has to give up for no
# board, and the downward edge is the one length we have been paying to keep short.
# The frame had to shrink rather than the edge move: outline_mm is the POUR's layout
# region and it is centred on the origin, so an asymmetric board would pour off-centre.
# So BOARD_W drops 6.20 and all 64 placements moved +3.10 in x to re-centre -- the parts
# did not move relative to each other or to the -X end, only the origin did.
# The 0.50 is the "touch back": J2/J6 now overhang the edge by that much, so the plug
# face is the lowest thing on the board and no laminate reaches past it.
# ⚠ BOARD_L 62.0 -> 55.0 (2026-09-29): 7.00 mm OF BARE LAMINATE CAME OFF THE PI-FACING
# EDGE so a plug can reach the Pi's USB ports. Measured on this file's own placements: the 82
# parts occupied y -22.00..28.50, 50.50 of a 62.00 board, leaving 9.00 mm empty below the
# lowest part (D6/D7, the USB ESD clamps) and 2.50 above the highest. _MCTRL_CY maps
# board-local -31.00 to world y -41.50, which is the edge sitting 4.68 mm off the Pi's port
# face -- so the empty 9 mm was exactly where the gap had to come from.
# ALL 82 PLACEMENTS MOVED y -3.50 with it, which keeps every part where it was relative to
# the +Y edge: new span -25.50..25.00 inside +-27.50, so 2.00 of edge clearance at -Y
# (D6/D7) and 2.50 at +Y. Nothing was re-placed; the board was re-centred.
# ⚠ src/electronics.py's _MCTRL_CY must go -10.5 -> -7.0 to match, or the board shrinks
# from BOTH ends and the +Y edge walks into body_adapter_0 (inner face y 21.15, and the old
# +Y edge at 20.50 had only 0.65 mm of slack). Route FIRST, then move the centre, so a
# routing failure stays separable from a placement failure.
BOARD_W, BOARD_L = 61.8, 55.0

# R1 (the board as ordered 2026-10-08, MOTOR_CTRL_REV=1) is every placement and note below as
# they stood at that order; R2 (the default) is the backlog in docs/bronner-work-items.md,
# "R2 BACKLOG, motor_ctrl", applied in the REV block under BOARD_NOTES.
REV = int(os.environ.get("MOTOR_CTRL_REV", "2"))
assert REV in (1, 2), "MOTOR_CTRL_REV is 1 (the board in hand) or 2"

# THE MOUNTING EAR was added 2026-09-21 on the user's "having the screw adjacent ...
# doesn't provide as strong of retention", and removed 2026-09-29 on their own report that
# its hole was never used. Both are right: a screw through the board IS better retention,
# and this one could not be reached -- see below. If a through-board mount is wanted again
# it needs a corner whose BOSS clears the nut height-adjust block, which is the thing that
# actually decided it, and that is a placement question before it is an outline one.
# ⚠ THE EAR IS GONE (user, 2026-09-29: this board "has a hole designed for an M4 screw
# that isn't being used"). It was right, and the hole was worse than merely spare:
#   * its boss cannot be used from where it is -- it projects into the nut height-adjust
#     block, 625 mm3 through nut_slide_insert_2 when it was tried, so the one fastening
#     point the board offered was a fastening point that could not be fastened; and
#   * it made the board 70.50 wide instead of 61.80, and src/electronics.py hands that
#     width to pcb_hold_xy. Every hold point on this board was therefore computed against
#     a rectangle the laminate does not occupy -- an unused hole steering the fastener
#     that replaced it.
# The board is a plain rectangle now and the M4 lives beside its edge, same as the Pi's.

TP6_X, TP6_Y = 4.10, -5.50     # elec/sitesearch.py: the nearest legal site to R7, 5.6 mm

BOARD_NOTES = {
    # HOW THE BOARD IS HELD (quality A35, owner 2026-12-03): plastic first, then a neighbouring part
    # with its own screws, then one screw through the board.
    "mounting": {
        "retired": (
                    "R1, ordered: the v1 bay's controller. Not in the v2 instrument -- the brain "
                    "board replaced it. It stood on a v1 post with an M4 beside its edge"),
    },
    "outline_mm": (BOARD_W, BOARD_L),
    # (no outline_poly and no cutouts: with the ear gone the board is exactly outline_mm, and
    # a rectangle is better said by its absence than by four points restating it. No
    # mounting_hole_xy either -- there is no hole in this board to mount through.)
        # J4 going XH moved the router's first pass and OSC_OUT (Y1 -> U4) came back open at the
    # default ten; more passes let it rip up and re-lay (route.py PASSES note). R2: 40 --
    # at 20, two seeds' nudges left nets open that 40 closes (2026-11-07)
    "router_passes": 20 if REV == 1 else 40,
    "layers": 4,
    "thickness_mm": 1.6,
    # SKiDL numbers refs by INSTANTIATION order, not by tag: U1 is the buck,
    # U2/U3 the transceivers, U4 the MCU. Named as they come out.
    # Three 13.49 mm XH courtyards are 40.47 in a row and the board is 40, so the
    # power connector turns 90 onto the +X edge instead of joining the other two.
    # THE BOARD GREW +Y, FROM 35 TO 58, AND THE ORIGINAL LAYOUT DID NOT MOVE.
    # Every pre-merge part keeps its position against the -Y edge (a flat -11.50 in
    # board-local Y, which is where the centre went), so the routing that was already
    # proven is disturbed as little as possible; the 5 V section lives entirely in
    # the strip the growth added.
    # ⚠ BOTH BUCKS' SUPPORT PARTS WERE RE-SEATED AT THEIR PINS, 2026-10-04 (quality M13).
    # Measured on the placed board before: U1's bootstrap capacitor 12 mm from CB / SW, its
    # feedback divider 9-12 mm from FB, its catch diode 8 mm from SW (an asynchronous buck:
    # that diode IS the hot loop); U5's bootstrap capacitor 10 mm out and its divider 8-10.
    # Every one of them is now inside 1.5 mm of the pin it serves:
    #   U1 turned 180 so SW and VIN face the free strip along the -Y edge; C3 between CB
    #   and SW on its east side, L1 next to that, D1 under SW, C23 under VIN, C1 beside it,
    #   R1 / R2 over FB with their FB pads facing the pin.
    #   U5: C20 over BOOT / SW (its SW pad sits ON the declared switch-node track), C19
    #   over VCC, R11 / R10 over FB. L2 moved 1.0 north to open that row.
    # The CAN clamps D2 / D3 moved from 19 mm to 4 mm off J1's pins, and the USB clamps
    # D6 / D7 from a stub south of J4 onto the pair's path east of it.
    # Notes further down that give older sites for these parts are history.
    "placements": {
        "J1": (0.60, -13.50, 90.0),
        # ⚠ J2 MOVED WHEN IT GREW 4-WAY -> 8-WAY (2026-09-22). At its old mid-board site the
        # 17.9 mm body overlapped J1's courtyard and put a PTH pad inside it. This site is
        # elec/sitesearch.py's top-ranked of 672 legal ones, which is the tool that exists
        # because this board "keeps being placed by eye and keeps being wrong" -- and it
        # puts bus B's trunk beside J3's 24 V inlet on the +X edge, where bus A's already is.
        # ⚠ J2 AND J5 SIT ON THE +X EDGE BECAUSE THAT EDGE FACES THE FLOOR. The tray
        # stands (electronics.stand(), +90 about Y), which maps flat +X to world -Z: the
        # board hangs with this edge downward at Z -59.0, with 22.85 mm of air under it
        # before the chassis floor at -81.85. Side entry here mates straight DOWN, through
        # an access hole, which is the whole point of the change -- see _ph4.
        # Nothing else may live on this edge: a cable leaving any other part on it has
        # nowhere to go but into the instrument.
        # ⚠ BOTH PLUGS MUST LAND IN THE ONE FREE BAND, AND THAT SETS THE SPACING. The
        # three mortise stations -X of the full-length lever one are SPLIT: at x -618.10,
        # -607.70 and -597.30 the slot runs y -151.2..-97.1 and again y ~21..67, with the
        # middle free. Only that middle is available to cut into (user, 2026-09-25, with a
        # diagram) -- the full-length mortise at x -586.90 runs y -151.2..46.4 unbroken and
        # a lever has to be installable anywhere along it.
        # The board reaches world y -60.8 at its +Y end, so the usable band is
        # y -97.1..-60.8 = 36.3 mm. At 30 mm centres the pair needs 42 and the -Y one lands
        # at y -109.2, straight over a body-adapter slot. 14 mm centres put both inside:
        # board y 8 and 22 -> world y -86.2 and -72.2, with 31.3 mm of span used of 36.3.
        # The chassis keeps ~4.7 mm between the two holes rather than the 8 I wanted, which
        # is the price of the band being 36 mm wide.
        # ⚠ ON THE +X EDGE, WHICH IS THE NARROW ONE AND THE ONE THAT FACES THE FLOOR, AND THAT IS THE POINT (user,
        # 2026-09-25: "the two JSTs don't take that much room so it seems sensible to put
        # them on the narrower board edge so we have a smaller keep out zone"). The
        # downward edge is sterilised -- no other connector may sit on it, because its
        # cable would point into the chassis through the service hole -- so the cost is
        # proportional to that edge's LENGTH. 46 mm instead of 66.7 to carry the same
        # 24 mm of connector. The board is authored with +X as that edge; see BOARD_W.
        #
        # y -22.92 puts the MOUTHS on the Edge.Cuts at y -29.00: the courtyard reaches
        # 6.08 past the origin on the mouth side, measured off the placed part rather
        # than assumed. (At 20.90 on the +X edge they overhung the board by 3.98 mm --
        # that placement was written against a 54 mm outline that the re-export corrected
        # to 46, and nothing recomputed it.)
        "J2": (24.92, -11.50, 90.0),
        "J6": (24.92, 4.50, 90.0),
        # 6-way: ways 1 and 6, the two 24 V posts, are at x 15.35 and 2.85 (the declared
        # 24 V copper lands on them)
        "J3": (9.10, 11.50, 180.0),
        # the bus-B current limit, in the empty strip north of J3: C25 at IN, R22 at ILIM
        # ⚠ THE SOUTH ROW WAS RE-LAID 2026-10-04 (quality A2 / A9), AND THE CRYSTAL IS WHY.
        # Y1 stood at (3.35, -4.25), 12.2 mm of trace from OSC_OUT, with its OSC_IN load
        # capacitor 15 mm away on the far side of the MCU; the oscillator pins are on the
        # SOUTH edge (5 and 6, x 11.0 / 11.4). It is now directly under them: Y1 at
        # (11.20, -14.05) unrotated, so pad 1 (OSC_IN) is its south-west corner and pad 3
        # (OSC_OUT) its north-east, each under 3 mm from its pin, with C4 west and C5 east
        # of it. The 3.9 mm between the MCU's courtyard and the 3V3 buck's row is exactly
        # the crystal's 3.58, which is why the row is at y -14.05 and not a rounder number.
        # What that displaced, and where the supply capacitors went while they were moving:
        #   C7  -> under pins 13 / 17 (VDDA, VIO_4)      C8  -> beside pins 31 / 32
        #   C12 -> between U3 and the MCU: U3's 3V3 pin had no capacitor within 9 mm
        #   C19 -> at U5's VCC pin (was 9.7 mm away)     C6, R7 -> west end of the row
        #   TP1 / TP3 -> the crystal's old site
        "U6": (-3.00, 19.50, 0.0),
        "C29": (8.00, 17.00, 0.0),       # 24 V bypass at the inlet J3
        "C25": (-6.00, 19.50, 90.0),
        "C30": (-1.90, 21.85, 0.0),      # pad 1 over U6 pin 6
        "R22": (0.00, 19.50, 90.0),
        "C27": (-14.00, 17.50, 0.0),     # on the 2 mm +5V bar's north side
        "C28": (25.60, -3.50, 0.0),      # in the 2.7 mm gap between J2 and J6
        # SWD pads -- nearest free 2.5 mm sites to U4; see the note in motor_ctrl()
        "TP1": (3.60, -3.00, 90.0),
        "TP2": (20.60, -23.60, 90.0),    # below TP4: "SWCLK" at full size needs 4.5 mm of clear board
        "TP3": (0.70, -3.00, 90.0),
        "TP4": (20.60, -20.10, 90.0),    # beside TP5, where its name fits at full size
        # ⚠ J2/J6 IN BY 1.10, AND TP5/C15 OUT OF THEIR WAY -- three shorts, three mask
        # bridges and four edge-clearance errors, all pre-existing and all hidden behind a
        # motor_ctrl-drc.rpt dated 2026-09-20 that predates three reworks of this board.
        # The XH mounting pads reached x 31.55 against a +X edge at 30.90 with a 0.30 rule:
        # 0.65 mm of copper off the side of the board. And TP5's pad (23.70..25.20) sat
        # INSIDE J2 pad 3's (22.35..25.85) -- not a near miss, an overlap -- with C15 pad 1
        # doing the same against J2 pad 2.
        # TP5 is a bare SWD pad and C15 is MCU bulk, so neither is pinned to a pin the way
        # an HF bypass is; both move to the nearest site that clears every neighbour by the
        # 0.30 rule.
        "TP5": (24.45, -20.10, 90.0),
        # ⚠ J4 IS OFF THE -Y EDGE NOW: that edge belongs to the bus-B pair alone (see J2).
        # It keeps its top-entry XH and its mating direction -- world +X once standing --
        # so the USB lead still leaves toward the bay; only its seat moved.
        # (4-way PH since 2026-10-04: posts at y -22.5 / -20.5 / -18.5 / -16.5, so D- and D+
        # stand level with their clamps D7 and D6)
        "J4": (-25.90, -19.50, 90.0),
        "U4": (12.60, -7.50, 90.0),
        "U2": (8.10, 2.80, 90.0),
        "U3": (14.60, 2.80, 90.0),
        "U1": (6.60, -19.50, 270.0),
        "L1": (11.80, -19.60, 0.0),
        "D1": (10.40, -22.90, 0.0),
        "C1": (5.60, -24.60, 180.0),
        # ⚠ C23 SITS AS CLOSE TO U1's VIN PIN AS A COURTYARD ALLOWS, and that is the
        # whole specification. Vertical so it clears U1 (right edge -13.905) and TP3
        # (left edge -12.145); its pads land 1.73 mm from the VIN pad, against C1's
        # 11.50 mm through two vias.
        "C23": (6.12, -22.40, 180.0),
        "C2": (15.30, -19.60, 270.0),
        "C3": (9.15, -19.50, 270.0),
        "R1": (6.40, -16.40, 270.0),
        "R2": (5.20, -16.40, 90.0),
        "C6": (6.80, -14.05, 90.0),
        "R7": (5.60, -14.05, 90.0),
        "TP6": (TP6_X, TP6_Y, 0.0),
        "C7": (15.70, -14.05, 90.0),
        "C8": (18.00, -3.95, 90.0),
        "C9": (6.10, -12.10, 90.0),
        "C10": (6.10, -10.10, 90.0),
        "C11": (6.10, -8.10, 90.0),
        "C12": (15.30, -1.90, 0.0),
        "C33": (10.00, 7.35, 0.0),          # 1.1 mm past the end of U2's pin 5 land
        "C13": (6.10, -4.10, 90.0),
        "C14": (6.10, -2.10, 90.0),
        # ⚠ ABOVE U4, BECAUSE THE CORRIDOR BESIDE IT IS 3.46 mm AND THE CRYSTAL IS 3.58.
        # Y1 sat at x 19.60 between U4's courtyard (right edge 17.25) and J2's body
        # (left edge 20.71) and overlapped J2 by 0.69 -- and there is no x that clears
        # both, which is why nudging it failed twice. North of U4 is no better: U2 and
        # U3 sit shoulder to shoulder there with 1.02 mm between them, and EVERY
        # corridor on that side of the board measures 3.37..3.46 mm. This site is the
        # NEAREST of 9974 that a free-space search found -- 2.81 mm off U4's package
        # edge, and nothing on this board is closer. Searched, not guessed: three
        # hand-picked spots in a row landed on C3, then U2/U3, then J1. The alternative was spreading
        # J2/J6 apart in y to open the gap, and that swallows C2 under J2: the +X edge
        # is full. So the crystal moves instead, to free board directly
        # WEST of U4 -- still a short hop to the oscillator pins. ⚠ IF OSC_IN/OSC_OUT
        # COME BACK UNCONNECTED, THIS IS WHY (it happened once before, see the J4 note).
        # 1.0 mm further off U4 than it could be: the 1.75 mm between the pin row and
        # the crystal's lands is the lane NRST leaves by (see slug_max)
        "Y1": (11.20, -15.05, 0.0),
        "C4": (8.30, -15.05, 90.0),
        "C5": (14.10, -15.05, 90.0),
        "C15": (28.60, -20.25, 90.0),
        "R3": (8.10, 7.70, 90.0),
        "R4": (14.60, 7.70, 90.0),
        "R5": (-3.60, 13.00, 90.0),      # R5 / D2 / D3 moved -3.20 to make room for J3's 6-way
        # one SOT-23 where the two SOD-523 stood: its two line pins face J1's CAN ways
        # (CAN_H at y -12.25, CAN_L at -9.75), its common pin away from them
        "D2": (-4.40, -11.00, 180.0),
        "D4": (19.60, 6.50, 90.0),
        "D5": (19.60, 9.50, 90.0),
        # ⚠ BESIDE J4, THE USB CONNECTOR THEY CLAMP. They sat at x 27.60, which is
        # 53 mm from it and INSIDE J2's courtyard -- J2 is side entry, so its body lies
        # on the board across x 20.71..31.00 and these were underneath it. The comment
        # they carried ("take R8/R9's old slots") recorded where they were put, not what
        # they are for: an ESD clamp 53 mm downstream of the connector protects the
        # board from nothing, because the transient is already past it. Both faults have
        # the same fix, so the courtyard error was the one that made the other visible.
        "D6": (-21.10, -15.20, 90.0),
        "D7": (-21.10, -18.40, 90.0),
        "C19": (-14.77, -14.70, 90.0),
        "C20": (-16.67, -14.70, 180.0),
        "R10": (-12.45, -14.70, 270.0),
        "R11": (-13.55, -14.70, 90.0),
        "R12": (-5.90, -4.50, 90.0),
        "R13": (-5.90, -0.50, 90.0),
        "F1": (-9.90, -21.50, 90.0),
        "R23": (-7.50, -18.00, 90.0),        # a link, in the 24 V feed's own lane above the fuse
        # ⚠ U5's INPUT CAPACITORS ARE AT ITS PINS NOW (pre-order review, 2026-10-06). VIN
        # and PGND are pins 2 and 1, side by side on the package's south row. C16 and C17
        # stood 6 and 12 mm east of the part and reached VIN through 16 and 22 mm of
        # 0.5-0.6 mm track; PGND left through one 0.25 mm stub to one via. TI's first
        # layout rule is these capacitors against these two pins (SNVSAN3F 10.1).
        # In the 4 mm strip south of the package: C18 straddles the two pins 0.6 mm below
        # them, C16 lies under C18 with the same hand, C17 beside C16. The copper is drawn
        # (see "tracks"): VIN is one short run through C18's and C16's own lands.
        "C16": (-16.67, -26.05, 180.0),
        "C17": (-11.80, -26.05, 0.0),
        # the two output capacitors that make the bank four: beside L2's output on the
        # sites the input pair left, their +5V_RAW lands facing each other
        "C31": (-9.90, -9.40, 270.0),
        "C32": (-9.90, -4.60, 90.0),
        "C18": (-16.67, -24.05, 180.0),
        # the SMC part is 9.8 x 6.7 of courtyard and does not fit the column the SMA one
        # stood in; it lies over the 24 V bar (which is on B.Cu), K toward -X
        "D8": (-2.00, 4.30, 0.0),
        "F2": (-9.90, 9.50, 90.0),
        "U5": (-15.40, -19.50, 90.0),
        "L2": (-15.40, -9.50, 90.0),
        "D9": (-15.40, -1.50, 90.0),
        "C21": (-15.40, 5.50, 90.0),
        "C22": (-15.40, 10.30, 90.0),
        "J5": (-22.90, -0.85, 90.0),    # 6-way PH: posts at y -5.85 (way 1) ... 4.15 (way 6)
        # â”€â”€ the LED strip's buck â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
        # âš  TWO ROWS, AND THE LAND SIZES ARE WHY. Measured off the routed board rather
        # than assumed from the body: L3 (Bourns SRN6028) lands 6.92 x 8.11 and U6's
        # SOIC-8-1EP lands 7.45 x 6.97. Spacing them on the 6x6 BODY put L3's pad 0.69 mm
        # inside U6's and swallowed C27 whole -- four shorting_items and four
        # solder_mask_bridges, on a board that was 0/0 before the buck arrived.
        # Those two parts are ~7-8 mm tall in Y, so they fill a single row by themselves:
        # row A carries them and the other large bodies, row B the passives.
        # âš  THE DIVIDERS STAY AT THEIR PINS. An earlier version put FB and EN 20 mm away
        # and EN_LED came back unconnected; both sit directly above U6 in row B now.
        # âš  HOT LOOP FIRST: C24/C25 sit against U6's VIN and SW runs straight into L3.
        # That loop is what radiates, and this board shares an instrument with a magnetic
        # pickup.
        "F3": (-27.00, 19.70, 0.0),
        "C24": (-21.93, 19.70, 0.0),
        # ⚠ J7 IS OFF THE DOWNWARD EDGE, AND IT WAS OVER IT (user, measured 2026-09-30).
        # board +X is world -Z -- electronics.stand() maps the flat +X edge to the chassis
        # floor -- and the rule written 20 lines above is that this edge "carries the two
        # bus-B JSTs and nothing else, because anything on it would have its cable pointing
        # down through the service hole". J7 was not merely near that edge: its courtyard
        # ran to x 130.96 against an outline at 130.95, so it OVERHUNG the board by 0.01 mm
        # and sat 0.26 mm inside its own clearance. The rule was stated and then not applied
        # to the part added after it, which is the ordinary way a design rule fails.
        # Moved 3.00 mm inboard to the NEAREST site that passes a courtyard sweep with a
        # 2.50 mm keep-off on +X (1.00 elsewhere); it now clears that edge by 2.74 mm, and
        # J2/J6 have it to themselves as intended.
        "J7": (21.21, 19.83, 0.0),
        # row B: the passives, above row A. U6 and L3 are ~7-8 mm tall in Y and fill
        # row A by themselves, so nothing else fits beside them.
        "C26": (11.70, 25.00, 0.0),      # at J7, on C31's old site
        # ⚠ 3.2 mm PITCH, NOT 3.0. At 3.0 the output bulk caps left 0.100 mm between
        # adjacent pads against a 0.127 rule -- 0.027 short, and DRC is right to say so.
        # bring-up sense dividers, in the two strips the board already had free:
        # +5V between U4's courtyard (x 17.25) and J2's (20.71), C4 above and C5 below;
        # +24V between the decoupling row (y -15.46) and L1 (y -17.66), beside C23's +24V.
        "R18": (19.00, -9.00, 90.0),
        "R19": (19.00, -6.50, 90.0),
        # the 24 V divider stands beside the 5 V one, tap toward the pin next to its own
        "R20": (20.12, -9.00, 90.0),
        "R21": (20.12, -6.50, 90.0),
    },
    "refs_on_fab": True,
    # THE GROUND PLANE is why this is four layers, same as the lever board: the
    # buck switches on a board carrying a 12 MHz USB pair and two CAN pairs.
    "zones": [("GND", "In1.Cu", 0.3), ("GND", "B.Cu", 0.3)],
    # ⚠ +24V IS A PASS-THROUGH ON THIS BOARD, NOT A LOCAL SUPPLY. v24 reaches J1 and J2 as
    # well as the inlet J3, so the drivers' current crosses this PCB on its way to the
    # motors -- BOM.md's "very nearly the whole <5 A". At the board default of 0.25 mm
    # that is 0.88 A of 1 oz outer copper by IPC-2221 at a 10 C rise, about 5.7x short,
    # and it went unnoticed because until now no board could state a per-net width at all.
    # The audit that found it also cleared the other two: optical's inlet is ~324 mA
    # against 0.88 A, and lever_sensor's 0.15 mm pass-through is 0.60 A on the sensor bus.
    #
    # 0.5 mm takes it to 1.45 A. That is the ceiling for a blanket width here for the same
    # reason as on the panel -- this net lands on 0402 parts with 0.6 mm pads and
    # freerouting does not neck into a land -- so it is an improvement, not the answer.
    # The J3 -> J1/J2 path still wants deliberate copper; see the trunk note on
    # output_panel for why that is a pinout decision rather than a routing one.
    # GND needs nothing: it has plane copper on In1.Cu and a pour on B.Cu.
    # +24V_LED is the lighting bus after F3: 1.70 A worst case, so it gets the same 0.5 mm
    # (1.45 A at a 10 C rise; the worst case is every LED at full white, software-capped).
    # +5V_BUSB: 0.52 A limited, 0.4 mm (1.2 A).
    "net_widths": {"+24V": 0.5, "+24V_LED": 0.5, "+5V_BUSB": 0.4},
    # THE BUS-A WEST FEED CROSSES THIS BOARD: J3 (inlet) -> J1 (bus A out). The router laid
    # it as 35.9 mm of In2.Cu + 20.7 mm of F.Cu at 0.5 mm, ~91 mOhm, which split the dual
    # feed ~64 / 36 and put up to 2.9 A (ten movers) on copper good for 1.45 A. So that one
    # path is DECLARED: a 2.0 mm B.Cu bar (1 oz outer, ~4 A at a 10 C rise), 45.5 mm,
    # ~11 mOhm, down the one B.Cu corridor that was empty on the routed board except for a
    # four-track band at y -7..-8 the router now has to hop. The rest of the net (fuses,
    # buck input, sense divider) stays the router's at 0.5 mm.
    "tracks": [
        # (J3's 24 V ways are its outside ones, 1 at x 15.35 and 6 at x 2.85; J1's is way 1,
        # at y -17.25)
        ("+24V", "B.Cu", 2.0, [(15.35, 11.5), (15.35, 4.5), (12.85, 2.0), (-1.0, 2.0),
                               (-2.0, 1.0), (-2.0, -16.25), (-1.0, -17.25), (0.6, -17.25)]),
        # J3's two 24 V ways tied, round the north of the four posts between them
        # (0.33 mm off their lands)
        ("+24V", "B.Cu", 1.2, [(2.85, 11.5), (2.85, 13.4), (15.35, 13.4), (15.35, 11.5)]),
        # THE PI'S 5 V SUPPLY, DECLARED (2026-10-01). U5 is a 3 A buck behind a 4 A fuse and
        # the router drew its whole power path -- 24 V in, the switch node, the inductor's
        # output, the fuse, the run to J5 -- at the board default, 0.25 mm (0.88 A at a
        # 10 C rise), and the feed to F1 at 0.2. `net_widths` is the wrong tool: these nets
        # also land on 0402s (the FB divider, the boot cap) and freerouting does not neck
        # into a land. So the CURRENT PATH is drawn here and the sense/boot branches stay
        # the router's. Lanes sit in the gaps between the part columns at x -15.4 / -9.9:
        #   24 V -> F1: 0.6 mm (1.6 A; the buck draws ~0.8 A at full load)
        #   (through R23, which stands in the lane: its upper land, then its lower one on)
        #   (it leaves J1's 24 V post westward and comes up past the ground post beside
        #   it, 1.0 mm off that post's land)
        ("+24V", "F.Cu", 0.6, [(0.6, -17.25), (-1.6, -17.25), (-1.6, -14.75), (-7.5, -14.75),
                               (-7.5, -16.54)]),
        ("+24V_F", "F.Cu", 0.6, [(-7.5, -19.46), (-7.5, -22.9), (-9.9, -22.9)]),
        #   F1 -> west along the board's south strip -> C17, C16 and C18 -> VIN. The lane
        #   stays 0.3 mm off the PG via and off C17's ground land; it ends IN C18's land.
        ("+24V_BUCK", "F.Cu", 0.8, [(-9.9, -20.1), (-11.5, -20.1), (-11.5, -23.55),
                                    (-12.3, -24.35), (-15.6, -24.35)]),
        ("+24V_BUCK", "F.Cu", 1.0, [(-13.275, -24.35), (-13.275, -26.05)]),      # C17
        ("+24V_BUCK", "F.Cu", 1.0, [(-15.195, -24.35), (-15.195, -26.05)]),      # C16
        #   C18's land -> pin 2, the pin's own width
        ("+24V_BUCK", "F.Cu", 0.6, [(-15.895, -24.05), (-16.03, -22.9), (-16.03, -21.97)]),
        #   PGND: pin 1 -> C18's land -> C16's land, on the part's own layer, and three
        #   vias to the plane beside them (not inside a land: A12 counts the barrel)
        ("GND", "F.Cu", 0.6, [(-17.31, -21.97), (-17.31, -22.9), (-17.445, -24.05)]),
        ("GND", "F.Cu", 0.8, [(-17.445, -24.05), (-18.145, -24.95), (-18.145, -26.05)]),
        ("GND", "F.Cu", 0.8, [(-17.445, -24.05), (-18.6, -24.05)]),
        ("GND", "F.Cu", 0.6, [(-18.6, -24.05), (-18.6, -22.9)]),
        ("GND", "F.Cu", 0.8, [(-18.145, -26.05), (-19.4, -26.05)]),
        #   ...and pin 1 to the belly land's own copper, so PGND and the pad meet on F.Cu
        ("GND", "F.Cu", 0.5, [(-17.31, -21.97), (-17.31, -20.5), (-17.6, -20.1)]),
        #   the two added output capacitors, off the 2 mm bar
        ("+5V_RAW", "F.Cu", 1.4, [(-12.525, -7.0), (-9.9, -7.0)]),
        #   the switch node: short and straight into the inductor's land
        ("SW5", "F.Cu", 0.6, [(-17.31, -17.03), (-17.31, -11.6), (-15.4, -11.6)]),
        #   inductor -> output caps -> F2: 2 mm (3.95 A)
        ("+5V_RAW", "F.Cu", 2.0, [(-15.4, -7.4), (-12.525, -7.4), (-12.525, 8.1)]),
        ("+5V_RAW", "F.Cu", 1.4, [(-12.525, 8.1), (-9.9, 8.1)]),     # 3 A wants 1.37
        ("+5V_RAW", "F.Cu", 1.0, [(-12.525, 4.025), (-15.4, 4.025)]),
        ("+5V_RAW", "F.Cu", 1.0, [(-12.525, 8.1), (-13.25, 8.825), (-15.4, 8.825)]),
        #   F2 -> J5 (the Pi) and the TVS D9: 2 mm, over the top of the cap column
        ("+5V", "F.Cu", 1.5, [(-9.9, 10.9), (-9.9, 13.8)]),
        ("+5V", "F.Cu", 2.0, [(-9.9, 13.8), (-19.2, 13.8), (-19.2, -3.85)]),
        #   J5's two 5 V ways are its outside ones: way 6 straight off the bar, way 1 by a
        #   diagonal from the bar's end, round the ground way between
        ("+5V", "F.Cu", 1.5, [(-19.2, 4.15), (-22.9, 4.15)]),       # J5 way 6
        ("+5V", "F.Cu", 1.5, [(-19.2, -3.85), (-21.2, -5.85), (-22.9, -5.85)]),   # J5 way 1
        ("+5V", "F.Cu", 1.5, [(-19.2, -3.65), (-15.4, -3.65)]),
        #   the TVS D8 (and the EN divider behind it) straight off the 2 mm bar: the router
        #   left that island open once the lanes above were in its way
        #   (the clamp is handed tens of amps for a millisecond: 1.2 mm and two vias)
        ("+24V", "F.Cu", 1.2, [(-2.0, -0.6), (-2.0, 1.0), (-2.75, 1.75), (-5.4, 1.75),
                               (-5.4, 3.2)]),
    ],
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
    # ⚠ AND A PLANE NEEDS STITCHING TO IT. Declaring In1 a plane is only half the
    # job: it stops the router carrying ground THROUGH the plane, and then nothing
    # connects the ground pads TO it. Declared alone it stranded six GND pads on this
    # board -- the pour reaches them, but a pour is what routing can orphan, which is
    # the whole reason the plane is there. Every GND pad gets its own via down.
    "stitch_nets": ("GND",),
    "single_sided": True,
    "qty_per_instrument": 1,
    "zone_clearance": 0.5,      # inherited KiCad default, unreviewed
}

# the two vias that drop the D8 link (see "tracks") onto the 2 mm B.Cu bar
BOARD_NOTES["vias"] = list(BOARD_NOTES.get("vias", [])) + [("+24V", -2.0, 1.0),
                                                           ("+24V", -2.0, -0.6)]

# ⚠ NOTHING LEAVES U4 INWARD (pre-order review, 2026-10-07). The belly land is 5.2 mm and
# WCH's outline gives the slug as 6.2 +0.3 / -1.2: a part at the top of that range reaches
# 0.65 mm past the land on every side, bare metal at ground. Six signal vias stood in that
# band -- three declared here for pins 7 / 8 / 9 and three the router added -- with solder
# mask alone between their annuli and the slug. `slug_max` fences the band (layout.py
# makes it a via keepout the router is handed; quality A21 measures the result).
#   So the three pins that faced the crystal with no outward lane were taken apart:
#   the two rail senses and PG_5V stand on pins 20 / 21 / 22 of the open east row, and Y1 stands 1 mm
#   further out, which leaves NRST a lane of its own -- declared, so that it is the same
#   lane every run: out of pin 7 and down to a via midway between the pin row and Y1's
#   lands (0.6 mm off the pins, 0.55 off the land).
BOARD_NOTES["slug_max"] = {"U4": (6.5, "WCH QFN68 outline: exposed pad 6.2 +0.3 / -1.2")}
BOARD_NOTES["vias"] += [("NRST", 12.55, -12.75)]
# ...and the three signals side by side on the north row -- SWDIO, D+, D- on pins 48 / 47 /
# 46 -- are declared for the same reason: with nowhere to drop inward, the router gave the
# strip beyond the pads to two of the three, a different two each run. Three vias in a
# row 2.3 mm north of the pins, 0.75 and 0.85 mm apart, in the gap between the two
# transceivers' lands. Pin 49's ground, which stood where the first of them goes, joins the
# belly land directly instead of taking a via of its own.
BOARD_NOTES["vias"] += [("SWDIO", 10.25, -2.30), ("USB_DP", 11.00, -2.30),
                        ("USB_DM", 11.85, -2.30),
                         ("PG_5V", 17.60, -8.30)]
BOARD_NOTES["tracks"] += [
    ("SWDIO", "F.Cu", 0.2, [(10.60, -3.56), (10.60, -2.90), (10.25, -2.55), (10.25, -2.30)]),
    ("USB_DP", "F.Cu", 0.2, [(11.00, -3.56), (11.00, -2.30)]),
    ("USB_DM", "F.Cu", 0.2, [(11.40, -3.56), (11.40, -2.95), (11.85, -2.50), (11.85, -2.30)]),
    # the three east-row pins, fanned so that none shuts another in (left to the router,
    # the 5 V sense dropped a via beside pin 22 and PG_5V had no way out): 24 V sense
    # south round R18, 5 V sense straight across to it, PG_5V north-east to a via
    ("SENSE_24V", "F.Cu", 0.2, [(16.54, -9.90), (17.20, -9.90), (18.10, -10.80),
                                (20.05, -10.80), (20.77, -10.08), (20.77, -9.14),
                                (20.12, -8.49)]),
    ("SENSE_5V", "F.Cu", 0.2, [(16.54, -9.50), (17.40, -9.50), (18.41, -8.49),
                               (19.00, -8.49)]),
    ("PG_5V", "F.Cu", 0.2, [(16.54, -9.10), (17.30, -9.10), (17.60, -8.80), (17.60, -8.30)]),
    ("GND", "F.Cu", 0.2, [(10.20, -3.56), (10.20, -5.00)]),
]
BOARD_NOTES["stitch_exceptions"] = list(BOARD_NOTES.get("stitch_exceptions", ())) + ["U4.49"]

# U5's PG pin is walled in on its own layer: the thermal pad north, EN west, and the
# declared input copper south and east. The router has no way out of that pocket it will
# find twice running, so the pin drops straight to an inner layer in the 1.3 mm between
# itself and the input bar.
BOARD_NOTES["vias"] += [("PG_5V", -12.52, -21.98)]
# ...and EN beside it, for the same reason and more: the input lane now passes 1 mm south
# of the pin row. The via stands just below the pin, 0.3 mm off the lane.
BOARD_NOTES["vias"] += [("EN5", -14.77, -23.40)]
BOARD_NOTES["tracks"] += [("EN5", "F.Cu", 0.25, [(-14.77, -21.97), (-14.77, -23.40)])]
# (no vias declared for those three GND ends: stitch_nets drops one at each GND pad by
# itself, and three declared beside them stood 0.05 mm hole to hole from its own)
# BOOT1 (pin 28) straight into the belly land, 0.93 mm away: no part, no via
BOARD_NOTES["tracks"] += [("GND", "F.Cu", 0.2, [(16.54, -6.70), (15.0, -6.70)])]

# U5'S HEAT GOES DOWN THROUGH FIVE VIAS, FOUR OF THEM BESIDE THE PAD. The stitcher gives the
# thermal pad one via; a second inside it would swallow the paste (quality A12 counts the
# barrel). So the pad is extended 0.7 mm past each open end on F.Cu and the vias stand
# there, two a side, clear of the SW and FB pins by 0.6 mm.
BOARD_NOTES["vias"] += [("GND", -17.60, -20.10), ("GND", -17.60, -18.90),
                        ("GND", -13.20, -20.10), ("GND", -13.20, -18.90)]
BOARD_NOTES["tracks"] += [
    ("GND", "F.Cu", 0.8, [(-17.60, -20.10), (-13.20, -20.10)]),
    ("GND", "F.Cu", 0.8, [(-17.60, -18.90), (-13.20, -18.90)]),
]
BOARD_NOTES["tracks"] += [("PG_5V", "F.Cu", 0.25, [(-13.50, -21.98), (-12.52, -21.98)])]
if REV != 1:
    # R2: PG_5V leaves by U4's west row (PE0, pin 66), so pin 22's east-row fan and via go
    BOARD_NOTES["vias"] = [_v for _v in BOARD_NOTES["vias"]
                           if not (_v[0] == "PG_5V" and tuple(_v[1:3]) == (17.60, -8.30))]
    BOARD_NOTES["tracks"] = [_t for _t in BOARD_NOTES["tracks"]
                             if not (_t[0] == "PG_5V" and tuple(_t[3][0]) == (16.54, -9.10))]
    # ...and pin 66 gets the same kind of fan: west then north-west to a via clear of the
    # row, down to In2 (left to the router, 7 of 10 seeds left PG_5V open at the pin,
    # 2026-11-07; this is the escape the seeds that closed it took)
    BOARD_NOTES["vias"] += [("PG_5V", 6.90, -8.52)]
    BOARD_NOTES["tracks"] += [
        ("PG_5V", "F.Cu", 0.2, [(8.53, -9.90), (8.14, -9.90), (6.90, -8.66), (6.90, -8.52)])]
    # U9's PED_H gets the escape every clean seed took, for the same reason: one nudge in
    # seven left it open at the pin (seed 47, C38). U8's USB pins: see the north-row fan-out.
    BOARD_NOTES["vias"] += [("PED_H", 20.43, 12.39)]
    BOARD_NOTES["tracks"] += [("PED_H", "F.Cu", 0.2, [(20.65, 11.67), (20.65, 12.17), (20.43, 12.39)])]
    # ...and U10's CANB_L, which the same seed-31 nudge (C15) left open at the pin once the
    # USB pair had its escape
    BOARD_NOTES["vias"] += [("CANB_L", 24.85, 9.77)]
    BOARD_NOTES["tracks"] += [("CANB_L", "F.Cu", 0.2, [(26.75, 10.33), (26.75, 10.15), (26.65, 10.05),
                                                      (26.65, 9.73), (26.09, 9.17), (25.45, 9.17),
                                                      (24.85, 9.77)])]

# THE NORTH STRIP'S THREE SUPPLY PATHS, DECLARED (quality A1 / A12, 2026-10-04). Left to the
# router: the lighting bus (1.63 A then) ran on 0.5 mm (0.59 wanted) and squeezed between two of
# J3's pins; that feed, drawn straight across at y 16.3, walled U6 and C27 off from the 5 V
# bar, so their 0.57 A came up through a via INSIDE C27's land and 0.2 mm of inner copper.
#   24 V to F3: out of J3's 24 V pin on way 6 northward, 0.7 mm, along y 16.1
#   F3 -> C24 -> J7: 0.6 mm round the north edge, entering J7 from above (not between pins)
#   5 V to C27 / U6: off the 2 mm bar, UNDER the 24 V lane on B.Cu between two vias that
#   sit beside the lands, then 0.5 mm along y 18.94 to C25 and into U6's IN (pin 1)
BOARD_NOTES["vias"] += [("+5V", -14.95, 15.2), ("+5V", -16.2, 17.5)]
BOARD_NOTES["tracks"] += [
    ("+24V", "F.Cu", 0.7, [(2.85, 11.5), (2.85, 15.0), (1.75, 16.1), (-24.8, 16.1),
                           (-28.4, 19.7)]),
    ("+24V", "F.Cu", 0.3, [(2.85, 14.7), (5.35, 14.7), (7.52, 16.87), (7.52, 17.0)]),  # C29
    ("+24V_LED", "F.Cu", 0.65, [(-25.6, 19.7), (-23.41, 19.7), (-22.03, 18.32),
                               (-19.36, 18.32), (-12.69, 25.0), (9.9, 25.0),
                               (13.53, 21.37), (17.46, 21.37), (17.46, 19.83)]),
    ("+24V_LED", "F.Cu", 0.5, [(9.9, 25.0), (11.22, 25.0)]),            # C26
    ("+5V", "F.Cu", 0.6, [(-14.95, 13.8), (-14.95, 15.2)]),
    ("+5V", "B.Cu", 0.6, [(-14.95, 15.2), (-16.2, 16.45), (-16.2, 17.5)]),
    ("+5V", "F.Cu", 0.6, [(-16.2, 17.5), (-14.95, 17.5)]),
    ("+5V", "F.Cu", 0.5, [(-14.95, 17.5), (-13.51, 18.94), (-6.0, 18.94)]),
    ("+5V", "F.Cu", 0.4, [(-6.0, 18.94), (-5.25, 18.94), (-5.25, 20.0), (-4.8, 20.45),
                          (-4.14, 20.45)]),
]

# short words for the pin legends: a legend is as wide as its longest net name
# THE LETTERING READS AT 90 (tools/silk_read.py). The board STANDS in the tray, its front
# toward +X and its own +x pointing DOWN, so text laid along the layout's x would run
# down the board. At 90 its tops are toward +Z, read from the side the front faces.
BOARD_NOTES["silk_read"] = 90
BOARD_NOTES["silk_labels"] = {"TP6": "B0", "PWR_SW_UP": "SW UP", "PWR_SW_DN": "SW DN", "+24V_LED": "24V",
                              "+5V_BUSB": "5V", "+24V": "24V", "+5V": "5V"}

BOARD_NOTES["quality"] = {
    "power_paths": [
        # the inlet from output_panel, two XH contacts. Bus A's west feed is the big one:
        # up to 2.9 A with ten movers slewing (the dual-feed split, see "tracks")
        {"net": "+24V", "from": "J3.1", "to": ["J1.1"], "amps": 2.9},
        {"net": "+24V", "from": "J3.1", "to": ["J3.6"], "amps": 2.7},
        # the Pi's buck: 15 W out at ~88 % is 0.71 A at 24 V; F1 is 1.5 A
        {"net": "+24V", "from": "J3.1", "to": ["R23.2"], "amps": 0.8},
        {"net": "+24V_F", "from": "R23.1", "to": ["F1.1"], "amps": 0.8},
        {"net": "+24V_BUCK", "from": "F1.2", "to": ["U5.2"], "amps": 0.8},
        # the lighting bus, every zone at full white (docs/lighting-bus.md); F3 is 3 A
        {"net": "+24V", "from": "J3.1", "to": ["F3.1"], "amps": 1.70},
        {"net": "+24V_LED", "from": "F3.2", "to": ["J7.1"], "amps": 1.70},
        # the 3V3 buck's input: 0.2 A of 3V3 is 30 mA at 24 V
        {"net": "+24V", "from": "J3.1", "to": ["U1.5"], "amps": 0.1},
        # U5's output, 3 A rated, through F2 (4 A) to the Pi on J5's two contacts
        {"net": "+5V_RAW", "from": "L2.2", "to": ["F2.1"], "amps": 3.0},
{"net": "+5V", "from": "F2.2", "to": ["J5.1", "J5.6"], "amps": 3.0},
        # bus B's limiter: 565 mA is the TPS2553's maximum limit at 49.9 k
        {"net": "+5V", "from": "F2.2", "to": ["U6.1"], "amps": 0.57},
        {"net": "+5V_BUSB", "from": "U6.6", "to": ["J2.1", "J6.1"], "amps": 0.57},
        # the MCU (~120 mA at 144 MHz with both CANs and USB) and two transceivers
        {"net": "+3V3", "from": "L1.2", "to": ["U4.1", "U2.3", "U3.3"], "amps": 0.25},
    ],
    # the power button's two throws pass straight through, J7 to J3: a few mA of pull-up
    # from the output panel. VCC5 is U5's internal regulator pin and its one capacitor.
    "not_power": ("PWR_SW_UP", "PWR_SW_DN", "VCC5"),
    "unmatched_ok": {
        "USB_DP": "full speed, 12 Mbit/s: a bit is 83 ns and the pair is under 40 mm, so "
                  "its whole length is 0.25 ns and no skew it could have is 1 % of a bit",
    },
    # A13 (cadkit/PCB_QUALITY.md): what the DESIGN leaves open, and how many nets each
    # repeated structure is on. The pass fails on any difference from the routed board.
    "return_slot_ok": {
        "SENSE_24V": {"mm": 6.5,
                      "why": "the tap of a 100k / 10k divider, read by the ADC at its longest "
                             "sample time: a DC level with no edge to return. The cut it "
                             "crosses is the row of vias beside the MCU's east pins"},
    },
    "unconnected": {
        "J[26].MP": "JST reinforcement tab: soldered, on no net",
        "J4.1": "USB VBUS way: the board is not bus powered, the way carries no conductor's net",
        "J5.[34]": "the 6-way's two middle ways: no conductor (harness.PI_5V_LINK)",
        "U1.4": "LMR16006 SHDN: left open is enabled (internal pull-up)",
        "U3.5": "SN65HVD230 Vref output: nothing here uses the reference",
        "U4": {
            "pins": "2 3 4 8 9 10 11 14 15 16 19 23 24 25 26 27 29 30 33 34 37 38 40 41 42 43 44 45 53 54 55 56 57 58 59 60 61 62 66",
            "why": "GPIO this board gives no function: left open, firmware leaves it an input with pull-down"
        }
    },
    "net_groups": [
        {
            "name": "two CAN buses: four bus pins, four nets",
            "pins": [
                "U[23].[67]"
            ],
            "nets": 4,
            "each": 1
        },
        {
            "name": "two transceivers: TX and RX of each reach the MCU",
            "nets_like": "CAN[12]_(TX|RX)",
            "count": 4,
            "pads": 2
        },
        {
            "name": "bus B leaves by two connectors, way for way",
            "pins": [
                "J[26].[1-4]"
            ],
            "nets": 4,
            "each": 2
        },
        {
            "name": "power link: GND and 24 V twice, the button's two throws once",
            "pins": [
                "J3.[1-6]"
            ],
            "nets": 4
        },
        {
            "name": "lights lead: four ways, four nets",
            "pins": [
                "J7.[1-4]"
            ],
            "nets": 4,
            "each": 1
        },
        {
            "name": "one USB pair",
            "nets_like": "USB_D[PM]",
            "count": 2
        }
    ],
    "pinouts": {
        "B4B-XH-A": "JST eXH.pdf p.5, Header / Top entry type: seen from the slotted wall "
                    "(the wall 2.35 mm from the posts), No. 1 circuit is the right-hand "
                    "post. KiCad JST_XH_B4B-XH-A has that wall at -Y and pad 1 at the -X "
                    "end: the same post. Way names from harness (XH_PINOUT, LIGHTS_LINK). "
                    "Read 2026-10-04",
        "B6B-XH-A": "the same JST drawing and the same KiCad family as the 4-way (eXH.pdf "
                    "p.5; pad 1 at the -X end, slotted wall -Y). Way names are "
                    "harness.PWR_LINK, the list output_panel J10 is built from",
        "B4B-PH-K-S": "JST ePH.pdf p.2, Through-hole type shrouded header / Top entry "
                      "type, 3 circuits or more: seen from the slotted wall (the wall "
                      "1.7 mm from the posts), No. 1 circuit is the right-hand post. KiCad "
                      "JST_PH_B4B-PH-K has that wall at -Y (courtyard -2.2 against +3.3) "
                      "and pad 1 at the -X end: the same post. J4's ways are 1 GND, 2 VBUS "
                      "(open), 3 D-, 4 D+. Read 2026-10-04",
        "B6B-PH-K-S": "the same JST drawing and the same KiCad family as the 4-way "
                      "(ePH.pdf p.2; pad 1 at the -X end, slotted wall -Y). Way names are "
                      "harness.PI_5V_LINK (GND 5V nc nc 5V GND), the list pi_cap J2 is "
                      "built from; it reads the same from either end",
        "S4B-PH-SM4-TB": "JST ePH.pdf p.4, SMT side entry: looking into the mouth with the "
                         "board below, No. 1 circuit is on the left. KiCad "
                         "JST_PH_S4B-PH-SM4-TB: mouth +Y, pad 1 at -X -- the same end. "
                         "Way names from harness.PH_PINOUT. Read 2026-10-04",
        "LMR16006XDDCR": "TI SNVSA24 section 6, Pin Functions (SOT-23-6): 1 CB, 2 GND, 3 FB, "
                         "4 SHDN, 5 VIN, 6 SW. Board: 1 CB, 2 GND, 3 FB, 4 open (float = "
                         "enabled, same table), 5 +24V, 6 SW. Re-read 2026-10-04",
        "TCAN3413DR": "TI SLLSFS8A p.3, Pin Configuration and Functions, D (SOIC-8) top "
                      "view: 1 TXD, 2 GND, 3 VCC, 4 RXD, 5 VIO, 6 CANL, 7 CANH, 8 STB. Board "
                      "(U2): 1 CAN1_TX, 2 GND, 3 +3V3, 4 CAN1_RX, 5 +3V3, 6 CANA_L, 7 CANA_H, "
                      "8 R3 to GND (STB low = normal mode). KiCad SOIC-8_3.9x4.9mm_P1.27mm "
                      "numbers counter-clockwise from the dot, as the drawing does. Read "
                      "2026-10-06",
        "NUP2105LT1G": "onsemi NUP2105L/D rev 5 p.1, SOT-23 pin drawing: 1 and 2 are the "
                       "two lines (CAN_H, CAN_L -- the two halves are identical, so which is "
                       "which is free), 3 is the common. Board (D2): 1 CANA_H, 2 CANA_L, "
                       "3 GND. KiCad SOT-23: 1 and 2 on the two-pin side, 3 alone, the "
                       "JEDEC TO-236 numbering the drawing uses. Read 2026-10-06",
        "SN65HVD230DR": (
            "TI SN65HVD230 datasheet SLOS346O (rev. Apr 2018) p.5 D-package top view + Pin "
            "Functions table: 1 D, 2 GND, 3 VCC, 4 R, 5 Vref, 6 CANL, 7 CANH, 8 RS; pads as "
            "KiCad's SOIC-8 -- U3 (motor_ctrl, brain), U2 (lever_sensor), U203 (brain_board, "
            "output_board): 1 TX, 3 +3V3, 4 RX, 5 open, 8 to GND via the slope resistor (read "
            "2026-11-18)"
        ),
        "CH32V307WCU6": "WCH CH32V303/305/307/317 datasheet V3.4 p.21, the CH32V307WCU6 "
                        "pin drawing, read pin by pin against the placed board 2026-10-04: "
                        "1 VBAT, 5 OSC_IN, 6 OSC_OUT, 7 NRST, 12 VSSA, "
                        "13 VDDA, 17 VIO_4, 18 VSS_1, 20 PA4, 21 PA5, 22 PA6 (those two "
                        "re-read off the drawing 2026-10-07), 31 VIO_1, 32 VDD_1, 35 PB12, "
                        "36 PB13, 39 PC6, 46 PA11/USB1DM, 47 PA12/USB1DP, 48 PA13/SWDIO, "
                        "49 VSS_2, 50 VDD_2, 51 VIO_2, 52 PA14/SWCLK, 63 BOOT0, 64 PB8, "
                        "65 PB9, 67 VIO_3, 68 VDD_3, pad 0 VSS (KiCad's pad 69). All 28 "
                        "connected pads agree",
        "LMR33630ADDAR": "TI SNVSAN3F Table 6-1, HSOIC (DDA) column: 1 PGND, 2 VIN, 3 EN, "
                         "4 PG, 5 FB, 6 VCC, 7 BOOT, 8 SW, thermal pad AGND. Board: 1 GND, "
                         "2 +24V_BUCK, 3 EN5, 4 PG_5V, 5 FB5, 6 VCC5, 7 BOOT5, 8 SW5, "
                         "9 GND. Re-read 2026-10-04",
        "TPS2553DBVR": "TI SLVS841F p.5, DBV package: 1 IN, 2 GND, 3 EN (active high on "
                       "the 2553), 4 FAULT, 5 ILIM, 6 OUT. Board: 1 +5V, 2 GND, 3 +5V, "
                       "4 BUSB_FAULT_N, 5 BUSB_ILIM, 6 +5V_BUSB. Read 2026-10-04",
        "TAXM8M4RFDCET2T": (
            "Yajingxin TAXM8M4RFDCET2T sheet (LCSC C403948, 1 page, no revision printed; page 1),"
            " 'Connection' drawing: crystal between 1 and 3, 2 and 4 marked GND; pads 1-4 "
            "counter-clockwise from bottom-left as KiCad Crystal_SMD_3225-4Pin. Board: 1 OSC_IN, "
            "3 OSC_OUT, 2 / 4 GND (read 2026-11-18)"
        ),
        "VLS6045EX-6R8M": (
            "TDK VLS6045EX catalogue 20230111 p.4/5, 'Shape & Dimensions' and 'Recommended Land "
            "Pattern': two terminals, unpolarised; KiCad L_TDK_VLS6045EX_VLS6045AF has 2 pads. "
            "Board: 1 the switch node, 2 the 5 V rail (read 2026-11-18)"
        ),
        "PNR3015-150M": (
            "APV PNR series sheet, revised 2026-06-06, p.2 'Dimensions & Recommended Land "
            "Pattern' (PNR3015: a 1.00, b 1.10, c 2.70): two terminals, unpolarised; "
            "Steel:L_APV_PNR3015 has 2 pads. Board: 1 SW, 2 the output rail (read 2026-11-18)"
        ),
    },
    "manual": {
        "M35": "read 2026-10-05. " + 'WCH publishes no errata sheet: its product page lists the datasheet and the reference manual (CH32FV2x_V3xRM) and nothing else, read 2026-10-05. ' + "The manual's USB "
               "chapter was read for M23; nothing in the datasheet's notes touches a pin "
               "this board uses",
        "M23": "read off the routed board and WCH's reference manual V2.2, chapter 23, "
               "2026-10-05. D6 / D7 are 4.8 mm from J4's pins, ahead of everything else. "
               "USB_DP 49.4 mm with 3 vias, USB_DM 52.6 mm with 1: unequal, and left so -- "
               "3.2 mm is about 20 ps on a full-speed link whose edges are 4 ns or slower. "
               "The D+ pull-up is INSIDE the MCU (R8_USB_CTRL, RB_UC_DEV_PU_EN; table "
               "23-2 '1.5K pull-up'), and WCH's own connection drawing (figure 23-1) "
               "takes PA11 / PA12 straight to the socket with no series parts, as here. "
               "48 MHz from the 8 MHz crystal through the PLL. VBUS is not connected, so "
               "nothing is fed backwards",
        "M1": "five cables, each a straight lead, each end built from one list. J1 -> the "
              "motor tees: harness.XH_PINOUT (24 V, GND, CAN_H, CAN_L). J2 / J6 -> the "
              "pedal and lever chains: harness.PH_PINOUT (5 V, GND, CAN_H, CAN_L). J3 <- "
              "output_panel J10: harness.PWR_LINK (24, GND, SW_UP, SW_DN, GND, 24). J7 -> "
              "pi_cap J4: harness.LIGHTS_LINK (24, GND, SW_UP, SW_DN). J5 -> pi_cap J2: "
              "harness.PI_5V_LINK, a 6-way PH (5, GND, nc, nc, GND, 5). J4 is the USB-A "
              "lead on a 4-way PH: 1 VBUS (open here), 2 GND, 3 D-, 4 D+. Every lead is "
              "in the instrument's one order (power, GND, data, data, then GND, power "
              "on a 6-way) and XH carries 24 V, PH 5 V: every housing is polarised, a "
              "6-way cannot enter a 4-way and PH cannot enter XH. The two 4-way XH (J1 "
              "bus A, J7 lights) and the three 4-way PH (J2 / J6 bus B, J4 USB) agree on "
              "power and ground way for way, and no data way has a power way beside it; "
              "what a swap does to ways 3 and 4 is tabled in INSTALL_NOTES",
        "M2": "D1 (DSS16): pad 1 is K in KiCad's D_SOD-123 and is on SW, anode on GND. "
              "D8 (SMCJ24A) pad 1 = K on +24V; D9 (SMBJ5.0A) pad 1 = K on +5V; both "
              "unidirectional, anode to GND. D2 and D4-D7 are bidirectional (there is no D3). No electrolytic or "
              "tantalum part. Reel rotation is ROTATION-CHECK.txt's job at order (M12)",
        "M3": "In1 is an unbroken GND plane (plane_layers) under every supply path above, "
              "with a GND pour on B.Cu; every ground pad has its own via to the plane. "
              "The 2.9 A bus-A feed returns J1.2 -> plane -> J3.2 / J3.5 directly under "
              "its own B.Cu bar. No slot, no split",
        "M4": "U1 (LMR16006, SNVSA24 9.2.2): CIN 4.7 uF / 50 V + 100 nF at the pin "
              "(asks 1-10 uF); COUT 10 uF / 16 V at 3.3 V plus the MCU's 10 uF and nine "
              "100 nF on the same rail (asks 4.7-100 uF, ESR under 0.7 ohm). U5 "
              "(LMR33630, SNVSAN3F table 9-2, 400 kHz / 5 V row): CIN 2 x 10 uF / 50 V "
              "1206 + 220 nF / 50 V 0603 at the pins (asks 10 uF + 220 nF; about 9 uF left "
              "at 24 V of bias); COUT 4 x 22 uF / 25 V 1206, which is the row itself (it "
              "was two until the pre-order review), + 10 uF behind F2: about 60 uF at 5 V "
              "of bias before the fuse, against equation 6's 37.5 uF for a 1.5 A step inside 250 mV. U6: 100 nF in, 1 uF at OUT, "
              "10 uF at the connectors. Every capacitor on a 24 V net is a 50 V part",
        "M5": "pin by pin this is A16 now (elec/voltage_check.py: every net's worst case "
              "against every pin's rating, 201 pins). What is left to judge is whether the "
              "declared worst cases are the worst. 24 V: 26.4 V steady is 24 V + 10 %, "
              "where the brick is +-3 % (24.72 V). D8 (SMCJ24A, 1.5 kW) breaks down at "
              "26.7-29.5 V and holds 38.9 V at its rated 38.6 A; the transient is taken at "
              "20 A of surge (voltage_check.py says where that figure comes from and that "
              "it is a bound, not a measurement), 34.4 V -- under U5's 36 V operating "
              "limit, which is reached at 26.7 A, and its 38 V absolute at 34.9 A. D1 is "
              "a 60 V part. If the brick sat at its over-voltage threshold (105 to "
              "135 %, up to 32.4 V) without tripping, D8 would conduct continuously, fail "
              "short and hiccup the supply: a dead rail, not an over-volted one. 5 V nets: "
              "D9 clamps at 9.2 V and opens F2 (a FAULT level: over U6's 7 V while F2 "
              "clears). MCU pins: SENSE_24V is 2.18 V at 24 V and 3.3 V only at 36 V; "
              "SENSE_5V 2.5 V. Bus A pins: U2 stands +-58 V, so the 24 V conductor beside "
              "them in the trunk is inside its rating, and D2 (24 V stand-off, breakdown "
              "26.2-32 V) does not conduct on it. Bus B: -4..16 V at U3, clamped by D4 / D5 "
              "near 7 V, in a cable that carries nothing above 5 V",
        "M6": "nothing here is fast: CAN at 1 Mbit/s and full-speed USB (A3 has the "
              "arithmetic). No clocked parallel bus",
        "M7": "U1: 0.765 V x (1 + 100k / 30.1k) = 3.31 V; 15 uH gives 0.27 A of ripple, 45 % of the "
              "IC's 0.6 A (the sheet suggests 30 to 40 %; the smaller value is for saturation, "
              "M14); bootstrap 100 nF; SHDN floating = enabled; catch diode 60 V / 1 A (asks 1.25 x "
              "VIN and the load current). U5: 1.0 V x (1 + 100k / 24.9k) = 5.02 V, TI's own 5 V "
              "divider; 6.8 uH against the table's 8; BOOT 100 nF, VCC 1 uF; EN from a 137k / 10k "
              "divider (on at 18.1 V); pad on GND. U6: RILIM 49.9k is inside 15k-232k; EN tied to "
              "IN. U3: RS through 10k to GND = slope control; Vref open. U2 (TCAN3413): VCC and "
              "VIO both on 3V3, each with 100 nF (C33 at VIO, 0.8 mm from the pin); STB through "
              "10k to GND = normal mode. U5's output is the table's 4 x 22 uF",
        "M8": "BOOT0: R7, 10k to GND. NRST: the MCU's own 40k pull-up + C6 100 nF. "
              "BOOT1 (PB2) is tied to GND at the pin: with BOOT0 high it chooses between "
              "the ROM loader (0) and RAM (1), and open it chose by leakage. U5 EN: divider. "
              "U6 EN: tied to IN; ILIM: R22. U3 RS: 10k to GND. U2 STB: 10k to GND against a "
              "20 uA pull-up, 0.2 V of a 0.99 V threshold. FAULT and PG are open-drain "
              "into MCU pins that firmware sets input-with-pull-up (noted at both nets)",
        "M9": "SWD on bare 1.5 mm pads TP1 SWDIO, TP2 SWCLK, TP3 NRST, TP4 GND, TP5 3V3, "
              "all labelled, on the front, and TP6 BOOT0 (1.0 mm, marked B0): bridged to TP5 through "
              "reset it starts WCH's ROM loader, a second way in. SWD is the one the first "
              "board depends on. 24 V and 5 V are probed on the through-hole "
              "pins of J3 and J5, and the board reports both itself (SENSE_24V, SENSE_5V, "
              "PG_5V, BUSB_FAULT_N) over USB",
        "M11": "finish.py's CAD check: 73 of 73 routed parts present in the CAD, every one where "
               "the CAD draws it. The lead's full build on main 45eeb5b8 (2026-10-06) with this "
               "board's geometry: 1010 components, 0 unintended overlaps, the rotating-part sweep "
               "clean -- the board, its parts at their drawn heights, its mated plugs and its "
               "cables against the plastic and the fasteners round it. Since that build the bus A "
               "jumper was removed (2026-10-06): copper only, no part of the CAD model moved, and "
               "the scoped overlap gate was re-run clean. No hole in this board: the M4 that holds "
               "it sits beside its edge. Parts the fab cannot place: none (M30 is the tier)",
        "M10": "bus A: D2, a NUP2105L across both lines 2.7 mm from J1's pins, ahead of "
               "the terminator and the transceiver, which itself stands +-58 V. Bus B: D4 / "
               "D5, bidirectional 5 V clamps 1.3 mm from J6 (J2 shares J6's node, 15 mm of "
               "track away). USB: D6 / D7, "
               "0.5 pF, on the pair 5 mm from J4. 24 V in: D8; this board does not fuse "
               "the trunk because it is in the middle of a ring fed from both ends -- the "
               "supply's own limit is the protection, and the three branches that end "
               "here are each fused (F1, F3) or limited (U6). Reverse polarity: every "
               "connector is a polarised JST on a made harness. Bus B's 5 V, the one "
               "rail a hand can reach (the leg's spring pins), is behind U6",
        "M13": "measured on the routed board, pad edge to pad edge. U1: C23 to VIN 0.8 mm "
               "on the part's own layer, its ground pad on its own via to the plane 3 mm "
               "from the GND pin; D1 cathode 1.1 mm from SW, its anode on its own via; L1 "
               "2.5 mm from SW; C3 between CB and SW, 1.0 mm from each; R1 / R2 0.5 mm "
               "from FB with only their FB pads at the pin. U5: C18 (220 nF) lies across the VIN and PGND pins, 0.6 mm "
               "from each, with C16 (10 uF) 2.2 mm from both behind it and C17 2.9 mm from "
               "VIN -- all on the part's own layer, on declared 0.6 to 1.0 mm copper, no via "
               "in the loop (it was 100 nF 0.9 mm from PGND and 2.2 from VIN until the "
               "pre-order review); the output's four 22 uF: C31 / C32 2.0 mm from L2's "
               "pad, C21 / C22 10 mm further along the rail; SW to L2 on declared 0.6 mm "
               "track, 7.3 mm for a 3.5 mm gap (it leaves the pin away from the feedback "
               "side); C20 1.0 mm from BOOT with its other pad on that track; C19 0.6 mm "
               "from VCC; R10 / R11 0.6 and 0.7 mm from FB. Neither feedback node runs "
               "under an inductor or beside a switch node: U5's leaves on the far side "
               "of the package from SW",
        "M14": "L1 (PNR3015-150M, 15 uH): ripple 3.3 x (1 - 3.3 / 24) / (15 uH x 700 kHz) = 0.27 A, "
               "peak 0.25 + 0.14 = 0.39 A, against 1.40 A guaranteed / 1.80 typical saturation and "
               "1.00 / 1.20 A rms (APV, 30 % drop). TI SNVSA24 9.2.2.2 on the inductor: 'Using a "
               "rating near 1.6 A will enable the LMR16006 to current limit without saturating the "
               "inductor. This is preferable to the LMR16006 going into thermal shutdown mode and "
               "the possibility of damaging the inductor if the output is shorted' -- advice, "
               "against a limit of 1.2 A typical / 1.7 max. So the guaranteed figure clears the "
               "typical limit and the typical one the maximum; in a held short the IC limits near "
               "1.2 A, at about the part's rms rating, and its thermal cut-out cycles it. L2 "
               "(VLS6045EX-6R8M): ripple 1.46 A, peak 3.73 A at 3 A, against 4.7 A saturation (TDK, "
               "30 % drop) and 3.6 A rms; the high-side limit is 4.5 A typical, 5.05 maximum",
        "M15": "both converters are internally compensated for ceramic outputs. U1: "
               "about 17 uF effective on 3V3 against the 4.7-100 uF the datasheet gives. "
               "U5: the table row's own 4 x 22 uF, about 60 uF at bias, plus 10 uF behind "
               "F2 and the Pi's bulk across 150 mm of cable. "
               "Headroom: 24 V in for 3.3 and 5 V out. No linear regulator",
        "M16": "J3 is plugged with the supply off, inside the instrument, and the supply "
               "now arrives through the output panel's switch, which ramps it at about "
               "1.5 V/ms: no ring. Were it plugged live into a live panel, the ceramic "
               "input bank rings through the lead: worked over leads of 0.3 to 2 uH and 30 to "
               "120 mohm, U5's VIN reaches 33.4 V at most and the rail 34.1 V with 18.9 A in "
               "D8 (the table at F1 in the generator), because F1 (0.24 ohm cold, JDT's "
               "table) stands in the bank's branch and takes 9 % of its pre-arc I2t doing "
               "it; R23 beside it is a 0 ohm link, a damper's land if the bench ever wants "
               "one. U1 is a 65 V part and its diode 60 V. INSTALL_NOTES still says to plug J3 with the supply off",
        "M18": "one supply feeds everything: the Pi is powered FROM this board, so its "
               "USB cannot be up while this board is down; every CAN node is on the same "
               "24 V. The two switch lines touch no pin here. A debug probe on the SWD "
               "pads is used with the board powered",
        "M20": "bus A ends here: R5, 120 ohm 1 %, wired straight across the pair, since this board "
               "is an end of bus A in every build; the other 120 is on the last motor tee. Bus B "
               "passes through (J2 in, J6 out) and is NOT terminated here: its two fixed 120 ohm "
               "sit at the far ends. Stubs to U2 / U3 are under 25 mm",
        "M21": "the only converter is the MCU's ADC reading two dividers. VSSA and VSS "
               "join at the part on the In1 plane; VDDA has its own 100 nF. SENSE_24V "
               "leaves pin 20 (PA4) on the open east row to a divider 3.8 mm away, beside the "
               "5 V one and across the MCU from both inductors. Source impedance is 9.1k and 5k: firmware uses the "
               "longest sample time",
        "M22": "no op-amp on the board",
        "M24": "Y1 TAXM8M4RFDCET2T: CL 12 pF, ESR 250 ohm max, C0 5 pF max. C4 = C5 = "
               "15 pF C0G: 15 / 2 + about 4 pF of pin and track = 11.5 pF. Gain: gm_crit "
               "= 4 x 250 x (2 pi 8 MHz)^2 x (17 pF)^2 = 0.73 mA/V against the MCU's "
               "17 mA/V (WCH V3.4 table 4-12): 23 times, where 5 is the test. The crystal "
               "is 0.8 mm from OSC_OUT and 2.5 mm from OSC_IN with its capacitors beside it; A9 "
               "measures the distance",
        "M25": "U5 is the only part that needs its pad. LMR33630A, 400 kHz (the slowest variant "
               "made), HSOIC with a pad, 5 V out from 24 V. Loss from TI's 24 V curve for the DDA "
               "package (SNVSAN3F figure 9-7): 0.8 W at 2 A (92.5 %), 1.5 W at the 3 A the part is "
               "rated for (91 %); the Pi, its display and bus B together are about 2.2 A. Thermal "
               "resistance is an ESTIMATE, 35 C/W: TI's figure 9-3 gives 27 at this board's 34 cm2 "
               "on 2 oz / 1 oz copper, and this board is 1 oz / 0.5 oz. At 45 C in the motor bay "
               "that is 73 C at 2 A and 97 C at 3 A, against 125: 28 C in hand at the rating. If "
               "the bay runs hotter than 45 C the margin shrinks degree for degree; U5's case "
               "temperature goes on the first-unit checklist. The pad is on GND with five vias to "
               "the In1 plane 0.2 mm below -- one inside it and two at each open end, joined to it "
               "by 0.8 mm copper (declared, see the vias note) -- about 22 C/W each over that "
               "depth, 4.4 C/W together, 7 C at full load, into an unbroken 62 x 55 mm plane. More "
               "vias INSIDE the pad would take the paste (A12): the four are beside it for that "
               "reason. The MCU's pad is its ground, about 0.1 W; nothing else on the board has one",
        "M26": "bus A: PB9 = CAN1_TX (remap) -> U2 pin 1 D, the driver INPUT; U2 pin 4 R, "
               "the receiver OUTPUT -> PB8 = CAN1_RX. (TXD and RXD in the TCAN3413's own sheet, SLLSFS8A p.3). Bus B: PB13 = "
               "CAN2_TX -> U3 D; U3 R -> PB12 = CAN2_RX. MCU functions from WCH's table "
               "3-1, U3's pins from SLOS346. No UART or SPI leaves the board",
        "M27": "BOOT0: R7, the pad TP6 and the MCU pin, nothing else. NRST: C6, TP3. "
               "SWDIO / SWCLK: their pads only. PB2 / BOOT1: tied to GND at the pin and used "
               "for nothing else",
        "M28": "TI: LMR16006XDDCR C87080, LMR33630ADDAR C841384 (the DDA / HSOIC column, "
               "not the VQFN one), TPS2553DBVR C55266 (the constant-current part, not "
               "the -1 latch-off), SN65HVD230DR C12084 (U3), TCAN3413DR C22433320 (U2: the "
               "3413, with VIO on pin 5, not the 3414 with SHDN there). onsemi NUP2105LT1G "
               "C14486. Brightking SMCJ24A C310039 (unidirectional, not the CA). FUXINSEMI "
               "DSS16 C7467023 (the 60 V row of DSS12-DSS120, SOD-123). JDT JFC1206-1150FS "
               "C136344 (1.5 A). "
               "WCH CH32V307WCU6 C5142795. "
               "Yajingxin TAXM8M4RFDCET2T C403948. JST B4B / B6B-XH-A, B4B / B6B-PH-K-S, S4B-PH-SM4-TB. "
               "Each pinout above is from that maker's sheet for that ordering code",
        "M31": "name and revision on the front; every connector's way names on the back beside its "
               "tails; the five SWD pads labelled on the front, and BOOT0's marked B0 (the word does not fit beside it). Pin-1 marks are the footprints', "
               "outside the bodies",
        "M34": "U5 EN is active high (on above 1.23 V); U6 EN active high, tied to IN; "
               "U1 SHDN is active low and floats high. FAULT and PG are open-drain, "
               "active low, into 3.3 V pins with internal pull-ups, never above 3.3 V. "
               "CAN: U2 pin 7 CANH -> J1 way 3 CAN_H, pin 6 CANL -> way 4; U3 the same to "
               "J2 / J6. U2's STB is active high (high = standby) and is held low. "
               "Transceiver logic (U2's VIO, U3's VCC) and the MCU are both 3.3 V. USB D+ on PA12, "
               "D- on PA11",
        "M36": "bus B's 5 V: U6, 0.52 A, constant current. 24 V to the lights: F3, 3 A. "
               "5 V to the Pi: F2, 4 A, with D9. 24 V to bus A on J1 is the trunk itself "
               "and is deliberately not fused here (M10): the supply's limit covers it",
        "M38": "0402 parts lie along the nearest edge; the nearest capacitor to an edge "
               "is over 2 mm in; the outline is routed, no V-score, and there is no "
               "screw through the board (the M4 sits beside its edge). J2 / J6 mate "
               "downward through the chassis access hole, the five XH upward into the "
               "bay; the SWD pads are on the same open face",
        "M39": "U3 pin 5 (Vref) is an output and is left open, as SLOS346 allows; U2 has "
               "no spare pin. "
               "U1 pin 4 (SHDN) floats = enabled, per its pin table. J4 way 1 (VBUS) is "
               "open on purpose. The MCU's 40 unused pins have no pads: firmware sets "
               "them input-with-pull-down at start-up. No spare was brought out -- the "
               "board talks over USB and both CAN buses already",
        "M40": "every resistor is an E96 value (137k, 49k9, 30k1, 24k9) or E12. The parts "
               "that must not be swapped say so where they are defined: L2 (saturation), "
               "U6 (constant-current, not the -1), Y1 (CL 12 pF), the 50 V capacitors on "
               "24 V, R22 (the current limit). Nothing needs a heatsink; U5's pad is GND",
    },
}


# ── R2 (MOTOR_CTRL_REV=2, the default): the backlog in docs/bronner-work-items.md ─────────
# Board frame -> world, standing: board +X is world DOWN (x 30.9 is the floor edge, z -80.85;
# z = -49.95 - x), board Y is world Y, the parts face world +X.
if REV != 1:
    _pl = BOARD_NOTES["placements"]
    # R2-0: J4 the vertical USB-C (see _usb_c), centred where R1's PH was; its two Rd beside
    # it, clear of J5, on CC1 / CC2's short way to the receptacle's A5 / B5
    _pl["J4"] = (-25.90, -19.50, 90.0)
    _pl["R24"] = (-21.00, -12.10, 90.0)     # 2.0 apart: courtyard to courtyard, and J4 below
    _pl["R25"] = (-21.00, -10.10, 90.0)     # / J5 above each clear by 0.6 or more
    # R2-2: bus B's two side-entry PH +14 along the floor edge, toward the board's +Y edge,
    # for finger room at the -X/-Y body adapter
    _pl["J2"] = (24.92, 2.50, 90.0)
    # J6 as far +Y as the +Y guide's +X cheek allows (its body ends 25.5, the cheek's sweep
    # band starts 25.9): the band under J3, where mctrl_retention's -Z ledge stands, has to be
    # clear of J2's and J6's floor ports, and of any part below J3, for 4 beads. So the
    # column beside J2 restacks -Y of it: C28 up off the floor edge (its port sat in that
    # band), bus B's ESD pair D4 / D5 one place down (D5 stood under J3).
    _pl["J6"] = (24.92, 19.50, 90.0)
    _pl["C28"] = (19.30, 0.50, 90.0)
    _pl["D4"] = (19.60, 3.50, 90.0)
    _pl["D5"] = (19.60, 6.50, 90.0)
    # R2-1: J7 up out of the floor. Its mated XHP-4 reaches 6.2 either side of the row's
    # centre along the row (world Z); with 0.5 over the floor's top (-71.5) the centre has to
    # be at z -64.8 or higher, so board x 14.85 or less. 13.90: J6's courtyard (moved +Y
    # above) starts at x 24.46, and J7's reaches 11.0 past its centre; lowest way z -67.6.
    # C29 (24 V bypass at the inlet J3) steps -X out of its courtyard.
    _pl["J7"] = (13.90, 19.83, 0.0)
    # M43: U7 (the link's USB-serial) in the one SOIC-16-sized hole on the board, -Y of J2 on
    # the floor edge, pins 1-8 facing U4's north row (PA9 / PA10 at pins 44 / 45). It hangs
    # into the floor band (board x past 21.55, the floor's top), so mctrl_floor_ports cuts its
    # port -- and it stands courtyard to courtyard with J2 so the two ports are ONE: a part
    # between them, or a gap, leaves a 1.5 mm tongue of floor standing in the slot (C34 and
    # R26 did, first placed). Everything else here stays above the floor, and off the
    # hand-laid SENSE_24V run at y -10.8: C34 on the west side by U7's pin 4 (V3, tied to
    # VCC), Q1 / Q2 west of it toward BOOT0 / NRST. R26 is the one other part in the band,
    # tucked under U7 so its port runs on from U7's and steps down toward the laminate's:
    # a rib is only left by a SHALLOW port between two deeper ones.
    _pl["U7"] = (25.70, -9.50, 0.0)
    _pl["C34"] = (21.20, -7.00, 90.0)
    _pl["Q1"] = (18.75, -16.80, 0.0)
    _pl["Q2"] = (18.75, -13.30, 0.0)
    _pl["R26"] = (25.00, -15.60, 0.0)
    # The north-row fan-out (see the vias above): USB_DP / USB_DM left pins 47 / 46 on R1. On R2
    # those pins are CAN1's (TX 47, RX 46: U2 straight above) and the link leaves 45 / 44, four
    # signals in 1.2 mm where three vias fit: CAN1_RX goes up on F.Cu into U2's pin 4 with no
    # via, CAN1_TX drops into a via staggered above SWDIO's, and the link's two vias stand off to
    # +X. Every gap here is >= 0.2 mm against 0.137 (vias 0.6 mm). Left to the router, CAN1_RX
    # was shut in by LINK_TX's via (route of 2026-11-04).
    BOARD_NOTES["vias"] = [v for v in BOARD_NOTES["vias"] if v[0] not in ("USB_DP", "USB_DM")] + [
        ("CAN1_TX", 10.80, -1.55), ("LINK_TX", 12.05, -2.00), ("LINK_RX", 12.85, -2.40)]
    BOARD_NOTES["tracks"] = [t for t in BOARD_NOTES["tracks"] if t[0] not in ("USB_DP", "USB_DM")] + [
        ("CAN1_RX", "F.Cu", 0.2, [(11.40, -3.56), (11.40, -1.10), (10.10, -0.50)]),
        ("CAN1_TX", "F.Cu", 0.2, [(11.00, -3.56), (11.00, -1.95), (10.80, -1.75), (10.80, -1.55)]),
        ("LINK_TX", "F.Cu", 0.2, [(11.80, -3.56), (11.80, -2.60), (12.05, -2.35), (12.05, -2.00)]),
        ("LINK_RX", "F.Cu", 0.2, [(12.20, -3.56), (12.20, -3.00), (12.60, -2.60), (12.85, -2.60),
                                  (12.85, -2.40)])]
    # ...and at the pair's other end, U8's pins 7 / 8, the escapes every clean seed took: one
    # nudge in seven left USB_DP open at the pin (seed 31, C15, 2026-11-07)
    BOARD_NOTES["vias"] += [("USB_DM", 20.14, -17.56), ("USB_DP", 20.77, -18.15)]
    BOARD_NOTES["tracks"] += [
        ("USB_DM", "F.Cu", 0.2, [(21.92, -17.05), (21.11, -17.05), (20.60, -17.56), (20.14, -17.56)]),
        ("USB_DP", "F.Cu", 0.2, [(21.92, -17.55), (21.37, -17.55), (20.77, -18.15)])]
    BOARD_NOTES["silk_rev"] = "r%d" % REV  # the printed rev IS the switch (cad_geom_check)
    _pl["C29"] = (5.90, 17.00, 0.0)
    # Lever flashing (docs/lever-usb-flash.md): U8 the link / flash-lane switch under U7
    # (the link stays a few mm, the lane goes up the +X side); U9 / U10 the arm switches in the gap between J2's and J6's bodies, at both arms'
    # pins and U3's CANB; U11 the lever arm's limiter beside U6, right of the lights' diagonal
    # over the 5 V feed (both EN pull-ups with it); the lever arm's clamps D10 / D11 above J7.
    # (Top-centre switches and a -X U8 left 11 nets unrouted, run 2026-11-04: every pair and
    # select line crossed the board.)
    _pl.update({
        # U8 in the gap under U7, between Q1 / Q2 and TP5: U7's link pins are above it and the
        # MCU's +X corner 8 mm off (at the board's -Y edge, below U7, its select was 18 mm of
        # crowded board from the MCU and failed four routes of 2026-11-04). Turned so J4's
        # pair (D) is on its -X side, the flash lane and the link on +X
        # R32 (S's pull-down) on end in the slot between TP4's and TP5's courtyards, under U8
        # (across the slot it overlapped both; in the column by Q2 it overlapped Q2)
        "U8": (22.60, -17.30, 180.0), "C35": (22.60, -15.30, 0.0), "R32": (22.52, -19.90, 90.0),
        # U11 turned half round: EN (3) under its pull-up R31, IN (1) toward the +5V feed at
        # y 18.94 and C40, OUT (6) beside its cap C39 (EN_LEV did not route the other way round)
        "U11": (-9.00, 21.50, 180.0), "R29": (-10.00, 24.00, 0.0),
        "C39": (-11.80, 21.20, 90.0), "C40": (-5.90, 22.00, 90.0),
        # R31 (U11's EN) flipped, R30 (U6's) beside it: the two +3V3 ends meet in the middle and
        # each EN end faces its own switch
        "R31": (-7.60, 24.00, 180.0), "R30": (-5.40, 24.00, 0.0),
        # U9 and U10 the same way round: 1D / 2D (CANB and the flash lane, both shared) along
        # the bottom of both, one straight run; D on top, LEV down from J6, PED up the channel
        # between the groups. (With U9 turned the other way the shared four had to cross
        # between the parts and CANB_L never made it, routes of 2026-11-04.) VCC caps on the
        # VCC side. This row is IN the band under J3 where mctrl_retention's -Z ledge stands:
        # the ledge stands off the laminate over it (LEDGE_OVER), which a part this low allows
        # and a plug or a port of one does not. J2's and J6's courtyards reach x 20.71, so
        # there is no other room by the arms (the build went red on it, 2026-11-04)
        "C37": (18.85, 11.00, 90.0), "U9": (20.90, 11.00, 90.0), "R27": (22.95, 11.00, 90.0),
        # a channel between the two groups (C37 to C38), two tracks wide: SEL_LEV and the
        # shared pairs reach U10's pins through it, and the pairs cross there (they leave U9
        # by its top and meet U10 at its bottom). Closed up, SEL_LEV stopped at R28; one track
        # wide, FLASH_DM could not cross (routes of 2026-11-04)
        "C38": (25.00, 11.00, 90.0), "U10": (27.00, 11.00, 90.0), "R28": (29.00, 11.00, 90.0),
        "D10": (17.10, 24.60, 90.0), "D11": (18.90, 24.60, 90.0),
        # C8 beside the two +3V3 pins it decouples (31 / 32), its GND toward pin 28's. Where
        # R1 has it, north of them, its +3V3 track ran back across the east row and walled in
        # pin 33 (SEL_LEV) under SEL_PED's via: open on all four routes of 2026-11-05 (one with
        # the tools of the 11-04 0/0 route, so that route was the router's luck)
        "C8": (17.80, -5.78, 270.0),
    })
    _tr = BOARD_NOTES["tracks"]
    _i = next(i for i, t in enumerate(_tr) if t[0] == "+24V_LED" and t[3][-1] == (17.46, 19.83))
    _tr[_i] = ("+24V_LED", "F.Cu", 0.65, [(-25.6, 19.7), (-23.41, 19.7), (-22.03, 18.32),
                                          (-19.36, 18.32), (-12.69, 25.0), (9.3, 25.0),
                                          (10.15, 24.15), (10.15, 19.83)])
    _i = next(i for i, t in enumerate(_tr) if t[0] == "+24V" and t[3][-1] == (7.52, 17.0))
    _tr[_i] = ("+24V", "F.Cu", 0.3, [(2.85, 14.7), (4.75, 14.7), (5.42, 15.37), (5.42, 17.0)])
    # R2-3 (a shoulder in the -Y edge for a chassis ledge) is NOT built: a ledge in a notch
    # also stops the board's lower half on the way in, and a step (the lower -Y edge cut back)
    # needs the strip C1 / TP2 / D1 stand in. The -Z stop stays mctrl_retention's post under
    # J3, as on R1 -- which is what fixes J6's and C28's spots above.
    _q = BOARD_NOTES["quality"]["unconnected"]
    del _q["J4.1"]          # VBUS is on VBUS_NC, all four of its pins together: not "unconnected"
    _q["J4.[AB]8"] = "USB-C SBU1 / SBU2: USB 2.0 uses neither"
    # M43: USART1 (44 PA9, 45 PA10) carries the link now; USBFS's pins (46 PA11, 47 PA12) are
    # CAN1's home pins, bus A's (see the header)
    _q["U4"]["pins"] = " ".join([p for p in _q["U4"]["pins"].split() if p not in ("44", "45")])
    # PG_5V moved from 22 PA6 to 66 PE0 (see the pin list): 22 is the open one now
    _q["U4"]["pins"] = " ".join(sorted([p for p in _q["U4"]["pins"].split() if p != "66"] + ["22"],
                                       key=int))
    BOARD_NOTES["quality"]["pinouts"]["CH32V307WCU6"] += (
        " R2: PG_5V on 66 PE0 instead of 22 PA6 (2026-11-07), off the same QFN68 column.")
    _q["U7"] = {"pins": "7 8 9 10 11 12 15",
                "why": "CH340C: no modem inputs, no R232; WCH V3C p.4, unused I/O may dangle "
                       "(own pull-ups, R232 own pull-down)"}
    BOARD_NOTES["quality"].setdefault("decoupling", {}).setdefault("exempt", {})["U7.16"] = (
        "CH340C VCC: tied to V3 (pin 4) at 3.3 V (WCH V3C p.3), and C34 sits at pin 4; pin 16 "
        "faces J2, whose port U7's must merge with (placement note). 20 mA at 12 Mbit/s, as "
        "output_panel's U17.16")
    BOARD_NOTES["quality"]["pinouts"].update({
        "CH340C": "WCH CH340DS1-EN V3C pp.3-4, SOP16: 1 GND 2 TXD 3 RXD 4 V3 5 UD+ 6 UD- 13 DTR# "
                  "14 RTS# 15 R232 16 VCC",
        "AO3401A": "AOS AO3401A Rev 3.1 p.1 SOT23: 1 G, 2 S, 3 D",
        "MMBT3904": "CJ MMBT3904 SOT-23: 1 B, 2 E, 3 C (LCSC C20526)",
    })
    # R1's words named the PH USB lead, the MCU's own USB and SWD as the only way in
    _m = BOARD_NOTES["quality"]["manual"]

    def _r2(item, old, new):
        assert old in _m[item], (item, old)
        _m[item] = _m[item].replace(old, new)
    _r2("M1", "J4 is the USB-A lead on a 4-way PH: 1 VBUS (open here), 2 GND, 3 D-, 4 D+.",
        "J4 is a vertical USB-C receptacle and the lead a stock USB-C to USB-A cable, numbered as "
        "the Type-C standard numbers it (pinouts).")
    _r2("M1", "and the three 4-way PH (J2 / J6 bus B, J4 USB)", "and the two 4-way PH (J2 / J6 bus B)")
    _r2("M8", "BOOT0: R7, 10k to GND. NRST: the MCU's own 40k pull-up + C6 100 nF.",
        "BOOT0: R7, 10k to GND; Q1 lifts it only while U7 holds DTR# low with RTS# high. NRST: "
        "the MCU's own 40k pull-up + C6 100 nF; Q2 pulls it only while U7 holds RTS# low with "
        "DTR# high. Both lines rest high (inactive) from U7's reset, so neither acts.")
    _m["M19"] = ("Q1 (AO3401A) is the only MOSFET. On: DTR# low (0 V) with its source on RTS# at 3.3 V, "
                 "VGS -3.3 V against VGS(th) -0.5 to -1.3 V (AOS AO3401A sheet), into R7's 0.33 mA, so fully "
                 "on at any rated RDS(on). Off in reset: U7's DTR# and RTS# rest high, VGS 0. Q2 is an "
                 "NPN, 0.26 mA of base through R26 for C6 and the 40k pull-up")
    _r2("M23", "read off the routed board and WCH's reference manual V2.2, chapter 23, 2026-10-05. "
        "D6 / D7 are 4.8 mm from J4's pins, ahead of everything else. USB_DP 49.4 mm with 3 vias, "
        "USB_DM 52.6 mm with 1: unequal, and left so -- 3.2 mm is about 20 ps on a full-speed link "
        "whose edges are 4 ns or slower. The D+ pull-up is INSIDE the MCU (R8_USB_CTRL, "
        "RB_UC_DEV_PU_EN; table 23-2 '1.5K pull-up'), and WCH's own connection drawing (figure "
        "23-1) takes PA11 / PA12 straight to the socket with no series parts, as here. 48 MHz from "
        "the 8 MHz crystal through the PLL.",
        "R2, read off the routed board 2026-11-03: the USB device is U7 (CH340C), as output_panel's "
        "U17 and optical's U32; the MCU's USBFS (PA11 / PA12) is idle. D6 / D7 are 7.0 / 5.6 mm "
        "from J4's pins, ahead of U7. USB_DP 61.7 mm with 2 vias, USB_DM 61.6 mm with 1: 0.1 mm "
        "apart. U7 to U4 is USART1, 14.4 and 17.4 mm.")
    _r2("M10", "D4 / D5, bidirectional 5 V clamps 1.3 mm from J6 (J2 shares J6's node, 15 mm of "
        "track away)", "D4 / D5, bidirectional 5 V clamps 3.5 mm from J2's pins (R2: J6 moved +Y to "
        "the corner and shares J2's node, 18 mm away)")
    _r2("M10", "on the pair 5 mm from J4", "on the pair 5.6 / 7.0 mm from J4")
    _r2("M27", "BOOT0: R7, the pad TP6 and the MCU pin, nothing else. NRST: C6, TP3.",
        "BOOT0: R7, the pad TP6, Q1's drain (off at rest) and the MCU pin. NRST: C6, TP3, Q2's "
        "collector (off at rest). PA9 / PA10 carry U7 and nothing else.")
    _r2("M28", "WCH CH32V307WCU6 C5142795.", "WCH CH32V307WCU6 C5142795, CH340C C84681 (SOP16). AOS "
        "AO3401A C15127, CJ MMBT3904 C20526 (SOT-23, 1 B 2 E 3 C). hanxia HX-TYPE-C 16P 180 LC-B "
        "H10.0 C49261584.")
    _r2("M39", "J4 way 1 (VBUS) is open on purpose.", "J4's VBUS pins are joined to each other "
        "and nothing else, on purpose; SBU open. U7's modem inputs and R232 open (quality."
        "unconnected says why). U4 pins 64 / 65 (CAN1's remap) idle on R2: CAN1 is on its home "
        "pins 46 / 47.")
    _r2("M39", "the board talks over USB and both CAN buses already",
        "the board talks over U7 and both CAN buses already")
    _m["M43"] = ("R2. J4 -> U7 CH340C -> U4 USART1, PA9 TX / PA10 RX: the link and the way in are "
                 "one path. WCH's ROM loader answers on USART1 with BOOT0 high through reset and PB2 "
                 "low (as output_panel M43). The host drives the crossed pair: DTR# high / RTS# low "
                 "resets (Q2), DTR# low / RTS# high raises BOOT0 (Q1) while NRST climbs on C6; equal "
                 "levels do nothing, so opening or closing the port never resets the board. First "
                 "flash, update and recovery alike, no firmware of ours and no hand on the board. "
                 "NOT YET PROVEN ON A BOARD. Firmware: the R2 link is a UART, not USB CDC "
                 "(work items). TP1-TP6 stay for dead hardware")
    # R2 moved the parts round U4's east pins and SENSE_24V no longer crosses that via row
    del BOARD_NOTES["quality"]["return_slot_ok"]["SENSE_24V"]
    BOARD_NOTES["quality"].setdefault("connector_labels", {})["J6"] = {"back_only":
        "R2: J6 moved +15 to the board's +Y corner with J7 and C26 against it; the labeller "
        "finds no free front site for its block (run 2026-11-03, r5); J2 beside it carries the "
        "same four ways' words on the front, and J6's are on the back, behind it"}
    BOARD_NOTES["quality"]["pinouts"]["HX-TYPE-C 16P 180 LC-B H10.0"] = (
        "hanxia drawing HX-TYPE-C 16P 180 LC-B H10.0 TYPE C VERTICAL, 'RECOMMENDED P.C.B. "
        "LAYOUT' (read 2026-11-03): row A A1 A4 A5 A6 A7 A8 A9 A12 and row B B12 B9 B8 B7 B6 "
        "B5 B4 B1 at 1.00 pitch, the rows 1.65 apart, A1 opposite B12; the footprint "
        "(Steel.pretty) draws the same rows, A at -Y, A1 at -X. Names are the USB Type-C "
        "receptacle's own (GND A1/A12/B1/B12, VBUS A4/A9/B4/B9, CC1 A5, CC2 B5, D+ A6/B6, "
        "D- A7/B7, SBU A8/B8), and a vertical receptacle is reversible, so the two rows "
        "carrying the same pair is the whole of the pinout to get right")


# ── R2, lever flashing (docs/lever-usb-flash.md): U8 / U9 / U10 / U11, the notes they need ─────
if REV != 1:
    _q = BOARD_NOTES["quality"]
    _pp = _q["power_paths"]
    _i = next(i for i, x in enumerate(_pp) if x["net"] == "+5V" and x["to"] == ["U6.1"])
    # U6 the pedals' 5 V, U11 the levers': each limited at 0.52 A, so 1.04 A off +5V at most
    # (both arms shorted); the boards draw 80 mA each at peak, eleven of them, 0.88 A. The
    # shared stretch off F2 is +5V's own width; each switch's branch carries its own 0.52 A
    _pp[_i] = {"net": "+5V", "from": "F2.2", "to": ["U6.1"], "amps": 0.52}
    _pp.insert(_i + 1, {"net": "+5V", "from": "F2.2", "to": ["U11.1"], "amps": 0.52})
    _i = next(i for i, x in enumerate(_pp) if x["net"] == "+5V_BUSB")
    _pp[_i] = {"net": "+5V_BUSB", "from": "U6.6", "to": ["J2.1"], "amps": 0.52}
    _pp.append({"net": "+5V_BUSB_LEV", "from": "U11.6", "to": ["J6.1"], "amps": 0.52})
    BOARD_NOTES["net_widths"]["+5V_BUSB_LEV"] = 0.4
    _fs = ("full speed, 12 Mbit/s: a bit is 83 ns, and a few mm of skew is picoseconds -- the "
           "arm's own metre of unmatched PH lead is the pair that matters (tools/fs_eye.py)")
    _q["unmatched_ok"].update({"LINK_DP": _fs, "FLASH_DP": _fs})
    _q["unconnected"]["U4"]["pins"] = " ".join(
        p for p in _q["unconnected"]["U4"]["pins"].split() if p not in ("33", "34", "56", "57", "19")
    ) + " 64 65"                                # R2: CAN1 left the remap for PA11 / PA12
    _q["manual"]["M26"] = _q["manual"]["M26"].replace(
        "bus A: PB9 = CAN1_TX (remap) -> U2 pin 1 D, the driver INPUT; U2 pin 4 R, "
        "the receiver OUTPUT -> PB8 = CAN1_RX.",
        "bus A (R2: CAN1 on its home pins, no remap): PA12 = CAN1_TX -> U2 pin 1 D, the "
        "driver INPUT; U2 pin 4 R, the receiver OUTPUT -> PA11 = CAN1_RX. The home pins' "
        "directions read 2026-11-04 off WCH's CH32V303/305/307/317 datasheet V3.4 p.35, "
        "table 3-1, QFN68 column, by each name's position, not the extracted text order: "
        "pin 46 PA11's default-function cell (USART1_CTS, CAN1_RX, OTG_FS_DM) and pin 47 "
        "PA12's (USART1_RTS, CAN1_TX, OTG_FS_DP) each sit centred on their own row.")
    assert "PA12 = CAN1_TX" in _q["manual"]["M26"]
    # TP4 (GND) is marked G: U8 and R32 took the board its full name used, between TP4 and TP5
    # (the labeller found no site for "GND" or "TP4" within 5 mm, run of 2026-11-04)
    BOARD_NOTES["silk_labels"]["TP4"] = "G"
    _q["manual"]["M9"] = _q["manual"]["M9"].replace(
        "all labelled, on the front, and TP6 BOOT0 (1.0 mm, marked B0)",
        "all labelled, on the front (R2: TP4 marked G, its full name has no room beside U8), "
        "and TP6 BOOT0 (1.0 mm, marked B0)")
    assert "TP4 marked G" in _q["manual"]["M9"]
    # M32 off the documents (2026-11-04): pitch measured pad to pad on the routed board,
    # current per contact from power_paths against JST's ratings, pin 1 from the audit page
    _q["manual"]["M32"] = (
        "pitch measured pad to pad on the routed board: J1 / J3 / J7 (B4B / B6B-XH-A) 2.50, "
        "J2 / J6 (S4B-PH-SM4-TB) and J5 (B6B-PH-K-S) 2.00 -- the harness's series, 24 V on XH "
        "and 5 V on PH (harness.py; 22 AWG on XH, 26 AWG on PH). Per contact, from power_paths "
        "against JST's 3 A (XH) and 2 A (PH): J1 2.9 A on its one 24 V way (97 %; bus A's west "
        "feed after the dual-feed split -- the staggered slew peak is the bring-up measurement "
        "BOM.md names), J3 5.5 A in on ways 1 and 6 (2.9 + 0.8 + 1.7 + 0.1, about 2.75 A each, "
        "92 %), J7 1.70 A (57 %), J5 3 A on ways 1 and 6 (1.5 A each, 75 %), J2 / J6 0.52 A "
        "each, their own limiter's (26 %). J4 is USB-C numbered as the standard numbers it: "
        "D+ A6 / B6, D- A7 / B7, CC1 / CC2 each 5k1 to GND (R24 / R25, a sink), VBUS open. "
        "Pin 1: docs/connector-and-polarity-audit.md (2026-10-06): top-entry XH / PH No. 1 by "
        "the posts' wall (eXH p.5, ePH p.2), side-entry PH from ePH p.4, each seen in the "
        "fab's previewer; every way order is harness.py's, asserted at both ends. Every "
        "connector with a single-ended line has a GND: J3 / J7 (the button's throws) on way 2, "
        "J5 on 2 and 5, the bus connectors on 2. Not done: the 1:1 print offered to real "
        "housings, a bench step before the order")
    _g = next(g for g in _q["net_groups"] if g["name"] == "bus B leaves by two connectors, way for way")
    _g.update({"name": "bus B's two arms: each connector its own 5 V and pair, ground shared",
               "nets": 7})
    del _g["each"]
    _q["net_groups"].append({"name": "three USB pairs: J4, the link, the flash lane",
                             "nets_like": "(USB|LINK|FLASH)_D[PM]", "count": 6})
    _q["pinouts"]["TS3USB221ARSER"] = (
        "TI SCDS277C table 4-1, RSE: 1 1D+, 2 1D-, 3 2D+, 4 2D-, 5 GND, 6 OE, 7 D-, 8 D+, 9 S, "
        "10 VCC; table 7-1: S low D = 1D, S high D = 2D, OE low on. KiCad "
        "Texas_UQFN-10_1.5x2mm_P0.5mm (RSE0010A) numbers the same. U8: D = USB (J4), 1D = LINK "
        "(U7), 2D = FLASH; U9 / U10: D = PED / LEV (J2 / J6), 1D = CANB (U3), 2D = FLASH. "
        "Read 2026-11-03 (lever board) and 2026-11-04")
    _src = ("TI TS3USB221A SCDS277C (2024) s5.1: switch I/O and control inputs -0.5..7 V, VCC "
            "-0.5..4.6 V; s5.2: 12 kV HBM on the I/O")
    _why = ("bus B's transient figure (7.8 V) is its ESD5B5.0 clamps' breakdown during an ESD "
            "discharge, nanoseconds long, the event s5.2 rates this I/O for (12 kV HBM); 7 V is a "
            "DC figure. Bus B's nodes are 3.3 V transceivers: nothing holds a wire above 5 V")
    _pv = _q.setdefault("pin_volts", {})
    for _u in ("U9", "U10"):
        for _n in (1, 2, 7, 8):
            _pv["%s.%d" % (_u, _n)] = {"max": 7.0, "peak": "none", "src": _src, "why": _why}
    _q.setdefault("connector_labels", {})["J2"] = {"back_only":
        "R2: the lever-flash parts took the strip in front of J2 / J6 (run 2026-11-04); the "
        "labeller finds no free front site for either block, and both are printed on the back, "
        "behind the connector"}
    BOARD_NOTES["placements"]["C41"] = (14.50, 24.60, 0.0)


if __name__ == "__main__":
    motor_ctrl(tag="ctrl")
    ERC()
    generate_netlist(file_=os.path.join(OUT_DIR, "motor_ctrl.net"))
    netcheck.grounds_meet(os.path.join(OUT_DIR, "motor_ctrl.net"))
    netcheck.no_orphan_pins(os.path.join(OUT_DIR, "motor_ctrl.net"))
    import volts_decl                   # A16: generated, see volts_decl.py
    volts_decl.into(BOARD_NOTES, "motor_ctrl" if REV != 1 else "motor_ctrl_r1")   # R1: as ordered
    if REV == 1:
        import r1_silk                    # ordered R1: silk as sent
        r1_silk.as_ordered(BOARD_NOTES)
    import part_alternates
    part_alternates.stamp(BOARD_NOTES)    # cadkit M42: alternates + waivers, one table
    with open(os.path.join(OUT_DIR, "motor_ctrl.board.json"), "w") as f:
        json.dump(BOARD_NOTES, f, indent=2)
    print("board %.1f x %.1f mm, %d placements"
          % (BOARD_W, BOARD_L, len(BOARD_NOTES["placements"])))
