"""Does each board's CAD actually render the board that was ROUTED?

    python3.12 elec/cad_geom_check.py            # every board
    python3.12 elec/cad_geom_check.py optical    # one

⚠ WHAT THIS REPLACED, AND WHY IT HAD TO. The previous version compared the CAD's
hand-copied connector anchors with elec/<board>.py's placements -- the numbers layout is
GIVEN. A copy checked against its own source can only agree, and it did while:
  * the brain board's two panel connectors' bodies stopped 0.54 mm short of the edge
    (their COURTYARDS had been placed flush; a courtyard is the keep-out, not the part),
  * the 24 V barrel inlet faced along the board at the chassis rail (0 degrees, where
    that footprint's mouth is its local +Y) and the CAD drew it as a panel inlet,
  * and the USB-C hole was cut 7.85 mm above the receptacle.
The user's words for the gap: "your validation passes didn't cover accurately rendering
each board in CAD". Right -- DRC checks copper against the netlist, the overlap gate checks
solids against solids, and nothing ever compared the CAD's board with the real one.

WHAT THIS DOES. elec/geom/<board>.geom.json is the ROUTED board read back (export_geom.py,
run by finish.py). The comparison itself is cadkit's (`cadkit/board_check.py`): every
routed part's body must land on CAD material, the board must not be mirrored, and the
plate's cutouts must match the routed board's. It finds each board's pose for itself, so
the only thing this file has to know is WHICH solid the assembly draws for each board --
_cad() below -- plus the one check that is ours alone (the UI deck's placement rule).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from cadkit import board_check as _CHK                # noqa: E402

from src import board_geom as BG                      # noqa: E402


def _cad(board):
    """(solid, ink): the board's CAD solid, whole -- plate plus every part -- and the
    LETTERING the assembly places for it, both in the same frame. The ink comes from the
    function the build itself calls, so a board whose lettering never reaches the
    assembly has nothing to hand over here and fails."""
    if board == "output_panel":
        from src import electronics as EL
        # J8 is drawn as its own part (screw_terminal, output_panel_term), not in the board
        # solid. R1 passed without it only because J8's probe landed on a neighbour's body.
        sol = EL.output_panel()
        for v in EL.output_panel_term().values():
            sol = sol.union(v)
        return sol, EL.output_panel_silk()
    if board == "motor_ctrl":
        from src import electronics as EL
        return EL.motor_ctrl(), EL.motor_ctrl_silk()
    if board == "ui_board":
        from src import ui_panel as UIP
        return UIP.ui_pcb(), UIP.ui_silk()
    if board == "can_tee":
        from src import electronics as EL
        return EL.tee_pcb(0.0, 0.0), EL.tee_silk(0.0, 0.0)
    if board == "pi_cap":
        from src import electronics as EL
        return EL.pi_cap(), EL.pi_cap_silk()
    if board == "optical":
        from src import optical_pickup as OP
        return OP.opt_pcb(), OP.opt_silk()
    if board == "fret_led":
        # the v2 deck's one fret board, as src/fret_light places the routed geom
        from src import fret_light as FL
        return FL.pcb("all"), FL.silk("all")
    if board == "connector_board":
        # the new connector board (src/new_boards_view.py), in its own frame, with the MX15EDGK
        # plugs src/pluggable_terminal.py seats in J4 / J5 / J11-J20 -- drawn as their own
        # part, so added here as output_panel's J8 is (lead, 2026-11-14)
        from src import new_boards_view as NB
        from src import pluggable_terminal as PT
        sol, ink = NB._parts(board)
        for v in PT.parts(board).values():
            sol = sol.union(v)
        return sol, ink
    if board == "optical_board":
        # optical R2 from the routed geom, by the function src/new_boards_view.py draws it with -- WITH its ribbon
        # header J4, which the view leaves out of the board's solid only because src.deck_v2_region draws the
        # header and its socket together (new_boards_view.SKIP)
        from src import new_boards_view as NB
        return NB.BOARDS.solid(board), NB.BOARDS.ink(board)
    if board == "brain_board":
        # the brain board as src/new_boards_view.py draws it from the routed geom (the CM5, its
        # plugs and the endplate-reaching courtyards are separate parts and not judged here)
        # J8 with its seated plug is drawn as its own part (src/pluggable_terminal.py), so it is added
        # here as the connector board's are. Until 2026-12-08 the check passed without it only because
        # J8's probe landed on U2's body, which then stood in the plug's way; U2 moved and it showed.
        from src import new_boards_view as NB
        from src import pluggable_terminal as PT
        sol, ink = NB._parts(board)
        for v in PT.parts(board).values():
            sol = sol.union(v)
        return sol, ink
    raise KeyError(board)


# lever_sensor and the four leg_pogo boards left with the knee lever and the leg (lead,
# 2026-11-17): both get redesigned for the direct body, and their CAD comes back with them.
# foot_led_a / _b left with the v1 chassis they lit (round 3; the board was deferred).
# "optical" (the wide board) left 2026-12-08 (lead): superseded by optical_board, the only one the instrument
# draws; its cable hole was not drawn through the old plate. The flash bench still uses the R1.
BOARDS = ("output_panel", "motor_ctrl", "can_tee",
          "pi_cap", "ui_board", "fret_led", "connector_board", "brain_board",
          "optical_board")


def _ui_rule_check():
    """Does the UI board's routed switch land where the deck's placement rule says?

    src/ui_panel.py owns the rule -- the inputs either side of the display on its Y
    (2026-10-30) -- and
    elec/ui_board.py places SW1 from it. Nothing downstream compares the
    two: the CAD draws the ROUTED switch, so if the placement drifted the deck's hole
    would drift with it, silently and consistently. This is the one check that reads
    both. It lives here rather than in ui_panel because ui_panel is on the generator's
    own import path, and an assertion there deadlocks the pipeline it is checking."""
    from src import ui_panel as UIP
    kx, ky = UIP.routed("SW1")
    wx, wy = UIP.knob_x(), UIP.input_y()
    off = max(abs(kx - wx), abs(ky - wy))
    if off > 0.05:
        print("   ui_board: the routed switch is at (%.3f, %.3f) and the placement rule "
              "wants (%.3f, %.3f) -- %.3f off" % (kx, ky, wx, wy, off))
        return 1
    # ...and the power button's (ui_panel.power_x)
    px, py = UIP.routed("SW2")
    p_off = max(abs(px - UIP.power_x()), abs(py - wy))
    if p_off > 0.05:
        print("   ui_board: the routed power switch is at (%.3f, %.3f) and its rule "
              "wants (%.3f, %.3f) -- %.3f off" % (px, py, UIP.power_x(), wy, p_off))
        return 1
    bad = 0
    for complaint in UIP.check_posts():
        print("   ui_board: %s" % complaint)
        bad += 1
    if bad:
        return bad
    print("   ui_board: the routed switch is on the placement rule (%.3f off), and the "
          "cradle's four posts stand on bare board" % off)
    return 0


# Bodies drawn to their real shape that do not reach the board face at one end of their
# fab rectangle. Everything else must: the end probes COUNT on every board (strict_ends),
# so a part drawn turned, short or shifted fails here rather than being remarked on.
ENDS_OK = {
    "output_panel": {
        "J5": "the 6.35 mm jack's nose is its round bushing, on the jack's axis and clear "
              "of the board face; the fab rectangle is the plan view of it",
    },
    "brain_board": {
        "J5": "the same jack: its nose toward the panel edge is the round bushing, on the jack's "
              "axis and clear of the board face; the fab rectangle is the plan view of it",
    },
}


def _rev_silk(board):
    """Disagreements between a board's printed revision and its REV switch (0 or 1). A
    board with a switch must print that rev: optical R2 went out in the model reading
    'OPTICAL r1' because the labeller's default was never told otherwise."""
    rev = BG.REV.get(board)
    if rev is None:
        return 0
    found = [t["text"] for t in BG.load(board)["silk"]
             if t["text"].split()[-1:] and t["text"].split()[-1] in ("r1", "r2", "r3")]
    if [t.split()[-1] for t in found] == ["r%d" % rev]:
        return 0
    print("%-13s REV %d but the board prints %r" % (board, rev, found))
    return 1


# Optical R1, on the bench, goes on R2's mounts and lines up with the same strings (user,
# 2026-10-30). Each geom is framed on its own board centre, so the check takes the shift from PD1A.
# The M4 pilot's growth moved R2's two mounts 0.05 in each axis: R1's O4.4 still takes the M4.
_R1_FIT_HOLE = 0.05


def _r1_fit(board):
    """Optical R2's holes and detectors against R1's, the one thing R1 still has to match."""
    if board != "optical" or BG.REV["optical"] == 1:      # R1 against itself says nothing
        return 0
    r1 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rev1",
                                     "optical.geom.json"), encoding="utf-8"))
    r2 = BG.load(board)

    def mid(poly):
        xs, ys = [q[0] for q in poly], [q[1] for q in poly]
        return (max(xs) + min(xs)) / 2.0, (max(ys) + min(ys)) / 2.0

    fp1 = {f["ref"]: f for f in r1["footprints"]}
    # the frame is each board's own centre, and R2's outline is not R1's: PD1A sets the shift
    pd1 = next(f for f in r2["footprints"] if f["ref"] == "PD1A")
    dy = pd1["y"] - fp1["PD1A"]["y"]
    # R2's one extra hole is the cable hole; every R1 hole has its R2 hole, in the R1 frame
    mids2 = [mid(a) for a in r2["holes"]]
    pairs = [("hole %d" % k, min(mids2, key=lambda q: abs(q[0] - b[0]) + abs(q[1] - b[1] - dy)), b,
              _R1_FIT_HOLE + 0.0015) for k, b in enumerate(mid(a) for a in r1["holes"])]
    if len(r2["holes"]) != len(r1["holes"]) + 1:
        pairs.append(("hole count", (0, 0), (1e3, 0), 0.0))
    for f in r2["footprints"]:
        if f["ref"].startswith("PD"):
            f1 = fp1[f["ref"]]
            pairs.append((f["ref"], (f["x"], f["y"]), (f1["x"], f1["y"]), 0.0015))
    bad = 0
    for name, a, b, tol in pairs:
        if abs(a[0] - b[0]) > tol or abs(a[1] - b[1] - dy) > tol:
            print("   optical: R1 does not fit R2's %s: R2 %s, R1 %s" % (name, a, b))
            bad += 1
    return bad


def _cm5(board):
    """The brain board's CM5: DF40 pads on Raspberry Pi's CM5IO positions, holes cut,
    nothing under the module (elec/cm5_mech.py -- the 2026-11-14 swapped-connector bug)."""
    if board != "brain_board":
        return 0
    import cm5_mech
    bad = cm5_mech.check(json.load(open(os.path.join(HERE, "geom", "brain_board.geom.json"))))
    for b in bad:
        print("   brain_board CM5: " + b)
    return len(bad)


def check(board, verbose=True):
    solid, ink = _cad(board)
    return _cm5(board) + _rev_silk(board) + _r1_fit(board) + _CHK.check(board, solid, BG.load(board), verbose=verbose,
                                         strict_ends=True, ends_ok=ENDS_OK.get(board), ink=ink)


def main(argv):
    bad = 0
    for b in (argv or BOARDS):
        try:
            bad += check(b)
        except Exception as exc:                  # a board the check cannot read is a
            print("%-13s COULD NOT CHECK: %s" % (b, exc))   # finding, not a pass
            bad += 1
        if b == "ui_board":
            try:
                bad += _ui_rule_check()
            except Exception as exc:
                print("   ui_board: COULD NOT CHECK THE SPACING RULE: %s" % exc)
                bad += 1
    print("\n%s" % ("every routed part is where the CAD draws it" if not bad
                    else "*** %d DISAGREEMENT(S) BETWEEN THE CAD AND THE ROUTED BOARDS ***"
                    % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
