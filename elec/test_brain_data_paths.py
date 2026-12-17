"""Brain board: which USB socket reaches what, in each state, and the two small ribbons' way order,
read off the ROUTED board that is ordered (elec/kept/brain_board.kicad_pcb).

    python3.12 elec/test_brain_data_paths.py [<board.kicad_pcb>]

A USB pair is walked from a socket's D+ and D- through the board's own pads: the chokes pass it
(1-4, 2-3), a TS3USB221 passes it by its state (TI SCDS277C: D+ 8 with 1 or 3, D- 7 with 2 or 4,
S 9 low = 1 / 2, OE 6 high = open). The walk carries which wire it is, so a crossed pair shows.

  0  NORMAL, DATA_SEL low: front port A is the CM5's gadget port, port B reaches nothing, the
     service socket is a hub port (a device plugged there is the CM5's)
  1  NORMAL, DATA_SEL high: front port B instead of A; and DATA_SEL is pulled to a level at rest
  2  FLASH MODE: the service socket is the CM5's gadget port (rpiboot), both front ports reach
     nothing, the hub's service lane is let go
  3  no state joins two sockets to each other, and none leaves a second socket on the CM5's pair
  4  every wire arrives as itself: D+ on D+ at the CM5 and at the hub, in every state
  5  the hub: upstream to the CM5, one lane each to the service socket, the flashing switches and
     the MCU's second link; the MCU's first link goes to the CM5 direct
  6  each outside pair is clamped at its socket, and both CC pins of each socket reach its port chip
  7  the UI ribbon (J205) and the optical ribbon (J4) carry elec/harness's way order
  8  the CM5 can always reflash the MCU: it holds the MCU's BOOT0 and reset through resistors (the
     ROM loader then answers on the first USB link), and reaches its debug pins as a second way
Exit 0 = PASS.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from harness import OPT_RIBBON, UI_RIBBON                                    # noqa: E402

BOARD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "kept", "brain_board.kicad_pcb")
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


PIN, VAL = load(BOARD)


def net(ref, pad):
    return PIN.get((ref, str(pad)), "?%s.%s" % (ref, pad))


def on(name):
    return sorted("%s.%s" % k for k, v in PIN.items() if v == name)


def refs(prefix):
    return sorted(r for r, v in VAL.items() if v.startswith(prefix))


def check(ok, what):
    if not ok:
        FAILS.append(what)
    print("  %s  %s" % ("ok  " if ok else "FAIL", what))


SWITCHES = refs("TS3USB221")
CHOKES = refs("ACM2012")
FLASH = "FLASH_MODE"
SEL = [net(u, 9) for u in SWITCHES if net(u, 9) != FLASH and net(u, 6) == FLASH]
DATA_SEL = SEL[0] if SEL else "?"


def links(state):
    """[(net a, net b)] closed in this state. `state` gives the level of each control net; the three
    arm switches (FLSEL_*_N high) stand on CAN and are not USB at rest."""
    out = []
    for c in CHOKES:
        out += [(net(c, 1), net(c, 4)), (net(c, 2), net(c, 3))]
    for u in SWITCHES:
        oe, s = net(u, 6), net(u, 9)
        if oe != "GND" and state.get(oe, 0):
            continue
        if s not in state:
            continue                                  # an arm's switch: on its CAN side
        a, b = (3, 4) if state[s] else (1, 2)
        out += [(net(u, 8), net(u, a)), (net(u, 7), net(u, b))]
    return out


def walk(start, state):
    seen, todo = set(), [start]
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        for a, b in links(state):
            if a == n:
                todo.append(b)
            elif b == n:
                todo.append(a)
    return seen


HUB = refs("CH334")[0]
MCU = refs("STM32H743")[0]
SOCK = {"front port A": "J1", "front port B": "J2", "service socket": "J7"}
ENDS = {"CM5 gadget port": (net("J202", 5), net("J202", 3)),            # CM5 pins 105 USB_P, 103 USB_N
        "hub lane 2": (net(HUB, 8), net(HUB, 7))}
STATES = {"normal, DATA_SEL low": {FLASH: 0, DATA_SEL: 0}, "normal, DATA_SEL high": {FLASH: 0, DATA_SEL: 1},
          "flash mode, DATA_SEL low": {FLASH: 1, DATA_SEL: 0}, "flash mode, DATA_SEL high": {FLASH: 1, DATA_SEL: 1}}


def arrives(sock, state):
    """{end name: 'straight' | 'crossed'} for a socket in a state."""
    j = SOCK[sock]
    dp, dm = walk(net(j, "A6"), state), walk(net(j, "A7"), state)
    got = {}
    for name, (p, m) in ENDS.items():
        if p in dp and m in dm:
            got[name] = "straight"
        elif p in dm or m in dp:
            got[name] = "crossed"
    return got


TABLE = {st: {s: arrives(s, lv) for s in SOCK} for st, lv in STATES.items()}
for st in STATES:
    print("        %-26s %s" % (st, "; ".join("%s -> %s" % (s, ", ".join(TABLE[st][s]) or "nothing") for s in SOCK)))

G, H = "CM5 gadget port", "hub lane 2"
print("0  normal, DATA_SEL low")
t = TABLE["normal, DATA_SEL low"]
check(list(t["front port A"]) == [G] and not t["front port B"] and list(t["service socket"]) == [H],
      "port A is the CM5's gadget port, port B reaches nothing, the service socket is a hub port")
print("1  normal, DATA_SEL high")
t = TABLE["normal, DATA_SEL high"]
check(list(t["front port B"]) == [G] and not t["front port A"] and list(t["service socket"]) == [H],
      "port B is the CM5's gadget port, port A reaches nothing, the service socket is a hub port")
pulls = sorted(r for (r, p), n in PIN.items() if n == DATA_SEL and r[0] == "R")
far = {net(r, 1) if net(r, 2) == DATA_SEL else net(r, 2) for r in pulls}
check(len(pulls) == 1 and (far == {"GND"} or all(f.startswith("+") for f in far)) and any(e.startswith(MCU + ".") for e in on(DATA_SEL)),
      "%s is the MCU's, held by %s to %s with the MCU in reset: port %s" % (DATA_SEL, pulls, sorted(far), "A" if far == {"GND"} else "B"))
print("2  flash mode")
for st in ("flash mode, DATA_SEL low", "flash mode, DATA_SEL high"):
    t = TABLE[st]
    check(list(t["service socket"]) == [G] and not t["front port A"] and not t["front port B"],
          "%s: the service socket is the CM5's gadget port; the front ports reach nothing" % st)
src = [u for u in refs("74LVC1G17") if net(u, 4) == FLASH]
check(len(src) == 1 and not any(e.startswith(MCU + ".") for e in on(FLASH)),
      "FLASH_MODE comes from %s alone: no MCU pin is on it, so no firmware can set or block it" % src)

print("3  no state joins two sockets")
bad = []
for st, lv in STATES.items():
    for a in SOCK:
        reach = walk(net(SOCK[a], "A6"), lv) | walk(net(SOCK[a], "A7"), lv)
        for b in SOCK:
            if b != a and (net(SOCK[b], "A6") in reach or net(SOCK[b], "A7") in reach):
                bad.append((st, a, b))
    if sum(1 for s in SOCK if G in TABLE[st][s]) > 1:
        bad.append((st, "two sockets on the gadget port"))
check(not bad, "in all four states (%s)" % bad)

print("4  every wire arrives as itself")
crossed = [(st, s, e) for st in TABLE for s in SOCK for e, how in TABLE[st][s].items() if how != "straight"]
check(not crossed, "no crossed pair in any state (%s)" % crossed)
for s, j in SOCK.items():
    check(net(j, "A6") == net(j, "B6") and net(j, "A7") == net(j, "B7") and net(j, "A6") != net(j, "A7"),
          "%s: both D+ pads joined, both D- pads joined (the plug works either way up)" % s)

print("5  the hub")
check((net(HUB, 12), net(HUB, 11)) == (net("J202", 63), net("J202", 65)), "upstream (12 / 11) to the CM5, J202 ways 63 / 65")
check((net(HUB, 6), net(HUB, 5)) == (net(MCU, 95), net(MCU, 94)), "lane 3 (6 / 5) to the MCU's second link, PB15 D+ / PB14 D-")
arm = [u for u in SWITCHES if (net(u, 1), net(u, 2)) == (net(HUB, 10), net(HUB, 9)) or (net(u, 2), net(u, 1)) == (net(HUB, 10), net(HUB, 9))]
check(len(arm) == 3, "lane 1 (10 / 9) to the three arms' flashing switches %s (elec/test_flash_paths.py)" % arm)
check((net(MCU, 123), net(MCU, 122)) == (net("J202", 34), net("J202", 36)) and len(on(net(MCU, 123))) == 2,
      "the MCU's first link, PA12 D+ / PA11 D-, goes straight to the CM5 (J202 ways 34 / 36), nothing else on it")
pw = [u for u in refs("TPS22918") if net(u, 6) == net(HUB, 15)]
check(len(pw) == 1 and net(pw[0], 3) == net("J201", 78), "the hub's 3.3 V is switched by the CM5's own 3.3 V (%s): hub off while the CM5 is off" % pw)

print("6  clamps and CC")
for s, j in SOCK.items():
    for w in ("A6", "A7"):
        n = net(j, w)
        tvs = [e for e in on(n) if e[0] in "DU" and re.match(r"(LESD|PESD|USBLC|ESD)", VAL.get(e.split(".")[0], ""))]
        if not tvs:
            check(False, "%s %s (%s) has no clamp at the socket" % (s, w, n))
    chip = {"J1": refs("STUSB4500")[0], "J2": refs("STUSB4500")[1], "J7": refs("TUSB321")[0]}[j]
    cc = (net(j, "A5"), net(j, "B5"))
    check(cc[0] != cc[1] and all(any(e.startswith(chip + ".") for e in on(c)) for c in cc),
          "%s: both pairs clamped; CC1 and CC2 separate, each to %s" % (s, chip))
pa, pb = refs("STUSB4500")
check(any(e.startswith(pa + ".") for e in on(net("J1", "A5"))) and net(pa, 24) == "PA_VIN" and net(pb, 24) == "PB_VIN",
      "port A's chip is %s and port B's is %s (each also fed from its own socket)" % (pa, pb))

print("7  the two small ribbons")
ui = {"SCLK": "UI_SCLK_R", "SDIN": "UI_SDIN_R", "+3V3": "+3V3_UI", "GND": "GND", "PWR_SW_UP": "PWR_SW_UP", "PWR_SW_DN": "PWR_SW_DN"}
bad = [w + 1 for w, n in enumerate(UI_RIBBON) if net("J205", w + 1) != ui.get(n, "UI_" + n)]
check(not bad and len(UI_RIBBON) == 16, "J205's 16 ways are UI_RIBBON (wrong: %s)" % bad)
for sig in ("SCLK", "SDIN"):
    r = [x for (x, p), n in PIN.items() if n == ui[sig] and x[0] == "R"]
    other = (net(r[0], 1) if net(r[0], 2) == ui[sig] else net(r[0], 2)) if len(r) == 1 else "?"
    check(any(e.startswith("J201.") for e in on(other)), "UI %s: from the CM5 through %s (%s)" % (sig, r, [VAL.get(x) for x in r]))
op = {"V5": "+5V_OPT", "SAI_SCK": "SAI_SCK_J", "SAI_FS": "SAI_FS_J"}
bad = [w + 1 for w, n in enumerate(OPT_RIBBON) if net("J4", w + 1) != op.get(n, n)]
check(not bad and len(OPT_RIBBON) == 20, "J4's 20 ways are OPT_RIBBON (wrong: %s)" % bad)

print("8  the CM5's hold on the MCU")


def through(src_net, dst_net):
    """Resistors joining two nets."""
    return sorted(r for r, v in VAL.items() if re.match(r"R\d+$", r) and {net(r, 1), net(r, 2)} == {src_net, dst_net})


def gated(cm5_net):
    """(FET, far net) if a BSS138 passes this CM5 line: source on it, gate on the CM5's 3.3 V."""
    q = [x for x in refs("BSS138") if net(x, 2) == cm5_net and net(x, 1) == net("J201", 78)]
    return (q[0], net(q[0], 3)) if len(q) == 1 else (None, cm5_net)


boot, nrst = net(MCU, 166), net(MCU, 31)                       # LQFP176: 166 BOOT0, 31 NRST
LINES = {"BOOT0": (26, boot, False), "reset": (41, nrst, True),
         "SWDIO": (40, net(MCU, 124), True), "SWCLK": (39, net(MCU, 137), False)}    # 124 PA13, 137 PA14
for name, (way, dst, want_fet) in LINES.items():
    q, mid = gated(net("J201", way))
    r = through(mid, dst)
    check(len(r) == 1 and bool(q) == want_fet,
          "%s: CM5 (J201 way %d) -> %s%s (%s) -> %s" % (name, way, "%s -> " % q if q else "", r, [VAL.get(x) for x in r], dst))
check(len(through(boot, "GND")) == 1 and len(through(nrst, "+3V3D")) == 1,
      "left alone the MCU runs its firmware: BOOT0 pulled down by %s, reset pulled up by %s"
      % (through(boot, "GND"), through(nrst, "+3V3D")))
check(all(gated(net("J201", LINES[k][0]))[0] for k in ("reset", "SWDIO")),
      "reset and SWDIO pass a FET gated by the CM5's own 3.3 V: a CM5 that is off cannot hold the MCU in reset")

print("PASS" if not FAILS else "FAIL: %d" % len(FAILS))
sys.exit(1 if FAILS else 0)
