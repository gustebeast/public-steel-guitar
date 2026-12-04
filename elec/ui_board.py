"""THE UI BOARD -- the encoder, the display's connector, and one ribbon to the Pi.

    py -3.12 elec/ui_board.py       # -> elec/out/ui_board.{net,board.json}
    "C:/Program Files/KiCad/10.0/bin/python.exe" elec/finish.py elec/out/ui_board

WHAT IT IS. The whole user interface of the instrument is one display and one control,
and the display is a bought MODULE (Newhaven NHD-2.7-12864WDW3: white on black at
63.41 x 32.69, which is the size the legibility budget in BOM.md settles on, and that
combination is not sold as a bare panel). So this board carries the CONTROL, the
module's connector, and the single cable that leaves the station.

THE DISPLAY IS ON A RIBBON (user, 2026-10-19), and the module is the -M: the same panel
with a 20-way 1.0 mm FFC socket on its back instead of twenty bare holes. J1 is its mate,
a JLC-placed FFC socket on this board's +Y edge, and a stock 50 mm cable joins the two.
No solder anywhere on the bought module.

THE CONTROL IS ONE PART. Alps RKJXT1F42001 (LCSC C160841): a 15-pulse / 30-detent
incremental encoder that turns for ever either way, a 4-direction stick, and a centre
push, all on one 17 x 17 shaft. Stepped, clicky, infinite, plus N/E/S/W in a single
through-hole part -- which is the entire UI requirement.

  WARNING: THE DIRECTION LETTERS ARE NOT COMPASS POINTS. Alps names the four contacts
  A B C D and the drawing's arrows are the part's own frame; which one is "north" to a
  player depends on how the part is clocked in the deck and which way they sit. The
  nets are therefore SW_A..SW_D, and the N/E/S/W assignment is made once in firmware
  against the built instrument. Naming them north/east here would be a guess frozen
  into copper.

THE GEOMETRY COMES FROM src/ui_panel.py, AND SO DOES THE CAD'S. That module owns where
the station sits on the deck, and both sides read it: this file derives every placement
from it, and after routing src/board_geom.py reads the finished .kicad_pcb back and the
CAD draws THAT. Nothing is typed twice, and nothing downstream can drift from what was
actually fabbed -- which is the failure elec/export_geom.py exists to have ended.

-- WHY THE CONNECTORS ARE THE CONNECTORS THEY ARE ---------------------------
J1 is a Molex 52271-2079: 20 ways at 1.0, 3.0 high, BOTTOM contact, flip-lock actuator,
its mouth facing +Y, under the module. Bottom contact because the cable
arrives contacts-down: it leaves the module's socket contacts-up against that board and
loops round under it without turning over (src/ui_panel.ffc_path). It was a 1x20 2.54
header the module plugged onto, which needed a socket SOLDERED onto the bought module.

J2 is a RIGHT-ANGLE 2x7 IDC box header, and every word of that was forced:
  * IDC, because fourteen crimps is fourteen chances to get one wrong and a ribbon is
    one press. The project's no-solder-off-a-PCB rule is satisfied either way.
  * right-angle, because the board hangs UNDER the deck with 11.74 mm of air over it and
    a vertical box header stands about 13.5. The ribbon leaves -X, under the deck,
    toward the keyhead bay, which is where the Pi is.
  * 2x7 and not 2x10, because the board is 32 deep and a 2x10's shroud is 33.2 long. The cost is the
    interleaved ground returns a 20-way would have carried: SCLK gets GND on one side
    and +3V3 -- an AC ground -- on the other, and that is the best a 14-way can do.

-- WHY THERE ARE SEVEN RESISTORS AND NO DEBOUNCE CAPACITORS ------------------
Every contact on the encoder is a dry switch to a common, so each of the seven signals
needs a pull-up. 10k external rather than the Pi's own ~50k internal, because the run is
half a metre of ribbon through an instrument full of stepper drivers and a CAN bus.

No capacitor across any of them. An RC debounce puts the cap's charge through the
contact at every make, and this contact is rated 10 mA with a 50,000-cycle life on the
directions and 15,000 on the encoder -- the cheapest way to spend that life. Debouncing
is done in the Pi's software, where it costs nothing and can be tuned.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
# SKiDL names its log after the script and drops it in the CWD at IMPORT time, so this
# has to happen before the skidl import. Every derived file belongs in elec/out.
os.makedirs(OUT_DIR, exist_ok=True)
os.chdir(OUT_DIR)

import json  # noqa: E402

from skidl import ERC, Net, Part, Pin, generate_netlist, subcircuit  # noqa: E402

import netcheck                                      # noqa: E402
from src import ui_panel as UI                       # noqa: E402

P = Pin.types.PASSIVE

ENC_FP = "Steel:Alps_RKJXT1F42001"
# ⚠ MOLEX, NOT JUSHUO (2026-10-23). It was JUSHUO's AFA07-S20FCA-00 (C262724), which has no
# published current rating: LCSC said its 0.5 A is the "general industry theoretical
# maximum" for the pitch and would not stand behind 375 mA on one way. The module has ONE
# VDD way, so splitting the rail is not possible; a rated part is. 52271 is the module's own
# socket's series and Molex rate it 0.5 A (PS-52271-053). KiCad has no footprint for it, so
# Steel.pretty's is drawn off Molex's sales drawing SD-52271-036.
DISP_FP = "Steel:Molex_52271-2079_1x20-1MP_P1.0mm_Horizontal"
# ⚠ THE SAME HEADER AS THE PI CAP'S END (user, 2026-10-02: "both ends of the connection are
# our custom PCB so we can pick whatever connector we want"). This was a 2.54 mm IDC box
# header, which takes 1.27 ribbon; the cap's end is a 1.27 mm header, which takes 0.635.
# No cable joins those. The cap cannot take 2.54 (it lives in an 8.5 mm gap), so this end
# moves to the HX PZ1.27 right-angle family (a 2 x 7 at first). It is NOT shrouded --
# nobody stocks a shrouded 1.27 header this size -- so pin 1 is marked in silk at both
# ends.
# ⚠ 2x8 SINCE THE POWER BUTTON (2026-10-04): the same family's next size, HX PZ1.27-2x8P WZ,
# LCSC C22438114, and a stock 16-way lead. Ways 1-14 are where they were.
RIBBON_FP = "Connector_PinHeader_1.27mm:PinHeader_2x08_P1.27mm_Horizontal"
PWR_FP = "Steel:Legion_PB-22E85"

PULLUP = "10k"

# -- J1: the display module, 4-wire SPI -------------------------------------
# Newhaven's pin table (datasheet p.4, Serial Interface) read 2026-09-25, and the -M's
# drawing carries the same table (read 2026-10-19). Everything
# not listed is VSS on their own table, so it is wired to GND rather than left open --
# a floating pin on a 20-way header is an antenna and a probing hazard both.
#
# BS1 = 0, BS0 = 0 SELECTS 4-WIRE SPI, and that is now READ, not inferred: the
# "MPU Interface Pin Selections" table on p.5 gives BS1/BS0 as 1/1, 1/0, 0/1, 0/0 for
# 6800, 8080, 3-wire and 4-wire respectively. An earlier note in BOM.md flagged this as
# the standard SSD1322 mapping that wanted a human's eyes on the PDF before the board
# was fabbed. It has had them, and the standard mapping was right.
#
# /SHDN is tied to VDD rather than run to the Pi. It is internally pulled high, so this
# changes nothing electrically and removes a node that would otherwise float at the end
# of half a metre of ribbon. The display is blanked by command, not by dropping its
# boost converter.
DISP_PINS = {
    1: "GND", 2: "+3V3", 3: "NC_BC_VDD", 4: "DC", 5: "GND", 6: "GND",
    7: "SCLK", 8: "SDIN", 9: "NC_9", 10: "GND", 11: "GND", 12: "GND",
    13: "GND", 14: "GND", 15: "NC_VCC", 16: "RES_N", 17: "CS_N", 18: "+3V3",
    19: "GND", 20: "GND",
}
# WAY n OF J1 IS MODULE PIN n, and that is geometry, not a choice. The ribbon only bends
# about its width, so each conductor keeps its X from one socket to the other: the
# module's pin 1 is at +X (ui_panel.MOD_FFC_PIN1_DIR) and J1, turned 180 so its mouth
# faces +Y, has its pad 1 at +X too. If the module's pin 1 were ever found at -X, every
# way here would reverse -- VDD would land on BS1 -- so it is asserted, not assumed.
assert UI.MOD_FFC_PIN1_DIR == +1 and UI.MOD_FFC_N == len(DISP_PINS), (
    "the module's FFC pin 1 is not at +X: J1's ways would be module pins 21 - n")

# -- J2: the ribbon to the Pi -----------------------------------------------
# ⚠ THE FAR END OF THIS CONNECTOR IS NOT DECIDED, so this order is provisional (user
# asked how the cable reaches the Pi, 2026-09-28). A 2x7 IDC socket pushes onto any seven
# adjacent pin-pairs of the Pi's 40-way header, and NO seven of them fit these 14 ways:
# the best block offers 11 GPIO (pins 11-24 or 15-28) against the 12 signals below, and
# wanting hardware SPI0 costs two more (it lives on pins 19/21/23/24 and claims GPIO9 for
# a MISO the display never uses). Pins 1-14, the obvious block, is the worst: 8 GPIO, and
# motor_ctrl's J5 already feeds 5 V onto four of them.
#
# THE ADAPTER THAT RESOLVES IT ALREADY EXISTS: bronner's elec/pi_cap.py, a 2x20 socket on
# the Pi's header with every unused pin explicitly netted PI_NC_<n> -- so all fourteen ways'
# worth of GPIO is already on its copper and the "which seven pins" problem goes away
# entirely. It has no room for a 2.54 IDC (its connectors live in an 8.5 mm gap and a 2.54
# male header is 8.54 before its socket goes on), so it wants a 1.27-pitch 2x7 or an FFC,
# and it is not on main yet. See BOM.md -- and note that IT WILL REORDER THESE WAYS either
# way, because a connector reaching the Pi has its pin positions chosen for it, which is
# exactly the freedom the order below was chosen for.
#
# ORDERED FOR THE CLOCK. A 14-way flat cable has one ground to give, so it is spent
# where it buys the most: conductor 8 sits beside SCLK on 9, and +3V3 on 10 sits on its
# other side. Both are AC grounds at the Pi, so the clock runs between two quiet
# conductors for the whole length. The switch lines are slow and share the far end.
# ⚠ THE ORDER IS harness.UI_RIBBON NOW, the list the Pi cap's J5 is also held to. The
# order that stood here (switches on 1-7, ground on 8) was this board's own and matched
# nothing at the far end.
import harness as _H  # noqa: E402
RIBBON_PINS = {_i + 1: _n for _i, _n in enumerate(_H.UI_RIBBON)}
# What J2's pinout block calls each way: at the nets' own names the block is 20 mm wide.
# Two of the labeller's default short words would both have read "A".
RIBBON_WORDS = {"SW_A": "SWA", "SW_B": "SWB", "SW_C": "SWC", "SW_D": "SWD",
                "SW_PUSH": "PUSH", "ENC_A": "ENA", "ENC_B": "ENB", "SCLK": "SCK",
                "SDIN": "SDI", "DC": "DC", "CS_N": "CS", "RES_N": "RES",
                "PWR_SW_UP": "PUP", "PWR_SW_DN": "PDN", "+3V3": "3V3", "GND": "GND"}


# -- SW1: the Alps part's own pin names, off its drawing and LCSC's symbol --
ENC_PINS = {
    "A": "SW_A", "B": "SW_B", "C": "SW_C", "D": "SW_D",
    "5": "SW_PUSH",     # centre push
    "6": "GND",         # common for the four directions AND the push
    "7": "ENC_B", "8": "ENC_A",
    "9": "GND",         # encoder common
    "10": "GND",        # the frame's ground lug
}
PULLED_UP = ("SW_A", "SW_B", "SW_C", "SW_D", "SW_PUSH", "ENC_A", "ENC_B")

# -- SW2: the power button (user, 2026-10-04) --------------------------------
# A self-locking 2P2T push switch. It switches NOTHING on this board: both poles are
# paralleled, their commons go to the ribbon's GND, and each throw rides its own way to
# the brain board, which is where the supply comes in and the only place it can be cut.
# So the state arrives there as one line shorted to GND and the other open, and that
# board picks whichever polarity fails the way it wants.
# ⚠ NO PULL-UP HERE, on purpose. The seven above hang off +3V3, which is the Pi's rail and
# is DEAD when this switch has done its job; a pull-up to it would be a path from the
# brain board's standby supply back into an unpowered Pi.
# ⚠ 12 V 0.3 A IS THE SWITCH'S RATING, so what pulls these lines up at the far end has to
# be a logic-level standby node, never the 24 V rail.
# ⚠ WHICH THROW IS WHICH IS OFF THE DRAWING'S SCHEMATIC, NOT A METER: it shows each common
# joined to one end terminal, taken here as the button-OUT state and as pads 3 and 6.
# Check the first one with a meter. If it is the other way round the button's sense
# inverts, nothing worse -- and a part fitted half a turn round does the same thing.
PWR_PINS = {1: "PWR_SW_DN", 2: "GND", 3: "PWR_SW_UP",
            4: "PWR_SW_DN", 5: "GND", 6: "PWR_SW_UP"}


# THE RIBBON'S SHAPE IS THE CAD'S AND THE NETLIST'S BOTH. src/ui_panel.py draws sixteen
# conductors at 1.27; this is the connector they come off. If a way is ever added here,
# the drawing has to follow or the cable drawn is not the cable the header takes.
assert len(RIBBON_PINS) == UI.RIBBON_N, (
    "J2 has %d ways and the CAD draws a %d-way ribbon"
    % (len(RIBBON_PINS), UI.RIBBON_N))
assert abs(UI.RIBBON_PITCH * 2 - 1.27) < 1e-9, (
    "the ribbon's %.3f pitch is not half the header's 1.27" % UI.RIBBON_PITCH)


def _r(tag, value, desc):
    return Part(name="R", ref_prefix="R", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
                value=value, description=desc,
                footprint="Resistor_SMD:R_0402_1005Metric",
                pins=[Pin(num=1, func=P), Pin(num=2, func=P)])


def _c(tag, value, desc, pkg="Capacitor_SMD:C_0402_1005Metric"):
    return Part(name="C", ref_prefix="C", ref=tag, tag=tag, dest="NETLIST", tool="skidl",
                value=value, description=desc, footprint=pkg,
                pins=[Pin(num=1, func=P), Pin(num=2, func=P)])


@subcircuit
def ui_board():
    nets = {n: Net(n) for n in ("GND", "+3V3", "SCLK", "SDIN", "DC", "CS_N", "RES_N",
                                "ENC_A", "ENC_B", "SW_PUSH",
                                "SW_A", "SW_B", "SW_C", "SW_D",
                                "PWR_SW_UP", "PWR_SW_DN")}
    for n in ("GND", "+3V3"):
        nets[n].drive = Pin.drives.POWER
    # the module's three no-connects, each on a net of its own so nothing shorts them
    # together and no pin is left orphaned (netcheck.no_orphan_pins)
    for n in ("NC_BC_VDD", "NC_9", "NC_VCC"):
        nets[n] = Net(n)

    sw1 = Part(name="RKJXT1F42001", ref_prefix="SW", ref="SW1", tag="SW1",
               dest="NETLIST", tool="skidl", value="RKJXT1F42001",
               description="Alps 4-way stick + encoder + push (LCSC C160841)",
               footprint=ENC_FP,
               pins=[Pin(num=k, name=v, func=P) for k, v in ENC_PINS.items()])
    for pin, net in ENC_PINS.items():
        nets[net] += sw1[pin]

    j1 = Part(name="52271-2079", ref_prefix="J", ref="J1", tag="J1",
              dest="NETLIST", tool="skidl", value="52271-2079",
              description="Molex 20-way 1.0 mm FFC socket, bottom contact (LCSC C588186): "
                          "the NHD-2.7-12864WDW3-M's ribbon",
              footprint=DISP_FP,
              pins=[Pin(num=k, name=v, func=P) for k, v in DISP_PINS.items()])
    for pin, net in DISP_PINS.items():
        nets[net] += j1[pin]

    sw2 = Part(name="PB-22E85", ref_prefix="SW", ref="SW2", tag="SW2",
               dest="NETLIST", tool="skidl", value="PB-22E85-S-5.7C-C-W",
               description="Legion self-locking push switch, 2P2T (LCSC C22462024): "
                           "the power button",
               footprint=PWR_FP,
               pins=[Pin(num=k, name=v, func=P) for k, v in PWR_PINS.items()])
    for pin, net in PWR_PINS.items():
        nets[net] += sw2[pin]

    j2 = Part(name="PinHeader_2x08", ref_prefix="J", ref="J2", tag="J2",
              dest="NETLIST", tool="skidl", value="PZ1.27-2x8P",
              description="1.27 mm 2x8 right-angle header (LCSC C22438114): the 16-way "
                          "ribbon to the Pi cap's J5, way for way",
              footprint=RIBBON_FP,
              pins=[Pin(num=k, name=v, func=P) for k, v in RIBBON_PINS.items()])
    for pin, net in RIBBON_PINS.items():
        nets[net] += j2[pin]

    for i, sig in enumerate(PULLED_UP):
        r = _r("R%d" % (i + 1), PULLUP, "%s pull-up" % sig)
        nets[sig] += r[1]
        nets["+3V3"] += r[2]

    # THE MODULE'S WHOLE SUPPLY IS PIN 2: logic, and the boost converter that makes the
    # panel's 15 V. Newhaven's table (datasheet p.6, default jumpers): 345 mA typical,
    # 375 mA maximum at 3.3 V with every pixel lit. A white-on-black screen lights a
    # fraction of them, but the copper here is sized for the table.
    c1 = _c("C1", "100nF", "3V3 decoupling at the display socket's VDD way")
    c2 = _c("C2", "10uF/25V", "3V3 bulk at the display's VDD pin: its boost converter "
            "draws up to 375 mA", pkg="Capacitor_SMD:C_0805_2012Metric")
    for c in (c1, c2):
        nets["+3V3"] += c[1]
        nets["GND"] += c[2]


# ---------------------------------------------------------------------------
# THE BOARD, placed from src/ui_panel.py's datums
# ---------------------------------------------------------------------------
BOARD_W, BOARD_L = UI.BOARD_W, UI.BOARD_L
_HW, _HL = BOARD_W / 2.0, BOARD_L / 2.0

# J1, THE DISPLAY'S FFC SOCKET: on the module's centreline in X, so the ribbon runs
# straight from the module's socket to this one (it may only bend about its width), and
# rotated 180 so its mouth faces +Y, toward the module, its mouth 1.62 inside the +Y edge
# (see _J1_ROW_SHIFT) -- the cable's stiffener lies over that.
# Steel:Molex_52271-2079 from the PAD CENTROID (twenty contacts and the two fitting-nail
# lands): the fab body runs 1.136 to 6.536 ahead of it, the courtyard -1.414 to 7.036 and
# +-13.95 across, once turned 180. The actuator OPENED stands 1.75 further out (7.15 deep
# against 5.4) and 4.45 high: over the edge, in the 11.74 of air under the deck.
_J1_FAB = (1.136, 6.536)
_J1_CRTYD = (-1.414, 7.036, 13.95)
_J1_X = UI.board_local(UI.ui_x(), 0.0)[0]
# ⚠ ITS CONTACT ROW STAYS WHERE THE JUSHUO'S WAS, not its courtyard on the edge. The Molex
# is 1.122 shallower from its contact row to its courtyard front, and placed courtyard-on-
# the-edge its row came 1.122 nearer the edge: the router then left SW_C with no way into
# J2's inner row (1 unconnected at 10 passes and at 20). Back at the old row it routes clean
# on pass 1. The mouth sits 1.62 inside the edge (was 0.5) and the stiffener lies over the
# difference; the actuator, OPENED, reaches 0.13 past the edge.
_J1_ROW_SHIFT = 1.122
# ...AND ITS ROW IS WELL INSIDE THE BOARD SINCE THE INPUTS WENT EITHER SIDE OF THE DISPLAY
# (2026-10-30): the board's +Y edge is set by the M4's boss, and the 50 mm ribbon only
# reaches so far past the module's socket, so the mouth stands at the inputs' Y. The
# pull-ups and the decoupling pair are laid off this row, so the cluster is unchanged.
_J1_Y = UI.board_local(0.0, UI.input_y())[1] + 2.0 - _J1_FAB[1]


def _j1_box(margin=0.0):
    """J1's courtyard in board coordinates: (x0, x1, y0, y1)."""
    return (_J1_X - _J1_CRTYD[2] - margin, _J1_X + _J1_CRTYD[2] + margin,
            _J1_Y + _J1_CRTYD[0] - margin, _J1_Y + _J1_CRTYD[1] + margin)
# SW1's SHAFT sits under the knob, whose X is its own rule -- the same gap to the deck
# panel's +X seam that the Y layout gives it to everything else (user, 2026-09-28). It
# used to share the display's X centre, which left it equally spaced in Y and 45 mm from
# that seam in X.
# The placement names the pad centroid and the switch's terminals are not symmetric
# about its shaft, so the offset between the two is added here -- see
# ui_panel.enc_anchor_offset(), which reads it out of the footprint file.
_SW_BODY_X, _SW_BODY_Y = UI.board_local(UI.knob_x(), UI.input_y())
_ENC_OFF = UI.enc_anchor_offset()
_SW_X, _SW_Y = _SW_BODY_X + _ENC_OFF[0], _SW_BODY_Y + _ENC_OFF[1]

# J2: its shroud's mouth flush with the board's -X edge, facing -X.
# Rotated 180, so the body lies -X of the pad centroid.
# ⚠ THE PINS OVERHANG THE EDGE ON PURPOSE. The mating IDC socket is about 5.5 mm across
# its two rows and the rows stand ~1.4 and ~2.7 off the board, so a socket pushed on over
# laminate would have to go 0.7 mm INTO it. The header's plastic stops at the edge and its
# 4 mm of pin, and the socket on them, hang past it.
_J2_FAB_AHEAD = 2.135      # KiCad PinHeader_2x08_P1.27mm_Horizontal, from the PAD CENTROID:
_J2_FAB_BACK = 1.775       #   2.135 to the plastic's front face (the pins run 4.0 further),
_J2_FAB_HALF = 5.08        #   1.775 behind the rows; 5.08 either way along the rows
_J2_X = -_HW + _J2_FAB_AHEAD
# just -Y of the inputs' line, so the socket on it stands clear of the clamp's keeper
_J2_Y = UI.board_local(0.0, UI.input_y())[1] - 2.0
assert _J2_Y + UI.IDC_B / 2.0 <= UI.KEEPER_Y - UI.KEEPER_W / 2.0 - 1.6, (
    "the ribbon's socket reaches y %+.2f, into the clamp's keeper" % (_J2_Y + UI.IDC_B / 2.0))
assert _J2_Y - _J2_FAB_HALF >= -_HL + 1.0, (
    "J2's shroud reaches y %+.2f against a -Y edge at %+.2f" % (_J2_Y - _J2_FAB_HALF, -_HL))

# SW2, the power button: ui_panel.power_x() is the rule. The footprint is symmetric about
# its centre, so the placement IS the body's.
_PWR_X, _PWR_Y = UI.board_local(UI.power_x(), UI.input_y())
_PWR_HALF = UI.PWR_HALF
# the clamp plate under this board takes a relief round each through-hole part, and the
# web left between this one's and J2's has to be two beads
assert (_PWR_X - _PWR_HALF) - (_J2_X + _J2_FAB_BACK) - 2 * UI.CLAMP_RELIEF \
    >= UI.D.MIN_WALL_2P - 1e-9, (
    "the power switch's body starts at x %+.2f and the ribbon header's ends at %+.2f: "
    "the clamp plate's web between their reliefs is under two beads"
    % (_PWR_X - _PWR_HALF, _J2_X + _J2_FAB_BACK))

# ONE M4, and it only holds Z: the two spigots that come down off the deck through the
# board into the clamp plate are what hold the station in X, Y and rotation. Central,
# because that is what a Z-only fastener wants.
_SCREW_X, _SCREW_Y = UI.SCREW_XY
_BOSS_D = UI.M4.insert_pilot_d + 2 * UI.D.MIN_WALL_2P   # the deck-side boss (ui_panel)
# ...and the wings' numbers in ui_panel are typed, because they are read at import:
assert abs(_SW_BODY_X - UI.SCREW_XY[0]) < 0.01 and abs(_PWR_X - UI.SPIGOTS[1][0]) < 0.05, (
    "ui_panel's wing posts are not on the inputs: SW1 x %.2f, SW2 x %.2f" % (_SW_BODY_X, _PWR_X))
_ENC_CRTYD = UI.ENC_SQ / 2.0 + 0.25

# THE PULL-UPS ARE A ROW OF SEVEN BESIDE J1, standing on end, under the display module
# +X of J1's courtyard. A row, not a
# column -- a column of seven at 3 mm pitch was a picket fence across the middle of the
# board that every switch net had to cross to reach J2, and the router left SW_PUSH 0.42
# short on the far side of it. Here the +3V3 ends of all seven are along the top and the
# switch ends along the bottom, facing the encoder they come from.
# Until the ribbon (2026-10-19) they ran along y 10 from x -20, which is where J1's lands
# are now.
_R_Y = _J1_Y + 4.16
_R_X0, _R_DX = _J1_X + 15.6, 1.6
_R_HALF = (0.48, 0.98)              # an 0402 stood on end: its courtyard, half x and y
_ROW = (_R_X0 - _R_HALF[0], _R_X0 + 6 * _R_DX + _R_HALF[0], _R_Y - _R_HALF[1], _R_Y + _R_HALF[1])
assert _ROW[0] >= _j1_box()[1] + 0.3, "the pull-up row laps J1's courtyard"
assert _ROW[3] <= _HL - 1.0, "the pull-up row is within 1.0 of the +Y edge"
# THE TWO DECOUPLING PARTS ARE UNDER J1's VDD WAY, which is the one place on this board
# where position IS the value: way 2, at x +8.5 with J1 turned round. C1's two lands sit
# straight under ways 2 (+3V3) and 1 (GND); C2 under C1. Before the ribbon they stood at
# the old header's pin 2, 2.7 and 5.4 mm from it.
_C1_XY = (_J1_X + 9.0, _J1_Y - 2.54)
_C2_XY = (_J1_X + 9.0, _J1_Y - 4.64)
assert _C1_XY[1] + 0.48 <= _j1_box()[2] - 0.3, "C1 laps J1's courtyard"

# EVERY HOLE IN THE BOARD HAS TO LAND ON BARE BOARD -- the M4 with its deck-side boss
# round it, and the two spigots with their own O4 posts. The spigots are the ones worth
# checking: they are placed for the widest rotation base the board allows, which pushes
# them toward the parts.
_HOLES = ([(UI.SCREW_XY[0], UI.SCREW_XY[1], _BOSS_D, "screw boss")]
          + [(x, y, UI.SPIGOT_D + 2.0, "spigot") for x, y in UI.SPIGOTS])


def _laps(hx, hy, rad, box):
    x0, x1, y0, y1 = box
    return hx + rad > x0 and hx - rad < x1 and hy + rad > y0 and hy - rad < y1


# ...and _rad, not _r: _r is the resistor helper above, and shadowing it here turned
# every pull-up into a TypeError halfway through the netlist.
for _hx, _hy, _d, _what in _HOLES:
    _rad = _d / 2.0
    for _box, _part in ((_ROW, "the pull-up row"), (_j1_box(), "the display socket"),
                        ((_C2_XY[0] - 1.68, _C1_XY[0] + 1.68, _C2_XY[1] - 0.95,
                          _C1_XY[1] + 0.48), "the decoupling pair")):
        assert not _laps(_hx, _hy, _rad, _box), (
            "the %s at (%+.1f, %+.1f) laps %s" % (_what, _hx, _hy, _part))
    assert (abs(_hx - _SW_BODY_X) > _ENC_CRTYD + _rad
            or abs(_hy - _SW_BODY_Y) > _ENC_CRTYD + _rad),         "the %s at (%+.1f, %+.1f) laps the encoder" % (_what, _hx, _hy)
    assert _hx - _rad > _J2_X + _J2_FAB_BACK or abs(_hy - _J2_Y) > _J2_FAB_HALF + _rad,         "the %s at (%+.1f, %+.1f) laps the ribbon header" % (_what, _hx, _hy)
    assert (abs(_hx - _PWR_X) > _PWR_HALF + 0.25 + _rad
            or abs(_hy - _PWR_Y) > _PWR_HALF + 0.25 + _rad),         "the %s at (%+.1f, %+.1f) laps the power switch" % (_what, _hx, _hy)

PLACEMENTS = {
    "J1": (round(_J1_X, 3), round(_J1_Y, 3), 180.0),
    "J2": (round(_J2_X, 3), round(_J2_Y, 3), 180.0),
    "SW1": (round(_SW_X, 3), round(_SW_Y, 3), 0.0),
    "SW2": (round(_PWR_X, 3), round(_PWR_Y, 3), 0.0),
    "C1": (round(_C1_XY[0], 3), _C1_XY[1], 0.0),
    "C2": (round(_C2_XY[0], 3), _C2_XY[1], 0.0),
}
for _i in range(7):
    PLACEMENTS["R%d" % (_i + 1)] = (round(_R_X0 + _i * _R_DX, 3), _R_Y, 90.0)

BOARD_NOTES = {
    # HOW THE BOARD IS HELD (quality A35, owner 2026-12-03): plastic first, then a neighbouring part
    # with its own screws, then one screw through the board.
    "mounting": {
        "into": "the underside of the deck panel at the UI station (src/ui_panel.py)",
        "locate": {
            "x": {"by": "two 4.0 deck spigots through the board's 4.6 holes", "play": 0.3},
            "y": {"by": "the same two spigots (they also fix its rotation)", "play": 0.3},
            "z": {"by": "three deck posts and the screw boss on the top face; the clamp plate "
                        "(ui_clamp) under it"},
        },
        "retain": [
            {"by": "part", "what": "the clamp plate under the board, its -X tongue in a printed keeper"},
            {"by": "screw", "what": "the clamp plate's one M4 x 10, through the board into a "
                                    "heat-set insert in the deck boss",
             "xy": list(UI.SCREW_XY),
             "why": "the board hangs under the deck: the knob and the screen press it down from "
                    "above, so the plate that carries it needs one fastener, and it passes "
                    "through the board to reach the boss"},
        ],
    },
    "outline_mm": (BOARD_W, BOARD_L),
    # keepout_d: what lands on the board round each hole, from the CAD (src/ui_panel.py) -- the
    # M4's deck-side boss, and each spigot's O(SPIGOT_D + 2) post. pcbflow's place_flow turns it
    # into the hole rule itself, so an intent author never types a clearance (holdout 3,
    # 2026-11-12: a guessed 1.0 stopped the flow on the CAD-fixed encoder). _HOLES below
    # checks the hand board against the same numbers.
    "cutouts": ([{"xy": list(UI.SCREW_XY), "d": UI.SCREW_CLR_D, "keepout_d": round(_BOSS_D, 3),
                  "what": "M4 screw, deck-side boss"}]
                + [{"xy": list(xy), "d": UI.SPIGOT_D + 2 * UI.SPIGOT_CLR,
                    "keepout_d": round(UI.SPIGOT_D + 2.0, 3), "what": "deck spigot post"}
                   for xy in UI.SPIGOTS]),
    "layers": 2,
    "thickness_mm": UI.BOARD_T,
    "placements": PLACEMENTS,
    # 0.375 A out on +3V3 and back on GND, and the module wants 3.0 V at its pin: 0.25 mm
    # the length of this board was 0.13 V there and back on its own
    "net_widths": {"+3V3": 0.40, "GND": 0.40},   # 0.50 left PWR_SW_DN no way past SW2
    "edge_escape": ("J2",),       # the ribbon header's edge-side row: layout._edge_row_escape
    # TWO ROUNDS (2026-11-07): the seven switch lines run J2 -> pull-up row in one bundle past
    # J1, and the router's first pass leaves the last of them (SW_D, once ENC_A) open on about
    # half the routes. The retry, then close_last, finish it: 21 of 21 full reroutes clean with
    # A23 and A24 on (the unmoved board, which needs the retry, plus 10 nudges at seed 31 and
    # 10 at seed 53), each closure 1.04-1.23x its gap. One round leaves the unmoved board 1 open.
    "finish_rounds": 2,
    # no via among the power switch's six lands: the first route put one 0.26 from a
    # terminal's hole, against the fab's 0.45 hole-to-hole
    "via_keepouts": [[round(_PWR_X - 4.0, 3), round(_PWR_Y - 4.2, 3),
                      round(_PWR_X + 4.0, 3), round(_PWR_Y + 4.2, 3)]],
    "quality": {
        # A16: everything on this board is the Pi's 3.3 V rail or a line pulled up to it.
        "net_volts": {
            "GND": 0,
            "+3V3": {"v": 3.40, "why": "the Pi's 3.3 V rail; no tolerance is published "
                                       "for it, so +3 % is allowed for"},
            "*": {"v": 3.40, "why": "a logic line driven from, or pulled up to, +3V3"},
        },
        "pin_volts": {
            "52271-2079": {
                "max": 3.5, "src": "Newhaven NHD-2.7-12864WDW3-M specification, electrical "
                                   "characteristics: VDD 3.0 to 3.5 V",
                "why": "the socket is 50 V (Molex PS-52271-053); what limits these ways "
                       "is the display module at the far end of the ribbon"},
            "PZ1.27-2x8P": {"max": 500.0, "src": "hanxia HX PZ1.27-2x8P WZ, JLCPCB "
                                                 "listing C22438114: 500 V"},
            "RKJXT1F42001": {"max": 5.0, "src": "Alps RKJXT1F series sheet: maximum "
                                                "rating 10 mA 5 V DC, resistive load"},
            "PB-22E85-S-5.7C-C-W": {"max": 12.0, "src": "Legion PB-22E85, JLCPCB listing "
                                                        "C22462024: 12 V 300 mA"},
            "10k": {"max": 50.0, "src": "UNI-ROYAL 0402WGF series: maximum working "
                                        "voltage 50 V"},
            "100nF": {"max": 50.0, "src": "Samsung CL05B104KB54PNC (elec/fab.py): 50 V X7R"},
        },
        # the display module's logic and its own boost converter, every pixel lit:
        # Newhaven's maximum (the note at C1). Pin 18 is /SHDN, a logic input.
        "power_paths": [{"net": "+3V3", "from": "J2.10", "to": ["J1.2"], "amps": 0.375}],
        # a switch's two throws, each shorted to GND or open: signal, not supply
        "not_power": ["PWR_SW_UP", "PWR_SW_DN"],
        "pinouts": {
            "J1": "Newhaven NHD-2.7-12864WDW3-M datasheet, Serial Interface pin table; "
                  "way n is ribbon conductor n is module pin n (a same-side cable that "
                  "never turns over; see the assertion at DISP_PINS)",
            "J2": (
                "hanxia HX PZ1.27-2x8P WZ drawing rev A (2022/04/24), page 1/1 (LCSC C22438114): "
                "no pin numbers; numbering is KiCad PinHeader_2x08_P1.27mm_Horizontal and way n ="
                " header pin n = IDC conductor n, in harness.UI_RIBBON order, the same as pi_cap "
                "J5 (read 2026-11-18)"
            ),
            "SW1": (
                "Alps RKJXT1F catalogue p.455, outline 'PCB mounting hole dimensions' (from the "
                "insertion side) and p.456 circuit diagram: all 11 holes match "
                "Steel:Alps_RKJXT1F42001 one for one. A-D = SW_A-D, 5 Push, 6 com, 7 Encoder B, 8"
                " Encoder A, 9 Encoder com, 10 ground lug; 6 / 9 / 10 on GND (read 2026-11-18)"
            ),
            "SW2": (
                "Legion PB-22E85-S-5.7C-C-W drawing rev A (revision 2, 2015.1.20), sheet 1, P.C.B"
                " LAYOUT (2 rows of 3 at 2.5, rows 5.4 apart) and SCHEMATIC: the hatched middle "
                "terminal of each row is its common; no pin numbers. Board: 2 / 5 GND, 1 / 4 "
                "PWR_SW_DN, 3 / 6 PWR_SW_UP; which throw closes with the button out is not tied "
                "to the layout, NOT metered (read 2026-11-18)"
            ),
        },
        # WHAT THE DESIGN MEANS, for cadkit quality A13 to hold the routed board to
        "unconnected": {
            "J1.3": "Newhaven pin 3, NC (BC_VDD): no connect by default (p.4)",
            "J1.9": "Newhaven pin 9, NC in the serial interface (p.4)",
            "J1.15": "Newhaven pin 15, NC (VCC): no connect by default (p.4)",
            "J1.MP": "the socket's two mounting lands: solder only",
        },
        "net_groups": [
            {"name": "display: D/C, SCLK, SDIN, /RES, /CS, one net each",
             "pins": ["J1.4", "J1.7", "J1.8", "J1.16", "J1.17"], "nets": 5, "each": 1},
            {"name": "display supply: VDD and /SHDN on the one rail",
             "pins": ["J1.2", "J1.18"], "nets": 1, "each": 2},
            {"name": "display ground and straps: VSS x 8, BS1, BS0",
             "pins": ["J1.1", "J1.5", "J1.6", "J1.1[0-4]", "J1.19", "J1.20"],
             "nets": 1, "each": 10, "pins_count": 10},
            {"name": "stick, push and encoder contacts: seven lines",
             "pins": ["SW1.[ABCD]", "SW1.5", "SW1.7", "SW1.8"], "nets": 7, "each": 1},
            {"name": "stick common, encoder common, frame lug",
             "pins": ["SW1.6", "SW1.9", "SW1.10"], "nets": 1, "each": 3},
            {"name": "power button: two poles in parallel, three nets",
             "pins": ["SW2.[1-6]"], "nets": 3, "each": 2, "pins_count": 6},
            {"name": "ribbon: sixteen ways, sixteen nets",
             "pins": ["J2.[1-9]", "J2.1[0-6]"], "nets": 16, "each": 1, "pins_count": 16},
        ],
        # A17. Every part is on the face that lies against the deck, so the BACK is the
        # face a hand sees with the board installed and the ribbon being plugged.
        "connector_labels": {
            "J2": {"back_only": "16 ways at 1.27 mm: no word fits a way. The block is on "
                                "the back, which is the face left in view once the board "
                                "is screwed to the deck (single_sided: every part faces "
                                "the deck); on the front SW2 and its POWER label take the "
                                "14 mm round the header. Way 1 is marked on the front"},
        },
        "waive": {"A22:J1": "the display's FFC, not a crimped lead: way 17 (/CS) beside way 18 "
                            "(+3V3) is the NHD-2.7-12864WDW3-M's own pinout, fixed at the "
                            "module (Newhaven's table, DISP_PINS). The rule picks J1 up by "
                            "its maker's name (Molex since 2026-10-23); a laminated flat "
                            "cable has no loose strand or misplaced crimp to bridge them",
                  "A17:J1 ways": "20 ways at 1.0 mm: a block is 21 lines, 34 mm at the "
                                 "legible 1.0 mm, the whole height of this 32 deep board. "
                                 "Nothing is crimped to it: the mate is a stock FFC, "
                                 "which goes in one way only (contacts down, into a "
                                 "bottom-contact socket). Ways 1 and 20 are numbered; the "
                                 "order is Newhaven's table, kept in DISP_PINS above and "
                                 "in quality.pinouts",
                  "A2:J2": "J2 is where +3V3 arrives off the ribbon, not a load; the "
                           "bulk and the 100n are at the display socket, which is"},
        # Signed 2026-10-05 against the routed board and the makers' sheets. M12 stays
        # open on purpose: what is left of it can only be done on the day of the order.
        "manual": {
            "M1": "two joints. J2 to the Pi cap's J5: the same footprint both ends "
                  "(PinHeader_2x08 P1.27 Horizontal, C22438114) and the same net on every "
                  "pad 1 to 16, read off this routed board (SW_A SW_B SW_C SW_D SW_PUSH "
                  "ENC_A ENC_B GND SCLK +3V3 SDIN DC CS_N RES_N PWR_SW_UP PWR_SW_DN) and "
                  "off the cap's (its own M1); the order is one constant, "
                  "harness.UI_RIBBON, asserted in both generators. A straight-through "
                  "16-way 1.27 mm IDC lead. The header has no shroud: pin 1 is marked in "
                  "silk and INSTALL_NOTES has the stripe-to-pin-1 step. J1 to the display "
                  "module: a 20-way 1.0 mm same-side FFC (JUSHUO JS10A-20P-050-4-8), way n "
                  "to module pin n (1 GND, 2 VDD, 4 D/C, 7 SCLK, 8 SDIN, 16 /RES, 17 /CS, "
                  "18 /SHDN, 19 BS1, 20 BS0), Newhaven's table; both sockets bottom "
                  "contact and both centred on the module's centreline, so the cable "
                  "cannot go in reversed or one way along",
            "M3": "decision: no plane (the note at silk_labels says why). +3V3 and GND "
                  "are routed at the same 0.40 mm from J2 to J1 ways 2 and 1, each with "
                  "10.4 mm of 0.15 in J2's edge fan and one 0.6 / 0.3 via; the return "
                  "is as wide as the supply everywhere and necks nowhere the supply does "
                  "not. About 0.1 V there and back at 375 mA",
            "M4": "no regulator. C2 10 uF / 25 V 0805 (Samsung CL21A106KAYNNNE, C15850: "
                  "barely derated at 3.3 V) and C1 100 nF, straight under J1's VDD way "
                  "(C1's lands under ways 2 and 1), for a module that carries its own "
                  "boost converter and its own capacitors",
            "M5": "+3V3: capacitors 25 V and 16 V or more, 0402 resistors 50 V, the module "
                  "3.0 to 3.5 V. J2's contacts are 1 A against 0.375 A. J1, Molex "
                  "52271-2079: 0.5 A per contact, 50 V, -40 to +85 C including the "
                  "terminals' own rise, 20 milliohm max (Molex PS-52271-053 rev D, read "
                  "2026-10-23), against 375 mA through the module's one VDD way: 75 % of "
                  "a published rating, about 2.8 mW in the contact. No separate rise "
                  "curve is published. The module's own socket is the same series, so "
                  "the whole chain stands on one maker's rating. (It was JUSHUO's "
                  "AFA07-S20FCA-00, whose 0.5 A LCSC called a theoretical figure for the "
                  "pitch, 2026-10-23.) Tin contacts, as the cable's are. "
                  "Encoder and stick contacts: 10 mA at 5 V DC maximum (Alps), carrying "
                  "0.33 mA from a 10k pull-up to 3.3 V. Power switch: 12 V 0.3 A (Legion), "
                  "seeing the brain board's 10 V zener (9.4 to 10.6 V) open and 2.55 mA "
                  "closed -- output_panel.py, at D8",
            "M9": "no MCU, nothing to program. Every net is on a through-hole pin of J2, "
                  "SW1 or SW2, all open to a probe from the back of the board: J2 carries "
                  "all five display signals, +3V3 and GND, and the switch nets are on SW1. "
                  "J1 is surface mount and its ways are 1.0 apart",
            "M10": "decision: no clamp here. A hand reaches two things, both printed "
                   "plastic: the knob on the encoder's shaft and the power button's cap. "
                   "The encoder's metal frame is on GND through its lug (pin 10), so a "
                   "strike that gets past the knob lands on ground, not on a contact. "
                   "The ribbon is inside the instrument, to our own board; the 3.3 V it "
                   "brings is limited at the Pi cap. Nothing here can back-feed a rail",
            "M11": "elec/cad_geom_check.py ui_board, 2026-10-19: 13 of 13 routed parts "
                   "present in the CAD, the three cut-outs match (49.1 mm2), the switch "
                   "is on the deck's spacing rule and the cradle's posts stand on bare "
                   "board. The M4 hole and the two spigot holes are unplated with no "
                   "copper at them, and the generator asserts no part stands under the "
                   "deck boss or a spigot. The ribbon leaves over the -X edge with the "
                   "socket hanging past the laminate. All three through-hole parts and "
                   "J1 have LCSC codes; none is left for hand fitting",
            "M16": "decision: no added damping, and none is needed. The only supply is "
                   "3.3 V over the ribbon: about 0.4 uH and 0.34 ohm of AWG 30 pair "
                   "into 10 uF is a characteristic impedance of 0.2 ohm against 0.34 "
                   "ohm in series plus the cap's switch -- overdamped, no overshoot. The "
                   "source is a current-limited switch on the Pi cap",
            "M28": "Alps RKJXT1F42001 (C160841), Legion PB-22E85-S-5.7C-C-W (C22462024), "
                   "hanxia HX PZ1.27-2x8P WZ (C22438114): each listing read 2026-10-05. "
                   "Molex 52271-2079 (C588186): sales drawing SD-52271-036 rev F and spec "
                   "PS-52271-053 read 2026-10-23; KiCad has no footprint for it, so the "
                   "one placed is Steel.pretty's, drawn off that drawing's pattern. Each pinout above is "
                   "taken from that maker's own drawing. No transistor, regulator or IC on "
                   "the board",
            "M29": "two layers, 1.6 mm, 1 oz, inside JLCPCB's standard table (cadkit "
                   "quality FAB, capabilities page read 2026-10-04; A12 measured 15 "
                   "things against it). No pour on either layer, so every 0402 and the "
                   "0805 have a track on each pad and nothing to tombstone them",
            "M30": "JLCPCB's assembly capabilities page, read 2026-10-05: Economic PCBA "
                   "takes single-sided SMT and through-hole on 2 layers at 1.6 mm, a "
                   "single board from 10 x 10 mm, 0402 and larger. This board is 121 x "
                   "32, all parts on one face, nine 0402 / 0805 passives, one SMT FFC "
                   "socket and three through-hole parts. Standard PCBA starts at 70 x 70 "
                   "and would need "
                   "rails. Seven BOM lines: three basic passives and four extended "
                   "parts. 'Confirm Production File' and 'Confirm Parts Placement' are "
                   "in the package's ORDER.txt",
            "M31": "'UI BOARD r1', 'POWER' at SW2 and 'NAV' at SW1 on the front, every "
                   "designator at 1.0 mm. "
                   "J1's and J2's pin-1 marks are the footprints', outside the bodies. "
                   "Decision: no pin names at J2 or J1 -- sixteen ways at 1.27 mm and "
                   "twenty at 1.0 leave no room at a legible size, neither is wired by "
                   "hand, and the order is in harness.UI_RIBBON and Newhaven's table",
            "M32": "pitches read off the KiCad footprints: J2 1.27 x 1.27, J1 1.0. J2 is "
                   "the 0.635 mm-ribbon IDC family the Pi cap's J5 is (1 A a contact, "
                   "0.375 A on the one supply way and the one ground way); J1 is the "
                   "FFC socket matching the module's own (M5 has its current). The "
                   "ribbon carries "
                   "a ground with its single-ended signals (way 8, beside SCLK)",
            "M33": "one rail. +3V3: the display module, 345 mA typical and 375 mA maximum "
                   "with every pixel lit (Newhaven p.6, default jumpers), plus seven 10k "
                   "pull-ups at 0.33 mA each when closed. 0.375 A is declared, and every "
                   "contact and track here carries it (A1). The rail is the Pi's own "
                   "3.3 V through the Pi cap's limiter: that budget is the cap's M33",
            "M34": "the module wants 0.8 x VDD high and 0.2 x VDD low (Newhaven p.6): "
                   "2.64 V at 3.3. The Pi drives its 3.3 V rail into inputs that draw "
                   "microamps, and the module's own VDD is the same rail less the ribbon, "
                   "so the threshold falls with it. /RES and /CS are active low, D/C is "
                   "high for data: wired to nets of those names, driven by the Pi. /SHDN "
                   "is active low and tied high; BS1 = BS0 = 0 is 4-wire SPI (p.5). The "
                   "seven contacts close to ground against a pull-up: low is active",
            "M36": "no supply leaves this board: it is the far end of the ribbon",
            "M37": "elec/fab.py ui_board, 2026-10-05: zones refilled and DRC re-run by "
                   "finish.py, gerbers and drill written together by fab_package. Opened "
                   "outside KiCad: every layer rendered with pygerber 2.4.3 and looked "
                   "at, the Excellon file parsed separately and laid over both copper "
                   "layers -- 72 of 72 plated holes have copper all round them on each, "
                   "the one unplated hole is the encoder's peg, and paste is on the nine "
                   "surface-mount parts only. Stack-up and finish are in ORDER.txt",
            "M38": "the one ceramic over 0603 is C2, an 0805, mid-board on a 121 x "
                   "32 board held by a screw and two spigots; routed "
                   "outline, no V-score, no tab. The M4 and both spigot holes are "
                   "unplated and isolated on purpose (they meet printed plastic). The "
                   "knob, the button and the display all face the player; the ribbon "
                   "plugs from the open -X edge",
            "M40": "10k, 100 nF and 10 uF are stock values. The encoder, the power "
                   "switch, the ribbon header and the FFC socket carry their part numbers "
                   "as their values; the generator says at each why it is that part (the "
                   "header's height, the socket's bottom contact and the switch's 12 V "
                   "limit are the ones that must not change)",
            "M41": "decision, stated in the module docstring: the seven encoder and "
                   "stick contacts are debounced in the Pi's software, with no capacitor "
                   "across them (the contact is rated 10 mA and a capacitor's charge "
                   "would be spent through it at every make). None of them wakes or "
                   "resets anything. The power switch latches mechanically and is "
                   "filtered where it is read: R35 / C50, 1 ms, on the brain board",
            "M42": "stock at JLCPCB on 2026-10-05: encoder 7,310, power switch 2,537, "
                   "ribbon header 2,050, all three passives basic parts in the millions; "
                   "on 2026-10-23 the FFC socket 5,590 (C588186, extended). The display module and "
                   "its ribbon are bought, not placed. Single-maker parts: the Alps "
                   "encoder has no drop-in alternate (the footprint is its own); the "
                   "switch, the header and the 1.0 mm FPC socket are generic outlines "
                   "other makers fill. Three passive values, none odd",
        },
    },
    "ref_pos": {
        # past the row's +X end: under the row it printed on top of R3's own
        # left of the socket's courtyard, clear of the -X spigot below it
        "J1": (round(_J1_X - _J1_CRTYD[2] - 2.5, 3), round(_J1_Y + 4.0, 3)),
        "J2": (round(_J2_X + 3.0, 3), round(_J2_Y - 7.4, 3)),
        "SW1": (round(_SW_X - 12.0, 3), round(_SW_Y, 3)),
        "SW2": (round(_PWR_X, 3), round(_PWR_Y - 5.8, 3)),
        "C1": (round(_C1_XY[0] + 3.0, 3), _C1_XY[1]), "C2": (round(_C2_XY[0] + 3.6, 3), _C2_XY[1]),
        # seven designators over a 1.6 mm row do not fit side by side, so they alternate
        # above and below it
        **{"R%d" % (i + 1): (round(_R_X0 + i * _R_DX, 3),
                             round(_R_Y + (2.3 if i % 2 == 0 else -2.2), 3)) for i in range(7)},
    },
    # NO GROUND POUR, and it was tried. A B.Cu pour is the obvious thing to want here --
    # the clock runs the length of the board from J2 to J1 and a plane under it is a
    # clean return. On two layers it cannot be had: leave B.Cu open to the router and it
    # lays signals across the pour, which came back as TWO GND islands and an unconnected
    # board; close B.Cu to the router and the only remaining layer has to carry five SPI
    # signals from the -X edge to a 20-way row that +3V3 already crosses. (That was the
    # 2.54 header; the FFC socket's lands are surface mount, which has not been retried.)
    # So GND is a routed net like every other one, which on a 72 mm
    # board with a metre of ribbon either side is what it was always going to be worth.
    # a part's word, and (for J2's block) a net's: the block is as wide as its longest
    # name, and at the nets' own names it only went down at 0.8 mm, under the legible size
    "silk_labels": dict({"SW2": "POWER", "SW1": "NAV"}, **RIBBON_WORDS),
    # A designator beside every part that has a site: this is the board a hand probes
    # (two switches and a ribbon header through-hole, and the display's FFC socket).
    "silk_refs": True,
    # THE TWO HEADERS ARE OVER THE LABELLER'S EIGHT-WAY LIMIT, so neither gets a word per
    # way: the ribbon's sixteen are at 1.27 and the display's twenty at 1.0.
    # J2 gets its pinout as a block instead and J1 its first and last way numbered. Its
    # words are RIBBON_WORDS.
    "silk_pinout": ["J2"],
    "silk_ends": ["J1"],
    "silk_short": RIBBON_WORDS,
    "mounting_hole_xy": UI.SCREW_XY,
    "single_sided": True,      # every part on the deck-facing face
    "qty_per_instrument": 1,
    "zone_clearance": 0.5,      # inherited KiCad default, unreviewed
}


# -- the checks that would catch the station moving under this file ----------
def _check_against_cad():
    """Does everything still fit the board, and the board the deck?

    These are the numbers that would go wrong silently. The placements are derived from
    src/ui_panel.py, so moving the display moves them -- but nothing in that chain knows
    how big a connector is, and the first symptom of a part running off the edge is a
    DRC error on a board that has already been routed."""
    # 1. every part inside the outline with a 1.0 component-to-edge margin
    # (margin_x, margin_y): 1.0 of bare board everywhere EXCEPT J2's mouth, which is
    # flush with the -X edge on purpose -- a right-angle shroud that stops short of the
    # edge is a shroud the ribbon's strain relief fouls on the board.
    # (centre x, centre y, half-extent x, half-extent y, margin x, margin y). The
    # centre is the BODY's, which for SW1 is not its placement -- see _ENC_OFF.
    extents = {
        "J1": ((_j1_box()[0] + _j1_box()[1]) / 2.0, (_j1_box()[2] + _j1_box()[3]) / 2.0,
               _J1_CRTYD[2], (_J1_CRTYD[1] - _J1_CRTYD[0]) / 2.0, 1.0, 1.0),
        "SW1": (_SW_BODY_X, _SW_BODY_Y, UI.ENC_SQ / 2.0, UI.ENC_SQ / 2.0, 1.0, 1.0),
        "SW2": (_PWR_X, _PWR_Y, _PWR_HALF, _PWR_HALF, 1.0, 1.0),
        "J2": (_J2_X - (_J2_FAB_AHEAD - _J2_FAB_BACK) / 2.0, _J2_Y,
               (_J2_FAB_AHEAD + _J2_FAB_BACK) / 2.0, _J2_FAB_HALF, 0.0, 1.0),
    }
    for ref, (x, y, ex, ey, mx, my) in extents.items():
        assert abs(x) + ex <= _HW - mx + 1e-9, (
            "%s reaches x %+.2f on a %.1f board" % (ref, abs(x) + ex, BOARD_W))
        assert abs(y) + ey <= _HL - my + 1e-9, (
            "%s reaches y %+.2f on a %.1f board" % (ref, abs(y) + ey, BOARD_L))
    # 2. the board stops EDGE_WALL short of the swappable band region's seam
    from src import deck_layout as TP
    bx, by = UI.board_centre()
    assert bx + _HW + UI.EDGE_WALL <= TP.REGION_X1 + 1e-9, (
        "the UI board's +X edge is inside the band region's seam")
    # 3. the board clears the -Y rail's inner face
    assert by - _HL >= TP.YL + UI.BOARD_WALL_CLR - 1e-9, (
        "the UI board reaches y %.2f and the -Y rail's inner face is %.2f"
        % (by - _HL, TP.YL))
    # 4. the ribbon header fits under the deck
    gap = UI.z_stack()[1] - UI.z_stack()[4]          # deck underside - board top
    assert gap >= RIBBON_H + 1.0, (
        "the right-angle ribbon header stands %.1f and there is %.2f under the deck"
        % (RIBBON_H, gap))


# The right-angle box header's height above the board. ESTIMATED, not read: the KiCad
# footprint carries no Z and ZHOURI publish no drawing through LCSC. 10.0 is a standard
# 2.54 shrouded right-angle body with room to spare, and the clearance assertion below
# is written against it. CONFIRM IT AGAINST THE PART BEFORE THE DECK IS PRINTED -- the
# deck's underside is 11.74 above the board and that is all the room there is.
RIBBON_H = 10.0

_check_against_cad()


if __name__ == "__main__":
    ui_board(tag="ui")
    ERC()
    generate_netlist(file_=os.path.join(OUT_DIR, "ui_board.net"))
    netcheck.grounds_meet(os.path.join(OUT_DIR, "ui_board.net"))
    netcheck.no_orphan_pins(os.path.join(OUT_DIR, "ui_board.net"))
    import part_alternates
    part_alternates.stamp(BOARD_NOTES)    # cadkit M42: alternates + waivers, one table
    with open(os.path.join(OUT_DIR, "ui_board.board.json"), "w") as f:
        json.dump(BOARD_NOTES, f, indent=2)
    print("board %.1f x %.1f at world (%.2f, %.2f), display socket mouth y %.2f"
          % (BOARD_W, BOARD_L, UI.board_centre()[0], UI.board_centre()[1],
             UI.board_centre()[1] + _J1_Y + _J1_FAB[1]))
