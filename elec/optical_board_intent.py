"""Optical board R2: the placement intent (cadkit pcbflow PLACEMENT.md).

    py -3.12 elec/optical_board_intent.py <dir>     # reads <dir>/optical_board.{parts,board}.json,
                                                    # writes <dir>/intent.json

Frame: board centre origin, +X = instrument +X, +Y = instrument +Y; 11.41 x 129.5. The sensor row
runs along Y at x -1.545; string 1 is at +Y. Under the strings (|y| < 47) nothing on top is taller
than 1.10; the +Y end takes 2.0; the -Y end (the picking hand) only flat passives. The underside
carries parts only inside branner's trench.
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
GEN, BR = "elec/optical_board.py", "branner 2026-12-01"
R = []


def r(kind, why, src, hard=True, **kw):
    R.append(dict(kind=kind, why=why, src=src, hard=hard, **kw))


r("outline", "every part on the laminate", "notes outline_mm")

# ---------------------------------------------------------------- sides
# Taller than 1.10 goes underneath, into the trench: SOT-23 (1.12), SOT-23-5 / -6 (1.45), SOT-89
# (1.6), TSSOP (1.2), 0805 capacitors (1.25), and the emitters and J4, which are designed there.
# The two converters of the -Y end sit underneath too: nothing over 0.6 on top there.
BACK_FP = ("SOT-23", "SOT-23-5", "SOT-23-6", "SOT-89-5", "TSSOP-14_4.4x5mm_P0.65mm", "C_0805_2012Metric",
           "Vishay_VSMB2000_ReverseGullwing_Hole2.3mm", "PinHeader_2x10_P1.27mm_Vertical_SMD")
SOUTH_ADC = ("U17", "U18")
back = sorted(ref for ref, p in parts.items()
              if p["fpid"].split(":")[-1] in BACK_FP or ref in SOUTH_ADC)
for ref in back:
    r("side", "over 1.10 tall (or the emitter / the ribbon header): in the trench under the board", BR,
      ref=ref, side="B")

# ---------------------------------------------------------------- what the instrument fixes
for i, y in enumerate(SY, 1):
    r("fixed", "emitter on its string's line, leads along Y so they stay inside the trench", BR,
      ref="D%d" % i, xy=[SX, y], rot=90.0, hold="mechanical")
    for side, sgn in (("A", 1.0), ("B", -1.0)):
        r("fixed", "photodiode %.1f mm from the emitter's hole: shadowed from the dome by the rim" % PDO,
          "optray.py 2026-12-01", ref="PD%d%s" % (i, side), xy=[SX, y + sgn * PDO], rot=0.0, hold="physical")
jx, jy = notes["j4_xy"]
r("fixed", "ribbon header on the underside at the +Y end, pin 1 toward -Y", "lead 2026-12-01",
  ref="J4", xy=[jx, jy], rot=90.0, hold="mechanical")

# the underside is bare outside the trench: two ledges and the two ends
REG = {
    "trench": [[TX0, -TY], [TX1, -TY], [TX1, TY], [TX0, TY]],
    "north": [[-X1, 47.0], [X1, 47.0], [X1, Y1], [-X1, Y1]],
    "south": [[-X1, -Y1], [X1, -Y1], [X1, -47.0], [-X1, -47.0]],
    "board": [[-X1, -Y1], [X1, -Y1], [X1, Y1], [-X1, Y1]],
}
for n, p in REG.items():
    r("region", "floorplan band", "hand", name=n, poly=p, exclusive=False)
r("in_region", "underside parts only inside the trench (the board rests on the ledges)", BR,
  refs=[x for x in back if x != "J4"], region="trench")

# ---------------------------------------------------------------- converters at the ends
conv = {"U14": "north", "U15": "north", "U16": "north", "U17": "south", "U18": "south"}
r("in_region", "converters for strings 1-6 at the +Y end, by the ribbon", "hand",
  refs=["U14", "U15", "U16"], region="north")
r("in_region", "converters for strings 7-10 under the -Y end: the top there stays flat", BR,
  refs=["U17", "U18"], region="south")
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
for i in range(1, 11):
    d, u = "D%d" % i, "U%d" % (20 + i)
    r("near", "the string's amplifier beside its photodiodes: summing nodes of a few mm", "R1 bench report",
      ref=u, target=d, max_mm=5.5, hard=False)
    r("near", "", GEN, ref="Cd%d" % i, target=u, max_mm=4.0, hard=False)
    for s in "AB":
        n = "%d%s" % (i, s)
        r("near", "feedback at the summing pin", GEN, ref="Rf" + n, target=u, max_mm=4.0, hard=False)
        r("near", "feedback at the summing pin", GEN, ref="Cf" + n, target=u, max_mm=4.0, hard=False)
        tp = "TP%d" % (2 * (i - 1) + (1 if s == "A" else 2))
        r("near", "probe pad at its amplifier", GEN, ref=tp, target=u, max_mm=8.0, hard=False)
    r("near", "enable switch under its emitter", GEN, ref="Q%d" % (10 + i), target=d, max_mm=6.0, hard=False)
    r("near", "", GEN, ref="R%d" % (10 + i), target="Q%d" % (10 + i), max_mm=5.0, hard=False)
    r("near", "ballast by its emitter", GEN, ref="R%d" % i, target=d, max_mm=7.0, hard=False)
    r("tight", "summing nodes: 249k and a few pF, the board's most sensitive copper", "R1 bench report",
      hard=False, nets=["TIA_IN_%dA" % i, "TIA_IN_%dB" % i], max_mm=8.0, weight=10.0)

# ---------------------------------------------------------------- power and logic
r("in_region", "power enters at the ribbon: regulators, bead and bulk at the +Y end", "hand",
  refs=["C1", "C2", "FB1", "C3", "U8", "U9", "U4", "C9"], region="north")
for ref, tgt, mm, why in (
        ("C1", "J4", 8.0, "5 V bulk at the ribbon"), ("C2", "J4", 8.0, ""), ("FB1", "J4", 12.0, ""),
        ("C3", "FB1", 5.0, ""), ("U8", "C3", 7.0, ""), ("U9", "C3", 9.0, ""),
        ("C4", "U8", 3.5, ""), ("C5", "U8", 3.5, ""), ("C6", "U9", 3.5, ""), ("C7", "U9", 3.5, ""),
        ("C8", "U9", 7.0, ""),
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
for t in ("TP21", "TP22", "TP23", "TP24", "TP25"):
    pass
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
