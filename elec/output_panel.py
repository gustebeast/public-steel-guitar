"""Output + panel board — the front panel, both audio conversions, and a hub. x1.

    python3.12 elec/output_panel.py       # -> elec/out/output_panel.{net,board.json}

EVERYTHING THE PLAYER TOUCHES IS ON THIS BOARD: the 1/4 in jack, the panel USB-C,
the 24 V inlet, and the magnetic pickup's screw terminals. Everything the audio
path needs is here too, which is the point of the 2026-09-15 respin -- NO ANALOG
SIGNAL CROSSES THE INSTRUMENT ANY MORE. The pickup lands here, is converted here,
comes back from the Pi here, and leaves here.

⚠ THE MAGNETIC PICKUP LANDS HERE, NOT ON THE OPTICAL BOARD (user). That is what
deletes the link between the two boards entirely: with the ADC and the DAC both
on this board nothing has to cross, the 8-way PH that used to carry audio + I2S +
5 V + relay is GONE, and the optical board's -Y edge goes back to its own USB and
its own power. It also puts DIRECT MODE wholly on one PCB -- pickup, buffer,
relay, jack -- so the instrument plays with no Pi, no firmware and no cable in
the path.

⚠ AND IT COSTS A SWITCHER ON THE AUDIO BOARD, which is worth saying plainly
because the rest of this design works to avoid exactly that. With the link gone
there is no 5 V arriving from anywhere, so U5 makes it from the 24 V that was
already coming in at J6. The defence is distance and partition: the inlet, the
buck and the trunk connector share the -Y corner on their own copper, the analog
chain sits along the +Y edge as far away as the board allows, and the 5 V rail
crosses between them through a bead (FB1) rather than a wire. The SIGNAL ground is
one plane, not two -- see the one-ground note in output_panel().

USB, AND THERE ARE THREE SEPARATE PATHS -- worth reading before touching any of
them, because they look alike and are not:
  1. J1 -> J2 is a PASS-THROUGH and nothing else. The player's computer reaches
     the Pi's USB-C gadget port through it; this board is wire. VBUS is dead at
     BOTH ends -- on the Pi 4B the USB-C VBUS pin and the GPIO 5 V pins are the
     same node with no polyfuse between, so a host's VBUS would land straight on
     the motor controller's 5 V output.
  2. J3 is the HUB's upstream, to a Pi USB-A host port.
  3. J4 is a hub DOWNSTREAM, to the optical board ~100 mm away. That is the whole
     point of carrying a hub: the optical board's 480 Mbps link stops being an
     800 mm cable back to the keyhead and becomes a short one to here.

⚠ U1 IS HIGH SPEED VIA ITS INTERNAL PHY, AND THAT IS WHY IT IS A CH32V307.
Datasheet (CH32V303/305/307/317, V3.9): "built-in USB2.0 high-speed PHY
transceivers (480Mbps)", USBHS_DM = PB6 = QFN-68 pin 61, USBHS_DP = PB7 = pin 62.
No external ULPI PHY, unlike the optical board. A FULL-SPEED part would sit
behind the hub's Transaction Translator and pay ~1 ms for it; a high-speed one is
REPEATED instead, so the hub adds no store-and-forward delay to either device.
Same MCU as the motor controller, so no new SKU. (The datasheet notes DVP_D5 and
FSMC_NADV default-map to PB6/PB7 and auto-remap away once USBHSEN is set. This
board enables neither peripheral, so the conflict cannot arise.)

WHY AN MCU AT ALL, INSTEAD OF A $2 USB CODEC: the converter sets the noise floor,
not the word length. The PCM1808 is 24-bit AND 99 dB, where 16 bit's THEORETICAL
ceiling is 98.1 -- about 10 dB of real floor over a CM108-class codec, on the one
signal a listener actually hears.

THE Pi SUMS STEREO TO MONO IN SOFTWARE for the jack (user): it already decides
what to send here, so summing there stays flexible -- a mono fold-down for the
jack while the computer gets full stereo over the gadget -- where a resistor pair
into the buffer would have frozen one fixed relationship in hardware.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# OUTPUT_PANEL_OUT points a trial layout/route at a COPY (profile on a copy, never mid-run
# over elec/out -- see REV below)
OUT_DIR = (os.environ.get("OUTPUT_PANEL_OUT")
           or os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"))
os.makedirs(OUT_DIR, exist_ok=True)
os.chdir(OUT_DIR)

import json  # noqa: E402

from skidl import ERC, Net, Part, Pin, generate_netlist, subcircuit  # noqa: E402

import harness                                      # noqa: E402
import netcheck                                     # noqa: E402
import buck_cell as BC                              # noqa: E402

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
TERM_FP = "TerminalBlock:TerminalBlock_MaiXu_MX126-5.0-02P_1x02_P5.00mm"
TERM_FP_R2 = "Steel:MaiXu_MX128-5.0-02P_1x02_P5.00mm"     # slotted: no second tool (R2-3)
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


def _usbc(tag, desc):
    pins = ([Pin(num=n, func=P) for n in
             ("A1", "A4", "A5", "A6", "A7", "A8", "A9", "A12",
              "B1", "B4", "B5", "B6", "B7", "B8", "B9", "B12")]
            + [Pin(num="SH", func=P)])
    return Part(name="USB_C_Receptacle", ref_prefix="J", tag=tag, dest="NETLIST",
                tool="skidl", value="TYPE-C-31-M-12", description=desc,
                footprint=USBC_FP, pins=pins)


def _r2_ports(n):
    """R2's new circuits, built from output_panel()'s nets. Design and sources: work items
    R2-2, R2-4, M43.

    J1 IS DUAL-ROLE. U13 decides; its ID pin, open drain, goes low when J1 has a device on
    it. That one net throws U14 and asks for VBUS, so a dead board rests on the Pi path. U1
    writes Try.SNK and 1.5 A over I2C; with no firmware the port is a plain DRP at default
    current. U1 forcing host = U1 pulling the same net, so it cannot get round the gate.

    THE GATE: Q4 feeds U15's EN from ROLE_ID_N through R54. Q5 holds EN down if J1's VBUS is
    already up. Q6 takes Q5's gate away once EN is high, so our own VBUS never turns us off."""
    gnd, v3v3, v5_pre = n["gnd"], n["v3v3"], n["v5_pre"]
    u1, nrst, boot0 = n["u1"], n["nrst"], n["boot0"]
    vbus, id_n = n["vbus_panel"], Net("ROLE_ID_N")
    scl, sda = Net("I2C2_SCL"), Net("I2C2_SDA")
    en, seen = Net("PORT_EN"), Net("PORT_SEEN")

    def fix(tag, value, desc, fp, pins):
        return Part(name=value, ref_prefix=tag.rstrip("0123456789"), ref=tag, tag=tag,
                    dest="NETLIST", tool="skidl", value=value, description=desc, footprint=fp,
                    pins=[Pin(num=i, func=P) for i in pins])

    u13 = fix("U13", "TUSB320LAIRWBR", "USB-C role detect (LCSC C132554)",
              "Steel:Texas_RWB0012A_X2QFN-12_1.6x1.6mm_P0.4mm", range(1, 13))
    cc1, cc2 = Net("CC1"), Net("CC2")
    cc1 += n["j1"]["A5"], u13[1]
    cc2 += n["j1"]["B5"], u13[2]
    Net("U13_NC_3").connect(u13[3])                 # PORT open: DRP
    u13_int = Net("ROLE_INT_N")
    u13_int += u13[6], u1[24]                       # PC4
    sda += u13[7], u1[30]                           # PB11, I2C2
    scl += u13[8], u1[29]                           # PB10, I2C2
    id_n += u13[9], u1[33]                          # PD8, reads it and forces it
    gnd += u13[10], u13[11]                         # EN_N low
    v3v3 += u13[12]
    r41 = _r("R41", "910k", "U13 VBUS_DET series, TI's 900k")
    vbus += r41[1]
    r41_det = Net("ROLE_VDET")
    r41_det += r41[2], u13[4]
    r42 = _r("R42", "10k", "U13 ADDR high: I2C on, 0x67")
    v3v3 += r42[1]
    r42[2] += u13[5]
    for tag, net, why in (("R43", id_n, "ROLE_ID_N up: at rest U14 stays on the Pi path"),
                          ("R49", u13_int, "U13 INT_N up"),
                          ("R50", scl, "I2C2 SCL up"), ("R51", sda, "I2C2 SDA up")):
        r = _r(tag, "4k7", why)
        v3v3 += r[1]
        net += r[2]

    u14 = fix("U14", "TS3USB221RSER", "J1's pair: Pi or hub port 3 (LCSC C130085)",
              "Package_DFN_QFN:Texas_UQFN-10_1.5x2mm_P0.5mm", range(1, 11))
    # CROSSED ON PURPOSE: the part's two channels are identical switches (D+ / 1D+ / 2D+ is
    # one, D- / 1D- / 2D- the other), and the pair arrives with DP on the south side of the
    # pin row at BOTH ends. Named straight, each end would need the pair to cross itself.
    n["hub_dn3_dm"] += u14[1]
    n["hub_dn3_dp"] += u14[2]
    n["pi_dm"] += u14[3]
    n["pi_dp"] += u14[4]
    gnd += u14[5], u14[6]                           # OE# low: always on
    n["thru_dp"] += u14[7]
    n["thru_dm"] += u14[8]
    id_n += u14[9]                                  # S low: D = 1D, the hub
    v3v3 += u14[10]

    u15 = fix("U15", "TPS2553DBVR", "J1 VBUS switch, 1.6-1.8 A, reverse-blocking (LCSC C55266)",
              "Package_TO_SOT_SMD:SOT-23-6", range(1, 7))
    v5_pre += u15[1]
    gnd += u15[2]
    en += u15[3]
    fault = Net("PORT_FAULT_N")
    fault += u15[4], u1[19]                         # PA3
    r45 = _r("R45", "15k 1%", "U15 ILIM: 1.61 to 1.80 A")
    u15[5] += r45[1]
    gnd += r45[2]
    vbus += u15[6]
    r48 = _r("R48", "4k7", "U15 FAULT# up")
    v3v3 += r48[1]
    fault += r48[2]

    q4 = fix("Q4", "AO3401A", "ROLE_ID_N low -> EN (LCSC C15127)",
             "Package_TO_SOT_SMD:SOT-23", range(1, 4))
    id_n += q4[1]
    v3v3 += q4[2]
    r54 = _r("R54", "1k", "Q4 to EN: Q5 can hold EN down against it")
    q4[3] += r54[1]
    en += r54[2]
    r44 = _r("R44", "100k", "EN down at rest")
    en += r44[1]
    gnd += r44[2]
    q5 = fix("Q5", "2N7002", "VBUS already up -> EN stays low", "Package_TO_SOT_SMD:SOT-23",
             range(1, 4))
    seen += q5[1]
    gnd += q5[2]
    en += q5[3]
    q6 = fix("Q6", "2N7002", "EN high -> Q5 off: our VBUS is not a foreign one",
             "Package_TO_SOT_SMD:SOT-23", range(1, 4))
    en += q6[1]
    gnd += q6[2]
    seen += q6[3]
    r46 = _r("R46", "100k", "VBUS_SEEN from J1")
    vbus += r46[1]
    seen += r46[2]
    r47 = _r("R47", "1M", "VBUS_SEEN down")
    seen += r47[1]
    gnd += r47[2]

    v24_jack, v24_in = n["v24_jack"], n["v24_in"]
    u16 = fix("U16", "INA226AIDGSR", "inlet volts and amps, I2C2 at 0x40 (LCSC C49851)",
              "Steel:MSOP-10_3x3mm_P0.5mm_Tight", range(1, 11))   # KiCad's, courtyard 0.1 off the body
    gnd += u16[1], u16[2], u16[7]
    Net("U16_NC_3").connect(u16[3])                 # Alert not used
    sda += u16[4]
    scl += u16[5]
    v3v3 += u16[6]
    v24_in += u16[8], u16[9]                        # VBUS, IN-: the load side
    v24_jack += u16[10]                             # IN+: the supply side
    r61 = _r("R61", "5mR 1W", "inlet shunt: 6.67 A is 33 mV of the INA226's 81.9, 0.22 W",
             "Resistor_SMD:R_0805_2012Metric")
    v24_jack += r61[1]
    v24_in += r61[2]

    # A LIVE PLUG RINGS TOWARD 49 V AHEAD OF Q2 (M16) AND U16 IS RATED 40. D10 holds the inlet
    # at 37 V; its surge goes to GND and back through R60, once, with nothing else powered.
    d10 = _d("D10", "SMF24A", "inlet clamp for U16, 200 W (LCSC C169430)",
             "Diode_SMD:D_SOD-123F")
    v24_in += d10[1]
    gnd += d10[2]

    # M43: optical's _flash_path, on hub port 4. U1's ROM loader answers on USART1
    u17 = fix("U17", "CH340C", "USB-serial, the ROM loader's way in (LCSC C84681)",
              "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", range(1, 17))
    tx, rx, dtr, rts = Net("FLASH_TX"), Net("FLASH_RX"), Net("FLASH_DTR_N"), Net("FLASH_RTS_N")
    gnd += u17[1]
    tx += u17[2], u1[45]                            # bridge TXD -> PA10 RX
    rx += u17[3], u1[44]                            # PA9 TX -> bridge RXD
    v3v3 += u17[4], u17[16]
    n["hub_dn4_dp"] += u17[5]
    n["hub_dn4_dm"] += u17[6]
    dtr += u17[13]
    rts += u17[14]
    for k in (7, 8, 9, 10, 11, 12, 15):
        Net("U17_NC_%d" % k).connect(u17[k])
    q7 = fix("Q7", "AO3401A", "BOOT0 high side (LCSC C15127)", "Package_TO_SOT_SMD:SOT-23",
             range(1, 4))
    dtr += q7[1]
    v3v3 += q7[2]
    boot0 += q7[3]
    r52 = _r("R52", "100k", "Q7 gate up: nothing conducts at rest")
    v3v3 += r52[1]
    dtr += r52[2]
    d9 = _d("D9", "DSS16", "NRST from RTS#", "Diode_SMD:D_SOD-123")
    rts += d9[1]
    nrst += d9[2]
    for tag, net, why in (("C66", v3v3, "U13 VDD"), ("C67", v3v3, "U14 VCC"),
                          ("C68", v3v3, "U17 VCC"), ("C70", v3v3, "U16 VS"),
                          ("C71", v5_pre, "U15 IN")):
        c = _c(tag, "100nF", why + " bypass")
        net += c[1]
        gnd += c[2]
    c69 = _c("C69", "10uF/16V", "J1 VBUS output: USB-C's 10 uF limit",
             "Capacitor_SMD:C_0805_2012Metric")
    vbus += c69[1]
    gnd += c69[2]


@subcircuit
# ⚠ EVERY REF IS PINNED, NOT JUST THE PASSIVES. _r and _c were given ref=tag earlier
# today after skidl's creation-order numbering silently renamed three resistors on
# lever_sensor. The CONNECTORS were left relying on the same coincidence, and adding J10
# broke it exactly the same way: the netlist came out J1-J7, J9, J10, J11 with NO J8,
# because the explicitly-named J10 displaced the screw terminal that used to autonumber
# there. BOARD_NOTES["placements"] still keyed J8, so layout stopped with "no placement
# given for: J10, J11" -- and this board had been unbuildable since J10 was added,
# because I added the part and never routed the board.
#
# Same defect, third occurrence, after I had already written the fix for it. Pinning one
# family and leaving the rest is not a fix, it is a smaller version of the bug.

def output_panel():
    # ⚠ EVERY PART BELOW IS CREATED IN THE ORDER ITS REF SHOULD TAKE. SKiDL numbers
    # a ref_prefix group by CREATION order and IGNORES the tag, so building a part
    # where it belongs logically rather than where it belongs numerically is how the
    # previous draft got a 1210 DC block called C6 sitting in an 0402's placement.
    # If you add a part, add it at the position its number implies.
    # ⚠ ONE SIGNAL GROUND, WHICH REVERSES WHAT I DID FIRST. The first draft split
    # GND (digital, In1.Cu) from AGND (analog, B.Cu) and kept the converters'
    # digital pins on GND. That is the split-plane habit, and it is wrong for
    # exactly these parts: TI's guidance for the PCM1808 and PCM5102 is a SINGLE
    # unbroken ground under both, with the analog and digital sections separated by
    # PLACEMENT rather than by a cut in the copper -- which is what the +Y/-Y band
    # floorplan already does. A split plane's return current does not vanish; it
    # detours to wherever the two halves meet, and that detour is a loop.
    #
    # The router found it before I did. Five of the converters' ground pins sat in
    # the analog band with their plane 50 mm away at the other end of the board, and
    # every routing attempt left GND stubs and dangling vias there -- not a router
    # defect but the netlist asking for something the floorplan could not give.
    #
    # ⚠ PWR_GND IS STILL SEPARATE AND THAT IS THE SPLIT THAT MATTERS. The 24 V
    # return feeds ten stepper drivers and is chopped at their switching rate; it
    # keeps its own island and meets this ground at the instrument's star point.
    gnd = Net("GND")
    agnd = gnd
    v5, v3v3 = Net("+5V"), Net("+3V3")
    v24, pgnd = Net("+24V"), Net("PWR_GND")
    for n in (gnd, v5, v3v3, v24, pgnd):
        n.drive = Pin.drives.POWER

    # ── J1/J2: the gadget PASS-THROUGH. This board is wire. ──────────────────
    thru_dp, thru_dm = Net("THRU_DP"), Net("THRU_DM")
    j1 = _usbc("J1", "panel USB-C to the player's computer (LCSC C165948)")
    gnd += j1["A1"], j1["A12"], j1["B1"], j1["B12"], j1["SH"]
    # The reason this path exists at all: on the Pi 4B the USB-C VBUS pin and the
    # GPIO 5 V pins are THE SAME NODE with no polyfuse between them, and the Pi is
    # fed from its GPIO header. A host's VBUS would land straight on the motor
    # controller's 5 V output. It stops here, structurally, where no cable can
    # undo it.
    # R2 (dual-role, work item R2-2): J1's VBUS is a real net, sourced through U15 only when
    # the port has a device on it. J2's stays dead whatever J1 does, so the note above holds.
    vbus_panel = Net("VBUS_PANEL_NC" if REV == 1 else "J1_VBUS")
    vbus_panel += j1["A4"], j1["B4"], j1["A9"], j1["B9"]
    thru_dp += j1["A6"], j1["B6"]
    thru_dm += j1["A7"], j1["B7"]

    # ⚠ J2 AND J4 ARE USB-C NOW, NOT USB-A (user, 2026-10-02: "why do we need USB A, I
    # would expect C"). Nothing ever needed A: both are INTERNAL ports, chosen as A only so
    # the leads could be stock A-to-C. The GCT USB1046 they used had 3 in stock at JLCPCB
    # and no drop-in; the TYPE-C-31-M-12 is the part J1 and J3 already are, so the board
    # now carries ONE USB connector and the leads are stock C-to-C.
    # D+ and D- are tied across both rows, as on J1, so the lead works either way up.
    j2 = _usbc("J2", "to the Pi's USB-C gadget port, via a stock C-to-C lead")
    vbus_pi = Net("VBUS_PI_NC")
    vbus_pi += j2["A4"], j2["B4"], j2["A9"], j2["B9"]   # the lead's VBUS ends here, dead
    # R2: U14 stands between them, so the Pi's side of the pair has its own name
    pi_dp, pi_dm = (thru_dp, thru_dm) if REV == 1 else (Net("PI_DP"), Net("PI_DM"))
    pi_dp += j2["A6"], j2["B6"]
    pi_dm += j2["A7"], j2["B7"]
    gnd += j2["A1"], j2["A12"], j2["B1"], j2["B12"], j2["SH"]
    # CC left open on purpose: this port neither sources nor sinks, it is a wire to J1,
    # and J1's own pull-downs are what the player's computer sees.

    # ── J3/J4: the hub's upstream, and the optical board's downstream ────────
    hub_dn1_dp, hub_dn1_dm = Net("HUB_DN1_DP"), Net("HUB_DN1_DM")   # -> U1, no cable
    hub_dn2_dp, hub_dn2_dm = Net("HUB_DN2_DP"), Net("HUB_DN2_DM")   # -> J4 -> optical
    hub_up_dp, hub_up_dm = Net("HUB_UP_DP"), Net("HUB_UP_DM")
    j3 = _usbc("J3", "hub upstream -> a Pi USB-A host port")
    gnd += j3["A1"], j3["A12"], j3["B1"], j3["B12"], j3["SH"]
    # VBUS dead here too, and for the same reason as J1: the Pi's host ports share
    # the 5 V node. This board is self-powered off the 24 V trunk and never wants
    # the Pi's rail.
    vbus_up = Net("VBUS_UP_NC")
    vbus_up += j3["A4"], j3["B4"], j3["A9"], j3["B9"]
    hub_up_dp += j3["A6"], j3["B6"]
    hub_up_dm += j3["A7"], j3["B7"]

    j4 = _usbc("J4", "hub downstream -> the optical board, ~100 mm, stock C-to-C lead")
    # ⚠ THIS one DOES source VBUS -- it is a host port. The optical board runs off
    # its own 24 V and ignores the current, but a device that is not OFFERED VBUS
    # never enumerates, so the pin is fed rather than dead-ended.
    v5 += j4["A4"], j4["B4"], j4["A9"], j4["B9"]
    hub_dn2_dp += j4["A6"], j4["B6"]
    hub_dn2_dm += j4["A7"], j4["B7"]
    gnd += j4["A1"], j4["A12"], j4["B1"], j4["B12"], j4["SH"]
    # A USB-C HOST PORT SAYS SO WITH A PULL-UP ON EACH CC PIN: 56k to 5 V is the
    # "default USB power" advertisement. Over a C-to-C lead the optical board's own
    # 5k1 pull-downs see it and attach; the USB-A this replaces needed neither.
    for _tag, _pin in (("R29", "A5"), ("R30", "B5")):
        _rp = _r(_tag, "56k", "J4 CC pull-up: this port is a host (default USB power)")
        j4[_pin] += _rp[1]
        v5 += _rp[2]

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

    # ── J6/J7: the 24 V inlet, crossing its own corner ───────────────────────
    # ⚠ AND THE SPLIT COSTS SOMETHING, MEASURED 2026-09-19: THIS BOARD HAS THE WORST
    # SWITCHER LOOP IN THE FLEET, and it is the split that makes it so. PWR_GND is a
    # separate net, so it gets NO POUR -- the zones here are GND on In1.Cu and B.Cu. The
    # buck's return current therefore cannot drop into a plane beneath its own trace the
    # way it does on every other board; it has to run as copper, all the way around the
    # package:
    #
    #     +24V out     U5.VIN -> C3      3.38 mm  straight
    #     PWR_GND back C3 -> U5.GND     10.72 mm  around the package
    #     enclosed                      11.38 mm2
    #
    # against the rest of the fleet, same measurement:
    #     lever_sensor U1   0.86 mm2   plane return, and 11 of these per instrument
    #     motor_ctrl   U5   plane return, input cap 8.93 mm from VIN
    #     motor_ctrl   U1   plane return, input cap 11.91 mm from VIN -- the longest
    #     optical      U13  6.23 mm2   trace return, forced by the package pinout
    #
    # ⚠ THE TRADE IS REAL AND WORTH STATING PLAINLY. The split keeps switcher return
    # current out of the audio ground, which is what it is for and which no loop-area
    # number argues against. What it costs is that the switcher's own loop is three
    # times the size it would otherwise be. Both effects are real; this board chose the
    # one that protects the signal chain.
    #
    # It is acceptable here for the same reason optical's is: distance. U5 sits in one
    # corner and the analog chain in the other -- nearest is U7 at 49.67 mm, then J8 at
    # 57.72, U3 at 58.80, U2 at 65.61 and the jack at 74.20, on a board whose diagonal is
    # 99 mm. Near-field coupling falls as 1/r^3 and the GND plane spans the gap. But of
    # the fleet's four switchers this is the one with the least margin, so if EMI ever
    # shows up in the audio path, this loop is the first thing to look at and the fix is
    # a local PWR_GND pour under the buck, tied to the split's single joining point.
    # ⚠⚠ SUPERSEDED 2026-10-04 (user): THE TWO GROUNDS ARE JOINED HERE, ONCE, BY R60 (0 ohm)
    # AT THE BUCK'S OUTPUT CAPACITOR. The notes below are kept because their reasoning about
    # LAYOUT still holds (the 24 V pair keeps its own island and no pour floods across it),
    # but their conclusion -- never tie on this board -- did not survive the quality review:
    #   * U5 is a buck, and a buck's input return and output return are one node. Its
    #     output feeds +5V and every load on this board, and those loads return to GND. With
    #     no tie the board's own supply current (up to 257 mA) had no way home on the board:
    #     it went out through a USB cable's ground to whichever board bonds the two, and
    #     with only the inlet plugged in the board was dead.
    #   * "Loop-free" was true with ONE downstream bond. There are two -- the optical board
    #     (its 24 V lead and its USB) and the Pi (USB here, trunk return at motor_ctrl) --
    #     so the loop the notes warn about already existed, through two USB grounds.
    # R60 makes this board the star point the first draft said existed "elsewhere". What
    # it costs: the USB grounds now parallel the trunk return, so a share of the stepper
    # return current (roughly the ratio of a trunk conductor to a USB ground wire, about a
    # tenth) crosses this board's GND between the USB sockets and R60. Both are on the
    # board's -X edge, and the audio section is at the other end. R60 is an 0603 so it can
    # become a bead, or come off to restore the old arrangement, without a re-spin.
    # ⚠ (the older note) PWR_GND IS A SEPARATE NET AND IS NEVER JOINED TO THE SIGNAL GROUND HERE. The
    # trunk feeds ten stepper drivers and its return current is chopped at their
    # switching rate; sharing a plane with the audio reference would put that
    # current under the one signal a listener hears.
    #
    # ⚠ THIS USED TO SAY "the two meet at the instrument's star point, elsewhere", AND
    # THERE IS NO SUCH POINT. Checked across every board's netlist on 2026-09-17: this
    # is the only board in the instrument with a PWR_GND, and both boards the trunk
    # feeds -- motor_ctrl J3 and optical J2 -- bond the trunk return straight to their
    # own signal ground. So the topology is not a star. It is a TREE: power returns run
    # back to this board's PWR_GND and stop here, signal grounds run back to this
    # board's GND and stop here, and the two domains bond ONCE PER LEAF, at whichever
    # downstream board the cable ends on.
    #
    # ⚠ THAT IS COHERENT AND LOOP-FREE, AND IT ONLY STAYS THAT WAY IF THIS BOARD NEVER
    # TIES THEM. Trace it: panel GND -> USB -> optical GND -> 24 V cable -> panel
    # PWR_GND, and it dead-ends, because there is no path back to panel GND. Add a tie
    # here and that becomes a loop with the stepper return current flowing through a
    # USB cable's ground. So the absence of a tie on this board is not an omission to be
    # tidied up later -- it is the thing that makes the arrangement work, and it is
    # enforced by netcheck's declared_split, which prints on every build.
    # ⚠ AND IT MUST BE LAID OUT THAT WAY TO MEAN ANYTHING: V24/PWR_GND keep their
    # own island in the -Y corner, the pair runs tightly coupled so the loop
    # encloses no area, and NEITHER GROUND POUR may flood across them. A netlist
    # cannot express that; it is a layout obligation and this is where it is
    # written down.
    # THE RESPIN ADDS ONE TAP TO THAT ISLAND -- U5's input -- and that tap is the
    # only thing on it besides the two connectors.
    # ⚠ THE RAILS ARE A COLUMN EACH: +V ON PINS 2 AND 4, -V ON PINS 1 AND 3 (Kycon's
    # numbers). Three drawings, read 2026-10-06, because the two makers number the same
    # four contacts differently:
    #   * Kycon KPJX-4S-S (the jack), looking INTO the mouth with the key up: 1 top left,
    #     2 top right, 3 bottom left, 4 bottom right. Its land pattern has 3 and 4 in the
    #     row 11.00 behind the nose, 1 and 2 in the row at 14.65, 1 behind 3 and 2 behind 4.
    #     Our footprint is that pattern, pad for pad.
    #   * Kycon KPPX-4P (the plug), looking at its pins with the key at nine o'clock:
    #     1 top left, 3 top right, 2 bottom left, 4 bottom right -- the jack's face seen
    #     from the other side, so plug pin n meets jack pin n.
    #   * Mean Well GST160A-SPEC (2026-04-03), plug R7B, drawn the same way up: 2 top left,
    #     3 top right, 1 bottom left, 4 bottom right, and its table reads 1 +Vo, 2 -Vo,
    #     3 -Vo, 4 +Vo. MEAN WELL'S 1 AND 2 ARE KYCON'S 2 AND 1; 3 and 4 agree.
    #   physical position (into the jack, key up) -> pad -> net:
    #     top left     -> pad 1 -> PWR_GND          top right    -> pad 2 -> +24V_IN
    #     bottom left  -> pad 3 -> PWR_GND          bottom right -> pad 4 -> +24V_IN
    # The fab's library footprint numbers these pads another way again; it is placed by
    # position, so its numbers do not matter. METER THE PLUG BEFORE FIRST POWER
    # (docs/board-bringup-diagnostics.md): this is read off drawings, not off the part.
    # The shell goes to PWR_GND: the same spec ties -V to the AC inlet's earth pin, so the
    # shell is at that potential whatever this board does with it.
    j6 = Part(name="KPJX-4S-S", ref_prefix="J", ref="J6", tag="J6", dest="NETLIST", tool="skidl",
              value="KPJX-4S-S", description="24 V inlet, 4-pin snap-and-lock power jack",
              footprint=DC_FP,
              pins=[Pin(num=1, name="G1", func=P), Pin(num=2, name="V2", func=P),
                    Pin(num=3, name="G3", func=P), Pin(num=4, name="V4", func=P),
                    Pin(num="SH", name="SHELL", func=P)])
    # ⚠ THE INLET IS ITS OWN NET NOW: +24V_IN, AHEAD OF THE POWER SWITCH (2026-10-04). Nothing
    # but the switch Q2 and its sense divider is on it -- every load, the Pi's supply
    # included, is on +24V behind Q2. See "THE POWER BUTTON" below J10.
    v24_in = Net("+24V_IN")
    v24_in.drive = Pin.drives.POWER
    # R2: R61 stands between the jack and the switch, so the whole supply is measured (R2-4)
    v24_jack = v24_in if REV == 1 else Net("+24V_JACK")
    v24_jack += j6[2], j6[4]
    pgnd += j6[1], j6[3], j6["SH"]
    # Trunk out on the instrument's standard 4-way (harness.py: power, GND, data, data):
    # 24 V, GND, and NOTHING on ways 3 and 4. Any 4-way XH lead seats here, so a lead with
    # no data leaves the data ways empty and a wrong plug finds nothing on them.
    # One contact per rail: this lead's far end is the east tee's trunk header, which
    # takes the rail on one contact, so the lead was always limited there. 2.9 A with ten
    # motors moving, on a 3 A contact at each end.
    j7 = Part(name="B4B-XH-A", ref_prefix="J", ref="J7", tag="J7", dest="NETLIST", tool="skidl",
              value="B4B-XH-A", description="24 V trunk out: 24 V, GND, two empty ways",
              footprint=XH_FP,
              pins=[Pin(num=i + 1, name=n, func=P)
                    for i, n in enumerate(("+24V", "PWR_GND", "NC3", "NC4"))])
    _bind(j7, harness.XH_PINOUT, {"V24": v24, "GND": pgnd})

    # ⚠ J10 -- THE SECOND 24 V TRUNK OUTLET, WHICH FEEDS THE CHAIN'S FAR END (user,
    # 2026-09-18, "option A"). J7 feeds the tee chain at the EAST end; this one runs the
    # length of the instrument to motor_ctrl's J3, and motor_ctrl injects onto the WEST
    # end through its J1. Current then enters the bus from both ends and meets in the
    # middle, so the worst-loaded segment carries roughly half the fleet instead of all
    # of it -- the single +24V contact between tees is the 3 A ceiling this relieves.
    #
    # TWO CONTACTS PER RAIL, AND THAT IS DECIDED BY THE LEDS. This feed carries motor_ctrl
    # plus the Pi (0.70 A) plus the LED strip (1.05 A at full white) before a motor
    # moves, because the strip is driven from the Pi and so lives at that end. A single
    # conductor pair sits at 89 % of one contact with five motors moving and goes over
    # with ten; doubled it is 2.98 A and 5.24 A against 6 A. See BOM.md's power budget.
    #
    # SIX WAYS, IN THE INSTRUMENT'S ONE ORDER (harness.PWR_LINK): 24 V, GND, the power
    # button's two throws where a 4-way has its data, then GND and 24 V again -- the
    # 4-way's order and its mirror, so each rail has two contacts, ground stands between
    # 24 V and a switch line on both sides, and a 6-way plug cannot enter a 4-way header.
    # (user: "let's avoid a new cable between the output and motor and just put the power
    # switch signal on the same cable carrying power from the brain board to the motor
    # board")
    j10 = Part(name="B6B-XH-A", ref_prefix="J", ref="J10", dest="NETLIST", tool="skidl",
               value="B6B-XH-A",
               description="24 V trunk out #2 + the power button's throws in -- to "
                           "motor_ctrl J3 (2 contacts per rail)",
               footprint="Connector_JST:JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical",
               pins=[Pin(num=i + 1, name=n, func=P) for i, n in enumerate(
                   # harness.PWR_LINK: the same list motor_ctrl J3 is built from
                   tuple({"GND": "PWR_GND", "V24": "+24V"}.get(w, w)
                         for w in harness.PWR_LINK))])
    _bind(j10, harness.PWR_LINK, {"V24": v24, "GND": pgnd})

    # ── THE POWER BUTTON (user, 2026-10-04) ──────────────────────────────────────────────
    # The button is SW2 on the UI board: a latching 2P2T rated 12 V / 0.3 A, so it cannot
    # break the supply itself. Its two throws arrive here on J10 ways 3 and 4 (UI ribbon ->
    # pi_cap -> lights cable -> motor_ctrl -> this cable), and what breaks the supply is Q2,
    # a P-channel MOSFET in the +24 V line between the inlet jack and everything else.
    #
    # WHICH WAY IT FAILS: ON. A throw is shorted to ground to say OFF and is open
    # otherwise, so a missing ribbon, an unplugged cable or a broken wire all read as "not
    # off" and the instrument runs. Nothing in the signal path is powered from behind the
    # switch, so there is no state in which it cannot turn itself back on.
    #
    #   +24V_IN --R33--R34--+-- SW_SENSE --JP1-- PWR_SW_UP (or _DN) --> button --> GND
    #                       |
    #                      D8 (10 V zener to PWR_GND)
    #                       +--R35--+-- Q3 gate     Q3 on  -> Q2 gate pulled low -> ON
    #                              C50              Q3 off -> R32 returns it     -> OFF
    #
    # THE BUTTON SEES 10 V AND 2.6 mA, against its 12 V / 0.3 A. Open, the line sits on D8's
    # 10 V (9.4-10.6); closed, 24 V across R33 + R34 = 9.4k is 2.55 mA. Two 4k7 because one
    # would carry 61 mW on an 0402 rated 62.5; each carries 31. That 2.55 mA is also the
    # INSTRUMENT'S WHOLE OFF-STATE DRAW from the supply: Q2 off, Q3 off, D8 not conducting.
    # (On, the same string carries 1.5 mA into D8 and R31 + R32 carry 0.05 mA.)
    # R35 / C50 (10k, 100 nF: 1 ms) keep cable-borne spikes off Q3's gate; D8 is the clamp
    # for anything that arrives on 600 mm of unshielded wire.
    #
    # JP1 PICKS THE THROW (lead's request). Read off the maker's drawing, not metered: UP
    # is closed to ground with the button OUT, DN with it latched IN -- so UP is the one
    # that says "off" when the button is out, and JP1 is made bridged 1-2 (UP). If a real
    # switch turns out the other way round the instrument works with the button's sense
    # inverted; cut 1-2 and bridge 2-3.
    #
    # Q2 = SQD50P06-15L (Vishay 69098 rev. E p.1): -60 V, 15.5 mOhm at -10 V, 20 mOhm at
    # -4.5 V, +-20 V gate, TO-252 with G left / D tab / S right seen from above, leads down
    # -- pad 1 G, 2 D, 3 S on KiCad's TO-252-2. The supply is 6.67 A: 0.9 W at 20 mOhm, on a
    # part good for 50 C/W on a square inch of copper; the realistic bus is under 5 A, 0.5 W.
    # 60 V because the trunk's clamp was a 48 V one when this was chosen and a 40 V part
    # would have sat under it. D6 is an SMCJ24A now (38.9 V at its rated pulse); 60 V stays.
    #
    # THE GATE IS A SOFT START, AND IT HAS TO BE. Behind Q2 sit ten motor drivers' bulk
    # capacitors. Closed hard onto a supply that is already up, the only thing limiting
    # the charge current would be the cable.
    #   R31 330k (gate to Q3) / R32 150k (gate to source): 7.5 V of gate drive at 24 V,
    #       5.6 V at an 18 V brown-in -- the part is specified at 4.5.
    #   C49 22 nF gate-to-DRAIN: with ~34 uA left for it at the plateau the output rises
    #       about 1.5 V/ms, 16 ms to 24 V, so 3000 uF of bulk draws ~4.5 A while it fills.
    #   C48 1 uF gate-to-SOURCE: when the supply is PLUGGED IN with the button on, C49 holds
    #       the gate at the (empty) output while the source jumps to 24 V. C48 divides
    #       that step: 24 V x 22n / (22n + ~0.6u at bias) = 0.85 V, under the 1.5 V
    #       minimum threshold, so the gate starts from off and ramps like any other start.
    #   Off: R32 alone discharges it, ~23 ms through the plateau.
    # No gate zener: the divider cannot exceed 9.4 V at a 30 V input against +-20.
    q2 = Part(name="Q_PMOS", ref_prefix="Q", ref="Q2", tag="Q2", dest="NETLIST", tool="skidl",
              value="SQD50P06-15L", description="24 V power switch, P-channel 60 V "
              "15.5 mOhm (LCSC C3281500). Chosen for Rds(on) at -4.5 V and 60 V: do not "
              "substitute a 40 V part. The tab is the switched +24V, electrically live",
              footprint="Package_TO_SOT_SMD:TO-252-2",
              pins=[Pin(num=1, name="G", func=P), Pin(num=2, name="D", func=P),
                    Pin(num=3, name="S", func=P)])
    pwr_gate = Net("PWR_GATE")
    v24_in += q2["S"]
    v24 += q2["D"]
    pwr_gate += q2["G"]
    # 2N7002 SOT-23: 1 G  2 S  3 D (CJ 2N7002 datasheet p.1 marking diagram, LCSC C8545)
    q3 = Part(name="Q_NMOS", ref_prefix="Q", ref="Q3", tag="Q3", dest="NETLIST", tool="skidl",
              value="2N7002", description="power-switch gate driver (LCSC C8545)",
              footprint="Package_TO_SOT_SMD:SOT-23",
              pins=[Pin(num=1, name="G", func=P), Pin(num=2, name="S", func=P),
                    Pin(num=3, name="D", func=P)])
    pwr_pull, sw_sense, sw_gate = Net("PWR_PULL"), Net("SW_SENSE"), Net("SW_GATE")
    sw_mid = Net("SW_PU_MID")
    sw_up, sw_dn = Net("PWR_SW_UP"), Net("PWR_SW_DN")
    _bind(j10, harness.PWR_LINK, {"PWR_SW_UP": sw_up, "PWR_SW_DN": sw_dn})
    pgnd += q3["S"]
    pwr_pull += q3["D"]
    sw_gate += q3["G"]
    for _t, _v, _a, _b, _what in (
            ("R31", "330k", pwr_gate, pwr_pull, "Q2 gate pull-down through Q3 -- sets the "
                                                "soft-start current with C49"),
            ("R32", "150k", v24_in, pwr_gate, "Q2 gate to source: OFF when Q3 is off"),
            ("R33", "4k7", v24_in, sw_mid, "button pull-up, top half (31 mW)"),
            ("R34", "4k7", sw_mid, sw_sense, "button pull-up, bottom half (31 mW)"),
            ("R35", "10k", sw_sense, sw_gate, "Q3 gate filter, 1 ms with C50")):
        _rr = _r(_t, _v, _what)
        _a += _rr[1]
        _b += _rr[2]
    for _t, _v, _a, _b, _what in (
            ("C48", "1uF/25V", v24_in, pwr_gate, "Q2 gate-source: holds the gate off through "
                                                 "a live plug-in (see the note)"),
            ("C49", "22nF/50V", pwr_gate, v24, "Q2 gate-drain: the soft-start slope, "
                                               "~1.5 V/ms"),
            ("C50", "100nF", sw_gate, pgnd, "Q3 gate filter")):
        _cc = _c(_t, _v, _what)
        _a += _cc[1]
        _b += _cc[2]
    # KiCad diode footprints: pad 1 = K. BZT52C10T-7 (Diodes Inc): cathode band = K.
    d8 = _d("D8", "BZT52C10T-7", "10 V zener: the button never sees more than this, and "
            "the clamp for the switch cable (LCSC C248313)")
    sw_sense += d8[1]
    pgnd += d8[2]
    jp1 = Part(name="SolderJumper_3_Bridged12", ref_prefix="JP", ref="JP1", tag="JP1",
               dest="NETLIST", tool="skidl", value="THROW",
               description="which throw of the power button means OFF: bridged 1-2 = UP "
                           "(as made), cut and bridge 2-3 = DN",
               footprint="Jumper:SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm",
               pins=[Pin(num=1, func=P), Pin(num=2, func=P), Pin(num=3, func=P)])
    sw_up += jp1[1]
    sw_sense += jp1[2]
    sw_dn += jp1[3]


    # ── J8: the magnetic pickup, on SCREW TERMINALS (user) ───────────────────
    # It is the most likely thing anyone ever rewires -- swapping a pickup is a
    # normal thing to do to a guitar -- so it is the one field connection that is
    # neither soldered nor crimped. A pickup arrives as two bare tinned leads; a
    # screw terminal takes them as they are.
    pk_hot = Net("PICKUP_HOT")
    j8 = Part(name="SCREW_2", ref_prefix="J", ref="J8", tag="J8", dest="NETLIST", tool="skidl",
              value="MX126-5.0-02P" if REV == 1 else "MX128-5.0-02P-Y",
              description="magnetic pickup in, screw terminals",
              footprint=TERM_FP if REV == 1 else TERM_FP_R2,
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

    # ⚠ CREATED AFTER J8 ON PURPOSE -- DO NOT MOVE THIS BLOCK UP. SKiDL assigns
    # reference designators by CREATION ORDER and ignores `tag` for that. Written above
    # the pickup terminals, this part became J8 and renumbered the pickup to J9 -- and
    # the placement dictionary is keyed by REF, so the two silently SWAPPED POSITIONS:
    # the 24 V outlet landed on the +Y edge where the pickup belongs, and the pickup
    # landed on the 24 V island. The build printed 59 placements and said nothing.
    # ⚠ J9: THE SECOND 24 V OUTLET, AND THE OPTICAL BOARD HAD NO SOURCE WITHOUT IT.
    # Every 24 V connector in every netlist was listed on 2026-09-17. The instrument had
    # exactly ONE source -- J7 above -- and TWO sinks: the motor controller's J3 and the
    # optical board's J2. One of them was going to be fed by a splice, and the project's
    # standing rule is that every field connection is a connector.
    #
    # It goes here rather than on the optical board's USB feed because that board's 24 V
    # was a deliberate choice and stays one: it keeps the optical board independent of
    # this board's buck sizing, and -- the argument that actually decides it -- moving
    # the switcher here would not remove switching noise from a board carrying twenty
    # nanoamp transimpedance amplifiers, it would only make it SOMEBODY ELSE'S switcher
    # arriving over a cable, at a frequency that board does not control. A local
    # switcher at a chosen 1.1 MHz behind a bead and an LDO beats a remote one.
    #
    # Doubled like J7, though the load does not need it (the optical board draws 79 mA
    # typical, 120 mA worst case, against 3 A per XH contact). The reason is the cable:
    # one crimp order, one four-way housing, one pin order across the instrument, and no
    # conductor that lands on a pin connected to nothing.
    # ⚠ THIS CONNECTOR CUTS THE 24 V BUS IN HALF WHERE IT STANDS, AND DRC CALLS IT TWO
    # UNCONNECTED ITEMS. Measured on the routed board: every +24V and PWR_GND pad lives in
    # one row at y = 128, and the copper has a hole in it between x = 101 and x = 113 --
    # J9 is at 110 to 118, sitting squarely between J7 at 96-104 and the inlet J6 at 130.
    # The two islands that leaves are J6 + J9 on one side and U5 + J7 + D6 + the bulk caps
    # on the other.
    #
    # Read as a topology rather than a count, that is: THE INLET FEEDS ONLY THE OPTICAL
    # PICKUP. This board's own buck never powers up, the 24 V trunk to every pedal and
    # lever board is dead, and the TVS clamp is protecting nothing. A board that cannot
    # turn on, reported as "2 unconnected" -- the same shape of number that hid the
    # GND/PWR_GND split on the optical board.
    #
    # It is also self-inflicted and recent: J9 was added as a second outlet, and dropping
    # a four-pin connector into the corridor between the trunk-out and the inlet is what
    # broke the run. The gaps are 6.50 mm on PWR_GND and 11.50 mm on +24V, both straight
    # along y = 128 and both past link_close_gaps' 5 mm reach, so nothing downstream
    # repairs it either. The answer is placement -- J9 does not belong between them.
    # ⚠ TWO WAYS, NOT FOUR (user, 2026-09-18), AND IT IS A ROUTING FIX AS MUCH AS A
    # CABLE ONE. The optical board draws 79 mA typical and 120 mA worst case against 3 A
    # per XH contact, so the doubling this connector used to carry bought nothing
    # electrically -- it existed so every 24 V cable in the instrument shared one housing
    # and one crimp order. What it COST was five millimetres of the pad row at y -28, and
    # that row is why this board has two unconnected nets: +24V and PWR_GND both sever
    # there, and swapping J7 and J9 around inside the row did not help because the row is
    # full either way. Shrinking a connector is the one move that empties part of it.
    # 5.00 mm is ten lanes for a 0.25 mm track.
    #
    # ⚠ IT WORKED, AND THE COUNT HID IT. The board still reports 2 unconnected, and on
    # that number alone this was first written up as a failure. The COMPOSITION changed:
    # the open nets were +24V and PWR_GND, and they are now PWR_GND and BOOT0. The 24 V
    # BUS IS CLOSED -- the net this whole row exists to carry, and the one a severed
    # panel could not have powered the instrument through. What is left is PWR_GND, still
    # severed, plus BOOT0, a pull-down strap that was previously routed and got displaced.
    #
    # Vacating the 110..113 end of the row left 11.00 mm of clear board between J7's last
    # pad and J9's first, and that is what the bus needed. Re-ordering J7 and J9 inside
    # the row had not helped because re-ordering does not create width; shrinking does.
    #
    # THE LESSON IS ABOUT THE MEASUREMENT, NOT THE CONNECTOR. "2 unconnected" was equally
    # true before and after and describes two different boards. Every comparison in this
    # file that turns on a count should name the NETS -- a swap of one net for another is
    # invisible to the number and can be the whole result.
    #
    # It also removes the mis-mate hazard on this link outright: a 2-way XH cannot enter
    # a 4-way header, so this cable can no longer be plugged into a CAN drop and put
    # 24 V on CAN_H. See the two-pinouts note in BOM.md -- this is the cheap version of
    # the 5-way keying proposal, available here because the current never needed four.
    #
    # The cable and the optical board's J2 must change with it: both ends become 2-way.
    j9 = Part(name="B2B-XH-A", ref_prefix="J", ref="J9", tag="J9", dest="NETLIST", tool="skidl",
              value="B2B-XH-A", description="24 V out to the optical pickup board",
              footprint="Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
              pins=[Pin(num=i + 1, name=n, func=P)
                    for i, n in enumerate(("+24V", "PWR_GND"))])
    # ⚠ FUSED (2026-10-04). This outlet is ONE XH contact and a thin lead to a board that
    # has no fuse of its own, fed from a supply that will hold 6.67 A into a fault there:
    # 160 W into whatever failed. 1 A against a 0.12 A load -- the SKU motor_ctrl's F1 is.
    v24_opt = Net("+24V_OPT")
    f1 = Part(name="Fuse", ref_prefix="F", ref="F1", tag="F1", dest="NETLIST", tool="skidl",
              value="JFC1206-1100FS", description="1 A 63 V chip fuse: the optical board's "
              "24 V feed (LCSC C136343)",
              footprint="Fuse:Fuse_1206_3216Metric",
              pins=[Pin(num=1, func=P), Pin(num=2, func=P)])
    v24 += f1[1]
    v24_opt += f1[2]
    _bind(j9, harness.POWER_PAIR, {"V24": v24_opt, "GND": pgnd})

    # ── U1: the MCU. USB HS to the hub, two I2S units on one clock pair, one GPIO for the relay ──
    # Pin numbers off WCH's QFN-68 column (CH32V303/305/307/317 V3.9, table 3-1):
    #   61 PB6  = USBHS_DM      62 PB7  = USBHS_DP
    #   35 PB12 = I2S2 WS       36 PB13 = I2S2 CK       38 PB15 = I2S2 SD  (to DAC)
    #   53 PA15 = I2S3 WS       58 PB3  = I2S3 CK       60 PB5  = I2S3 SD  (FROM the ADC)
    # ⚠ THIS MCU HAS NO FULL-DUPLEX I2S (found 2026-10-04). The ADC's data used to land on
    # pin 37, PB14, written down here as "I2S2ext SD". There is no such function: WCH's
    # table gives PB14 SPI2_MISO, USART3_RTS and TIM1_CH2N, and section 2.5.18 says "2 sets
    # of standard I2S interfaces" -- each one-way, as on the F1 parts this peripheral is
    # modelled on. Wired that way the board would have played and never recorded.
    # So the two units each take one direction off the SAME wires: I2S2 is the master
    # transmitter (it makes MCK, CK and WS, and sends to the DAC), I2S3 is a slave receiver
    # whose WS and CK pins are tied on the board to I2S2's. One clock pair still serves
    # both converters, so they stay sample-aligned with no resampler between them.
    # Note 10 of the same table: I2S3_SD is PB5 unless 10M Ethernet is enabled, which
    # this board never does. PB14 is left unconnected.
    #   25 PC5 relay (the comment said PB0 until 2026-09-21; PB0 is pin 26 -- the WIRING was
    #            always pin 25, so firmware drives PC5), 48 PA13 SWDIO, 52 PA14 SWCLK, 63 BOOT0
    #   39 PC6  = I2S2_MCK -> the ADC's SCKI and the DAC's SCK (256 fS)
    #    1 VBAT -> 3V3 (it was floating: see motor_ctrl.py's note -- the same check that
    #            passed every WIRED pin never asked which pins were not wired)
    # Re-read 2026-09-21 off datasheet V3.8 Table 3-1 (the 303/305/307 table; pages 41-48
    # are the CH32V317's and number these pins differently).
    #
    # ⚠ ALL TEN CHECKED AGAINST THE QFN68 COLUMN, 2026-09-17, ZERO MISMATCHES, read
    # with per-word coordinates so the number taken is the one standing in that
    # column. Nothing downstream can catch a wrong pin number -- SKiDL wires to the
    # NUMBER, layout places the pad it names, DRC agrees the copper matches -- so it
    # is checked here or it is not checked at all. Same pass covered motor_ctrl's
    # twenty-four, which share this package and this table.
    i2s_ck, i2s_ws = Net("I2S_CK"), Net("I2S_WS")
    i2s_sdo, i2s_sdi = Net("I2S_SDO"), Net("I2S_SDI")
    relay = Net("RELAY")
    mcu_pins = [Pin(num=n, func=P) for n in
                (32, 50, 68, 17, 31, 51, 67, 13,        # VDD
                 18, 49, 12, 69,                        # VSS + the exposed pad
                 5, 6, 7,                               # OSC_IN, OSC_OUT, NRST
                 61, 62, 35, 36, 38, 25, 48, 52, 63, 39, 1,
                 53, 58, 60,                            # I2S3: WS, CK, SD
                 28) + ((21, 20, 26, 27) if REV == 1 else (19, 24, 29, 30, 33, 40, 42, 43, 44, 45))]   # 28: PB2 = BOOT1, held low on the jack-mode net
    u1 = Part(name="CH32V307WCU6", ref_prefix="U", ref="U1", tag="U1", dest="NETLIST", tool="skidl",
              value="CH32V307WCU6",
              description="RISC-V MCU, USB2.0 HS with INTERNAL PHY (LCSC C5142795)",
              footprint=MCU_FP, pins=mcu_pins)
    for n in (32, 50, 68, 17, 31, 51, 67, 13):
        v3v3 += u1[n]
    for n in (18, 49, 12, 69):
        gnd += u1[n]
    osc_in, osc_out, nrst = Net("OSC_IN"), Net("OSC_OUT"), Net("NRST")
    osc_in += u1[5]
    osc_out += u1[6]
    nrst += u1[7]
    hub_dn1_dm += u1[61]      # the MCU is a hub DOWNSTREAM -- no connector needed
    hub_dn1_dp += u1[62]
    i2s_ws += u1[35], u1[53]      # I2S2 WS out, and I2S3 WS in
    i2s_ck += u1[36], u1[58]      # I2S2 CK out, and I2S3 CK in
    i2s_sdi += u1[60]
    i2s_sdo += u1[38]
    relay += u1[25]
    # ⚠ BIT-BANGED, AND DELIBERATELY. SPI1 (PA5/6/7) and SPI2 (PB13/14/15) are both
    # spoken for -- SPI2 IS the I2S2 that carries the audio -- and PA5/PA4/PB0 are
    # three pins cross-checked as genuinely free against WCH's QFN-68 column (SPI1 is
    # not used on THIS board, so its pins are plain port pins here).
    # ⚠ ALL THREE ON THE EAST ROW, IN THE POT'S OWN ORDER (2026-10-07). CS and SCK were
    # on PB8 / PB9, pins 64 / 65 of the WEST row, with the pot 20 mm east of the chip:
    # two lines that had to leave on the side the hub pair, the I2S inputs and BOOT0
    # leave on and then cross the whole package. Once the slug band was fenced against
    # vias (`slug_max`) there was no way round and POT_CS stayed open. They are on
    # pins 21 / 20, in the six-pin run of the east row that nothing else uses. (Pins
    # 30 / 29 were tried first: 30 stands between SCK's lane and the +3V3 pair's
    # capacitor, and stayed open the same way.) FIRMWARE: POT_CS is PA5, POT_SCK is PA4. A digital
    # pot is written when the VOLUME CHANGES, not per sample: two 10-bit words at even 100 kHz are
    # 200 us, two hundred and fifty times inside the 50 ms budget below. Spending a hardware SPI
    # peripheral on it would buy nothing and cost a pin map that is already full.
    pot_cs, pot_sck, pot_sdi = Net("POT_CS"), Net("POT_SCK"), Net("POT_SDI")
    jack_mode = Net("JACK_MODE")   # 0 = balanced (inverted tip), 1 = stereo
    # R2: bit-banged, so on the north row facing U10. The east row was over capacity.
    # In the order they leave: SCK west to U10.9, SDI to U10.8, CS east of both to R39 / R40,
    # and pin 42 open between SCK and SDI: three in a row walled the middle one in.
    pot_cs += u1[21 if REV == 1 else 40]            # PC7 on R2
    pot_sck += u1[20 if REV == 1 else 43]           # PA8 on R2
    pot_sdi += u1[26 if REV == 1 else 42]           # PC9 on R2
    # ✅ ALL FOUR READ OFF THE TABLE, NOT INFERRED: 20 PA4, 21 PA5, 26 PB0, 27 PB1,
    # checked against .ins/ch32v307_qfn68.json -- the same QFN-68 column the other
    # twenty-four pins on this part were taken from. 27 was briefly written down as an
    # inference from "26 is PB0 and they are adjacent", which is reasoning about a table
    # rather than reading one; the note above is explicit that nothing downstream can
    # catch a wrong pin number, so it was read.
    if REV == 1:
        jack_mode += u1[27]
    # ⚠ PB2 IS BOOT1, AND IT WAS FLOATING (bring-up review, 2026-10-07). The part samples
    # BOOT0 and BOOT1 together at reset: BOOT0 high with BOOT1 high is "run from SRAM",
    # not the ROM loader, so the one recovery path this board has (BOOT0 by tweezers,
    # then USB through the hub) depended on an open pin reading low. Pin 28 is the next
    # pad along from PB1, whose net already has R37's 100k to ground: PB2 joins it with
    # 1 mm of surface copper (repair_tracks) and no part.
    # FIRMWARE: PB2 STAYS AN INPUT FOR EVER. Driven as an output it fights PB1 and moves
    # the jack mode; pulled up it lifts JACK_MODE against R37.
    # R2: PB2 IS THE DRIVER AND PB1 IS FREE (2026-11-01): one pin less in the east row. R37
    # still reads BOOT1 low at reset, and PB2 is an output only once the part is running.
    jack_mode += u1[28]
    mclk = Net("I2S_MCK")
    mclk += u1[39]
    v3v3 += u1[1]             # VBAT: no backup battery, so it is the main supply
    swdio, swclk, boot0 = Net("SWDIO"), Net("SWCLK"), Net("BOOT0")
    swdio += u1[48]
    swclk += u1[52]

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
                              ("TP5", v3v3, "+3V3, a meter point: no probe wire")):
        _tp = Part(name="TestPoint", ref_prefix="TP", ref=_ref, dest="NETLIST",
                   tool="skidl", value="SWD",
                   description="SWD pad -- %s; bare copper, no component" % _what,
                   footprint="TestPoint:TestPoint_Pad_D1.5mm",
                   pins=[Pin(num=1, func=P)])
        _net += _tp[1]

    boot0 += u1[63]

    # (PCM1808 and PCM5102A re-read 2026-09-30, all 14 and all 20 pins: they match.)
    # ══ THE ANALOG HALF, REWIRED FROM TI'S DATASHEETS (2026-09-21) ══════════════════════
    # The 2026-09-17 audit found it unbuildable: both converters' pinouts invented, the DAC on
    # 5 V (abs max 3.9), the ADC's SCKI tied to BCK, and both buffers unable to go below
    # ground. Every pin below is off the part's own Pin Functions table (PCM1808 SLES177B,
    # PCM5102A SLAS859C, both read 2026-09-21), every support part off its typical-application
    # figure (PCM5102A Figure 33; PCM1808 sections 8.2 and 10.1.4). fab.py still holds the
    # board OPEN until someone checks this against the datasheets independently.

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

    # ── U4: the hub. HIGH SPEED -- a FS hub would reintroduce the TT ─────────
    # WCH CH334F, QFN-24 4x4 (LCSC C5187527). Pins off WCH's datasheet V2.5 Table 1-3, the
    # "4F" column (the pin-arrangement FIGURE's package labels are offset by one block --
    # read the table): 1 OVCUR# 2 NC 3 XO 4 XI 5 DM4 6 DP4 7 DM3 8 DP3 9 DM2 10 DP2
    # 11 DM1 12 DP1 13 LED3/SCL 14 DMU 15 DPU 16 RESET# 17 NC 18 NC 19 V5 20 VDD33
    # 21 LED4/SDA 22 LED1/PSELF 23 LED2/PGANG 24 PWREN#, EP = GND.
    # Re-read 2026-09-30 against V2.91 (LCSC's copy for C5187527): every pin this board USES
    # is unchanged. One label moved: V2.91 lists pin 18 as PSELF, not NC (17 and 2 stay NC).
    # It has its own pull-up and open = self-powered, which is what this board is, so
    # leaving it on its own net is still right -- but do NOT ground it as a "spare NC".
    # Powered at 3.3 V on BOTH V5 ("5V or 3.3V power input") and VDD33 ("LDO output and
    # 3.3V input"). RESET# has its own pull-up and WCH says leave it open; PSELF and PGANG
    # default high (self-powered, ganged) through their own pull-ups -- both what this board
    # is. OVCUR# is pulled high: nothing here measures port current. Ports 3/4 unused.
    # (The old generic "1 UDP 2 UDM 3 VDD..." pinout matched no real hub.)
    hub_xi, hub_xo, ovcur = Net("HUB_XI"), Net("HUB_XO"), Net("HUB_OVCUR_N")
    u4 = Part(name="CH334F", ref_prefix="U", ref="U4", tag="U4", dest="NETLIST", tool="skidl",
              value="CH334F", description="4-port USB 2.0 HIGH-SPEED hub (2 used): "
              "the MCU and the optical board reach the Pi on ONE cable",
              footprint=HUB_FP, pins=[Pin(num=i, func=P) for i in range(1, 26)])
    ovcur += u4[1]
    hub_xo += u4[3]
    hub_xi += u4[4]
    # ⚠ J4 IS ON PORT 3 AND U14 ON PORT 2 IN R2 (2026-11-10): with J4 on port 2 the two pairs
    # left U4 at the same corner and crossed -- neither the frozen copper nor the coupled
    # router could lay both (HUB_DN3 went 3.0 / 0.3 -> 22 mm uncoupled the moment HUB_DN2 was
    # the router's). Hub ports are interchangeable to the host, and nothing finds these two by
    # port number (romflash finds U17 on port 4, which does not move). R1 keeps its wiring.
    if REV == 1:
        hub_dn2_dm += u4[9]
        hub_dn2_dp += u4[10]
    hub_dn1_dm += u4[11]
    hub_dn1_dp += u4[12]
    hub_up_dm += u4[14]
    hub_up_dp += u4[15]
    v3v3 += u4[19], u4[20]
    gnd += u4[25]
    hub_dn3_dp, hub_dn3_dm = Net("HUB_DN3_DP"), Net("HUB_DN3_DM")
    hub_dn4_dp, hub_dn4_dm = Net("HUB_DN4_DP"), Net("HUB_DN4_DM")
    if REV != 1:
        hub_dn4_dm += u4[5]         # 4F column: 5 DM4, 6 DP4, 7 DM3, 8 DP3
        hub_dn4_dp += u4[6]
        hub_dn2_dm += u4[7]         # J4, port 3
        hub_dn2_dp += u4[8]
        hub_dn3_dm += u4[9]         # U14, port 2
        hub_dn3_dp += u4[10]
    for n in (2, 13, 16, 17, 18, 21, 22, 23, 24) + ((5, 6, 7, 8) if REV == 1 else ()):
        Net("U4_NC_%d" % n).connect(u4[n])

    # ── U5: 24 -> 5 V. THE ONE SWITCHER, and it lives in the inlet corner. ───
    # TI SNVSA24 (LMR16006): 1 CB, 2 GND, 3 FB, 4 SHDN (float = enabled), 5 VIN,
    # 6 SW. Same part the lever board and the motor controller use, so the respin
    # adds a circuit but no SKU.
    sw, v5_pre, boot, fb = Net("SW"), Net("V5_PRE"), Net("BOOT"), Net("FB")
    # ── THE POWER BUDGET, ITEMISED -- because nothing added it up here either ────
    # The optical board got this treatment on 2026-09-17 and it found a buck at 54 % with
    # a worst-case row over its rating. This board has a 0.6 A buck, a relay coil and a
    # USB hub, and had no derivation at all. Every figure below is from the part's own
    # datasheet at this board's operating point, EXCEPT the two marked (est).
    #
    #   on 3V3 (all of it reaches the buck 1:1 through the LDO)
    #     CH32V307 @144 MHz, ext clock, all peripherals   22.4 mA   (WCH DS V2.9 p63)
    #     PCM1808   ICC 8.6 typ / 11 max  @48 kHz
    #               IDD 5.9 typ /  8 max  @48 kHz         14.5 / 19 (TI DS p6)
    #     PCM5102A  DVDD 8 / 9 + AVDD/CPVDD 11..22         19 / 31  (TI DS p9-10)
    #     op-amps, phantom guard, pulls                    ~5
    #   on 5V directly
    #     relay coil, FRT5-class 5 V, energised            ~40 (est)
    #     USB 2.0 HS hub                                   ~50 (est)
    #                                             total   ~151 / 167 mA
    #                                                      25 / 28 % of the buck
    #
    # ⚠ THE TWO ESTIMATES ARE THE WHOLE UNCERTAINTY AND THEY ARE BOUNDED. Even at double
    # both -- 80 mA of coil and 100 mA of hub -- the total is 257 mA, 43 % of the buck.
    # There is no plausible version of this board that runs out of buck, which is the
    # question worth answering; the exact figure is not.
    #
    # ⚠ THE RELAY IS THE ONE WORTH RE-READING. It is DE-ENERGISED = DIRECT, so the coil
    # draws nothing in the bypass path and its ~40 mA appears only when the processed path
    # is selected. That is the right way round for a true-bypass design -- a dead board
    # passes signal -- and it also means the worst-case supply current and the worst-case
    # audio path are the same state, not opposite ones.

    # R2: THE CONVERTER STANDS ON GND, not PWR_GND. It burns over a watt now and the RNX has no
    # pad, so its slabs want the plane's vias (buck_cell's M25 arithmetic). R60 stays the one
    # tie: it moves to the input end, where only the buck's own 24 V return crosses it.
    bgnd = pgnd if REV == 1 else gnd
    if REV == 1:
        u5 = Part(name="LMR16006XDDCR", ref_prefix="U", ref="U5", tag="U5", dest="NETLIST",
                  tool="skidl", value="LMR16006XDDCR", description="60 V 0.6 A buck, 24 V -> 5 V "
                  "(LCSC C87080)", footprint="Package_TO_SOT_SMD:SOT-23-6",
                  pins=[Pin(num=i, func=P) for i in range(1, 7)])
        boot += u5[1]
        pgnd += u5[2]
        fb += u5[3]
        Net("SHDN_NC").connect(u5[4])
        v24 += u5[5]
        sw += u5[6]
    else:
        # R2: the elec/buck_cell.py part, 3 A, so J1 can source 1.5 A (R2-2). Rail about 1.8 A.
        u5 = Part(name="LMR33630", ref_prefix="U", ref="U5", tag="U5", dest="NETLIST",
                  tool="skidl", value=BC.U_VALUE, description="24 V -> 5 V synchronous buck, "
                  "1.4 MHz, 3 A (LCSC %s)" % BC.U_LCSC, footprint=BC.U_FP,
                  pins=[Pin(num=n, func=P) for n in range(1, 13)])
        bgnd += u5[1], u5[11], u5[6]
        v24 += u5[2], u5[10], u5[9]
        sw += u5[3], u5[12]
        boot += u5[4]
        buck_vcc = Net("BUCK_VCC")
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
    #      it is a divider and not a plain pull-up to the pot's own rail. CLK and SDI are
    #      left to float in reset: with CS high the part ignores them.
    # THE WORD, on three MCU pins (it is 10 bits, two address then
    # eight data, MSB first, clocked on the rising edge and latched when CS rises: a
    # bit-banged write either way), 3.3 V logic into a 5 V part (VIH 2.4 V at 5 V), the
    # terminals' range (0 to VDD) and the sense of the wiper (FFH is the A end, full
    # level). THD 0.003 % at 1 V rms, 1 kHz.
    u10 = Part(name="AD8402ARZ10", ref_prefix="U", ref="U10", tag="U10",
               dest="NETLIST", tool="skidl", value="AD8402ARZ10",
               description="dual 10k SPI digital pot -- the OUTPUT GAIN, analog so it "
               "works in the direct mode too (LCSC C578716)",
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
              "(LCSC C47190)", footprint=RELAY_FP, pins=[Pin(num=i, func=P) for i in range(1, 9)])
    v5 += k1[1]
    coil += k1[8]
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

    # ── crystals ─────────────────────────────────────────────────────────────
    y1 = Part(name="Crystal", ref_prefix="Y", ref="Y1", tag="Y1", dest="NETLIST", tool="skidl",
              value="TAXM8M4RFDCET2T", description="MCU HSE 8 MHz, CL 12 pF -- the PLL source for USB HS",
              footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
              pins=[Pin(num=i, func=P) for i in range(1, 5)])
    osc_in += y1[1]
    osc_out += y1[3]
    gnd += y1[2], y1[4]
    y2 = Part(name="Crystal", ref_prefix="Y", ref="Y2", tag="Y2", dest="NETLIST", tool="skidl",
              value="TAXM12M4RFBCCT2T", description="hub reference, 12 MHz, CL 12 pF (LCSC C133337)",
              footprint="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
              pins=[Pin(num=i, func=P) for i in range(1, 5)])
    hub_xi += y2[1]
    hub_xo += y2[3]
    gnd += y2[2], y2[4]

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
              value="PNR3015-150M" if REV == 1 else BC.L1_VALUE,
              description=("15 uH buck output inductor, Isat 1.4 A, SHIELDED -- it sits on "
                           "the same board as a magnetic pickup's preamp"
                           if REV == 1 else BC.L1_DESC),
              # APV's own land (its sheet's a 1.0, b 1.1, c 2.7): pads 1.1 x 2.7 with 1.0
              # between them. The Taiyo Yuden NR-30xx land this used is 0.8 x 2.7 with 1.4,
              # which left the part's 0.9 mm terminals 0.25 mm short of pad on each inner side
              footprint="Steel:L_APV_PNR3015" if REV == 1 else BC.L1_FP,
              pins=[Pin(num=1, func=P), Pin(num=2, func=P)])
    sw += l1[1]
    v5_pre += l1[2]
    # ⚠ V5_PRE BECOMES +5V THROUGH A BEAD, NOT A WIRE. The buck's return stays on
    # PWR_GND and the board's 5 V rides the signal ground; the bead is where the two
    # domains meet, deliberately and in one identifiable place. Route it as the
    # single crossing it is -- if copper joins the rails anywhere else, this part
    # is decoration.
    fb1 = Part(name="FerriteBead", ref_prefix="FB", ref="FB1", tag="FB1", dest="NETLIST",
               tool="skidl", value="BLM18KG601SN1D",
               description="5 V rail split: buck side to board side. 600 ohm at "
               "100 MHz, 1.3 A, 150 mohm (LCSC C85833) -- the 200 mA bead this replaces "
               "sat under the board's 257 mA worst case",
               footprint="Inductor_SMD:L_0603_1608Metric",
               pins=[Pin(num=1, func=P), Pin(num=2, func=P)])
    v5_pre += fb1[1]
    v5 += fb1[2]

    # ── diodes ───────────────────────────────────────────────────────────────
    # 60 V, not 40: its cathode is the switch node, which stands at VIN, and the rail
    # clamp's catalogue point is 38.9 V -- 1.1 V under a 40 V part before any ring.
    if REV == 1:
        d1 = _d("D1", "DSS16", "buck catch diode, 60 V 1 A -- the LMR16006 is ASYNCHRONOUS, so "
                "this is required, not optional", "Diode_SMD:D_SOD-123")
        sw += d1[1]
        pgnd += d1[2]
    for tag, net in (("D2", thru_dp), ("D3", thru_dm)):
        d = _d(tag, "LESD5L5.0CT1G", "panel USB data-line clamp, 0.5 pF, bidirectional "
               "(LCSC C5274293) -- J1 is the port a stranger plugs into")
        net += d[1]
        gnd += d[2]
    # ⚠ PAD 1 IS THE CATHODE AND IT GOES TO +5V (2026-10-04). It was drawn the other way
    # round -- cathode on the FET's drain, anode on the rail -- which is a diode forward
    # across the supply every time the relay is switched on: 5 V through a 150 mA diode
    # into a FET that is fully enhanced. Nothing in the build could see it (two nets, two
    # pads, either way round routes clean); the manual polarity review did.
    d4 = _d("D4", "1N4148WT", "coil flyback, cathode to +5V (LCSC C917006) -- the coil is "
            "an inductor and the FET is not")
    v5 += d4[1]
    coil += d4[2]
    # D5 IS THE PHANTOM GUARD'S CLAMP and it sits INSIDE the DC block: a blocking
    # capacitor stops the 48 V but passes the insertion edge straight through.
    blocked = Net("OUT_BLOCKED")
    d5 = _d("D5", "ESD5B5.0ST1G", "bidirectional 5 V TVS (LCSC C93623): catches the "
            "insertion edge C1 passes through. The node it sits on idles at VMID and swings "
            "0..5 V, inside its 5.0 V working voltage")
    blocked += d5[1]
    agnd += d5[2]
    # ⚠ D7 IS NOT OPTIONAL, AND FINDING THAT OUT IS THE REASON THE RING TOOK MORE THAN
    # A BUFFER. On a TRS-to-XLR cable the RING IS PIN 3, and a desk with phantom power on
    # puts +48 V down pin 3 through 6.81k exactly as it does down pin 2. The tip has been
    # guarded since this board was drawn -- R9, C1 and D5 -- and a ring added without the
    # same three parts would be a brand-new 48 V path onto a brand-new op-amp. So the cold
    # leg is a part-for-part mirror of the hot one, which the matching argument at U9 wants
    # anyway: R20 for R9, D7 for D5, C41 for C1, R21 for R10.
    d7 = _d("D7", "ESD5B5.0ST1G", "RING phantom-guard clamp -- the mirror of D5. A TRS "
            "plug's ring lands on XLR pin 3, which carries +48 V through 6.81k just like "
            "pin 2, and C41 blocks the DC but passes the insertion edge")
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
    d6 = _d("D6", "SMCJ24A", "24 V rail clamp, 1.5 kW -- the trunk is shared with ten "
            "stepper drivers and their inductive kick arrives here", "Diode_SMD:D_SMC")
    v24 += d6[1]
    pgnd += d6[2]

    # ── resistors ────────────────────────────────────────────────────────────
    if REV == 1:        # R2: U13 has the CC pins and its own Rd
        for tag, pin in (("R1", "A5"), ("R2", "B5")):
            r = _r(tag, "5k1", "panel USB-C CC pull-down (upstream-facing port)")
            j1[pin] += r[1]
            gnd += r[2]
    for tag, pin in (("R3", "A5"), ("R4", "B5")):
        r = _r(tag, "5k1", "hub upstream CC pull-down")
        j3[pin] += r[1]
        gnd += r[2]
    r5 = _r("R5", "100R", "relay gate series")
    relay += r5[1]
    r5[2] += q1[1]
    # The MCU pin floats until firmware sets it, and so did this gate: a relay free to
    # chatter in the audio path at every power-up. Held OFF (= the direct path) by 100k.
    r36 = _r("R36", "100k", "relay gate pull-down -- off through reset")
    q1[1] += r36[1]
    gnd += r36[2]
    r6 = _r("R6", "10k", "NRST pull-up")
    nrst += r6[1]
    v3v3 += r6[2]
    # NRST runs 10 mm to its SWD pad with nothing on it but a 10k: a glitch there is a reset
    c54 = _c("C54", "100nF", "NRST filter")
    nrst += c54[1]
    gnd += c54[2]
    r7 = _r("R7", "10k", "BOOT0 pull-down -- run from flash unless deliberately held")
    boot0 += r7[1]
    gnd += r7[2]
    # JACK_MODE floats through reset too, and it is an analog switch's control: low =
    # balanced until firmware says otherwise, instead of whatever the pin picks up.
    r37 = _r("R37", "100k", "JACK_MODE pull-down -- balanced through reset")
    jack_mode += r37[1]
    gnd += r37[2]
    r8 = _r("R8", "1M", "pickup input bias to VMID -- and the LOAD the pickup sees, which "
            "sets its tone: 1M is a typical amplifier input")
    pk_in += r8[1]
    vmid += r8[2]
    r9 = _r("R9", "220R", "output series -- bounds a phantom-power fault and C1's inrush")
    buf += r9[1]
    blocked += r9[2]
    r10 = _r("R10", "100k", "output bleed -- stops the DC block thumping on unplug")
    outp += r10[1]
    agnd += r10[2]
    # VFB is 0.765 V (LMR16006 datasheet SNVSA24, "voltage reference (FB pin)"), so for
    # 5 V the bottom leg is 100k x 0.765 / (5 - 0.765) = 18.06k; 18k2 gives 4.97 V. The
    # lever board runs the same part at 3.3 V with 100k / 30k1, which is the same
    # arithmetic -- worth saying out loud, because "set at the bench" is not a value and
    # a divider with no value is a converter with no output voltage.
    r11 = _r("R11", "100k", "buck feedback divider, top")
    # R2's LMR33630: VFB 1.0 V, so 100k / 24k9 is 5.02 V, as on the optical board's U13
    r12 = _r("R12", "18k2 1%" if REV == 1 else "24k9 1%", "buck feedback divider, bottom")
    v5_pre += r11[1]
    fb += r11[2], r12[1]
    bgnd += r12[2]

    # ── capacitors ───────────────────────────────────────────────────────────
    # ⚠ C1 IS A SAFETY PART, NOT A BYPASS -- R9/C1/D5 are the PHANTOM-POWER guard.
    # Reach a combo TRS/XLR input with phantom on and +48 V arrives through 6.81k
    # on the tip. C1 blocks the DC outright; 100 V is the RATING and not margin,
    # because it sits charged to 48 V for the duration of the fault. Oversized at
    # 2.2 uF so the signal swing ACROSS it stays small, which is what makes an X7R
    # part's voltage coefficient a non-issue rather than a distortion argument.
    # Roughly $0.05, and impossible to add later.
    c1 = _c("C1", "2.2uF/100V", "OUTPUT DC BLOCK -- the phantom guard, see above",
            "Capacitor_SMD:C_1210_3225Metric")
    blocked += c1[1]
    outp += c1[2]
    c2 = _c("C2", "10uF/50V", "24 V input bulk -- 1206 for the DC-bias derating",
            "Capacitor_SMD:C_1206_3216Metric")
    v24 += c2[1]
    bgnd += c2[2]
    c3 = _c("C3", "100nF/50V", "24 V input HF bypass")
    v24 += c3[1]
    bgnd += c3[2]
    if REV != 1:
        _c17 = _c("C17", "10uF/50V", "24 V input bulk, the buck cell's second",
                  "Capacitor_SMD:C_1206_3216Metric")
        v24 += _c17[1]
        bgnd += _c17[2]
        _c18 = _c("C18", "100nF/50V", "buck input HF bypass, pins 10 and 11")
        v24 += _c18[1]
        bgnd += _c18[2]
        _c63 = _c("C63", "1uF/25V", "buck VCC bypass")
        buck_vcc += _c63[1]
        bgnd += _c63[2]
    # 100 nF, not the 10 nF that stood here: SNVSA24's pin table and its application
    # circuit both ask for 0.1 uF between CB and SW
    c4 = _c("C4", "100nF" if REV == 1 else "100nF/50V", "buck bootstrap")
    boot += c4[1]
    sw += c4[2]
    for tag in ("C5", "C6") + (() if REV == 1 else ("C64",)):
        c = _c(tag, "22uF/16V", "5 V bulk, BUCK SIDE of the bead",
               "Capacitor_SMD:C_0805_2012Metric")
        v5_pre += c[1]
        bgnd += c[2]
    if REV != 1:
        _c65 = _c("C65", "100nF/50V", "buck output HF bypass")
        v5_pre += _c65[1]
        bgnd += _c65[2]
        _r2_ports(locals())
    # THE GROUND TIE (see the J6/J7 note): the one place PWR_GND and GND meet, beside C5,
    # where the buck's output current comes back.
    r60 = _r("R60", "0R", "ground tie, PWR_GND to GND -- the instrument's star point",
             "Resistor_SMD:R_0603_1608Metric")
    pgnd += r60[1]
    agnd += r60[2]
    for tag, val, net, ref, desc in (
            ("C7", "10uF", v5, agnd, "5 V bulk, board side of the bead"),
            ("C8", "100nF", v5, agnd, "5 V HF bypass"),
            ("C9", "10uF", v3v3, gnd, "3V3 bulk"),
            ("C10", "100nF", v3v3, gnd, "MCU bypass"),
            ("C11", "100nF", v3v3, gnd, "MCU bypass"),
            # U1 has five groups of supply pins (1; 13 + 17; 31 + 32; 50 + 51; 67 + 68) and
            # had two capacitors, the nearer of them 9 mm from any of the nine pins. One
            # per group now, each at its pins (see the placements).
            ("C51", "100nF", v3v3, gnd, "MCU bypass"),
            ("C52", "100nF", v3v3, gnd, "MCU bypass"),
            ("C53", "100nF", v3v3, gnd, "MCU bypass"),
            # Supply pins that had no capacitor of their own (quality A2, 2026-10-04): the
            # inlet ahead of the switch had none on its net at all, the LDO's input shared
            # an op-amp's 100 nF 5 mm away, and two op-amps borrowed a neighbour's.
            ("C55", "100nF/50V", v24_in, pgnd, "inlet HF bypass, ahead of the switch"),
            ("C56", "100nF/50V", v24, pgnd, "24 V HF bypass at J10"),
            ("C57", "100nF", v5, gnd, "VBUS bypass at J4"),
            ("C61", "100nF/50V", v24_opt, pgnd, "HF bypass at the J9 outlet, after the fuse"),
            ("C58", "1uF", v5, gnd, "LDO input -- AP2112 asks for 1 uF at IN"),
            ("C59", "100nF", v5, agnd, "U8 bypass"),
            ("C60", "100nF", v5, agnd, "U7 bypass"),
            ("C12", "100nF", v3v3, gnd, "hub bypass"),
            ("C13", "100nF", v5, agnd, "ADC analog bypass"),
            ("C14", "100nF", v3v3, agnd, "DAC AVDD bypass -- 3V3, never 5 V (abs max 3.9)")):
        fp = ("Capacitor_SMD:C_0805_2012Metric" if val == "10uF"
              else "Capacitor_SMD:C_0402_1005Metric")
        c = _c(tag, val, desc, fp)
        net += c[1]
        ref += c[2]
    # Y1 is a CL 12 pF part: 15 pF each side is 7.5 in series plus about 4.5 pF of pin
    # and track.
    # ⚠ Y2, THE HUB'S CRYSTAL, HAS NO CAPACITORS, AND MUST NOT (pre-order review,
    # 2026-10-06). The CH334 carries its own: WCH's CH334/CH335 datasheet V2.91, 6.1, the
    # note under the application circuit -- XI and XO have about 16 pF built in and the
    # crystal is to be fitted with no external capacitors; the reference circuits draw
    # none. C17 / C18 stood here at 15 pF and made each pin 31 pF: 15.5 in series plus
    # stray, 17 to 18 pF on a crystal cut for 12, pulling it low. 16 pF a side is 8 in
    # series plus about 4 of pin and track: 12.
    for tag, net in (("C15", osc_in), ("C16", osc_out)):
        c = _c(tag, "15pF", "crystal load")
        net += c[1]
        gnd += c[2]

    # ── the analog rewrite's parts (2026-09-21) ────────────────────────────────
    C0805 = "Capacitor_SMD:C_0805_2012Metric"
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
            ("C35", "1uF", v3v3, gnd, "hub V5", None),
            ("C36", "10uF", v3v3, gnd, "hub VDD33 bulk", C0805),
            # the buffers
            ("C37", "100nF C0G", pk_hot, pk_in, "pickup input coupling -- 1.6 Hz into R8's "
             "1M. C0G: a coupling cap in the coil's own path must not have a voltage "
             "coefficient", "Capacitor_SMD:C_1206_3216Metric"),
            # 10 uF, not 1 (pre-order review, 2026-10-06): 1 uF into 10 k is 16 Hz, which
            # is 0.26 dB down and 14 degrees of lead at the low C (65 Hz) on THIS throw only
            # -- the relay's other throw is the DAC, flat to DC, so switching sources moved
            # the bass. 1.6 Hz moves nothing audible, and a class-II part with almost no
            # signal across it has no voltage coefficient to distort with.
            ("C38", "10uF", pk_buf, direct, "direct-path coupling to the relay -- 1.6 Hz into "
             "R15's 10k, flat through the lowest string (C2, 65 Hz)", C0805),
            ("C39", "1uF", sel, u7_in, "output buffer input coupling (1.6 Hz into R16)", C0805),
            ("C40", "10uF", vmid, agnd, "VMID reservoir", C0805),
            # ── the RING leg ─────────────────────────────────────────
            ("C41", "2.2uF/100V", ring_blocked, ringp, "RING DC BLOCK -- C1's mirror, and a "
             "safety part for the same reason: 100 V is the RATING, because it sits charged "
             "to 48 V for the duration of a phantom fault",
             "Capacitor_SMD:C_1210_3225Metric"),
            ("C42", "1uF", ring_sel, ring_in, "ring path coupling, off K1 POLE B -- "
             "C39's mirror on the other pole", C0805),
            ("C43", "100nF", v5, agnd, "U9 bypass", None),
            ("C44", "100nF", v5, agnd, "U10 bypass -- the pot's supply is also the reference "
             "its wiper divides, so it gets its own", None),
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
             "more than a 5 V rail carries; ~3 Vpp after this"),
            ("R15", "10k", sel, agnd, "relay common to 0 V -- no DC step when it switches"),
            ("R16", "100k", u7_in, vmid, "output buffer bias to VMID"),
            ("R17", "100k", v5, vmid, "VMID divider, top"),
            ("R18", "100k", vmid, agnd, "VMID divider, bottom"),
            ("R19", "10k", ovcur, v3v3, "hub OVCUR# pulled inactive"),
            # ── the RING leg: every one of these is the mirror of a TIP part ─────────
            ("R20", "220R", ring_buf, ring_blocked, "ring output series -- R9's mirror, and "
             "the part that makes a TS PLUG SAFE: it shorts ring to sleeve, so this resistor "
             "is what the ring buffer drives in mode 1"),
            ("R21", "100k", ringp, agnd, "ring output bleed -- R10's mirror"),
            ("R22", "100k", ring_in, vmid, "ring buffer bias to VMID -- R16's mirror"),
            ("R23", "470R", proc_r, dac_r_filt, "DAC right output filter, with C45 -- R13's "
             "mirror. The right channel needs TI's filter for the same reason the left does"),
            ("R24", "10k", dac_r_filt, ring_att, "DAC right -6 dB with R25 -- R14's mirror. "
             "2.1 Vrms is more than a 5 V rail carries on EITHER channel"),
            ("R25", "10k", ring_att, agnd, "ring attenuator bottom -- R15's mirror, and it "
             "holds the node at 0 V so nothing steps when the DAC starts"),
            ("R26", "10k 0.1%", buf, inv_n, "inverter input -- 0.1% because this pair IS "
             "the balanced output's CMRR (1% would be ~34 dB, 0.1% ~54 dB)"),
            ("R27", "10k 0.1%", inv_n, inv_out, "inverter feedback -- the other half of "
             "that pair, and it must be the SAME tolerance and ideally the same reel"),
            ("R28", "10k", ring_sel, agnd, "pole B common to 0 V -- R15's mirror, so the "
             "ring throw makes no DC step either")):
        r = _r(tag, val, desc)
        a += r[1]
        b += r[2]


# ── the board ────────────────────────────────────────────────────────────────
# ⚠ THE OUTLINE IS AN OUTPUT and the MECHANICAL SIDE SHOULD BE BUILT TO IT, like
# the TRRS adapter. It lies FLAT in the bridge endplate's open -Y corner with the
# panel connectors along +X.
#
# ⚠ THE RESPIN GROWS IT IN X, NOT Y, AND THAT IS NOT A PREFERENCE. The board's -Y
# edge lands 3.67 mm off the chassis rail, so there is nothing to give in Y; the
# endplate corner is open about 100 mm in X. 52 -> 74 goes BACKWARDS into the bay,
# behind the panel face, where the new parts live. The panel connectors themselves
# did not move relative to each other.
#
# ⚠ TWO THINGS THE ENDPLATE HAS TO ABSORB, both for branner:
#   1. THE PANEL HOLES ARE NOT IN ONE ROW AT ONE HEIGHT. A TS jack's axis and a
#      USB-C's axis sit at different heights above the board they share, so the
#      holes differ in Z by that much. Their Y positions come from this board's
#      geometry, not from the old 18 mm pitch.
#   2. THERE ARE NOW TWO USB-A SHELLS ON THE -X EDGE (J2 to the Pi's gadget port,
#      J4 to the optical board) plus a USB-C (J3, hub upstream). Those face INTO
#      the instrument, not out the panel, and want cable room behind them.
# ── REV (2026-10-29). R1 IS THE COPPER IN HAND (ordered as of 1c4fd301, 2026-10-13) and stays
# buildable: OUTPUT_PANEL_REV=1 reproduces it exactly -- 66 deep, every part where it was,
# the R1 snapshot of the THRU pair. R2 (the default) is 10.0 shallower, lost off the +Y edge
# (lead + user, 2026-10-29: every side goes to its true limit; at motor standoff 7.5 the -Y
# rail is string 10's motor back - MOTOR_INSTALL_CLR, -105.05, and from rail + OP_PANEL_CLR to
# string 10's screw pulley flange less OP_PULLEY_CLR is 56.00 -- so this board must not be
# what sets it). The area comes back off the -X edge: GROW_X is 24 on R2 (see GROW_X).
# The -Y edge is the rail fit and keeps every part's distance to it; the parts that lived
# in the lost band move by R2_MOVES (authored frame), and the frame re-centres in y at the
# bottom of this file the same way GROW_X re-centred x.
REV = int(os.environ.get("OUTPUT_PANEL_REV", "2"))
assert REV in (1, 2), "OUTPUT_PANEL_REV is 1 (the board in hand) or 2"
BOARD_L_R1 = 66.0
BOARD_W, BOARD_L = 74.0, (BOARD_L_R1 if REV == 1 else 56.0)
SHRINK_Y = BOARD_L_R1 - BOARD_L         # 10 on R1; off the +Y edge on R2
# ── -X GROWTH (2026-09-30). The audio section ran out of room: twenty-one TRS/gain parts
# went in, every sweep ordering placed them legally, and every ordering left one part
# 5-9 mm from where it belongs. The +X edge IS the panel and cannot move, so the growth
# is -X, into the instrument's interior rather than at a wall.
#
# ⚠ MEASURED CLEAR BEFORE IT WAS APPLIED, by intersecting a 30 mm test prism in the
# board's own y/z band against every collect_components() solid: the ONLY two occupants
# are cables -- optical_cable_usb (3,246.9 mm3, starting AT the board edge) and wire_usb
# (102.9 mm3, 18.02 mm free). No plastic, no boards, no chassis structure in 30 mm. An
# earlier BOUNDING-BOX test told me nothing at all: it "found" chassis_0, the hollow
# shell the board sits INSIDE, so every clearance came out negative and it missed both
# real occupants. Probe the finished SOLID by intersection, never a bbox.
#
# ⚠⚠ THE BOARD STAYS SYMMETRIC ABOUT ITS OWN ORIGIN, AND THAT IS NOT A STYLE CHOICE --
# IT IS THE CONVENTION THIS PROJECT ALREADY SETTLED. layout.py's `_add_zone` builds each
# pour as a rectangle CENTRED ON THE ORIGIN out of `outline_mm`, so an asymmetric outline
# pours off-centre: at GROW_X = 12 the pour would overhang the +X edge by 6 mm (clipped,
# harmless) and stop 6 mm SHORT of the -X edge -- which is precisely where the USB block
# now lives and where its GND has to reach the plane. Tried it that way first, and the
# laid-out board said so out loud: `2 stitch via(s) landed where the plane is not ...
# 3.20 mm away`, up from none.
#   motor_ctrl hit this exact wall from the other side and wrote the answer down (see its
# BOARD_W note): "The frame had to shrink rather than the edge move: outline_mm is the
# POUR's layout region and it is centred on the origin, so an asymmetric board would pour
# off-centre. So BOARD_W drops 6.20 and all 64 placements moved +3.10 in x to re-centre --
# the parts did not move relative to each other or to the -X end, only the origin did."
# Same move here, mirrored: the origin shifts -GROW_X/2 with the laminate, so every
# placement gets +GROW_X/2 back. NOTHING is re-placed; the frame moved under it. That
# keeps the shared layout.py untouched, which matters -- eleven boards run through it.
#
# BOARD_W STAYS 74.0, as the PRE-GROWTH half-width datum: every placement below, and the
# panel expressions J5/J1/J6 (`BOARD_W / 2 + PANEL_OVERHANG`), are authored in the OLD
# frame and re-centred in one pass at the bottom of this dict. Read a coordinate here as
# "distance from the panel edge, as it always was".
# R2 grows a further 12 -X (2026-10-29): the board lost 10 of depth to the rail (REV), 860 mm2
# off a board already full, and the 30 mm -X of it is clear but for the J2/J3 leads, which
# ride that edge and move with it (probed on the build cache). Same re-centring as before.
GROW_X = 12.0 if REV == 1 else 24.0
# J10's pad row. -9.15 since it became a 6-way turned 180 (2026-10-04): the body now stands
# on the +Y side of its pads, and this is the y that puts its courtyard between C28 (moved
# 0.3 down for it) and D3 with 0.2 to spare on each side.
_J10_Y = -9.15
# R2 (56 deep): J1 has to drop under J5 and lands where J10 stood, so J10 moves 15.4 -X into
# the strip the pot network vacated. It moves HERE, not in R2_MOVES, because the declared
# 24 V copper below is built from its pads.
_J10_D = (0.0, 0.0) if REV == 1 else (-15.4, 0.4)
_J10_Y += _J10_D[1]
# The USB mouths stand PROUD of the -X edge rather than 0.5 mm inboard of it: a plug's
# overmold is wider than the shell and its lower half sits below the board top (USB-A axis
# 3.3 mm up, 8 mm overmold; USB-C worse at 1.63 mm up), so with the mouth inboard the
# overmold lands on 0.5 mm of laminate (5.6 mm3 measured against J4's cable). Overhanging
# the receptacle is the usual remedy. Pads stay well behind the edge: J2/J4 copper 8.38 mm,
# J3 1.34 mm.
USB_MOUTH_SHIFT = -1.0     # -1.0 inboard -> 0.5 proud. Routes clean ONLY with THRU/HUB_DN1 frozen (see the bottom of this file)
BOARD_W_GROWN = BOARD_W + GROW_X        # 98.0 -- the laminate that gets fabricated
# How far each panel connector's body front stands past the +X edge: the fit clearance
# between the board and the endplate's panel, plus the panel itself. src/electronics.py
# builds the panel to the same two numbers (OP_PANEL_CLR, OP_PANEL_T), and
# reads the placed board back from <board>.geom.json rather than trusting these.
PANEL_CLR, PANEL_T = 0.3, 1.6
PANEL_OVERHANG = PANEL_CLR + PANEL_T
_FRONT = {"J5": 13.40, "J1": 7.07, "J6": 6.80}
# J6's O12.9 NOSE stands 4.0 in front of its body; it is the nose, not the body, that
# reaches the panel face. And its axis: 16 mm of body has to clear J10 above it and keep
# its shell legs 0.3 off the board's -Y edge, which leaves about a millimetre of choice.
J6_NOSE, J6_Y = 4.0, -23.00
J1_SETBACK = 0.40
TS_CLAMP_T, TS_HEAD_T, TS_STUB = 4.0, 2.05, 3.0   # Neutrik: clamp 3.0..4.7; nut head; stub
TS_SHOULDER_DEPTH = TS_CLAMP_T + TS_HEAD_T         # 6.05: face -> jack shoulder

# THE MOUNTING EAR (user, 2026-09-21): "extend the PCB ... so we have room to put an M4 hole?
# Having the screw adjacent like you have now doesn't provide as strong of retention." Right --
# a head clamping the board round a hole holds it every way; a screw BESIDE the edge laps ~1 mm
# of it. The ear is a TAB off the -X edge at the -Y corner, where the side screw used to stand:
# the -X edge above it is where J2/J3/J4's mouths have to stay, so a tab costs nothing a wider
# board would. Bare laminate -- the pours cover only the outline_mm LAYOUT REGION -- so nothing
# is under the head. Same ear and hole as the CAN tee's (can_tee.EAR_*).
EAR_W, EAR_H = 9.5, 8.7
EAR_HOLE_D = 4.5                                   # M4 clearance
_EAR_X0 = -BOARD_W_GROWN / 2 - EAR_W
_EAR_Y1 = -BOARD_L / 2 + EAR_H
EAR_HOLE_XY = (_EAR_X0 + EAR_W / 2, -BOARD_L / 2 + EAR_H / 2)

BOARD_NOTES = {
    # HOW THE BOARD IS HELD (quality A35, owner 2026-12-03): plastic first, then a neighbouring part
    # with its own screws, then one screw through the board.
    "mounting": {
        "retired": (
                    "R1, ordered: the v1 output panel. Not in the v2 instrument -- the brain board "
                    "replaced it. It was held by one M4 through its ear"),
    },
    "outline_mm": (BOARD_W_GROWN, BOARD_L),
    "outline_poly": [(_EAR_X0, -BOARD_L / 2), (BOARD_W_GROWN / 2, -BOARD_L / 2),
                     (BOARD_W_GROWN / 2, BOARD_L / 2), (-BOARD_W_GROWN / 2, BOARD_L / 2),
                     (-BOARD_W_GROWN / 2, _EAR_Y1), (_EAR_X0, _EAR_Y1)],
    "cutouts": [{"xy": EAR_HOLE_XY, "d": EAR_HOLE_D}],
    "mounting_hole_xy": EAR_HOLE_XY,
    # the ear moved the router's first-pass choices and BOOT0 (a one-resistor strap across
    # the digital block) came back unrouted at the default pass count; more passes let the
    # optimiser rip up and re-lay rather than freeze the early mess (route.py PASSES note)
    "router_passes": 20 if REV == 1 else 12,   # R2: the kept route is a 12-pass one. 40 was tried with the USB-C sockets (2026-10-02): no better, see close_last.py
    # THE HUB'S THREE PAIRS ARE LAID AS PAIRS (2026-09-21). With the CH334F's real pinout the
    # upstream and downstream pins sit on different faces of the package than the invented
    # one put them, and freerouting -- which has no notion of a pair -- came back with
    # HUB_UP split across layers and HUB_DN1 12 mm skewed and split too (fab.py's budgets).
    # layout._diff_pairs routes each one off a single centreline, the optical board's USB
    # way, and freezes it before the router runs. THRU (J1 -> J2) routes clean as it is.
    # (HUB_UP stays with the router: J3 stands at 270 deg, its A/B pad rows run along Y,
    #  and _diff_pairs' flip-merge only handles rows along X. It routed as a pair before.)
    # (HUB_DN1 stays with the router too: _diff_pairs cannot fan a coupled pair out of the
    #  MCU's 0.4 mm-pitch QFN -- it reports an ESCAPE failure, a placement limit of the
    #  routine. With U4 turned to face U1 and the SWD pads moved off the MCU's top edge, the
    #  router has a direct corridor for it.)
    # ⚠ HUB_DN2 IS WITH THE ROUTER TOO SINCE J4 BECAME A USB-C (2026-10-02). It was the one
    # pair _diff_pairs could lay, because a USB-A's four pads sit in one row; a USB-C at
    # 270 deg has the same A/B rows along Y that stop it at J3, and it reports the same
    # ESCAPE failure ("no clear path U4->J4"). verify.py is what says whether the router
    # kept the two conductors together.
    "diff_pairs": [],
    # ⚠ U1.27 GETS AN ESCAPE VIA, AND THE MEASUREMENT SAYS WHY. JACK_MODE was the one net
    # the router left unconnected after the TRS parts went in, and it could not be repaired
    # afterwards either -- maze3d found no path at 0.127 mm on any of three layers at any
    # reach. The reason is not the 22 mm span, it is the FIRST 0.2 mm: a flood from that pad
    # across F.Cu reaches ONE CELL. The pad is walled in by its own neighbours' escapes.
    # But the same neighbourhood on B.Cu has 277 free cells of 289, and In2 has 193. So the
    # copper is not missing, it is on the wrong layer, and what the net needs is to leave
    # F.Cu at the pad rather than to travel on it.
    # ⚠ A POST-ROUTE REPAIR CANNOT DO THIS, which is the general lesson and not a quirk of
    # this net: a repair may not drop a via inside a 0.4 mm pad field, so it can only ever
    # work with the layer the pad is already on. Escaping a fine-pitch QFN is a PLACEMENT-time
    # move. The router escapes the other twenty-four signals here happily because it does it
    # before any of this copper exists.
    # ⚠ AND THIS IS THE OPPOSITE CONCLUSION TO THE OPTICAL BOARD, DELIBERATELY. There,
    # escape vias made the PHY edge monotonically worse (2 -> 3 -> 5 unconnected) and were
    # reverted. The difference is that those were added on a hypothesis about congestion;
    # this one is aimed at a pad whose F.Cu reachable set was MEASURED at one cell.
    # ⚠ TRIED AND REVERTED: ESCAPE VIAS ON 61/62, HUB_DN1's PAIR. With 27 escaped the
    # pair came back beautifully length-matched -- 11.0 and 11.1 mm, 0.15 mm of skew against
    # an 8.30 budget, where before it was 13.87 -- but still on different layer sets, DP on
    # B.Cu and DM on In2.Cu. Escaping both looked like the same medicine, and each half
    # already carries a via so it would have added no discontinuity.
    # It was MEASURED BEFORE ROUTING RATHER THAN AFTER, and that is what killed it: the two
    # vias land at 1.612 mm and 0.912 mm from their pads -- same direction, but 0.70 mm of
    # STAGGER. The escape's radial search finds each pad's first free position independently
    # and has no notion that these two belong to each other. A staggered pair of vias on a
    # 480 Mbps pair is a mode-conversion fault, which is a worse thing to own than the layer
    # split it was meant to fix. Cost: one layout run, no route.
    # ⚠⚠ AND THE NOTE THAT USED TO SIT HERE WAS WRONG, WHICH MATTERS MORE THAN THE
    # EXPERIMENT. It said "the mechanism is escape_runs, not pin_escapes -- it takes the
    # whole escape at coordinates chosen TOGETHER". It does not. Reading layout.py: the via
    # position is SEARCHED by the escape routine, and escape_runs only lays a run FROM the
    # via that search chose. layout.py says so in as many words, and says hard-coding a via
    # position in the board notes was tried and rejected -- "a hard-coded escape position
    # goes stale the moment any placement moves -- it already did once, leaving stubs at
    # angles through paths nobody had checked". So the correction is not a detail: a reader
    # following the old note would have reached for a mechanism that does not exist.
    # ⚠ AND THE REJECTION ITSELF WAS REASONED RATHER THAN MEASURED. 0.70 mm of via
    # stagger is ~4.7 ps against a 2,080 ps bit -- 0.2% -- while the layer split it would be
    # fixing is a CONTINUOUS impedance mismatch over the whole 11 mm run, because B.Cu and
    # In2.Cu sit at different distances from the In1 reference plane. Calling the small
    # continuous fault the lesser one needed a number and did not have one.
    # ✅ TESTED AND REVERTED: ESCAPE VIAS ON 61/62, AND THE TEST WAS WORTH RUNNING.
    # The previous note rejected this on 0.70 mm of via stagger without comparing it to what
    # it fixes; the route settles it, and it settles MORE than was asked:
    #   HUB_DN1 layer split  FIXED -- it came back ok on skew AND on layer set
    #   a SHORT              NEW   -- DP's 1.612 mm stub runs into DM's via on F.Cu. That is
    #                               the 0.70 mm asymmetry, cashed as a DRC violation rather
    #                               than as the theory it was
    #   THRU                 BROKE -- the layer split MOVED to a pair that was fine before
    # ⚠ AND THAT LAST LINE IS THE REAL FINDING. Fixing one pair's layer set pushed the
    # fault onto another, which says the split is not a property of HUB_DN1 at all -- it is
    # CONTENTION for a scarce inner lane. Four pairs want In2.Cu and the board has room for
    # three, so whichever pair is helped, another is displaced. No amount of per-pair
    # escaping fixes a shortage; that is a placement or a layer-count question.
    # Board to beat remains output_panel.best-0-0.kicad_pcb: 0 unconnected, 0 violations,
    # one layer-set problem -- which is strictly better than 1 unconnected, 1 violation and
    # one layer-set problem somewhere else.
    # U1.26 (POT_SDI) joined 2026-10-02: with the USB-C sockets the router laid +3V3 across the
    # inner side of this pad row and vias for 25 and 27 across the outer, and left 26 boxed in
    # on F.Cu through three rounds. Same fault as 27, same medicine.
    # (2026-10-04: none now. With U1 turned, 26 and 27 face east into open board, and the
    #  two escapes -- adjacent pins, both sent the same way -- landed one on the other.)
    "pin_escapes": (),   # was ("U1.27", "U1.26");   # U1.7 (NRST) was tried too: it closed NRST and opened OSC_IN, its neighbour
    "diff_pair_inner": "In2.Cu",
    "layers": 4,
    "thickness_mm": 1.6,
    # FOUR LAYERS because this board carries an audio output stage and THREE USB
    # pairs over the same copper -- two of them at 480 Mbps after the respin. In1.Cu
    # is an UNBROKEN ground plane under all of it: it is what gives the analog side
    # a quiet reference and the USB pairs a defined impedance, and neither is
    # negotiable on a board whose whole job is the signal a listener actually hears.
    # B.Cu pours the same net rather than a second one -- see the one-ground note in
    # output_panel() for why that stopped being a split.
    "zones": [("GND", "In1.Cu", 0.3), ("GND", "B.Cu", 0.3)],
    # ⚠ THE 24 V RAILS ARE NOT SIGNAL NETS AND WERE BEING DRAWN AS IF THEY WERE. At the
    # board default of 0.25 mm they carry 0.88 A of 1 oz outer copper (IPC-2221, 10 C
    # rise) while the bus budget is under 5 A -- the cable and the connector contacts were
    # both sized for that figure and audited, and the traces between them never were.
    # 0.5 mm takes them to 1.45 A, which is as far as a blanket width can go here: these
    # nets land on 0402 decoupling parts whose pads are 0.6 mm, and freerouting does not
    # neck down into a land.
    #
    # ⚠ THE 0.5 mm FIGURE READ 1.6 A UNTIL IT WAS RECOMPUTED, AND 1.6 WAS NEVER COMPUTED.
    # The 0.88 and the 2.8 both come straight out of IPC-2221; the middle number looks
    # like 0.88 rounded up by eye. It scales as area^0.725, not linearly, so doubling the
    # width buys 1.65x and not 2x: 0.88 * 2**0.725 = 1.45. Recorded because it is the
    # only one of the three that was a guess wearing the same units as the other two.
    # Reproduce any of them with, external copper and a 10 C rise:
    #     I = 0.048 * dT**0.44 * (w_mm/0.0254 * 1.378*oz)**0.725     # w in mil, t in mil
    # -> 0.25 mm 0.88 A, 0.5 mm 1.45 A, 2.0 mm 3.95 A, 2.8 mm 5.05 A.
    # ⚠ SO THIS IS AN IMPROVEMENT AND NOT THE FIX. The J6 -> J7 pass-through still carries
    # the fleet's whole <5 A and wants about 2.8 mm at a 10 C rise, or 1.8 mm if a 20 C
    # rise is accepted. That is deliberate trunk copper, not a netclass number.
    # (2026-10-01: THAT TRUNK COPPER NOW EXISTS -- "THE 24 V POWER PATH, DECLARED AND SIZED"
    #  at the bottom of this file, 2.0 mm with the rails on a layer each. The netclass
    #  width below is what the router uses for the BRANCHES: the buck's input and D6.)
    "net_widths": {"+24V": 0.5, "PWR_GND": 0.5, "+24V_IN": 0.5, "+24V_OPT": 0.5},
    # ⚠ THE TRUNK NEEDS DELIBERATE COPPER AND ONE LAYER CANNOT CARRY IT -- THE RAILS ARE
    # INTERLEAVED ON THE CONNECTOR. J6 -> J7 passes the fleet's whole <5 A and wants about
    # 2.8 mm at a 10 C rise; 0.5 mm of netclass is 1.45 A. Tried it: 2.0 mm lanes on B.Cu,
    # which is empty across this whole region (zero tracks in x 95..135, y 112..132), with
    # +24V at y = 121 and PWR_GND at y = 124, tapping down to the through-hole pads.
    #
    # It took the board from 2 unconnected to 4, and the reason is in the pinout. Both
    # outlets are wired PWR_GND, +24V, +24V, PWR_GND -- the rails doubled for contact
    # rating, which puts the +24V pads BETWEEN the PWR_GND pads. Two lanes on one layer
    # cannot both reach their own pads: whichever lane is farther from the row has to
    # cross the nearer one to tap down, and on a single layer that is a short. Mirroring
    # the lanes just moves the crossing to the other rail. The trunk that did get laid
    # joined J7 to J6 and stranded J9 and J6's remaining contacts instead.
    #
    # Three ways out, none of them a routing change, all of them a decision:
    #   * split the rails across layers -- +24V on B.Cu, PWR_GND on In2.Cu. They never
    #     meet and the through-hole pads join them. But 0.5 oz inner copper at 2 mm is
    #     about 1.1 A, so the RETURN would be the weak link instead of the feed.
    #   * pour PWR_GND on In2.Cu over the connector row. Area beats width for a return,
    #     and it is the normal answer -- but the router uses In2.Cu on this board, so the
    #     pour has to be bounded rather than board-wide.
    #   * group the rails in the pinout: PWR_GND, PWR_GND, +24V, +24V instead of
    #     interleaved. Then two lanes separate cleanly on one layer.
    #     ⚠ TRIED 2026-09-18 ACROSS THE WHOLE FLEET AND IT IS WORSE ON EVERY BOARD. All
    #     five doubled-rail connectors were regrouped at once -- this board's J7 and J9,
    #     optical's J2, motor_ctrl's J3 and its J5 5 V feed -- because a half-applied
    #     convention builds one cable wrong. Measured:
    #         output_panel  2 -> 3 unconnected
    #         optical       1 -> 2
    #         motor_ctrl    0 -> 1   (it lost a finished board)
    #     Reverted. The interleaved order is not an accident to be tidied: GND on the
    #     outside puts a return either side of the pair, which is what the pour and the
    #     escape both want, and grouping forces each rail to reach one side only. The
    #     argument in this note is still correct about the CROSSING and wrong about what
    #     it costs to remove it.
    #
    # Left undone deliberately: the board is better at 2 unconnected with 0.5 mm rails
    # than at 4 with a trunk that strands two connectors.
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
    # ⚠ THIS BOARD DECLARED NO MATCHED GROUPS AT ALL, and it carries FOUR USB 2.0
    # high-speed pairs. verify.py exists for exactly the failure that leaves: "a router
    # can produce a DRC-perfect board on which the USB pair is split across two layers
    # and takes two unrelated paths, and nothing in the pipeline would notice". Nothing
    # in the pipeline was noticing here, on the board that is the instrument's USB hub.
    #
    # One group per pair -- skew is intra-pair, so lumping all eight nets into one group
    # would measure the distance between unrelated ports.
    #
    # ⚠ 8.3 mm IS DERIVED, AND IT IS A RELAXATION OF THE NUMBER THIS STARTED WITH.
    # The first version copied the optical board's 2.5 mm, and THRU failed it at 2.98 --
    # at which point the number had to be defended rather than enforced, because 2.5 does
    # not follow from anything. Neither board's note ever derived it; both argue that at
    # 480 Mbps "skew has room" and that PAIRNESS is the real constraint, which is an
    # argument for a LOOSE budget and then writes a tight one.
    #
    # Two independent bases, and they agree:
    #   * USB 2.0 spec gives the HS driver a 500 ps MINIMUM rise time, and the standard
    #     SI criterion is to hold intra-pair skew under 10 % of the rise time to limit
    #     differential-to-common mode conversion. 50 ps.
    #   * USB-IF budgets ~100 ps of intra-pair skew for a cable assembly; half of that
    #     for the board is 50 ps.
    # At 6.0 ps/mm in FR4 -- the same figure the ULPI budget uses -- that is 8.3 mm.
    #
    # This is NOT fitted to the board: both bases are computed from the standard with no
    # reference to what this board measures, and they land on the same number. Measured,
    # the worst pair is THRU at 2.98 mm = 17.9 ps = 3.6 % of the rise time. Same move the
    # ULPI budget made when it went 12 -> 80 mm: an undefended limit replaced by a
    # derived one, in the direction the evidence pointed.
    "match": [
        {"name": "HUB_UP", "max_skew_mm": 8.3, "same_layer": True, "max_vias": 2,
         "nets": ["HUB_UP_DP", "HUB_UP_DM"],
         "why": "USB 2.0 high speed, hub upstream -- the whole board's traffic to the Pi. 480 Mbps is 2,080 ps a bit, so skew has "
                "room; what has to hold is that the two stay a PAIR on the same "
                "layers -- differential impedance is a property of the two "
                "conductors' geometry relative to each other, and a layer split "
                "destroys it -- and that neither collects vias, each being an "
                "impedance discontinuity."},
        # same_layer is OFF for this one pair, and the reason is geometry, not convenience:
        # the hub and the MCU order DM/DP oppositely, so one conductor has to pass under the
        # other. The copper is drawn by hand (bottom of this file): DM on F.Cu throughout,
        # DP under it for 2.9 mm of B.Cu, the whole pair about 7 mm long. Making DM dip to
        # B.Cu as well, only to make the two layer sets read the same, would add two vias.
        {"name": "HUB_DN1", "max_skew_mm": 8.3, "same_layer": False, "max_vias": 2,
         "nets": ["HUB_DN1_DP", "HUB_DN1_DM"],
         "why": "USB 2.0 high speed, hub downstream port 1. 480 Mbps is 2,080 ps a bit, so skew has "
                "room; what has to hold is that the two stay together and that neither "
                "collects vias beyond the one crossover the pin order forces, each being "
                "an impedance discontinuity."},
        {"name": "HUB_DN2", "max_skew_mm": 8.3, "same_layer": True, "max_vias": 2,
         "nets": ["HUB_DN2_DP", "HUB_DN2_DM"],
         "why": "USB 2.0 high speed, hub downstream port 2. 480 Mbps is 2,080 ps a bit, so skew has "
                "room; what has to hold is that the two stay a PAIR on the same "
                "layers -- differential impedance is a property of the two "
                "conductors' geometry relative to each other, and a layer split "
                "destroys it -- and that neither collects vias, each being an "
                "impedance discontinuity."},
        {"name": "THRU", "max_skew_mm": 8.3, "same_layer": True, "max_vias": 2,
         "nets": ["THRU_DP", "THRU_DM"],
         "why": "USB 2.0 high speed, front-panel pass-through. 480 Mbps is 2,080 ps a bit, so skew has "
                "room; what has to hold is that the two stay a PAIR on the same "
                "layers -- differential impedance is a property of the two "
                "conductors' geometry relative to each other, and a layer split "
                "destroys it -- and that neither collects vias, each being an "
                "impedance discontinuity."},
    ],
    "plane_layers": ("In1.Cu",),
    # ⚠ NO track_mm HERE: 0.15 was TESTED AND CHANGED NOTHING -- 2 unconnected either
    # way. This board has a 0.4 mm pitch MCU like lever_sensor, where narrowing fixed
    # three nets, so it was worth trying; the two failures here are not escape failures.
    # A narrower track is slightly less robust to etch variation, so it does not stay for
    # a benefit it did not deliver.
    # ⚠ AND A PLANE NEEDS STITCHING TO IT. Declaring In1 a plane is only half the
    # job: it stops the router carrying ground THROUGH the plane, and then nothing
    # connects the ground pads TO it. Declared alone it stranded six GND pads on this
    # board -- the pour reaches them, but a pour is what routing can orphan, which is
    # the whole reason the plane is there. Every GND pad gets its own via down.
    # ⚠ THE SEVERED 24 V BUS, CLOSED AS A POST-ROUTE REPAIR. Both power rails break in
    # the -Y connector row and three attempts to fix it as a ROUTING problem all failed:
    # re-ordering J7 and J9 inside the row changed nothing, a 2.0 mm B.Cu lane under it
    # went 2 unconnected to 4, and shrinking J9 to a 2-way freed 5 mm of row and closed
    # +24V for one build only. The row is full; re-ordering a full row does not empty it.
    #
    # Measured against every obstacle class on the ROUTED board (elec/repair_search.py):
    # PWR_GND's two ends see each other directly at 0.5 mm wide, and +24V needs one step
    # out of the row -- 1.50 mm to y -29.50 -- to get past what sits between J7 and J9.
    # Both at 0.5 mm, the width these rails already carry (1.45 A of 1 oz outer copper),
    # not the 0.25 signal default.
    #
    # Applied AFTER routing, like optical's MID detour, so the other 43 nets never plan
    # around them. Pinned to THIS routing: re-run repair_search after any netlist change.
    # THE HUB'S BELLY VIA, placed by hand: U4.25 is a stitch exception (the DN2 pair runs
    # under the package on In2, and the automatic belly via landed on it) but a QFN belly is
    # walled in by its own pins, so the pour cannot reach it either -- it came back
    # UNCONNECTED. This via sits in the pad's north half, 0.7 clear of DM on In2 at y -8.41.
    # The pair is laid deterministically by _diff_pairs, so this does not drift with the
    # router the way the repairs below do.
    # ⚠⚠ BUT IT WAS A *REPAIR* VIA, LAID AFTER ROUTING, AND THAT IS NOT THE SAME THING AS
    # NOT DRIFTING. The 0.7 mm above was checked against DM on In2 only -- and a through
    # via is on EVERY layer, while B.Cu under the QFN is open ground to a router that does
    # not know the via is coming. It held on one route by luck. On 2026-09-30 a one-diode
    # move elsewhere re-rolled the router, a +3V3 B.Cu track ran through this spot, and the
    # via was stamped onto it afterwards: a dead short across the hub's supply, reported
    # as "shorting_items" with nothing near the part that had actually moved.
    # So it is DECLARED copper now ("vias", layout.py), laid before the searches and the
    # router like the 101 GND stitches beside it, which the router has always routed
    # around. Same point, same size; the only change is that the router can see it.
    "vias": [("GND", -15.500, -7.300)],
    # (V5_PRE's hop to C5 was repaired here for one route. With the 24 V path declared the
    #  router closes it itself -- 0.18 mm from where the repair via stood, so the two holes
    #  overlapped. Gone; the list is kept because the re-centring pass reads it.)
    "repair_vias": [],
    # WHAT EACH OF THE THREE IDENTICAL USB-C SOCKETS IS (bring-up review, 2026-10-07):
    # they stand 16 mm apart in one column and nothing told them apart but J2 / J3 / J4.
    # Only the optical board may go on J4 -- it is a 5 V feed, not a port. Sites are the
    # free strip just south of each socket, in the board file's mm (kicad_silk silk_words).
    "silk_words": [("J2 PI USB-C", 71.5, 81.9, "front"),
                   ("J3 HUB UP", 71.5, 97.9, "front"),
                   ("J4 OPTICAL 5V", 72.5, 102.9, "front")],
    "repair_tracks": [
        # (the PWR_GND hop that stood first here is gone: since the mounting ear the router
        #  closes PWR_GND on its own, and the pinned copy crossed its V5_PRE, 2026-09-21)
        # (THE 24 V BUS IS NOT HERE ANY MORE. The J7 -> J9 hop and the inlet's own runs were
        #  0.5 mm post-route repairs; the whole power path is DECLARED copper now, sized for
        #  the supply -- see the bottom of this file.)
        # PB2 (BOOT1, pin 28) onto JACK_MODE, whose track passes 1 mm east of the pad on
        # its way out of pin 27: from the pad's centre straight east into that track.
        # 0.20 mm from pin 29's pad and 0.31 from POT_SDI, measured on the routed board.
        # ⚠ LAID ON THE KEPT BOARD BY HAND-RUN SCRIPT, 2026-10-07, AND DECLARED HERE SO
        # THE NEXT ROUTE CARRIES IT. It is pinned to this routing: if JACK_MODE leaves
        # pin 27 another way after a re-route, the east end hangs and DRC says so.
        # (2026-10-08: GONE. The board was re-routed for the AD8402 and pin 28 is an
        #  ordinary node of JACK_MODE, so the router joins it; the pinned track would
        #  have been pinned to a routing that no longer exists.)
    ],
    "stitch_nets": ("GND",),
    # ⚠ THE USB SHIELD TABS REACH THE PLANE THROUGH THEIR OWN BARRELS. J2.SH and J4.SH
    # are the shells' through-hole mounting tabs: big PTH pads whose plated barrel already
    # passes every layer, so a stitching via beside them adds copper that connects
    # nothing new. They used to be stitched via-in-pad -- a via dropped at the pad centre,
    # straight into the pad's own hole, which DRC reports as holes_co_located and grades
    # a WARNING, so it sat unnoticed behind a "0 violations" summary.
    #
    # With via-in-pad correctly refused for through-hole pads, these two have no room
    # BESIDE them either, and layout stopped the build rather than leave them unstitched.
    # That stop is right in general (an SMD pad on the pour alone can be orphaned by
    # routing) and wrong for these two specifically, which is exactly what this list is
    # for: a pad that really can live without a via, named with the reason.
    # U4.25 is the hub's exposed pad: the DN2 pair is pre-laid on In2 straight under the
    # package toward J4, and a through via at the pad's centre lands on it. The hub draws
    # ~50 mA and its pad reaches ground through the F.Cu pour it sits in; nothing here
    # needs that via, and the pair does.
    "stitch_exceptions": ("J2.SH", "J4.SH", "U4.25") + (() if REV == 1 else BC.STITCH_EXCEPTIONS + ("J8.1", "U15.2", "C71.2", "D2.2", "D3.2", "U16.2", "U16.7", "U13.10", "U13.11")),
    # ⚠ NO local_nets HERE EITHER, AND NOW THERE IS A PATTERN. Measured on three
    # boards: it takes lever_sensor from 4 unconnected to 7, this board from 2 to 5, and
    # the optical board from 26 to 12. Pre-laying copper is not a general improvement --
    # it is a trade, and what it trades is the router's freedom for determinism.
    #
    # That trade pays when the router is losing anyway. Optical is 153 parts with twenty
    # identical feedback clusters in a 13.6 mm strip; the pattern is real and the search
    # is drowning. This board is 58 parts with room, and the router was two connections
    # short -- taking its freedom away to save it work it did not need saving from costs
    # three more.
    #
    # Keep the numbers rather than the rule: re-measure if either board gains a row.
    # THE FLOORPLAN IS THREE BANDS, which is the whole noise argument made
    # geometric: the 24 V island and its switcher in the -Y corner, the digital
    # block across the middle, and the ANALOG CHAIN along +Y as far from the
    # switching node as 66 mm allows.
    "placements": {
        # +X, THE PANEL FACE. Each connector's BODY FRONT overhangs the board edge by
        # PANEL_OVERHANG, so it passes through the endplate's panel and finishes FLUSH
        # with the instrument's face -- which is where a player's plug has to meet it.
        #
        # ⚠ THIS USED TO SAY "all three flush to the edge", AND IT WAS THE COURTYARDS THAT
        # WERE FLUSH. A courtyard is the keep-out, not the part: it is bigger than the body,
        # so both bodies stopped 0.54 mm SHORT of the edge, behind a 4 mm wall, ~4.8 mm
        # inside the instrument. And J6 was at 0 degrees, where this footprint's mouth
        # (its local +Y) points along the board at the chassis rail -- a panel inlet no
        # hole in the panel could ever reach. Every check agreed with it, because every
        # check compared a copy of these numbers to these numbers.
        #
        # _FRONT is the body front ahead of the pad-centroid anchor, MEASURED off the
        # routed board's F.Fab. (J6 is the Kycon power jack now: its F.Fab is the BODY, whose
        # front is 6.80 ahead of the centroid of its eleven pads, and the nose is 4.0 more.)
        # ...AND J5 IS THE EXCEPTION THE OTHER WAY, set so its PLUG meets the face level with
        # the other two (user: "all at the same installation x value"). The NMJ4HCD2 is a
        # REAR-PANEL-MOUNT jack (Neutrik ST-NMJ4HCD2 + its STEP, read 2026-09-21): a 3.0 mm
        # O11.4 stub in front of the shoulder locates in the panel's O11.4 hole, and a
        # separate nose nut -- 2.05 hex head (A/F 11) on a 3.74 shank -- screws into the jack
        # and clamps the panel against the shoulder. The clamped thickness has to be 3.0..4.7
        # (the drawing's three 1.2 washers build thin panels up to it). So the endplate
        # thickens to a 4.0 clamp around this jack and counterbores the face 2.05 for the
        # nut's head: the head's front -- where a plug seats -- finishes flush. That puts the
        # SHOULDER TS_SHOULDER_DEPTH (6.05) behind the face; _FRONT["J5"] is to the F.Fab
        # front, which is the stub's tip, 3.0 ahead of the shoulder.
        "J5": (BOARD_W / 2 + PANEL_OVERHANG - TS_SHOULDER_DEPTH + TS_STUB
               - _FRONT["J5"], 21.50, 0.0),                                    # 1/4 in jack
        # ...EXCEPT J1, WHICH CANNOT GO AS FAR. Its front shell legs are plated oval pads
        # 1.60 long in X, and at the full overhang their far end crossed the board edge
        # (DRC: 0.000 against the 0.3 copper-to-edge rule -- a plated barrel the router
        # would cut in half). J1_SETBACK is what buys the 0.3: the USB-C finishes that far
        # behind the panel face, and the endplate opens an OVERMOLD-sized window for it so
        # a plug still seats fully (see electronics.OP_PANEL).
        "J1": (BOARD_W / 2 + PANEL_OVERHANG - J1_SETBACK - _FRONT["J1"], 4.00, 90.0),
        "J6": (BOARD_W / 2 + PANEL_OVERHANG - J6_NOSE - _FRONT["J6"], J6_Y, 90.0),  # 24 V inlet
        # -X, FACING INTO THE INSTRUMENT.
        # ⚠ 270, NOT 180, AND THE DIFFERENCE IS NOT COSMETIC. This footprint's
        # courtyard runs -12.68..+3.90 in Y about the pad centroid, so its MOUTH is
        # the -Y face; at 180 the shell points +Y -- along the board, opening onto
        # the pickup terminals -- while still measuring flush against the -X edge.
        # place_check passes either way (the rotated courtyard lands in free space
        # both times), so nothing catches it but reading the offset. 270 turns the
        # mouth out through the -X edge, which is what these three are for.
        "J2": (-29.44 - GROW_X + USB_MOUTH_SHIFT, 24.00, 270.0),   # -> the Pi's gadget port
        "J3": (-29.44 - GROW_X + USB_MOUTH_SHIFT, 8.00, 270.0),    # hub upstream -> a Pi host port
        "J4": (-29.44 - GROW_X + USB_MOUTH_SHIFT, -8.00, 270.0),   # hub downstream -> the optical board
        # J4's two CC pull-ups, in the board the USB-A shell used to cover
        "R29": (-35.50, -5.50, 0.0),
        "R30": (-35.50, -10.50, 0.0),
        # +Y BAND: THE ANALOG CHAIN. It is up here because the switcher is down
        # there -- 50 mm of board between a 24 V switching node and a magnetic
        # pickup's preamp is the cheapest noise measure available.
        "J8": (-13.50, 28.00, 0.0),     # pickup screw terminals
        "U8": (-4.50, 29.00, 0.0),      # pickup buffer, right at the terminals
        "R8": (-3.20, 24.90, 0.0),
        "U2": (2.50, 29.00, 0.0),       # ADC
        # the ADC's supports fill the strip under it that the DAC vacated (2026-09-21)
        # the row sits 1.8 mm further west than it did: U2's supply pins are the top of its
        # WEST column, and at 4.40 the VDD capacitor was 5.7 mm from its pin
        "C19": (-0.90, 32.35, 180.0),   # VREF 0.1, 1.4 mm above pin 1 (it was 5.7 mm below)
        "C13": (-1.25, 25.30, 0.0),     # VCC 0.1
        "C22": (0.67, 25.30, 0.0),      # VDD 0.1
        "C59": (-3.60, 31.50, 180.0),   # U8's own, above its V+ pin
        "C20": (-0.40, 22.90, 0.0),      # VREF 10u
        "C21": (3.10, 22.90, 0.0),      # VCC 10u
        "C23": (6.60, 22.90, 0.0),      # VDD 10u
        "C24": (7.60, 29.00, 90.0),     # input coupling, beside VINL/VINR
        "C37": (-6.20, 23.30, 90.0),    # pickup coupling (C0G 1206), J8 -> U8
        "C38": (-4.60, 19.80, 0.0),     # direct-path coupling to the relay
        # THE DAC MOVES to the clear block south of the MCU, with room for the ten parts
        # PCM5102A's Figure 33 hangs on it. (At (15, 0) it sat across the panel
        # pass-through's corridor and THRU came back 13 mm skewed and split.)
        "U3": (16.00, -16.30, 0.0),
        "C26": (11.00, -12.40, 0.0),       # CPVDD 0.1
        "C32": (8.60, -14.30, 0.0),       # charge-pump flying 2.2u
        "C33": (8.60, -16.40, 0.0),       # VNEG 2.2u
        "C25": (7.40, -18.60, 0.0),      # AVDD 10u
        "C14": (10.60, -18.20, 180.0),    # AVDD 0.1 -- its 3V3 pad TOWARD pin 8 (turned away, it was walled in and left open)
        "R13": (10.60, -19.40, 180.0),    # output filter 470R, its DAC_FILT land over C34's
        "C34": (10.60, -20.60, 0.0),      # output filter 2.2nF
        "R14": (8.60, -20.60, 0.0),      # -6 dB
        # (C28, C30 and C31 moved 2026-10-01: the Kycon inlet's body is 16 wide where the
        #  barrel jack's was 9, and its corner and one shell leg landed on all three.)
        "C28": (21.00, -12.80, 0.0),      # DVDD 0.1
        "C30": (21.00, -14.00, 0.0),      # LDOO 0.1
        "C27": (13.60, -21.40, 0.0),     # CPVDD 10u
        "C29": (17.20, -21.40, 0.0),     # DVDD 10u
        "C31": (20.25, -20.50, 180.0),   # LDOO 10u, an 0402 under the DAC's last pin
        "K1": (-13.00, 15.00, 0.0),
        "Q1": (-4.00, 15.00, 0.0),
        "R5": (-4.00, 12.00, 0.0),
        "R36": (-6.60, 12.00, 0.0),
        "R37": (1.20, -9.60, 0.0),      # at U1's east side, where JACK_MODE leaves
        "F1": (-35.20, -21.50, 0.0),    # below J9
        "D4": (0.00, 15.00, 0.0),
        # the output chain runs BELOW the jack, not beside it: J5's courtyard owns
        # everything above y 11.34 out to the +X edge
        "U7": (4.00, 8.00, 0.0),
        "R9": (8.00, 8.00, 0.0),
        # C1 and D5 stand 1.1 and 1.95 mm nearer the jack than they did: the SOIC pot
        # (2026-10-08) is 3.7 mm longer than the TSSOP it replaces, and its bypass and its
        # reset network took the strip these two used to border.
        "C1": (13.00, 9.10, 0.0),
        "D5": (17.50, 9.95, 0.0),
        "R10": (21.00, 8.00, 0.0),
        # the output buffer's AC coupling and the VMID it biases to
        "C39": (-0.20, 9.80, 0.0),
        "R16": (0.60, 7.60, 0.0),
        "R17": (0.60, 6.20, 0.0),
        "R18": (0.60, 5.00, 0.0),
        "C40": (0.40, 3.00, 0.0),
        "R15": (-1.60, 11.60, 0.0),     # relay common to 0 V
        # ── THE RING LEG, THE INVERTER AND THE GAIN POT. Sites SWEPT, not chosen ────
        # Every position below came out of a courtyard-collision sweep against the board as
        # it actually stood: 0.60 mm of air between courtyards, 1.0 mm off the rim, biggest
        # parts first, and each IC immediately followed by its own bypass so the bypass gets
        # the near site rather than whatever is left.
        # ⚠ 0.60 AND NOT 0.25, AND THE FIRST ROUTE IS WHY. At 0.25 mm of courtyard air the
        # board came back with eleven SOLDER_MASK_BRIDGE errors through this region: the
        # courtyards cleared each other and the MASK OPENINGS did not. Courtyard clearance
        # is not mask clearance, and only one of them is what the fab cares about.
        # ⚠⚠ AND THIS CORNER IS NOW FULL -- SAID PLAINLY, BECAUSE THE NUMBERS SAY IT.
        # Twenty-one parts went in and the sweep was re-run three times with different
        # orderings; every ordering placed all of them legally, and every ordering left at
        # least one part 5-9 mm from where it belongs. D7 is 9.25 mm from the ring it
        # clamps, C43 is 5.7 mm from U9's supply pin. Those are legal and they are not good,
        # and re-rolling the sweep a fourth time would only move which part is worst.
        # The honest reading is that the audio section has run out of room, not that the
        # placer needs another try. It is TOLERABLE as it stands -- D7 sits behind R20's
        # 220R, so U9 is current-limited whatever the clamp does, and an op-amp bypass at
        # 5.7 mm still resonates well above the audio band -- but if this board is ever
        # respun, the +X edge cannot move (it is the panel) so the growth is -X, and it
        # wants the USB block at that end spread out to free the middle for the audio.
        # AD8402, SOIC-14, A QUARTER TURN (2026-10-08). Its courtyard is 7.49 x 9.25, and
        # upright it needs 10.45 mm between U12 and C1 where there are 8.9. Lying down it
        # fits between U9 and C41 with 0.43 mm at each END -- which is plastic, not pads:
        # the lands are on the north and south rows, 0.6 mm clear of U12 and of C44.
        # Turned this way round RDAC 1 (tip) faces north-west toward U7, RDAC 2 (ring)
        # faces south over U12 and U9, and CS / SHDN / DGND come out at the south-east
        # beside the pocket R39 / R40 stand in.
        # ⚠ THE PASS-THROUGH PAIR SETS WHERE THIS STANDS. THRU_DP is pinned copper (see the
        # frozen snapshot at the bottom of this file): a via at layout (22.04, 5.50) and a
        # diagonal down to (25.14, 2.94) on F.Cu. At (14.135, 1.92) pads 8 to 10 sat on it
        # (one short, POT_SDI open), and 1.2 mm south its corner still did. Here pad 8 is
        # 0.31 mm of copper clear of the diagonal, measured on the laid board.
        "U10": (13.835, 0.07, 90.0),
        "C44": (14.00, 4.71, 180.0),    # pot bypass, 2.2 mm north of VDD (pin 11)
        "R38": (16.50, 7.25, 90.0),     # RS pull-up, north-east of RS (pin 10)
        "C62": (18.10, 7.25, 90.0),     # RS reset capacitor, beside it
        "R39": (20.45, -0.30, 0.0),     # CS divider, top: east of CS (pin 7)
        "R40": (20.45, -1.95, 0.0),     # CS divider, bottom
        "C60": (5.40, 10.40, 180.0),    # U7's own, above its V+ pin
        "U9": (6.76, 0.43, 0.0),        # ring buffer, matched to U7
        "C43": (7.60, 2.84, 0.0),       # U9 bypass, in the gap between C8 and U9
        # ⚠ THESE SIX WERE RE-SWEPT AGAINST THEIR **REAL** COURTYARDS, AND THE FIRST
        # SET WAS GUESSED. The other fifteen were measured off a placed board; these did
        # not exist yet, so their sizes were typed from memory -- and they were wrong by
        # about a factor of two, because what got typed was the PAD EXTENT and the BODY,
        # not the courtyard: U11 is 4.19 x 3.49 and not 1.90 x 2.60, an 0402 courtyard is
        # 1.95 x 1.03 and not 1.05 x 0.55. The route found it as two courtyards_overlap
        # errors around U11 -- the only two errors on an otherwise 0-unconnected board.
        # A sweep is only as good as the boxes handed to it, and a guessed box is a
        # guessed placement wearing a measurement's clothes.
        "U11": (1.93, -0.45, 0.0),      # the inverter: the balanced cold leg
        "C46": (4.53, -3.98, 0.0),      # U11 bypass, 4.9 mm -- see the note above
        "U12": (14.50, -5.06, 0.0),     # SPDT: inverted tip, or the right-hand channel
        "C47": (14.50, -6.90, 180.0),    # U12 bypass, under its +5V pin. The switch draws no output current,
                                        # so its supply is the least demanding of the four
        "R26": (-3.25, 2.00, 0.0),      # the 0.1% pair that sets the balanced CMRR --
        "R27": (-3.32, 4.35, 0.0),      # same reel, and they stay near each other
        "C41": (21.54, 5.06, 0.0),      # ring DC block, 1210 (C1's mirror)
        "D7": (20.29, -3.91, 0.0),      # ring phantom clamp (D5's mirror) -- see above
        "R21": (21.19, 1.51, 0.0),      # ring bleed (R10's mirror)
        "R20": (7.76, 5.75, 0.0),       # ring series 220R (R9's mirror)
        "C42": (10.78, -5.49, 0.0),     # ring path coupling, off K1 pole B
        "R22": (16.95, -6.60, 90.0),     # ring bias to VMID (R16's mirror)
        "R28": (-7.25, 11.00, 0.0),     # pole B common to 0 V, beside K1
        # the DAC's right channel, beside the left channel's own filter and divider
        "R23": (9.55, -26.30, 90.0),     # right output filter 470R (R13's mirror)
        "C45": (9.55, -28.50, 90.0),     # right output filter 2.2nF (C34's mirror)
        "R24": (5.74, -21.34, 0.0),     # right -6 dB top (R14's mirror)
        "R25": (5.34, -23.81, 0.0),     # right -6 dB bottom (R15's mirror)
        "C7": (4.00, 4.00, 0.0),
        "C8": (7.50, 4.00, 0.0),
        # CC pull-downs and the panel ESD clamps, beside their own connectors
        "R1": (24.00, 2.00, 0.0),
        "R2": (24.00, 0.00, 0.0),
        "D2": (24.00, -2.50, 0.0),
        "D3": (24.00, -4.50, 0.0),
        # J3's pair could not stay beside J3 -- the -X column now fills that edge
        # top to bottom. A CC pull-down is a DC termination, so length costs it
        # nothing; it goes in the first clear ground below the column.
        "R3": (-25.50, -18.00, 0.0),
        "R4": (-25.50, -20.00, 0.0),
        # MIDDLE: THE DIGITAL BLOCK, where it can reach both bands
        # ⚠ U1 TURNED 90 DEG AND MOVED 1 MM EAST (2026-10-04), AND ITS NEIGHBOURHOOD IS
        # motor_ctrl's, PART FOR PART. At 0 deg the oscillator pins (5, 6) faced the hub
        # across a 2.4 mm channel while the crystal sat on the south side, 9 mm of track
        # round the package corner; the nine supply pins shared two capacitors, 9 and
        # 12 mm away; and the router left OSC_OUT and a +3V3 pin open. At 90 deg pins 1-17
        # face SOUTH at the crystal, the USB pair (61, 62) faces WEST at the hub, the I2S
        # pins (35-39) face north toward the ADC, and each supply group has its capacitor
        # within 3 mm. Offsets from U1 are the ones motor_ctrl routes clean with.
        "U1": (-5.00, -8.00, 90.0),
        # 0.45 mm further off U1 than it could be: the 1.2 mm between the pin row and the
        # crystal's lands is the lane NRST leaves by (see slug_max)
        "Y1": (-6.40, -15.00, 0.0),
        "C15": (-9.30, -15.00, 90.0),
        "C16": (-3.50, -15.00, 90.0),
        "C54": (-10.80, -14.55, 90.0),   # NRST
        "C51": (-11.50, -10.60, 90.0),   # pins 67 + 68
        "C52": (-11.50, -4.60, 90.0),    # pins 50 + 51
        "C53": (0.40, -4.45, 90.0),      # pins 31 + 32
        # ⚠ 2.5 mm EAST, TO OPEN ITS WEST CHANNEL. At -17.00 the hub's courtyard came
        # within 0.75 mm of J4's, and ALL SIX of its west-edge pins -- the upstream
        # differential pair, 3V3, GND and both oscillator pins -- had to escape through
        # that gap or travel around the package. HUB_XI was the one that lost, and it
        # survived a crystal relocation and two routing attempts before the cause was
        # looked at rather than the symptom.
        # U1 sits at 89.36, so there were 3.69 mm of slack here doing nothing. The
        # channel goes to 3.25 mm and the hub keeps 1.2 mm to the MCU.
        # 90 deg (2026-09-21): the real CH334F's DN1 pins (11/12) then face EAST at the MCU,
        # UP (14/15) faces north toward J3, and DN2 (9/10) leaves east and turns south round
        # to J4 -- three pairs that do not cross. At 0 deg DN1 faced away from U1 entirely.
        "U4": (-15.50, -8.00, 90.0),     # 1 W: the DN2 pair runs between it and U1, and U1.12 (VSSA) still needs its via
        "C12": (-17.00, -4.00, 0.0),
        "C35": (-14.60, -3.00, 0.0),    # hub V5 1u
        "C36": (-18.50, 0.00, 0.0),   # hub VDD33 10u
        "R19": (-14.60, -1.70, 0.0),    # hub OVCUR# pull-up -- off U1's west edge, where the crystal nets escape
        # ⚠ THE CRYSTAL MOVES UP UNDER ITS HUB, and this is a signal-integrity fix that
        # happened to surface as a routing failure. At -17.50 it sat 9.6 mm from U4's XI
        # pin, with its two load caps another 4.5 mm out either side -- a 12 MHz
        # oscillator node stretched across 18 mm of board. That is bad practice on its
        # own terms (stray capacitance on the loop, and an antenna at the one node that
        # cannot tolerate one), and the only reason it was noticed is that HUB_XI would
        # not route.
        # The board directly below U4 was empty, so the crystal takes it: XI/XO are on
        # U4's west edge at its bottom corner, and the loop drops from 18 mm to ~4.
        "Y2": (-16.00, -13.00, 0.0),
        "U6": (6.00, -8.00, 0.0),
        "C58": (3.20, -7.50, 270.0),    # across IN and GND, where the SWD pads stood
        "C55": (27.90, -13.40, 90.0),   # between the inlet and J10, off the PWR_GND bar
        "C56": (29.70, -4.40, 0.0),     # above J10's two +24V ways
        "C57": (-39.50, -3.80, 90.0),   # behind J4, north of the DN2 pair
        "C61": (-31.60, -20.50, 0.0),   # between F1 and L1, pad 1 toward the fuse
        "C9": (11.00, -8.00, 0.0),
        "C10": (-1.90, -14.55, 90.0),    # pins 13 + 17
        "C11": (-11.50, -12.60, 90.0),   # pin 1
        "R6": (-9.60, -17.00, 0.0),
        "R7": (-12.00, -14.55, 90.0),
        # -Y CORNER: THE 24 V ISLAND AND ITS SWITCHER, on their own copper
        # ⚠ SWAPPING J7 AND J9 DOES NOT FIX THE SEVERED BUS -- measured, still 2
        # unconnected. The reasoning looked strong: along this edge the inlet J6 is at
        # x 32, J7 carries the fleet's <5 A and sits at x 0, J9 carries the optical
        # board's 120 mA and sits at x 16 -- so the low-current tap sits squarely between
        # the inlet and the big load, and the 24 V bus has to get past a connector
        # footprint to reach the pads drawing forty times more current. Putting J7 at 16
        # and J9 at 0 gives the 5 A leg a clear run and leaves the squeeze to the leg
        # carrying 4 % of it.
        #
        # The board came back 2 unconnected either way, which says the break is NOT about
        # which tap is inboard. Both rails sever in the same pad row whichever order they
        # sit in, so what blocks the bus is the ROW ITSELF -- three connectors' worth of
        # through-hole pads and courtyards in one line at y -28, with no lane left between
        # them on any layer. Re-ordering pads inside a full row does not empty it.
        # (A 2.0 mm B.Cu lane under it was tried separately and went 2 -> 4.)
        "J7": (0.00, -28.00, 0.0),
        # SWD pads -- the tightest free cluster next to U1; see the note in output_panel()
        "TP1": (-7.00, -0.60, 0.0),      # SWDIO, pin 48, is on U1's north side now
        "TP2": (-10.00, -0.60, 0.0),     # SWCLK, pin 52, at its north-west corner
        "TP3": (-4.00, -18.40, 0.0),     # NRST, pin 7, south: below the crystal row, 0.6 mm lower, clear of its courtyard
        "TP4": (-1.00, -17.80, 0.0),
        "TP5": (-13.00, 1.20, 0.0),
        # ⚠ 16.00, NOT 14.00, AND THE TWO MILLIMETRES ARE THE 24 V BUS. At 14.00 this
        # connector's courtyard ran 107.25..120.75 against J7's 93.25..106.75 -- a gap of
        # 0.50 mm, where a 0.25 mm track needs 0.65 to pass with clearance on both sides.
        # The detour was shut too: C5 sits just above the gap and the board edge is a
        # millimetre below. So nothing could get from the trunk-out to the inlet, and the
        # rail arrived in two pieces. See the note at the part itself.
        # There is 18.66 mm between J7 and J6 for a 13.5 mm connector. Centred in it, both
        # gaps come out near 2.5 mm, which carries +24V and PWR_GND side by side with
        # room to spare -- the comment this line used to carry, "on the same island", was
        # the intent and not the measurement.
        "J9": (-33.50, -15.50, 0.0),   # the optical board's feed
        # ⚠ J10 IS ON THE +X EDGE, NOT THE -Y ROW, BECAUSE THAT ROW IS FULL. The -Y edge
        # already carries U5, C3, C2, D6, J7, J9 and the barrel jack J6, and measured off
        # the board's real courtyards the widest remaining gap there is 5.25 mm against a
        # 13.40 mm connector. My first two guesses (x 17, then x 28) were both estimates
        # and the second landed three of J10's pads inside J6's courtyard -- the fourth
        # time today a part was placed by eye and rejected by DRC.
        #
        # Sited by searching the whole board against every real courtyard, preferring a
        # board edge so the cable can leave: +X edge, hard against it.
        "J10": (27.20 + _J10_D[0], _J10_Y, 180.0),
        # ── THE POWER SWITCH (2026-10-04) ──
        # Q2 stands where J9 stood, hard against the inlet jack: source lead 4 mm from
        # the jack's +24 V pin, tab toward J7 so the switched rail leaves it westward on
        # F.Cu with no via. (15.40 is the pad CENTROID; the body's origin is at 14.86.)
        # J9 -- 0.12 A to the optical board -- gave up the site and moved to the open
        # ground west of the buck. The gate's four parts and the two output-filter parts
        # that were here share the 3.4 mm strip between J7 and the tab, above the lane.
        "Q2": (15.40, -28.50, 180.0),
        "R31": (-0.60, -22.20, 180.0),
        "R32": (1.90, -22.20, 180.0),
        "C49": (-0.60, -23.40, 180.0),
        "C48": (1.90, -23.40, 180.0),
        # the button's sense parts, beside J9's new site: nothing here carries current
        "R33": (-27.00, -12.40, 0.0),
        "R34": (-27.00, -13.60, 0.0),
        "R35": (-27.00, -14.80, 0.0),
        "C50": (-27.00, -16.00, 0.0),
        "Q3": (-24.00, -13.20, 0.0),
        "D8": (-24.00, -15.60, 0.0),
        "JP1": (-20.25, -13.20, 90.0),
        # SMC: 9.8 x 6.7 of courtyard. Cathode toward J7, 2.45 mm of 1.4 mm copper from
        # its 24 V post; the anode's land is where J7's ground meets the lane
        "D6": (-11.70, -28.00, 180.0),
        # THE BUCK AS ONE CELL (2026-10-04). Its nine parts stood in a row on a 5 mm grid:
        # the bootstrap capacitor 11 mm from CB, the feedback divider 15 mm from FB, the
        # catch diode 3.4 mm from SW and the first output capacitor 36 mm from the
        # inductor -- beside an audio converter. Measured pad to pad now:
        #   C3 (100 nF) 0.6 mm from VIN, C2 (10 uF) 1.6; both hang off one 2.8 mm rail.
        #     C2 lies ALONG the board edge, 4 mm in: a 1206 across 24 V stood on end
        #     2 mm from an edge is the part that cracks when the board flexes
        #   D1 cathode 0.7 mm from SW, its anode straight down to the ground lane
        #   C4 between CB and SW, 0.75 mm from each, in the strip under the inductor
        #   L1's SW pad 2.1 mm above the pin; C5 1.15 mm from L1's output pad
        #   R12 / R11 0.5 and 0.7 mm west of FB, the FB node 2.6 mm of track in all
        # Pin 2's ground leaves UNDER the package (the 0.95 mm channel between the pad
        # rows) straight to the lane, so the hot loop C3 -> VIN .. SW -> D1 -> lane -> pin 2
        # is 7 mm of F.Cu with no via in it.
        "C2": (-24.45, -28.00, 0.0),
        "C3": (-27.30, -28.48, 270.0),
        "U5": (-30.00, -28.00, 0.0),
        "L1": (-29.90, -23.30, 180.0),
        "D1": (-25.50, -25.60, 0.0),
        "C4": (-30.00, -25.70, 0.0),
        "R11": (-33.10, -27.85, 0.0),
        "R12": (-33.10, -28.95, 180.0),
        "C5": (-34.00, -25.00, 180.0),
        # the ground tie, just west of C5's return, its PWR_GND pad on the lane's end
        "R60": (-36.60, -29.00, 180.0),
        # the second bulk cap and THE BEAD sit at the island's +X end, which is where the
        # rail leaves for the rest of the board
        "C6": (13.00, -23.50, 0.0),
        "FB1": (16.60, -23.50, 0.0),
    },
    "refs_on_fab": True,
    "single_sided": True,
    "qty_per_instrument": 1,
    # ⚠ THIS BOARD NEEDS THE RETRY, AND IT IS THE FIRST ONE THAT HAS (2026-09-30). With
    # U4's belly via declared, pass 1 leaves INV_OUT (U12 -> U11) open -- 0 violations, every
    # pair clean, one net -- and repair_search finds no via-plus-two-track path for it. Pass
    # 2 hands that one net back to the generator and comes out 0 unconnected / 0 violations
    # with all four USB groups on matching layers. finish.py's own note says the retry "HAS
    # NEVER YET PAID"; that was measured on optical, whose failures were a congested strip.
    # Here every failure has been a SINGLE long net, which is the case the retry is for.
    "finish_rounds": 2,
    "zone_clearance": 0.5,      # inherited KiCad default, unreviewed (R1; R2 sets 0.2 below)
}

# ── RE-CENTRE THE FRAME ON THE GROWN LAMINATE (one pass, nothing re-placed) ───────────
# Every placement above is authored in the PRE-GROWTH frame, whose origin is the centre of
# the 74 mm board. -X growth moves the laminate's centre -GROW_X/2, so each x gets
# +GROW_X/2 to stay exactly where it was relative to the +X panel edge and to every other
# part. See the BOARD_W note for why this is a re-centring and not a placement change.
#
# ⚠ THE THREE USB SHELLS TRAVEL WITH THE -X EDGE, NOT WITH THE PANEL. Their mouths ride
# that edge because their plugs come in from outside the board -- measured at 0.49-0.50 mm
# of fab-body relief off the old edge, from the routed board's own export. So they are
# authored `- GROW_X` above (the edge moved GROW_X further out in the old frame) AND take
# this pass's +GROW_X/2 like everything else (the frame moved under them too). Both terms.
#
# ⚠⚠ I GOT THIS WRONG BOTH WAYS BEFORE THE ASSERT BELOW SETTLED IT, and the second error
# was the more convincing one. First: shifted everything and trusted it. Then a hand check
# "at the far corner" said the USB shells would land 6.00 mm too far from the new edge, so
# I EXCLUDED them from the pass -- and the assert fired at once, J2 12.680 -> 6.680 mm,
# i.e. the exclusion was the bug and the original was right. The hand check had silently
# worked in export_geom's frame, which centres on the EAR-INCLUSIVE bounding box, and took
# the new edge from the asymmetric draft rather than the symmetric board. Two frames, one
# sum. This is the "verify derived frames" rule biting in a third place: do not derive a
# frame mapping by hand when a one-line invariant can be asserted in a single frame.
# ⚠ AND A PLACEMENT NAMES THE PAD CENTROID, NOT THE FOOTPRINT ORIGIN (layout.py
# `_anchor_on_pads`), while export_geom reports the ORIGIN. On a USB-A receptacle those are
# 5.40 mm apart, and that gap is why the exported x of J2/J3/J4 does not equal the authored
# x plus the frame offset. It looked for a while like layout was nudging edge connectors by
# hand. It is not. Do not "correct" a placement to close that difference.
EDGE_REFS = ("J2", "J3", "J4")          # mouths on the -X edge: referenced to THAT edge
_authored = dict(BOARD_NOTES["placements"])
BOARD_NOTES["placements"] = {
    _ref: (_x + GROW_X / 2.0, _y, _rot)
    for _ref, (_x, _y, _rot) in _authored.items()
}

# ⚠ AND THE HAND-LAID COPPER RIDES THE SAME FRAME, OR IT LANDS 6 mm FROM ITS PADS.
# vias and repair_tracks are raw board coordinates, authored against the same
# pre-growth origin as the placements. The first route after the growth shifted the parts
# and not these, and came back 3 unconnected / 18 violations against a committed 0 / 0 --
# every one of the eighteen was the SAME +24V repair run, now drawn straight across U3
# (the DAC) and C31 six millimetres from the J7 -> J9 -> J6 -> J10 pads it was laid to
# join. One pass, one frame, for everything that carries an x.
# None of these repairs touches J2/J3/J4, so none of them has to follow the -X edge.
BOARD_NOTES["vias"] = [
    (_net, _x + GROW_X / 2.0, _y) for _net, _x, _y in BOARD_NOTES["vias"]]
BOARD_NOTES["repair_tracks"] = [
    (_net, _layer, _w, [(_x + GROW_X / 2.0, _y) for _x, _y in _pts])
    for _net, _layer, _w, _pts in BOARD_NOTES["repair_tracks"]]
BOARD_NOTES["repair_vias"] = [
    (_net, _x + GROW_X / 2.0, _y) for _net, _x, _y in BOARD_NOTES["repair_vias"]]

# THE INVARIANT, ASSERTED: growth must not move any part relative to the edge it is
# referenced to. Panel parts keep their distance to +X; the USB shells keep theirs to -X.
# Distances are computed in each frame's own terms -- pre-growth half-width BOARD_W / 2,
# post-growth BOARD_W_GROWN / 2 -- because that is exactly what the re-centring changes.
for _ref, (_x, _y, _rot) in BOARD_NOTES["placements"].items():
    _x0 = _authored[_ref][0]
    if _ref in EDGE_REFS:
        _was, _now = _x0 + GROW_X + BOARD_W / 2, _x + BOARD_W_GROWN / 2
        _which = "-X edge"
    else:
        _was, _now = BOARD_W / 2 - _x0, BOARD_W_GROWN / 2 - _x
        _which = "+X panel edge"
    assert abs(_was - _now) < 1e-9, (
        "-X growth moved %s relative to the %s: %.3f mm -> %.3f mm. The re-centring pass "
        "and the per-part offsets disagree." % (_ref, _which, _was, _now))


# ── THE TWO PAIRS THE ROUTER MAY NOT RE-ROLL (2026-09-30) ────────────────────────────────
# HUB_DN2 is laid as a coupled pair by layout._diff_pairs and frozen. THRU (J1 -> J2) and
# HUB_DN1 (U4 -> U1) cannot be -- _diff_pairs reports an ESCAPE failure on both (J1's rows
# run along Y; U1 is a 0.4 mm QFN) -- so freerouting routed each conductor on its own, and
# every placement change since has split one or both across layers: D7's re-site and five
# USB overhang values, six of six, all with a DRC-clean board. verify.py is what saw it.
#
# So their copper is LIFTED FROM THE ONE BOARD THAT PASSES (overhang 0.0, D7 at its old
# site: four pairs `ok`) and laid before routing as fixed wires. output_panel.frozen.json
# holds it in the POST-growth frame, which is why it is added down here, after the
# re-centring pass, and not in BOARD_NOTES above.
# ⚠ IT IS A SNAPSHOT. If J1, J2, U1 or U4 moves, the copper no longer meets its pads:
# re-extract it with elec/freeze_pairs.py from a board that passes verify.py (see
# docs/bronner-work-items.md) rather than editing the json by hand.
import json as _json
# R2 has its own snapshot (J1 and J2 moved, so R1's copper no longer meets their pads), in
# this same authored frame (y - SHRINK_Y/2). THRU, HUB_UP and HUB_DN2, DRAWN rather than
# lifted: un-frozen 56-deep routes split THRU every time (skew 9-11, a layer mismatch, 3 vias
# on DP) and one HUB pair or the other. Each pair keeps its fanouts -- THRU's R1 copper
# moved rigidly (J1 / D2 / D3 end +6, -4.25; J2's pad-merge loops -6, -2), the HUB pairs'
# from a routed R2 board -- and its middle is one coupled In2 run per rail, 0.5 mm pitch,
# searched on the laid board (scratch A*), a via at each end: 2 vias a rail, F.Cu + In2 on
# both. Copper: THRU 106.9 / 110.3, HUB_UP 44.2 / 48.0, HUB_DN2 46.4 / 48.8 mm (2026-10-29).
_FROZEN = "output_panel.frozen.json" if REV == 1 else "output_panel.frozen.r2.json"
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), _FROZEN), encoding="utf-8") as _fh:
    _frozen = _json.load(_fh)
# HUB_DN1 (U4 -> U1) is no longer in the snapshot's care: U1 turned (see its placement) and
# the pair is drawn by hand below, 5 mm long, where the lifted copy wandered over two
# layers to reach pins on the far side of the package.
_frozen["tracks"] = [_t for _t in _frozen["tracks"] if not _t[0].startswith("HUB_DN1")]
_frozen["vias"] = [_v for _v in _frozen["vias"] if not _v[0].startswith("HUB_DN1")]
if REV != 1:
    # R2: U14 CUTS THRU's long In2 run. Everything west of the cut is the Pi's pair now, the
    # same copper under a new name; the U14 block below joins the two ends.
    _cut = [-4.5, -11.3]
    def _pi(_t):
        _pts = [tuple(_p) for _p in _t[3]]
        if not _t[0].startswith("THRU"):
            return [_t]
        if all(_x < _cut[1] for _x, _y in _pts):
            return [[_t[0].replace("THRU", "PI"), _t[1], _t[2], _pts]]
        if len(_pts) == 2 and _pts[0][0] > _cut[0] and _pts[1][0] < _cut[1]:   # the long run
            _yr = _pts[0][1]
            return [[_t[0], _t[1], _t[2], [_pts[0], (_cut[0], _yr)]],
                    [_t[0].replace("THRU", "PI"), _t[1], _t[2], [(_cut[1], _yr), _pts[1]]]]
        return [_t]
    _frozen["tracks"] = [_q for _t in _frozen["tracks"] for _q in _pi(_t)]
    _frozen["vias"] = [[_v[0].replace("THRU", "PI") if _v[1] < _cut[1] else _v[0]] + _v[1:]
                       for _v in _frozen["vias"]]
    _frozen["nets"] = list(_frozen["nets"]) + ["PI_DP", "PI_DM"]
BOARD_NOTES["frozen_nets"] = list(_frozen["nets"])
BOARD_NOTES["tracks"] = list(BOARD_NOTES.get("tracks", [])) + [
    (_n, _layer, _w, [tuple(_p) for _p in _pts]) for _n, _layer, _w, _pts in _frozen["tracks"]]
BOARD_NOTES["vias"] = list(BOARD_NOTES["vias"]) + [tuple(_v) for _v in _frozen["vias"]]

# ── THE 24 V POWER PATH, DECLARED AND SIZED (2026-10-01) ─────────────────────────────────
# The supply is 6.67 A now (GST160A24-R7B) and everything it delivers crosses this board:
# in at J6, out at J7 (the motor trunk's head), J10 (feed 2: the motor controller, the Pi
# and the lights) and J9 (the optical board, 0.12 A). Until today that path was 0.5 mm of
# netclass and post-route repair -- 1.45 A at a 10 C rise, flagged above as "an improvement
# and not the fix". This is the fix: 2.0 mm (3.95 A at 10 C, about 5.5 A at 20 C) on every
# leg that carries a trunk.
#
# THE RAILS TAKE A LAYER EACH UNDER THE CONNECTOR ROW, which is the way out of the trap the
# net_widths note describes: two lanes on ONE layer cannot both tap down into an
# interleaved row. +24V runs on B.Cu, PWR_GND on F.Cu, both along
# y -31 -- 1.0 below the pad row and 1.0 off the board edge -- and every pad is
# through-hole, so each lane reaches its own pads with a plain stub and no via.
#
# J6 is the Kycon 4-pin jack: +24V_IN on pins 2 and 4, the column on the J10 side, and
# PWR_GND on pins 1 and 3, the column on the lane's side (the pinout note is at j6).
# J10's +24V pads are its outside ones, ways 1 and 6; J7's is way 1, its west end.
# Authored in the PRE-growth frame like the placements, shifted here like the repairs.
_g = GROW_X / 2.0
_p1, _p2 = (24.250, J6_Y - 2.9), (24.250, J6_Y + 2.9)
_p3, _p4 = (27.900, J6_Y - 2.5), (27.900, J6_Y + 2.5)
_LANE_Y, _ROW_Y = -31.0, -28.0
# ⚠ RE-LAID 2026-10-04 FOR THE POWER SWITCH. The inlet no longer feeds the lanes directly:
#   +24V_IN  pin 4 joined straight to pin 2, then from pin 2 down the channel between
#            the pin rows and out of its west end into Q2's source lead.
#   +24V     starts at Q2's TAB. West along the lane on F.Cu -- the tab is on F.Cu, so the
#            trunk head (J7 way 1, the row's west end) gets there with no via -- and to
#            J10 on B.Cu: vias in the tab, east under Q2's leads at y -27.4, north at
#            x 19.9, and along under J10's row to its two outside ways.
#   PWR_GND  therefore swaps layer east of J7: B.Cu along the lane from the inlet's pin 3,
#            under Q2, to x 6.0 -- just east of J7's row -- north past the row, west
#            over the top of it at y -25.6 and down into way 2. From that post it carries
#            on WEST on F.Cu, over the top of way 1 and of the clamp's cathode land, into
#            the clamp's anode land, and from there down onto the lane the buck's corner
#            hangs from: the clamp is across J7's two posts by 2.5 mm of 1.4 mm copper
#            one way and 15 mm of 1.0 mm the other, with no via in either.
#   J10's return leaves pin 3 on F.Cu, passes between the jack's two pegs, through the
#            shield tab's land and north along x 33.75 into the FRONT SHELL LEG's land
#            (the same net), and from that land 3.6 mm straight north into way 2.
_JACK = "+24V_IN" if REV == 1 else "+24V_JACK"   # R2: R61 (block below) divides the track
_QS = (19.90, -26.22)          # Q2 source pad;  tab spans x 10.40..16.80, y -31.4..-25.6
# ways 1..6 with the part turned 180: 24 V, GND, switch, switch, GND, 24 V
_J10_PADS = tuple(_x + _J10_D[0] for _x in (33.45, 30.95, 28.45, 25.95, 23.45, 20.95))
_J10_V = tuple(_J10_PADS[i] for i, w in enumerate(harness.PWR_LINK) if w == "V24")
_J10_G = tuple(_J10_PADS[i] for i, w in enumerate(harness.PWR_LINK) if w == "GND")
# J7 (rot 0, centred on x 0): way n at x -3.75 + 2.5 (n - 1)
_J7_V = -3.75 + 2.5 * harness.XH_PINOUT.index("V24")
_J7_G = -3.75 + 2.5 * harness.XH_PINOUT.index("GND")
# D6's lands (SMC, K toward J7): cathode, anode
_D6_K, _D6_A = -11.70 + 3.40, -11.70 - 3.40
# EIGHT 0.3 mm VIAS, TWO IN EACH OF THE TAB'S FOUR PASTE WINDOWS (2026-10-04). They were
# four 0.4 mm ones in the two northern windows: 0.40 mm3 of barrel under 1.01 mm3 of paste,
# enough to starve the joint that carries the whole supply (quality A12). Two 0.3 mm
# barrels take 0.23 mm3, under a quarter of what each window prints, and eight of them
# carry more than the four did.
BOARD_NOTES["vias"] = list(BOARD_NOTES["vias"]) + [
    ("+24V", _x + _g, _y, 0.3, 0.6) for _y in (-27.5, -29.2)
    for _x in (11.3, 12.6, 14.6, 15.9)]
BOARD_NOTES["tracks"] += [
    (_n, _l, _w, [(_x + _g, _y) for _x, _y in _pts]) for _n, _l, _w, _pts in [
        # +24V_IN: pin 4 -> pin 2; pin 2 -> Q2 source
        (_JACK, "F.Cu", 2.0, [_p4, _p2]),
        # 4.2 mm: the one stretch that carries the whole 6.67 A (4.12 mm for a 10 C rise).
        # It leaves the channel between the pin rows by its west mouth, between C31 and
        # FB1 on one side and pin 1's land on the other, 0.33 mm clear of each.
        *([("+24V_IN", "F.Cu", 4.2, [_p2, (24.050, -22.200), (20.850, -23.500),
                                     (20.150, -25.400), _QS])] if REV == 1 else []),
        # +24V on F.Cu: the tab -> the lane -> J7 way 1
        ("+24V", "F.Cu", 2.0, [(11.5, _LANE_Y), (_J7_V, _LANE_Y)]),
        ("+24V", "F.Cu", 1.4, [(_J7_V, _ROW_Y), (_J7_V, _LANE_Y)]),
        # (the buck's feed leaves J7 way 1 on B.Cu, in the buck's-corner block below)
        ("+24V", "B.Cu", 1.4, [(_J7_V, _ROW_Y), (_J7_V, _LANE_Y)]),
        # +24V on B.Cu: the tab's vias -> east -> north -> under J10 -> ways 6 and 1
        # ⚠ x 19.9, NOT 21.2: the inlet's rear shell legs are through-hole lands on PWR_GND
        # at x 21.30..24.50 (y -15.2 and -30.8), and a through-hole land is on EVERY layer.
        # At 21.2 this bar ran straight through the north one.
        # (2.6 mm under the tab, to take both rows of vias; 0.35 mm above the PWR_GND lane)
        ("+24V", "B.Cu", 2.6, [(11.3, -28.35), (19.9, -28.35)]),
        ("+24V", "B.Cu", 2.0, [(19.9, -28.35), (19.9, -12.9), (20.9, -11.9),
                               (_J10_V[0], -11.9)] if REV == 1 else
                              [(19.9, -28.35), (19.9, -12.9), (18.9, -11.9 + _J10_D[1]),
                               (_J10_V[1], -11.9 + _J10_D[1])]),
        ("+24V", "B.Cu", 1.2, [(_J10_V[0], -11.9 + _J10_D[1]), (_J10_V[0], _J10_Y)]),
        ("+24V", "B.Cu", 1.2, [(_J10_V[1], -11.9 + _J10_D[1]), (_J10_V[1], _J10_Y)]),
        # PWR_GND on B.Cu: the inlet's pin 3 -> the lane -> x 6.0, 0.65 mm east of J7's
        # empty way 4 ...
        ("PWR_GND", "B.Cu", 2.0, [(6.000, _LANE_Y), (_p3[0], _LANE_Y), _p3]),
        # ...north past the row, west over the top of it, and down into way 2
        ("PWR_GND", "B.Cu", 1.5, [(6.000, _LANE_Y), (6.000, -25.6), (_J7_G, -25.6),
                                  (_J7_G, _ROW_Y)]),
        # PWR_GND: pin 1 -> pin 3 on B.Cu
        ("PWR_GND", "B.Cu", 2.0, [_p1, _p3]),
        # J10's return on F.Cu: pin 3, between the pegs (3.3 mm of board between two
        # 1.7 mm holes), through the shield tab's land, north into the front shell leg's
        # land (same net), and out of that land's north side into way 2
        ("PWR_GND", "F.Cu", 2.0, [_p3, (30.400, -23.000), (33.750, -23.000),
                                  (33.750, -15.200), (31.400, -15.200)]),
        # (R2: J10 is 15.4 -X, past U3's pin column and C28 / C30, and D3 followed J1 down
        #  into the F.Cu gap above them -- no F.Cu way through. The return goes on B.Cu
        #  from the front shell leg's land: up x 29.0 (1.17 clear of J1's west shell leg),
        #  west at -5.4 ABOVE J10's pad row (1.5 clear), and down into both ground ways.
        #  The +24V bar is under the row's SOUTH side, so the two never meet.)
        ("PWR_GND", "F.Cu", 1.5, [(31.400, -15.200), (_J10_G[0], -14.000),
                                  (_J10_G[0], _J10_Y)]) if REV == 1 else
        ("PWR_GND", "B.Cu", 2.0, [(31.400, -15.200), (23.850, -15.200)]),
        ("PWR_GND", "B.Cu", 1.4, [(23.850, -15.200), (23.850, -5.400), (_J10_G[1], -5.400)]),
        # ...and on from way 2 to way 5 round the NORTH of the two switch ways, 1.0 mm
        # (half the return, 1.9 A). Not along the south: the 24 V bar is under there on
        # B.Cu and C28's ground via has its one site beside way 6.
        ("PWR_GND", "F.Cu", 1.0, [(_J10_G[0], _J10_Y), (_J10_G[0], -6.9),
                                  (_J10_G[1], -6.9), (_J10_G[1], _J10_Y)]) if REV == 1 else
        ("PWR_GND", "B.Cu", 1.5, [(_J10_G[0], -5.400), (_J10_G[0], _J10_Y)]),
    ] + ([] if REV == 1 else [
        ("PWR_GND", "B.Cu", 1.5, [(_J10_G[1], -5.400), (_J10_G[1], _J10_Y)]),
    ])]

# ── THE BUCK'S CORNER, DECLARED TOO (2026-10-01) ─────────────────────────────────────────
# Three things were wrong west of J7, all found by tracing the 0.2 mm tracks the retry laid:
#   * D6, THE SURGE DIODE, hung off 14 mm of 0.2 mm track. A clamp is only as good as the
#     copper to it: its cathode is 2.5 mm of 1.4 mm copper from J7's 24 V post, and its
#     anode land is the junction of J7's ground and the PWR_GND lane.
#   * THE BUCK'S HOT LOOP (C2 -> U5 -> SW -> D1 -> C2) returned from D1 through ten vias,
#     hopping F.Cu / In2 at 0.2 mm -- the "worst switcher loop in the fleet" the J6/J7 note
#     records. D1's anode now goes to C2's ground pad on 0.8 mm of F.Cu, 6 mm, no via.
#   * THE FEED AND RETURN were 0.2 mm where the board asks for 0.5 (`net_widths`).
# How it fits: the PWR_GND lane runs west from the clamp's anode along the row on F.Cu, so
# every ground pad drops straight onto it; the +24V feed comes along UNDER it on B.Cu and rises through
# one via beside C2, which keeps F.Cu between D1 and C2 clear for the loop's return.
if REV == 1:
    BOARD_NOTES["vias"] = list(BOARD_NOTES["vias"]) + [("+24V", -25.925 + _g, -26.600)]
_corner = [
    (_n, _l, _w, [(_x + _g, _y) for _x, _y in _pts]) for _n, _l, _w, _pts in [
        # D6: its cathode straight off J7's 24 V post ...
        ("+24V", "F.Cu", 1.4, [(_J7_V, _ROW_Y), (_D6_K, _ROW_Y)]),
        # ... and J7's ground post to its anode: north out of the post, west over the top
        # of the 24 V post and of the cathode land (0.45 mm above it), down into the
        # anode land, and on down to the lane
        ("PWR_GND", "F.Cu", 1.0, [(_J7_G, _ROW_Y), (_J7_G, -25.400), (_D6_A, -25.400),
                                  (_D6_A, _ROW_Y)]),
        ("PWR_GND", "F.Cu", 1.2, [(_D6_A, _ROW_Y), (_D6_A, _LANE_Y)]),
        # the lane, west of the clamp: 1.2 mm, on under the buck cell to C5's ground pad.
        # Pin 2 reaches it under the package; C2's ground pad shares D1's drop to it
        ("PWR_GND", "F.Cu", 1.2, [(_D6_A, _LANE_Y), (-34.950, _LANE_Y)]),
        ("PWR_GND", "F.Cu", 0.4, [(-30.000, _LANE_Y), (-30.000, _ROW_Y), (-31.140, _ROW_Y)]),
        ("PWR_GND", "F.Cu", 0.4, [(-27.300, -28.960), (-27.300, _LANE_Y)]),         # C3
        ("PWR_GND", "F.Cu", 0.4, [(-33.610, -28.950), (-33.610, _LANE_Y)]),         # R12
        ("PWR_GND", "F.Cu", 0.5, [(-34.950, -25.000), (-34.950, _LANE_Y)]),         # C5
        ("PWR_GND", "F.Cu", 0.5, [(-34.950, _LANE_Y), (-35.800, _LANE_Y),
                                  (-35.800, -29.000)]),                             # R60
        # the buck's feed: B.Cu under the lane -> a via under D1 -> C2 -> C3 -> U5 pin 5
        ("+24V", "B.Cu", 0.8, [(_J7_V, _LANE_Y), (-25.925, _LANE_Y), (-25.925, -26.600)]),
        ("+24V", "F.Cu", 0.6, [(-25.925, -26.600), (-25.925, _ROW_Y)]),
        ("+24V", "F.Cu", 0.5, [(-25.925, _ROW_Y), (-28.860, _ROW_Y)]),
        # the hot loop's return: D1 anode straight down to the lane, through C2's
        # ground pad on the way
        ("PWR_GND", "F.Cu", 0.8, [(-23.850, -25.600), (-23.850, _LANE_Y)]),
        ("PWR_GND", "F.Cu", 0.8, [(-22.975, _ROW_Y), (-23.850, _ROW_Y)]),
        # the switch node: pin 6 up to the inductor, a spur to the diode, one to C4
        ("SW", "F.Cu", 0.5, [(-28.862, -27.050), (-28.862, -24.300)]),
        ("SW", "F.Cu", 0.5, [(-28.862, -25.600), (-27.150, -25.600)]),
        ("SW", "F.Cu", 0.3, [(-29.520, -25.700), (-28.862, -25.700)]),
        ("BOOT", "F.Cu", 0.25, [(-30.480, -25.700), (-31.138, -26.360), (-31.138, -27.050)]),
        # feedback: the pin, R12's pad, R11's pad
        ("FB", "F.Cu", 0.25, [(-31.138, -28.950), (-32.590, -28.950), (-32.590, -27.850)]),
        # the output: inductor to C5, and the divider senses AT the capacitor
        ("V5_PRE", "F.Cu", 0.5, [(-31.000, -24.300), (-31.700, -25.000), (-33.050, -25.000)]),
        ("V5_PRE", "F.Cu", 0.25, [(-33.050, -25.000), (-33.610, -25.560), (-33.610, -27.850)]),
        # C6's return (the second output capacitor, at the bead): west above the gate
        # parts and down through a via onto the B.Cu return where it turns over J7's row
        ("PWR_GND", "F.Cu", 0.6, [(13.950, -23.500), (13.950, -24.700), (6.900, -24.700),
                                  (6.000, -25.600)]),
    ]]
BOARD_NOTES["tracks"] += _corner if REV == 1 else _corner[:3]       # R2: D6 only (its block below)
if REV == 1:
    BOARD_NOTES["vias"] = list(BOARD_NOTES["vias"]) + [("PWR_GND", 6.000 + _g, -25.600)]




# ── HUB_DN1, DRAWN ───────────────────────────────────────────────────────────────────────
# U4.11/12 face east at U1.61/62 across 3.8 mm, and the two ends disagree about which
# conductor is north: DM is the southern pin at the hub and the northern one at the MCU.
# No rotation of either part changes that (turning a pair never swaps it), so ONE crossover
# is intrinsic. DP takes it: down to B.Cu, under DM, and up again beside its pin. DM stays
# on F.Cu the whole way. Both leave the hub north-east, over the DN2 pair's two vias, and
# DM comes south 1.6 mm off U1's pad ends -- not hard against them: that strip is the
# only via site pins 58 and 60 have (below).
BOARD_NOTES["vias"] = list(BOARD_NOTES["vias"]) + [
    ("HUB_DN1_DP", -10.55 + _g, -5.80), ("HUB_DN1_DP", -11.15 + _g, -8.75)]
BOARD_NOTES["tracks"] += [
    (_n, _l, _w, [(_x + _g, _y) for _x, _y in _pts]) for _n, _l, _w, _pts in [
        ("HUB_DN1_DM", "F.Cu", 0.2, [(-13.562, -7.25), (-13.00, -7.25), (-12.05, -6.30),
                                     (-11.35, -6.30), (-10.95, -6.70), (-10.95, -8.05),
                                     (-10.60, -8.40), (-8.938, -8.40)]),
        ("HUB_DN1_DP", "F.Cu", 0.2, [(-13.562, -6.75), (-13.00, -6.75), (-12.05, -5.80),
                                     (-10.55, -5.80)]),
        ("HUB_DN1_DP", "B.Cu", 0.2, [(-10.55, -5.80), (-10.55, -8.15), (-11.15, -8.75)]),
        ("HUB_DN1_DP", "F.Cu", 0.2, [(-11.15, -8.75), (-11.10, -8.80), (-8.938, -8.80)]),
    ]]


# ── THE QUALITY RECORD (cadkit/PCB_QUALITY.md) ───────────────────────────────────────────
# ⚠ NOTHING LEAVES U1 INWARD (pre-order review, 2026-10-07; motor_ctrl.py has the
# argument). The belly land is 5.2 mm and the slug may be 6.5: six signal vias stood in
# that band with solder mask alone between them and a slug at ground. `slug_max` fences
# it for the router and for quality A21.
# -- I2S3'S CK AND SD LEAVE U1 OUTWARD, INTO THE STRIP THE HUB PAIR LEFT --
# Pins 58 and 60 face west, 0.4 mm apart either side of an unused pin and directly above
# the hub pair's two (61, 62). Each gets a via 0.55 mm beyond the pad ends: 0.25 mm off
# the ends of the unused pins beside it, 0.25 off the hub pair's DP on the back, and
# 0.25 above DM where it turns in to pin 61.
BOARD_NOTES["slug_max"] = {"U1": (6.5, "WCH QFN68 outline: exposed pad 6.2 +0.3 / -1.2")}
BOARD_NOTES["vias"] = list(BOARD_NOTES["vias"]) + [
    ("I2S_CK", -9.90 + _g, -6.85), ("I2S_SDI", -9.90 + _g, -7.75)]
# -- NRST (pin 7, south row) faces the crystal, with OSC_IN and OSC_OUT leaving beside it:
# its own via, midway between the pin row and Y1's lands.
BOARD_NOTES["vias"] += [("NRST", -5.05 + _g, -12.95)]
BOARD_NOTES["tracks"] += [
    ("NRST", "F.Cu", 0.15, [(-5.80 + _g, -11.94), (-5.80 + _g, -12.45), (-5.30 + _g, -12.95),
                            (-5.05 + _g, -12.95)]),
    # the DAC's output filter: R13's land stands over C34's, 1.2 mm apart
    ("DAC_FILT", "F.Cu", 0.25, [(10.12 + _g, -20.60), (10.12 + _g, -19.40)]),
]
BOARD_NOTES["tracks"] += [
    ("I2S_CK", "F.Cu", 0.15, [(-8.938 + _g, -7.20), (-9.55 + _g, -7.20), (-9.90 + _g, -6.85)]),
    ("I2S_SDI", "F.Cu", 0.15, [(-8.938 + _g, -8.00), (-9.55 + _g, -8.00), (-9.80 + _g, -7.75),
                               (-9.90 + _g, -7.75)])]

# -- R2: DAC_LDOO IS LAID, AS R1 ROUTED IT. C31 (the LDO's 10 uF) sits 6 mm south of its pin
# and in every rev-2 route the I2S fan-out took the strip east of U3 first: the net came back
# open four times out of four, and "not placeable" by the retry. R1's own copper (this corner
# did not move; authored frame) goes down before the router, so it routes round it.
if REV != 1:
    BOARD_NOTES["tracks"] += [("DAC_LDOO", "F.Cu", 0.2, [
        (_x - 6.0 + _g, _y) for _x, _y in (    # R1's board x had R1's +6.0 re-centring in it
        (26.73, -20.50), (26.86, -20.375), (26.86, -20.225), (27.91, -19.175),
        (28.01, -19.075), (28.01, -17.175), (25.76, -14.925), (25.01, -14.825),
        (24.862, -14.675))])]

# ── R2: THE +Y BAND COMES DOWN, THEN THE FRAME RE-CENTRES IN Y (see REV) ─────────────
# Everything above -- placements, hand copper, the frozen pairs -- is authored in R1's y
# frame (edges +-33). R2_MOVES are real moves in that frame, for the parts the lost band
# held; then every y takes +SHRINK_Y/2, because the -Y edge (the rail fit) is the datum and
# the laminate's centre moved -SHRINK_Y/2 with its +Y edge.
# 56 DEEP (lead + user, 2026-10-29). J5 drops 9.0 (the rim); J1 sits halfway between J5 and
# J6 (below); J10, which stood in J1's way, leaves the panel edge (its own block). Plug
# bodies at the panel, centred: J1 is 17.75 from each, and a O16 plug clears a 15 x 8
# USB-C overmould by 2.55 (J5 side) / 2.35 (J6 side) -- R1 had 2.31 -- so no plug limit.
# THE REST WAS SEARCHED, NOT CHOSEN: rigid groups -- each bypass stays where it was against
# its pin -- moved by the smallest shift that clears every courtyard by 0.25 and the rim by
# 0.3, in this order, against courtyards placed exactly as layout.py places them, with the
# 24 mm the board grew -X as the room (scratch solver, 2026-10-29):
#   the -X USB sockets J2/J3/J4 step down the edge with it (x kept: the edge sets it);
#   the INPUT chain (J8, buffer, ADC and supports) and the RELAY move -X into the new room;
#   the POT network takes the top-middle they vacated, U6 (3V3) beside it;
#   U7's buffer and network sit under the top edge between the pot and J5;
#   the jack's protection (C1, D5, R10) and the ring inverter U9 step -X off J5's new place;
#   J1's ESD/CC parts (D2, D3, R1, R2) follow J1 down; C56 goes with J10 (below).
C56_DX, C56_DY = 3.75, 4.75            # R1's C56 vs J10 pin 1, mirrored
R2_MOVES = {} if REV == 1 else dict(
    **{_r: (0.0, -9.0) for _r in "J5".split()},   # J5
    **{_r: (0.0, -7.0) for _r in "J2".split()},   # J2
    **{_r: (0.0, -5.0) for _r in "J3".split()},   # J3
    **{_r: (0.0, -3.0) for _r in "J4".split()},   # J4
    **{_r: (0.0, -9.25) for _r in "D2 D3 R1 R2".split()},   # j1esd: rigid with J1, so R1's THRU copper between them carries over
    **{_r: (-30.0, -10.2) for _r in "J8 U8 U2 C19 C59 C24 R8 C13 C22 C37 C20 C21 C23 C38".split()},   # input
    **{_r: (-22.0, -12.4) for _r in "K1 Q1 D4 R5 R36 R28 R15".split()},   # relay
    **{_r: (-26.0, 12.0) for _r in "U10 C44 R21 R39 R40 R38 C62 C41 D7 U12 C47 R22 C42".split()},   # pot
    **{_r: (-6.2, 13.6) for _r in "U6 C58 C9".split()},   # u6 + its 3V3 bulk
    **{_r: (-1.4, 10.2) for _r in "U7 R16 R17 R18 C39 C60 R9 R20 C8 C7 C40".split()},   # u7
    **{_r: (-6.0, -9.0) for _r in "C1 D5 R10".split()},   # jackprot
    **{_r: (-4.8, -14.2) for _r in "U9".split()},   # u9
    C43=(-2.0, -15.8),   # U9's bypass: east of pin 5 (+5V), 2.3 mm; U9's own shift lands it in J10
)
if REV != 1:
    # J8 TURNED 180 (see the netlist): pin 1 is the footprint's origin, so the turn about the
    # pad row is the origin moved onto pin 2 (one pitch, +x) and the part rotated
    _x8, _y8, _r8 = BOARD_NOTES["placements"]["J8"]
    BOARD_NOTES["placements"]["J8"] = (_x8 + 5.0, _y8, (_r8 + 180.0) % 360.0)
if REV != 1:
    # V5_PRE AT 0.4 (R2). L1 -> FB1 is ~47 mm across the board at 0.3 A, and the 56-deep
    # route took it thinner and longer than R1 did: 185 mOhm, 56 mV against quality A1's
    # 50 (R1: 100 mOhm, 30 mV). Width is the cheap lever; the path is the buck's layout.
    BOARD_NOTES["net_widths"]["V5_PRE"] = 0.4
    # J1 HALFWAY BETWEEN J5 AND J6 (user, 2026-10-29: "the USB C spaced halfway between the
    # TRS and power ports so it looks nicer from the outside"), centre to centre in y,
    # DERIVED: each body's centre is its placement's y (R1 geometry, all three). Z cannot
    # follow on a flat board -- the receptacle's mouth is 6 mm under the other two.
    _pl = BOARD_NOTES["placements"]
    R2_MOVES["J1"] = (0.0, (_pl["J5"][1] + R2_MOVES["J5"][1] + _pl["J6"][1]
                            + R2_MOVES.get("J6", (0.0, 0.0))[1]) / 2.0 - _pl["J1"][1])
    # C56 IS J10's 24 V BYPASS, so it moves with J10 -- but mirrored to the pin-6 end. R1's
    # spot relative to pin 1 (3.75 inboard, 4.75 north) is now cut off from that pin by the
    # THRU pair's J1 fanout, and under the row is J10's own housing and U3. At pin 6 the
    # same offset is open board, and its PWR_GND end lands over the B.Cu return lane.
    R2_MOVES["C56"] = (_J10_PADS[5] + C56_DX + GROW_X / 2.0 - _pl["C56"][0],
                       _J10_Y + C56_DY - _pl["C56"][1])
if REV != 1:
    # THE SOCKET LABELS ARE IN THE BOARD FILE'S mm (x right, y DOWN, R1's laminate), so they
    # follow their sockets by hand: x with the -X edge (GROW_X past R1's), y by the socket's
    # R2 move and the re-centre, flipped.
    BOARD_NOTES["silk_words"] = [
        (_t, _wx - (GROW_X - 12.0) / 2.0, _wy - (R2_MOVES[_t.split()[0]][1] + SHRINK_Y / 2.0), _f)
        for _t, _wx, _wy, _f in BOARD_NOTES["silk_words"]]
if REV != 1:
    # J5 0.55 -Y MORE, FOR STRING 10's CLAMP (branner, 2026-10-30): on the dropped board the
    # clamp at the bottom of its travel rolls to y -50.25 (world) at J5's -X/+Y body corner,
    # which stood at -50.10 (0.14 mm3). 0.55 = the 0.15 contact + 0.40, over the 0.3 fit;
    # it is all the room there is -- J5's courtyard is then 0.04 off C1's (0.59 gap before).
    # AFTER J1's derivation on purpose: J1 keeps its place (0.28 off J5/J6's exact middle,
    # which no one can see) and with it the frozen THRU pair. Nothing else on the board's
    # +Y band is over 3.9 tall in the clamp's x span (J8, turned, sits -X of it).
    R2_MOVES["J5"] = (R2_MOVES["J5"][0], R2_MOVES["J5"][1] - 0.55)
for _ref, (_dx, _dy) in R2_MOVES.items():
    _x, _y, _rot = BOARD_NOTES["placements"][_ref]
    BOARD_NOTES["placements"][_ref] = (_x + _dx, _y + _dy, _rot)
_sy = SHRINK_Y / 2.0
BOARD_NOTES["placements"] = {
    _ref: (_x, _y + _sy, _rot) for _ref, (_x, _y, _rot) in BOARD_NOTES["placements"].items()}
BOARD_NOTES["vias"] = [(_v[0], _v[1], _v[2] + _sy) + tuple(_v[3:]) for _v in BOARD_NOTES["vias"]]
BOARD_NOTES["tracks"] = [(_n, _l, _w, [(_x, _y + _sy) for _x, _y in _pts])
                         for _n, _l, _w, _pts in BOARD_NOTES["tracks"]]
BOARD_NOTES["repair_tracks"] = [(_n, _l, _w, [(_x, _y + _sy) for _x, _y in _pts])
                                for _n, _l, _w, _pts in BOARD_NOTES["repair_tracks"]]
BOARD_NOTES["repair_vias"] = [(_n, _x, _y + _sy) for _n, _x, _y in BOARD_NOTES["repair_vias"]]
# the invariant, as for GROW_X: an unmoved part keeps its distance to the -Y edge
for _ref, (_x, _y, _rot) in BOARD_NOTES["placements"].items():
    _dy = R2_MOVES.get(_ref, (0.0, 0.0))[1]
    assert abs((_y + BOARD_L / 2) - (_authored[_ref][1] + _dy + BOARD_L_R1 / 2)) < 1e-9, _ref

if REV != 1:
    # ── R2's NEW PARTS. Everything from here is in the frame the placements and tracks are in
    # at this point; _FX is that frame's distance from the laminate's centre.
    _FX = 4.75
    def _f(_x, _y, _rot=0.0):
        return (_x - _FX, _y, _rot)
    _pl = BOARD_NOTES["placements"]
    for _ref in "D1 R1 R2".split():
        del _pl[_ref]

    # THE BUCK LEFT THE -Y CORNER. It is BC's cell, 25 mm long, in the open strip north of D6,
    # inductor going +X: the 1.8 A rail then starts 20 mm from FB1 rather than 47.
    _BUCK = _f(-2.0, -16.9)[:2]
    _CELL = dict(CIN_1="C2", CIN_2="C17", CIN_A="C3", CIN_B="C18", CBOOT="C4", CVCC="C63",
                 RFBT="R11", RFBB="R12", COUT_1="C5", COUT_2="C64", COUT_HF="C65")
    _pl["U5"] = _BUCK + (0.0,)
    for _role, _ref in _CELL.items():
        _pl[_ref] = BC.at(_BUCK, 0.0, *(BC.CORE.get(_role) or BC.BULK[_role]))
    _pl["L1"] = BC.at(_BUCK, 0.0, *BC.BULK["L1"])
    BOARD_NOTES["tracks"] += BC.copper(_BUCK, 0.0, v_in="+24V", v_out="V5_PRE")
    BOARD_NOTES["vias"] += BC.vias(_BUCK, 0.0)
    _yl = _LANE_Y + _sy                                 # the PWR_GND lane's y here
    BOARD_NOTES["tracks"] += [
        # the rest of COUT
        ("V5_PRE", "F.Cu", 1.0, [BC.at(_BUCK, 0.0, BC.BULK["COUT_2"][0], -1.475)[:2],
                                 BC.at(_BUCK, 0.0, BC.BULK["COUT_HF"][0], -1.475)[:2]]),
        ("GND", "F.Cu", 1.0, [BC.at(_BUCK, 0.0, BC.BULK["COUT_2"][0], 1.60)[:2],
                              BC.at(_BUCK, 0.0, BC.BULK["COUT_HF"][0], 1.60)[:2]]),
        # the buck's feed, under D6: B.Cu off J7's 24 V post to the input link's via
        ("+24V", "B.Cu", 0.8, [(_J7_V + _g, _yl), (BC.at(_BUCK, 0.0, *BC.VIN_LINK[0])[0], _yl),
                               BC.at(_BUCK, 0.0, *BC.VIN_LINK[0])[:2]]),
        # the lane from D6's anode to R60, the star point, at the west end of the input slab
        ("PWR_GND", "F.Cu", 0.8, [(_D6_A + _g, _yl), _f(-12.0, _yl)[:2], _f(-12.0, -17.0)[:2]]),
        ("GND", "F.Cu", 0.8, [_f(-12.0, -15.4)[:2], _f(-12.0, -14.5)[:2],
                              BC.at(_BUCK, 0.0, BC.BULK["CIN_2"][0], 2.40)[:2]]),
        # 1.8 A: straight down off COUT and east on In2, under J7's shoulder and U3, to U15
        ("V5_PRE", "F.Cu", 1.0, [BC.at(_BUCK, 0.0, BC.BULK["COUT_2"][0], -1.475)[:2],
                                 _f(13.2, -19.25)[:2], _f(14.4, -19.25)[:2]]),
        ("V5_PRE", "In2.Cu", 1.2, [_f(13.2, -19.25)[:2], _f(14.4, -19.25)[:2], _f(15.2, -20.9)[:2],
                                   _f(35.0, -20.9)[:2]]),
        ("V5_PRE", "In2.Cu", 0.6, [_f(26.5, -20.9)[:2], _f(27.6, -19.8)[:2]]),
        ("V5_PRE", "In2.Cu", 0.9, [_f(35.0, -20.9)[:2], _f(35.9, -20.0)[:2], _f(35.9, -8.85)[:2],
                                   _f(43.0, -8.85)[:2],
                                   _f(43.0, -5.2)[:2], _f(43.6, -4.6)[:2]]),
        ("V5_PRE", "In2.Cu", 0.6, [_f(43.6, -4.6)[:2], _f(44.4, -4.55)[:2]]),
        ("V5_PRE", "F.Cu", 1.0, [_f(28.2, -19.3)[:2], _f(28.2, -18.5)[:2]]),
        ("V5_PRE", "F.Cu", 0.6, [_f(42.96, -5.45)[:2], _f(43.6, -4.6)[:2], _f(44.4, -4.55)[:2]]),
        ("V5_PRE", "F.Cu", 0.6, [_f(44.4, -4.55)[:2], _f(44.88, -3.1)[:2]]),
    ]
    BOARD_NOTES["vias"] += [("V5_PRE",) + _f(_x5, _y5)[:2] for _x5, _y5 in (
        (13.2, -19.25), (14.4, -19.25), (27.6, -19.8), (28.2, -19.3), (43.6, -4.6), (44.4, -4.55))]
    # J1's two VBUS lands, either side of the pair: U15's end, and In2 across to the other
    _jv = _f(46.2, -2.7)[:2], _f(46.2, 2.2)[:2]
    BOARD_NOTES["vias"] += [("J1_VBUS",) + _jv[0], ("J1_VBUS",) + _jv[1],
                            ("CC1",) + _f(44.95, -1.5)[:2], ("CC1",) + _f(44.95, 2.72)[:2]]
    BOARD_NOTES["tracks"] += [
        ("J1_VBUS", "F.Cu", 0.8, [_f(45.24, -5.45)[:2], _f(46.2, -4.5)[:2], _f(46.2, -2.7)[:2]]),
        ("J1_VBUS", "F.Cu", 0.55, [_jv[0], _f(47.2, -2.7)[:2]]),
        ("J1_VBUS", "In2.Cu", 1.0, list(_jv)),
        ("J1_VBUS", "F.Cu", 0.55, [_jv[1], _f(47.2, 2.2)[:2]]),
        # CC: U13 turned to face J1, B5 straight in, A5 under the pair
        ("CC2", "F.Cu", 0.15, [_f(46.9, 1.5)[:2], _f(45.55, 1.5)[:2], _f(45.55, 4.4)[:2],
                               _f(44.67, 4.4)[:2]]),
        ("CC1", "F.Cu", 0.15, [_f(46.9, -1.5)[:2], _f(44.95, -1.5)[:2]]),
        ("CC1", "In2.Cu", 0.15, [_f(44.95, -1.5)[:2], _f(44.95, 2.72)[:2]]),
        ("CC1", "F.Cu", 0.15, [_f(44.95, 2.72)[:2], _f(44.95, 3.7)[:2], _f(44.67, 4.0)[:2]]),
    ]
    _r61 = (36.8 - _FX, -17.7)
    BOARD_NOTES["tracks"] += [
        ("+24V_JACK", "F.Cu", 3.0, [(_p2[0] + _g, _p2[1] + _sy), (_r61[0] + 3.2, -16.8)]),
        ("+24V_JACK", "F.Cu", 1.3, [(_r61[0] + 3.2, -16.8), (_r61[0], -16.8)]),
        ("+24V_IN", "F.Cu", 1.3, [(_r61[0], -18.6), (_QS[0] + _g, _QS[1] + _sy)]),
    ]
    # U15's corner is too tight for the stitcher: its grounds get declared vias, pin 2's
    # under the package, the only side the V5_PRE feed leaves open
    BOARD_NOTES["vias"] += [("GND",) + _f(43.7, -2.4)[:2], ("GND",) + _f(44.0, -6.4)[:2],
                            ("GND",) + _f(41.9, -7.75)[:2], ("GND",) + _f(25.2, -18.45)[:2]]
    BOARD_NOTES["tracks"] += [
        ("GND", "F.Cu", 0.4, [_f(43.92, -3.1)[:2], _f(43.7, -2.4)[:2]]),
        ("GND", "F.Cu", 0.4, [_f(42.96, -6.4)[:2], _f(44.0, -6.4)[:2]]),
        ("GND", "F.Cu", 0.4, [_f(41.45, -6.75)[:2], _f(41.9, -7.75)[:2], _f(41.45, -8.75)[:2]]),
        ("GND", "F.Cu", 0.25, [_f(24.1, -24.1)[:2], _f(24.6, -24.1)[:2]]),
        ("GND", "F.Cu", 0.2, [_f(43.8, 3.45)[:2], _f(44.2, 3.45)[:2]]),
        # U13's ground pins go to C66's ground end, and its +3V3 pin down the lane that leaves
        ("GND", "F.Cu", 0.2, [_f(44.0, 3.45)[:2], _f(43.85, 3.05)[:2], _f(43.6, 2.5)[:2], _f(43.57, 1.75)[:2]]),
        ("+3V3", "F.Cu", 0.2, [_f(44.6, 3.45)[:2], _f(44.55, 3.15)[:2], _f(44.35, 2.9)[:2], _f(44.35, 2.05)[:2],
                               _f(44.53, 1.75)[:2]]),
        ("GND", "F.Cu", 0.25, [_f(25.6, -19.7)[:2], _f(25.6, -18.95)[:2], _f(25.2, -18.45)[:2]]),
    ]
    # (+24V_JACK's current is all in the declared copper above: what the router lays is U16's
    #  sense branch, and at 0.5 it had no way through)
    BOARD_NOTES["net_widths"].update({"V5_PRE": 0.6, "J1_VBUS": 1.0, "+24V_JACK": 0.25})
    _pl.update({
        "R60": _f(-12.0, -16.2, 90.0),
        "R3": _f(-8.9, -12.05), "R4": _f(-6.9, -12.2),     # J3's CC pull-downs: off the input slab
        "J8": _f(-26.75, 20.8, 180.0),                     # 2.0 -Y of the MX126 pads: belt clamp 9 passes behind it
        # R2-4: the shunt drops into the 24 V track's last leg
        "R61": _f(36.8, -17.7, 270.0),
        "D10": _f(20.0, -13.0), "U16": _f(25.1, -21.9, 90.0), "C70": _f(26.1, -18.1, 180.0),
        "R23": _f(20.4, -15.4, 180.0), "C45": _f(18.2, -15.4, 180.0),
        # R2-2, at J1, and its gate
        "U15": _f(44.1, -6.4), "R45": _f(46.9, -7.0, 90.0), "C55": _f(44.2, -8.75), "C71": _f(44.4, -3.1, 180.0),
        "C69": _f(50.5, -7.6), "U13": _f(44.0, 4.2, 180.0), "C66": _f(44.05, 1.75, 180.0), "R41": _f(46.1, 6.05),
        "R42": _f(43.85, 6.2), "R43": _f(42.6, 1.7, 90.0), "R49": _f(40.9, -1.4), "Q4": _f(38.7, 4.4, 90.0),
        "R54": _f(32.55, 2.6), "R44": _f(37.25, 1.6, 90.0), "Q5": _f(34.5, 5.0), "Q6": _f(40.4, 0.9, 180.0),
        "R46": _f(34.55, 2.7), "R47": _f(35.2, 1.6),
        "R37": _f(10.5, 10.5),                  # beside U12: out of U1's east-row lanes
        "R48": _f(17.6, 7.2), "R50": _f(20.2, 7.0), "R51": _f(20.45, 8.1),     # I2C2 up, by U1
        # the mux, on the pair's In2 run, and its bypass over pin 10
        "U14": _f(-3.0, 12.6), "C67": _f(-2.85, 14.65),
        # M43, on the hub's fourth port
        "U17": _f(-8.0, -0.8, 90.0), "C68": _f(-11.6, -5.7),
        "Q7": _f(-15.05, -5.3, 90.0), "R52": _f(-6.6, -5.1), "D9": _f(-14.5, -0.3, 90.0),
    })
    # The connections the router left boxed in, laid. Vias first, then copper, nets in turn.
    def _pts(*_p):
        return [_f(_x, _y)[:2] for _x, _y in _p]
    BOARD_NOTES["vias"] += [(_n,) + _f(_x, _y)[:2] for _n, _x, _y in (
        ("J1_VBUS", 41.65, 6.3), ("J1_VBUS", 33.9, 1.95),
        ("ROLE_ID_N", 42.84, 3.18), ("ROLE_ID_N", 38.05, 2.75),
        # pin escapes: U4's port 4 sits between the crystal's vias, POT_SCK starts under U10
        ("HUB_DN4_DM", 2.0, -5.75), ("HUB_DN4_DM", -5.35, -5.0),
        )]
    BOARD_NOTES["tracks"] += [
        ("HUB_DN4_DM", "F.Cu", 0.2, _pts((2.0, -4.94), (2.0, -5.75))),
        ("HUB_DN4_DM", "In2.Cu", 0.2, _pts((2.0, -5.75), (1.45, -5.2), (-5.15, -5.2), (-5.35, -5.0))),
        ("HUB_DN4_DM", "F.Cu", 0.2, _pts((-5.35, -5.0), (-6.09, -4.25), (-6.09, -3.28))),
        # the sense divider's tap on J1_VBUS, off C69
        ("J1_VBUS", "In2.Cu", 0.25, _pts((41.65, 6.3), (39.2, 6.3), (39.2, 4.05), (39.05, 3.9), (34.4, 3.9),
                                         (34.4, 2.45), (33.9, 1.95))),
        ("J1_VBUS", "F.Cu", 0.25, _pts((33.9, 1.95), (34.04, 2.7))),
        ("ROLE_ID_N", "F.Cu", 0.2, _pts((43.4, 3.45), (42.84, 3.18))),
        ("ROLE_ID_N", "In2.Cu", 0.2, _pts((42.84, 3.18), (42.2, 2.54), (38.26, 2.54), (38.05, 2.75))),
        ("ROLE_ID_N", "F.Cu", 0.2, _pts((38.05, 2.75), (37.75, 3.3), (37.75, 3.78))),
    ]
    BOARD_NOTES["match"] += [
        {"name": _name, "max_skew_mm": 8.3, "same_layer": _same, "max_vias": 2, "nets": _nets,
         "why": _why} for _name, _same, _nets, _why in (
            ("PI", True, ["PI_DP", "PI_DM"], "USB 2.0 high speed, U14 to the Pi: the west half of what was THRU"),
            # same_layer off for the same reason as HUB_DN1: the hub and U14 order DM/DP
            # oppositely (U14's channels are crossed for the THRU and PI pairs), so one
            # conductor has to pass the other on another layer.
            ("HUB_DN3", False, ["HUB_DN3_DP", "HUB_DN3_DM"],
             "USB 2.0 high speed, hub port 2 to U14: J1 as a host port. 480 Mbps is 2,080 ps a bit; "
             "the pin order forces the one layer change"),
            # CH340C is a 12 Mbps device, 83 ns a bit, on a pair about 15 mm long: layers do not matter
            ("HUB_DN4", False, ["HUB_DN4_DP", "HUB_DN4_DM"],
             "USB 2.0 full speed, hub port 4 to the flash bridge"))]
    # U14: J1's pair comes up from In2 east of the package, the Pi's goes down west of it; pins
    # in the U14 notes in _r2_ports. HUB_DN3 leaves pins 1 and 2 for the router.
    _ux, _uy = _f(-3.0, 12.6)[:2]
    _uv = dict(dp_e=(_ux + 2.75, _uy - 0.2), dm_e=(_ux + 1.75, _uy + 0.8),
               dm_w=(_ux - 1.85, _uy - 0.4), dp_w=(_ux - 2.65, _uy - 1.15))
    BOARD_NOTES["vias"] += [("THRU_DP",) + _uv["dp_e"], ("THRU_DM",) + _uv["dm_e"],
                            ("PI_DM",) + _uv["dm_w"], ("PI_DP",) + _uv["dp_w"]]
    _yp, _ym = 9.4 + _sy, 9.9 + _sy         # the run's two rails
    _cx = (-4.5, -11.3)
    BOARD_NOTES["tracks"] += [
        ("THRU_DP", "F.Cu", 0.2, [(_ux + 0.675, _uy - 0.25), _uv["dp_e"]]),
        ("THRU_DM", "F.Cu", 0.2, [(_ux + 0.675, _uy + 0.25), (_ux + 1.2, _uy + 0.25), _uv["dm_e"]]),
        ("PI_DM", "F.Cu", 0.2, [(_ux - 0.675, _uy - 0.25), (_ux - 1.15, _uy - 0.25), _uv["dm_w"]]),
        ("PI_DP", "F.Cu", 0.2, [(_ux - 0.675, _uy - 0.75), (_ux - 1.15, _uy - 0.75),
                                (_ux - 1.55, _uy - 1.15), _uv["dp_w"]]),
        ("THRU_DP", "In2.Cu", 0.25, [(_cx[0], _yp), (_uv["dp_e"][0] + 0.4, _yp),
                                     (_uv["dp_e"][0] + 0.4, _uy + 0.2), _uv["dp_e"]]),
        ("THRU_DM", "In2.Cu", 0.25, [(_cx[0], _ym), (_uv["dm_e"][0] + 0.9, _ym),
                                     (_uv["dm_e"][0], _ym - 0.9), _uv["dm_e"]]),
        ("PI_DM", "In2.Cu", 0.25, [_uv["dm_w"], (_uv["dm_w"][0], _ym - 1.0),
                                   (_uv["dm_w"][0] - 1.0, _ym), (_cx[1], _ym)]),
        ("PI_DP", "In2.Cu", 0.25, [_uv["dp_w"], (_uv["dp_w"][0], _yp - 0.9),
                                   (_uv["dp_w"][0] - 0.9, _yp), (_cx[1], _yp)]),
    ]

BOARD_NOTES["quality"] = {
    "decoupling": {"exempt": {
        "U10.6": "SHDN, a logic input strapped to +5V: it carries leakage only (1 uA, "
                 "AD8402 Rev. C and E, digital inputs). The supply pin is U10.11, with C44 beside it"}},
    "power_paths": [
        # the whole supply, ahead of the switch: two jack contacts in, one FET source
        {"net": "+24V_IN", "from": "J6.2", "to": ["Q2.3"], "amps": 6.67},
        {"net": "+24V_IN", "from": "J6.4", "to": ["Q2.3"], "amps": 3.34},   # one of two contacts
        # behind the switch. J7 heads the motor trunk (bus A's east feed, 2.9 A with ten
        # movers slewing); J10 is feed 2, two contacts at 2.7 A each -- motor_ctrl's own
        # record splits that into bus A's west feed, the Pi's buck and the lights
        {"net": "+24V", "from": "Q2.2", "to": ["J7.1"], "amps": 2.9},
        # ⚠ 3.8 A, NOT THE 5.4 THAT motor_ctrl's FOUR LOADS ADD UP TO: the supply is 6.67 A
        # and bus A is fed from both ends, so with J7 carrying its 2.9 A share there is
        # 3.77 A left for this connector whatever is switched on behind it.
        {"net": "+24V", "from": "Q2.2", "to": ["J10.1", "J10.6"], "amps": 3.8},
        {"net": "+24V", "from": "Q2.2", "to": ["F1.1"], "amps": 0.12},
        {"net": "+24V_OPT", "from": "F1.2", "to": ["J9.1"], "amps": 0.12},
        {"net": "+24V", "from": "Q2.2", "to": ["U5.5"], "amps": 0.1},
        # the board's own 5 V: 257 mA worst case (the budget at U5), through the bead
        {"net": "V5_PRE", "from": "L1.2", "to": ["FB1.1"], "amps": 0.3},
        {"net": "+5V", "from": "FB1.2", "to": ["U6.1"], "amps": 0.2},
        {"net": "+5V", "from": "FB1.2", "to": ["K1.1"], "amps": 0.04},
        {"net": "+5V", "from": "FB1.2", "to": ["J4.A4", "J4.B4"], "amps": 0.1},
        {"net": "+5V", "from": "FB1.2", "to": ["U2.3", "U7.5", "U8.5", "U9.5", "U11.5",
                                               "U10.11", "U12.5"], "amps": 0.02},
        # 3V3: the hub is the big one (100 mA), then the MCU with its PHY running
        {"net": "+3V3", "from": "U6.5", "to": ["U4.19", "U4.20"], "amps": 0.1},
        {"net": "+3V3", "from": "U6.5", "to": ["U1.1", "U1.13", "U1.17", "U1.31", "U1.32",
                                               "U1.50", "U1.51", "U1.67", "U1.68"],
         "amps": 0.06},
        {"net": "+3V3", "from": "U6.5", "to": ["U3.1", "U3.8", "U3.20", "U2.4"],
         "amps": 0.03},
    ],
    "not_power": {
        "PWR_GATE": "Q2's gate: 34 uA through the 330k / 150k divider",
        "PWR_PULL": "Q3's drain to the gate divider, the same 34 uA",
        "PWR_SW_UP": "a throw of the power button: 2.55 mA at most, through R33 + R34",
        "PWR_SW_DN": "the button's other throw, as PWR_SW_UP",
    },
    # A13 (cadkit/PCB_QUALITY.md): what the DESIGN leaves open, and how many nets each
    # repeated structure is on. The pass fails on any difference from the routed board.
    "unconnected": {
        "J[1-4].[AB]8": "USB-C sideband (SBU): USB 2.0 does not use it",
        "J2.[AB]5": "J2 is not a port: the far end of the pass-through to the Pi, no CC resistor (note at J2)",
        "J7.[34]": "the trunk head carries no data: ways 3 and 4 have no conductor",
        "U1": {
            "pins": ("2 3 4 8 9 10 11 14 15 16 19 22 23 24 29 30 33 34 37 40 41 42 43 44 45 46 47 54 55 56 57 59 64 65 66"
                     if REV == 1 else
                     "2 3 4 8 9 10 11 14 15 16 20 21 22 23 26 27 34 37 41 46 47 54 55 56 57 59 64 65 66"),
            "why": "GPIO this board gives no function: left open, firmware leaves it an input with pull-down"
        },
        "U4": {
            "pins": "2 5 6 7 8 13 16 17 18 21 22 23 24" if REV == 1 else "2 13 16 17 18 21 22 23 24",
            "why": "CH334F: downstream ports 3 and 4 (two of its four are used: the MCU and J4), and its LED / power-enable / mode pins, left at their defaults"
        },
        "U5.4": "LMR16006 SHDN: left open is enabled (internal pull-up)",
        "U6.4": "the maker's NC pin"
    },
    "net_groups": [
        {
            "name": "hub: upstream and two downstream pairs, six pins on six nets",
            "pins": [
                "U4.9",
                "U4.10",
                "U4.11",
                "U4.12",
                "U4.14",
                "U4.15"
            ],
            "nets": 6,
            "each": 1
        },
        {
            "name": "USB-C data: J1 and J2 are one pass-through pair, J3 and J4 a pair each",
            "pins": [
                "J[1-4].A[67]"
            ],
            "nets": 6
        },
        {
            "name": "each receptacle's A and B data contacts are the same pair",
            "pins": [
                "J[1-4].[AB][67]"
            ],
            "nets": 6
        },
        {
            "name": "digital pot: two channels, both ends and both wipers used; the two low ends share VMID",
            "pins": [
                "U10.[2-4]",
                "U10.1[2-4]"
            ],
            "nets": 5
        },
        {
            "name": "relay: two poles, each with its own common and energised contact; both rest contacts are the direct path",
            "pins": [
                "K1.[2-7]"
            ],
            "nets": 5
        },
        {
            "name": "I2S: five lines",
            "nets_like": "I2S_(MCK|CK|WS|SDI|SDO)",
            "count": 5
        },
        {
            "name": "three op-amp buffers and the inverter: four outputs, four nets",
            "pins": [
                "U7.1",
                "U8.1",
                "U9.1",
                "U11.1"
            ],
            "nets": 4,
            "each": 1
        },
        {
            "name": "power link: GND and 24 V twice, the button's two throws once",
            "pins": [
                "J10.[1-6]"
            ],
            "nets": 4
        },
        {
            "name": "inlet: two contacts a rail",
            "pins": [
                "J6.[1-4]"
            ],
            "nets": 2,
            "each": 2
        },
        {
            "name": "the MCU's two I2S units share one clock pair on purpose: I2S2 drives WS and CK, I2S3 listens",
            "pins": [
                "U1.35",
                "U1.53",
                "U1.36",
                "U1.58"
            ],
            "nets": 2,
            "each": 2
        },
        {
            "name": "the stereo ADC's two inputs take the one pickup signal",
            "pins": [
                "U2.13",
                "U2.14"
            ],
            "nets": 1,
            "each": 2
        }
    ],
    "pinouts": {
        "TYPE-C-31-M-12": (
            "Korean Hroparts TYPE-C-31-M-12 drawing rev A (2020.12.08), sheet 1 of 1: 'Recommend "
            "P.C.B Layout (component side)' land order A1/B12, A4/B9, B8, A5, B7, A6, A7, B6, A8,"
            " B5, B4/A9, B1/A12 = KiCad USB_C_Receptacle_HRO_TYPE-C-31-M-12's pad x order; pin "
            "table: A1/A12/B1/B12 GND, A4/A9/B4/B9 VBUS, A5/B5 CC, A6/B6 DP, A7/B7 DN; every "
            "board attaches nets by those names (read 2026-11-18)"
        ),
        "B6B-XH-A": "JST eXH.pdf p.5, Header / Top entry type: seen from the slotted wall, "
                    "No. 1 circuit is the right-hand post; KiCad's footprint has that wall "
                    "at -Y and pad 1 at -X. Way names are harness.PWR_LINK, the list "
                    "motor_ctrl J3 is built from. Read 2026-10-04",
        "B4B-XH-A": "the same JST drawing and KiCad family as the 6-way (eXH.pdf p.5). "
                    "J7: 1 +24V, 2 PWR_GND, 3 and 4 empty -- the instrument's order "
                    "(harness.py) with no data ways used",
        "NMJ6HCD2": (
            "Neutrik ST-NMJ6HCD2, Rev '-' (released 26.02.2021), sheet 1/1, view 'PCB-Layout "
            "(component side)': T / R / S holes 16.7 / 10.35 / 4 from the panel, TN / RN / SN "
            "16.23 below each; KiCad Jack_6.35mm_Neutrik_NMJ6HCD2 has T 0, R 6.35, S 12.7 (the "
            "same spacing). Board: T JACK_TIP, R JACK_RING, S and TN / RN / SN on AGND / GND "
            "(read 2026-11-18)"
        ),
        "KPJX-4S-S": (
            "Kycon KPJX-4S-S drawing rev A17 (08/15/22), sheet 1, Face Detail (1 TL, 2 TR, 3 BL, "
            "4 BR) and Recommended PCB Layout (bottom view); KPPX-4P plug rev A17 end view; Mean "
            "Well GST160A-SPEC p.3 R7B plug table: 1 and 4 +Vo, 2 and 3 -Vo, -V to AC FG. Mean "
            "Well's 1 and 2 are Kycon's 2 and 1, so Kycon 2 and 4 = +V. Board: 2 and 4 +24V_JACK,"
            " 1, 3 and SH PWR_GND (read 2026-11-18)"
        ),
        "THROW": (
            "KiCad 10 Jumper.pretty/SolderJumper-3_P1.3mm_Bridged12_RoundedPad1.0x1.5mm (sheet 1,"
            " the .kicad_mod): pads 1 / 2 / 3 at -1.3 / 0 / +1.3; an F.Cu strip and "
            "net_tie_pad_groups 1,2 bridge pads 1-2, pad 2 the common. Board: 1 PWR_SW_UP, 2 "
            "SW_SENSE, 3 PWR_SW_DN (read 2026-11-18)"
        ),
        "G6K-2F-Y-DC5": "Omron G6K-2F-Y datasheet p.6 (p. B-83 in the catalogue), terminal "
                        "arrangement, top view: coil 1 (+) / 8 (-); pole A COM 3, NC 2, "
                        "NO 4; pole B COM 6, NC 7, NO 5. Read 2026-09-30, re-read the "
                        "same day against the netlist contact for contact",
        "AO3400A": "AOS AO3400A datasheet rev 3 p.1, package drawing: 1 G, 2 S, 3 D. Read "
                   "2026-09-30",
        "SQD50P06-15L": "Vishay 69098 rev. E p.1: TO-252, seen from above with the leads "
                        "down, G left / D tab / S right = KiCad TO-252-2 pads 1 G, 2 D, "
                        "3 S. Read 2026-10-04",
        "2N7002": "CJ 2N7002 datasheet p.1 (LCSC C8545), marking diagram: 1 G, 2 S, 3 D",
        "CH32V307WCU6": "WCH CH32V303/305/307/317 datasheet V3.4 p.21, the CH32V307WCU6 "
                        "pin drawing, and V3.8 Table 3-1 QFN68 column (2026-09-21): 1 VBAT, "
                        "5 OSC_IN, 6 OSC_OUT, 7 NRST, 12 VSSA, 13 VDDA, 17/31/51/67 VIO, "
                        "18/49 VSS, 32/50/68 VDD, 25 PC5, 26 PB0, 27 PB1, 35 PB12, 36 PB13, "
                        "38 PB15, 39 PC6, 48 PA13/SWDIO, 52 PA14/SWCLK, 53 PA15, 58 PB3, 60 PB5, 61 PB6 = "
                        "USBHS_DM, 62 PB7 = USBHS_DP, 63 BOOT0, pad VSS; 20 PA4, 21 PA5 off the drawing 2026-10-07",
        "AD8402ARZ10": (
            "ADI AD8400/AD8402/AD8403 datasheet Rev. E, p.12 of 32, Figure 7 (AD8402 pin "
            "configuration) + Table 8 AD8402 Pin Function Descriptions: 1 AGND, 2 B2, 3 A2, 4 W2,"
            " 5 DGND, 6 SHDN, 7 CS, 8 SDI, 9 CLK, 10 RS, 11 VDD, 12 W1, 13 A1, 14 B1; note 1: "
            "every AGND to DGND; pads as KiCad's SOIC-14 -- U10 (output_panel, brain_board, "
            "output_board): 1/5 ground, 2/14 VMID, 3 RING_BUF_IN, 4 RING_GAIN, 6 SHDN high, 7/8/9"
            " POT_CS/SDI/SCK, 10 POT_RS, 11 +5V, 12 TIP_GAIN, 13 OUT_BUF_IN (read 2026-11-18, the"
            " analog.com PDF via web.archive.org)"
        ),
        "TLV9061IDBVR": "TI SBOS839N Table 5-1, SOT-23 (DBV) column: 1 OUT, 2 V-, 3 IN+, "
                        "4 IN-, 5 V+. Read 2026-09-30",
        "TS5A3159DCKR": "TI SCDS174 p.3 Pin Functions (DBV and DCK): 1 NO, 2 GND, 3 NC, "
                        "4 COM, 5 V+, 6 IN; IN low joins COM to NC. Board: 1 RING_GAIN "
                        "(stereo), 2 GND, 3 INV_OUT (balanced), 4 the ring buffer's "
                        "input, 5 +5V, 6 JACK_MODE. Read 2026-10-04",
        "PCM1808PWR": (
            "TI PCM1808 datasheet SLES177B (rev. Aug 2015) p.3, PW pinout figure + Pin Functions "
            "table: 1 VREF, 2 AGND, 3 VCC, 4 VDD, 5 DGND, 6 SCKI, 7 LRCK, 8 BCK, 9 DOUT, 10 MD0, "
            "11 MD1, 12 FMT, 13 VINL, 14 VINR; pads as KiCad's TSSOP-14 -- U2 (output_panel, "
            "brain_board, output_board): 3 +5V(_A), 4 +3V3(_A), 9 I2S_SDI, 10/11/12 GND (slave, "
            "I2S), 13+14 ADC_IN (read 2026-11-18)"
        ),
        "PCM5102APWR": (
            "TI PCM5102A datasheet SLAS859C (rev. May 2015) p.5 Pin Functions table (PW-20): 1 "
            "CPVDD, 2 CAPP, 3 CPGND, 4 CAPM, 5 VNEG, 6 OUTL, 7 OUTR, 8 AVDD, 9 AGND, 10 DEMP, 11 "
            "FLT, 12 SCK, 13 BCK, 14 DIN, 15 LRCK, 16 FMT, 17 XSMT, 18 LDOO, 19 DGND, 20 DVDD; "
            "pads as KiCad's TSSOP-20 -- U3 (output_panel, brain_board, output_board): 1/8/17/20 "
            "+3V3, 6 AUDIO_PROC, 7 DAC_OUT_R, 10/11/16 GND (read 2026-11-18)"
        ),
        "CH334F": "WCH CH334 datasheet V2.5 Table 1-3, the 4F column, re-read against "
                  "V2.91 2026-09-30: 1 OVCUR#, 3 XO, 4 XI, 5 DM4, 6 DP4, 7 DM3, 8 DP3, 9 DM2, 10 DP2, 11 DM1, 12 DP1, "
                  "14 DMU, 15 DPU, 16 RESET#, 19 V5, 20 VDD33, EP GND (the figure's "
                  "package labels are offset by one block: the table is the source)",
        "LMR16006XDDCR": "TI SNVSA24 section 6, Pin Functions (SOT-23-6): 1 CB, 2 GND, "
                         "3 FB, 4 SHDN, 5 VIN, 6 SW. Re-read 2026-10-04",
        "AP2112K-3.3TRG1": "Diodes DS39724 rev. 2-2 p.1 Pin Assignments and p.2 Pin "
                           "Descriptions, SOT25: 1 VIN, 2 GND, 3 EN, 4 NC, 5 VOUT. Board: "
                           "1 and 3 +5V, 2 GND, 4 alone, 5 +3V3. Read 2026-10-04",
        "TAXM8M4RFDCET2T": (
            "Yajingxin TAXM8M4RFDCET2T sheet (LCSC C403948, 1 page, no revision printed; page 1),"
            " 'Connection' drawing: crystal between 1 and 3, 2 and 4 marked GND; pads 1-4 "
            "counter-clockwise from bottom-left as KiCad Crystal_SMD_3225-4Pin. Board: 1 OSC_IN, "
            "3 OSC_OUT, 2 / 4 GND (read 2026-11-18)"
        ),
        "TAXM12M4RFBCCT2T": (
            "Yajingxin spec YJX/06 (revision page p.2: A/1 2020-5-1; issued 2026-08-26), p.7 "
            "'Outline Dimensions' internal view: the crystal joins pads 1 and 3, 2 and 4 are the "
            "case; pads 1-4 counter-clockwise from bottom-left as KiCad Crystal_SMD_3225-4Pin. "
            "Board: 1 HUB_XI, 3 HUB_XO, 2 / 4 GND (read 2026-11-18)"
        ),
        "PNR3015-150M": (
            "APV PNR series sheet, revised 2026-06-06, p.2 'Dimensions & Recommended Land "
            "Pattern' (PNR3015: a 1.00, b 1.10, c 2.70): two terminals, unpolarised; "
            "Steel:L_APV_PNR3015 has 2 pads. Board: 1 SW, 2 the output rail (read 2026-11-18)"
        ),
    },
    # A17 (cadkit/PCB_QUALITY.md): a connector whose pinout block is on the OTHER face,
    # and why. Way 1 is marked on the connector's own side in every case.
    "connector_labels": {
        "J6": {"back_only": "the labeller tries the connector's own side first and finds no free site there for its five-line block at 1.5 mm in the board's face within 40 mm of the part, flat or turned (run 2026-10-07, after the font change); the block is on the back, behind it"},
    },
    "waive": {
        # A1 reports one barrel and does not add parallel vias up. The tab has eight.
        "A1:+24V Q2.2>J10.1": "eight 0.3 mm vias join the tab to the B.Cu bar, two in each "
                              "paste window: 8 x 0.67 mm of equivalent barrel = 5.4 mm "
                              "against 2.0 mm for 3.8 A, and 4.12 mm if the whole supply "
                              "went this way; any four carry it",
        "A1:+24V Q2.2>J10.6": "as J10.1: the same eight vias",
        "A6:J2.A5": "J2 is not a port: it is the far end of a wire from J1 to the Pi's "
                    "gadget socket, with VBUS dead-ended on purpose (the note at J2). "
                    "Nothing behind it sources or sinks, so there is no VBUS for a CC "
                    "resistor to ask for; the player's computer sees J1's two pull-downs",
        "A6:J2.B5": "as J2.A5",
    },
    # The manual review, 2026-10-04. Each entry is the evidence, not a tick. Left OPEN on
    # purpose: M32 (the split of the trunk current between J7 and J10 rests on an
    # unmeasured motor current), M11 (CAD fit after the build), M35 (errata) and the
    # order-time items M12, M29, M30, M37, M42.
    "manual": {
        "M35": "read 2026-10-05. " + 'WCH publishes no errata sheet: its product page lists the datasheet and the reference manual (CH32FV2x_V3xRM) and nothing else, read 2026-10-05. ' + "The CH334F hub "
               "has a datasheet only (its product page was not found under that name). "
               "The USB chapter of the manual was read for motor_ctrl's M23 and holds "
               "here too",
        "M3": "24 V: in on J6's two +V contacts and back on its two -V contacts, out and "
              "back on J7 / J10 / J9, each pair side by side; measured on the routed "
              "board 2026-10-06, after the inlet's nets were corrected (track copper "
              "only, 1 oz): from J6's -V contacts the return is 12.5 mohm to J7, "
              "narrowest copper 1.5 mm; 4.1 mohm to J10's way 1 (1.5 mm) and 7.9 to "
              "its way 6 (1.0 mm, round the north of the row). The feed from the +V "
              "contacts to Q2 is 1.0 mohm, narrowest 4.2 mm. 5 V: the buck's output returns through R60 "
              "(0 ohm, the one join of PWR_GND and GND, beside C5), 0.5 mm from the lane "
              "to its pad; every load is on the GND planes (In1 whole, B.Cu) under its "
              "supply track. Before R60 that current left the board by a USB ground. "
              "C55, the inlet's 100 nF, is on 0.5 mm track from pin 2 (8.9 mm) and returns "
              "by 5.4 mm of 0.38 to 0.5 mm track to the jack's front north shell leg; a "
              "bypass ahead of the switch, carrying no load current",
        "M21": "one ground plane under the converters, joined to the power return at ONE "
               "point (R60, at x -36.6, y -29, the board's -X / -Y corner). What crosses "
               "the plane besides the board's own return: the share of the motors' "
               "return that comes back along the USB grounds instead of the trunk, about "
               "a tenth by conductor resistance, entering at J2 / J3 / J4 on the -X edge "
               "(x -42) and leaving at R60 on the same edge. The pickup terminals, their "
               "buffer and the ADC are at x -13 to +3, y +28, and the DAC and output "
               "stage at x +2 to +16: none lies between the sockets and R60, and each "
               "takes its reference from the plane under itself. The ADC's and DAC's "
               "analog supply pins are bypassed to that plane at the pins (A2). If motor "
               "noise is ever heard, R60 becomes a bead; that is why it is an 0603",
        "M1": "J6: Mean Well's R7B plug, 1 +V, 2 -V, 3 -V, 4 +V (GST160A-SPEC) in its own "
              "numbering = Kycon pins 2 and 4 +V, 1 and 3 -V, on a jack whose "
              "footprint was drawn from Kycon's land pattern; metered before first power (bring-up "
              "step 0). J10 <-> motor_ctrl J3: harness.PWR_LINK (24, GND, SW_UP, SW_DN, GND, 24), a "
              "6-way straight lead, both ends built from that list. J7 -> the trunk's far end: 24, "
              "GND, and two empty ways. J9 -> the optical board: 2-way here, 1 +24V_OPT, 2 GND; the "
              "optical board's J2 is a 4-way housing with ways 1 and 2 crimped in the same order "
              "(JST makes no 2-way SMT side-entry XH; the note at that J2). J1 / J2 / J3 / J4 are "
              "USB-C receptacles on stock C-to-C leads with D+ / D- tied across both rows. J8: two "
              "screw terminals, hot and ground, marked on the silk. J5: tip / ring / sleeve. The "
              "6-way cannot enter a 4-way or a 2-way",
        "M2": "D1 (DSS16) pad 1 = K on SW, anode on PWR_GND. D4 (1N4148WT) pad 1 = K on "
              "+5V, anode on RELAY_COIL: it conducts the coil's turn-off current back to "
              "the rail (it was fitted the other way round until this review). D6 "
              "(SMCJ24A) pad 1 = K on +24V. D8 (BZT52C10) pad 1 = K on SW_SENSE. D2 / D3 / "
              "D5 / D7 are bidirectional. No electrolytic or tantalum part",
        "M4": "U5 (LMR16006, SNVSA24): CIN 10 uF / 50 V 1206 + 100 nF / 50 V at the pin "
              "(asks 1-10 uF); COUT 2 x 22 uF / 16 V 0805, about 2 x 9 uF at 5 V of "
              "bias (asks 4.7-100 uF, ESR under 0.7 ohm); bootstrap 100 nF. U6 (AP2112K): 1 uF at IN "
              "(C58), 10 uF at OUT (C9) with the rail's other capacitors. Every capacitor "
              "on a 24 V net is a 50 V part; C1 / C41 at the jack are 100 V against 48 V "
              "phantom power; C48 on Q2's gate is 25 V against 7.5 V",
        "M5": "+24V_IN and +24V: Q2 60 V, U5 60 V operating, capacitors 50 V, F1 63 V, "
              "D6 (SMCJ24A, 1.5 kW) stands off 24 V, breaks down at 26.7-29.5 V and holds 38.9 V at "
              "its rated 38.6 A, 34.4 V at 20 A of surge (voltage_check.py says where that "
              "bound is from): under D1's 60 V and, on the optical board this rail feeds, under "
              "U13's 36 V operating limit, which is reached at 26.7 A. The brick's 24.72 V maximum "
              "is 2 V under the lowest breakdown. Pin by pin: A16. Q2's gate sees 7.5 V of its "
              "20 V; Q3's sees 10 V (D8) of its 20 V. R33 / R34 dissipate 31 mW each "
              "with the switch held off, in 0402 parts rated 62 mW. 5 V rail: 16 V "
              "capacitors, op-amps and switch 5.5 V, the pot 5.5 V. 3V3: the DAC (3.9 V "
              "absolute) is on 3V3, not 5 V. Jack: 100 V blocking capacitors, then 220 "
              "ohm and a 5 V clamp ahead of each buffer",
        "M6": "USB 2.0 high speed on four pairs, each a declared diff pair over the In1 "
              "plane, matched (verify: 4 groups, 0 problems). HUB_DN1 crosses once, on "
              "B.Cu, by construction (the note beside its tracks). I2S is 12.288 MHz MCK "
              "and 3 MHz BCK over 20-30 mm: not a length-matched bus",
        "M7": "U5: 0.765 V x (1 + 100k / 18.2k) = 4.97 V; 15 uH at 700 kHz gives 0.38 A of ripple, "
              "63 % of the IC's 0.6 A against the 30 to 40 % the sheet suggests (the smaller value "
              "is for saturation, M14); bootstrap 100 nF (the sheet's value; it was 10 nF); SHDN "
              "open = enabled; catch diode 60 V / 1 A. U6: EN tied to IN. U2 (PCM1808): MD0 = MD1 = "
              "0, slave; FMT = 0, I2S; SCKI from the MCU's MCK at 256 fS. U3 (PCM5102A): FMT = 0 "
              "I2S, DEMP = 0, FLT = 0, XSMT high, charge-pump and LDO capacitors at the sheet's "
              "values. U4 (CH334F): V5 tied to VDD33 for 3.3 V supply, as WCH allows; 12 MHz "
              "crystal; unused ports open. U10 (AD8402): SHDN high; RS on R38 / C62, released about 5 ms after "
              "the rail, so both wipers start at midscale. U12 (TS5A3159): IN from "
              "the MCU, COM to the ring buffer",
        "M8": "BOOT0: R7, 10 k to GND. NRST: R6 10 k to 3V3 and C54. Relay gate: R36, "
              "100 k to GND, so the relay is released (the direct, unprocessed path) "
              "while the MCU is in reset. JACK_MODE: R37, 100 k to GND, so the ring is "
              "the balanced inverse in reset. Hub: OVCUR# pulled high by R19; RESET#, "
              "PSELF and PGANG on WCH's internal pulls. U5 SHDN: open = on. Q3's gate: "
              "pulled up to 10 V from the inlet (R33 / R34 / D8) with no cable fitted, "
              "so the instrument is ON with the switch lead missing",
        "M9": "SWD on bare 1.5 mm pads TP1 SWDIO, TP2 SWCLK, TP3 NRST, TP4 GND, TP5 3V3, "
              "all named in silk. 24 V is probed on J7's through-hole pins, 5 V on J4's "
              "VBUS pins or K1 pin 1. The MCU is also reachable over USB through the hub",
        "M11": "finish.py's CAD check: 138 of 138 routed parts present in the CAD, "
               "every one where the CAD draws it. The lead's full build on main "
               "45eeb5b8 (2026-10-06) with this board's geometry: 1010 components, 0 "
               "unintended overlaps, the rotating-part sweep clean -- the board, its "
               "parts at their drawn heights, its mated plugs and its cables against "
               "the plastic and the fasteners round it. One M4 through the ear at its "
               "-X / -Y corner: a 4.5 mm cut in bare laminate outside the pours, so "
               "nothing is under the head. The ten unplated holes are the connectors' "
               "own locating pegs. Parts the fab cannot place: none (M30 is the tier)",
        "M10": "the jack (the one connector a player handles): 100 V capacitor, 220 ohm "
               "and a bidirectional 5 V clamp per conductor, proof against 48 V phantom "
               "power. The panel USB-C (J1): D2 / D3 on the pair, 8.6 and 10.5 mm along "
               "it with nothing between them and the connector. J3 / J4 / J2 are leads "
               "inside the instrument to our own boards: no clamps, by decision. J8 is a "
               "screw terminal inside the enclosure, hand-wired to the pickup: no clamp. "
               "24 V inlet: D6, and the supply's own limit; reverse polarity is prevented "
               "by the keyed 4-pin plug and the meter check (M1)",
        "M13": "U5, measured pad to pad on the routed board. C3 (100 nF) 0.6 mm from VIN "
               "and C2 (10 uF) 1.7 mm, both on one F.Cu rail; pin 2's ground leaves "
               "under the package straight to the ground lane, so the loop C3 -> VIN .. "
               "SW -> D1 -> lane -> pin 2 is about 7 mm of F.Cu with no via. D1's "
               "cathode 0.8 mm from SW. L1's SW pad 2.1 mm from the pin; the SW copper "
               "is three short declared tracks. C4 0.75 mm from CB and from SW. R12 / "
               "R11 0.5 and 0.7 mm from FB, the node 2.6 mm of track, sensing at C5. C5 "
               "1.15 mm from L1's output pad; C6 stays at the bead, 45 mm on. (Before "
               "this review the same parts stood 2.4-15 mm from their pins and C5 36 mm "
               "from the inductor.)",
        "M14": "L1 PNR3015-150M, 15 uH: ripple 5 x (1 - 5 / 24) / (15 uH x 700 kHz) = 0.38 A, peak "
               "0.257 A worst-case load + 0.19 = 0.45 A, against 1.40 A guaranteed / 1.80 typical "
               "saturation and 1.00 / 1.20 A rms (APV, 30 % drop). TI SNVSA24 9.2.2.2 on the "
               "inductor: 'Using a rating near 1.6 A will enable the LMR16006 to current limit "
               "without saturating the inductor. This is preferable to the LMR16006 going into "
               "thermal shutdown mode and the possibility of damaging the inductor if the output is "
               "shorted' -- advice, against a limit of 1.2 A typical / 1.7 max. So the guaranteed "
               "figure clears the typical limit and the typical one the maximum; in a held short "
               "the IC limits near 1.2 A, at about the part's rms rating, and its thermal cut-out "
               "cycles it. Shielded, beside a magnetic pickup's preamp",
        "M15": "U5 is internally compensated for ceramic output capacitors of 10 uF and "
               "up: about 18 uF effective fitted. U6 (AP2112K) is ceramic-stable from "
               "1 uF: 10 uF at its output. Headroom: 4.97 V less 40 mV in the bead "
               "against 3.3 V + 0.25 V. It dissipates 1.67 V x 0.18 A = 0.3 W worst "
               "case (0.18 W typical) in a SOT-23-5: about 70 C of rise at the worst",
        "M16": "the inlet is hot-plugged by design. Ahead of the switch there is only "
               "C55 (100 nF / 50 V), Q2 (60 V) and the sense divider; a ring to 48 V is "
               "inside all three. Behind it the rail is raised by Q2 at about 2 V/ms "
               "(C49 across gate and drain, 44 uA into it), so nothing downstream sees "
               "an edge: about 2 A of inrush per 1000 uF on the trunk. J9 / J7 / J10 are "
               "plugged with the supply off",
        "M17": "FB1 BLM18KG601SN1D: 600 ohm at 100 MHz, 150 mohm, rated 1.3 A against "
               "0.26 A (the 200 mA part it replaces was past its rating). Between 18 uF "
               "on one side and 10 uF + the rail's bypass on the other, with 150 mohm in "
               "series, the pair is damped (Q about 0.9)",
        "M18": "the board's 3V3 and 5 V rise together from one buck. The Pi and the "
               "optical board are powered separately, and what joins them to this board "
               "is USB (pairs through the hub, which is built for it) -- VBUS from the "
               "panel and from the Pi is dead-ended here on purpose (the notes at J1 / "
               "J2 / J3), so neither can back-feed this board's 5 V. The switch lines on "
               "J10 are pulled from this board's inlet only",
        "M19": "Q2 (SQD50P06-15L): gate driven to -7.5 V by R32 / R31, 15-20 mohm there; "
               "0.76 W at the supply's full 6.67 A. Off when Q3 is off (R32 to source). "
               "Q3 (2N7002): 10 V on its gate when on. Q1 (AO3400A): 3.3 V on its gate "
               "against a 1.45 V maximum threshold, 21 mA of coil; held off in reset by "
               "R36",
        "M20": "no I2C and no CAN here. USB: CC resistors per port role (A6). I2S: the "
               "clock tracks are 20-30 mm, a small fraction of an edge's length, so no "
               "series resistors. The I2S clocks reach two MCU pins each (I2S2 out, "
               "I2S3 in) as short stubs at the package",
        "M22": "four TLV9061, all single, all used: three followers and one unity "
               "inverter about VMID (2.5 V, from R17 / R18 with C40). Inputs and "
               "outputs stay inside the 0-5 V rails by construction (rail-to-rail "
               "parts, signals biased at mid-rail). Each output drives its cable "
               "through 220 ohm, which isolates the capacitance",
        "M23": "panel port J1: clamps on the pair (M10), 5k1 on each CC, VBUS not "
               "connected. Hub (self-powered, 3.3 V): upstream on J3 with 5k1 per CC, "
               "downstream J4 with 56 k pull-ups per CC and VBUS from this board's 5 V "
               "(limited by the buck, M36), 100 nF on it at the connector (C57). The "
               "MCU hangs on hub port 1 with no connector: its high-speed PHY is "
               "internal and its speed is set in software (datasheet 2.5.22), so there "
               "is no external pull-up to fit. Port 1's pair has no via on one "
               "conductor and two on the other: recorded at the pair",
        "M24": "Y1 (8 MHz, CL 12 pF): 15 pF each side = 7.5 + about 4.5 pF of pin and "
               "track. Y2 (12 MHz, CL 12 pF) has NO external capacitors: the CH334 has "
               "about 16 pF on each of XI and XO inside it and WCH says to fit none "
               "(CH334/CH335 datasheet V2.91, 6.1) -- 8 in series + about 4 = 12. The "
               "two 15 pF parts that stood there were removed 2026-10-06",
        "M25": "U1 and U4: exposed pads on GND with vias to the plane (A8). Q2: the tab "
               "is its drain, on eight vias to a 2.6 mm B.Cu bar and the F.Cu land: "
               "0.76 W at 6.67 A, about 0.2 W at the 3.5 A the instrument is budgeted "
               "to draw. U6: 0.3 W worst case through its leads (M15)",
        "M26": "I2S_SDO: MCU pin 38 (PB15, I2S2_SD, transmit) to the DAC's DIN. I2S_SDI: "
               "the ADC's DOUT to MCU pin 60 (PB5, I2S3_SD, receive). It used to land "
               "on PB14, which is not an I2S pin on this part. POT_SDI: MCU out to the "
               "pot's SDI; the 14-lead pot has no data output",
        "M27": "BOOT0: R7 only. SWDIO / SWCLK: a test pad each. NRST: R6, C54, a test "
               "pad. PA15, PB3 (I2S3) are plain GPIO at reset on this RISC-V part: SWD "
               "is two-wire, so they are not debug pins. The hub's strap pins are open",
        "M28": "CH32V307WCU6 is the QFN68 column (not the VCT6's LQFP100 numbering). "
               "TS5A3159DCKR is the SC-70 with IN on pin 6. PCM1808PWR / PCM5102APWR "
               "are the TSSOPs. AP2112K is the SOT-25. Each read against the footprint "
               "the board places (quality.pinouts)",
        "M31": "the jack, the screw terminal's hot and ground, each connector's name and "
               "the five SWD pads are in silk at 1.0 mm or more. Diode cathodes and IC "
               "pin 1 are the KiCad footprints' own marks, outside the bodies",
        "M33": "5 V: 257 mA at the doubled worst case against the buck's 600 mA (the "
               "itemised table at U5). 3V3: MCU 22 mA, ADC 19, DAC 31, hub up to 100, "
               "pulls 5: about 0.18 A through a 600 mA regulator. 24 V: this board's "
               "own draw is under 0.1 A; the rest passes through to J7 / J10 / J9 on "
               "copper checked for it (A1)",
        "M34": "MCU (3.3 V) to the 5 V pot: the AD8402's input-high is 2.4 V at "
               "VDD = 5 V (Rev. C and E, digital inputs). Its CS rests at 3.0 V on R39 / R40, inside "
               "the MCU pin's 3.6 V. MCU to the analog switch: the TS5A3159 needs 2.4 V at 5 V (the "
               "SN74LVC1G3157 it replaces needed 3.5 V and would not have switched). "
               "MCU to both converters: all 3.3 V. The DAC's XSMT, the ADC's mode "
               "pins: tied",
        "M36": "J9 (the optical board, a thin lead): F1, 1 A. J4's VBUS: the buck's own "
               "limit, behind a 1.3 A bead. J7 and J10 are the trunk itself: limited "
               "by the supply (6.67 A), on copper sized for all of it at the inlet and "
               "3.8 / 2.9 A at each outlet; the contact loading is M32",
        "M38": "ceramics larger than 0805 are C2 (1206, in the buck cell, lying "
               "parallel to the nearest edge) and the two 100 V jack capacitors. All "
               "connectors are on the panel edge or reachable from above",
        "M39": "MCU: unused GPIO open, set by firmware; PB14 (the old ADC data pin) is "
               "one of them now. Hub: ports 3 / 4 and the LED / strap pins open, as "
               "WCH's sheet allows. Pot: no unused pin (SHDN strapped high, RS on its own reset network). U5 SHDN open (= on). J1 / J2 / J3 "
               "VBUS pins dead-ended on purpose",
        "M40": "the generator carries it beside each value: the feedback divider, the "
               "bead, the soft-start parts, the relay's default state, the CC "
               "resistors, the crystal capacitors, the buck cell's placement and why "
               "the ground domains are not tied here",
        "M41": "the power button is debounced by R35 / C50 (10 k x 100 nF = 1 ms) ahead "
               "of Q3, and Q2's own gate network (0.1 s) behind it. The button is a "
               "latching 2P2T rated 12 V / 0.3 A: it switches 10 V (D8) at 2.6 mA. No "
               "other contact on this board",
    },
}

if REV != 1:
    # ── R2's notes. Each replaces R1's text outright; R1's stays above, for the board in hand.
    BOARD_NOTES["silk_legend"] = True
    _q = BOARD_NOTES["quality"]
    # A CEILING, not one route's number: 10 of 11 nudged routes keep I2C2_SDA under 5.0 (4.42
    # the widest), and e10 ran it over a 5.75 cut beside U1's pins 31 / 32 (2026-11-05)
    _q["return_slot_ok"] = {
        "I2C2_SDA": {"mm": 6.5,
                     "why": "U13's (TUSB320) configuration bus: written once after power-up "
                            "(Try.SNK, 1.5 A) at 400 kHz at most, open drain on a pull-up -- "
                            "edges of a hundred ns or more, so a few mm round a cut in the "
                            "plane is nothing to it; the clock beside it stays under 5.0"}}
    # ROLE_INT_N's closure is held to its OWN bounds, not waived (lead, 2026-11-05): the router
    # skips this long net on e8 and e10 and close_last joins U1.23 to U13 at 1.6x / 1.8x of a
    # 24.7 mm straight line (39.9, 44.3 mm). Past 2.0x or 50 mm it fails like any other net.
    _q["closure_limits"] = {
        "ROLE_INT_N": {"ratio": 2.0, "max_mm": 50.0,
                       "why": "U13's (TUSB320) INT_N: open drain on a pull-up, read when a "
                              "cable's role changes -- a slow line, and a long net the "
                              "router skipped and close_last joined pin to pin, not a short "
                              "gap closed the long way round"}}
    _q["power_paths"] = [_e for _e in _q["power_paths"]
                         if _e["net"] != "V5_PRE" and _e.get("to") != ["U5.5"]
                         and not (_e["net"] == "+24V_IN" and _e["from"] in ("J6.2", "J6.4"))]
    for _e in _q["power_paths"]:
        if _e["net"].startswith("+24V") and _e.get("to") in (["F1.1"], ["J9.1"]):
            _e["amps"] = 0.30                       # optical R2's worst case
    _q["power_paths"] += [
        {"net": "+24V_JACK", "from": "J6.2", "to": ["R61.1"], "amps": 6.67},
        {"net": "+24V_JACK", "from": "J6.4", "to": ["R61.1"], "amps": 3.34},
        {"net": "+24V_IN", "from": "R61.2", "to": ["Q2.3"], "amps": 6.67},
        {"net": "+24V", "from": "Q2.2", "to": ["U5.2"], "amps": 0.40},
        {"net": "V5_PRE", "from": "L1.2", "to": ["FB1.1"], "amps": 0.3},
        # 2 % of 5 V: quality's name reader takes "+5V", not "V5_PRE", so it fell back to 50 mV
        {"net": "V5_PRE", "from": "L1.2", "to": ["U15.1"], "amps": 1.5, "max_drop_mv": 100.0},
        {"net": "J1_VBUS", "from": "U15.6", "to": ["J1.A4", "J1.A9"], "amps": 1.5},
    ]
    _q["unconnected"]["J2.[AB]5"] = ("J2 is not a port: the far end of the path to the Pi, no CC "
                                     "resistor (note at J2)")
    del _q["unconnected"]["U5.4"]
    _q["unconnected"]["U5.8"] = "LMR33630 PG: open drain, nothing here wants it"
    _q["unconnected"]["U13.3"] = "PORT open: DRP (TUSB320 s7.4; firmware sets Try.SNK over I2C)"
    _q["unconnected"]["U16.3"] = "INA226 Alert: polled over I2C, the governor reads it, nothing interrupts"
    _q["unconnected"]["U17"] = {"pins": "7 8 9 10 11 12 15",
                                "why": "CH340C: no modem lines, R232 has its own pull-down (DS p.4)"}
    for _g in _q["net_groups"]:
        if _g["name"].startswith("USB-C data") or _g["name"].startswith("each receptacle"):
            _g["nets"] = 8                          # J1 and J2 are separate pairs now, across U14
    _q["net_groups"][[_g["name"][:10] for _g in _q["net_groups"]].index("USB-C data")]["name"] = (
        "USB-C data: J1 and J2 either side of U14, J3 and J4 a pair each")
    _q["decoupling"]["exempt"].update({
        "U16.8": "INA226 VBUS: a sense input, 10 uA",
        "U16.9": "INA226 IN-: a sense input",
        "U16.10": "INA226 IN+: a sense input",
        "J6": "+24V_JACK is 5 mohm from C55 through R61",
        "U17.16": "CH340C VCC: tied to V3 (pin 4), C68 beside it, 6 mm: 20 mA at 12 Mbit/s",
    })
    _q["pinouts"].update({
        "LMR33630BRNXR": "TI LMR33630 SNVSAN3F table 6-1, RNX VQFN: 1 PGND 2 VIN 3 SW 4 BOOT 5 VCC "
                         "6 AGND 7 FB 8 PG 9 EN 10 VIN 11 PGND 12 SW; the same pins as elec/buck_cell.py "
                         "and the optical board's U13, EN on VIN",
        "SWPA5040S4R7MT": (
            "Sunlord SWPA Series catalogue (revised 2023/06/01; LCSC C84608's copy via "
            "web.archive.org, C48496's own link is gone) p.2 Fig.3 + Recommended Land Pattern, "
            "SWPA5040S row: two terminals, unpolarised, a 2.3 / b 1.4 / c 4.2. KiCad "
            "L_Sunlord_SWPA5040S: pads 1.4 x 4.2 at +-1.85 (a 2.3 gap), the same. Board: 1 the "
            "switch node, 2 the output rail (read 2026-11-18)"
        ),
        "TUSB320LAIRWBR": (
            "TI TUSB320LAI/HAI datasheet SLLSEQ8D (rev. May 2017) p.3 RWB X2QFN-12 top view + Pin"
            " Functions table, TUSB320LA column: 1 CC1, 2 CC2, 3 PORT, 4 VBUS_DET, 5 ADDR, 6 "
            "INT_N/OUT3, 7 SDA/OUT1, 8 SCL/OUT2, 9 ID, 10 GND, 11 EN_N, 12 VDD; land "
            "Steel:Texas_RWB0012A off drawing 4221631/B (pp.35-37) -- U13 (output_panel): 3 open "
            "(DRP), 4 via R41 910k, 5 R42 up (I2C 0x67), 11 GND, 12 +3V3 (read 2026-11-18)"
        ),
        "TS3USB221RSER": (
            "TI TS3USB221 datasheet SCDS220M (rev. Nov 2024) p.3 Figure 4-2 (RSE top view) + "
            "Table 4-1 Pin Functions: 1 1D+, 2 1D-, 3 2D+, 4 2D-, 5 GND, 6 OE#, 7 D-, 8 D+, 9 S, "
            "10 VCC; p.12 Table 7-1 truth table; pads as KiCad's Texas_UQFN-10_1.5x2mm -- U14 "
            "(output_panel): 6 GND, 9 ROLE_ID_N, 10 +3V3; U17/U38 (brain_board), U17 "
            "(output_board): 10 +3V3D; pairs crossed consistently (read 2026-11-18)"
        ),
        "TPS2553DBVR": "TI SLVS841F p.5, DBV: 1 IN 2 GND 3 EN (active high on the 2553) 4 FAULT# 5 ILIM 6 OUT",
        "INA226AIDGSR": (
            "TI INA226 datasheet SBOS547C (rev. Aug 2026) p.3 Figure 4-1 (DGS VSSOP-10) + Table "
            "4-1 Pin Functions: 1 A1, 2 A0, 3 Alert, 4 SDA, 5 SCL, 6 VS, 7 GND, 8 VBUS, 9 IN-, 10"
            " IN+; pads as Steel:MSOP-10_3x3mm_P0.5mm_Tight -- U16 (output_panel, brain_board, "
            "output_board): 1/2/7 GND, 6 +3V3, 10 IN+ supply side (+24V_JACK / VIN_BUS), 8+9 load"
            " side (read 2026-11-18)"
        ),
        "CH340C": "WCH CH340DS1-EN V3C pp.3-4, SOP16: 1 GND 2 TXD 3 RXD 4 V3 5 UD+ 6 UD- 13 DTR# 14 RTS# "
                  "15 R232 16 VCC",
        "AO3401A": "AOS AO3401A Rev 3.1 p.1 SOT23: 1 G, 2 S, 3 D",
        "2N7002": (
            "CJ (JSCJ) 2N7002 datasheet J, Sep 2016 (LCSC C8545) p.1 SOT-23 pin legend: 1 GATE, 2"
            " SOURCE, 3 DRAIN; pads as KiCad's SOT-23 -- Q5/Q6 (output_panel): S GND, "
            "cross-coupled G/D; Q210/Q212/Q214/Q215 (brain_board, output_board): S GND; Q203: G "
            "SW_GATE, S PWR_Q3_SRC, D PWR_PULL (read 2026-11-18)"
        ),
        "MX128-5.0-02P-Y": (
            "MAX (Cixi Maixu) drawing MX128-5.0-XXP, 22.09.14, sheet 1/1, 'PCB Layout' view: 5.00"
            " pitch, O1.40 holes, first hole 3.10 from the body end; the maker numbers no pin. "
            "Footprint pad 1 at 0, pad 2 at +5.0. Two-way: 1 GND, 2 PICKUP_HOT (read 2026-11-18)"
        ),
        "SMF24A": (
            "Jingdao SMF series datasheet 2020.10 (SOD123FL-TVS-SMF5.0A~SMF440A-200W, LCSC "
            "C169430) p.1 PINNING table: 1 cathode, 2 anode; pads as KiCad's D_SOD-123F (pad 1 = "
            "cathode) -- D10 (output_panel): 1 +24V_IN, 2 GND; D201 (brain_board, output_board), "
            "D1 (brain): 1 VIN_BRAIN, 2 GND (read 2026-11-18)"
        ),
    })
    _q["waive"].update({
        "A1:+24V_JACK J6.2>R61.1": "the neck at R61's 0805 land, 3 mm long: the land sets it. "
                                   "1.6 W/m of rise for 6.67 A over 3 mm, into copper on both sides",
        "A1:+24V_JACK J6.4>R61.1": "as J6.2",
        "A1:+24V_IN R61.2>Q2.3": "as J6.2: 1.3 mm for 2 mm, between R61's land and Q2's source pad",
    })
    _m = _q["manual"]
    _m["M29"] = ("four layers, 1.6 mm, 1 oz outside and 0.5 oz inside: JLCPCB's standard table, read 2026-10-04 "
                 "(A12 measured against it). Two-pad balance read off the routed board, 2026-11-01: no 0402 or SOD-523 "
                 "has one pad in a pour and not the other. Widest track difference: C18 0.4 + 0.7 against 0.25, R32 0.5 "
                 "+ 0.5 against 0.25, D8 0.5 x 2 against 0.25. All tracks, 0.7 the widest against a 0.56 pad; left as "
                 "they are")
    _m["M6"] = ("USB 2.0 high speed on six pairs (HUB_UP, HUB_DN1, HUB_DN2, HUB_DN3, THRU, PI) and one full-speed "
                "(HUB_DN4, to the CH340C), each declared over the In1 plane; verify: 7 groups, 0 problems, worst skew "
                "3.91 mm. HUB_DN1 and HUB_DN3 change layer because their pin orders oppose; HUB_DN4 does not matter at "
                "12 Mbps. I2S is 12.288 MHz MCK and 3 MHz BCK: not a length-matched bus")
    _m["M11"] = ("finish.py's CAD check on the routed R2 board; the cached gate on this branch: 1046 components, 0 "
                 "unintended overlaps, the rotating-part sweep and the carriage travel clean; check_overlaps "
                 "--full (belts in): 1056 components, 0 unintended")
    _m["M13"] = ("U5, the shared LMR33630 cell (elec/buck_cell.py), measured on the routed board: C3 and C18 (100 nF) "
                 "0.75 and 1.2 mm from the VIN pins either side, C2 and C17 (10 uF) behind them on F.Cu; C4 0.8 mm from "
                 "BOOT; C63 0.65 mm from VCC. The cell stands on GND, not PWR_GND, with R60 the star")
    _m["M2"] = ("D4 (1N4148WT) and D9 (DSS16) pad 1 = K, D10 (SMF24A) pad 1 = K on +24V_IN. Q4 and Q7 "
                "(AO3401A) source on +3V3; Q5 and Q6 (2N7002) source on GND. " + _m["M2"].split("D4 (1N4148WT)")[1].split(". ", 1)[1])
    _m["M4"] = ("U5 (LMR33630BRNXR, buck_cell.py): two input pairs C3 and C18 at pins 2 / 1 and 10 / 11, "
                "bulk C2 and C17, 10 uF / 50 V 1206; C4 bootstrap on pins 3 / 4; C63 on VCC")
    _m["M7"] = ("U5: 1.0 V x (1 + 100k / 24.9k) = 5.02 V; 4.7 uH at 1.4 MHz gives about 0.77 A of "
                "ripple at 24 V in, peak 2.2 A at 1.8 A out, against 3.50 A Isat")
    _m["M14"] = ("L1 SWPA5040S4R7MT: Isat 3.50 A min against the LMR33630's 2.9-4.1 A low-side limit "
                 "(buck_cell.py); DCR 39 mohm, 0.13 W at 1.8 A. Shielded")
    _m["M15"] = ("U5 is internally compensated: COUT C5, C64 (22 uF / 16 V 0805) and C65, as the "
                 "optical board's U13. U6 unchanged: 0.3 W worst case through its leads")
    _m["M16"] = ("the inlet is hot-plugged by design. Ahead of the switch: C55 (100 nF / 50 V), Q2 "
                 "(60 V), the sense divider, and on R2 U16, rated 40 V. A ring toward 49 V meets D10 "
                 "(SMF24A, VBR 29.5 max, VC 38.9 at 5.1 A): with a 2 uH lead and C55, Z about 4.5 ohm, "
                 "about 4.3 A and 37 V. Behind the switch the rail is raised by Q2 at about 2 V/ms "
                 "(C49 across gate and drain), as on R1. J9 / J7 / J10 are plugged with the supply off")
    _m["M18"] = ("the board's 3V3 and 5 V rise together from one buck. The Pi and the optical board "
                 "are powered separately. J2's VBUS is dead-ended on purpose. J1's is live only "
                 "through U15, which blocks reverse current (95-190 mV comparator) and is held off by "
                 "Q5 while a host's VBUS is on the port, so J1 cannot back-feed V5_PRE. The switch "
                 "lines on J10 are pulled from this board's inlet only")
    _m["M20"] = ("I2C2 on U1 (PB10, PB11): U13 at 0x67, U16 at 0x40, 4k7 up (R50, R51), about 30 mm. "
                 "No CAN. USB: CC per port role (A6). I2S as R1: 20-30 mm clocks, no series "
                 "resistors, short stubs at the package")
    _m["M21"] = ("one ground plane, joined to the power return at ONE point, R60, at the west end of "
                 "the buck's input slab. The buck stands on the plane (its heat, M25), so what crosses "
                 "R60 is the buck's own 24 V return, about 0.4 A, and the USB-ground share of the "
                 "motors' return, about a tenth by conductor resistance, entering at J2 / J3 / J4 on "
                 "the -X edge. Neither path passes the converters at +Y. The hot loops are on F.Cu, "
                 "inside the cell. If motor noise is ever heard, R60 becomes a bead; it is an 0603")
    _m["M23"] = ("panel port J1, dual role: clamps on the pair (M10), U13 on CC, U14 selecting Pi or "
                 "hub port 3 from ROLE_ID_N, which rests on the Pi. U15 sources 1.5 A from V5_PRE. "
                 "Hub (self-powered, 3.3 V): upstream on J3 with 5k1 per CC, downstream J4 with 56 k "
                 "pull-ups and VBUS from this board's 5 V, 100 nF at the connector (C57); port 4 is "
                 "the flash bridge. The MCU hangs on hub port 1 as R1, its pair recorded at the pair")
    _m["M25"] = ("U1 and U4: exposed pads on GND with vias to the plane (A8). Q2: as R1. U6: 0.3 W "
                 "worst case. U5: about 1.35 W at 1.8 A out, 24 V in (SNVSAN3F fig 9-15, 9-17, "
                 "extrapolated from 1.1 W at 1.4 A); 57-60 C/W on the cell's copper (buck_cell.py) is "
                 "about 80 C of rise, about 125 C at 45 C ambient: at the limit with a device drawing "
                 "the full 1.5 A in a hot room, thermal shutdown at 170 C. Normal 0.3 A load: 0.9 W, "
                 "about 100 C. U15: 135 mohm x 1.5 A squared, 0.3 W. R61: 0.22 W of 1 W at 6.67 A")
    _m["M33"] = ("5 V: 0.3 A at the doubled worst case plus J1's 1.5 A, 1.8 A against the buck's 3 A. "
                 "3V3: MCU 22 mA, ADC 19, DAC 31, hub up to 100, CH340C 20, U13 / U14 / U16 under 1, "
                 "pulls 5: about 0.2 A through a 600 mA regulator. 24 V: this board's own draw is "
                 "0.4 A at J1's full load; the rest passes through on copper checked for it (A1)")
    _m["M36"] = ("J9: F1, 1 A. J1's VBUS: U15, 1.61-1.80 A, constant current, FAULT# to U1. J4's VBUS: "
                 "behind the 1.3 A bead. J7 and J10 are the trunk itself: limited by the supply, on "
                 "copper sized for all of it at the inlet and 3.8 / 2.9 A at each outlet; contact "
                 "loading M32")
    _m["M38"] = ("ceramics larger than 0805 are C2 and C17 (1206, in the buck cell, along the row) and "
                 "the two 100 V jack capacitors. All connectors are on the panel edge or reachable "
                 "from above")
    _m["M43"] = ("R2. J3 -> U4 hub port 4 -> U17 CH340C -> U1 USART1, PA9 TX / PA10 RX. The Pi holds "
                 "DTR# low (Q7 lifts BOOT0 over R7), pulses RTS# low (D9 pulls NRST), and the ROM "
                 "loader answers, as on optical R2. No firmware of ours is involved, so a bad image "
                 "is no obstacle; a dead bridge leaves the board booting normally. TP1-TP5 stay as "
                 "clip-on pads for bring-up. Sources: CH340DS1-EN V3C, CH32V307 RM, optical M43")
    # R1's words for these four named the LMR16006, its catch diode D1 and BOOT0 on R7 alone
    def _r2(item, old, new):
        assert old in _m[item], (item, old)
        _m[item] = _m[item].replace(old, new)
    _r2("M5", "Q2 60 V, U5 60 V operating", "Q2 60 V, U5 (LMR33630) 36 V operating, 38 V "
        "absolute, U16 40 V behind D10 (M16)")
    _r2("M5", "under D1's 60 V and, on the optical board this rail feeds, under U13's 36 V "
        "operating limit, which is reached at 26.7 A",
        "under U5's 36 V operating limit here and the optical board's U13 alike, which is "
        "reached at 26.7 A")
    _r2("M8", "BOOT0: R7, 10 k to GND. NRST: R6 10 k to 3V3 and C54.",
        "BOOT0: R7, 10 k to GND; Q7 lifts it only while U17 holds DTR# low, R52 keeps Q7 off "
        "otherwise. NRST: R6 10 k to 3V3 and C54; D9 pulls it down only while U17 holds RTS# "
        "low. J1's role: ROLE_ID_N up on R43 (U14 rests on the Pi path), U15's EN down on R44 "
        "(J1's VBUS off), U13 PORT open (DRP), ADDR high on R42 (I2C at 0x67).")
    _r2("M8", "U5 SHDN: open = on.", "U5 EN on VIN: always on.")
    _r2("M27", "BOOT0: R7 only.", "BOOT0: R7 and Q7's drain, off at rest.")
    _r2("M27", "NRST: R6, C54, a test pad.", "NRST: R6, C54, a test pad and D9's anode, off "
        "at rest. PA9 / PA10 carry U17 and nothing else.")
    _r2("M28", "AP2112K is the SOT-25.", "AP2112K is the SOT-25. R2: LMR33630BRNXR the RNX "
        "VQFN, TUSB320LAIRWBR the RWB X2QFN-12, TS3USB221RSER the RSE UQFN-10, TPS2553DBVR the "
        "DBV (EN active high), INA226AIDGSR the DGS VSSOP-10, CH340C the SOP16, AO3401A / "
        "2N7002 SOT-23 1 G 2 S 3 D, MX128-5.0-02P-Y pin 1 at the lip end.")
    _r2("M39", "Hub: ports 3 / 4 and the LED / strap pins open", "Hub: port 3 is J1's host side "
        "through U14 and port 4 the flash bridge U17 on R2; the LED / strap pins open")
    _r2("M39", "U5 SHDN open (= on). J1 / J2 / J3 VBUS pins dead-ended on purpose",
        "U5 EN on VIN. U5 PG, U13 PORT, U16 Alert and U17's modem pins open (quality."
        "unconnected says why). J2 / J3 VBUS pins dead-ended on purpose; J1's is U15's output")


if REV != 1:
    # PARTS BESIDE WHAT THEY CONNECT TO (2026-11-01). Each CC pull-down stood 40 to 50 mm from
    # its USB-C pin, across the busy half of the board, with room right beside the connector.
    BOARD_NOTES["placements"].update({"R3": (-38.5, 9.25, 0.0), "R4": (-38.5, 6.25, 0.0),
                                      "R29": (-38.5, -4.75, 0.0), "R30": (-38.5, -7.75, 0.0)})


if REV != 1:
    # SHORT HOPS AND USB PAIRS THE ROUTER LAYS BADLY, LAID BEFORE IT RUNS, as THRU and HUB_DN2 are.
    with open(os.environ.get("OP_HELD") or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "output_panel.held.r2.json"), encoding="utf-8") as _fh:
        _held = _json.load(_fh)
    BOARD_NOTES["tracks"] += [(_n, _l, _w, [tuple(_p) for _p in _ps])
                              for _n, _l, _w, _ps in _held["tracks"]]
    BOARD_NOTES["vias"] += [tuple(_v) for _v in _held["vias"]]


if os.environ.get("OP_STITCH_EX"):
    BOARD_NOTES["stitch_exceptions"] = tuple(BOARD_NOTES["stitch_exceptions"]) + tuple(os.environ["OP_STITCH_EX"].split(","))


if REV != 1 and os.environ.get("OP_J10"):
    # J10 ON THE -Y EDGE (2026-11-01). It stood in the middle of the busy half, 125 mm2 of pads
    # no signal can cross, and its 24 V bars and return ran round U3 to reach it. Its two
    # rails now extend the lanes that already run along the -Y edge to the buck, and its
    # switch throws land beside JP1. Way 5 sits on R60's PWR_GND stub.
    BOARD_NOTES["placements"].update({"J10": (-20.5, -23.0, 0.0), "C56": (-9.8, -23.0, 90.0)})

    def _j10_old(_t):
        _n, _l, _w, _ps = _t
        return (_n == "+24V" and _l == "B.Cu" and (_ps[0][0] > 29.0 or _w == 1.2)) or                (_n == "PWR_GND" and _ps[0][0] > 19.0 and (_ps[0][1] > -15.0 or _l == "F.Cu")) or                (_n == "+24V" and _l == "F.Cu" and _w == 2.0) or                (_n == "+24V" and _l == "B.Cu" and _w == 0.8) or                (_n == "PWR_GND" and _l == "B.Cu" and _w == 1.5) or                (_n == "PWR_GND" and _l == "F.Cu" and _w == 0.8)
    _kept_tracks = [_t for _t in BOARD_NOTES["tracks"] if not _j10_old(_t)]
    BOARD_NOTES["tracks"] = _kept_tracks + [
        ("+24V", "F.Cu", 2.4, [(23.5, -26.2), (8.25, -26.2)]),
        ("+24V", "B.Cu", 2.0, [(8.25, -26.0), (-14.25, -26.0)]),
        ("+24V", "B.Cu", 1.2, [(-14.25, -26.0), (-26.75, -26.0), (-26.75, -23.0)]),
        ("+24V", "B.Cu", 1.2, [(-14.25, -26.0), (-14.25, -23.0)]),
        ("+24V", "B.Cu", 0.8, [(-10.15, -26.0), (-10.15, -16.75)]),
        ("PWR_GND", "B.Cu", 2.0, [(18.0, -26.0), (18.0, -20.6), (10.75, -20.6)]),
        ("PWR_GND", "B.Cu", 1.6, [(10.75, -20.6), (10.0, -20.9), (-3.1, -20.9), (-3.1, -23.8)]),
        ("PWR_GND", "B.Cu", 2.0, [(10.75, -20.6), (10.75, -23.0)]),
        ("PWR_GND", "B.Cu", 1.5, [(-3.1, -23.8), (-8.1, -23.8)]),
        ("PWR_GND", "F.Cu", 1.5, [(-5.5, -23.8), (-8.1, -23.8)]),
        ("PWR_GND", "F.Cu", 1.2, [(-6.8, -23.8), (-6.8, -26.0)]),
        ("PWR_GND", "F.Cu", 2.0, [(-3.1, -26.0), (-16.75, -26.0)]),
        ("PWR_GND", "F.Cu", 1.5, [(-16.75, -26.0), (-24.25, -26.0), (-24.25, -23.0)]),
        ("PWR_GND", "F.Cu", 0.8, [(-16.75, -26.0), (-16.75, -17.0)]),
    ]
    BOARD_NOTES["vias"] += [("PWR_GND", _x, -23.8) for _x in (-5.5, -6.8, -8.1)]


if REV != 1:
    # ── R2: U1'S ESCAPE, LAID BEFORE THE ROUTER (2026-11-05) ───────────────────────────
    # Freerouting is deterministic, so a full route that closes once proves nothing: the bar is
    # 0 open across small placement changes. Ten single-part nudges (a 0.5-1.5 mm move of one
    # small R or C) left 1-5 nets open in most runs, every one a close_last "no path" from a U1
    # pad: the QFN-68's 0.4 mm pitch has no room for a via in the pad field, so a pin the router
    # did not escape early stayed shut in. Three changes, measured together on those ten:
    # 1. THE DAC GROUP WEST, beside K1. U3's analog outputs go to K1 and its I2S lines run
    #    diagonally across the board's busy half to U1's north row; west, the diagonal is gone.
    # 2. A STUB AND A VIA PER U1 SIGNAL PIN (output_panel.escape.r2.json, 18 vias, two to four
    #    staggered rows a side). Every east pin needs its own: leaving the two I2C pins to the
    #    router failed them in 9 of 9 nudges.
    # 3. C53 OFF PIN 33's LINE. Its +3V3 land stood 0.7 mm out from ROLE_ID_N; at (13.4, 1.6) it
    #    is 3.0/3.3 mm from pins 32/31 (quality A2 allows 5) and pin 33 escapes.
    # Before: 4 of 10 nudges routed 0 open. After: 7 of 10 at 0 open (6 also 0 FAIL), and the
    # unmoved board 0 open, 0 violations, 0 FAIL.
    # Board frame (U1 at (7.0, -3.0)), on top of everything above, as OP_TRIAL is.
    BOARD_NOTES["placements"].update({
        "U3": (-33.5, -1.0, 0.0), "C33": (-38.5, 0.6, 90.0), "C26": (-38.5, -2.4, 90.0),
        "C32": (-33.4, 3.7, 0.0), "C14": (-30.6, 3.3, 0.0), "C30": (-30.6, 4.8, 0.0),
        "C31": (-30.6, 6.3, 0.0), "C25": (-33.4, 5.9, 0.0), "C27": (-33.4, 8.1, 0.0),
        "C29": (-33.4, 10.3, 0.0),
        # the output filter column: R13 turned so its DAC_FILT land stands over C34's and R14's
        "R13": (-36.4, 5.0, 180.0), "C34": (-36.4, 6.3, 0.0), "R14": (-36.4, 7.6, 0.0),
        "R23": (-36.4, 8.9, 0.0), "C45": (-36.4, 10.2, 0.0), "R24": (-36.4, 11.5, 0.0),
        "R25": (-36.4, 12.8, 0.0),
        "TP2": (2.0, 7.6, 0.0), "TP1": (5.0, 7.6, 0.0),        # off U1's north fan
        "C53": (13.4, 1.6, 0.0),
    })
    # ⚠ THE HAND COPPER OF THE PARTS THAT MOVED HAS TO GO WITH THEM. DAC_FILT's hop and R1's
    # DAC_LDOO run stayed where the DAC stood; the router joined the moved pads to them 60 mm
    # away (74 and 94 mm of track for 3 and 6 mm of span). The escape file lays both afresh.
    BOARD_NOTES["tracks"] = [_t for _t in BOARD_NOTES["tracks"] if _t[0] not in ("DAC_FILT", "DAC_LDOO")]
    if not os.environ.get("OP_FAN"):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "output_panel.escape.r2.json"), encoding="utf-8") as _fh:
            _esc = _json.load(_fh)
        BOARD_NOTES["tracks"] += [(_n, _l, _w, [tuple(_p) for _p in _ps]) for _n, _l, _w, _ps in _esc["tracks"]]
        BOARD_NOTES["vias"] += [tuple(_v) for _v in _esc["vias"]]
    # ⚠ THE GND POURS KEEP 0.2 mm, NOT KICAD'S 0.5 mm DEFAULT. Nobody chose the 0.5: round a
    # 0.6 mm via it voids 1.6 mm of In1, and the seven vias of U1's south-east escape merged
    # into a 5.2 mm slot that VMID, INV_OUT and +3V3 were each failed for straddling (quality
    # A15, 3 of 11 nudges). 0.2 is over the 0.127 track rule and over what IPC-2221 asks
    # between ground and a 24 V net. Fill only: the router never sees the pours. Re-filled at
    # 0.2, those three boards came back 0 FAIL with DRC unchanged.
    BOARD_NOTES["zone_clearance"] = 0.2


if REV != 1 and os.environ.get("OP_TRIAL"):
    # A placement trial: {ref: [x, y, rot]} in the board frame, on top of everything above.
    with open(os.environ["OP_TRIAL"], encoding="utf-8") as _fh:
        BOARD_NOTES["placements"].update({_r: tuple(_v) for _r, _v in _json.load(_fh).items()})


if REV != 1 and (os.environ.get("OP_J10") or os.environ.get("OP_DROP_J10_LABEL")):
    BOARD_NOTES["quality"]["connector_labels"].pop("J10", None)
if REV != 1 and os.environ.get("OP_DROP_NETS"):
    # a trial that moves parts strands their hand copper: drop it, the trial lays its own
    _drop = set(os.environ["OP_DROP_NETS"].split(","))
    BOARD_NOTES["tracks"] = [_t for _t in BOARD_NOTES["tracks"] if _t[0] not in _drop]
    BOARD_NOTES["vias"] = [_v for _v in BOARD_NOTES["vias"] if _v[0] not in _drop]
if REV != 1 and os.environ.get("OP_FAN"):
    # U1's escape, laid before the router: a stub and a via per signal pin.
    with open(os.environ["OP_FAN"], encoding="utf-8") as _fh:
        _fan = _json.load(_fh)
    BOARD_NOTES["tracks"] += [(_n, _l, _w, [tuple(_p) for _p in _ps]) for _n, _l, _w, _ps in _fan["tracks"]]
    BOARD_NOTES["vias"] += [tuple(_v) for _v in _fan["vias"]]
if REV != 1 and os.environ.get("OP_TRACK"):
    BOARD_NOTES["track_mm"] = float(os.environ["OP_TRACK"])
if REV != 1 and os.environ.get("OP_VIA"):
    BOARD_NOTES["via_mm"] = tuple(float(_v) for _v in os.environ["OP_VIA"].split(","))
if REV != 1 and os.environ.get("OP_LAYERS"):
    BOARD_NOTES["layers"] = int(os.environ["OP_LAYERS"])



# ── HIGH-SPEED PAIRS ON THE COUPLED ROUTER (2026-11-10) ───────────────────────────────────
# The hub's pairs were frozen copper because no router here could lay a pair: freerouting
# has no notion of one, and layout._diff_pairs stops at a USB-C's A/B rows ("ESCAPE"). The
# own router (cadkit 2b89bc1 on) routes a declared pair off one centreline, coupled. Measured
# on the frozen copper of the kept board (uncoupled mm, DP / DM): HUB_UP 2.4 / 5.6, HUB_DN2
# 12.4 / 14.9, HUB_DN3 22.1 / 22.5, THRU 22.6 / 26.5, PI 7.3 / 6.6. Each pair named in
# _COUPLED is un-frozen and declared; one the router cannot lay goes back to its frozen
# copper by leaving this list. HUB_DN1 (hand-drawn, 9 mm) and HUB_DN4 (full speed, to the
# CH340C) stay as they are.
# ⚠ HUB_DN3, PI AND HUB_UP (2026-11-10, measured uncoupled DP / DM against the frozen copper).
#   HUB_DN3: the coupled router, 3.0 / 0.3 mm (frozen 22.1 / 22.5).
#   PI: layout._diff_pairs lays it as a pair once the A6 / A7 pin-down is gone -- a coupled
#     In2 run at the inner layer's 0.74 mm pitch, 2.6 / 1.3 mm (frozen 7.3 / 6.6). With
#     A6 / A7 named, DM's merge loop boxed A6 in and no pair could reach it; B6 can be.
#   HUB_UP: the coupled router (cadkit: centreline kept to the via budget, and a held
#     coupled lay displaced before a clean uncoupled one wins), 1.3 / 3.6 (frozen 2.4 / 5.6).
#   HUB_DN2 and HUB_DN3 (2026-11-10): the router's, both, since J4 moved to hub port 3 and U14
#     to port 2 (see U4). Their old copper -- HUB_DN2's frozen run, HUB_DN3's held one -- ends
#     on the other pair's pins now, so neither keeps a fallback; J4's pad-merge loops stay.
#   Left frozen, each worse when un-frozen (router alone):
#   - THRU: placement. D2 and D3 (ESD, one per line) stand 2 mm apart along the pair, so
#     the outer rail must pass the inner rail's diode to reach its own; the chain names
#     them "D2|D3" for when they stand across the pair.
_COUPLED_CHAIN = {"HUB_UP": ["U4", "J3"], "HUB_DN2": ["U4", "J4"], "HUB_DN3": ["U4", "U14"],
                  "THRU": ["U14", "D2|D3", "J1"], "PI": ["U14", "J2"]}
_COUPLED = [_c for _c in (os.environ.get("OP_COUPLED", "HUB_DN3,PI,HUB_UP,HUB_DN2").split(","))
            if _c] if REV != 1 else []
if _COUPLED:
    _cn = {_c + _s for _c in _COUPLED for _s in ("_DP", "_DM")}
    # ⚠ C51.2's GND STITCH VIA STOOD IN HUB_DN3's WAY OUT OF U4 (2026-11-10). The via at
    # (99.93, 104.55) sat on DP's outer side where the pair turns south from pins 7 / 8;
    # with HUB_UP un-frozen too, no coupled lay of HUB_DN3 found a way (10.3 / 10.1 mm
    # uncoupled), and when it did, only one candidate in twelve. Unstitched, the pad joins
    # GND through the router and both pairs couple (finished: HUB_DN3 3.0 / 0.3, HUB_UP 1.3 / 3.6).
    if "HUB_DN3" in _COUPLED:
        BOARD_NOTES["stitch_exceptions"] = tuple(BOARD_NOTES["stitch_exceptions"]) + ("C51.2",)

    # ⚠ THE USB-C PAD MERGE STAYS (2026-11-10). Each socket carries D+ on A6 and B6 and D- on
    # A7 and B7, interleaved at 0.5 mm; layout._flip_merge joins them only for a pad row
    # along X, and these sockets stand at 90 / 270 deg, so the frozen copper carried the
    # merge loops. Un-frozen with the rest, the router had to make the joins itself and
    # the first rail's join walled its mate out of the socket (every pair, "no way in its
    # lane"). The loops -- every frozen track wholly within 1.9 mm across / 0.8 mm along
    # the socket's pad row -- are kept; only the run is the router's.
    def _in_merge(_t):
        for _r in _COUPLED_CHAIN[_t[0].rsplit("_", 1)[0]]:
            if not _r.startswith("J"):
                continue
            _jx, _jy, _jr = BOARD_NOTES["placements"][_r]
            _ax, _ay = (1.9, 0.8) if round(_jr) % 180 == 90 else (0.8, 1.9)
            if all(abs(_x - _jx) <= _ax and abs(_y - _jy) <= _ay for _x, _y in _t[3]):
                return True
        return False
    # ⚠ THE LIFTED COPPER GOES WITH THE PAIR AS ITS FALLBACK (2026-11-10): a pair the
    # router cannot lay to the rules coupled (THRU round U14: every try broke the via
    # budget) was kept as negotiated, worse than the frozen copper it replaced. The router
    # lays this copper instead when it beats the pair as laid (router/coupled.py,
    # _fallback_pairs), so declaring a pair coupled can no longer make it worse.
    _lift_t = [_t for _t in BOARD_NOTES["tracks"] if _t[0] in _cn and not _in_merge(_t)]
    _lift_v = [_v for _v in BOARD_NOTES["vias"] if _v[0] in _cn]
    BOARD_NOTES["tracks"] = [_t for _t in BOARD_NOTES["tracks"] if _t[0] not in _cn or _in_merge(_t)]
    BOARD_NOTES["vias"] = [_v for _v in BOARD_NOTES["vias"] if _v[0] not in _cn]
    BOARD_NOTES["frozen_nets"] = [_n for _n in BOARD_NOTES["frozen_nets"] if _n not in _cn]
    BOARD_NOTES["diff_pairs"] = list(BOARD_NOTES.get("diff_pairs", [])) + [
        dict(nets=[_c + "_DP", _c + "_DM"], chain=_COUPLED_CHAIN[_c], gap=0.2, width=0.2,
             fallback=dict(tracks=[_t for _t in _lift_t if _t[0].rsplit("_", 1)[0] == _c],
                           vias=[_v for _v in _lift_v if _v[0].rsplit("_", 1)[0] == _c]))
        for _c in _COUPLED]
    for _dp in BOARD_NOTES["diff_pairs"]:
        if _dp["nets"][0] in ("HUB_DN2_DP", "HUB_DN3_DP") and "fallback" in _dp:
            _dp["fallback"] = dict(tracks=[], vias=[])   # their copper ends on the swapped pins


if __name__ == "__main__":
    output_panel(tag="panel")
    ERC()
    generate_netlist(file_=os.path.join(OUT_DIR, "output_panel.net"))
    # R60 joins them (2026-10-04): one group, nothing to declare.
    netcheck.grounds_meet(os.path.join(OUT_DIR, "output_panel.net"))
    netcheck.no_orphan_pins(os.path.join(OUT_DIR, "output_panel.net"))
    import volts_decl                   # A16: generated, see volts_decl.py
    volts_decl.into(BOARD_NOTES, "output_panel")
    BOARD_NOTES["silk_rev"] = "r%d" % REV  # the printed rev IS the switch (cad_geom_check)
    import r1_silk                        # ordered R1: silk as sent
    if REV == 1:
        r1_silk.as_ordered(BOARD_NOTES)
    import part_alternates
    part_alternates.stamp(BOARD_NOTES)    # cadkit M42: alternates + waivers, one table
    with open(os.path.join(OUT_DIR, "output_panel.board.json"), "w") as f:
        json.dump(BOARD_NOTES, f, indent=2)
    print("board %.1f x %.1f mm, %d placements, x%d per instrument"
          % (BOARD_W_GROWN, BOARD_L, len(BOARD_NOTES["placements"]),
             BOARD_NOTES["qty_per_instrument"]))
