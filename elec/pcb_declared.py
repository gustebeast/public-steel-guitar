"""DRC violations this project's boards accept ON PURPOSE, by shape.

`cadkit/pcbflow/finish.py` looks for this file beside the board generators and asks
`declared(board, vtype, refs)` about every violation; anything it does not accept stays a
violation. A count is not a check -- see cadkit.pcbflow.netcheck.classify_violations.
"""

# Every board here must state its pour clearance: cadkit's layout refuses one that leaves it
# to KiCad's 0.5 mm default (layout.zone_clearance_check). brain_board lost output_panel's 0.2
# in the merge and ran every pour at 0.5 with no word said (2026-11-24).
REQUIRE_ZONE_CLEARANCE = True


def optical_declared(vtype, refs):
    """The optical board's sensing cell: an IR emitter between its own two detectors.

    Declared because it cannot be loosened -- PD_DY is an optical parameter before it is
    a placement one, and widening it would let the cover shade the detectors it exists to
    protect. Only this shape, and only between a D and its OWN PDs.

    ⚠ RE-MEASURED 2026-09-29, AND THE BODIES DO NOT CLEAR. This docstring said "courtyards
    overlap 0.390, BODIES clear by 0.350 and copper by 0.200". Measured on the finished
    board, identically in all 20 pairs (every D against each of its own two PDs):

        bodies      -0.035 mm   THEY ABUT -- the fab outlines overlap by 35 um
        courtyards  -0.320 mm   overlap, which is what DRC reports
        copper      +0.475 mm   clear, against the 0.127 rule

    Copper -- the number that decides whether the board can be built -- is better than
    was claimed, by more than double. The body figure was wrong in the direction that
    matters: it asserted a 0.350 clearance that does not exist, and THIS DECLARATION IS
    THE ONLY THING STOPPING DRC FROM SAYING SO, which is exactly why it has to be right.

    The 35 um is accepted rather than fixed, and deliberately: PD_DY cannot widen (see
    above), the pads clear by 0.475 so the parts self-align to copper rather than to each
    other, and 35 um is inside the placement tolerance of any machine that will build
    this -- the bodies will sometimes touch and nothing is harmed when they do. It is an
    assembly note, not a defect. What would be a defect is a reader trusting 0.350.
    """
    import re as _re
    if vtype != "courtyards_overlap" or len(refs) != 2:
        return False
    # ⚠ TP8 AGAINST R30 IS DECLARED, AND A COURTYARD IS THE ONLY THING IT OVERLAPS.
    # TP8 is a bare bring-up pad on BOOT0: no paste, no part, nothing ever sits on it, so
    # the courtyard it carries reserves room for a body that does not exist. R30 is the
    # BOOT0 pull-down, which is WHY they are adjacent -- that resistor is at the pin, and
    # the pin's net has no copper anywhere else. Copper clears by 0.492 mm over the 0.127
    # rule (searched, and DRC reported no clearance violation), and R30's body is a 0402
    # 0.5 mm away from a 1.5 mm target, which a hand probe does not care about.
    # Named as a pair rather than waved through by footprint type on purpose: a genuine
    # courtyard overlap involving a test pad should still fail.
    if set(refs) == {"TP8", "R30"}:
        return True
    # optical R2, narrow board (2026-12-03): each string half's gate resistor Rg stands on top between its own
    # drain transistor Qd and the next half's, and the two courtyards meet at one corner -- the flow reports
    # the contact as an overlap of 0.000 mm2 (20 of them, one per half). The lands are 0.9 mm apart. Only
    # this pair, only within one half.
    g = [_re.fullmatch(r"(Rg|Qd)(\d+[AB])", r) for r in refs]
    if all(g) and {x.group(1) for x in g} == {"Rg", "Qd"} and g[0].group(2) == g[1].group(2):
        return True
    # ...and one string's two gate resistors, Rg<n>A / Rg<n>B, whose courtyards came to touch when each half's
    # group was nudged for the assembly spacing to the emitter switch between strings (2026-12-03, quality A34
    # passes: the parts themselves keep the assembler's room). Only the two halves of one string.
    if all(g) and {x.group(1) for x in g} == {"Rg"} and g[0].group(2)[:-1] == g[1].group(2)[:-1]:
        return True
    m = [_re.fullmatch(r"(D|PD)(\d+)([AB]?)", r) for r in refs]
    if not all(m):
        return False
    kinds = {x.group(1) for x in m}
    return kinds == {"D", "PD"} and m[0].group(2) == m[1].group(2)


def lever_declared(vtype, refs):
    """The lever sensor board's two bus connectors, J1 (in) above J2 (out), END TO END.

    Two S4B-PH-K-S in the 19.9 mm the board's height leaves (knee_lever.CONN_L): the
    bodies stand 0.1 apart and KiCad's courtyards, 0.5 round each body, overlap by 0.9.
    The parts clear and their copper clears by far more -- J1.4 and J2.1 are 4.0 apart
    centre to centre, two pin pitches. A courtyard and only this pair."""
    return vtype == "courtyards_overlap" and set(refs) == {"J1", "J2"}


def declared(board, vtype, refs):
    if board.endswith("lever_sensor"):
        return lever_declared(vtype, refs)
    return "optical" in board and optical_declared(vtype, refs)
