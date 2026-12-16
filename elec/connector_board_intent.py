"""Connector board R1: the placement intent (cadkit pcbflow PLACEMENT.md).

    python3.12 elec/connector_board_intent.py <dir>     # reads <dir>/connector_board.{parts,board}.json,
                                                      # writes <dir>/intent.json

Frame: board centre origin, +Y up, 100 x 100. Mouths -Y. Three rows of plugs with their pin
rows at y -43, -9 and 25; the ribbon comes from +X (the brain), so power enters at the
+X side and the +X column (x > 34) carries the MCU between the rows.
"""
import json
import os
import sys

HERE = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "cadkit", "pcbflow"))
import place_intent as pi  # noqa: E402

stem = os.path.join(HERE, "connector_board")
parts = json.load(open(stem + ".parts.json"))["parts"]
notes = json.load(open(stem + ".board.json"))
W, L = notes["outline_mm"]
X1, Y1 = W / 2.0, L / 2.0
GEN, BR = "elec/connector_board.py", "branner 2026-11-30 (free box, cached build)"
R = []


def r(kind, why, src, hard=True, **kw):
    R.append(dict(kind=kind, why=why, src=src, hard=hard, **kw))


# the front row stands at the -Y edge with its plug hanging 10 mm past it (branner: free to
# y -91.7), which is what keeps the board inside the 100 x 100 price tier
ROWS, COLS, DRIVER_XY = tuple(notes["plug_rows"]), list(notes["plug_cols"]), notes["driver_xy"]
XC = COLS[4] + 8.8                      # the +X column starts here
r("outline", "every part on the laminate", "notes outline_mm")

for hp in notes.get("hook_patches", ()):
    (xa, xb), (ya, yb) = hp["x"], hp["y"]
    r("keepout", "branner's hook lip lands here: no part under it", BR,
      poly=[[xa, ya], [xb, ya], [xb, yb], [xa, yb]])

# ---------------------------------------------------------------- the plugs
# the 2.54 mm header's open face is 8.9 in front of its pins (the 3.5 mm one's was 5.9, 1.1 inside
# the edge): to keep the front pin row where the drivers were designed round it, the header's
# mouth stands 1.9 past the board edge. Its body rests on the board for 8.2 of its 10.1, and the
# plug hangs past the edge either way
# THE PLUGS' WAY IN (owner 2026-12-08, on the lever board: "the male connector would be blocked by a component";
# then "Yes, tall parts only"). A DB2EK plug is 13.15 long with 5.85 of it in the header and its body at board
# level, so it starts 13.15 in front of the mouth and can tilt only a few degrees once its nose is in. In the 5.85
# behind the seated plug, under the plug's width (4 x 2.54 + 0.6, and 0.3 a side), only 0402 parts (0.55 tall)
# stay, and the drivers of the row in front (QFN, 0.85 tall, 11.7 from the mouth: the nose is barely in when the
# plug is over them). The 0402s wait on a sample pair (owner: the plug's tilt is likely to clear them).
PLUG_IN = []
FRONT_HANG = -1.1 + 3.0
HEADER = {}
for m in range(1, 11):
    HEADER["J%d" % (10 + m)] = (COLS[(m - 1) % 5], ROWS[(m - 1) // 5])
# the two light plugs, touching at 12.7 pitch as the lever board's two are (owner 2026-12-04: one plug
# size; the 3.5 mm ones stood at the motors' 16.6)
# J5 STANDS 5.2 OFF J4 SINCE 2026-12-08 (it touched): the aisle between their plugs is where motor 6's VS bulk
# capacitor stands, out from under both plugs' way in (see PLUG_IN below)
for j, x in (("J4", -X1 + 6.76), ("J5", -X1 + 19.46 + 5.2)):
    HEADER[j] = (x, ROWS[2])
for j, (x, y) in HEADER.items():
    if y == ROWS[0]:
        # the front row is a panel connector: its header at the -Y edge, the plug past it
        r("panel", "front plug row at the -Y edge, the plug and its wires in the free space past it", BR,
          ref=j, edge="-Y", face=Y1, overhang=FRONT_HANG, at=x)
        continue
    r("fixed", "plug rows: mouths -Y", BR, ref=j, xy=[x, y], rot=0.0, hold="mechanical")
    PLUG_IN.append((j, x, y, 13.15))


# ---------------------------------------------------------------- the drivers, behind their headers
# ONE CELL, TEN TIMES (board axes, the driver at the origin turned 180 so its bridge side --
# pins 21-28 and 1 -- faces the header 9.6 mm in front of it):
#   sense resistors either side of the two inner outputs, their BRx pads toward the chip;
#   the VS bypass under pin 28, the VS bulk beside pin 22's corner; the charge-pump pair on
#   pins 4-6 (CPO-CPI across pins 4 and 5, VCP's pad straight out of pin 6, its VS pad up to a
#   via: cb4 had VCP walled in behind pin 7's ground stub); 5VOUT's capacitor on pin 8; VCC_IO's on pin 15.
# every chip stands 1.0 mm or more off the QFN's lands (JLC's recommended chip-QFN spacing, A34)
# the VS bulk (1) stood at (4.7, 4.9) turned 0: a 1206, 1.6 tall, 8.5 from the mouth of the plug behind it and 2.3
# under that plug's width. Turned 90 at x 8.3 it is midway between two columns, in the 3.9 mm aisle between the headers' courtyards
CELL = {0: (2.0, -4.75, 270.0), 1: (8.3, 4.9, 90.0), 2: (4.25, -0.05, 90.0), 3: (4.25, 1.85, 90.0),
        4: (1.5, 4.7, 90.0), 5: (-4.35, 3.0, 180.0)}
CELL_R = {0: (-5.0, -5.0, 180.0), 1: (5.0, -5.0, 0.0)}
for m in range(1, 11):
    x, y = HEADER["J%d" % (10 + m)]
    u, b = "U%d" % (10 + m), 100 + 10 * m
    r("fixed", "each driver behind its own header: the coil runs are a few mm, the cell is designed "
      "once round the pins", "TMC2209 21 Layout", ref=u, xy=list(DRIVER_XY[u]), rot=180.0, hold="physical")
    mem = {}
    for i, (bx, by, rot) in CELL.items():
        mem["C%d" % (b + i)] = [-bx, -by, (rot - 180.0) % 360.0]
    for i, (bx, by, rot) in CELL_R.items():
        mem["R%d" % (b + i)] = [-bx, -by, (rot - 180.0) % 360.0]
    r("group", "the driver cell: passives at their pins (datasheet pp.9-10, 78)", "TMC2209-LA rev 1.03",
      anchor=u, members=mem)

# ---------------------------------------------------------------- two more cells, their anchors free
# THE CRYSTAL AT ITS PINS (cb11: the placer left Y1 8 mm from PA/OSC with signals between its
# pads). Anchor frame: U1 at rot 0, pin 1 top-left, +Y up; pins 5 / 6 (OSC_IN / OSC_OUT) are on
# the -X side at y +0.75 / +0.25. Y1 turned 270 puts pad 1 (OSC_IN) far-upper and pad 3 (OSC_OUT)
# near-lower, so pin 6 runs straight into pad 3 and pin 5 passes between the two near pads to
# pad 1: no crossing, under 4 mm each. The loads sit outboard of their pads.
r("group", "crystal and its loads at OSC_IN / OSC_OUT: short, symmetric, nothing between (M24)",
  "CH32V203 datasheet + hand", anchor="U1",
  members={"Y1": [-7.1, 0.6, 270.0], "C20": [-9.8, 1.7, 180.0], "C21": [-6.25, -2.45, 270.0]})
# THE BUCK AS ITS DATASHEET DRAWS IT (cb11: the input capacitor reached VIN through two vias).
# Anchor frame: U2 at rot 0 -- CB / GND / FB down the -X side, SW / VIN / SHDN down the +X side.
# C7's 24 V pad in line with VIN, 1.2 mm away on the same layer; the catch diode's cathode over
# SW; the bootstrap between CB and SW above the body; L1 off the cathode; the divider at FB on the
# far side from SW.
r("group", "buck: input capacitor at VIN, diode and inductor at SW, divider at FB (M13)", "TI SNVSA24 layout",
  anchor="U2", members={"C7": [3.9, 1.5, 90.0], "D1": [0.2, 4.0, 180.0], "C9": [-0.3, 2.3, 0.0],
                        "L1": [4.4, 5.65, 0.0], "C8": [7.95, 5.65, 0.0], "R2": [-3.0, -0.95, 180.0],
                        "R1": [-3.0, -2.15, 0.0]})

# U6's bypass at its supply pin (cb13: seated 6.0 mm off, on the far side of the part). Anchor
# frame: U6 at rot 0, pin 5 (VCC) top right at (1.14, 0.95)
r("group", "comparator bypass at its VCC pin", "TI LMV331 layout", anchor="U6", members={"C30": [3.35, 0.95, 0.0]})

# ---------------------------------------------------------------- floorplan
REG = {
    "ribbon": [[XC - 7.0, ROWS[1] + 15.0], [X1, ROWS[1] + 15.0], [X1, Y1], [XC - 7.0, Y1]],
    # beside the two LED plugs in row 3's band: bulk, clamp, buck, the arms
    "back": [[-X1, ROWS[2] + 2.5], [-X1 + 34.0, ROWS[2] + 2.5], [-X1 + 34.0, ROWS[2] - 17.0],
             [-X1 + 62.0, ROWS[2] - 17.0], [-X1 + 62.0, Y1], [-X1, Y1]],
    # ...and the MCU with bus A, between them and the ribbon
    "logic": [[-X1 + 62.5, ROWS[2] - 17.0], [XC - 7.5, ROWS[2] - 17.0], [XC - 7.5, Y1], [-X1 + 62.5, Y1]],
}
for n, p in REG.items():
    r("region", "floorplan band", "hand", name=n, poly=p, exclusive=False)
r("in_region", "the ribbon lands at the +X side, toward the brain", BR, refs=["J1", "C1"], region="ribbon")
r("in_region", "bulk and clamp where the 24 V enters", GEN,
  refs=["C5", "C6", "Q1", "U3", "Q5", "R31", "R32", "R33", "R34", "R35", "R40", "R47"], region="back")
r("in_region", "the clamp's load, spread out: 76 W for 25 ms at worst", GEN,
  refs=["R36", "R37", "R38", "R39"], region="back")
r("in_region", "MCU, crystal, bus A, the buck and the arms: the +X column",
  "hand: the MCU midway between the two driver rows",
  refs=["U1", "Y1", "U4", "U5", "U6", "Q3"], region="logic")
# the arms' plugs (owner 2026-12-04: "centered in X and at the +y edge facing -y. Their current spot gets
# in the way of the ribbon cable and is under a motor so it's hard to access"): the pair touching, on the
# board's centre line, pin rows 2.4 in from the +Y edge (the courtyard reaches 2.35 behind the row), plugs lying over the board
for j, x in (("J2", -6.35), ("J3", 6.35)):
    r("fixed", "arm plugs at the +Y edge, mouths -Y", "owner 2026-12-04", ref=j, xy=[x, Y1 - 2.4], rot=0.0,
      hold="mechanical")
    PLUG_IN.append((j, x, Y1 - 2.4, 12.0))        # the clamp's parts start 12.1 from these two mouths
LOW = sorted(k for k, q in parts.items() if "0402" in q["fpid"]) + ["U%d" % k for k in range(11, 21)]
for j, x, y, reach in PLUG_IN:
    r("keepout", "%s's plug comes in over this strip (to %.2f in front of the mouth, its body at board level): "
      "only 0402 parts and the drivers" % (j, reach), "DORABO DB2EK drawing 2023.07.05 (13.15 long, 5.85 of it in the header)",
      poly=[[x - 5.68, y - 8.9 - reach], [x + 5.68, y - 8.9 - reach], [x + 5.68, y - 8.9 - 7.3], [x - 5.68, y - 8.9 - 7.3]],
      **{"except": LOW + [j]})
# lettering strips the silk needs clear of parts (elec/connector_board.py _silk_fixed)
for why, (xa, xb), (ya, yb) in (("arm plugs' names and way numbers, past the plugs' wire faces", (-12.5, 12.5), (27.6, 30.9)),
                                ("FOOT LED and the light plugs' way numbers behind J5's pins", (-28.2, -20.6), (27.0, 31.75)),
                                ("FRET LED behind J4's way 1", (-49.7, -46.9), (27.3, 34.5)),
                                ("the three plug keys at the +X edge", (37.5, 49.7), (-46.0, 13.5))):
    r("keepout", "silk: " + why, "bronner", poly=[[xa, ya], [xb, ya], [xb, yb], [xa, yb]])
r("in_region", "the buck with the other switching and power parts, off the crystal", "TI SNVSA24 layout",
  refs=["U2"], region="back")
# ---------------------------------------------------------------- electrical
for ref, tgt, mm, why in (
        ("C22", "U1.7", 4.0, "NRST filter at the pin"),
        ("Q4", "U1.7", 10.0, "reset strobe at NRST"), ("D8", "Q4", 6.0, "reset strobe"),
        ("R20", "Q4", 5.0, ""), ("C31", "Q4", 4.0, ""), ("R18", "D8", 5.0, ""), ("R19", "D8", 5.0, ""),
        ("U4", "U1", 16.0, "transceiver by the MCU's CAN pins"), ("U5", "U4", 8.0, "pair switch at the transceiver"),
        ("R4", "U5", 4.0, "terminator on the switch's 2D port"), ("Q3", "U4", 6.0, "transceiver supply switch"),
        ("U6", "U5", 10.0, "BOOT0 detector at the pair"), ("D6", "U5", 6.0, "pair clamp"), ("D7", "U5", 6.0, "pair clamp"),
        ("R13", "U6", 4.0, ""), ("R14", "U6", 4.0, ""), ("R15", "U6", 4.0, ""), ("R16", "U6", 4.0, ""),
        ("R17", "U1.44", 6.0, "BOOT0 pull-up"), ("R3", "U4.8", 4.0, ""), ("R11", "Q3", 4.0, ""), ("R12", "U5", 4.0, ""),
        ("C2", "J2", 6.0, "arm bulk"), ("C3", "J3", 6.0, "arm bulk"),
        ("D2", "J2", 6.0, "arm clamp"), ("D3", "J2", 6.0, "arm clamp"), ("D4", "J3", 6.0, "arm clamp"), ("D5", "J3", 6.0, "arm clamp"),
        ("C4", "J4", 8.0, "lighting bulk at the LED plugs"),
        ("R21", "J4", 10.0, "clock pull-down"), ("R22", "J5", 10.0, "clock pull-down"),
        ("R25", "R26", 4.0, "VM sense divider"), ("R26", "U1.14", 6.0, "VM sense at PA4"), ("C32", "U1.14", 5.0, ""),
        ("R23", "U1.41", 8.0, "ENN pull-up"), ("R24", "U1.15", 8.0, "DIAG pull-down"),
        ("R41", "U1.12", 6.0, "UART series at the MCU"), ("R42", "U1.30", 6.0, ""), ("R43", "U1.21", 6.0, ""),
        ("R44", "U1.12", 6.0, "UART pull-up"), ("R45", "U1.30", 6.0, ""), ("R46", "U1.21", 6.0, ""),
        ("U3", "Q1", 10.0, "clamp reference at its switch"), ("Q5", "U3", 5.0, "cascode at the reference"),
        ("R31", "U3", 4.0, ""), ("R32", "U3", 4.0, ""), ("R33", "U3", 5.0, ""), ("R34", "Q1", 5.0, ""),
        ("R35", "Q1", 6.0, ""), ("R40", "Q5", 4.0, ""), ("R47", "Q5", 4.0, ""),
        ("C1", "J1", 9.0, "ribbon bulk at J1"), ("C29", "U5", 3.0, "switch decoupling"),
        ("C28", "U4.3", 4.0, "transceiver decoupling"),
        ("C27", "U1", 4.0, "MCU bulk"),
        ("Q1", "C6", 14.0, "clamp at the bulk")):
    r("near", why, GEN, ref=ref, target=tgt, max_mm=mm, hard=False)
for i in range(5):
    r("near", "DIAG diode between its two drivers", GEN, ref="D%d" % (11 + i), target="U%d" % (11 + 2 * i),
      max_mm=14.0, hard=False)
for t in ("TP1", "TP2", "TP3", "TP4", "TP5"):
    r("near", "debug pads by the MCU", GEN, ref=t, target="U1", max_mm=22.0, hard=False)
    r("access", "probe pad: 0.75 clear all round (A33)", GEN, ref=t, tool_d=2.9, side="top", hard=True)
r("tight", "buck switch node and bootstrap", "TI SNVSA24 layout", hard=False, nets=["BUCK_SW", "BUCK_CB"],
  max_mm=8.0, weight=10.0)
r("tight", "buck feedback", "TI SNVSA24 layout", hard=False, nets=["BUCK_FB"], max_mm=5.0, weight=10.0)
r("tight", "crystal legs", "CH32V203 datasheet", hard=False, nets=["OSC_IN", "OSC_OUT"], max_mm=6.0, weight=5.0)
r("tight", "clamp reference node", "TL431: a high-impedance node", hard=False, nets=["CLAMP_REF"], max_mm=6.0, weight=5.0)
for c in pi.auto_decaps(parts, notes, pi.read_values(stem + ".net"), cells=R,
                        descriptions=pi.read_descriptions(stem + ".net")):
    c.pop("_now", None)
    if c.get("cap") in ("C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8"):
        continue
    if any(x.get("kind") == "near" and x.get("ref") == c.get("cap") for x in R):
        continue
    R.append(c)

# No hand copper: the +24V via pairs at the bulk capacitors (C1.1, C5.1, C6.1, Q1.3, U3) are joined by
# power_vias itself since cadkit b76f20f (2026-12-04); the five 1.5 mm patches drawn by hand on run cb21
# are gone, and the power gate reads 0 FAIL without them.
json.dump(R, open(os.path.join(HERE, "intent.json"), "w"), indent=1)
print(len(R), "rules")
