"""The three CAN arms and their flashing path, end to end across the ROUTED boards that are
ordered: brain (elec/kept/brain_board), connector board, lever board.

    python3.12 elec/test_flash_paths.py

The arms: bus A to the connector board (ribbon ways CANA_H / CANA_L), bus B's pedal arm (PED_H /
PED_L) and knee arm (LEV_H / LEV_L) through the connector board's J2 / J3 to the lever boards.
Each arm's pair passes a two-way switch on the brain: CAN, or the hub's flashing port.

  0  brain, nobody asking (CM5 off or its two select pins floating): all three arms on CAN, the
     transceivers in normal mode, so a far board that resets sees a biased bus and starts its
     application, not its loader
  1  brain, one arm selected: only that arm's pair goes to the hub's flashing port; the decoder
     cannot select two (SEL_PED alone = pedal, SEL_LEV alone = knee, both = motors)
  2  polarity, end to end: the hub's D+ is the arm's H wire on the brain, the H wire reaches the
     far plug's H way, and the far board's switch puts H on its MCU's D+ pin (PB7) -- for all three
  3  a far board in reset or erased: pair on its MCU's USB pins, its transceiver unpowered, its
     terminator off the pair, its boot pin set by the level of the H wire alone
  4  the lever board passes the pair and ground straight through J1 -> J2, and holds the next
     board's 5 V off until its own firmware runs (boards start one at a time down the chain)
Exit 0 = PASS.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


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

FAILS = []


def check(ok, what):
    if not ok:
        FAILS.append(what)
    print("  %s  %s" % ("ok  " if ok else "FAIL", what))


class Board:
    def __init__(self, stem):
        self.pin, self.val = load(os.path.join(HERE, "kept", stem + ".kicad_pcb"))

    def net(self, ref, pad):
        return self.pin.get((ref, str(pad)), "?%s.%s" % (ref, pad))

    def on(self, name):
        return sorted("%s.%s" % k for k, v in self.pin.items() if v == name)

    def pulled(self, name, rail):
        return sorted(r for (r, p), n in self.pin.items() if n == name and r[0] == "R"
                      and {self.net(r, 1), self.net(r, 2)} == {name, rail})

    def find(self, value, **pads):
        """The one part of `value` whose pads sit on the given nets (p8="CANA_H")."""
        got = [r for r, v in self.val.items() if v.startswith(value)
               and all(self.net(r, k[1:]) == n for k, n in pads.items())]
        return got[0] if len(got) == 1 else None


def switch(b, u):
    """TS3USB221A (TI SCDS277C): D+ 8, D- 7; S low -> 1D (1, 2); S high -> 2D (3, 4); OE 6 low = on."""
    return {"pair": (b.net(u, 8), b.net(u, 7)), "low": (b.net(u, 1), b.net(u, 2)),
            "high": (b.net(u, 3), b.net(u, 4)), "sel": b.net(u, 9), "oe": b.net(u, 6)}


BR, CN, LV = Board("brain_board"), Board("connector_board"), Board("lever_sensor")
ARMS = {"motors (bus A)": ("CANA_H", "CANA_L"), "pedal arm": ("PED_H", "PED_L"), "knee arm": ("LEV_H", "LEV_L")}
HUB = BR.find("CH334")
FL = (BR.net(HUB, 10), BR.net(HUB, 9))                           # the flashing port: DP, DM
DEC = BR.find("SN74LVC1G139")                                    # 1 A, 2 B, 7 Y0, 6 Y1, 5 Y2, 3 Y3: Yn low at n = A + 2B
SW = {}
for arm, (h, l) in ARMS.items():
    u = [r for r, v in BR.val.items() if v.startswith("TS3USB221") and {BR.net(r, 8), BR.net(r, 7)} == {h, l}]
    SW[arm] = u[0] if len(u) == 1 else None

print("0  the brain with nobody asking")
a, b = BR.net(DEC, 1), BR.net(DEC, 2)
check(HUB and DEC and all(SW.values()) and BR.pulled(a, "GND") and BR.pulled(b, "GND")
      and any(e.startswith("J201.") for e in BR.on(a)) and any(e.startswith("J201.") for e in BR.on(b)),
      "the decoder's two inputs come from the CM5 and are pulled low (%s, %s): output 0, which goes nowhere"
      % (BR.pulled(a, "GND"), BR.pulled(b, "GND")))
check(BR.on(BR.net(DEC, 7)) in ([], ["%s.7" % DEC]), "output 0 (pin 7) is not connected")
xc = {}
for arm, u in SW.items():
    s = switch(BR, u)
    t = [r for r, v in BR.val.items() if (v.startswith("TCAN") or v.startswith("SN65HVD"))
         and {BR.net(r, 7), BR.net(r, 6)} == set(s["high"])]
    xc[arm] = t[0] if len(t) == 1 else None
    hi = dict(zip(s["pair"], s["high"]))
    check(xc[arm] and hi[ARMS[arm][0]] == BR.net(xc[arm], 7) and s["oe"] == "GND"
          and s["sel"] in (BR.net(DEC, 3), BR.net(DEC, 5), BR.net(DEC, 6)),
          "%s: select high (decoder output idle) joins the pair to transceiver %s, H on CANH" % (arm, xc[arm]))
for t in sorted(set(xc.values())):
    rs = BR.net(t, 8)
    check(BR.pulled(rs, "GND") and BR.net(t, 3) == "+3V3D",
          "%s: mode pin pulled low by %s (normal, bus biased) on the always-on 3.3 V" % (t, BR.pulled(rs, "GND")))

print("1  one arm selected")
want = {"pedal arm": 6, "knee arm": 5, "motors (bus A)": 3}      # Y1 (A alone), Y2 (B alone), Y3 (both)
check(a == "SEL_PED" and b == "SEL_LEV" and all(switch(BR, SW[arm])["sel"] == BR.net(DEC, p) for arm, p in want.items())
      and len({BR.net(DEC, p) for p in want.values()}) == 3,
      "SEL_PED alone -> pedal arm, SEL_LEV alone -> knee arm, both -> motors; one output each")
for arm, u in SW.items():
    s = switch(BR, u)
    check(set(s["low"]) == set(FL), "%s: select low joins the pair to the hub's flashing port (%s.10 / .9)" % (arm, HUB))
check(len(BR.on(FL[0])) == 4 and len(BR.on(FL[1])) == 4, "nothing else on the flashing port: %s" % BR.on(FL[0]))

print("2  polarity end to end")
for arm, u in SW.items():
    s = switch(BR, u)
    lo = dict(zip(s["pair"], s["low"]))
    check(lo[ARMS[arm][0]] == FL[0] and lo[ARMS[arm][1]] == FL[1], "brain, %s: hub D+ on %s, D- on %s" % ((arm,) + ARMS[arm]))
check((CN.net("J2", 3), CN.net("J2", 4)) == ARMS["pedal arm"] and (CN.net("J3", 3), CN.net("J3", 4)) == ARMS["knee arm"],
      "connector board: J2 / J3 ways 3, 4 are the arm's H, L (the ribbon ways are checked by test_connector_board)")
check((LV.net("J1", 3), LV.net("J1", 4)) == ("CAN_H", "CAN_L") and LV.net("J1", 2) == "GND" == CN.net("J2", 2),
      "lever board: J1 ways 3, 4 are H, L and way 2 ground, as J2 / J3 of the connector board")
FAR = {"connector board": (CN, "CANA_H", "CANA_L"), "lever board": (LV, "CAN_H", "CAN_L")}
FSW = {}
for name, (bd, h, l) in FAR.items():
    u = [r for r, v in bd.val.items() if v.startswith("TS3USB221") and {bd.net(r, 8), bd.net(r, 7)} == {h, l}]
    mcu = bd.find("CH32V203C8")
    FSW[name] = (u[0] if len(u) == 1 else None, mcu)
    s = switch(bd, u[0])
    lo = dict(zip(s["pair"], s["low"]))
    check(lo[h] == bd.net(mcu, 43) and lo[l] == bd.net(mcu, 42),           # LQFP48: 42 PB6 USBFS_DM, 43 PB7 USBFS_DP
          "%s: H -> %s.43 (PB7, D+), L -> %s.42 (PB6, D-)" % (name, mcu, mcu))

print("3  a far board in reset")
for name, (bd, h, l) in FAR.items():
    u, mcu = FSW[name]
    s = switch(bd, u)
    check(bd.pulled(s["sel"], "GND") and any(e.startswith(mcu + ".") for e in bd.on(s["sel"]))
          and (s["oe"] == "GND" or bd.pulled(s["oe"], "GND")),
          "%s: switch on and on the USB side (select pulled low by %s)" % (name, bd.pulled(s["sel"], "GND")))
    r = [x for x, v in bd.val.items() if v.startswith("120R") and {bd.net(x, 1), bd.net(x, 2)} == set(s["high"])]
    check(len(r) == 1 and all(len(bd.on(n)) == 2 for n in s["high"]),
          "%s: the terminator %s is only on the switch's other side" % (name, r))
    t = bd.find("TCAN3413", p7=h, p6=l)
    q = [x for x, v in bd.val.items() if v.startswith("AO3401") and bd.net(x, 3) == bd.net(t, 3)] if t else []
    check(t and len(q) == 1 and bd.net(t, 5) == bd.net(t, 3) and bd.pulled(bd.net(q[0], 1), bd.net(q[0], 2))
          and any(e.startswith(mcu + ".") for e in bd.on(bd.net(q[0], 1))),
          "%s: transceiver %s (high impedance unpowered) has its supply behind %s, gate pulled off" % (name, t, q))
    c = bd.find("LMV331")
    boot = bd.net(mcu, 44)
    sense = bd.net(c, 3)
    div = sorted(x for (x, p), n in bd.pin.items() if n == sense and x[0] == "R")
    far = {bd.net(x, 1) if bd.net(x, 2) == sense else bd.net(x, 2) for x in div}
    check(c and bd.net(c, 4) == boot and bd.pulled(boot, "+3V3") and len(bd.on(boot)) == 3 and far == {h, "GND"},
          "%s: boot pin = comparator on the H wire (divider %s), pulled up: H low or floating -> loader, "
          "H biased -> application" % (name, div))

print("4  the lever chain")
check(all(LV.net("J1", w) == LV.net("J2", w) for w in (2, 3, 4)) and LV.val.get("J1") == LV.val.get("J2"),
      "J1 -> J2: ground and the pair straight through, same plug")
q = [x for x, v in LV.val.items() if v.startswith("AO3401") and LV.net(x, 3) == LV.net("J2", 1)]
gate = LV.net(q[0], 1) if q else "?"
n = [x for x, v in LV.val.items() if v.startswith("2N7002") and LV.net(x, 3) == gate]
en = LV.net(n[0], 1) if n else "?"
check(len(q) == 1 and LV.net(q[0], 2) == LV.net("J1", 1) and LV.pulled(gate, LV.net("J1", 1)) and len(n) == 1
      and LV.pulled(en, "GND") and any(e.startswith("U3.") for e in LV.on(en)),
      "the next board's 5 V is behind %s, off until this board's MCU raises %s (pulled low by %s)"
      % (q, en, LV.pulled(en, "GND")))

print("PASS" if not FAILS else "FAIL: %d" % len(FAILS))
sys.exit(1 if FAILS else 0)
