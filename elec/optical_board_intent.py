"""Optical board R2: the placement intent (cadkit pcbflow PLACEMENT.md).

    py -3.12 elec/optical_board_intent.py <dir>     # reads <dir>/optical_board.{parts,board}.json,
                                                    # writes <dir>/intent.json

Frame: board centre origin, +X = instrument +X, +Y = instrument +Y. The sensor row runs along Y
near the +X side (notes sensor_x); string 1 is at +Y. Under the strings nothing on top is taller
than 1.10; the +Y end past the strings takes 2.0. Since 2026-12-02 everything -X of the photodiodes
is on the UNDERSIDE (amplifiers, converters, expander and their parts: see UNDER), as are the trench's
parts under the +X strip; the board rests on its +X ledge, its two ends, and posts the panel sends
up between the converter cells.
"""
import json
import re
import os
import sys

HERE = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "cadkit", "pcbflow"))
import place_intent as pi  # noqa: E402

stem = os.path.join(HERE, "optical_board")
parts = json.load(open(stem + ".parts.json"))["parts"]
notes = json.load(open(stem + ".board.json"))
W, L = notes["outline_mm"]
X1, Y1 = W / 2.0, L / 2.0
SX, SY, PDO = notes["sensor_x"], notes["string_y"], notes["pd_offset"]
TX0, TX1 = notes["trench"]["x"]
TY = Y1 - notes["trench"]["end_margin"]
NY = max(notes["string_y"]) + 4.6          # past string 1's cell: the +Y end
GEN, BR = "elec/optical_board.py", "branner 2026-12-01"
R = []


def r(kind, why, src, hard=True, **kw):
    R.append(dict(kind=kind, why=why, src=src, hard=hard, **kw))


r("outline", "every part on the laminate", "notes outline_mm")

# ---------------------------------------------------------------- sides
# Taller than 1.10 goes underneath, into the trench: SOT-23 (1.12), SOT-23-5 / -6 (1.45), SOT-89
# (1.6), TSSOP (1.2), 0805 capacitors (1.25), and the emitters and J4, which are designed there.
BACK_FP = ("SOT-23", "Vishay_VSMB2000_ReverseGullwing_Hole2.3mm", "PinHeader_2x10_P1.27mm_Vertical_SMD")
# ...and the other tall ones (SOT-23-5 / -6 1.45, SOT-89 1.6, TSSOP 1.2, 0805 capacitors 1.25) stand
# on top past the strings, at the +Y end, where 2.0 is free
TALL_FP = ("SOT-23-5", "SOT-23-6", "SOT-89-5", "TSSOP-14_4.4x5mm_P0.65mm")
SOUTH_ADC = ()
# (the gate capacitors Cg stand on top, in the +X strip the output probe pads left)
DRAIN = sorted(ref for ref in parts if ref[:2] in ("Qd", "Rd", "Rg", "Rk"))
back = sorted(set(ref for ref, p in parts.items()
                  if p["fpid"].split(":")[-1] in BACK_FP or ref in SOUTH_ADC) | set(DRAIN))
for ref in back:
    r("side", "over 1.10 tall (or the emitter / the ribbon header): in the trench under the board", BR,
      ref=ref, side="B")

# EVERYTHING -X OF THE PHOTODIODES IS UNDERNEATH TOO (2026-12-02, the user: bare board there, so a
# player can pick over it, and "the underside is generally safer so we should put what we can there").
# The amplifiers with their feedback and bypass parts, the converters and their capacitors, the
# expander and its parts: each cell is the top-side cell it was, MIRRORED IN Y about its own centre
# (offset (dx, dy) -> (dx, -dy), rot -> -rot: cadkit turns a back part over y -> -y and then rotates,
# place_intent.mirror_back). The board no longer rests on a -X ledge: see "posts" below.
UNDER = sorted(ref for ref in parts if re.match(r"^(U3|C14|R50|R51|Rs11|Cs\d+|Ci\d+|Cm\d+|U1[4-8]|U2\d|U30|Rf\d+[AB]|Cf\d+[AB]|Cd\d+)$", ref))
for ref in UNDER:
    r("side", "-X of the photodiodes: underneath, the top there is bare for the player's hand", "user 2026-12-02",
      ref=ref, side="B")

# THE SUNLIGHT DRAIN, underneath, by hand (the back pass cannot seat a free part under a dense
# front). Between two strings the emitters' courtyards leave a band 2.16 tall from the trench's -X
# wall to x +5.1, and +X of that, beside the enable switches, a field 3.9 wide: each band takes the
# drain of the string below's +Y photodiode and of the string above's -Y one, mirrored about the
# band's centre line. Per channel: gate and source resistors in a row in the narrow band (the
# source resistor at the photodiode's pad row, one via up), the FET and its gate capacitor in the
# field. The two end channels use the same pattern: 1B clears the ribbon header, 10A the trench end.
for i, y in enumerate(SY, 1):
    for side, sgn in (("A", -1.0), ("B", 1.0)):
        n = "%d%s" % (i, side)
        yc = y + sgn * 4.68
        row, fld = yc - sgn * 0.5, yc - sgn * 1.2
        for ref, xy, rot in (("Rg" + n, [SX - 1.55, row], 0.0), ("Rd" + n, [SX + 0.55, row], 180.0),
                             ("Qd" + n, [SX + 3.15, fld], 0.0),
                             # the divider's bottom resistor, its ground pad away from the band's
                             # centre line where its via has room
                             ("Rk" + n, [SX + 5.15, fld], 90.0 if sgn > 0 else 270.0)):
            r("fixed", "sunlight drain, in the band between two strings' emitters", GEN, ref=ref,
              xy=xy, rot=rot, hold="physical")
        # the gate capacitor on top, +X of its photodiode (a DC node: one via down to the gate)
        r("fixed", "sunlight drain's gate capacitor, on top in the +X strip", GEN, ref="Cg" + n,
          # (string 5's B one 0.35 nearer its photodiode: the row switch's gate via stands +X of it)
          xy=[SX + (3.85 if n == "5B" else 4.2), y + sgn * 1.35], rot=0.0 if sgn > 0 else 180.0, hold="physical")

# ---------------------------------------------------------------- what the instrument fixes
for i, y in enumerate(SY, 1):
    r("fixed", "emitter on its string's line, leads along Y so they stay inside the trench", BR,
      ref="D%d" % i, xy=[SX, y], rot=90.0, hold="mechanical")
    for side, sgn in (("A", -1.0), ("B", 1.0)):       # the amplifier's B half is its +Y pin row
        r("fixed", "photodiode %.2f mm from the emitter's hole, long side along the string, its sensitive area "
          "centred on the emitter's line" % PDO,
          "optray3d 2026-12-01", ref="PD%d%s" % (i, side), xy=[SX - notes["pd_optical_dx"], y + sgn * PDO],
          rot=0.0, hold="physical")
jx, jy = notes["j4_xy"]
r("fixed", "ribbon header on the underside at the +Y end, pin 1 toward -Y", "lead 2026-12-01",
  ref="J4", xy=[jx, jy], rot=0.0, hold="mechanical")

# the underside is bare outside the trench: two ledges and the two ends
REG = {
    "trench": [[TX0, -TY], [TX1, -TY], [TX1, TY], [TX0, TY]],
    "north": [[-X1, NY], [X1, NY], [X1, Y1], [-X1, Y1]],
    # under the strings, either side of the cells: -X of the amplifiers (5.9 wide: the converters)
    # and +X of the photodiodes (5.4 wide: the probe pads, the ballasts between them)
    "east": [[SX + 1.8, -Y1], [X1, -Y1], [X1, NY], [SX + 1.8, NY]],
    "west": [[-X1, -Y1], [SX - 6.3, -Y1], [SX - 6.3, NY], [-X1, NY]],
}
for n, p in REG.items():
    # the trench is an underside region: the top-side pull-downs over it are the switches' netlist
    # neighbours and are held by their own rules
    r("region", "floorplan band", "hand", name=n, poly=p, exclusive=False,
      **({"free": ["R%d" % i for i in range(1, 21)] + ["R36", "R38"]
                   + sorted(x for x in parts if x[:2] in ("PD", "Cg")) + ["Q1"]} if n == "trench" else {}))
r("in_region", "underside parts only inside the trench (the board rests on the ledges)", BR,
  refs=[x for x in back if x != "J4"], region="trench")

# ---------------------------------------------------------------- converters at the ends
east = ["U3", "C14", "R50", "R51", "Rs11"]
for k in range(5):
    u = "U%d" % (14 + k)
    east += [u] + [x for x in parts if x.startswith(("Cs%d" % (k + 1), "Ci%d" % (k + 1), "Cm%d" % (k + 1)))]
r("in_region", "converters and the expander -X of the amplifiers", "hand", refs=sorted(set(east)), region="west")
# THE CONVERTER CELL, by hand (the free placement left 14 supply pins without a capacitor inside
# 5 mm: each pin's patch was taken by a neighbour's parts). The converter stands midway between its
# two strings, unturned: supply pins on its -X and +Y faces, the eight inputs on its -Y face.
#   +Y face: IOVDD (pin 19) and DREG (24) each have their capacitor straight above the pin, the
#            three audio-bus pins leave between the two; AVDD's (pin 1) stands at the -X/+Y corner
#   -X face: AREG (2) and VREF (3) each end on a capacitor standing beside the pins
# The input capacitors stay free, below the -Y face.
# VREF's capacitor straddles pins 3 (VREF) and 4 (ground): both ends land on their pins and pin 4
# shares its via. AREG's stands above it in the same column (ONE column, so the converter stands
# far enough -X for the string cell's amplifier, its bypass and the 4.8 mm photodiode beside it).
ADC_X = -X1 + 3.8
ADC_CELL = {1: (-2.25, 3.75, 90.0), 6: (-1.25, 3.75, 90.0), 8: (1.25, 3.75, 90.0),
            3: (-3.1, 1.85, 90.0), 5: (-3.1, -0.1, 270.0)}
for k in range(5):
    u = "U%d" % (14 + k)
    cy = (SY[2 * k] + SY[2 * k + 1]) / 2.0
    r("fixed", "converter midway between its two strings, supply faces clear for their capacitors", "hand",
      ref=u, xy=[ADC_X, cy], rot=0.0, hold="physical")
    for j, (dx, dy, rot) in ADC_CELL.items():
        dy, rot = -dy, (-rot) % 360.0          # underneath: the cell mirrored in Y
        r("fixed", "converter supply / reference capacitor at its pin", "SBAS993B layout",
          ref="Cs%d%d" % (k + 1, j), xy=[ADC_X + dx, cy + dy], rot=rot, hold="physical")
    # THE INPUT CAPACITORS, BY HAND (2026-12-01). Free ("near", 7 mm) they seated wherever the strip had
    # room -- on the converter's far side when the expander stood below it -- and three to six of
    # these two-pad nets stayed open on every route (ob38-ob42). The eight inputs are the chip's
    # -Y row (pins 7-12) and the bottom pin of each side (6, 13): seven capacitors stand in a row
    # 3 mm below that row, pin-side pad up, on a 0.95 pitch (pin 13's is the +X one: beside the pin
    # it overlapped the converter and the amplifier next to it); IN1P's stands below the reference
    # capacitor on the -X side. The generator lays the eight pin tracks
    # (optical_board.converter_fans); the outer pads face the open strip below for their vias.
    for j, (ref, rot) in enumerate((("Cm%d1", 270.0), ("Ci%d2", 90.0), ("Cm%d2", 270.0), ("Ci%d3", 90.0),
                                    ("Cm%d3", 270.0), ("Ci%d4", 90.0), ("Cm%d4", 270.0))):
        r("fixed", "converter input capacitor below its pin", "hand", ref=ref % (k + 1),
          xy=[ADC_X - 2.85 + 0.95 * j, cy + 5.0], rot=(-rot) % 360.0, hold="physical")
    r("fixed", "converter input capacitor at pin 6", "hand", ref="Ci%d1" % (k + 1),
      xy=[ADC_X - 3.1, cy + 2.0], rot=270.0, hold="physical")
# the expander mid-board (its ten enable lines fan both ways), above the third converter's
# capacitors: placed free it came after the input capacitors and found no room
U3_Y = (SY[4] + SY[5]) / 2.0 - 8.9        # the generator's expander_fan uses the same figure
r("fixed", "expander mid-board, between the second and third converters", "hand", ref="U3",
  xy=[ADC_X, U3_Y], rot=0.0, hold="physical")
# 8.9: its -Y via row stands 0.55 above the three tracks the converter below sends +X over its
# capacitors, and its bypass ends 0.19 under converter 2's input-row vias (2026-12-02)
# its bypass in the notch of its -X +Y corner, supply pad toward VCC (pin 21, 2.4 mm along the +Y
# face): above the pins it stood under converter 2's via row. Free, it seated 17 mm away (ob38 A2)
r("fixed", "expander bypass at its -X +Y corner", GEN, ref="C14",
  xy=[ADC_X - 2.6, U3_Y - 2.75], rot=180.0, hold="physical")
r("keepout", "the expander's ring of vias", "optical_board.expander_fan",
  poly=[[ADC_X - 3.45, U3_Y - 3.2], [ADC_X + 3.45, U3_Y - 3.2], [ADC_X + 3.45, U3_Y + 3.3], [ADC_X - 3.45, U3_Y + 3.3]],
  **{"except": ["U3", "C14"]})
for k in range(5):
    cy = (SY[2 * k] + SY[2 * k + 1]) / 2.0
    for nm, (x0, x1, y0, y1) in (("the via row under the input capacitors", (-3.4, 3.4, -6.6, -5.97)),
                                 ("the audio-bus tracks over the +Y capacitors", (-2.7, 3.38, 4.75, 5.75)),
                                 ("the bus vias +X of the cell", (2.65, 3.38, -1.1, 4.75))):
        r("keepout", "converter cell: " + nm, "optical_board.converter_escapes",
          poly=[[ADC_X + x0, cy - y1], [ADC_X + x1, cy - y1], [ADC_X + x1, cy - y0], [ADC_X + x0, cy - y0]])
# the four small parts of this band that were placed free on top, underneath where that placement
# had them, mirrored about the third converter's line like the cells (so the shutdown line's two
# stand by the fifth converter now; the line runs to all five)
for _ref, (_x, _y, _rot) in (("R50", (-4.805, 17.25, 0.0)), ("R51", (-7.505, 17.25, 180.0)), ("Rs11", (-9.205, 36.05, 0.0)), ("Cs19", (-6.905, 36.05, 0.0))):
    r("fixed", "seated as the top-side placement had it, mirrored underneath", "elec/optical_board_placement.json",
      ref=_ref, xy=[_x, round((SY[4] + SY[5]) - _y, 4)], rot=(-_rot) % 360.0, hold="physical")
# ...and the emitter rail's two bulk capacitors, which stood in the gaps between the cells
for _ref, (_x, _y, _rot) in (("C11", (-4.605, -15.95, 90.0)), ("C12", (-7.205, -16.55, 0.0))):
    r("side", "-X of the photodiodes: underneath", "user 2026-12-02", ref=_ref, side="B")
    r("fixed", "seated as the top-side placement had it, mirrored underneath", "elec/optical_board_placement.json",
      ref=_ref, xy=[_x, round((SY[4] + SY[5]) - _y, 4)], rot=(-_rot) % 360.0, hold="physical")
# the five rail probe pads stay on top (a probe has to reach them), over the same gaps between the
# cells as before, mirrored with the cells: their ground / rail vias come down between the parts
for _ref, (_x, _y, _rot) in (("TP21", (-4.805, 37.45, 0.0)), ("TP22", (-4.805, 21.75, 0.0)), ("TP23", (-7.705, 21.75, 0.0)), ("TP24", (-6.205, 19.25, 0.0)), ("TP25", (-9.105, 19.25, 0.0))):
    r("fixed", "probe pad on top over a gap between the cells underneath", "elec/optical_board_placement.json",
      ref=_ref, xy=[_x, round((SY[4] + SY[5]) - _y, 4)], rot=_rot, hold="physical")

# ---------------------------------------------------------------- the string cells
# ONE CELL, TEN TIMES, laid out round the amplifier's pins (board axes, offsets from the amplifier):
# the dual stands 4.5 mm -X of the hole, turned 90 so its B half (pins 5-7) faces the +Y photodiode
# and its A half (pins 1-3) the -Y one. Each feedback resistor lies just past its pin row with the
# summing pad toward the photodiode: pin -> resistor -> photodiode cathode is one straight 3 mm run
# with nothing beside it but its own capacitor. The probe pad sits outboard on the output.
U_DX, A_ROT = -5.2, 90.0
CELL = {                       # ref pattern: (dx, dy, rot) in BOARD axes from the amplifier
    "Rf%dB": (0.0, 3.65, 180.0), "Rf%dA": (0.0, -3.65, 180.0),
    # the two feedback capacitors lie beyond the resistors, on the line between two strings: this
    # string's B one toward -X, its A one toward +X, so the neighbour's opposite one sits beside it
    "Cf%dB": (1.3, 4.65, 180.0), "Cf%dA": (-0.75, -4.65, 180.0),
    "Cd%d": (2.3, 0.0, 270.0),           # between the amplifier and the photodiodes; V+ and ground by via
}


def _local(dx, dy, rot):
    """Board-axis offset -> the anchor's frame (anchor at A_ROT = 90: R(-90) (dx, dy) = (dy, -dx))."""
    return [dy, -dx, (rot - A_ROT) % 360.0]


for i, y in enumerate(SY, 1):
    d, u = "D%d" % i, "U%d" % (20 + i)
    r("fixed", "the string's amplifier beside its photodiodes: summing nodes of 3 mm", "R1 bench report",
      ref=u, xy=[SX + U_DX, y], rot=(-A_ROT) % 360.0, hold="physical")
    # underneath, mirrored in Y: the amplifier's halves change rows, so the generator gives the -Y
    # photodiode (A) pins 5-7 and the +Y one pins 1-3, and each named part keeps its side of the string
    for k, (dx, dy, rot) in CELL.items():
        r("fixed", "the amplifier cell: feedback at the summing pins, bypass at V+", "TLV9062 pinout + hand",
          ref=k % i, xy=[SX + U_DX + dx, y + dy], rot=(-rot) % 360.0, hold="physical")
    r("fixed", "enable switch in the trench beside its emitter", GEN, ref="Q%d" % (10 + i),
      xy=[SX + 3.7, y], rot=90.0, hold="physical")
    # +X of the photodiodes (4.35 mm to the edge): the two probe pads, then along the edge the gate
    # pull-down beside them and the ballast on the line between this string and the next
    r("fixed", "ballast along the +X edge, on the line between two strings", GEN, ref="R%d" % i,
      xy=[SX + 6.05, y - (4.52 if i == len(SY) else 4.68)], rot=90.0, hold="physical")
    r("fixed", "gate pull-down along the +X edge, beside its string's probe pads", GEN, ref="R%d" % (10 + i),
      xy=[SX + 6.2, y], rot=90.0, hold="physical")
    r("tight", "summing nodes: 249k and a few pF, the board's most sensitive copper", "R1 bench report",
      hard=False, nets=["TIA_IN_%dA" % i, "TIA_IN_%dB" % i], max_mm=10.0, weight=10.0)

# the analog regulator where every placement that seated it has put it: it is the last part the
# front pass seats at the +Y end, and with the row switch's gate parts there too it got no place
r("fixed", "analog regulator at the +Y end, -X of the emitter regulator", GEN, ref="U9",
  xy=[-7.705, 41.45], rot=180.0, hold="physical")

# ...and the digital regulator likewise
r("fixed", "digital regulator in the +X corner at the +Y end", GEN, ref="U8",
  xy=[8.795, 54.15], rot=90.0, hold="physical")

# ...and the bus switch and the MID buffer: the +Y end's tall parts are one arrangement that fits,
# and the order the front pass seats them in decides whether it finds it
r("fixed", "I2C bus switch at the +Y end", GEN, ref="U6", xy=[-5.405, 48.15], rot=0.0, hold="physical")
r("fixed", "MID buffer at the +Y end", GEN, ref="U11", xy=[0.095, 53.25], rot=90.0, hold="physical")

# the row switch is a 1.0 x 0.6 part on top since 2026-12-01 (see the generator): in the +X strip
# along the +X edge beside string 5's pull-down, past the trench (the underside is bare there, so
# its source gets a via), midway along the enable switches, with its gate parts near it
r("fixed", "row switch in the +X strip, midway along the enable switches", GEN, ref="Q1",
  xy=[SX + 6.1, SY[4] + 1.7], rot=0.0, hold="physical")
# the row switch's gate parts: anywhere near it on top (the +X strip is full at every string)
r("near", "row switch's gate series resistor", GEN, ref="R36", target="Q1", max_mm=14.0, hard=False)
# the gate's pull-down in the same place one string along: past the trench, where its ground pad
# has a via site (free, it sat over the underside parts and had none)
r("fixed", "row switch's gate pull-down along the +X edge", GEN, ref="R38",
  xy=[SX + 6.1, SY[5] + 1.7], rot=180.0, hold="physical")

# ---------------------------------------------------------------- power and logic
# The emitter rail's regulator stands on top over the ribbon header, whose two pad rows on the
# underside leave vias only a 1.5 mm lane between them and the strips outside them. The regulator
# and its two grounded parts are set by hand so each ground pad has a via site: the input capacitor
# outside the -X row at the +5 V pin, the feedback divider's ground leg on the lane at the ADJ pin.
# ...and no other top-side part stands over the header's pads: a part there has no via site for its
# ground pad, and it takes the header's own ground pins' sites (layout refused five such pads)
r("keepout", "top side over the ribbon header's two pad rows: no via sites", "layout stitch check",
  poly=[[jx - 3.3, jy - 6.0], [jx + 3.3, jy - 6.0], [jx + 3.3, jy + 6.0], [jx - 3.3, jy + 6.0]],
  **{"except": ["U4", "C9", "R60", "R61", "R62", "J4"]})
r("fixed", "emitter rail regulator at the ribbon end, over the header", GEN, ref="U4",
  xy=[jx - 1.29, jy - 4.2], rot=180.0, hold="physical")     # centred between the comb's two walls: leads 0.37 clear each side
# (2026-12-02: 0.75 toward +X and 0.3 toward +Y of its first seat, so its -X lands and leads are clear
# of the comb's straight 0.8 mm wall and its body of the comb's +Y end; the feedback parts follow 0.4 and R63 0.43 toward +X)
r("fixed", "regulator input capacitor at the +5 V pin, ground pad outside the header's pad row", GEN,
  ref="C9", xy=[jx - 4.06, jy - 1.1], rot=180.0, hold="physical")      # 0.5 mm off U4 (IPC medium density)
# the bus switch's bypass at its VCC pin (pin 14, the +X end of its +Y row): free, it seated at
# U9's enable pin 6.4 mm away (ob33 quality A2)
r("fixed", "bus switch bypass at its VCC pin", GEN, ref="C15", xy=[-0.55, 49.6], rot=0.0, hold="physical")
r("fixed", "feedback ground leg at the ADJ pin, ground pad on the lane between the header's rows", GEN,
  ref="R61", xy=[jx + 0.055, jy - 0.65], rot=90.0, hold="physical")
for ref, dx, dy, rot, why in (
        ("R60", -1.4, -0.9, 0.0, "feedback top leg, ADJ end beside the ground leg"),
        # (2026-12-02: R62 stands +X of the comb's +X wall, which now runs on to the board's +Y end; the user:
        # "move the two components here ... such that we can add a .8mm thick wall")
        ("R62", 2.655, -1.0, 90.0, "DAC's steering resistor, +X of the comb's wall"),
        ("C10", -5.45, -5.65, 90.0, "emitter rail bulk at the regulator's output pin, -X of the header"),
        ("U5", -8.4, -4.65, 180.0, "the DAC -X of the header: both its ground pins have via sites")):
    r("fixed", why, GEN, ref=ref, xy=[jx + dx, jy + dy], rot=rot, hold="physical")
tall = sorted(ref for ref, p in parts.items() if p["fpid"].split(":")[-1] in TALL_FP)
r("in_region", "power enters at the ribbon, and everything over 1.10 tall stands past the strings: the +Y end",
  BR, refs=sorted(set(["J4", "C1", "C2", "R64", "C3", "C9", "R61", "R60", "R62", "C10"] + tall)), region="north")
for ref, tgt, mm, why in (
        ("C1", "J4", 8.0, "5 V bulk at the ribbon"), ("C2", "J4", 8.0, ""), ("R64", "J4", 12.0, ""),
        ("C3", "R64", 5.0, ""), ("U8", "C3", 7.0, ""), ("U9", "C3", 9.0, ""),
        ("C4", "U8", 3.5, ""), ("C5", "U8", 3.5, ""), ("C6", "U9", 3.5, ""), ("C7", "U9", 3.5, ""),
        ("C8", "U9", 14.0, "analog bulk: anywhere on the rail at the +Y end"),

        
        ("R63", "U4", 6.0, ""), ("C13", "U5", 3.5, ""),
        ("R34", "U11", 4.0, "MID divider at its buffer"), ("R35", "U11", 4.0, ""), ("C114", "U11", 4.0, ""),
        ("C115", "U11", 3.5, ""), ("R42", "U11", 4.0, ""), ("C133", "U11", 6.0, ""),

        ("R52", "U6", 6.0, ""), ("R53", "U6", 6.0, ""), ("R54", "U6", 6.0, ""), ("R55", "U6", 6.0, "")):
    r("near", why, GEN, ref=ref, target=tgt, max_mm=mm, hard=False)
r("tight", "emitter rail feedback node", "AP7361C: a high-impedance node", hard=False, nets=["LED_ADJ"],
  max_mm=6.0, weight=5.0)
r("tight", "MID divider node", GEN, hard=False, nets=["MID_RAW"], max_mm=6.0, weight=5.0)
# rail probe pads: the +Y end has no room for five 2.5 mm tool circles among the regulators, and a
# rail is the same voltage anywhere on its plane -- they stand -X of the amplifiers, by string 1
for t in [x for x in parts if x.startswith("TP")]:
    r("access", "probe pad: 0.75 clear all round", GEN, ref=t, tool_d=2.5, side="top", hard=True)

for c in pi.auto_decaps(parts, notes, pi.read_values(stem + ".net"), cells=R,
                        descriptions=pi.read_descriptions(stem + ".net")):
    c.pop("_now", None)
    if any(x.get("kind") in ("near", "fixed") and x.get("ref") == c.get("cap") for x in R):
        continue
    R.append(c)

# The pre-laid copper (elec/optical_board_prelaid.json) was drawn on one placement: every part the
# rules above leave free is held where that placement put it. Delete both files to place afresh.
_kept = os.path.join(os.path.dirname(os.path.abspath(__file__)), "optical_board_placement.json")
if os.path.exists(_kept) and not os.environ.get("OPTICAL_NO_PLACEMENT"):
    _held = {x.get("ref") for x in R if x.get("kind") == "fixed"}
    for ref, (x, y, rot) in sorted(json.load(open(_kept)).items()):
        if ref in parts and ref not in _held:
            r("fixed", "held where the pre-laid copper was drawn", "elec/optical_board_placement.json",
              ref=ref, xy=[x, y], rot=rot, hold="snapshot")
            for g in R:                       # a held part answers to no floorplan band
                if g.get("kind") == "region":
                    g["free"] = sorted(set(g.get("free", [])) | {ref})

# THE +Y END'S PARTS -X OF THE RIBBON HEADER GO UNDERNEATH TOO (2026-12-02, the user: "the area -x of
# the ribbon is empty on the board underside. Could we move more components there from the top?").
# The regulators, the bus switch, the DAC, the MID buffer and their small parts. The placer seats a
# FREE underside part only inside the trench, so each keeps its top-side seat, turned over in place
# with its own group: a group mirrored about its chip's centre keeps every capacitor at its pin.
#   Y mirror about yc: (x, y, rot) -> (x, 2 yc - y, -rot)       X mirror about xc: -> (2 xc - x, y, 180 - rot)
# What stays on top there: the emitter regulator's group (it stands over the header, its output
# capacitor with it) and the parts +X of the header.
_fx = {g["ref"]: g for g in R if g.get("kind") == "fixed"}
NORTH_GROUPS = (                      # (chip, axis, the parts that turn with it)
    ("U9", "x", ("U9", "C6", "C7")),                           # rows on its -X / +X sides: they change sides
    ("U6", "y", ("U6", "C15", "R52", "R53", "R54", "R55")),
    ("U11", "y", ("U11", "R34", "R42", "C114", "C133")),
    ("U5", "y", ("U5",)),
    ("C8", "y", ("C8",)), ("C13", "y", ("C13",)),
)
NORTH_UNDER = [x for _, _, m in NORTH_GROUPS for x in m]
for _chip, _ax, _mem in NORTH_GROUPS:
    _c = list(_fx[_chip]["xy"])
    for _ref in _mem:
        _g = _fx[_ref]
        if _ax == "y":
            _g["xy"], _g["rot"] = [_g["xy"][0], round(2 * _c[1] - _g["xy"][1], 4)], (-_g["rot"]) % 360.0
        else:
            _g["xy"], _g["rot"] = [round(2 * _c[0] - _g["xy"][0], 4), _g["xy"][1]], (180.0 - _g["rot"]) % 360.0
        r("side", "the +Y end, -X of the ribbon header: underneath", "user 2026-12-02", ref=_ref, side="B")
# ...and moved clear of what they now share a side with: the header's courtyard (the MID buffer's group
# stood over it), and each other where a mirrored capacitor landed on a neighbour
for _ref, (_dx, _dy) in {"U11": (-1.6, 0.0), "R34": (-1.6, 0.0), "R42": (-1.6, 0.0), "C114": (-1.6, 0.0),
                         "C133": (-1.6, 0.0), "C8": (-3.9, 0.0), "U5": (0.15, 0.0), "R55": (0.0, 0.4)}.items():
    _fx[_ref]["xy"] = [round(_fx[_ref]["xy"][0] + _dx, 4), round(_fx[_ref]["xy"][1] + _dy, 4)]

# ...and the emitter regulator's two capacitors, which stood on top -X of the regulator (the user,
# 2026-12-02: keep the top clear -X of the regulator so the comb's guard covers it): underneath, the
# output one where it was, the input one 1.75 further -X, clear of the header's courtyard. Each keeps
# its rail pad toward the regulator's pin (an X mirror: rot -> 180 - rot).
for _ref, _dx, _dy in (("C10", 0.0, 0.5), ("C9", -1.75, -0.5)):
    _g = _fx[_ref]
    _g["xy"], _g["rot"] = [round(_g["xy"][0] + _dx, 4), round(_g["xy"][1] + _dy, 4)], (180.0 - _g["rot"]) % 360.0
    r("side", "the +Y end, -X of the emitter regulator: underneath", "user 2026-12-02", ref=_ref, side="B")
NORTH_UNDER += ["C9", "C10"]

json.dump(R, open(os.path.join(HERE, "intent.json"), "w"), indent=1)
print(len(R), "rules;", len(back), "parts underneath")
