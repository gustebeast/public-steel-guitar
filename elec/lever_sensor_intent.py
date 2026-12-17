"""Lever sensor board: the placement intent (cadkit pcbflow PLACEMENT.md).

    python3.12 elec/lever_sensor_intent.py <dir>     # reads <dir>/lever_sensor.{parts,board}.json,
                                                   # writes <dir>/intent.json

Frame: board centre origin, +Y up, 66.0 x 16.9. The sensor is on the axle (notes chip_on_axle_xy).
x runs to the RIGHT seen from the part face, which is lever -X (the generator's HANDEDNESS note): the
sensor is at the left end. The two terminals lie back to back at the right end (owner 2026-12-08):
J1's mouth on the board's end, J2's toward the sensor with its plug lying on the board. Every part
lives in one field between the sensor end and J2's plug; under that plug there is only flat copper,
the four debug pads.
"""
import json
import os
import sys

HERE = os.path.abspath(sys.argv[1])
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "cadkit", "pcbflow"))
import place_intent as pi  # noqa: E402

stem = os.path.join(HERE, "lever_sensor")
parts = json.load(open(stem + ".parts.json"))["parts"]
notes = json.load(open(stem + ".board.json"))
W, L = notes["outline_mm"]
HAVE = {(q.get("ref") if isinstance(q, dict) else q) for q in parts}
X1, Y1 = W / 2.0, L / 2.0
GEN, BR = "elec/lever_sensor.py", "branner 2026-12-03 (src/lever_v2.py, agent/branner-lever)"
R = []


def r(kind, why, src, hard=True, **kw):
    R.append(dict(kind=kind, why=why, src=src, hard=hard, **kw))


r("outline", "every part on the laminate; J1's mouth is ON the far end and its plug past it; the bottom row of "
  "debug pads stands 0.9 from the edge, so their probe circles (not their copper) cross it", BR,
  **{"except": ["J1", "J2", "TP3", "TP4"]})
for xa, ya, xb, yb in notes["keep_clear"]:
    r("keepout", "a clip's lip or an end stop lands here: no part under it", BR,
      poly=[[xa, ya], [xb, ya], [xb, yb], [xa, yb]])

FX = notes["fixed_chip"]
r("fixed", "the sensing point on the axle axis", "TLE5012B rev 2.0 figure 6-2", ref="U4", xy=FX["U4"][:2],
  rot=FX["U4"][2], hold="mechanical")
for j in ("J1", "J2"):
    r("fixed", "terminal, back to back with the other along the board's length, its tails in the housing's pockets", BR,
      ref=j, xy=FX[j][:2], rot=FX[j][2], hold="mechanical")

# ---------------------------------------------------------------- floorplan
_f = [[-X1 + 0.5, -Y1], [notes["field_x1"] - 0.3, -Y1], [notes["field_x1"] - 0.3, Y1], [-X1 + 0.5, Y1]]
REG = {"sensor": _f, "supply": _f}      # one field since 2026-12-08: the axle end to J2's plug run
TPS = [x for x in ("TP1", "TP2", "TP3", "TP4") if x in HAVE]
_r0, _r1 = notes["run_x"]
RUN = [[_r0, -Y1], [_r1, -Y1], [_r1, Y1], [_r0, Y1]]
# the terminals' courtyards are their bodies alone (the footprint's, since 2026-12-08); J2's mated plug lies on
# the board in front of its mouth, so that strip takes no part -- but flat copper is fine under a plug, and the
# debug pads go there (owner 2026-12-08: the pads are not to cost board length). Probed with J2's plug out.
r("keepout", "J2's mated plug lies over this strip (7.3 past the open face): no part under it, bare pads only",
  "DORABO DB2EK drawing 2023.07.05 (13.15 long, 5.85 of it in the header)", poly=RUN, **{"except": TPS + ["J2"]})
# THE WAY IN (owner 2026-12-08: "One of them it seems like the male connector would be blocked by a component").
# The strip above is the plug SEATED. Going in, the plug starts 5.85 further back (the length of its nose) with its
# body at board level, and its nose lets it tilt only a few degrees once it has entered: about 1 mm of lift at the
# back. So for 5.85 behind the seated plug, under the plug's width (4 x 2.54 + 0.6 = 10.76, and 0.3 a side), only
# the low parts stay: 0402 (0.55 at most) and the UQFN (0.55). The first board had U2, an SO-8 1.75 tall, 0.5
# behind the seated plug and under its middle.
STROKE, _PW = 5.85, 10.76 / 2.0 + 0.3
# 2026-12-08 night (owner: go to 66 mm): NOTHING stays. Three 0402 parts stood right behind the seated plug, where a
# plug can tilt least (0.36 mm of socket play to clear them, against 0.2 or less anywhere else); the board is 66 long
# so the strip is empty.
LOW = []
r("keepout", "J2's plug comes in over this strip (5.85 behind the seated plug, under its width): no part at all", "DORABO DB2EK drawing 2023.07.05 (13.15 long, 5.85 of it in the header; 10.5 tall against the "
  "header's 8.1, so its body is at board level)",
  poly=[[_r0 - STROKE, -_PW], [_r0, -_PW], [_r0, _PW], [_r0 - STROKE, _PW]], **{"except": LOW + TPS + ["J2"]})
REG["run"] =[[_r0, -Y1], [_r1, -Y1], [_r1, -0.4], [_r0, -0.4]]      # the pads in its lower part: the plugs' key is lettered above
for n, p in REG.items():
    r("region", "floorplan field", "hand", name=n, poly=p, exclusive=False)
r("in_region", "the supply, the downstream switch and the transceiver, where J1 is: off the sensor, "
  "the linear regulator's heat with them", GEN,
  refs=["U1", "R8", "C1", "Q1", "R9", "Q2", "R10", "C3", "D4", "U2", "U6"], region="supply")
# two by two in the strip's lower half, a label's height between the rows (the placer seated three and shut the
# fourth out, 2026-12-08)
for _t in TPS:
    r("fixed", "debug pad under J2's plug, 2 x 2, its word under it", GEN, ref=_t, xy=notes["tp_xy"][_t], rot=0.0, hold="physical")
r("in_region", "the MCU, its crystal, the pair switch and the BOOT0 detector: round the sensor, on the far side of the plugs from the supply", GEN,
  refs=["U4", "U3", "Y1", "U5", "D2", "D3", "Q3", "C16"], region="sensor")

# ---------------------------------------------------------------- electrical
# THE MCU'S ONE SEAT. The field between J2's courtyard and the sensor's is 13.8 wide; the MCU
# with its crystal beside pins 5 / 6 is 13.8 x 10.3, so it stands on end: turned 90, the crystal
# side down. Since the board was mirrored that puts SPI1 (14-17) toward the terminals and the bus
# pins (39-46) toward the sensor, the wrong way round for both; turned 270 (crystal up, MCU at the
# bottom) points them right and leaves no room for the pair switch (lv24..lv29). The router carries
# the difference on four layers: SPI at 3 MHz and a full-speed pair, each some 12 mm longer. 0.45 off
# the sensor's courtyard (1.0 between lands, A34), which leaves a 3.0 mm column at the terminals for the pair switch.
U4X = FX["U4"][0]
r("fixed", "the only turn and seat the MCU and its crystal have in this field", "hand, from the courtyards (13.8 mm between J2 and U4)",
  ref="U3", xy=[U4X + 2.70 + 5.145 + 0.30, Y1 - 5.145 - 0.15], rot=90.0, hold="physical")   # the SO-8's courtyard is 2.70 a side turned 270; 0.30 between courtyards is 1.03 between lands
# anchor frame: U3 at rot 0, pins 5 / 6 on the -X side at y +0.75 / +0.25. Y1 turned 270: pad 1
# (OSC_IN) far-upper, pad 3 (OSC_OUT) near-lower; C5 above pad 1, C6 below pad 3
r("group", "crystal and its loads at OSC_IN / OSC_OUT", "CH32V203 datasheet + hand (the connector "
  "board's cell with C5 moved over the crystal: 2 mm narrower)",
  anchor="U3", members={"Y1": [-6.9, 0.6, 270.0], "C5": [-7.75, 3.65, 90.0], "C6": [-6.05, -2.45, 270.0]})
# the sensor's bypass across its VDD and GND pins (6 and 7, at x +2.475, y -0.635 / +0.635 in
# U4's frame), 1.0 off the lands
r("group", "sensor bypass across VDD / GND, 1.0 mm off the lands (A34)", "TLE5012B rev 2.0 chapter 3 + JLC spacing",
  anchor="U4", members={"C11": [4.80, 0.0, 90.0]})
for ref, tgt, mm, why in (
        ("C7", "U3.7", 4.0, "NRST filter at the pin"),
        ("U5", "U3", 10.0, "pair switch by the MCU's USB pins"),
        ("R3", "U2.8", 4.0, "STB pull-down"), ("C4", "U2.3", 3.0, "transceiver decoupling"), 
        ("C9", "U3.24", 3.5, "MCU VDD"), ("C8", "U3.36", 3.5, "MCU VDD"), ("C12", "U3.48", 3.5, "MCU VDD and VBAT (pins 48 and 1, one corner)"),
        ("C15", "U3.9", 3.5, "MCU VDDA"),
        ("Q3", "U3.40", 8.0, "transceiver supply switch at PB4"), ("R11", "Q3", 4.0, ""),
        ("R12", "U5", 4.0, "pair select default"), ("C13", "U5", 3.0, "switch decoupling"),
        ("R4", "U5", 4.0, "terminator on the switch's 2D port"), ("R18", "U5", 5.0, "OE default"),
        ("D2", "U5", 7.0, "pair clamp"), ("D3", "U5", 7.0, "pair clamp"),
        ("U6", "J1", 16.0, "BOOT0 detector at the pair, where it enters"), ("R13", "U6", 4.0, ""), ("R14", "U6", 4.0, ""),
        ("R15", "U6", 4.0, ""), ("R16", "U6", 4.0, ""), ("C14", "U6", 3.5, "comparator bypass"),
        ("R17", "U3.44", 6.0, "BOOT0 pull-up"),
        ("C10", "U4", 6.0, "sensor rail bulk"), ("R19", "U4.4", 4.0, "MOSI onto DATA at the pin"),
        ("R8", "U1.1", 5.0, "hot-plug damper at the regulator"), ("C1", "U1.1", 3.0, "regulator input"),
        ("C2", "U1.5", 3.0, "regulator output"), ("U2", "J1", 14.0, "transceiver at the bus"), ("R9", "Q1", 4.0, ""), ("Q2", "Q1", 6.0, "gate level shift"),
        ("R10", "Q2", 4.0, ""), ("C3", "J1.1", 12.0, "bus bypass"), ("D4", "J1.1", 14.0, "reverse clamp at the plug"), ("C16", "J2.1", 9.0, "downstream bypass at the 5 V way of the plug it feeds (A2); that way is J2's sensor-side end since the board was mirrored")):
    r("near", why, GEN, ref=ref, target=tgt, max_mm=mm, hard=False)
for t in TPS:
    r("access", "probe pad: 0.75 clear all round (A33)", GEN, ref=t, tool_d=2.6, side="top", hard=True)
r("thermal", "the regulator (0.1 W) off the sensor", GEN, ref="U1", others=["U4"], apart_mm=15.0, hard=False)
r("tight", "crystal legs", "CH32V203 datasheet", hard=False, nets=["OSC_IN", "OSC_OUT"], max_mm=6.0, weight=5.0)
for c in pi.auto_decaps(parts, notes, pi.read_values(stem + ".net"), cells=R,
                        descriptions=pi.read_descriptions(stem + ".net")):
    c.pop("_now", None)
    if any(x.get("kind") == "near" and x.get("ref") == c.get("cap") for x in R):
        continue
    R.append(c)

json.dump(R, open(os.path.join(HERE, "intent.json"), "w"), indent=1)
print(len(R), "rules")
