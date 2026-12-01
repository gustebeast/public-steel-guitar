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
    r("region", "floorplan band", "hand", name=n, poly=p, exclusive=False)
r("in_region", "underside parts only inside the trench (the board rests on the ledges)", BR,
  refs=[x for x in back if x != "J4"], region="trench")

# ---------------------------------------------------------------- converters at the ends
east = ["U3", "C14", "R50", "R51"]
for k in range(5):
    u = "U%d" % (14 + k)
    east += [u, "Rs%d1" % (k + 1)] + [x for x in parts if x.startswith(("Cs%d" % (k + 1), "Ci%d" % (k + 1), "Cm%d" % (k + 1)))]
    r("near", "each converter beside its two strings", "hand", ref=u, target="U%d" % (21 + 2 * k),
      max_mm=16.0, hard=False)
r("in_region", "converters and the expander -X of the amplifiers", "hand", refs=sorted(set(east)), region="west")
r("in_region", "ballasts and gate pull-downs +X of the sensor row, between the probe pads", "hand",
  refs=["R%d" % i for i in range(1, 21)], region="east")
for k in range(5):
    u = "U%d" % (14 + k)
    for j in (1, 3, 5, 6, 8, 9):
        ref = "Cs%d%d" % (k + 1, j)
        if ref in parts:
            r("near", "converter bypass / reference at its pin", "SBAS993B layout", ref=ref, target=u,
              max_mm=5.0, hard=False)
    r("near", "SHDNZ pull-up", GEN, ref="Rs%d1" % (k + 1), target=u, max_mm=7.0, hard=False)
    for s in range(1, 5):
        r("near", "input coupling at the converter", "SBAS993B layout", ref="Ci%d%d" % (k + 1, s), target=u,
          max_mm=6.0, hard=False)
        r("near", "IN-M to ground at the converter", "SBAS993B layout", ref="Cm%d%d" % (k + 1, s), target=u,
          max_mm=6.0, hard=False)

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
    r("near", "", GEN, ref="R%d" % (10 + i), target="Q%d" % (10 + i), max_mm=7.0, hard=False)
    r("near", "ballast by its emitter", GEN, ref="R%d" % i, target=u, max_mm=9.0, hard=False)
    r("tight", "summing nodes: 249k and a few pF, the board's most sensitive copper", "R1 bench report",
      hard=False, nets=["TIA_IN_%dA" % i, "TIA_IN_%dB" % i], max_mm=8.0, weight=10.0)

# the row switch in the trench, in line with the ten enable switches and midway along them: LED_ROW
# is then one straight bus down the column. Fixed, because the back pass cannot seat a free part
# under a dense front (every front part leaves a mark on its grid)
r("fixed", "row switch midway along the enable switches' column", GEN, ref="Q1",
  xy=[SX + 3.7, (SY[4] + SY[5]) / 2.0], rot=90.0, hold="physical")

# ---------------------------------------------------------------- power and logic
tall = sorted(ref for ref, p in parts.items() if p["fpid"].split(":")[-1] in TALL_FP)
r("in_region", "power enters at the ribbon, and everything over 1.10 tall stands past the strings: the +Y end",
  BR, refs=sorted(set(["J4", "C1", "C2", "FB1", "C3"] + tall)), region="north")
for ref, tgt, mm, why in (
        ("C1", "J4", 8.0, "5 V bulk at the ribbon"), ("C2", "J4", 8.0, ""), ("FB1", "J4", 12.0, ""),
        ("C3", "FB1", 5.0, ""), ("U8", "C3", 7.0, ""), ("U9", "C3", 9.0, ""),
        ("C4", "U8", 3.5, ""), ("C5", "U8", 3.5, ""), ("C6", "U9", 3.5, ""), ("C7", "U9", 3.5, ""),
        ("C8", "U9", 14.0, "analog bulk: anywhere on the rail at the +Y end"),
        ("C9", "U4", 5.0, "emitter rail regulator input"), ("C10", "U4", 6.0, "emitter rail bulk"),
        ("R60", "U4", 5.0, "feedback node at the ADJ pin"), ("R61", "U4", 5.0, ""), ("R62", "U4", 5.0, ""),
        ("R63", "U4", 6.0, ""), ("U5", "U4", 9.0, "the DAC by the regulator it steers"), ("C13", "U5", 3.5, ""),
        ("R34", "U11", 4.0, "MID divider at its buffer"), ("R35", "U11", 4.0, ""), ("C114", "U11", 4.0, ""),
        ("C115", "U11", 3.5, ""), ("R42", "U11", 4.0, ""), ("C133", "R42", 5.0, ""),
        ("C14", "U3", 3.5, ""), ("C15", "U6", 4.0, ""),
        ("R36", "Q1", 4.0, ""), ("R38", "Q1", 4.0, ""),
        ("R50", "U3", 10.0, "bus pull-ups"), ("R51", "U3", 10.0, ""),
        ("R52", "U6", 6.0, ""), ("R53", "U6", 6.0, ""), ("R54", "U6", 6.0, ""), ("R55", "U6", 6.0, "")):
    r("near", why, GEN, ref=ref, target=tgt, max_mm=mm, hard=False)
r("tight", "emitter rail feedback node", "AP7361C: a high-impedance node", hard=False, nets=["LED_ADJ"],
  max_mm=6.0, weight=5.0)
r("tight", "MID divider node", GEN, hard=False, nets=["MID_RAW"], max_mm=6.0, weight=5.0)
for t, tgt in (("TP21", "U4"), ("TP22", "U11"), ("TP23", "U9"), ("TP24", "U9"), ("TP25", "U8")):
    r("near", "rail probe pad by its source", GEN, ref=t, target=tgt, max_mm=14.0, hard=False)
for t in [x for x in parts if x.startswith("TP")]:
    r("access", "probe pad: 0.75 clear all round", GEN, ref=t, tool_d=2.5, side="top", hard=True)

for c in pi.auto_decaps(parts, notes, pi.read_values(stem + ".net"), cells=R,
                        descriptions=pi.read_descriptions(stem + ".net")):
    c.pop("_now", None)
    if any(x.get("kind") == "near" and x.get("ref") == c.get("cap") for x in R):
        continue
    R.append(c)

json.dump(R, open(os.path.join(HERE, "intent.json"), "w"), indent=1)
print(len(R), "rules;", len(back), "parts underneath")
