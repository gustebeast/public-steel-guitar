"""The two parts between the optical board (R2) and the strings: a black COMB and a FILTER STRIP.

DRAFT, 2026-12-02 (bronner; the user asked to see them). Board frame, as elec/optical_board.py: origin
at the outline's centre, +X / +Y the instrument's, z = 0 the board's underside, parts on top from
z = thickness. src/new_boards_view.py poses both with the board.

WHAT THEY ARE FOR. R1's photodiodes took most of their light from their own emitter, sideways, and
the level moved with the room's lighting. The emitters are under the board now and shine up through
plated holes, so the board itself blocks the direct path; these two parts deal with what is left:

  * THE COMB stands on the board. Each emitter gets a round chimney, each photodiode its own cell,
    and every wall runs from the board to the strip above -- so no emitter's light reaches a
    photodiode without leaving the comb's top and coming back off a string. Each cell's outer wall
    leans in over its photodiode: the cell looks at its own string and not at the ceiling beyond
    the neighbour. Black, printed foot down (builds -Z -> +Z as drawn), 0.4 mm nozzle: the wall
    between a chimney and a cell is one 0.40 bead and the wall between two strings' cells 0.56 (the
    user allowed a finer nozzle for this part, 2026-12-01).
  * THE FILTER STRIP lies in the comb's top, over everything: one plain cut strip of infrared-pass
    acrylic (cut-on about 900 nm, 1.0 thick), no holes in it. The photodiodes are clear ones
    (VEMD8081, no daylight filter), so the strip is what removes the room's visible light. It
    sits ABOVE the walls, not on the photodiodes: lying on them it would carry emitter light
    sideways over the walls' feet.

HEIGHT. The strings' undersides are 4.0 above the board (optical_pickup.R2_STRING_GAP). The stack
tops out 2.70 above the board, 1.30 under the strings; the old board kept 1.10 between a string and
the tallest part under it (optical_pickup.PART_STRING_CLR).

THE PICK GUARD (2026-12-02, the user: the board's top -X of the photodiodes is bare now -- those parts
went underneath -- so a player can pick over it, and the comb should lie flat on the board and cover
it). The comb's foot is one flat face on the board: -X of the cells a plate GUARD_T thick, unbroken
(a pick meets plastic, not solder mask; the five rail probe pads are under it, and the guard comes
off to probe them: the user, 2026-12-02, "close the probe holes"). +X of the cells the small parts
that still stand on top (gate capacitors, ballasts, pull-downs) are covered by a shelf of the
ENDPLATE, not by the comb: see "shelf" in parts(). So the comb prints foot down (builds -Z -> +Z as
drawn) with nothing to bridge, and the strip drops into its open seat from above.

NOT DECIDED: how the comb is held down (drawn loose: a bead of glue at each end is the first guess),
the strip's exact material, and whether the lean is worth its printing trouble (a bench question).
"""
from __future__ import annotations

import json
import os

import cadquery as cq

_GEOM = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "elec", "geom", "optical_board.geom.json")

COMB_H = 1.70            # the walls, board top to the strip's underside
STRIP_T = 1.00           # the filter strip
RIM = 0.45               # the comb's rim beside the strip, up to the strip's top
END = 1.00               # comb past the outermost photodiode at the -Y end
END_PLUS = 0.45          # ...and at the +Y end, where the emitter regulator (U4) stands 0.66 on
RELIEF_H = 0.65          # pocket under the -X rim for each amplifier's bypass capacitor (0402, 0.5 tall)
RELIEF_CLR = 0.10
PD_CLR = 0.05            # round a photodiode's body
PD_POCKET_H = 0.60       # straight-walled part of a cell: the photodiode stands 0.48
CHIMNEY_D = 2.60         # over the 2.3 mm emitter hole
WALL_EMIT = 0.40         # chimney to cell: one bead of a 0.4 mm nozzle
LEAN = 1.00              # how far a cell's outer wall comes in over its photodiode by the top
X_TAPER = 0.35           # the cell's two X walls come in this much by the top
GUARD_T = 0.80           # the pick guard over the bare board -X of the cells: four 0.2 layers
SHELF_T = 1.60           # the endplate's shelf over the +X strip's parts (two 0.8 beads)
SHELF_CLR = 0.75         # its underside above the board: the tallest part there stands 0.55
SHELF_REACH = 0.70       # board +X edge to where the endplate begins at this height (measured: the gate overlap, 2026-12-02)
SHELF_GAP = 0.20         # shelf to the comb's rim
GUARD_GAP = 0.30         # guard to the nearest part left on top at the +Y end
EDGE_IN = 0.10           # the foot stops this far inside the board's edge
STACK_TOP = COMB_H + STRIP_T


def _load():
    g = json.load(open(_GEOM))
    fp = {f["ref"]: f for f in g["footprints"]}
    return g, fp


def dims() -> dict:
    """The figures the drawing is made from, measured off the routed board's geometry."""
    g, fp = _load()
    ems = sorted((fp["D%d" % i]["x"], fp["D%d" % i]["y"]) for i in range(1, 11))
    pds = [fp[r]["fab"] for r in fp if r.startswith("PD")]
    x0 = min(b[0] for b in pds) - PD_CLR
    x1 = max(b[1] for b in pds) + PD_CLR
    y0 = min(b[2] for b in pds) - PD_CLR
    y1 = max(b[3] for b in pds) + PD_CLR
    cells = sorted((b[2] - PD_CLR, b[3] + PD_CLR) for b in pds)
    gaps = [b[0] - a[1] for a, b in zip(cells, cells[1:])]
    wall_next = min(v for v in gaps if v < 1.5)          # between two strings' cells
    box = (x0 - RIM, x1 + RIM, y0 - END, y1 + END_PLUS)
    under = [(f["ref"], f["fab"]) for f in g["footprints"]
             if f["side"] == "F" and not f["ref"].startswith("PD") and f.get("fab")
             and f["fab"][1] > box[0] and f["fab"][0] < box[1] and f["fab"][3] > box[2] and f["fab"][2] < box[3]]
    assert not under, "a part is under the comb's cells: %s" % under
    hw = g["outline_mm"][0] / 2.0 - EDGE_IN
    plate = [(f["ref"], f["fab"]) for f in g["footprints"]
             if f["side"] == "F" and f.get("fab") and not f["ref"].startswith("PD")
             and f["fab"][3] > box[2] and f["fab"][2] < box[3] and not (f["fab"][1] > box[0] and f["fab"][0] < box[1])]
    low = [(r, b) for r, b in plate if not r.startswith("TP")]
    # the +Y end's regulators and their capacitors stay on top (the ribbon header is under them):
    # the guard stops short of the first of them
    north = [b for _, b in low if b[0] <= box[1]]
    guard_y1 = min([b[2] for b in north] + [box[3] + GUARD_GAP]) - GUARD_GAP
    assert guard_y1 > max(y for _, y in ems) + 2.5, "a part stands on top -X of the cells, among the strings: %s" % [
        r for r, b in low if b[0] <= box[1] and b[2] < max(y for _, y in ems) + 2.5]
    low = [(r, b) for r, b in low if b[0] > box[1]]
    return dict(t=g["thickness_mm"], ems=ems, pds=pds, x=(x0, x1), y=(y0, y1), wall_next=wall_next,
                under=[b for _, b in low], hw=hw, guard_y1=guard_y1)


def parts() -> dict:
    """{"comb": solid, "filter": solid}, board frame."""
    d = dims()
    t = d["t"]
    (px0, px1), (py0, py1) = d["x"], d["y"]
    bx0, bx1 = px0 - RIM, px1 + RIM
    by0, by1 = py0 - END, py1 + END_PLUS
    comb = (cq.Workplane("XY").box(bx1 - bx0, by1 - by0, STACK_TOP, centered=False)
            .translate((bx0, by0, t)))
    # the strip's seat: everything inside the rim, above the walls
    sx0, sx1, sy0, sy1 = bx0 + RIM, bx1 - RIM, by0 + RIM, by1 - RIM
    seat = (cq.Workplane("XY").box(sx1 - sx0, sy1 - sy0, STRIP_T + 0.01, centered=False)
            .translate((sx0, sy0, t + COMB_H)))
    comb = comb.cut(seat)
    strip = (cq.Workplane("XY").box(sx1 - sx0 - 0.2, sy1 - sy0 - 0.2, STRIP_T, centered=False)
             .translate((sx0 + 0.1, sy0 + 0.1, t + COMB_H)))
    ey = {round(y, 3): x for x, y in d["ems"]}
    for ex, eyy in d["ems"]:
        comb = comb.cut(cq.Workplane("XY").circle(CHIMNEY_D / 2.0).extrude(COMB_H + 0.02)
                        .translate((ex, eyy, t - 0.01)))
    for fx0, fx1, fy0, fy1 in d["pds"]:
        x0, x1, y0, y1 = fx0 - PD_CLR, fx1 + PD_CLR, fy0 - PD_CLR, fy1 + PD_CLR
        cy = (y0 + y1) / 2.0
        own = min(d["ems"], key=lambda e: abs(e[1] - cy))[1]      # this photodiode's string line
        inner_is_low = own < cy                                   # the emitter is on its -Y side
        # the wall to the chimney is WALL_EMIT whatever the body's clearance came to
        lim = own + (CHIMNEY_D / 2.0 + WALL_EMIT) * (1 if inner_is_low else -1)
        if inner_is_low:
            y0 = max(y0, lim)
        else:
            y1 = min(y1, lim)
        comb = comb.cut(cq.Workplane("XY").box(x1 - x0, y1 - y0, PD_POCKET_H + 0.01, centered=False)
                        .translate((x0, y0, t - 0.01)))
        ty0, ty1 = (y0, y1 - LEAN) if inner_is_low else (y0 + LEAN, y1)
        tx0, tx1 = x0 + X_TAPER, x1 - X_TAPER
        h = COMB_H - PD_POCKET_H
        funnel = (cq.Workplane("XY").workplane(offset=t + PD_POCKET_H)
                  .center((x0 + x1) / 2.0, (y0 + y1) / 2.0).rect(x1 - x0, y1 - y0)
                  .workplane(offset=h + 0.01)
                  .center((tx0 + tx1) / 2.0 - (x0 + x1) / 2.0, (ty0 + ty1) / 2.0 - (y0 + y1) / 2.0)
                  .rect(tx1 - tx0, ty1 - ty0).loft(combine=True))
        comb = comb.cut(funnel)
    # the pick guard: the foot carried out to the board's two long edges
    hw = d["hw"]
    guard = (cq.Workplane("XY").box(bx0 + hw, d["guard_y1"] - by0, GUARD_T, centered=False).translate((-hw, by0, t)))
    comb = comb.union(guard)
    # THE SHELF over the +X strip's parts (the user, 2026-12-02: "the comb can't extend +x because there
    # are components in the way. We can cover that section by extending the endplate with a 1.6mm thick
    # shelf"). A STAND-IN for that extension, drawn here so the stack can be seen whole: from the
    # endplate's face (SHELF_REACH past the board's +X edge) to the comb's rim, SHELF_CLR above the board.
    shelf = (cq.Workplane("XY").box(hw + EDGE_IN + SHELF_REACH - bx1 - SHELF_GAP, by1 - by0, SHELF_T, centered=False)
             .translate((bx1 + SHELF_GAP, by0, t + SHELF_CLR)))
    return {"comb": comb, "filter": strip, "shelf": shelf}


if __name__ == "__main__":
    d = dims()
    p = parts()
    print("comb x %.2f..%.2f  y %.2f..%.2f  top %.2f above the board" % (
        d["x"][0] - RIM, d["x"][1] + RIM, d["y"][0] - END, d["y"][1] + END_PLUS, STACK_TOP))
    print("wall between two strings' cells %.2f, chimney to cell %.2f" % (d["wall_next"], WALL_EMIT))
    print("volume: comb %.0f mm3, strip %.0f mm3" % (p["comb"].val().Volume(), p["filter"].val().Volume()))
