"""Brain board: where power can and cannot go, walked on the ROUTED board that is ordered
(elec/kept/brain_board.kicad_pcb).

    python3.12 elec/test_brain_power_states.py [<board.kicad_pcb>] [--table]

Power is walked from a source net through the board's own pads. What carries it:
  both ways   fuses, inductors, chokes, beads, net ties, resistors of 10 ohm or less
  one way     Schottky diodes (SS34), the ideal-diode FETs (source -> drain, never back), the
              boost's upper FET (its body diode), every converter and regulator (in -> out)
  by state    the port switches Q4 / Q5 and the main switch Q202 (P-FETs: source -> drain when on,
              drain -> source through the body diode always), the load switches and eFuses
Voltages are not modelled: this shows which rails CAN be live in a state, not what they measure.

  0  START: one charger on any one of the three sockets, every switch off, is enough to run the
     MCU (+3V3D) -- and reaches nothing behind the main switch
  1  NO BACK-FEED: with every switch on, a charger on one front port never reaches the other
     front port's socket; the service socket gets 5 V out only through its eFuse U36
  2  THE MAIN SWITCH: Q202 is the one way to the boost, the 24 V rails and the CM5; it needs
     BRAIN_EN high AND the power button's line, BRAIN_EN is pulled low, and flash mode holds it low
  3  ONE FEEDER PER RAIL: each rail that leaves the board, or feeds the CM5 or the audio side, dies
     when its one fuse / switch / converter is taken out
  4  THE METER: all of the load behind the main switch passes the INA226's shunt
  5  AT REST (MCU in reset or erased, not in flash mode): the two arms' 5 V and the audio side are
     on, so lever boards start and the pickup plays with no firmware; the optical board, the CM5,
     the UI board, the hub and everything behind the main switch are off; the service socket
     gives 5 V out only when its port chip sees a device. Flash mode forces the rest off too
  6  A 5 V ONLY SOURCE runs the MCU but not the CM5: the CM5's enable divider needs about 6.4 V
Exit 0 = PASS.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from harness import CONN_RIBBON                                              # noqa: E402
ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
BOARD = ARGS[0] if ARGS else os.path.join(HERE, "kept", "brain_board.kicad_pcb")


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
GROUNDS = ("GND", "AGND", "PA_GND_J", "PB_GND_J")


def net(ref, pad):
    return PIN.get((ref, str(pad)), "?%s.%s" % (ref, pad))


def on(name):
    return sorted("%s.%s" % k for k, v in PIN.items() if v == name)


def check(ok, what):
    if not ok:
        FAILS.append(what)
    print("  %s  %s" % ("ok  " if ok else "FAIL", what))


def ohms(ref):
    m = re.match(r"(?:FRC\d+F)?([\d.]+)\s*(mR|R|k|M)", VAL.get(ref, ""))
    return float(m.group(1)) * {"mR": 1e-3, "R": 1, "k": 1e3, "M": 1e6}[m.group(2)] if m else None


def refs(prefix):
    return sorted(r for r, v in VAL.items() if v.startswith(prefix))


# ── what carries power ─────────────────────────────────────────────────────────────────────
# (from, to, ref, switch): switch None = always, else the ref whose state decides
EDGES = []


def edge(a, b, ref, sw=None, both=False):
    if a.startswith("?") or b.startswith("?") or a in GROUNDS or b in GROUNDS:
        return
    EDGES.append((a, b, ref, sw))
    if both:
        EDGES.append((b, a, ref, sw))


for r in VAL:
    two = (r, "1") in PIN and (r, "2") in PIN
    if re.match(r"(F|L|FB|NT)\d+$", r) and two:
        edge(net(r, 1), net(r, 2), r, both=True)
    elif re.match(r"FL\d+$", r) and VAL[r].startswith("744273"):         # power choke: 1-4 the line, 2-3 the return
        edge(net(r, 1), net(r, 4), r, both=True)
    elif re.match(r"R\d+$", r) and two and ohms(r) is not None and ohms(r) <= 10:
        edge(net(r, 1), net(r, 2), r, both=True)
    elif re.match(r"D\d+$", r) and VAL[r].startswith("SS34"):            # pad 1 cathode, pad 2 anode
        edge(net(r, 2), net(r, 1), r)

MAIN = refs("SQD50P06")[0]
PFET = refs("DMP4015") + refs("SQD50P06")                  # the port switches and the main switch
for q in PFET:
    s, d = (net(q, 1), net(q, 5)) if VAL[q].startswith("DMP") else (net(q, 3), net(q, 2))
    edge(s, d, q, sw=q)
    edge(d, s, q)                                           # body diode
OR_FET = {}
for u in refs("LM74700"):                                   # 4 CATHODE, 6 ANODE, 5 GATE
    q = [x for x in refs("WSD40120") if net(x, 4) == net(u, 5)]
    if len(q) == 1 and net(q[0], 1) == net(u, 6) and net(q[0], 5) == net(u, 4):
        OR_FET[q[0]] = u
        edge(net(q[0], 1), net(q[0], 5), q[0])
BOOST = refs("LM5122")
for q in refs("WSD40120"):
    if q not in OR_FET and BOOST and net(q, 1) == net(BOOST[0], 18) and net(q, 4) == net(BOOST[0], 19):
        edge(net(q, 1), net(q, 5), q)                       # the upper FET's body diode: switch node -> 24 V
CONV = {"LMR33640": [(2, 8)], "AP2114H": [(3, 2)], "AP2112K": [(1, 5)], "LP2985": [(1, 5)], "B0509S": [(2, 4)]}
for pre, pairs in CONV.items():
    for u in refs(pre):
        for a, b in pairs:
            edge(net(u, a), net(u, b), u)
# switched: (in pad, out pad, enable pad)
SWITCHED = {"TPS2553": (1, 6, 3), "TPS22918": (1, 6, 3), "TPS259470": (5, 6, 1), "TPS552892": (7, 11, 1)}
ENABLE = {}
for pre, (a, b, en) in SWITCHED.items():
    for u in refs(pre):
        edge(net(u, a), net(u, b), u, sw=u)
        ENABLE[u] = net(u, en)
CM5_IN, CM5_OUT = net("J201", 77), net("J201", 78)          # the CM5 makes its own 3.3 V from its 5 V
edge(CM5_IN, CM5_OUT, "CM5", sw="CM5")
ALL_SW = set(PFET) | set(ENABLE) | {"CM5"}


def reach(sources, closed=(), without=()):
    live, todo = set(), list(sources)
    while todo:
        n = todo.pop()
        if n in live:
            continue
        live.add(n)
        for a, b, ref, sw in EDGES:
            if a == n and ref not in without and (sw is None or sw in closed):
                todo.append(b)
    return live


def volts(name, vin):
    """Nominal volts of a live net: the regulated rails by name, anything else is the source."""
    if "3V3" in name:
        return 3.3
    if re.search(r"(^|[_+])5V|^V5_", name):
        return 5.0
    return 24.0 if name.startswith("+24V") else vin


EN_ON = 1.2                                    # the enable threshold of every switched part here, about


FORCED = {}                                    # {net: volts} a check may pin, e.g. the attach-detect line


def level(name, live, vin, depth=0):
    """Volts on an enable net with the MCU's pins floating and flash mode off: its resistors, and
    any small N-FET (2N7002, source on ground) whose own gate stands high pulls it to 0."""
    if name in FORCED:
        return FORCED[name]
    if name in live:
        return volts(name, vin)
    if depth < 3:
        for q in refs("2N7002"):
            if net(q, 3) == name and net(q, 2) in GROUNDS and level(net(q, 1), live, vin, depth + 1) >= 2.0:
                return 0.0
    amps = siemens = 0.0
    for (r, p), n in PIN.items():
        if n == name and re.match(r"R\d+$", r) and ohms(r):
            far = net(r, 1) if net(r, 2) == name else net(r, 2)
            if far in GROUNDS or far in live:
                siemens += 1 / ohms(r)
                amps += (volts(far, vin) if far in live else 0.0) / ohms(r)
    return amps / siemens if siemens else 0.0


def settle(sources, vin=20.0, main=True, without=(), cm5=True):
    """(live nets, closed switches) with the port switches closed, the main switch as given, and
    every enabled part following its own enable net."""
    closed = {q for q in PFET if q != MAIN} | ({MAIN} if main else set())
    for _ in range(8):
        live = reach(sources, closed=closed, without=without)
        new = {q for q in closed if q in PFET} | {u for u, en in ENABLE.items() if level(en, live, vin) >= EN_ON}
        if cm5 and CM5_IN in live:
            new.add("CM5")
        if new == closed:
            break
        closed = new
    return live, closed


PORTS = {"front port A": net("J1", "A4"), "front port B": net("J2", "A4"), "service port": net("J7", "A4")}
MCU_RAIL = net("U1", 14) if net("U1", 14).startswith("+") else "+3V3D"
BEHIND = sorted({net(MAIN, 2), "+24V", "+24V_RIB", "+24V_LED", CM5_IN})

if "--table" in sys.argv:
    for a, b, ref, sw in sorted(EDGES, key=lambda e: e[2]):
        print("  %-6s %-16s %s -> %s%s" % (ref, VAL.get(ref, "")[:16], a, b, "   [when %s on]" % sw if sw else ""))

print("0  start")
for name, src in PORTS.items():
    live = reach([src])
    check(MCU_RAIL in live and not [n for n in BEHIND if n in live],
          "%s alone, every switch off: %s is live, nothing behind the main switch is (%s)"
          % (name, MCU_RAIL, [n for n in BEHIND if n in live]))
for port, chip in (("front port A", "U13"), ("front port B", "U14")):
    check(net(chip, 24) in reach([PORTS[port]]) and net(chip, 24) not in reach([PORTS["service port"]]),
          "%s: its port chip %s is fed from its own socket, before the port switch" % (port, chip))

print("1  no back-feed")
for name, src in PORTS.items():
    live = reach([src], closed=ALL_SW)
    others = {k: v for k, v in PORTS.items() if k != name and not k.startswith("service")}
    hit = [k for k, v in others.items() if v in live or v.replace("_J", "") in live]
    check(not hit, "%s, every switch on: no other front socket reached (%s)" % (name, hit))
svc = PORTS["service port"]
efuse = [u for u in refs("TPS259470") if net(u, 6) == svc]
check(len(efuse) == 1 and svc in reach([PORTS["front port A"]], closed=ALL_SW)
      and svc not in reach([PORTS["front port A"]], closed=ALL_SW, without=efuse),
      "the service socket's 5 V out comes through %s and nothing else" % efuse)
for q, u in sorted(OR_FET.items()):
    check(net(u, 4) == "VIN_BUS", "%s + %s: an ideal diode onto VIN_BUS from %s" % (q, u, net(q, 1)))
check(len(OR_FET) == 3 and {net(q, 1) for q in OR_FET} == {net("Q4", 5), net("Q5", 5), svc},
      "three sources are ORed: each front port behind its switch, and the service socket")

print("2  the main switch")
for name, src in PORTS.items():
    with_, _c = settle([src], main=True)
    wo, _c = settle([src], main=False)
    check(all(n in with_ for n in BEHIND) and not [n for n in BEHIND if n in wo],
          "%s at 20 V: %s on -> %s live; off -> none of them" % (name, MAIN, ", ".join(BEHIND)))
buck = refs("TPS552892")[0]
en5 = ENABLE[buck]
ups = sorted(r for (r, p), n in PIN.items() if n == en5 and re.match(r"R\d+$", r)
             and (net(r, 1) if net(r, 2) == en5 else net(r, 2)) not in GROUNDS)
check(net(buck, 7) in settle([PORTS["front port A"]], main=False)[0] and [net(r, 1) if net(r, 2) == en5 else net(r, 2) for r in ups] == [net(MAIN, 2)]
      and all(ENABLE[u] == en5 for u in refs("TPS259470") if net(u, 6) == CM5_IN),
      "the CM5's converter %s is FED from before the main switch (%s) and ENABLED from behind it (%s through %s): "
      "main switch off = CM5 off" % (buck, net(buck, 7), net(MAIN, 2), ups))
gate = net(MAIN, 1)
src_pull = [r for (r, p), n in PIN.items() if n == gate and r[0] == "R" and {net(r, 1), net(r, 2)} == {gate, net(MAIN, 3)}]
down = [r for (r, p), n in PIN.items() if n == gate and r[0] == "R" and r not in src_pull]
pull = (net(down[0], 1) if net(down[0], 2) == gate else net(down[0], 2)) if len(down) == 1 else "?"
upper = [q for q in refs("2N7002") if net(q, 3) == pull]
lower = [q for q in refs("2N7002") if upper and net(q, 3) == net(upper[0], 2) and net(q, 2) == "GND"]
check(src_pull and len(upper) == 1 and len(lower) == 1,
      "%s's gate is held off by %s and pulled on only through %s then %s in series" % (MAIN, src_pull, upper, lower))
ben = net(lower[0], 1) if lower else "?"
lows = [r for (r, p), n in PIN.items() if n == ben and r[0] == "R" and {net(r, 1), net(r, 2)} == {ben, "GND"}]
clamp = [u for u in refs("SN74LVC06") if ben in [net(u, p) for p in (2, 4, 6, 8, 10, 12)]]
check(ben == "BRAIN_EN" and lows and clamp and net(clamp[0], 1) == "FLASH_MODE",
      "%s's gate is BRAIN_EN: pulled low by %s, and held low in flash mode by %s (open drain)" % (lower, lows, clamp))
btn = net(upper[0], 1) if upper else "?"
check(any(e.startswith("JP201.") or e.startswith("R255.") for e in on(btn)) or "SW_SENSE" in [net("R255", 1), net("R255", 2)],
      "%s's gate (%s) is the power button's line: BRAIN_EN alone does not turn the board on" % (upper, btn))

print("3  one feeder per rail")
def ways(name):
    return [("J240", w + 1) for w, n in enumerate(CONN_RIBBON) if n == name]


# what leaves the board (by its connector pins, not by net name), the CM5's supply, the audio side
FEED = {"motors' 24 V, ribbon ways 14-17": (ways("V24"), "F204"), "lights' 24 V, 4 ribbon ways": (ways("V24L"), "F203"),
        "pedal arm 5 V, ribbon way 8": (ways("V5_PED"), "U206"), "knee arm 5 V, ribbon way 23": (ways("V5_LEV"), "U211"),
        "optical board 5 V, J4 ways 1-2": ([("J4", 1), ("J4", 2)], "U15"), "UI board 3.3 V, J205 way 10": ([("J205", 10)], "U212"),
        "CM5 5 V, J201 77-87": ([("J201", w) for w in (77, 79, 81, 83, 85, 87)],
                                [u for u in refs("TPS259470") if net(u, 6) == CM5_IN][0]),
        "audio side (U2's supply)": ([(refs("PCM1808")[0], 3)], refs("B0509S")[0])}
src = PORTS["front port A"]
for name, (pins, part) in FEED.items():
    rails = {net(*pp) for pp in pins}
    rail = sorted(rails)[0]
    check(len(pins) > 0 and len(rails) == 1 and rail in reach([src], closed=ALL_SW)
          and rail not in reach([src], closed=ALL_SW, without=[part]),
          "%s (%s): live with %s (%s), dead without it" % (name, "/".join(sorted(rails)), part, VAL.get(part, "")[:18]))
iso = refs("B0509S")[0]
check(net(iso, 1) == "GND" and net(iso, 3) == "AGND",
      "the audio side's only supply is the isolated converter %s: GND in, AGND out" % iso)

print("4  the meter")
ina = refs("INA226")[0]
shunt = [r for r in VAL if re.match(r"R\d+$", r) and {net(r, 1), net(r, 2)} == {net(ina, 10), net(ina, 9)}]
check(len(shunt) == 1 and not [n for n in BEHIND if n in settle([src], without=shunt)[0]]
      and MCU_RAIL in settle([src], without=shunt)[0],
      "everything behind the main switch passes shunt %s (%s); the standby 5 V and 3.3 V do not"
      % (shunt, [VAL.get(r) for r in shunt]))

print("5  at rest")
both = [PORTS["front port A"], PORTS["front port B"]]
live, closed = settle(both, main=False)
for u in sorted(ENABLE):
    out = net(u, SWITCHED[[k for k in SWITCHED if VAL[u].startswith(k)][0]][1])
    print("        %-5s %-18s enable %-12s %4.1f V  %-3s -> %s"
          % (u, VAL[u][:18], ENABLE[u], level(ENABLE[u], live, 20.0), "on" if u in closed else "off", out))
audio = [u for u in refs("TPS22918") if net(u, 6) == net(refs("B0509S")[0], 2)]
WANT_ON = set(refs("TPS2553")) - {u for u in refs("TPS2553") if net(u, 6) in ("+5V_OPT", "+3V3_UI")}   # the two arms
WANT_ON |= set(audio)
got_on = {u for u in ENABLE if u in closed}
check(got_on == WANT_ON, "on at rest: the two arms' 5 V and the audio side (the pickup plays with no firmware) "
      "= %s (got %s)" % (sorted(WANT_ON), sorted(got_on)))
host = [u for u in refs("TPS259470") if net(u, 6) == svc][0]
det = [q for q in refs("2N7002") if net(q, 3) == ENABLE[host]]
idn = net(det[0], 1) if det else "?"
FORCED[idn] = 0.0
attached = host in settle(both, main=False)[1]
FORCED.clear()
check(len(det) == 1 and host not in closed and attached and any(e.startswith(refs("TUSB321")[0] + ".") for e in on(idn)),
      "the service socket's 5 V out (%s) is off with nothing plugged in and on when the port chip pulls %s low "
      "(a device attached)" % (host, idn))
dead = BEHIND + ["+5V_OPT", "+3V3_UI", "+3V3_HUB"]
check(not [n for n in dead if n in live] and "+5V_A" in live,
      "dead at rest: all behind the main switch, the optical board, the UI board, the hub (%s)" % [n for n in dead if n in live])
for u in refs("SN74LVC06") + refs("SN74LVC2G06"):
    outs = sorted(net(u, p) for p in ((2, 4, 6, 8, 10, 12) if VAL[u].startswith("SN74LVC06") else (4, 6)))
    print("        flash mode holds low through %s: %s" % (u, ", ".join(outs)))
clamped = {net(u, p) for u in refs("SN74LVC06") for p in (2, 4, 6, 8, 10, 12)} | {net(u, p) for u in refs("SN74LVC2G06") for p in (4, 6)}
check({"BRAIN_EN", ENABLE["U206"], ENABLE["U211"], ENABLE[audio[0]], ENABLE["U15"]} <= clamped,
      "flash mode forces off: the main switch, both arms, the optical board and the audio side")

print("6  a 5 V only source")
for vin, want in ((5.0, False), (9.0, True), (20.0, True)):
    live, closed = settle([PORTS["front port A"]], vin=vin, main=True)
    check((CM5_IN in live) == want and MCU_RAIL in live,
          "%2.0f V with the main switch on: %s at %.2f V against about %.1f -> the CM5's 5 V is %s; the MCU runs"
          % (vin, en5, level(en5, live, vin), EN_ON, "on" if CM5_IN in live else "off"))

print("PASS" if not FAILS else "FAIL: %d" % len(FAILS))
sys.exit(1 if FAILS else 0)
