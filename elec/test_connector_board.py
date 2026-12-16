"""Connector board: the ten motor channels, the state it stands in with its MCU in reset, and the
ribbon to the brain, read off the ROUTED boards that are ordered (elec/kept/*.kicad_pcb).

    python3.12 elec/test_connector_board.py [<connector.kicad_pcb> [<brain.kicad_pcb>]]

  0  the ten channels are one channel ten times: every TMC2209 pin lands on the same net once the
     channel number is taken out, each driver has its own step, dir and fault line on its own MCU
     pin, its own two sense resistors of one value, its own charge-pump and 5 V capacitors
  1  each motor plug carries one coil on ways 1-2 and the other on ways 3-4, the same on all ten
  2  every driver on a UART line has its own address (the two strap pins), and each line reaches
     the MCU through a series resistor with a pull-up (one wire, both directions)
  3  with the MCU in reset or erased: drivers off (enable pulled high), the CAN transceiver
     unpowered, bus A's pair on the MCU's USB pins (the flashing state), the boot pin decided by
     the bus level alone; firmware turns the switch to the terminator and powers the transceiver
  4  the fault lines are diode-ORed onto one MCU pin with a pull-down
  5  the ribbon: way n on this board is way n on the brain and both are elec/harness.CONN_RIBBON;
     every field plug's ways are fed from the ribbon way of the same name
Exit 0 = PASS.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from harness import CONN_RIBBON                                              # noqa: E402

BOARD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "kept", "connector_board.kicad_pcb")
BRAIN = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "kept", "brain_board.kicad_pcb")


def load(path):
    """{(ref, pad): net}, {ref: value} from the board file."""
    text = open(path, encoding="utf-8").read()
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


PIN, VAL = load(BOARD)
FAILS = []


def net(ref, pad):
    return PIN.get((ref, str(pad)), "?%s.%s" % (ref, pad))


def on(name, but=()):
    return sorted("%s.%s" % k for k, v in PIN.items() if v == name and k[0] not in but)


def check(ok, what):
    if not ok:
        FAILS.append(what)
    print("  %s  %s" % ("ok  " if ok else "FAIL", what))


def pulled(name, rail):
    """Resistors from `name` to `rail`."""
    return sorted(r for (r, p), n in PIN.items() if n == name and r[0] == "R"
                  and {net(r, 1), net(r, 2)} == {name, rail})


DRV = sorted((r for r, v in VAL.items() if v.startswith("TMC2209")), key=lambda r: int(r[1:]))
CH = {u: i + 1 for i, u in enumerate(DRV)}                       # U11 -> 1 ... U20 -> 10
# TMC2209-LA pins (datasheet 2.1): 1 OB2, 2 ENN, 7 SPREAD, 8 5VOUT, 9 MS1_AD0, 10 MS2_AD1, 11 DIAG,
# 13 CLK, 14 PDN_UART, 15 VCC_IO, 16 STEP, 17 VREF, 19 DIR, 20 STDBY, 21 OA2, 22 / 28 VS, 23 BRA,
# 24 OA1, 26 OB1, 27 BRB
STRAPS, UART = ("9", "10"), "14"

print("0  ten channels alike")
check(len(DRV) == 10, "ten drivers: %s" % DRV)
shape = {}
for u in DRV:
    n = CH[u]
    pins = {p: v for (r, p), v in PIN.items() if r == u and p not in STRAPS + (UART,)}
    shape[u] = {p: re.sub(r"^M%d_" % n, "M_", re.sub(r"^(STEP|DIR|DIAG)%d$" % n, r"\1", v))
                for p, v in pins.items()}
odd = [u for u in DRV if shape[u] != shape[DRV[0]]]
check(not odd, "every driver pin on the same net as U11's, channel number aside (differ: %s)" % odd)
ref = shape[DRV[0]]
check(ref.get("2") == "DRV_ENN" and ref.get("16") == "STEP" and ref.get("19") == "DIR" and ref.get("11") == "DIAG"
      and ref.get("22") == ref.get("28") == "+24V" and ref.get("15") == "+3V3"
      and all(ref.get(p) == "GND" for p in ("3", "7", "13", "18", "20", "29")),
      "enable 2, step 16, dir 19, fault 11; supply 22 / 28 on +24V, logic 15 on +3V3; "
      "3 7 13 18 20 and the pad on GND (StealthChop, own clock, not in standby)")
mcu = {}
for u in DRV:
    n = CH[u]
    for sig in ("STEP", "DIR"):
        ends = on("%s%d" % (sig, n))
        ok = len(ends) == 2 and any(e.startswith("U1.") for e in ends) and any(e.startswith(u + ".") for e in ends)
        if not ok:
            check(False, "%s%d joins one MCU pin to %s only: %s" % (sig, n, u, ends))
        mcu["%s%d" % (sig, n)] = [e for e in ends if e.startswith("U1.")]
check(len({tuple(v) for v in mcu.values()}) == 20, "twenty step / dir lines on twenty MCU pins")
sense, caps = set(), set()
for u in DRV:
    n = CH[u]
    for br in ("BRA", "BRB"):
        ends = on("M%d_%s" % (n, br), but=(u,))
        r = ends[0].split(".")[0] if len(ends) == 1 else None
        ok = r and {net(r, 1), net(r, 2)} == {"M%d_%s" % (n, br), "GND"}
        sense.add(VAL.get(r) if ok else "bad %s %s" % (u, br))
    for nm, far in (("5V", "GND"), ("VCP", "+24V")):
        ends = on("M%d_%s" % (n, nm), but=(u,))
        c = ends[0].split(".")[0] if len(ends) == 1 else None
        caps.add((nm, VAL.get(c)) if c and {net(c, 1), net(c, 2)} == {"M%d_%s" % (n, nm), far} else ("bad", u, nm))
    ends = on("M%d_CPO" % n, but=(u,)) + on("M%d_CPI" % n, but=(u,))
    caps.add(("CP", VAL.get(ends[0].split(".")[0])) if len({e.split(".")[0] for e in ends}) == 1 and len(ends) == 2
             else ("bad", u, "CP"))
check(len(sense) == 1 and not list(sense)[0].startswith("bad"), "twenty sense resistors to GND, one value: %s" % sorted(sense))
check(len(caps) == 3, "each driver's own capacitors: %s" % sorted(caps))

print("1  the motor plugs")
want = (("21", "24"), ("26", "1"))                              # coil A (OA2, OA1), coil B (OB1, OB2)
bad = []
for u in DRV:
    j = "J%d" % (10 + CH[u])
    got = tuple(net(j, w) for w in (1, 2, 3, 4))
    if got != tuple(net(u, p) for p in want[0] + want[1]) or len(set(got)) != 4 or VAL.get(j) != VAL.get("J11"):
        bad.append(j)
    for w in got:
        if len(on(w)) != 2:
            bad.append("%s (%s)" % (w, on(w)))
check(not bad, "J11-J20: ways 1-2 one coil (driver pins 21, 24), ways 3-4 the other (26, 1), nothing else on them %s" % bad)

print("2  the driver UART lines")
lines = {}
for u in DRV:
    lines.setdefault(net(u, UART), []).append((net(u, 9), net(u, 10)))
for line, addrs in sorted(lines.items()):
    ser = [r for (r, p), n in PIN.items() if n == line and r[0] == "R"]
    tx = [x for x in (net(r, 1) if net(r, 2) == line else net(r, 2) for r in ser)]
    check(len(set(addrs)) == len(addrs) and all(set(a) <= {"GND", "+3V3"} for a in addrs) and len(addrs) <= 4,
          "%s: %d drivers, each its own strap pair" % (line, len(addrs)))
    check(len(ser) == 1 and len(tx) == 1 and any(e.startswith("U1.") for e in on(tx[0])) and pulled(tx[0], "+3V3"),
          "%s: through %s to the MCU (%s), pulled up by %s" % (line, ser, on(tx[0]) if tx else "?", pulled(tx[0], "+3V3") if tx else "?"))
check(sum(len(a) for a in lines.values()) == 10 and len(lines) == 3, "three lines carry all ten")

print("3  the state with the MCU in reset")
check(pulled("DRV_ENN", "+3V3") and len(on("DRV_ENN", but=("U1",) + tuple(DRV))) == 1,
      "drivers off: DRV_ENN pulled high by %s, on all ten, nothing else drives it" % pulled("DRV_ENN", "+3V3"))
en = net("U1", 40)
q = [r for (r, p), n in PIN.items() if n == en and r[0] == "Q"]
check(len(q) == 1 and "AO3401" in VAL.get(q[0], "") and net(q[0], 2) == "+3V3" and net(q[0], 3) == net("U4", 3)
      and pulled(en, "+3V3"),
      "the transceiver's supply switch %s is a P-FET with its gate pulled HIGH by %s: off in reset" % (q, pulled(en, "+3V3")))
sel = net("U5", 9)                      # TS3USB221A (TI SCDS277C 8.4): S low D = 1D (pins 1, 2), S high D = 2D (3, 4)
check(pulled(sel, "GND") and net("U5", 6) == "GND" and any(e.startswith("U1.") for e in on(sel))
      and (net("U5", 8), net("U5", 7)) == (net("J1", 3), net("J1", 4))
      and (net("U5", 1), net("U5", 2)) == (net("U1", 43), net("U1", 42)),
      "the bus switch's select is pulled low by %s: bus A's pair sits on the MCU's USB pins, H on D+ "
      "(U1.43), L on D- (U1.42): the flashing state" % pulled(sel, "GND"))
check({net("U5", 3), net("U5", 4)} == {net("R4", 1), net("R4", 2)} and "120R" in VAL.get("R4", "")
      and len(on(net("R4", 1))) == 2 and len(on(net("R4", 2))) == 2,
      "select high puts the 120 ohm terminator R4 across the pair and takes the USB pins off it")
check(net("U6", 4) == net("U1", 44) and pulled(net("U6", 4), "+3V3") and len(on(net("U6", 4))) == 3,
      "the boot pin is the comparator's output with a pull-up, and the MCU cannot drive it")

print("4  the fault lines")
dio = sorted(r for r, v in VAL.items() if v == "BAV70" and net(r, 3) == net("U1", 15))
an = sorted(net(d, p) for d in dio for p in (1, 2))
check(an == sorted("DIAG%d" % i for i in range(1, 11)) and pulled(net("U1", 15), "GND"),
      "ten fault lines through %s onto U1.15, pulled down by %s" % (dio, pulled(net("U1", 15), "GND")))

print("5  the ribbon")
BP, BV = load(BRAIN)
here = [net("J1", w) for w in range(1, 31)]
there = [BP.get(("J240", str(w)), "?") for w in range(1, 31)]
rail = {"V24": ("+24V", "+24V_RIB"), "V24L": ("+24V_LED", "+24V_LED"), "V5_PED": ("+5V_PED", "+5V_BUSB_PED"),
        "V5_LEV": ("+5V_LEV", "+5V_BUSB_LEV")}
bad = [w + 1 for w, name in enumerate(CONN_RIBBON)
       if (here[w], there[w]) != rail.get(name, (name, name))]
check(not bad and VAL.get("J1") == BV.get("J240"),
      "30 ways: connector J1 = brain J240 = CONN_RIBBON, same header part (wrong ways: %s)" % bad)
plugs = {"J2": ("+5V_PED", "GND", "PED_H", "PED_L"), "J3": ("+5V_LEV", "GND", "LEV_H", "LEV_L"),
         "J4": ("+24V_LED", "GND", "SCK", "SDT"), "J5": ("+24V_LED", "GND", "SCK_FOOT", "SDT_FOOT")}
for j, ways in plugs.items():
    got = tuple(net(j, w) for w in (1, 2, 3, 4))
    check(got == ways and all(w in here for w in ways), "%s: %s, each from a ribbon way" % (j, " ".join(got)))
check({net("U4", 7), net("U4", 6)} == {"CANA_H", "CANA_L"} and net("U4", 7) == here[2],
      "bus A's pair reaches this board's own transceiver, H on H")

print("PASS" if not FAILS else "FAIL: %d" % len(FAILS))
sys.exit(1 if FAILS else 0)
