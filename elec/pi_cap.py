"""Pi cap -- the Raspberry Pi's connector board, x1.

    py -3.12 elec/pi_cap.py             # -> elec/out/pi_cap.{net,board.json}

WHY IT EXISTS (user, 2026-09-22). The BOM has committed for a long time to feeding the Pi
through its GPIO HEADER rather than its USB-C port (that port is the front panel's gadget
port, and on a Pi 4B the USB-C VBUS pin and the GPIO 5 V pins are the same node). But the
GPIO header is 2.54 mm MALE PINS, and nothing in the instrument bridged a crimped JST cable
to them. That left the single least-defined joint in the build: either somebody solders
wires to a header, or the 5 V arrives on friction-fit crimp housings pushed onto pins in a
box full of stepper vibration. The lighting made it worse rather than causing it, by adding
a clocked SPI pair to the same crossing.

So: one small board with a 2x20 socket that plugs onto the header, and JST connectors for
everything else. The solder is all ON A PCB, which is the standing rule; the harness stays
crimped end to end.

WHAT CROSSES HERE
  * Pi 5 V IN, from motor_ctrl J5 -- GPIO pins 2/4 (5 V) and 6/9 (GND). Up to 3 A.
  * LED 24 V, passing through to both lighting drops (docs/lighting-bus.md, 2026-09-30).
    It arrives on J4 from the motor board's fused J7 and leaves on J3 (fret boards, 0.93 A
    over two contacts) and J6 (foot strip, 0.77 A over one). Every lit board makes its own
    rail from it, so nothing here is regulated for the LEDs and the rail meets the Pi's
    5 V nowhere but GND.
    HISTORY: until that date J4 carried a 5 V LED rail made by a second buck (U6) on the
    motor board, for one strip at 2.2 A. The strip is gone and so is the reason for U6.
  * LED SPI OUT, two chains on two controllers: SPI0 -- SCLK (GPIO 11, pin 23) and MOSI
    (GPIO 10, pin 19) -- to the fret boards on J3; SPI5 -- SCLK (GPIO 15, pin 10) and MOSI
    (GPIO 14, pin 8) -- to the foot strip on J6. See PI_SCLK_FOOT for why not one clock.

⚠ THE SPI PAIR IS THE ONE DELIBERATE AERIAL IN THE INSTRUMENT, and it runs past a MAGNETIC
pickup. Four things are done about it here, cheapest first, because a clocked edge on a
300-600 mm unshielded cable is exactly what an inductive sensor is built to hear:

  ⚠ FIRST, TWO CLOCKS THAT ARE NOT THE SAME CLOCK, because conflating them gets the
  advice backwards. The LED DRIVER was chosen for a high PWM rate -- the frequency its driver
  switches LED current at, which has to sit above the audio band or the pickup simply hears
  it (SK6812 at 1.2 kHz and SK9822 at 4.7 kHz were rejected for this; the TLC59711's
  enhanced-spectrum PWM spreads each period over 128 segments at ~19.5 kHz). Nothing below
  changes that. What follows is about the SPI DATA clock on the cable, a different wire
  carrying a different signal.

  1. SERIES SOURCE TERMINATION, R1/R2 at the driver. THIS IS THE REAL FIX. What radiates is
     the EDGE RATE, not the clock frequency: a 1 MHz clock with 2 ns edges emits the same
     harmonics as a 10 MHz clock with 2 ns edges, just fewer per second. The Pi's GPIO
     output impedance is ~30-50 ohm against a loose pair's ~100-120, so a bare edge also
     reflects and rings. 68 ohm in series damps the ringing AND slopes the edge, which is
     what actually removes the high-frequency content. At the SOURCE on purpose -- a
     resistor at the far end does not stop the launch.
  2. STREAM CONTINUOUSLY; DO NOT BURST. ⚠ THIS REPLACES AN EARLIER "cap the clock at
     1 MHz" NOTE, WHICH WAS WRONG, and wrong in the direction that matters. The audio-band
     threat is not the clock frequency -- it is the ENVELOPE. A TLC59711 packet is 224 bits
     and a chain of twelve of them is 2688 bits per frame; at 1 MHz that frame takes
     2.69 ms, so refreshing at 200 Hz gives 2.69 ms of activity and 2.3 ms of silence,
     repeating 200 times a second. That envelope sits squarely in the audio band, and
     anything that rectifies it turns it into a 200 Hz buzz. Slowing the clock makes the
     burst LONGER, not smaller. So: pick a clock with enough headroom to write frames
     BACK TO BACK and keep writing, so the line carries a steady inaudible carrier with no
     audio-band modulation. The chip latches per packet, so continuous writes are fine.
     ⚠ FIRMWARE: continuous streaming, not a timed refresh. Rate is then free to choose.
  3. A GROUND RETURN IN THE SAME CABLE. J3's four ways (V24 GND SCK SDT, fret_led's own
     J1) put GND beside the clock, so the pair has a return conductor in the lead instead
     of finding its way home through the chassis. Loop AREA is what couples to a coil, not
     wire length.
  4. DISTANCE, which is the harness's job, not this board's: the run should reach the lit
     boards without crossing the deck past the pickup. See INSTALL_NOTES.md.

  ⚠ NONE OF THIS TOUCHES THE ONE KNOWN AUDIO-BAND TERM. At grey levels under 128/65535
  the TLC59711's own PWM energy lands at sub-audio multiples of its 152 Hz full cycle (the
  working was in elec/led_strip.py, deleted 2026-10-01 -- git history). That is inside the driver, on the lit board, not on this cable -- bench it
  beside the pickup before committing, because no cable discipline can reach it.

  If a bench test beside the pickup still shows the lighting in the audio, the escalation is a
  differential pair (RS-422 driver here, receiver at the lit board) -- NOT more filtering. That
  costs two parts and a board change, so it is worth measuring before it is worth building.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

OUT_DIR = (os.environ.get("PI_CAP_OUT")   # a trial or R1 rebuild goes to a COPY, never mid-run
           or os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"))
os.makedirs(OUT_DIR, exist_ok=True)
os.chdir(OUT_DIR)

import json  # noqa: E402

from skidl import ERC, Net, Part, Pin, generate_netlist, subcircuit  # noqa: E402

import netcheck  # noqa: E402

P = Pin.types.PASSIVE

# ⚠ 34, NOT 26: THE UI RIBBON NEEDED A BAND AND THIS IS THE ONLY DIRECTION IT COULD COME
# FROM. The board's +Y is world +Z (see electronics._cap_place: rotate -90 then stand), so
# the +Y edge is the Pi's own top edge with 0.3 mm to spare -- it cannot move. The -Y edge
# grows instead, DOWN over the Pi, where the only thing under the cap is the SoC block:
# 2.5 mm tall against the socket's 8.5 mm standoff, so 6.0 mm of air. Every placement below
# moved +4.0 in y with it so nothing shifted relative to the socket, and
# electronics._cap_place's j1_y moved with them.
BOARD_W, BOARD_L = 56.0, 34.0
# ⚠ THE RIBBON BAND MOVED WEST, SO THE Pi CAN GO RIGHT UP TO THE MOTORS (user, 2026-10-29).
# The cap's -Y edge stands 9.0 past the Pi's +Y edge, which is now 0.5 off string 3's motor
# driver (electronics.PI_FP) -- so string 2's driver is 10.0 off the Pi's edge across world
# x -560.8..-518.3, board x -5.3..+37.2. The edge itself clears it; the ribbon header's pins
# and their IDC socket (15.1 past the Pi's edge) do not, and the foot drop's body is 11.8.
# West of that span string 1's driver is 19.5 off, so both go there: J5 to board x -14.7
# (its socket ends 2.2 short of string 2's driver in x; at -13.3 UI_SW_D had no path past it to
# J1), J6 9.7 further west onto
# CAP_EXT_X of laminate past the board's old -X edge (over the Pi's cradle wall, 1.2 off
# motor_ctrl), and U1's group off J1's -X end (U1_XY). (A notch under a header pulled in
# was tried first: J5 then sat on J1 -- courtyards overlapping, five ribbon nets unroutable.)
# R1 (the board as ordered, PI_CAP_REV=1) keeps its parts: see the REV block under BOARD_NOTES.
REV = int(os.environ.get("PI_CAP_REV", "2"))
assert REV in (1, 2), "PI_CAP_REV is 1 (the board in hand) or 2"
J5_DX = -17.865 if REV != 1 else 0.0
J6_DX = -9.7 if REV != 1 else 0.0
# U1's group (the ribbon's 3V3 switch): off the header's -X end, on CAP_EXT_X's laminate west
# of J3 -- 6.7 mm from header pin 1 (its supply) and clear of the fan J5's fourteen ways take to
# J1 (2026-10-29: in the band 4.5 east its C6 GND via landed on three ribbon tracks; 22 east it
# stood in the east pins' way and 37 mm from pin 1, past A2's 25 mm for its bypass; across J1 at
# x -14 it sat in J3's courtyard and on the declared 24 V bar).
U1_XY = (-29.0, 1.50) if REV != 1 else (-8.00, -13.50)
# ⚠ R2 ON THE RISER: THE WHOLE CAP INSIDE THE Pi (user, 2026-11-03: Adafruit 4079 riser). The
# riser lifts the cap 8.5, so its 6.0 side-entry connectors stand at 13.5 over the Pi -- over
# the display / camera FFCs (5.5) and the audio jack (6.0) -- and the band past the Pi's edge
# that J5 and J6 lived in goes. J6 joins the row (mouth +Y with J2 / J3 / J4, the side the
# plugs go in from), J5 turns mouth -X at the Pi's SD end beside J1, U1's group, R3 and R4
# move into the strip between J1 and the row. The board's -Y edge comes in from -17 to -9:
# 1.0 past the Pi's edge, all J1's 4.5 margin allows. The row ends at x 27.3, short of
# Ethernet / USB (13.5 / 16 tall) from board x 34.1. electronics.PI_RISER_H.
RISER = REV != 1
if RISER:
    U1_XY = (-24.0, 1.50)
R2_EDGE = (-33.0, 32.2, -9.0, 17.0)     # x0 x1 y0 y1: the R2 outline on the riser
# the row on the riser, by courtyard (read off the routed board, 2026-11-03): J6 13.48, J3 and
# J4 16.80, J2 17.28 wide, 0.2 between, from the -X edge: J2 ends at 31.96, Ethernet at 34.1
J2_R2_DX = 4.02 if RISER else 0.0      # J2 and everything declared beside it move with it
CAP_EXT_X = 7.0 if REV != 1 else 0.0

# ⚠ THE UI RIBBON IS A PLAIN HEADER, NOT A SHROUDED ONE, AND THAT IS A SOURCING FACT RATHER
# THAN A PREFERENCE. LCSC stocks no shrouded 1.27 mm 2x7; the nearest shrouded part is
# 2.54 mm and 2x13, and 2.54 is what does not fit the 8.5 mm standoff in the first place
# (a 2.54 male header is 8.54 BEFORE its socket goes over it). So: HX PZ1.27-2x7P WZ,
# LCSC C22438113, the RIGHT-ANGLE one (2902 in stock 2026-10-02). The note here used to
# name C22438122, which is the same family's VERTICAL header and not this footprint.
# ⚠ WHICH MEANS THE KEYING IS THE CABLE'S LENGTH, and that is a real constraint rather
# than a hope: the run is fixed and short, pin 1 is on the silk, and a cable cut to reach
# only one way cannot be fitted reversed. The alternative was FFC/ZIF, keyed by the
# connector's own shape -- rejected because this instrument gets stomped on and brenner
# flagged mating cycles. Reversing this cable puts 3V3 into a GPIO, so if the assembled
# machine ever shows someone forcing it, that is the escalation.
# ⚠ 2x8 SINCE 2026-10-04: THE POWER BUTTON (user). The ribbon grew two ways, 15 and 16,
# for the button's two throws. Same family, one position longer: HX PZ1.27-2x8P WZ, LCSC
# C22438114 (2,050 in stock that day). Ways 1-14 are where they were.
UI_FP = "Connector_PinHeader_1.27mm:PinHeader_2x08_P1.27mm_Horizontal"

# way -> (signal, Pi header pin). Decided in docs/pi-cap-ui-ribbon.md: the display is on
# SPI1 because SPI0 belongs to the LED chain and a TLC59711 has no chip select, so any
# display byte on that bus becomes LED data. GPIO19 (pin 35) stays EMPTY on purpose --
# the spi1-1cs overlay claims it as MISO and a switch there would work until the overlay
# loads. The order puts the clock beside the ground and keeps the two fast lines away from
# the seven switch lines, which are static on a human timescale.
# ⚠ THE WAY ORDER IS harness.UI_RIBBON's (2026-10-02), which is the UI board's: that board
# could not route this cap's original order. Each signal keeps its Pi header pin; only
# the way it rides changes.
# ⚠ UI_RES_N IS ON PIN 22 (GPIO25), NOT 33 (pre-order review, 2026-10-06). Pin 33 is
# GPIO13, and the foot strip's bus on pins 8 / 10 is SPI5: the stock spi5-1cs overlay
# "enables spi5 on GPIOs 13-15" and has no no_miso parameter, so loading it muxes GPIO13
# to SPI5 MISO and the display's reset stops being a driven line. GPIO13 was picked as a
# plain GPIO two days before SPI5 was. GPIO25 is an alternate function of no bus this
# instrument uses (SPI0 is 7-11, SPI1 16-21, SPI5 12-15), and pin 22 stands directly
# over the ribbon header. Pin 36 (GPIO16) was tried first and did not route: from x 19
# it has to cross the whole east half of the header, and UI_DC and UI_RES_N both came
# back open. Pin 33 is left empty for the same reason as pin 35.
# UI_DC MOVED WITH IT, from pin 37 (GPIO26) to pin 7 (GPIO4), the same day. Its way on
# the ribbon header is in the edge-side row's WEST half, so its drawn escape comes out
# round the header's west end; with the reset line now coming down beside it there was
# no way back east to pin 37 (or to pin 36, tried next), and it came back open both
# times. Pin 7 is on the side the escape already faces. GPIO4 is a plain GPIO unless
# the 1-wire overlay is loaded, which this instrument does not use.
# ⚠ ON THE RISER (R2) THEY ARE BACK EAST: UI_DC PIN 37 (GPIO26), UI_RES_N PIN 36 (GPIO16)
# (2026-11-06). J5 now stands at the board's -X end with its mouth -X, and both lines leave
# it from the north end of the edge row; pin 7 and pin 22 put each one's run through the
# In1 lane under the socket that the switch and encoder lines also need. Scored over 29
# reroutes (unmoved + 28 single-part nudges, two sets old and one fresh): 28 clean against
# 9 of 11 at 7 / 22 -- the one miss is C6 nudged 0.7 mm into UI_RES_N's lane past J5.
# GPIO16 is SPI1 CE2, claimed only by spi1-3cs, which INSTALL_NOTES already bans; GPIO26 is
# a plain GPIO.
UI_WAYS = (("UI_SW_A", 11), ("UI_SW_B", 13), ("UI_SW_C", 15), ("UI_SW_D", 16),
           ("UI_SW_PUSH", 18), ("UI_ENC_A", 29), ("UI_ENC_B", 31), ("GND", 6),
           ("UI_SCLK", 40), ("+3V3_PI", 1), ("UI_SDIN", 38),
           ("UI_DC", 7 if REV == 1 else 37),
           ("UI_CS_N", 12), ("UI_RES_N", 22 if REV == 1 else 36),
           # ⚠ NOT THE PI'S. The power button's two throws pass straight through this board
           # to J4 and on to the output panel, which is where the supply comes in and the
           # only place it can be cut. No header pin: the Pi must not be able to hold its
           # own supply on or off, and a line that reaches the inlet's side of the switch
           # has no business on a GPIO.
           ("PWR_SW_UP", None), ("PWR_SW_DN", None))

import harness as _H  # noqa: E402
assert tuple(s.replace("UI_", "").replace("+3V3_PI", "+3V3") for s, _ in UI_WAYS) == _H.UI_RIBBON, (
    "the cap's ribbon order is not harness.UI_RIBBON -- the UI board is built from that "
    "list, so the two ends of one cable would disagree")

XH_FP = "Connector_JST:JST_XH_S4B-XH-SM4-TB_1x04-1MP_P2.50mm_Horizontal"
PH6_FP = "Connector_JST:JST_PH_S6B-PH-SM4-TB_1x06-1MP_P2.00mm_Horizontal"
SOCKET_FP = "Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical"

# Raspberry Pi 40-way header, PHYSICAL pin numbers -- which is also how the 2x20 footprint
# numbers its pads (1/2 the first pair, odd on one row, even on the other), so the socket's
# pad n IS header pin n and no mapping table is needed.
PI_5V = (2, 4)
# ⚠ PINS 14 AND 20 ARE DELIBERATELY NOT TAKEN, and this is the UI ribbon's doing.
# The header has eight GND pins; this board uses six. Fanning J5's thirteen signals out of
# the socket band put +3V3_PI across the whole band at y -7.23 -- on B.Cu east of x -7.95 and
# on F.Cu west of it, so there is no layer on which anything can cross it -- and pins 14 and
# 20 are north of that fence with the switch lines filling what is left. Measured, not
# assumed: the pour around each is a closed island on BOTH layers (an exact
# SHAPE_POLY_SET.Contains map, not a bounding box), no via site exists that lands in the
# island on one layer and the main pour on the other, and a maze over both layers at 0.10 mm
# finds NO PATH at track widths 0.25, 0.20 and 0.16.
#
# So the choice was six ground pins or re-routing +3V3_PI out of the band on a board that is
# otherwise 0 violations. Six wins on the numbers: the high-current returns are J2/J3/J4's
# own GND ways, not the header, and what the header carries is the Pi's own 3 A shared over
# six pins. Taking two pins the pour cannot reach would leave two isolated copper islands and
# two unconnected items to buy nothing.
PI_GND = (6, 9, 25, 30, 34, 39)
PI_SCLK = 23                      # GPIO 11, SPI0 -- the FRET chain
PI_MOSI = 19                      # GPIO 10
# ⚠ THE FOOT CHAIN GETS ITS OWN CLOCK, AND THAT IS ONE GPIO MORE THAN docs/lighting-bus.md
# ASKED FOR (2026-09-30). The ask was "1 SCK fanned to both headers + 2 SDT". A TLC59711
# has no chip select, so two chains showing different pictures need two DATA lines -- and a
# Pi's hardware SPI has exactly one MOSI per clock. One SCK with two SDT can only be made by
# bit-banging both, at which point the "stream continuously" rule below (note 2) is at the
# mercy of the scheduler. Two controllers cost one more pin and each chain is real SPI.
# SPI5: MOSI GPIO 14 (pin 8), SCLK GPIO 15 (pin 10) -- the UART pins, free here because the
# console is on USB. SPI1 is the display's, SPI4's MOSI is GPIO 6 = UI_ENC_B, and SPI3 is
# the I2C pair with 1.8 k pull-ups on it. dtoverlay=spi5-1cs claims GPIO 12 (pin 32) as its
# CE0 by default; nothing is on pin 32, so it may keep it.
# It also retires that note's open item 3 (three stubs off one clock driver): every clock
# here drives ONE cable through its own series resistor.
# The headers' pin-outs are exactly as asked, so neither LED board changes.
PI_SCLK_FOOT = 10                 # GPIO 15, SPI5
PI_MOSI_FOOT = 8                  # GPIO 14
SERIES_R = "68R"                  # see note 1 in the docstring

# The fret boards' cable. SAME ORDER as fret_led's J1 -- one crimp order, and GND lands on
# both ends of the row so each signal has a return beside it (note 3).
# ⚠ V24, NOT V5 (2026-09-30, docs/lighting-bus.md 3-4): every lit board carries its own buck
# now, so what crosses this board is the 24 V bus and nothing is regulated for the LEDs
# upstream. Same connector, same six ways, same order -- only the rail's name and voltage.
# ⚠ FOUR WAYS, IN THE INSTRUMENT'S ONE ORDER (harness.py has the rule and its reasons):
# power, GND, data, data -- and because the power is 24 V the fret drop is an XH, like
# every other 24 V lead (no XH plug enters a PH header, so 24 V cannot reach a 5 V pin).
#   What a wrong mate does, XH for XH: on a CAN drop or a tee, 24 V meets 24 V and GND
#   meets GND, and the Pi's two SPI pins, through 68 ohm each, meet CAN_H / CAN_L --
#   0 to 3.3 V on a bus that idles at 2.5 V. On the lights inlet J4 the same, with the two
#   switch lines instead of CAN. Nothing is over-volted by any of them.
STRIP_PINS = _H.LED_DROP          # = fret_led J1
# ⚠ THE FOOT DROP IS AN XH TOO, AND IT IS THE THROUGH-HOLE ONE BECAUSE THE SURFACE-MOUNT ONE
# DOES NOT FIT. The band it sits in is 9.4 mm between the socket's courtyard and the board
# edge. The side-entry SMT part every other XH here uses (S4B-XH-SM4-TB) needs its lands
# across 10.3 mm of board -- signal tails at the back, hold-down tabs at the mouth -- so it
# would have cost ~3 mm of board toward the endplate. S4B-XH-A is the same header on four
# posts and nothing else: 2 mm of land at the back, and the body may hang past the edge
# because nothing of it is soldered there. It overhangs by 2.7 mm, into the space the
# ribbon's plug and both cables already leave through. Same housing, same crimp, same
# 6.1 mm height (under the socket's 8.5 mm gap).
FOOT_PINS = _H.LED_DROP           # = foot_led_a J1
XH_THT_FP = "Connector_JST:JST_XH_S4B-XH-A_1x04_P2.50mm_Horizontal"


def _r(tag, value, desc):
    return Part(name="R", ref_prefix="R", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
                value=value, description=desc, footprint="Resistor_SMD:R_0402_1005Metric",
                pins=[Pin(num=1, func=P), Pin(num=2, func=P)])


def _c(tag, value, desc, fp="Capacitor_SMD:C_0402_1005Metric"):
    return Part(name="C", ref_prefix="C", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
                value=value, description=desc, footprint=fp,
                pins=[Pin(num=1, func=P), Pin(num=2, func=P)])


def _bind(part, ways, nets):
    """Join each of `part`'s ways to the net its harness NAME maps to (`nets`), and check
    the order against the standard. By name, never by way number: the order is
    harness.py's to change. A name with no entry in `nets` is left for a later call."""
    _H.check_ways(ways, ("V24", "V5"), ("GND", _H.NC), where=part.ref)
    for i, n in enumerate(ways):
        if n in nets:
            nets[n] += part[i + 1]


def _way_x(ref, ways, name, pitch, nth=0):
    """Board x of the land carrying `name` on a connector placed mouth +Y (rot 180):
    way 1 is at the +X end. `nth` picks among several ways of that name."""
    i = [k for k, w in enumerate(ways) if w == name][nth]
    return round(PLACE_X[ref] + ((len(ways) - 1) / 2.0 - i) * pitch, 3)


# the connector row's placement x (the dict below places them; the declared copper is
# drawn from the same numbers so a pin order or a move cannot leave it behind)
PLACE_X = ({"J2": 19.30, "J4": 2.15, "J3": -14.85} if not RISER
           else {"J2": 23.32, "J4": 6.08, "J3": -10.92})
J6_R2_X, J6_R2_Y = -26.26, 6.483     # R2: J6 in the row, rot 180 (x = its courtyard centre)
J6_PAD1_DX = 3.75                     # way 1 (24 V), the +X end, from that centre (routed board)


def _xh(tag, desc, rail="V5", ways=None):
    return Part(name="S4B-XH-SM4-TB", ref_prefix="J", ref=tag, tag=tag,
                dest="NETLIST", tool="skidl", value="S4B-XH-SM4-TB",
                description=desc, footprint=XH_FP,
                pins=[Pin(num=i + 1, name=n, func=P)
                      for i, n in enumerate(ways or (rail, "GND", "GND", rail))])


# ⚠ THE LIGHTING CABLE CARRIES THE POWER BUTTON TOO (2026-10-04), AND IT GAVE UP ITS DOUBLED
# CONTACTS TO DO IT. The two switch lines have to reach the output panel, and the only
# cables that leave this board for the motor controller (which holds the far end of the
# panel's supply cable) are J2 and J4. The connector row is full -- 50.6 of the board's
# 56 mm -- so J4 cannot grow past a 4-way, and J2 needs both its 5 V contacts (3 A to
# the Pi against PH's 2 A per contact). J4 does not: the lighting bus is 1.70 A at full
# white, 57 % of ONE contact. So J4 is 24 V, GND, switch UP, switch DN -- ways 1 and 2
# where every 4-way XH in the instrument has them.
# The lines are the switch's own contacts to ground and nothing else: whatever pulls them
# up lives on the output panel and stays at or under the switch's 12 V / 0.3 A.
LED_IN_PINS = _H.LIGHTS_LINK                                 # = motor_ctrl J7, one list


@subcircuit
def pi_cap():
    gnd = Net("GND")
    gnd.drive = Pin.drives.POWER
    v5_pi, v24_led = Net("+5V_PI"), Net("+24V_LED")
    for n in (v5_pi, v24_led):
        n.drive = Pin.drives.POWER

    j1 = Part(name="PinSocket_2x20", ref_prefix="J", ref="J1", tag="J1", dest="NETLIST",
              tool="skidl", value="2.54-2*20P",
              description="Raspberry Pi 40-way GPIO socket (LCSC C5124634)",
              footprint=SOCKET_FP,
              pins=[Pin(num=i + 1, func=P) for i in range(40)])
    for n in PI_5V:
        v5_pi += j1[n]
    for n in PI_GND:
        gnd += j1[n]
    sck_pi, sdi_pi = Net("SCK_PI"), Net("SDI_PI")
    sck_pi += j1[PI_SCLK]
    sdi_pi += j1[PI_MOSI]
    # ⚠ EVERY OTHER HEADER PIN IS DELIBERATELY NOT CONNECTED, and saying so is the point:
    # an unnamed pin and a pin nobody thought about look identical in a netlist. The socket
    # spans all 40 for MECHANICAL reasons -- it is what holds the board on -- not because
    # this board has any business with the other GPIOs.
    # ⚠ AND THE UI RIBBON'S PINS JOIN THE USED SET. Without this every one of them would
    # ALSO get a PI_NC_n net -- two nets on one pad, which ERC reports as a short and which
    # would be a genuine one on the board.
    sck_ft_pi, sdt_ft_pi = Net("SCK_FOOT_PI"), Net("SDT_FOOT_PI")
    sck_ft_pi += j1[PI_SCLK_FOOT]
    sdt_ft_pi += j1[PI_MOSI_FOOT]
    used = (set(PI_5V) | set(PI_GND) | {PI_SCLK, PI_MOSI, PI_SCLK_FOOT, PI_MOSI_FOOT}
            | {h for _s, h in UI_WAYS if h})
    for n in range(1, 41):
        if n not in used:
            Net("PI_NC_%d" % n).connect(j1[n])

    # ⚠ THE UI BOARD'S RIBBON (brenner's station). 14 ways, 1.27 mm, 2x7, right-angle so
    # the cable leaves IN PLANE inside the socket's own 8.5 mm standoff rather than upward
    # into the endplate -- the same argument that made every other connector on this board
    # a side-entry part. See UI_WAYS above for the map and why SPI1 rather than SPI0.
    # ⚠ AND THIS IS THE FIRST TIME THIS BOARD TOUCHES +3V3. It carried +5V_PI, +5V_LED, GND
    # and the two SPI0 lines and nothing else, so way 7 is a new net off header pin 1 -- the
    # PI'S OWN 3V3 REGULATOR, good for about 500 mA across everything on it. Under 100 mA
    # for a display module is fine; if the station ever grows a backlight or a second
    # module it needs its own regulator rather than creeping up on the Pi's budget.
    j5 = Part(name="PinHeader_2x08", ref_prefix="J", ref="J5", tag="J5", dest="NETLIST",
              tool="skidl", value="PZ1.27-2x8P",
              description="UI board ribbon, 16-way 1.27 mm 2x8 right-angle (LCSC C22438114)",
              footprint=UI_FP, pins=[Pin(num=i + 1, func=P) for i in range(16)])
    ui_nets = {}
    for _way, (_sig, _hdr) in enumerate(UI_WAYS, start=1):
        if _sig == "GND":
            gnd += j5[_way]
            continue
        n = ui_nets.setdefault(_sig, Net(_sig))
        if _sig == "+3V3_PI":
            # ⚠ THE RIBBON'S 3V3 LEAVES THROUGH A CURRENT-LIMITED SWITCH. It is the Pi's
            # OWN 3V3 rail going out on a cable, and a short anywhere along that cable or
            # on the UI board is a short on the rail the Pi's SD card and SoC I/O run from.
            # ⚠ A SWITCH AND NOT A POLYFUSE, BECAUSE THE BUDGET HERE IS VOLTS. The display
            # (Newhaven NHD-2.7-12864WDW3, its sheet p.6) draws 345 mA typical / 375 max
            # at 3.3 V with every pixel lit and wants 3.0 V at its pin: 0.30 V to lose
            # between the Pi and the module, of which half a metre of ribbon takes about
            # 0.13 and the UI board's copper about 0.06. An 0805 polyfuse is 0.15 to 0.85
            # ohm (a 200 mA one 0.65 to 3.5): 0.06 to 0.32 V at 375 mA, so no polyfuse
            # guarantees a full-white frame. TPS2553 (TI SLVS841): 85 mohm typical, 135
            # hot, so 0.03 to 0.05 V, and the total is 0.24 V at the worst.
            # RILIM 49.9k -> 475 / 520 / 565 mA (the sheet's own row): the least limit is
            # 27 % over the display's most, and a dead short draws at most 0.57 A from
            # the Pi until the part's thermal cut-out cycles it. Same part and resistor
            # as motor_ctrl's bus-B switch. EN (active high) is tied to IN. FAULT is
            # open-drain and left open: every GPIO on the ribbon is spoken for.
            # Constant-current, not latch-off: the module's own capacitors are a start
            # into a capacitive load.
            u1 = Part(name="TPS2553DBVR", ref_prefix="U", ref="U1", tag="U1", dest="NETLIST",
                      tool="skidl", value="TPS2553DBVR",
                      description="3V3 to the UI ribbon: current-limited switch, 0.52 A "
                                  "(LCSC C55266)",
                      footprint="Package_TO_SOT_SMD:SOT-23-6",
                      pins=[Pin(num=1, name="IN", func=P), Pin(num=2, name="GND", func=P),
                            Pin(num=3, name="EN", func=P), Pin(num=4, name="FAULT", func=P),
                            Pin(num=5, name="ILIM", func=P), Pin(num=6, name="OUT", func=P)])
            v33_ui = Net("+3V3_UI")
            n += j1[_hdr], u1["IN"], u1["EN"]
            gnd += u1["GND"]
            v33_ui += u1["OUT"], j5[_way]
            Net("U1_NC_4").connect(u1["FAULT"])
            r5 = _r("R5", "49k9 1%", "ribbon 3V3 current limit: 520 mA typ (TPS2553 p.7)")
            Net("UI_ILIM").connect(u1["ILIM"], r5[1])
            gnd += r5[2]
            for _t, _net, _val, _what in (
                    ("C5", v33_ui, "1uF/16V", "TPS2553 OUT bypass, at the pin"),
                    ("C6", n, "100nF", "TPS2553 IN bypass -- 0.1 uF or more, at the pin")):
                _cc = _c(_t, _val, _what)
                _net += _cc[1]
                gnd += _cc[2]
            continue
        n += j5[_way]
        if _hdr:                     # the power button's two ways reach no header pin
            n += j1[_hdr]

    # 5 V is a PH (harness.py: XH carries 24 V, PH carries 5 V) and a 6-way, because the
    # Pi's 3 A needs two contacts: 5 V on the two outside ways, 1 and 6, ground on 2 and
    # 5. Ways 3 and 4 are the standard's data ways; this lead has no data, so they join
    # nothing.
    j2 = Part(name="S6B-PH-SM4-TB", ref_prefix="J", ref="J2", tag="J2",
              dest="NETLIST", tool="skidl", value="S6B-PH-SM4-TB",
              description="Pi 5 V in, from motor_ctrl J5 (GPIO pins 2/4 + 6/9), LCSC C265405",
              footprint=PH6_FP,
              pins=[Pin(num=i + 1, name=n, func=P) for i, n in enumerate(_H.PI_5V_LINK)])
    _bind(j2, _H.PI_5V_LINK, {"GND": gnd, "V5": v5_pi})

    j4 = _xh("J4", "LED 24 V in + the power button's two throws out, to motor_ctrl J7",
             ways=LED_IN_PINS)
    _bind(j4, LED_IN_PINS, {"GND": gnd, "V24": v24_led, "PWR_SW_UP": ui_nets["PWR_SW_UP"],
                            "PWR_SW_DN": ui_nets["PWR_SW_DN"]})

    # the fret drop: power and both signals, in fret_led's J1 order
    j3 = _xh("J3", "to fret_led_key J1 -- 24 V and SPI0", ways=STRIP_PINS)
    _bind(j3, STRIP_PINS, {"GND": gnd, "V24": v24_led})

    # the foot drop: S4B-XH-A, the through-hole side-entry XH (why that one: the note at
    # FOOT_PINS). 0.77 A through its one V24 contact (3 A rated) -- lighting-bus.md 3.
    j6 = Part(name="S4B-XH-A", ref_prefix="J", ref="J6", tag="J6",
              dest="NETLIST", tool="skidl", value="S4B-XH-A",
              description="to foot_led_a J1 -- 24 V and SPI5, LCSC C157925",
              footprint=XH_THT_FP,
              pins=[Pin(num=i + 1, name=n, func=P) for i, n in enumerate(FOOT_PINS)])
    sck_ft, sdt_ft = Net("SCK_FOOT"), Net("SDT_FOOT")
    _bind(j6, FOOT_PINS, {"GND": gnd, "V24": v24_led, "SCK": sck_ft, "SDT": sdt_ft})
    r3 = _r("R3", SERIES_R, "foot SCLK series source termination")
    sck_ft_pi += r3[1]
    sck_ft += r3[2]
    r4 = _r("R4", SERIES_R, "foot MOSI series source termination")
    sdt_ft_pi += r4[1]
    sdt_ft += r4[2]

    sck, sdi = Net("SCK"), Net("SDT")
    r1 = _r("R1", SERIES_R, "SCLK series source termination (see docstring note 1)")
    sck_pi += r1[1]
    sck += r1[2]
    r2 = _r("R2", SERIES_R, "MOSI series source termination (see docstring note 1)")
    sdi_pi += r2[1]
    sdi += r2[2]
    _bind(j3, STRIP_PINS, {"SCK": sck, "SDT": sdi})

    for tag, net, what in (("C1", v5_pi, "Pi 5 V bulk at the header"),
                           ("C2", v24_led, "LED 24 V local bulk -- 50 V part on a 24 V rail; "
                                           "the lit boards carry their own")):
        c = _c(tag, "22uF/16V" if net is v5_pi else "4.7uF/50V", what,
               "Capacitor_SMD:C_0805_2012Metric")
        net += c[1]
        gnd += c[2]
    for tag, net, what in (("C3", v5_pi, "Pi 5 V HF bypass"),
                           ("C4", v24_led, "LED 24 V HF bypass")):
        c = _c(tag, "100nF" if net is v5_pi else "100nF/50V", what)
        net += c[1]
        gnd += c[2]


_BAR_Y = 10.5      # the lighting bus bar, in the strip above the connector lands
_X24_J4 = _way_x("J4", _H.LIGHTS_LINK, "V24", 2.5)
_X24_J3 = _way_x("J3", _H.LED_DROP, "V24", 2.5)
# J6 is placed by its post row, way 1 at the -X end (rot 0): x -22.50 + 2.50 per way
_X24_J6 = (-22.50 + J6_DX + 2.5 * _H.LED_DROP.index("V24") if not RISER
           else J6_R2_X + J6_PAD1_DX - 2.5 * _H.LED_DROP.index("V24"))
_X5 = (_way_x("J2", _H.PI_5V_LINK, "V5", 2.0, 0), _way_x("J2", _H.PI_5V_LINK, "V5", 2.0, 1))

_POUR = [(-BOARD_W / 2 - CAP_EXT_X + 0.3, -BOARD_L / 2 + 0.3), (BOARD_W / 2 - 0.3, -BOARD_L / 2 + 0.3),
         (BOARD_W / 2 - 0.3, BOARD_L / 2 - 0.3), (-BOARD_W / 2 - CAP_EXT_X + 0.3, BOARD_L / 2 - 0.3)]

BOARD_NOTES = {
    # HOW THE BOARD IS HELD (quality A35, owner 2026-12-03): plastic first, then a neighbouring part
    # with its own screws, then one screw through the board.
    "mounting": {
        "retired": (
                    "R1, ordered: the cap on the v1 Pi 4's header. Not in the v2 instrument -- the "
                    "compute module sits on the brain board. It hung on the Pi's 2 x 20 header "
                    "alone"),
    },
    "outline_mm": (BOARD_W, BOARD_L),
    # the rectangle grown CAP_EXT_X west for J6 (see J5_DX); outline_mm stays the pour region
    "outline_poly": [(-BOARD_W / 2 - CAP_EXT_X, -BOARD_L / 2), (BOARD_W / 2, -BOARD_L / 2),
                     (BOARD_W / 2, BOARD_L / 2), (-BOARD_W / 2 - CAP_EXT_X, BOARD_L / 2)],
    "layers": 4,
    "thickness_mm": 1.6,
    "placements": {
        # The socket is the board's spine: 50.8 mm of pads down the middle, and what holds
        # the assembly on the Pi. Everything else lives in the strip above it.
        # ⚠ ROT 90: PinSocket_2x20_Vertical runs along Y in its own frame, so unrotated it
        # stood 51.9 mm tall on a 26 mm board and hung off both edges. "Vertical" in the
        # footprint name is the MATING direction (pins up), not the row's direction.
        # ⚠ EVERY y HERE MOVED +4.00 WHEN THE BOARD GREW, so nothing moved relative to the
        # socket or to anything else -- the board gained 8 mm on its -Y edge and the parts
        # kept their distances. electronics._cap_place's j1_y moved with them, because that
        # is the number the whole board is positioned by.
        "J1": (0.00, -4.50, 90.0),    # 4.5 from the board edge = the Pi header's own margin
        # ⚠ RE-TILED FOR THE SIDE-ENTRY BODIES. Courtyards are 16.7 x 12.0 (4-way XH) and
        # 17.2 x 10.2 (6-way PH) against the 12.4 x 5.75 of the vertical parts they
        # replace, so the three together take 50.6 of the board's 56: 0.9 mm at the east
        # edge, 0.8 and 1.4 between them, 2.3 at the west edge. Their courtyards sit 6.05 ABOVE the placement point, which is why y is 5.4
        # and not 8 -- at 8 they overhung the +Y edge by 2 mm.
        # ⚠ ALL THREE MOVED EAST, 2026-10-07, TO GET J3 OFF THE Pi'S DISPLAY CONNECTOR. The
        # cap sits 11.0 over the Pi's board (the 8.5 socket on the header's 2.5 base) and
        # this XH is 6.0 tall (JST eXH p.6), so its underside is 5.0 up. The Pi 4B's DISPLAY
        # socket is Z=5.5, centred 4.0 from the pin-1 end (the official mechanical drawing),
        # reaching about 5.75: J3's housing started at 4.1 and stood 0.5 mm INTO it over a
        # 1.7 mm strip. It starts at 6.6 now. The row had 2.2 mm of slack between courtyards
        # and that is spent: 0.1 at the east edge, 0.2 and 0.3 between them, 4.8 at the west.
        "J2": (PLACE_X["J2"], 9.40, 180.0),   # Pi 5 V in (6-way PH, courtyard 17.2 wide)
        "J4": (PLACE_X["J4"], 9.40, 180.0),   # LED 24 V in
        "J3": (PLACE_X["J3"], 9.40, 180.0),   # out to the fret boards
        # the foot drop goes in the ribbon's band, mouth -Y like the ribbon, at the -X end
        # (placed by its post row: posts at y -10.50, 2.9 below the socket's pads, ways at
        # x -22.50 / -20.00 / -17.50 / -15.00; the body runs out to y -19.7, 2.7 past the edge)
        # (2026-10-05: 2 mm in from where it was. In the instrument the mated XHP-4 housing
        # stood in the slot the trunk's ground and feed-2 conductors drop through onto
        # motor_ctrl J3 -- 3.5 mm3 into each. The gate could not see it: a plug is not a
        # built solid.)
        "J6": (-18.75 + J6_DX, -10.50, 0.0),
        # (and its two series resistors 2 mm in with it, out of its courtyard)
        "R3": (-10.50, -9.00, 180.0),
        "R4": (-10.50, -11.00, 180.0),
        # the passives drop into the band between J1's socket and the connector row
        "C1": (20.00 + J2_R2_DX, 1.00, 180.0),
        "C3": (15.00 + J2_R2_DX, 1.00, 180.0),
        "C2": (6.00, 1.00, 180.0),
        "C4": (1.00, 1.00, 180.0),
        "R1": (-5.00, 1.00, 180.0),
        "R2": (-8.00, 1.00, 180.0),
        # ⚠ THE UI RIBBON SITS IN THE NEW BAND AND FACES AWAY FROM THE POWER CABLES. The
        # band is y -17..-7, clear of the socket's pad rows at -5.8..-3.2; the part is
        # ~7.6 x 1.3 of pads with its body 3.07 beyond them. ROT 270 turns the body -Y, so
        # the ribbon leaves on the opposite edge from J2/J3/J4 -- which carry up to 3 A to
        # the Pi and 1.6 A at 24 V to the lights, and this one carries a display clock.
        # ⚠ ITS PLASTIC STOPS AT THE BOARD EDGE AND ITS PINS HANG PAST IT (2026-10-02). At
        # y -11.00 the pin TIPS were at the edge and the 4 mm of pin lay over the board --
        # where the IDC socket has to go, and that socket is ~5.5 mm across its rows on
        # pins standing ~1.4 and ~2.7 off the laminate: it would have had to sink 0.7 mm
        # into the board to seat. -17.00 (edge) + 2.135 (pad centroid -> plastic face).
        # ⚠ +0.635 WHEN IT BECAME A 2x8 (2026-10-04), SO WAYS 1-14 DID NOT MOVE. The part is
        # placed by its pad centroid, and one more pin pair moves the centroid half a pitch;
        # left at 3.80 every one of the fourteen routed ways shifted 0.635 and the first
        # route came back with UI_DC and UI_RES_N open. The new pair lands at x -1.28.
        # ⚠ AND J5_DX WEST, out of string 2's motor driver's span (see J5_DX).
        "J5": (3.80 - 0.635 + J5_DX, -BOARD_L / 2.0 + 2.135, 270.0),
        # the ribbon's 3V3 switch, off the header's -X end, unturned so IN / EN (the
        # Pi's side) face the socket's pin 1 and OUT / ILIM face the ribbon; its output
        # capacitor and limit resistor on the ribbon side, its input bypass on the other,
        # each with its live pad toward the pin it serves
        "U1": (U1_XY[0], U1_XY[1], 0.0),
        "C5": (U1_XY[0] + 3.10, U1_XY[1] - 0.80, 0.0),
        "R5": (U1_XY[0] + 3.10, U1_XY[1] + 0.90, 0.0),
        "C6": (U1_XY[0] - 3.00, U1_XY[1] - 0.80, 180.0),
    },
    # ⚠ THE SOCKET'S GROUND PADS TAKE NO STITCHING VIA, AND DO NOT NEED ONE. The check
    # exists because an SMD pad touching only a pour can be orphaned when routing carves
    # the pour up. These are PLATED THROUGH-HOLE pads: the barrel already spans B.Cu and
    # F.Cu, so each one IS its own via and reaches both pours by construction. There is no
    # room beside them either -- 2.54 mm pitch leaves ~0.8 mm between pads, under a 0.6 mm
    # via plus clearance -- so the check can only ever fail here.
    # J5.8 (the ribbon's ground way) joined them 2026-10-04: its stitch via stood 0.30 mm,
    # hole edge to hole edge, from the pin's own hole against the fab's 0.45 (quality A12).
    "stitch_exceptions": (tuple("J1.%d" % n for n in (6, 9, 14, 20, 25, 30, 34, 39))
                          + ("J5.8",)),
    # GND pour on both layers: this board carries up to 3 A to the Pi and 1.6 A to the
    # strip, and the return for both shares it.
    # Each pour is the OUTLINE less 0.3, not outline_mm's centred rectangle: that stops at the
    # old -X edge, and U1's group stands on CAP_EXT_X past it (its GND via had no plane).
    "zones": [{"net": "GND", "layer": _ly, "poly": _POUR}
              for _ly in ("F.Cu", "In2.Cu", "B.Cu")],
    # a pour the router is not told about is copper it routes signals through (motor_ctrl)
    # In2, the inner layer next to the bare face: the Pi's 5 V lane runs on B.Cu, right over it
    "plane_layers": ("In2.Cu",),
    "stitch_nets": ("GND",),
    "edge_escape": ("J5",),       # the ribbon header's edge-side row: layout._edge_row_escape
    # ⚠ THE LIGHTING BUS IS NOT A SIGNAL. Every net here was the 0.25 mm default (0.88 A at a
    # 10 C rise by IPC-2221) and this one carries 0.93 A to J3 and 0.77 A to J6.
    # 0.3 mm (~1.0 A) IS WHAT ROUTES, NOT WHAT WAS WANTED: 0.5, 0.4 and 0.35 each left one
    # GND island -- the wider rail cuts the pour in the band the UI ribbon already fans
    # across. The deliberate wide strip that sentence used to ask for is "tracks" below; this
    # width now only governs what the router still lays (the two caps' stubs).
    "net_widths": {"+24V_LED": 0.3},
    # ⚠ AND THE FRET BRANCH IS LAID BY HAND, BECAUSE THE NETCLASS COULD NOT GIVE IT MARGIN.
    # J4 -> J3 is the stretch that carries everything (1.70 A in, 0.93 A on to the fret
    # boards), and at 0.3 mm it was on a ~1.0 A track. It is one straight run in the strip
    # ABOVE the connector lands, where nothing else goes: a 1.0 mm bar (~2.4 A) at y 10.5,
    # 0.29 off J3's lands and clear of the mounting pads, dropping into the 24 V land of
    # J4 and of J3 (way 1 of each: _way_x reads harness.py). The router keeps the rest of
    # the net -- the caps -- at 0.3 mm; the 0.77 A foot branch is declared below.
    # U1's ground pin stands between its IN and EN pins, both on the Pi's 3V3: the pour
    # cannot reach it and neither could the stitcher (2026-10-05, a 1.0 x 0.3 island and
    # the pin open). It goes inward, to a via under the middle of the package, 0.31 from
    # the ILIM pad opposite and 0.33 from the pads either side.
    "tracks": [("GND", "F.Cu", 0.3, [(U1_XY[0] - 1.14, U1_XY[1]), U1_XY]),
               ("+24V_LED", "F.Cu", 1.0, [(_X24_J4, 7.13), (_X24_J4, _BAR_Y), (_X24_J3, _BAR_Y)]),
               ("+24V_LED", "F.Cu", 0.8, [(_X24_J3, _BAR_Y), (_X24_J3, 7.13)]),
               # the foot branch: 0.77 A at 0.4 mm, from J3's 24 V land down the board's
               # west side to J6's. (Left to the router with the bar declared, J6's 24 V
               # way came back open.)
               ("+24V_LED", "F.Cu", 0.4, [(_X24_J3, 7.13), (_X24_J3, 4.45),
                                          (_X24_J3 - 3.34, 1.11), (-20.25, 1.11),
                                          # x -20.25 is the gap between two of the socket's
                                          # pads, and the only one; then along above J6's
                                          # posts to its 24 V way
                                          (-20.25, -8.90), (_X24_J6, -8.90),
                                          (_X24_J6, -10.50)])],
    # ⚠ TWO GND STITCHES IN THE RIBBON'S BAND. Growing the board and fanning 13 UI signals
    # across it cut the GND pour into the main body plus small fragments, and the fragments
    # are the band's own return path -- each one is what a switch line runs over. They are
    # each anchored on a socket pad, but one pair came back as a ratline between the B.Cu and
    # F.Cu pours, which is the pour's way of saying the anchoring is a hairline rather than a
    # connection. These two vias tie the band to both planes outright.
    # Sites searched against the routed board (clearance headroom 1.213 and 1.188 mm over the
    # rule), not chosen -- the same method the optical board's bring-up pads used.
    # ⚠ AND THE LAST TWO ARE THE ONES THAT MATTER, because the first two fixed the wrong
    # thing. Every GND pad on this board is either a socket pin -- all eight of them in the
    # band, at y -4.5 -- or an SMD pad on J2/J3/J4, which touch F.Cu ONLY, being
    # surface-mount parts. So once the ribbon's fan cut the band into fragments, those
    # eight pins anchored the FRAGMENTS and the B.Cu MAIN POUR was left with no anchor of its
    # own: one ratline, B.Cu zone to F.Cu zone, and stitching the fragments did nothing for
    # it. These two sit in the new band's bottom strip, below J5's body (which reaches
    # y -14.07), where both layers carry the main pour.
    # ⚠ A FIFTH VIA WAS TRIED AT (-1.30, -6.00) AND IT WAS BOTH WRONG AND DESTRUCTIVE.
    # It was meant to anchor the 5.3 mm2 F.Cu sliver at x -1.95..-0.64 -- which turned out to
    # be anchored already, by J1.20 at (-1.27, -5.77), a GND pad my own spot-search skipped
    # because it filters SAME-NET pads and a via must not sit on one. So the via landed
    # 0.23 mm inside that pad, drop_redundant_pth_vias correctly removed it as redundant,
    # and that SECOND removal in one pass is what tipped pcbnew's SWIG container over:
    # GetFootprints() started handing back bare proxies and link_close_gaps died on
    # fp.Pads(). One removal had never shown it.
    # TWO LESSONS, BOTH ABOUT MY OWN TOOLS: a via site must clear its OWN net's pads too,
    # not just foreign ones; and the sliver diagnosis was wrong twice because a bounding-box
    # point-in-polygon with 0.3 mm of slack was asked a question it cannot answer.
    # ⚠ THE LAST ONE IS THE BRIDGE, AND IT IS THE ONLY ONE THAT WAS EVER REQUIRED. Fanning
    # 13 UI signals across the band splits the GND pour into two CLUSTERS, not merely into
    # islands, and every island in each cluster is anchored -- which is why four rounds of
    # "find the island with no anchor" all failed. Mapping each through-hole item to its
    # island index on BOTH layers settles it in one pass:
    #     MAIN     B4,F3 + B3,B2   (J1.6, J1.9, J1.14, J1.25, J1.39 and most vias)
    #     ISLAND A B1,B0 + F0,F1,F2 (J1.20, J1.30, J1.34, J5.1)
    # Nothing joined them: every through item lands inside ONE cluster on both layers. The
    # bridge has to be a point that is in cluster A on one layer and MAIN on the other, and
    # (16.62, -10.91) is exactly that -- B island 0, over the F main pour, 3.739 mm of
    # clearance headroom. One via, not a fifth guess.
    "vias": [("GND", U1_XY[0], U1_XY[1]), ("GND", 11.75, -7.00),
             ("GND", 20.00, -15.50), ("GND", 6.00, -15.50),
             # (the bridge at (16.62, -10.91) and the via at (21.50, -11.00) went when U1's group
             #  moved onto that ground, 2026-10-29; the band's clusters are not the same ones)
             # ⚠ AND ONE ON THE WEST SIDE, FOR THE SAME REASON AS THE BRIDGE ABOVE (2026-09-30).
             # The foot drop's fan (R3/R4 -> J6) and its declared 24 V branch down x -20.25 cut
             # a second cluster off west of the socket: F island x -19.6..-6.5, y -5.1..3.0 and
             # B island x -21.0..-6.7, y -5.1..-1.2, anchored on each other and on nothing else.
             # Five bar/branch variants all left it open, which is what a missing bridge looks
             # like -- not router luck. This point is in the F cluster and the B main pour.
             ("GND", -12.50, 1.20)],
    "thermal_pads": ["C3.2", "C4.2", "R5.2"],     # M29
    "router_passes": 20,           # 12 left UI_SW_D open after the 2026-10-29 band move
    # ⚠ EVERY PART IS ON ONE FACE, THE ONE TOWARD THE PI, and the socket is why: its body
    # is the standoff the cap hangs off the Pi's header by, so it has to be between the two
    # boards. On the far face it would be a bump with nothing holding the board on.
    # ⚠ THE CONNECTORS SHARE THAT FACE, AND THAT IS A HEIGHT FIX, NOT A STYLE CHOICE
    # (2026-09-22). dimensions.ELEC_STACK_D reserves 14.0 mm above the Pi's PCB and the
    # MOTOR BANK is packed against that number, so it cannot grow to suit this board. With
    # vertical connectors on the far face the cap needed 8.5 (socket) + 1.6 (board) +
    # 7.0 (XH) = 17.1 and drove 260 mm3 into the endplate -- measured by sweeping it, not by
    # looking at it. Side entry there still needs 15.85. Between the boards the connectors
    # live in the socket's own 8.5 mm gap (PH 5.5, XH 5.75), the cap's far face is bare PCB
    # at 10.1, and the cables leave sideways instead of upward into the endplate.
    # ⚠ THE PASSIVES TOO, AND THAT IS AN ASSEMBLY-COST FIX (user, 2026-09-28: "I hope you
    # aren't making a two sided board, that increases the cost"). Two LAYERS of copper is
    # standard and cheap; what costs is parts on BOTH FACES, because the fab runs a second
    # placement setup. They are 0.5 mm tall against a 8.5 mm gap, so they go where the
    # connectors are and the far face is bare laminate.
    # ⚠ AND THE POPULATED FACE IS THE DRAWING'S FRONT, because the fab's cheaper assembly
    # tier places on the top side only (quoted 2026-10-06: a board populated on its bottom
    # is Standard PCBA, 25.75 setup against 8.24). The board is installed FACE DOWN on the
    # Pi -- see electronics._cap_place.
    "single_sided": True,           # documentation: nothing reads it
    # short words for the pin legends: a legend is as wide as its longest net name
    # THE LETTERING READS AT 180 (tools/silk_read.py). The cap goes on the Pi FACE DOWN,
    # so the face a person sees is its BACK, from the player's side. Back lettering is
    # mirror writing that reads right once the board is turned over left-to-right; as
    # the cap sits, that needs the half turn. (The front then reads the same way up when
    # the cap is lifted off and rolled over toward you.)
    "silk_read": 180,
    # The Pi takes its 5 V through this cap's J2. A USB-C supply plugged into the Pi as
    # well back-feeds the 24 V trunk through the motor board's converter (bring-up review,
    # 2026-10-07): said on the face a person sees with the cap seated.
    "silk_words": [("PI 5V IN - NO USB-C SUPPLY", 103.5, 97.5, "back")],
    "silk_labels": {"+24V_LED": "24V", "+5V_PI": "5V", "SCK_FOOT": "SCK", "SDT_FOOT": "SDT",
                    "PWR_SW_UP": "SW UP", "PWR_SW_DN": "SW DN"},
    "qty_per_instrument": 1,
    "quality": {
        "power_paths": [
            # the Pi's whole supply: 3 A is motor_ctrl U5's rating and F2 is 4 A
            {"net": "+5V_PI", "from": "J2.1", "to": ["J1.2", "J1.4"], "amps": 3.0},
            # lighting bus, every zone at full white (software-capped): 1.70 A in,
            # 0.93 A on to the fret boards, 0.77 A to the foot strip (docs/lighting-bus.md)
            {"net": "+24V_LED", "from": "J4.1", "to": ["J3.1"], "amps": 1.70},
            {"net": "+24V_LED", "from": "J4.1", "to": ["J6.1"], "amps": 0.77},
            # the display's supply, behind U1: 375 mA with every pixel lit (its sheet's
            # maximum) plus the UI board's pull-ups
            {"net": "+3V3_PI", "from": "J1.1", "to": ["U1.1"], "amps": 0.4},
            {"net": "+3V3_UI", "from": "U1.6", "to": ["J5.10"], "amps": 0.4},
        ],
        # the power button's two throws: a few mA of pull-up current from the output
        # panel, switched to ground on the UI board. Signals, not supplies.
        "not_power": ("PWR_SW_UP", "PWR_SW_DN"),
        # A17 (cadkit/PCB_QUALITY.md): a connector whose pinout block is on the OTHER face,
        # and why. Way 1 is marked on the connector's own side in every case.
        "connector_labels": {
            "J1": {"standard": "the Raspberry Pi 40-pin header: its mate is the Pi itself, "
                               "which this board sits on"},
            "J6": {"back_only": "the labeller tries the connector's own side first and finds no free site there for its five-line block at 1.5 mm in the board's face within 40 mm of the part, flat or turned (run 2026-10-07, after the font change); the block is on the back, behind it"},
        },
        "waive": {
            # A17 "Break the ways when" (b): more ways than a block carries, and the mate
            # is our own board, which prints the pinout.
            "A17:J5 ways": "16-way 1.27 mm ribbon header to ui_board J2, which prints the "
                           "pinout block beside its own end; keyed IDC both ends, and way 1 "
                           "is marked here",
            # A1 does not add parallel vias up (PCB_QUALITY.md A1, "How it is checked"), so
            # it reports one barrel. The arithmetic it asks for:
            "A1:+5V_PI J2.1>J1.2": "eight 0.4 mm vias in parallel join the F.Cu lands to "
                                   "the B.Cu lane, on a 2.2 mm patch each side: 8 x 0.90 mm "
                                   "of equivalent barrel = 7.2 mm against the 1.37 mm that "
                                   "3 A needs; any two of them carry it",
            "A1:+5V_PI J2.1>J1.4": "the same eight vias as J2.1>J1.2: 7.2 mm equivalent "
                                   "against 1.37 mm needed",
        },
        # A13 (cadkit/PCB_QUALITY.md): what the DESIGN leaves open, and how many nets each
        # repeated structure is on. The pass fails on any difference from the routed board.
        # A16: the one part voltage_check.py could not rate, stated here instead.
        "pin_volts": {
            "J1": {"max": "none",
                   "src": "JLCPCB parts API attributes for C5124634 (2.54-2*20P socket): 2.5 A "
                          "a contact and no voltage figure; its datasheet is an image of the "
                          "drawing with no electrical table. Read 2026-10-06",
                   "why": "a 2.54 mm pin socket: formed contacts in a moulded body, with no "
                          "junction and no film dielectric to break down, on a header whose "
                          "highest net is the Pi's own 5 V. Its maker publishes no working "
                          "voltage to quote, and the parts of this pattern that do publish one "
                          "give hundreds of volts"},
        },
        "unconnected": {
            "J1": {
                # from the same sets the netlist uses, so moving a GPIO cannot leave this stale
                "pins": " ".join(str(_n) for _n in range(1, 41) if _n not in (
                    set(PI_5V) | set(PI_GND) | {PI_SCLK, PI_MOSI, PI_SCLK_FOOT, PI_MOSI_FOOT}
                    | {h for _s, h in UI_WAYS if h})),
                "why": "Pi header pins this cap gives no function (the GPIO map is in pi_cap.py)"
            },
            "J2.[34]": "the 6-way's two middle ways: no conductor (harness.PI_5V_LINK)",
            "J[234].MP": "JST reinforcement tab: soldered, on no net",
            "U1.4": "TPS2553 FAULT: open drain, not read"
        },
        "net_groups": [
            {
                "name": "UI ribbon: sixteen ways, sixteen nets",
                "pins": [
                    "J5.*"
                ],
                "nets": 16,
                "each": 1
            },
            {
                "name": "two lighting drops: their clock and data are separate buses",
                "pins": [
                    "J3.[34]",
                    "J6.[34]"
                ],
                "nets": 4,
                "each": 1
            },
            {
                "name": "the two drops share ground and the lights' 24 V",
                "pins": [
                    "J[36].[12]"
                ],
                "nets": 2,
                "each": 2
            },
            {
                "name": "lights lead: four ways, four nets",
                "pins": [
                    "J4.[1-4]"
                ],
                "nets": 4,
                "each": 1
            }
        ],
        # A15 tests a track against the ground copper on EVERY other layer, one at a time.
        # The gap it finds under the 5 V lane (5.03 mm, at x 3.8 y 2.5) is in the F.Cu
        # pour, three layers away, where C2 and C4 and their tracks sit.
        "return_slot_ok": {
            "+5V_PI": {"mm": 5.03,
                       "why": "a DC supply lane on B.Cu. The layer next to it is In2, the "
                              "ground plane, and that is whole under the lane's full "
                              "length (sampled every 0.25 mm). The cut is in the far "
                              "face's pour"},
            # (2026-10-07, the rule now reads the whole run of a net, not one segment.)
            # The cut is the socket's own row: its through-holes open the plane in a
            # line, and every UI line has to pass between two of them to reach the ribbon.
            "UI_RES_N": {"mm": 7.74,
                         "why": "the display's reset: driven once at start-up and then "
                                "held. It has no edge rate that needs a return path, and "
                                "the cut it crosses is the 40-pin socket's own row of "
                                "holes, which no line to the ribbon can avoid"},
            "UI_SW_A": {"mm": 6.10,
                        "why": "one contact of the UI's rotary switch: open or closed, "
                               "read as a level at human speed. Same cut, the socket's row"},
            "UI_ENC_B": {"mm": 6.89,
                         "why": "one channel of the UI's rotary encoder: a mechanical contact "
                                "read at human speed. Same cut, the socket's row (2026-10-29, "
                                "the ribbon band's move west)"},
            "UI_SW_B": {"mm": 6.81,
                        "why": "the rotary switch's other contact, as UI_SW_A. Same cut, "
                               "the socket's row (2026-10-29)"},
            "UI_SDIN": {"mm": 5.90,
                        "why": "the display's SPI data at a few MHz: 0.9 over the limit, "
                               "across the socket's own row like the others, on a run "
                               "that ends at the ribbon a few mm on. The only clocked "
                               "line here; its clock (UI_SCLK) is under 5.0 (2026-10-29)"},
            "PWR_SW_UP": {"mm": 5.34,
                          "why": "one leg of the power button: a contact that is open or "
                                 "closed, read as a level. Same cut, the socket's row"},
        },
        "pinouts": {
            "2.54-2*20P": (
                "Raspberry Pi 4 Model B Datasheet Release 1.1, p.9, s5.1.1, Figure 3 'GPIO "
                "Connector Pinout': 1 / 17 3V3, 2 / 4 5V, 6 / 9 / 14 / 20 / 25 / 30 / 34 / 39 "
                "GND, 27 / 28 ID_SD / ID_SC. Board: 1 +3V3_PI, 2 / 4 +5V_PI, 6 / 9 / 25 / 30 / 34"
                " / 39 GND, 14 / 17 / 20 / 27 / 28 open. The BOOMELE PY2.54-2xNA-8.5MM drawing "
                "(C5124634) numbers no pin; pad n = Pi pin n is the cap's own 2026-10-04 geometry"
                " (read 2026-11-18)"
            ),
            "S4B-XH-SM4-TB": "JST eXH.pdf p.6, Header / SMT type: seen from above with the "
                             "mouth pointing away and the tails toward the viewer, No. 1 "
                             "circuit is the right-hand post. KiCad JST_XH_S4B-XH-SM4-TB "
                             "has its tails at -Y, mouth +Y and pad 1 at -X: the same end. "
                             "Read 2026-10-04",
            "S6B-PH-SM4-TB": "JST ePH.pdf p.4, SMT side entry: looking into the mouth with "
                             "the board below, No. 1 circuit is on the left. KiCad "
                             "JST_PH_S6B-PH-SM4-TB: mouth +Y, pad 1 at -X -- the same end. "
                             "Ways are harness.PI_5V_LINK (5V GND nc nc GND 5V), which "
                             "reads the same from either end. Read 2026-10-04",
            "S4B-XH-A": "JST eXH.pdf p.5, Header / Side entry type, 3 circuits or more: "
                        "seen from above with the mouth pointing away and the posts toward "
                        "the viewer, No. 1 circuit is the right-hand post. KiCad "
                        "JST_XH_S4B-XH-A: pad 1 at the origin, the others toward +X, body "
                        "toward +Y (down the screen) -- turned mouth-up, pad 1 is on the "
                        "right: the same end. Ways are harness.LED_DROP (V24 GND SCK SDT). "
                        "Read 2026-10-04",
            "PZ1.27-2x8P": (
                "hanxia HX PZ1.27-2x8P WZ drawing rev A (2022/04/24), page 1/1 (LCSC C22438114 "
                "PDF p.1): a plain 2x8 at 1.27, no pin numbers; numbering is KiCad "
                "PinHeader_2x08_P1.27mm (odd one row, even the other), way order "
                "harness.UI_RIBBON at both ends (pi_cap J5 = ui_board J2, ways 1-16 the same "
                "nets) (read 2026-11-18)"
            ),
            "TPS2553DBVR": "TI SLVS841 p.5, DBV package: 1 IN, 2 GND, 3 EN (active high "
                           "on the 2553), 4 FAULT, 5 ILIM, 6 OUT. Board: 1 and 3 +3V3_PI, "
                           "2 GND, 4 open, 5 UI_ILIM, 6 +3V3_UI. Read 2026-10-05",
        },
        "manual": {
            "M1": "done 2026-10-05, read off both ROUTED boards. UI ribbon: J5 here and J2 "
                  "on ui_board (main, c9159a48) are the same footprint (PinHeader_2x08 "
                  "P1.27 Horizontal, C22438114) and carry the same net on every pad, 1 to "
                  "16 (SW_A SW_B SW_C SW_D SW_PUSH ENC_A ENC_B GND SCLK +3V3 SDIN DC CS_N "
                  "RES_N PWR_SW_UP PWR_SW_DN), so a straight-through 16-way IDC lead joins "
                  "them pin for pin. The header has no shroud: a reversed socket is an "
                  "assembly error the stripe-to-pin-1 step in INSTALL_NOTES guards, not a "
                  "wiring one. The four JST leads, pad nets read at both ends, all crimped "
                  "1:1: J2 <-> motor_ctrl J5 (5V GND - - GND 5V, PI_5V_LINK); J4 <-> "
                  "motor_ctrl J7 (24 GND SW_UP SW_DN, LIGHTS_LINK); J3 <-> fret_led_key J1 "
                  "and J6 <-> foot_led_a J1 (24 GND SCK SDT, LED_DROP)",
            "M3": "done: In2 is an unbroken GND plane under the whole board (plane_layers), "
                  "with GND pours on B.Cu and F.Cu stitched to it. Every supply path above "
                  "runs over it; no slot, and no return necks through a single via",
            "M4": "no regulator on this board. U1 (TPS2553, a switch): C6 100 nF at IN, the 0.1 uF "
                  "or more its sheet asks for, and C5 1 uF at OUT; the sheet requires no output "
                  "capacitance. C1 22 uF / 16 V + C3 100 nF on the Pi's 5 V at the socket (about 16 "
                  "uF effective at 5 V bias on an 0805 X5R); C2 4.7 uF / 50 V + C4 100 nF / 50 V on "
                  "the 24 V lighting bus -- about half its value at 24 V, which is why it is local "
                  "HF bulk only: each lit board carries its own buck and its own input capacitors",
            "M5": "5 V rail: 16 V capacitor, XH 250 V. 24 V rail: 50 V capacitors, XH 250 V, PH 100 "
                  "V. 3V3: U1 works from 2.5 to 6.5 V; C5 is a 16 V part. R1-R4 are 68 R in series "
                  "with 3.3 V logic. The two switch lines carry the output panel's pull-up, which "
                  "that board holds at or under the switch's 12 V. Contact current is M33",
            "M6": "nothing here needs matching: the display's SPI and the two LED streams are clock "
                  "and data from one master with no data returning, each through this board in a "
                  "few centimetres over the unbroken In2 plane (M3)",
            "M7": "U1, TI SLVS841 typical application: 0.1 uF at IN (C6), RILIM from ILIM to ground "
                  "(R5, 49.9k 1 %, inside the 15k to 232k the sheet allows), EN driven high (tied "
                  "to IN), FAULT an open-drain output with nothing on it, a capacitor at OUT (C5 1 "
                  "uF). No other IC",
            "M8": "U1 EN: tied to IN, on whenever the Pi's 3V3 is. ILIM: R5 to ground. No address, "
                  "mode or boot pin on the board",
            "M43": "no firmware on this board: U1 is a TPS2553 load switch and nothing else here is "
                   "programmable, so it works as it arrives",
            "M29": "four layers, 1.6 mm, 1 oz outside and 0.5 oz inside: JLCPCB's standard table, "
                   "read 2026-10-04 (A12 measured against it). Two-pad balance read off the routed "
                   "board, 2026-11-01: C3, C4 and R5 had their GND pad solid in the pour against a "
                   "track on the other, so those pads take spokes (thermal_pads)",
            "M9": "no MCU, nothing to program. Every net on the board is on a through-hole "
                  "pin of J1 or J5 or on a connector land, all reachable with a probe from "
                  "the bare back face; ground is on eight socket pins",
            "M11": "finish.py's CAD check: 18 of 18 routed parts present in the CAD, "
                   "every one where the CAD draws it, all eighteen on the one face. The lead's full build on main 5ef3691c (#840, 2026-10-07) "
                   "with this board's geometry: 0 unintended "
                   "overlaps, the rotating-part sweep clean -- the board, its parts at "
                   "their drawn heights, its mated plugs and its cables against the "
                   "plastic and the fasteners round it. RE-SIGNED 2026-10-07: the build "
                   "this cited before (b0e7a911) drew the cap 2.5 mm low on a Pi with no "
                   "DISPLAY socket and so passed a board whose J3 stood 0.5 mm into that "
                   "socket. Now: the cap at 11.0 over the Pi (8.5 socket on the header's "
                   "2.5 base), the Pi 4B's DISPLAY and CAMERA sockets drawn at Z=5.5 "
                   "from its mechanical drawing, J3 moved 2.5 mm clear. Tallest part "
                   "under the cap is J6 at 6.1, over nothing (it hangs past the Pi's "
                   "edge); J3 / J4 at 6.0 and J2 at 5.5 stand over parts no taller "
                   "than the SoC's 2.4. No mounting hole: the board "
                   "hangs on the Pi's 40-pin header. Parts the fab cannot place: none "
                   "(M30 is the tier)",
            "M10": "decision: no clamp on this board. Every connector mates inside the instrument "
                   "to its own harness. The 24 V it carries is clamped at motor_ctrl (D8, SMAJ30A) "
                   "and fused there (F3); the Pi's 5 V has motor_ctrl's crowbar (D9 + F2). The one "
                   "supply this board SOURCES to a cable, the ribbon's 3V3, is behind U1's current "
                   "limit. Polarised housings on every JST; the ribbon header is not keyed -- see "
                   "M1",
            "M15": "no regulator. U1 is a switch: 3.3 V in against a 2.5 V minimum, 0.05 V across "
                   "it at the worst, and no stability condition on its output capacitor",
            "M16": "decision: no added damping. Both inlets (J2, J4) are plugged at "
                   "assembly with the supply off -- they are inside the closed instrument "
                   "and nothing in service unplugs them. Were one plugged live: 5 V rings "
                   "toward 10 V on a 16 V capacitor, 24 V toward 48 V on 50 V parts",
            "M18": "U1 is fed by the rail it switches, so it is never driven unpowered, and it "
                   "blocks reverse current if its output is held above its input. The UI board has "
                   "no supply of its own. The two switch lines carry the output panel's pull-up and "
                   "touch no IC here",
            "M20": "no pull-up and no termination on this board. The UI's pull-ups are on the UI "
                   "board; the two LED streams are source-terminated here by R1-R4, 68 R at the "
                   "Pi's pins",
            "M21": "no converter on the board",
            "M22": "no op-amp on the board",
            "M25": "U1 has no thermal pad. 0.4 A through 135 mohm is 22 mW. Into a dead short it "
                   "holds about 0.5 A at 3.3 V, 1.7 W, until its own thermal cut-out cycles it: the "
                   "part's designed behaviour, and the fault is not a running condition",
            "M26": "U1 IN is the Pi's side and OUT the ribbon's, by its pinout above. Every other "
                   "net keeps one name from header pin to connector way",
            "M27": "no strap, boot or debug pin is used: header pins 27 / 28 (the HAT ID bus) are "
                   "not connected, and none of the pins taken (7 11 12 13 15 16 18 22 29 31 38 40, "
                   "the SPI0 / SPI5 pairs) is read by the Pi at boot",
            "M28": "JST's own parts: S4B-XH-SM4-TB(LF)(SN) C161861, S6B-PH-SM4-TB(LF)(SN) C265405, "
                   "S4B-XH-A(LF)(SN) C157925 -- the cited drawings are theirs. The 2x20 socket and "
                   "the 2x8 header are symmetric pin fields with no maker numbering. One IC: "
                   "TPS2553DBVR C55266, the constant-current part (not the -1 latch-off one), "
                   "SOT-23-6, pinout above",
            "M31": "name and revision on the front; J2 / J3 / J4 / J6 pin names on the back, "
                   "over each connector, the face that shows with the cap on the Pi; designators at 1.0 mm or larger (A12). The ribbon header's "
                   "pin-1 mark is the footprint's, outside the body",
            "M32": "pitches read from the KiCad files: XH 2.50, PH 2.00, socket "
                   "2.54, ribbon header 1.27. XH 3 A per contact at AWG 22, PH 2 A "
                   "(JST eXH / ePH p.1). Every connector is in the instrument's one order "
                   "(harness.py): power on way 1, GND on way 2, data or nothing on 3 and "
                   "4, and J2's second pair mirrored on 5 and 6. 24 V is on XH and 5 V on "
                   "PH. J6 is the through-hole side-entry XH (same housing; the SMT one "
                   "does not fit its band -- the note at FOOT_PINS)",
            "M33": "5 V: 3 A through J2's two PH contacts (1.5 A each, 75 % of 2 A) and socket pins "
                   "2 + 4. 24 V: 1.70 A through J4's one contact (57 %), 0.93 A through J3's one XH "
                   "contact (31 % of 3 A), 0.77 A through J6's one XH contact (26 %; both figures "
                   "are a software cap with every zone at full white). 3V3: the display is 345 mA "
                   "typical / 375 max with every pixel lit (Newhaven NHD-2.7-12864WDW3 sheet p.6, "
                   "read 2026-10-05), under 0.1 A for a white-on-black page, plus a few mA of "
                   "pull-ups: 0.4 A declared. That is 80 % of the 0.5 A commonly quoted for the "
                   "header's 3V3 pins -- NOT a figure from a Pi 4 document, none was found -- so a "
                   "full-white frame is the one case worth measuring on the first unit (the Pi's "
                   "3V3 at the header). Volts: 0.30 V from 3.3 to the module's 3.0 V minimum; U1 "
                   "0.03 to 0.05 V (85 to 135 mohm), ribbon about 0.13, UI board about 0.06: 0.24 V "
                   "at the worst. Through header pin 1 alone, one socket contact (3 A class)",
            "M34": "U1: IN from the Pi's 3V3 (header pin 1), OUT to the ribbon's way 10; nothing "
                   "else on the board is active. SPI0 SCLK / MOSI and SPI5 SCLK / MOSI leave the Pi "
                   "as outputs and reach inputs on the lit boards through 68 R; the UI nets keep "
                   "one name from the header pin to the ribbon way. The two switch lines touch "
                   "nothing here",
            "M35": "TI publishes no errata document for the TPS2553; a web search (2026-10-05) "
                   "found only forum threads on behaviour the sheet already describes -- FAULT is "
                   "deglitched and can trail a marginal overload, and the part cycles thermally "
                   "while limiting. Neither matters here: FAULT is not used",
            "M36": "3V3 to the ribbon: U1, current-limited at 475 to 565 mA (RILIM 49.9k, the "
                   "sheet's own row), constant-current with thermal cut-out, so a short on the "
                   "ribbon costs the Pi at most 0.57 A. 24 V to the lit boards: fused at its "
                   "source, motor_ctrl F3 (3 A), which is every XH contact's own rating. 5 V does "
                   "not leave this board except into the Pi",
            "M38": "every part is on the front, the face toward the Pi, inside the 11.0 mm the "
                   "socket and the Pi's header base hold the boards apart; the 0805s lie along X, parallel to the long edges, and the "
                   "nearest is over 4 mm from an edge. Routed outline, no V-score, no "
                   "mounting hole: the board hangs on the 40-pin socket. All five cables "
                   "leave sideways (side-entry parts) with open board edge in front",
            "M39": "U1 FAULT is an open-drain output and is left open. Unused header pins are the "
                   "Pi's own and have no pad on a net. J4 / J6 / J3 carry no unused way that is not "
                   "named in harness.py",
            "M40": "68 R, 22 uF, 4.7 uF and 100 nF are stock values. R5 is 49.9k 1 %, the tolerance "
                   "the limit's table assumes, and says so; U1's description gives its limit. "
                   "Nothing needs a heatsink",
        },
    },
    "zone_clearance": 0.5,      # inherited KiCad default, unreviewed
}
if REV == 1:
    # R1, AS ORDERED: what the 2026-10-29 band move changed, put back (the offsets above
    # are zero). `OUT_DIR` is PI_CAP_OUT for a trial; the geom as made is elec/rev1.
    BOARD_NOTES.pop("outline_poly")
    BOARD_NOTES["zones"] = [("GND", "F.Cu", 0.3), ("GND", "In2.Cu", 0.3), ("GND", "B.Cu", 0.3)]
    _v = BOARD_NOTES["vias"]
    assert _v[3] == ("GND", 6.00, -15.50)
    BOARD_NOTES["vias"] = (_v[:1] + [("GND", 21.50, -11.00)] + _v[1:3]
                           + [("GND", -14.00, -15.50), ("GND", 16.62, -10.91)] + _v[4:])
    BOARD_NOTES["router_passes"] = 12
    del BOARD_NOTES["thermal_pads"]
    BOARD_NOTES["quality"]["connector_labels"]["J4"] = {'back_only': "the labeller tries the connector's own side first and finds no free site there for its five-line block at 1.5 mm in the board's face within 40 mm of the part, flat or turned, that is not along another connector's pins (run 2026-10-07, after the lead order change); the block is on the back, behind it"}
    for _n in ("UI_ENC_B", "UI_SW_B", "UI_SDIN"):
        del BOARD_NOTES["quality"]["return_slot_ok"][_n]
if RISER:
    # R2 ON THE RISER (see RISER): the outline, the moved parts, and the declared copper
    # that lived in the band past the Pi's edge.
    _x0, _x1, _y0, _y1 = R2_EDGE
    BOARD_NOTES["outline_mm"] = (_x1 - _x0, _y1 - _y0)
    BOARD_NOTES["outline_poly"] = [(_x0, _y0), (_x1, _y0), (_x1, _y1), (_x0, _y1)]
    _pr = [(_x0 + 0.3, _y0 + 0.3), (_x1 - 0.3, _y0 + 0.3), (_x1 - 0.3, _y1 - 0.3), (_x0 + 0.3, _y1 - 0.3)]
    for _z in BOARD_NOTES["zones"]:
        _z["poly"] = _pr
    _pl = BOARD_NOTES["placements"]
    # J5 mouth -X: its plastic on the board's -X edge (2.135 from the pad centroid), the pins
    # and the IDC socket past it, off the Pi's SD end
    _pl["J5"] = (_x0 + 2.135, -2.30, 180.0)
    # ⚠ J5.8 (the ribbon's GND way) IS WALLED IN by its neighbour pins and the edge, and its
    # edge escape (layout._edge_row_escape, k=0, B.Cu along the edge to x0 + 5.27) reached the
    # plane through a strip of B.Cu pour between UI_SW_B and the edge. close_last can cut
    # pour, not track: on route A1 (2026-11-05) its UI_ENC_A closure ran down that strip, the
    # escape was joined to nothing, and close_last put the closure back with UI_ENC_A open.
    # So the escape carries on as drawn GND track, along the same y in the strip no signal
    # uses on any of 11 routes, to x0 + 25 where the B.Cu pour is wide (lead, 2026-11-05: try
    # this before a J5 pinout change).
    BOARD_NOTES["tracks"].append(("GND", "B.Cu", 0.25, [(_x0 + 5.27, _y0 + 0.93),
                                                        (_x0 + 25.0, _y0 + 0.93)]))
    _pl["J6"] = (J6_R2_X, J6_R2_Y, 180.0)
    _pl["R3"] = (-17.00, 2.50, 180.0)
    _pl["R4"] = (-17.00, 0.70, 180.0)
    # the two band vias are off the board now; the rest stand
    BOARD_NOTES["vias"] = [v for v in BOARD_NOTES["vias"] if v[2] > _y0 + 0.5]
    # the foot branch is the bar, carried on west under J3 to J6's 24 V way (J6 is in the row)
    _tr = BOARD_NOTES["tracks"]
    _i = next(i for i, t in enumerate(_tr) if t[0] == "+24V_LED" and t[2] == 0.4)
    _tr[_i] = ("+24V_LED", "F.Cu", 0.6, [(_X24_J3, _BAR_Y), (_X24_J6, _BAR_Y), (_X24_J6, J6_R2_Y)])
    # R5.2 here: its GND is a track to a via, and the F.Cu pour reaches it at one point
    # between the +3V3_UI wrap and the via -- one spoke, which DRC calls starved. Solid,
    # that one point IS a neck the width of a spoke, against R5.1's 0.25 track: balanced
    # as M29 wants without a relief the pour cannot complete (route r2, 2026-11-03).
    BOARD_NOTES["thermal_pads"] = [p for p in BOARD_NOTES["thermal_pads"] if p != "R5.2"]
    _q = BOARD_NOTES["quality"]
    _q["manual"]["M29"] += ("; on the riser (R2) R5.2 is solid: its GND is a track to a "
                            "via, and the pour meets it at one neck")
    # J3 and J4 are in the row between the socket and the outline: no free site on the
    # front for a pinout block, as on R1 for J4 and J6
    # ⚠ J3 IS back_if_full, NOT back_only: on 1 route of 11 (nudge n6, 2026-11-05) the
    # labeller found room for a word at each of J3's ways on the front -- "1 24", "G", "SCK",
    # "SDT", front-reading, way 1 marked, no silk DRC -- and back_only then failed hard as
    # stale. Either face is right for it; J4 has never landed on the front.
    _why = "the labeller tries the connector's own side first and finds no free site there for its pinout block at 1.5 mm in the board's face within 40 mm of the part, flat or turned (route r2 on the riser, 2026-11-03): the cap is the Pi's 85 x 56 now and the row of connectors fills its edge; the block is on the back, behind it"
    _q["connector_labels"]["J3"] = {"back_if_full": _why}
    _q["connector_labels"]["J4"] = {"back_only": _why}
    # moved off the socket's row with J5, the switch line no longer crosses the cut
    del _q["return_slot_ok"]["UI_SW_B"]
    # J5 at the board's -X end: the encoder line runs along the socket's rows to reach it,
    # so it crosses the same cut for longer (route r3, 2026-11-03)
    _q["return_slot_ok"]["UI_ENC_B"] = {
        "mm": 16.60, "why": "one channel of the UI's rotary encoder: a mechanical contact read "
                            "at human speed. The cut is the 40-pin socket's rows of holes, "
                            "which the line runs beside to J5 at the board's -X end"}
    _q["return_slot_ok"]["UI_SCLK"] = {
        "mm": 5.94, "why": "the display's SPI clock at a few MHz: 0.93 over the limit, across "
                           "the socket's own row as UI_SDIN is, on a run that ends at the "
                           "ribbon a few mm on (route r4 on the riser, 2026-11-03)"}
    _q["return_slot_ok"]["UI_CS_N"] = {
        "mm": 5.82, "why": "the display's chip select: one edge a transfer, held through it. "
                           "0.81 over the limit, the socket's row, as UI_SCLK (route r4)"}
    # ⚠ THE SOCKET ROW IS SIGNED TO ITS CEILING, NOT TO ONE ROUTE'S LENGTH (lead, overnight
    # 2026-11-05, reversible). Ten full reroutes, each with one small part nudged, came back
    # with these crossings at 5.85-8.17 mm: an exact signature only proved that a reroute
    # drew identical copper, and failed 7 of 10. The cut is the 40-pin socket's two rows of
    # holes and cannot move. Measured on route r4's pours: the widest void across the rows is
    # 6.55 mm (F.Cu; In2 6.05, B.Cu 5.95), and the router's longest single crossing of it, at
    # 45 degrees, 9.26. So 9.3: a line that crosses the row once passes, one that runs along
    # it still fails. UI_ENC_B keeps its exact length (it runs along the rows to J5 by
    # design), and +5V_PI is another cut.
    for _n in ("UI_RES_N", "UI_SW_A", "UI_SDIN", "UI_CS_N"):
        _q["return_slot_ok"][_n]["mm"] = 9.3
    # UI_SCLK and PWR_SW_UP stay signed to the same ceiling. With the slow lines at 0.15
    # (below) neither crossed the row on eleven reroutes and both were deleted, as quality then
    # failed an entry no route used. Since cadkit 6783ee1 such an entry is a WARN, and over 29
    # reroutes with UI_DC / UI_RES_N on pins 37 / 36 (2026-11-06) PWR_SW_UP crosses on the
    # unmoved route and UI_SCLK on three nudged ones: whether a line crosses is the router's
    # pick on the day, so the row's lines are signed to the row, used or not. UI_ENC_B's run
    # beside the rows to J5 came back 16.83-17.09 mm on all eleven, against the 16.60 one route
    # measured: signed to 17.5, still short of a second pass along the row.
    # UI_ENC_A now crosses the row once, as the others do (5.43 mm on the unmoved route): the
    # same ceiling.
    for _n in ("UI_SCLK", "PWR_SW_UP"):
        _q["return_slot_ok"][_n]["mm"] = 9.3
    _q["return_slot_ok"]["UI_ENC_B"]["mm"] = 17.5
    _q["return_slot_ok"]["UI_ENC_A"] = {
        "mm": 9.3, "why": "the encoder's other channel, a mechanical contact read at human "
                          "speed, crossing the 40-pin socket's rows once on its way to J5"}
    # ⚠ THE SLOW LINES ARE DRAWN AT 0.15, TO MAKE ROOM UNDER THE SOCKET (2026-11-05). In1 at y
    # -7..-8 under J1 is the lane UI_RES_N, UI_SW_C, UI_SW_PUSH and UI_ENC_B all want, and at
    # 0.25 mm (0.39 a lane with clearance) it holds three: two nudged reroutes in eleven left
    # UI_RES_N open, and drawing it there, or moving a part, only took the lane from another
    # (work items 2026-11-05). These are switch contacts, an encoder and a reset line: micro-
    # amps at human speed, so width buys them nothing. 0.15 is 0.29 a lane, over the fab's
    # 0.127 floor.
    for _n in ("UI_SW_*", "UI_ENC_*", "PWR_SW_*", "UI_RES_N"):
        BOARD_NOTES["net_widths"][_n] = 0.15
    # J3 STAYS back_only (2026-11-05, measured). Over 33 full reroutes (unmoved + ten single
    # nudges, three series) its way words found a front site only when R2 itself was nudged
    # to (-8.53, 0.03): at (-8.00, 1.00) R2's courtyard takes the site. R2 placed there for
    # good cost the board its routing (0 of 11 reroutes clean, UI_RES_N open on 6), and a
    # router via keepout over the site changed nothing. So the declaration stands; it goes
    # stale only on a route with R2 moved.


# ── THE PI'S 5 V, DECLARED (2026-10-01) ──────────────────────────────────────────────────
# J2 (from motor_ctrl's J5) -> J1 pins 2 and 4 is the Pi's ENTIRE supply, up to ~3 A, and
# the router laid it as 67 mm of 0.25 mm (0.88 A at a 10 C rise) through ONE 0.3 mm via.
# Same fault, same day, as motor_ctrl's side of this cable. It is now one B.Cu lane:
# a field of 0.4 mm vias beside J2's two 5 V lands, 2 mm (3.95 A) across
# the board between the cap row's stitch vias and the header, round the west end of the
# header outside pin 1, and into pins 2 and 4. The return is the two GND pours.
# The caps' stubs stay the router's.
BOARD_NOTES["vias"] = list(BOARD_NOTES.get("vias", [])) + [
    # ⚠ BESIDE THE LANDS, NOT IN THEM (quality A12, 2026-10-04). The vias used to sit two to
    # a land, inside J2's two 5 V lands: 0.40 mm3 of open barrel in a land printed with
    # 0.70 mm3 of paste, on the joint that carries the Pi's whole supply. They are now a
    # field of eight in the strip between the lands and the capacitors, joined to the
    # lands on F.Cu and to the lane on B.Cu.
    ("+5V_PI", x + J2_R2_DX, y, 0.4, 0.8) for x in (17.9, 19.0, 20.1, 21.2) for y in (3.75, 2.65)]
BOARD_NOTES["tracks"] = list(BOARD_NOTES.get("tracks", [])) + [
    # J2's two 5 V lands are its outside ways, 10 mm apart, with the grounds and the two
    # unused ways between them: each drops onto one end of a patch that runs under all six,
    # and the via field is in the patch's middle.
    ("+5V_PI", "F.Cu", 1.0, [(_X5[0], 6.5), (_X5[0], 3.2)]),
    ("+5V_PI", "F.Cu", 1.0, [(_X5[1], 6.5), (_X5[1], 3.2)]),
    ("+5V_PI", "F.Cu", 2.2, [(_X5[0], 3.2), (_X5[1], 3.2)]),
    ("+5V_PI", "B.Cu", 2.2, [(21.2 + J2_R2_DX, 3.2), (17.9 + J2_R2_DX, 3.2)]),
    # the two capacitors, straight onto the F.Cu patch: left to the router they came back
    # joined through a via in C3's land and 46 mm of 0.2 mm track to C1
    ("+5V_PI", "F.Cu", 0.6, [(20.95 + J2_R2_DX, 1.0), (20.95 + J2_R2_DX, 2.6)]),
    ("+5V_PI", "F.Cu", 0.4, [(15.48 + J2_R2_DX, 1.0), (15.48 + J2_R2_DX, 1.9),
                             (16.6 + J2_R2_DX, 3.0)]),
    ("+5V_PI", "B.Cu", 2.0, [(19.4 + J2_R2_DX, 3.2), (19.4 + J2_R2_DX, 2.5), (-1.5, 2.5), (-4.4, -0.4),
                             (-25.3, -0.4)]),
    ("+5V_PI", "B.Cu", 1.6, [(-25.3, -0.4), (-26.1, -1.2), (-26.1, -5.77), (-24.13, -5.77)]),
    ("+5V_PI", "B.Cu", 1.2, [(-24.13, -5.77), (-21.59, -5.77)]),
]

# ⚠ AND THE HEADER'S EAST HALF NEEDS ITS OWN GROUND BRIDGE. The B.Cu pour cannot pass
# between J1's pads (0.84 mm gaps, less two clearances), so the ground south of the header
# reaches the rest only where the router happens to leave F.Cu open -- and with the lane in
# it did not: UI_SW_PUSH ran a U round the whole east cluster (three F fragments, two B,
# J1.30 and J1.34 in them) and no via site joins it to the main pour on either face
# (searched: 0 sites). So the link is DRAWN, before routing, where no route has used
# B.Cu: from J1.30 up through the gap between pins 29 and 31 into the strip the lane leaves
# north of the header. 0.25 mm in a 0.84 mm gap, 0.295 a side.
BOARD_NOTES["tracks"] += [("GND", "B.Cu", 0.25, [(11.43, -5.77), (12.70, -4.50),
                                                (12.70, -1.20)])]

# THE POWER BUTTON TOOK THIS BOARD TO FOUR LAYERS (2026-10-04). Its two lines are the only
# nets that cross the whole board -- ribbon header at -Y, J4 at +Y -- and they cross it
# through the band the ribbon's own fan already filled. Measured, on two layers: routed
# free, 2 then 3 nets open; drawn by hand down two socket gaps on F.Cu, 3 open and 3
# violations, because two columns on F leave B.Cu as the only layer east-west traffic can
# cross on. The band had been at its limit since the ribbon arrived -- the six hand-placed
# GND bridge vias above are what that looked like. So In2 is a ground plane (which makes
# those bridges redundant rather than load-bearing) and In1 is a second signal layer.


# ⚠ UI_RES_N GOES DOWN BEFORE C6, NOT ROUND IT (R2, 2026-11-06). On R2 the reset line is
# J5 way 14, which escapes round the north end of the edge row and arrives at (-27.53, 2.87)
# with C6 (U1's decap) and its ground land straight ahead. Left to the router it either ran
# past C6 on F.Cu or took B.Cu under U1, and the B.Cu run split U1's ground pour: 28 of 29
# reroutes clean, the 29th (one nudge of C6) left UI_RES_N open; a pre-laid B.Cu run past
# U1 was 13 of 30. So the escape ends in a short F.Cu jog to a via short of C6 and the
# router takes it from there on In1. 29 of 29 clean (unmoved, 10 fresh nudges, 18 earlier).
if REV != 1:
    BOARD_NOTES["tracks"] += [
        ("UI_RES_N", "F.Cu", 0.15, [(-27.53, 2.87), (-28.43, 2.12), (-28.73, 2.12)])]
    BOARD_NOTES["vias"] = list(BOARD_NOTES.get("vias", [])) + [("UI_RES_N", -28.73, 2.12)]


if os.environ.get("PI_CAP_TRIAL"):
    # A placement trial: {ref: [x, y, rot]} in this file's frame (KiCad x - 100, 100 - KiCad
    # y), on top of everything above. For robustness runs: a full reroute is deterministic,
    # so the measure is the same board with one small part nudged, not the same board again.
    with open(os.environ["PI_CAP_TRIAL"], encoding="utf-8") as _fh:
        BOARD_NOTES["placements"].update({_r: tuple(_v) for _r, _v in json.load(_fh).items()})


if __name__ == "__main__":
    pi_cap(tag="picap")
    ERC()
    generate_netlist(file_=os.path.join(OUT_DIR, "pi_cap.net"))
    netcheck.grounds_meet(os.path.join(OUT_DIR, "pi_cap.net"))
    import volts_decl                   # A16: generated, see volts_decl.py
    volts_decl.into(BOARD_NOTES, "pi_cap")
    BOARD_NOTES["silk_rev"] = "r%d" % REV  # the printed rev IS the switch (cad_geom_check)
    import r1_silk                        # ordered R1: silk as sent
    if REV == 1:
        r1_silk.as_ordered(BOARD_NOTES)
    import part_alternates
    part_alternates.stamp(BOARD_NOTES)    # cadkit M42: alternates + waivers, one table
    with open(os.path.join(OUT_DIR, "pi_cap.board.json"), "w") as f:
        json.dump(BOARD_NOTES, f, indent=2)
    # ⚠ THE UI WAYS COUNT TOO. This line kept its own copy of the used-pin set and did not
    # learn about the ribbon, so it said 12 while the board was holding 25 of the header's
    # pins. A summary that is computed separately from the thing it summarises drifts the
    # first time the design changes -- so it reads the same UI_WAYS the netlist does.
    _used = (set(PI_5V) | set(PI_GND) | {PI_SCLK, PI_MOSI, PI_SCLK_FOOT, PI_MOSI_FOOT}
             | {h for _s, h in UI_WAYS if h})
    print("board %.1f x %.1f mm, %d of the header's 40 pins used (%d of them the UI ribbon's), "
          "SPI streams continuously (see docstring)"
          % (BOARD_W, BOARD_L, len(_used), len({h for _s, h in UI_WAYS if h})))
