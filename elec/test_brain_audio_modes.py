"""Brain board: what the jack's tip and ring carry in every relay / jack-mode state, read off the
ROUTED board that is ordered (elec/kept/brain_board.kicad_pcb), not off the generator's comments.

    python3.12 elec/test_brain_audio_modes.py [<board.kicad_pcb>]

The signal is walked from each source through the board's own pad nets: resistors and capacitors
pass it, the followers (U7 U8 U9) pass it pin 3 -> pin 1, the inverter (U11) turns it over, the
pot (U10) passes A -> W, the relay (K1) and the switch (U12) pass it by their state.

  0  the four states: relay released / pulled, JACK_MODE low / high
         released, low    tip +pickup    ring -pickup     (balanced, direct)
         released, high   tip +pickup    ring +pickup     (stereo plug, direct: both ears)
         pulled,   low    tip +DAC left  ring -DAC left   (balanced, processed)
         pulled,   high   tip +DAC left  ring +DAC right  (stereo, processed)
     and a TS plug (ring shorted to sleeve) leaves the tip as it was in every one of them
  1  with the MCU in reset or erased the board stands in "released, low": the relay's gate and
     JACK_MODE each have a pull-down, and the isolator is the default-low part
  2  a TS plug shorts the ring driver through 220 ohm or more, never straight to ground
  3  both jack contacts are DC-blocked at 100 V and clamped inside the block (48 V phantom)
  4  the pickup sees ONE input (the buffer), whatever the state
  5  the processed path needs no Pi: the five optical lanes and the DAC's data line are all on
     the MCU, and the pickup's converter is on it too; the MCU has its two USB links to the CM5
     (one direct, one through the hub: ten strings at 24 bit need both)
Exit 0 = PASS.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "kept", "brain_board.kicad_pcb")
RAILS = re.compile(r"^(AGND|GND|VMID|\+.*|V5_PRE)$")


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


def on(name):
    return sorted("%s.%s" % k for k, v in PIN.items() if v == name)


def check(ok, what):
    if not ok:
        FAILS.append(what)
    print("  %s  %s" % ("ok  " if ok else "FAIL", what))


def ohms(ref):
    m = re.match(r"([\d.]+)\s*([RkM])", VAL.get(ref, ""))
    return float(m.group(1)) * {"R": 1, "k": 1e3, "M": 1e6}[m.group(2)] if m else None


PASSIVES = {}                                   # ref -> (net a, net b), two-pad R and C only
for (ref, pad) in PIN:
    if re.match(r"[RC]\d+$", ref) and (ref, "1") in PIN and (ref, "2") in PIN:
        PASSIVES[ref] = (PIN[(ref, "1")], PIN[(ref, "2")])
INV_NODE = net("U11", 4)                        # the inverter's summing node: a virtual ground


def carried(pulled, mode_high, ts_plug=False):
    """{net: {(source, sign)}} with K1 pulled or released and U12's control high or low."""
    links = []                                  # (a, b, sign, both ways)
    for ref, (a, b) in PASSIVES.items():
        links.append((a, b, +1, True))
    for u in ("U7", "U8", "U9"):                # followers
        links.append((net(u, 3), net(u, 1), +1, False))
    for ref, (a, b) in PASSIVES.items():        # the inverter: whatever feeds its node, turned over
        if INV_NODE in (a, b) and net("U11", 1) not in (a, b):
            links.append((b if a == INV_NODE else a, net("U11", 1), -1, False))
    links.append((net("U10", 13), net("U10", 12), +1, False))      # RDAC 1: A1 -> W1
    links.append((net("U10", 3), net("U10", 4), +1, False))        # RDAC 2: A2 -> W2
    links.append((net("K1", 3), net("K1", 4 if pulled else 2), +1, True))     # pole A
    links.append((net("K1", 6), net("K1", 5 if pulled else 7), +1, True))     # pole B
    links.append((net("U12", 4), net("U12", 1 if mode_high else 3), +1, True))  # COM - NO / NC
    stop = {INV_NODE}
    if ts_plug:
        stop.add(net("J5", "R"))                # the plug's sleeve sits on the ring contact
    got = {}
    todo = [(net("J8", 2), "pickup", +1), (net("U3", 6), "DAC left", +1),
            (net("U3", 7), "DAC right", +1)]
    while todo:
        n, src, sg = todo.pop()
        if RAILS.match(n) or n in stop or (src, sg) in got.get(n, ()):
            continue
        got.setdefault(n, set()).add((src, sg))
        for a, b, s, both in links:
            if a == n:
                todo.append((b, src, sg * s))
            elif both and b == n:
                todo.append((a, src, sg * s))
    return got


print("0  what the tip and ring carry")
WANT = {(False, False): ({("pickup", 1)}, {("pickup", -1)}),
        (False, True): ({("pickup", 1)}, {("pickup", 1)}),
        (True, False): ({("DAC left", 1)}, {("DAC left", -1)}),
        (True, True): ({("DAC left", 1)}, {("DAC right", 1)})}
TIP, RING = net("J5", "T"), net("J5", "R")
for (pulled, high), (tip, ring) in WANT.items():
    got = carried(pulled, high)
    name = "relay %s, JACK_MODE %s" % ("pulled" if pulled else "released", "high" if high else "low")
    check(got.get(TIP) == tip and got.get(RING) == ring,
          "%s: tip %s, ring %s" % (name, sorted(got.get(TIP, ())), sorted(got.get(RING, ()))))
    ts = carried(pulled, high, ts_plug=True)
    check(ts.get(TIP) == tip, "%s, TS plug: tip unchanged" % name)

print("1  the state with the MCU in reset")
gate = net("Q1", 1)
pulls = [r for r, (a, b) in PASSIVES.items() if r[0] == "R" and {a, b} == {gate, "GND"}]
check(bool(pulls) and net("Q1", 2) == "GND" and net("Q1", 3) == net("K1", 8),
      "relay gate %s pulled down by %s: released = the pickup" % (gate, pulls))
jm = net("U34", 2)
pulls = [r for r, (a, b) in PASSIVES.items() if r[0] == "R" and {a, b} == {jm, "GND"}]
check(bool(pulls) and net("U34", 6) == net("U12", 6) and "ISO7710F" in VAL.get("U34", ""),
      "JACK_MODE pulled down by %s through the default-low isolator %s: balanced" % (pulls, VAL.get("U34")))
check(net("U1", 96) != "?U1.96" and net("U1", 97) == jm, "the MCU holds both lines (U1.96, U1.97)")

print("2  a TS plug on the ring driver")
ser = [r for r, (a, b) in PASSIVES.items() if r[0] == "R" and net("U9", 1) in (a, b) and not RAILS.match(a) and not RAILS.match(b)]
check(len(ser) == 1 and (ohms(ser[0]) or 0) >= 200 and len(on(net("U9", 1))) == 3,
      "U9's output leaves only through %s (%s)" % (ser, [VAL.get(r) for r in ser]))

print("3  phantom power on either contact")
for contact, clamp in ((TIP, "D5"), (RING, "D7")):
    caps = [r for r, (a, b) in PASSIVES.items() if r[0] == "C" and contact in (a, b)]
    inside = [a if b == contact else b for a, b in (PASSIVES[c] for c in caps)]
    check(len(caps) == 1 and "100V" in VAL.get(caps[0], "") and net(clamp, 1) in inside,
          "%s: blocked by %s (%s), %s on the inside" % (contact, caps, [VAL.get(c) for c in caps], clamp))
    others = [p for p in on(contact) if p.split(".")[0] not in caps + ["J5"]]
    check(all(p[0] == "R" and (ohms(p.split(".")[0]) or 0) >= 1e5 for p in others),
          "%s: nothing else on the contact but a bleed (%s)" % (contact, others))

print("4  the pickup's load")
hot = net("J8", 2)
check(len(on(hot)) == 2, "the pickup lead reaches one part: %s" % on(hot))
pk = net("U8", 3)
check(sorted(p.split(".")[0][0] for p in on(pk)) == ["C", "R", "U"], "buffer input: %s" % on(pk))

print("5  the processed path without the Pi")
lanes = [n for n in set(PIN.values()) if re.match(r"SAI_SD\d$", n)]
check(len(lanes) == 5 and all(any(p.startswith("U1.") for p in on(n)) and any(p.startswith("J4.") for p in on(n))
                              for n in lanes), "five optical lanes J4 -> U1: %s" % sorted(lanes))
din = net("U3", 14)
iso_in = [n for n in set(PIN.values()) if n + "_ISO" == din]
check(len(iso_in) == 1 and any(p.startswith("U1.") for p in on(iso_in[0])),
      "the DAC's data comes from U1 (%s -> %s)" % (iso_in, din))
dout = net("U2", 9)
iso_out = [n for n in set(PIN.values()) if n + "_ISO" == dout]
check(len(iso_out) == 1 and any(p.startswith("U1.") for p in on(iso_out[0])) and net("U2", 13) == net("U2", 14),
      "the pickup's converter reads the buffer and reports to U1 (%s)" % iso_out)

links = [(net("U1", 123), net("U1", 122)), (net("U1", 95), net("U1", 94))]      # DP, DM: OTG_FS, OTG_HS (FS)
check(links[0] == (net("J202", 34), net("J202", 36)), "link 1: U1 PA12 / PA11 -> the CM5 (%s, %s)" % links[0])
check(links[1] == (net("U37", 6), net("U37", 5)) and "?" not in "".join(links[1]) and links[1][0] != links[1][1],
      "link 2: U1 PB15 / PB14 -> the hub's DS3, DP to DP (%s, %s)" % links[1])
check(net("U37", 12) == net("J202", 63) and net("U37", 11) == net("J202", 65), "the hub's upstream is the CM5")

print("PASS" if not FAILS else "FAIL: %d" % len(FAILS))
sys.exit(1 if FAILS else 0)
