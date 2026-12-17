"""THE DRILL SOCKET'S FIRST PRINTS (user, 2026-12-05: the 6810 bearings arrived -- "testing the bearing fit as well
as the drill fit"). src.drill_socket is a concept with three fits nobody has printed:

  the JOURNAL   the socket's outside in the bearings' 50 bore, drawn 50.2 (the 608 pins' measured over-size, at 8)
  the POCKET    the sled's hole round the bearings' 65 outside, drawn 65.6 (an upright hole's 0.6 shrink)
  the TAPER     the socket's bore on the drill's own sleeve, drawn 0.6 over the calipered sleeve

ONE PLATE, PETG-GF, all standing on the face they stand on in the real parts:
  A  journal gauge   a stepped pin, wall as thick as the socket's: 50.0 at the top, then 50.1 / 50.2 / 50.3 / 50.4,
                     7 each (a bearing's width). Slide a bearing down it: the step it stops on is the answer.
  B  pocket gauge    a stepped hole: 65.9 at the top, then 65.8 / 65.7 / 65.6 / 65.5, 5 each, over a 1.6 lip under
                     the outer race like the sled's (push the bearing back out through it). Drop a bearing in.
  C  the socket      src.drill_socket's own, as drawn: the drill's sleeve in its taper (does it seat ~2 short of
                     its big end, does it wedge and let go), and a bearing on its 50.2 journal for real.
  D  the pinch ring  the socket's own, so the drill can be held in for a pull test (one M4 x 20, one M4 insert).
Steps count 1, 2, 3 .. FROM THE TOP as printed, on both gauges.

    python3.12 -m src.drill_socket_fit            sizes
    python3.12 -m src.drill_socket_fit --queue    the plate, to the print queue (step_files/petg-gf-dp-fit.step)
"""
from __future__ import annotations

import sys

import cadquery as cq

from . import drill_press as P
from . import drill_socket as S

B, LAYER = P.B, P.LAYER
JOURNAL_STEPS = tuple(S.BRG[1] + k / 10 for k in range(0, 5))        # 50.0 .. 50.4, top to bottom
POCKET_STEPS = tuple(S.BRG[0] + (4 - k) / 10 for k in range(0, 5))   # 65.4 .. 65.0, top to bottom (65.9 .. 65.5 all loose)
JOURNAL_STEP_L, POCKET_STEP_L = S.BRG[2], 5.0
GAUGE_WALL = 4.4                              # the socket's own wall is 4.2 .. 4.8
GAUGE_UP = (0.0, 0.0, 1.0)                    # both gauges are drawn as they print: the bed at z = 0


def _ring(od: float, idd: float, z0: float, z1: float) -> cq.Workplane:
    return (cq.Workplane("XY").circle(od / 2).circle(idd / 2).extrude(z1 - z0).translate((0, 0, z0)))


def journal_gauge() -> cq.Workplane:
    """The stepped pin: the widest step on the bed (on a 1.6 foot), the narrowest at the top."""
    idd = JOURNAL_STEPS[0] - 2 * GAUGE_WALL
    w = _ring(JOURNAL_STEPS[-1] + 6 * B, idd, 0.0, 4 * LAYER)
    z = 4 * LAYER
    for d in reversed(JOURNAL_STEPS):
        w = w.union(_ring(d, idd, z - 0.01, z + JOURNAL_STEP_L))
        z += JOURNAL_STEP_L
    return w


def pocket_gauge() -> cq.Workplane:
    """The stepped hole: the lip on the bed, the tightest step over it, the widest at the top."""
    od = POCKET_STEPS[0] + 2 * GAUGE_WALL
    h = S.LIP + len(POCKET_STEPS) * POCKET_STEP_L
    w = cq.Workplane("XY").circle(od / 2).extrude(h)
    w = w.cut(cq.Workplane("XY").circle(S.BRG[0] / 2 - S.RACE - 0.1).extrude(h + 1).translate((0, 0, -0.5)))
    z = S.LIP
    for d in reversed(POCKET_STEPS):
        w = w.cut(cq.Workplane("XY").circle(d / 2).extrude(POCKET_STEP_L + 0.01).translate((0, 0, z)))
        z += POCKET_STEP_L
    return w


def plate() -> list:
    """(name, solid, build direction, material) for the queue."""
    return [("dp_fit_pocket", pocket_gauge(), GAUGE_UP, "petg-gf"),       # round 2 (12-05): the journal gauge and the
            ("dp_socket", S.socket(0.0), S.SOCKET_UP, "petg-gf")]         # pinch ring are answered, not reprinted


if __name__ == "__main__":
    for n, w, up, _m in plate():
        bb = w.val().BoundingBox()
        print(f"{n:16s} {w.val().Volume() / 1000:5.1f} cm3  {len(w.solids().vals())} solid  "
              f"{bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f}  builds toward {up}")
    print("journal steps, top to bottom:", JOURNAL_STEPS, f"({JOURNAL_STEP_L} each)")
    print("pocket steps, top to bottom: ", POCKET_STEPS, f"({POCKET_STEP_L} each)")
    if "--queue" in sys.argv:
        from cadkit import print_queue as pq
        from cadkit.orientation import PrintOrientation as PO
        items = [(n, w, PO.from_build_dir(up, "src.drill_socket_fit / src.drill_socket.UP"), m) for n, w, up, m in plate()]
        print("queued", pq.export_plate("dp_fit", items, note="drill socket fit, round 2: pocket gauge 65.4..65.0, the socket on its fingers with a 50.1 journal", by="branner"))
