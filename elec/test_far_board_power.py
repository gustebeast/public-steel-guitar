"""Connector board and lever board: where power can and cannot go, walked on the ROUTED boards
that are ordered (elec/kept/connector_board.kicad_pcb, lever_sensor.kicad_pcb). The brain's own
walk is elec/test_brain_power_states.py; the rules for what carries power are the same.

    python3.12 elec/test_far_board_power.py [<connector.kicad_pcb> [<lever.kicad_pcb>]]

CONNECTOR BOARD (four rails come in on the ribbon: motors' 24 V, lights' 24 V, two arms' 5 V)
  0  the four rails stay apart: none reaches another, in either direction
  1  the motors' 24 V feeds all ten drivers and the board's own 3.3 V (one converter, dead without
     it); nothing else can power the 3.3 V -- not the bus pair, not an arm
  2  the lights' 24 V and the arms' 5 V only pass through to their plugs: nothing on this board
     draws from them, so a short here cannot hide behind the brain's fuse or switch
  3  the over-voltage clamp sits straight across the motors' 24 V: one FET, held off by a resistor
     to its source, into resistors to ground; the supply meter's divider stays under 3.3 V at 30 V
LEVER BOARD (5 V in on J1, on to the next board on J2)
  4  J1's 5 V makes the 3.3 V through one regulator; the next board's 5 V is dead until Q1 is on
  5  a reversed supply at J1 meets a diode across the plug (cathode on 5 V)
  6  FED AT J2 INSTEAD (lead in the wrong plug): the board still runs, through Q1's body diode,
     and J1 is then live without a switch -- stated, not a fault of the copper
  7  the sensor and the MCU are on the 3.3 V; the transceiver's supply is behind its own switch
Exit 0 = PASS.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]
GROUNDS = ("GND",)
FAILS = []


def load(path):
    """{(ref, pad): net}, {ref: value} from the board file."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    pin, val = {}, {}
    for blk in text.split("\n\t(footprint ")[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)"', blk)
        if not ref:
            continue
        ref = ref.group(1)
        v = re.search(r'\(property "Value" "([^"]*)"', blk)
        val[ref] = v.group(1) if v else ""
        for pad in blk.split("\n\t\t(pad ")[1:]:
            num = re.match(r'"([^"]*)"', pad)
            net = re.search(r'\(net (?:\d+ )?"([^"]*)"\)', pad)
            if num and net and num.group(1):
                pin[(ref, num.group(1))] = net.group(1)
    return pin, val


def check(ok, what):
    if not ok:
        FAILS.append(what)
    print("  %s  %s" % ("ok  " if ok else "FAIL", what))


class Board:
    # converters and regulators, in pad -> out pad
    CONV = {"LMR16006": (5, 6), "AP2112K": (1, 5)}

    def __init__(self, path):
        self.pin, self.val = load(path)
        self.edges = []                                    # (from, to, ref, switch or None)
        for r, v in self.val.items():
            two = (r, "1") in self.pin and (r, "2") in self.pin
            if re.match(r"(F|L|FB|NT)\d+$", r) and two:
                self.edge(self.net(r, 1), self.net(r, 2), r, both=True)
            elif re.match(r"R\d+$", r) and two and self.ohms(r) is not None and self.ohms(r) <= 10:
                self.edge(self.net(r, 1), self.net(r, 2), r, both=True)
            elif v.startswith("AO3401") or v.startswith("SQD50P06"):       # P-FETs
                s, d = (self.net(r, 2), self.net(r, 3)) if v.startswith("AO") else (self.net(r, 3), self.net(r, 2))
                self.edge(s, d, r, sw=r)
                self.edge(d, s, r)                         # body diode
            for pre, (a, b) in self.CONV.items():
                if v.startswith(pre):
                    self.edge(self.net(r, a), self.net(r, b), r)

    def edge(self, a, b, ref, sw=None, both=False):
        if a in GROUNDS or b in GROUNDS or a.startswith("?") or b.startswith("?"):
            return
        self.edges.append((a, b, ref, sw))
        if both:
            self.edges.append((b, a, ref, sw))

    def net(self, ref, pad):
        return self.pin.get((ref, str(pad)), "?%s.%s" % (ref, pad))

    def on(self, name):
        return sorted("%s.%s" % k for k, v in self.pin.items() if v == name)

    def parts(self, name, but="C"):
        return sorted({r for (r, p), n in self.pin.items() if n == name and not re.match(r"(%s)\d" % but, r)})

    def refs(self, prefix):
        return sorted(r for r, v in self.val.items() if v.startswith(prefix))

    def ohms(self, ref):
        m = re.match(r"(?:CRCW2512)?([\d.]+)\s*(mR|R|k|M)", self.val.get(ref, ""))
        return float(m.group(1)) * {"mR": 1e-3, "R": 1, "k": 1e3, "M": 1e6}[m.group(2)] if m else None

    def reach(self, sources, closed=(), without=()):
        live, todo = set(), list(sources)
        while todo:
            n = todo.pop()
            if n in live:
                continue
            live.add(n)
            for a, b, ref, sw in self.edges:
                if a == n and ref not in without and (sw is None or sw in closed):
                    todo.append(b)
        return live

    def switches(self):
        return {sw for a, b, ref, sw in self.edges if sw}


sys.path.insert(0, HERE)
from harness import CONN_RIBBON                                              # noqa: E402

CN = Board(ARGS[0] if ARGS else os.path.join(HERE, "kept", "connector_board.kicad_pcb"))
LV = Board(ARGS[1] if len(ARGS) > 1 else os.path.join(HERE, "kept", "lever_sensor.kicad_pcb"))

print("CONNECTOR BOARD")
RAIL = {}
for name in ("V24", "V24L", "V5_PED", "V5_LEV"):
    nets = {CN.net("J1", w + 1) for w, n in enumerate(CONN_RIBBON) if n == name}
    RAIL[name] = sorted(nets)[0] if len(nets) == 1 else "?"
ALLSW = CN.switches()
print("0  the four rails")
check("?" not in RAIL.values() and len(set(RAIL.values())) == 4, "each ribbon rail's ways share one net: %s" % RAIL)
for name, src in RAIL.items():
    hit = [o for o, n in RAIL.items() if o != name and n in CN.reach([src], closed=ALLSW)]
    check(not hit, "%s (%s), every switch on: reaches no other rail (%s)" % (name, src, hit))

print("1  the motors' 24 V")
v24 = RAIL["V24"]
live = CN.reach([v24])
drv = CN.refs("TMC2209")
check(len(drv) == 10 and all(CN.net(u, 22) == v24 == CN.net(u, 28) for u in drv), "all ten drivers' supply pads are on it")
buck = CN.refs("LMR16006")
mcu = CN.refs("CH32V203")[0]
v33 = CN.net(mcu, 1)
check(len(buck) == 1 and v33 in live and v33 not in CN.reach([v24], without=buck),
      "%s (the MCU's supply) comes from it through %s and is dead without it" % (v33, buck))
others = [RAIL[k] for k in ("V24L", "V5_PED", "V5_LEV")] + ["CANA_H", "CANA_L", "USB_DP", "USB_DM"]
check(not [n for n in others if v33 in CN.reach([n], closed=ALLSW)],
      "nothing else can feed %s: not the other rails, not the bus pair" % v33)
check(all(CN.net(u, 15) == v33 for u in drv), "the drivers' logic supply is the same %s" % v33)

print("2  the pass-through rails")
for name, plugs in (("V24L", ("J4", "J5")), ("V5_PED", ("J2",)), ("V5_LEV", ("J3",))):
    n = RAIL[name]
    users = CN.parts(n, but="C")
    check(sorted(users) == sorted(("J1",) + plugs) and all(CN.net(j, 1) == n for j in plugs),
          "%s (%s): on the ribbon and way 1 of %s only, capacitors aside (%s)" % (name, n, " / ".join(plugs), users))

print("3  the clamp and the meter")
q = [r for r in CN.refs("SQD50P06") if CN.net(r, 3) == v24]
gate = CN.net(q[0], 1) if q else "?"
hold = [r for r in CN.parts(gate) if r[0] == "R" and {CN.net(r, 1), CN.net(r, 2)} == {gate, v24}]
dump = CN.net(q[0], 2) if q else "?"
res = sorted(r for r in CN.val if r[0] == "R" and CN.val[r].startswith("CRCW2512"))
mid = {CN.net(r, 1) for r in res} | {CN.net(r, 2) for r in res}
check(len(q) == 1 and hold and len(res) == 4 and mid == {dump, "GND", CN.net(res[0], 2)} and CN.parts(dump) == sorted(q + res[:2]),
      "%s from %s into %s (two pairs in series, 10 ohm) to ground; gate held off by %s" % (q, v24, res, hold))
tl = CN.refs("TL431")
check(len(tl) == 1 and CN.net(tl[0], 3) == "GND" and any({CN.net(r, 1), CN.net(r, 2)} == {v24, CN.net(tl[0], 2)} for r in CN.val if r[0] == "R"),
      "the clamp's reference %s reads the same 24 V through its own divider" % tl)
sense = [n for n in set(CN.pin.values()) if n == "VM_SENSE"]
up = [r for r in CN.parts("VM_SENSE") if r[0] == "R" and v24 in (CN.net(r, 1), CN.net(r, 2))]
dn = [r for r in CN.parts("VM_SENSE") if r[0] == "R" and "GND" in (CN.net(r, 1), CN.net(r, 2))]
at30 = 30.0 * CN.ohms(dn[0]) / (CN.ohms(dn[0]) + CN.ohms(up[0])) if up and dn else 99
check(sense and at30 < 3.3 and any(e.startswith(mcu + ".") for e in CN.on("VM_SENSE")),
      "the MCU's supply meter reads %.2f V at 30 V on the rail (under 3.3)" % at30)

print("LEVER BOARD")
vin, vout = LV.net("J1", 1), LV.net("J2", 1)
ldo = LV.refs("AP2112K")
lm = LV.refs("CH32V203")[0]
l33 = LV.net(lm, 1)
q1 = [r for r in LV.refs("AO3401") if LV.net(r, 3) == vout]
print("4  fed at J1")
live = LV.reach([vin])
check(len(ldo) == 1 and l33 in live and l33 not in LV.reach([vin], without=ldo),
      "%s makes %s from J1's 5 V (through %s), and nothing else does" % (ldo, l33, [r for r in LV.val if r[0] == "R" and LV.ohms(r) and LV.ohms(r) <= 10]))
check(len(q1) == 1 and vout not in live and vout in LV.reach([vin], closed=q1) and LV.net(q1[0], 2) == vin,
      "J2's 5 V is dead until %s is on, and comes straight from J1's" % q1)
check(not [n for n in ("CAN_H", "CAN_L") if l33 in LV.reach([n], closed=LV.switches())],
      "the bus pair cannot power the board")

print("5  a reversed supply")
d = [r for r in LV.refs("B5819") if LV.net(r, 1) == vin and LV.net(r, 2) == LV.net("J1", 2)]
check(len(d) == 1 and LV.net("J1", 2) == "GND", "%s across J1: cathode on the 5 V way, anode on the ground way" % d)

print("6  fed at J2 instead")
back = LV.reach([vout])
check(vin in back and l33 in back,
      "NOTE: a board fed at J2 runs (%s's body diode, about 0.6 V lower) and passes 5 V on to J1 unswitched" % q1)

print("7  what is on the 3.3 V")
sens = LV.refs("TLE5012")
xc = LV.refs("TCAN3413")
q3 = [r for r in LV.refs("AO3401") if LV.net(r, 3) == LV.net(xc[0], 3)]
check(len(sens) == 1 and LV.net(sens[0], 6) == l33 and len(q3) == 1 and LV.net(q3[0], 2) == l33
      and LV.net(xc[0], 3) not in LV.reach([vin]) and LV.net(xc[0], 3) in LV.reach([vin], closed=q3),
      "sensor %s on %s; transceiver %s behind %s, off until the firmware turns it on" % (sens, l33, xc, q3))

print("PASS" if not FAILS else "FAIL: %d" % len(FAILS))
sys.exit(1 if FAILS else 0)
