"""Optical board R2: the placement intent (cadkit pcbflow PLACEMENT.md).

    py -3.12 elec/optical_board_intent.py <dir>     # reads <dir>/optical_board.{parts,board}.json,
                                                    # writes <dir>/intent.json

Frame: board centre origin, +X = instrument +X, +Y = instrument +Y. The sensor row runs along Y
near the +X side (notes sensor_x); string 1 is at +Y. Under the strings nothing on top is taller
than 1.10; the +Y end past the strings takes 2.0. The underside carries parts only inside the
trench under the +X strip; the -X part of the board rests on the neighbouring panel.
"""
import json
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
back = sorted(ref for ref, p in parts.items()
              if p["fpid"].split(":")[-1] in BACK_FP or ref in SOUTH_ADC)
for ref in back:
    r("side", "over 1.10 tall (or the emitter / the ribbon header): in the trench under the board", BR,
      ref=ref, side="B")

# ---------------------------------------------------------------- what the instrument fixes
for i, y in enumerate(SY, 1):
    r("fixed", "emitter on its string's line, leads along Y so they stay inside the trench", BR,
      ref="D%d" % i, xy=[SX, y], rot=90.0, hold="mechanical")
    for side, sgn in (("A", -1.0), ("B", 1.0)):       # the amplifier's B half is its +Y pin row
        r("fixed", "photodiode %.1f mm from the emitter's hole: shadowed from the dome by the rim" % PDO,
          "optray.py 2026-12-01", ref="PD%d%s" % (i, side), xy=[SX, y + sgn * PDO], rot=0.0, hold="physical")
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
      **({"free": ["R%d" % i for i in range(1, 21)] + ["R36", "R38"]} if n == "trench" else {}))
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
# shares its via. AREG's stands one column further out, reached over the top of VREF's.
ADC_X = -X1 + 4.8
ADC_CELL = {1: (-2.25, 3.6, 90.0), 6: (-1.25, 3.6, 90.0), 8: (1.25, 3.6, 90.0),
            3: (-4.15, 1.43, 90.0), 5: (-3.1, -0.1, 270.0)}
for k in range(5):
    u = "U%d" % (14 + k)
    cy = (SY[2 * k] + SY[2 * k + 1]) / 2.0
    r("fixed", "converter midway between its two strings, supply faces clear for their capacitors", "hand",
      ref=u, xy=[ADC_X, cy], rot=0.0, hold="physical")
    for j, (dx, dy, rot) in ADC_CELL.items():
        r("fixed", "converter supply / reference capacitor at its pin", "SBAS993B layout",
          ref="Cs%d%d" % (k + 1, j), xy=[ADC_X + dx, cy + dy], rot=rot, hold="physical")
    for s_ in range(1, 5):
        r("near", "input coupling at the converter", "SBAS993B layout", ref="Ci%d%d" % (k + 1, s_), target=u,
          max_mm=7.0, hard=False)
        r("near", "IN-M to ground at the converter", "SBAS993B layout", ref="Cm%d%d" % (k + 1, s_), target=u,
          max_mm=7.0, hard=False)
# the expander mid-board (its ten enable lines fan both ways), above the third converter's
# capacitors: placed free it came after the input capacitors and found no room
r("fixed", "expander mid-board, between the second and third converters", "hand", ref="U3",
  xy=[ADC_X, (SY[4] + SY[5]) / 2.0 + 7.5], rot=0.0, hold="physical")
r("near", "shutdown line's delay capacitor and pull-up by the first converter", GEN, ref="Cs19", target="U14",
  max_mm=8.0, hard=False)
r("near", "", GEN, ref="Rs11", target="U14", max_mm=8.0, hard=False)

# ---------------------------------------------------------------- the string cells
# ONE CELL, TEN TIMES, laid out round the amplifier's pins (board axes, offsets from the amplifier):
# the dual stands 4.5 mm -X of the hole, turned 90 so its B half (pins 5-7) faces the +Y photodiode
# and its A half (pins 1-3) the -Y one. Each feedback resistor lies just past its pin row with the
# summing pad toward the photodiode: pin -> resistor -> photodiode cathode is one straight 3 mm run
# with nothing beside it but its own capacitor. The probe pad sits outboard on the output.
U_DX, A_ROT = -4.5, 90.0
CELL = {                       # ref pattern: (dx, dy, rot) in BOARD axes from the amplifier
    "Rf%dB": (0.0, 3.65, 180.0), "Cf%dB": (2.245, 3.14, 270.0),
    "Rf%dA": (0.0, -3.65, 180.0), "Cf%dA": (2.245, -3.14, 90.0),
    "Cd%d": (2.245, 0.0, 270.0),         # between the amplifier and the hole; V+ and ground by via
}
# probe pads +X of the photodiodes (the outputs leave on an inner layer anyway): the -X side of
# the amplifiers stays one clear column, wide enough for the converters
TPS = {"A": (4.5 + 3.4, -1.6), "B": (4.5 + 3.4, 1.6)}


def _local(dx, dy, rot):
    """Board-axis offset -> the anchor's frame (anchor at A_ROT = 90: R(-90) (dx, dy) = (dy, -dx))."""
    return [dy, -dx, (rot - A_ROT) % 360.0]


for i, y in enumerate(SY, 1):
    d, u = "D%d" % i, "U%d" % (20 + i)
    r("fixed", "the string's amplifier beside its photodiodes: summing nodes of 3 mm", "R1 bench report",
      ref=u, xy=[SX + U_DX, y], rot=A_ROT, hold="physical")
    mem = {k % i: _local(*v) for k, v in CELL.items()}
    for sd, (tx, ty) in TPS.items():
        mem["TP%d" % (2 * (i - 1) + (1 if sd == "A" else 2))] = _local(tx, ty, 0.0)
    r("group", "the amplifier cell: feedback at the summing pins, bypass at V+, probe pads on the outputs",
      "TLV9062 pinout + hand", anchor=u, members=mem)
    r("fixed", "enable switch in the trench beside its emitter", GEN, ref="Q%d" % (10 + i),
      xy=[SX + 3.7, y], rot=90.0, hold="physical")
    # the ballast stands along the +X edge beside the two probe pads; the gate pull-down lies in the
    # gap between this string's probe pads and the next string's (free placement stranded both)
    r("fixed", "ballast along the +X edge beside its string's probe pads", GEN, ref="R%d" % i,
      xy=[SX + 5.95, y], rot=90.0, hold="physical")
    r("fixed", "gate pull-down between two strings' probe pads", GEN, ref="R%d" % (10 + i),
      xy=[SX + 5.2, y - 4.68], rot=0.0, hold="physical")
    r("tight", "summing nodes: 249k and a few pF, the board's most sensitive copper", "R1 bench report",
      hard=False, nets=["TIA_IN_%dA" % i, "TIA_IN_%dB" % i], max_mm=8.0, weight=10.0)

# the row switch in the trench, in line with the ten enable switches and midway along them: LED_ROW
# is then one straight bus down the column. Fixed, because the back pass cannot seat a free part
# under a dense front (every front part leaves a mark on its grid)
r("fixed", "row switch midway along the enable switches' column", GEN, ref="Q1",
  xy=[SX + 3.7, (SY[4] + SY[5]) / 2.0], rot=90.0, hold="physical")

for ref, dy in (("R36", 0.6), ("R38", -0.6)):
    r("fixed", "row switch's gate parts over it, in the gap between strings 5 and 6", GEN, ref=ref,
      xy=[SX + 2.75, (SY[4] + SY[5]) / 2.0 + dy], rot=0.0, hold="physical")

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
  xy=[jx - 1.8, jy - 4.5], rot=180.0, hold="physical")
r("fixed", "regulator input capacitor at the +5 V pin, ground pad outside the header's pad row", GEN,
  ref="C9", xy=[jx - 3.995, jy - 1.25], rot=180.0, hold="physical")
r("fixed", "feedback ground leg at the ADJ pin, ground pad on the lane between the header's rows", GEN,
  ref="R61", xy=[jx + 0.055, jy - 1.05], rot=90.0, hold="physical")
for ref, dx, dy, rot, why in (
        ("R60", -1.4, -1.4, 0.0, "feedback top leg, ADJ end beside the ground leg"),
        ("R62", 1.5, -1.4, 180.0, "DAC's steering resistor, ADJ end beside the ground leg"),
        ("C10", -5.45, -5.65, 90.0, "emitter rail bulk at the regulator's output pin, -X of the header"),
        ("U5", -8.4, -5.05, 180.0, "the DAC -X of the header: both its ground pins have via sites")):
    r("fixed", why, GEN, ref=ref, xy=[jx + dx, jy + dy], rot=rot, hold="physical")
tall = sorted(ref for ref, p in parts.items() if p["fpid"].split(":")[-1] in TALL_FP)
r("in_region", "power enters at the ribbon, and everything over 1.10 tall stands past the strings: the +Y end",
  BR, refs=sorted(set(["J4", "C1", "C2", "FB1", "C3", "C9", "R61", "R60", "R62", "C10"] + tall)), region="north")
for ref, tgt, mm, why in (
        ("C1", "J4", 8.0, "5 V bulk at the ribbon"), ("C2", "J4", 8.0, ""), ("FB1", "J4", 12.0, ""),
        ("C3", "FB1", 5.0, ""), ("U8", "C3", 7.0, ""), ("U9", "C3", 9.0, ""),
        ("C4", "U8", 3.5, ""), ("C5", "U8", 3.5, ""), ("C6", "U9", 3.5, ""), ("C7", "U9", 3.5, ""),
        ("C8", "U9", 14.0, "analog bulk: anywhere on the rail at the +Y end"),

        
        ("R63", "U4", 6.0, ""), ("C13", "U5", 3.5, ""),
        ("R34", "U11", 4.0, "MID divider at its buffer"), ("R35", "U11", 4.0, ""), ("C114", "U11", 4.0, ""),
        ("C115", "U11", 3.5, ""), ("R42", "U11", 4.0, ""), ("C133", "R42", 5.0, ""),
        ("C14", "U3", 3.5, ""), ("C15", "U6", 4.0, ""),
        ("R50", "U3", 10.0, "bus pull-ups"), ("R51", "U3", 10.0, ""),
        ("R52", "U6", 6.0, ""), ("R53", "U6", 6.0, ""), ("R54", "U6", 6.0, ""), ("R55", "U6", 6.0, "")):
    r("near", why, GEN, ref=ref, target=tgt, max_mm=mm, hard=False)
r("tight", "emitter rail feedback node", "AP7361C: a high-impedance node", hard=False, nets=["LED_ADJ"],
  max_mm=6.0, weight=5.0)
r("tight", "MID divider node", GEN, hard=False, nets=["MID_RAW"], max_mm=6.0, weight=5.0)
# rail probe pads: the +Y end has no room for five 2.5 mm tool circles among the regulators, and a
# rail is the same voltage anywhere on its plane -- they stand -X of the amplifiers, by string 1
r("in_region", "rail probe pads off the crowded +Y end", "hand",
  refs=["TP21", "TP22", "TP23", "TP24", "TP25"], region="west")
for t in ("TP21", "TP22", "TP23", "TP24", "TP25"):
    r("near", "rail probe pads together, nearest the regulators", GEN, ref=t, target="U21", max_mm=12.0,
      hard=False)
for t in [x for x in parts if x.startswith("TP")]:
    r("access", "probe pad: 0.75 clear all round", GEN, ref=t, tool_d=2.5, side="top", hard=True)

for c in pi.auto_decaps(parts, notes, pi.read_values(stem + ".net"), cells=R,
                        descriptions=pi.read_descriptions(stem + ".net")):
    c.pop("_now", None)
    if any(x.get("kind") in ("near", "fixed") and x.get("ref") == c.get("cap") for x in R):
        continue
    R.append(c)

json.dump(R, open(os.path.join(HERE, "intent.json"), "w"), indent=1)
print(len(R), "rules;", len(back), "parts underneath")
