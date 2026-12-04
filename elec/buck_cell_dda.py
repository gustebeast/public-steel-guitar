"""The LMR33630 in its DDA package (HSOIC-8 with PowerPAD), and the parts that stand against it.

The same regulator, circuit and inductor as elec/buck_cell.py's RNX cell, in the package
that HAS a thermal pad. Why (2026-12-03, the v2 fret board's M25): the RNX has none, and
with all 100 channels at full white the fret board's buck was estimated at 113 C against
125 C operating. TI's copper curve for the DDA on four layers is about 30 C/W (SNVSAN3F
figure 9-3; 42.9 C/W on the JEDEC board) against the RNX's 50 to 63: about 84 C. It is also
the cheaper and the better stocked part (JLCPCB 2026-12-03: 7,058 of LMR33630BDDAR at
$0.82 against 260 of the BRNXR at $2.34).

Everything not named here is buck_cell's: this module is that one with the package changed,
so a board says `import buck_cell_dda as BC` and nothing else.

PINOUT, SNVSAN3F Table 6-1, DDA column: 1 PGND, 2 VIN, 3 EN, 4 PG, 5 FB, 6 VCC, 7 BOOT,
8 SW, thermal pad = AGND (KiCad pad 9). ONE VIN / PGND pair, not the RNX's two, so there
is one small input capacitor (CIN_A) and no link under the package.

FRAME, as buck_cell: +x is the way the inductor goes, y is KiCad's turned over, the origin
is the pad centroid (= the footprint's origin here). At rot 0 the lands are 1.55 x 0.60 at
x +-2.70: PGND y +1.905, VIN +0.635, EN -0.635, PG -1.905 on the -x side; SW +1.905,
BOOT +0.635, VCC -0.635, FB -1.905 on the +x side. Pad 9 is 2.95 x 4.90 of copper with a
2.71 x 3.40 mask opening and 2.60 x 3.10 of paste. An 0402 at rot 90 has pad 1 at -y and
pad 2 at +y, 0.48 either side; at rot 270 the other way up.
"""
from __future__ import annotations

from buck_cell import *                     # noqa: F401,F403 -- the rest of the cell's API
import buck_cell as _RNX
from buck_cell import at, L1_LAND, SW_W, V24_MAX

U_VALUE = "LMR33630BDDAR"
U_LCSC = "C544370"
U_FP = "Steel:Texas_DDA0008_HSOP-8-1EP_3.9x4.9mm_P1.27mm"
U_PINS = 9
U_FSW = 1.4e6
# what a board wires: role -> pins
U_NETS = {"GND": (1, 9), "VIN": (2, 3), "PG": (4,), "FB": (5,), "VCC": (6,), "BOOT": (7,),
          "SW": (8,)}
U_SW_PIN, U_VIN_PINS = 8, (2,)

PIN_X, PAD_Y = 2.70, 1.905                  # the lands' centres; the pitch is 1.27
COL = 4.50                                  # the 0402 column either side of the package

# role -> (dx, dy, rot)
CORE = {
    # VIN (pad 1, at -y) on pin 2's line and ground on pin 1's: the hot loop is the two
    # 1.0 mm strips to the lands, on the part's own layer, no via in it
    "CIN_A": (-COL, +1.27, 90.0),
    # BOOT on pin 7's line, the switch side on pin 8's: SW runs over that pad on its way out
    "CBOOT": (+COL, +1.27, 90.0),
    # VCC (pad 1, at +y) on pin 6's line, its ground pad below it with the stitcher's via
    "CVCC": (+COL, -1.115, 270.0),
    # the divider in a row under the package, FB pads uppermost on one 2.4 mm strip that
    # ends at pin 5: FB is the one high-impedance node here
    "RFBT": (+2.70, -3.70, 90.0),           # pad 1 the rail (at -y), pad 2 FB
    "RFBB": (+1.50, -3.70, 270.0),          # pad 1 FB (at +y), pad 2 ground
    "RFBP": (+0.30, -3.70, 270.0),
}
FB_Y = -3.70 + 0.48

L1_DX = 8.30                 # 0.58 between the inductor's courtyard and the 0402 column's
BULK = {
    "CIN_1": (-6.40, 0.0, 90.0),
    "CIN_2": (-9.00, 0.0, 90.0),
    "L1": (L1_DX, 0.0, 0.0),
    "COUT_1": (+12.50, 0.0, 90.0),
    "COUT_2": (+15.10, 0.0, 90.0),
    "COUT_HF": (+17.00, 0.0, 90.0),
}
X_MIN, X_MAX = -10.30, +17.50
SLAB_Y, SLAB_W = 2.70, 2.60                 # the input ground slab: 1.40 .. 4.00
VIN_Y = 0.15
TP_IN_X = -10.90                            # a board's 24 V test pad stub, clear of the slab's end


def copper(origin, turn, v_in="+24V", v_out=None, v_cc="BUCK_VCC"):
    """BOARD_NOTES["tracks"] entries, as buck_cell.copper()."""
    def run(net, w, *pts, layer="F.Cu"):
        return (net, layer, w, [at(origin, turn, x, y)[:2] for x, y in pts])
    lx = L1_DX - L1_LAND
    c1, c2 = BULK["CIN_1"][0], BULK["CIN_2"][0]
    out = [
        # the switch node: out of pin 8, over the bootstrap capacitor's own pad, into the
        # inductor's near land. A track, never a heatsink.
        run("SW", SW_W, (PIN_X, PAD_Y), (COL, 1.80), (lx, 1.80)),
        run("BOOT", 0.25, (PIN_X, 0.635), (COL, 0.79)),
        run(v_cc, 0.25, (PIN_X, -0.635), (COL, -0.635)),
        # feedback: pin 5 down to the strip, the strip along the three FB pads
        run("FB", 0.20, (PIN_X, -PAD_Y), (PIN_X, FB_Y), (0.30, FB_Y)),
        # PGND: into the thermal pad on one side and out to the capacitor and the slab on
        # the other, as wide as the land
        run("GND", 0.60, (-1.20, PAD_Y), (-COL, PAD_Y), (-5.30, 2.30)),
        run("GND", SLAB_W, (-5.30, SLAB_Y), (c2, SLAB_Y)),
        # VIN: land to capacitor to the rail that takes the bulk in; EN (pin 3) on VIN's land
        run(v_in, 0.50, (PIN_X * -1, 0.635), (-COL, 0.70), (-5.30, VIN_Y)),
        run(v_in, 0.90, (-5.30, VIN_Y), (c2, VIN_Y)),
        run(v_in, 1.00, (c1, VIN_Y), (c1, -1.475)),
        run(v_in, 1.00, (c2, VIN_Y), (c2, -1.475)),
        run(v_in, 0.30, (-3.20, 0.635), (-3.20, -0.635)),
        # the pad's heat on the part's own face: TI's figure 10-2 runs the pad straight out
        # into a ground "heatsink" area. Out of the pad's +y end between PGND's land and
        # SW's (0.43 from the switch land), into the heat band and its eleven vias.
        run("GND", 3.00, (0.0, 1.00), (0.0, _RNX.HEAT_Y)),
        # ...and on the back: a plate under the package into the band there
        run("GND", 3.00, (0.0, -1.00), (0.0, _RNX.HEAT_Y), layer="B.Cu"),
    ]
    if v_out:
        out += [
            run(v_out, 1.00, (L1_DX + L1_LAND, -1.30), (BULK["COUT_2"][0], -1.475)),
            run("GND", 1.00, (BULK["COUT_1"][0], 1.60), (BULK["COUT_2"][0], 1.60)),
        ]
    return out


# ⚠ THE PAD'S VIAS ARE UNDER THE MASK, NOT IN THE PASTE. The copper is 4.90 tall and the
# mask opening 3.40, so y +-2.05 is covered copper 0.35 clear of the opening: an open
# barrel there takes no solder off the pad (cadkit quality A12).
PAD_VIAS = tuple((x, y) for y in (+2.05, -2.05) for x in (-0.90, 0.0, +0.90))


def vias(origin, turn, v_in="+24V"):
    """[(net, x, y)]: six under the thermal pad's masked ends, two in the input slab."""
    gnd = list(PAD_VIAS) + [(-7.70, 3.30), (-5.40, 3.30)]
    return [("GND",) + at(origin, turn, x, y)[:2] for x, y in gnd]


STITCH_EXCEPTIONS = ("U10.1", "U10.9")

HEAT_Y = _RNX.HEAT_Y
HEAT_X = (-7.70, +10.20)
HEAT_VIAS_X = (-7.00, -5.50, -4.00, -2.50, -1.00, 0.50, 4.20, 5.70, 7.20, 8.70, 10.20)


def heat_copper(origin, turn):
    a = at(origin, turn, HEAT_X[0], HEAT_Y)[:2]
    b = at(origin, turn, HEAT_X[1], HEAT_Y)[:2]
    return [("GND", "F.Cu", 2.00, [a, b]), ("GND", "B.Cu", 2.00, [a, b])]


def heat_vias(origin, turn):
    return [("GND",) + at(origin, turn, x, HEAT_Y)[:2] for x in HEAT_VIAS_X]


def pin_volts(pogo_mpn, resistors, pogo_accepted=None):
    d = _RNX.pin_volts(pogo_mpn, resistors, pogo_accepted)
    d.pop(_RNX.U_VALUE)
    d[U_VALUE] = {
        "src": "TI LMR33630 datasheet SNVSAN3F, 7.1 absolute maximum ratings",
        "max": 38.0,                     # VIN; EN is tied to it and rated VIN + 0.3 V
        "pins": {
            "8": {"max": V24_MAX + 0.3, "why": "SW: VIN + 0.3 V"},
            "7": {"max": "none", "why": "BOOT is rated 5.5 V to SW, not to ground, and it "
                                        "is the regulator's own VCC that charges it"},
            "6": {"max": 5.5}, "5": {"max": 5.5}, "4": {"max": 22.0},
        }}
    return d
