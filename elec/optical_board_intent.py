"""Optical board R2: the placement intent (cadkit pcbflow PLACEMENT.md).

    python3.12 elec/optical_board_intent.py <dir>     # reads <dir>/optical_board.{parts,board}.json,
                                                    # writes <dir>/intent.json

Frame: board centre origin, +X = instrument +X, +Y = instrument +Y. The sensor row runs along Y
(notes sensor_x); string 1 is at +Y.

THE NARROW BOARD (owner 2026-12-02 evening, see elec/optical_board.py BOARD_X): 16.26 wide, parts on
both faces, every one of them seated by the table elec/optical_board_placement.json
(ref -> x, y, rot, side). The table is the placement: nothing here is placed free, because the board's
copper (elec/optical_board_prelaid.json) is drawn on it. tools/prelay/narrow_place.py wrote the table
and holds the column plan; in short, x from the sensor line (s):
  underside  s -5.4..-2.7  the amplifiers, one per string, pin rows along Y
             s -2.3..-0.7  drain gate resistors, amplifier bypass
             s  0          the emitters (plated holes), leads along Y
             s  2.0..7.5   the converters (one per two strings) with their capacitors, the expander
                           (nothing underneath +X of s 7.5: the board lies on the endplate there)
  top        s -4.4        probe pads, under the lid's -X wall side
             s -3.3..-2.3  feedback resistor and capacitor beside the photodiode's own lands
             s -1.75..2.25 the photodiodes
             s  3.8..7.6   sunlight drain: resistor, transistor, gate parts
             s  6.1..8.4   emitter switches;  s 9.1 ballasts and pull-downs (over the endplate)
  +Y end     regulators, reference, DAC on top; the ribbon header underneath (lead 2026-12-01)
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
GEN, TABLE = "elec/optical_board.py", "elec/optical_board_placement.json"
R = []


def r(kind, why, src, hard=True, **kw):
    R.append(dict(kind=kind, why=why, src=src, hard=hard, **kw))


r("outline", "every part on the laminate", "notes outline_mm")
table = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "optical_board_placement.json")))
assert set(table) == set(parts), ("placement table and netlist differ", sorted(set(table) ^ set(parts))[:12])
# the parts whose place is the instrument's, not the layout's: emitters and photodiodes on their string,
# the ribbon header where the lead put it
PHYSICAL = ("D", "PD", "J")
# capacitors the flow's own bypass rule would otherwise pull off their seat (it releases a "snapshot" hold for a
# hard rule): the pre-laid copper is drawn to these seats. C14 is the expander's bypass, 5 mm from its pin by
# choice (tools/prelay/narrow_place.py says why); C8 / C9 are the analog rail's bulk at the +Y end.
COPPER_HELD = ("C14", "C8", "C9")
for ref, (x, y, rot, side) in sorted(table.items()):
    if side == "B":
        r("side", "underneath: the table's face for it", TABLE, ref=ref, side="B")
    phys = ref.rstrip("0123456789AB") in PHYSICAL
    r("fixed", "on its string / at the ribbon" if phys else "seated by the table the copper is drawn on", TABLE,
      ref=ref, xy=[x, y], rot=rot, hold="physical" if phys or ref in COPPER_HELD else "snapshot")
r("tight", "emitter rail feedback node", "AP7361C: a high-impedance node", hard=False, nets=["LED_ADJ"],
  max_mm=6.0, weight=5.0)
r("tight", "MID divider node", GEN, hard=False, nets=["MID_RAW"], max_mm=6.0, weight=5.0)
for t in [x for x in parts if x.startswith("TP")]:
    r("access", "probe pad: 0.75 clear all round", GEN, ref=t, tool_d=2.5, side="top", hard=True)
for c in pi.auto_decaps(parts, notes, pi.read_values(stem + ".net"), cells=R,
                        descriptions=pi.read_descriptions(stem + ".net")):
    c.pop("_now", None)
    if any(x.get("kind") in ("near", "fixed") and x.get("ref") == c.get("cap") for x in R):
        continue
    R.append(c)

json.dump(R, open(os.path.join(HERE, "intent.json"), "w"), indent=1)
print(len(R), "rules;", sum(1 for v in table.values() if v[3] == "B"), "parts underneath")
