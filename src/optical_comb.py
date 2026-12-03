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

HEIGHT. The strings' undersides are 4.0 above the board (optical_pickup.R2_STRING_GAP). The strip's
top is 2.70 above the board and the lips over its edges 3.05, 0.95 under the strings; the old board
kept 1.10 between a string and the tallest part under it (optical_pickup.PART_STRING_CLR).

THE PICK GUARD (2026-12-02, the user: the board's top -X of the photodiodes is bare now -- those parts
went underneath -- so a player can pick over it, and the comb should lie flat on the board and cover
it). The comb's foot is one flat face on the board: -X of the cells a plate GUARD_T thick, unbroken
(a pick meets plastic, not solder mask; the five rail probe pads are under it, and the guard comes
off to probe them: the user, 2026-12-02, "close the probe holes"). +X of the cells the small parts
that still stand on top (gate capacitors, ballasts, pull-downs) are covered by a shelf of the
ENDPLATE, not by the comb: see shelf(). So the comb prints foot down (builds -Z -> +Z as
drawn) with nothing to bridge, and the strip drops into its open seat from above.

THE STRIP IS HELD BY LIPS, NOT GLUE (the user, 2026-12-02: "add 45 lips on the comb that hold it in place
physically ... such that it doesn't mess with the optics"). The seat is open at the -Y end; the strip
slides in under a 45-degree lip on each long rim and stops under the +Y end's. The lips are LIP wide,
the width the cells' X walls already come in by at the top (X_TAPER), so they cover wall, not opening.
They add LIP to the stack: its top is 3.05 above the board, 0.95 under the strings.

NOT DECIDED: how the comb is held down (drawn loose: a bead of glue at each end is the first guess),
what stops the strip sliding back out of the open -Y end, the strip's exact material, and whether the lean is worth its printing trouble (a bench question).
"""
from __future__ import annotations

import json
import os

import cadquery as cq

_GEOM = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "elec", "geom", "optical_board.geom.json")

COMB_H = 1.70            # the walls, board top to the strip's underside
STRIP_T = 1.00           # the filter strip
RIM = 0.80               # the comb's rim beside the strip, up to the strip's top: two 0.4 beads (the user,
                         # 2026-12-02: "the two bead width quality bar")
RIM_FOOT = 0.45          # ...except the +X rim's FOOT: the +X strip's parts start 0.69 from the cells, so that
RIM_FOOT_H = 0.65        # rim is this wide up to here (the tallest part beside it stands 0.55) and comes out
                         # at 45 degrees to the full RIM above. Its other walls are not ours to widen: 0.56
                         # between two strings' cells (the photodiodes' pitch), 0.40 chimney to cell.
# (the comb runs to the board's -Y edge: the user, 2026-12-02, "fill this space (minus a hole for the
# filter to enter)" -- the strip's seat and its mouth run out through that end)
END_PLUS = 0.80          # ...and at the +Y end, where the emitter regulator (U4) stands 0.66 on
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
SHELF_CLR = 1.16         # its underside above the board. Set so the shelf's TOP is the endplate's top there (z 14.60
                         # in the instrument, measured off the built endplate; the board's top is at 11.84): the user,
                         # 2026-12-02, "match the endplate +z extent". The tallest part under it stands 0.55.
SHELF_REACH = 0.55       # board +X edge to the endplate's joint face (x -20.2 in the instrument)
SHELF_GAP = 0.20         # shelf to the comb's rim
TOE_CLR = 0.10           # the wall's foot round a land that reaches under it
TOE_H = 0.40             # ...and over it: copper, solder, no lead
ROOF_T = 0.80            # the +Y box's bridged roof: four 0.2 layers
NORTH_CLR = 1.75         # the shelf's underside over the +Y end's parts: the SOT-89 regulator stands 1.6
GUARD_GAP = 0.30         # guard to the nearest part left on top at the +Y end
EDGE_IN = 0.10           # the foot stops this far inside the board's edge
MOUTH_END = 1.00         # the mouth's -Y end past the outermost photodiode
LIP = 0.35               # the rims' lips over the strip's edges: X_TAPER wide, so none overhangs a cell's opening
SEAT_CLR = 0.05          # strip to lip
STACK_TOP = COMB_H + STRIP_T


def _load():
    g = json.load(open(_GEOM))
    fp = {f["ref"]: f for f in g["footprints"]}
    return g, fp


def dims(strict: bool = True) -> dict:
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
    box = (x0 - RIM, x1 + RIM_FOOT, -(g["outline_mm"][1] / 2.0 - EDGE_IN), y1 + END_PLUS)
    under = [(f["ref"], f["fab"]) for f in g["footprints"]
             if f["side"] == "F" and not f["ref"].startswith("PD") and f.get("fab")
             and f["fab"][1] > box[0] and f["fab"][0] < box[1] and f["fab"][3] > box[2] and f["fab"][2] < box[3]]
    assert not (strict and under), "a part is under the comb's cells: %s" % under
    hw = g["outline_mm"][0] / 2.0 - EDGE_IN
    plate = [(f["ref"], f["fab"]) for f in g["footprints"]
             if f["side"] == "F" and f.get("fab") and not f["ref"].startswith("PD")
             and f["fab"][3] > box[2] and f["fab"][2] < box[3] and not (f["fab"][1] > box[0] and f["fab"][0] < box[1])]
    low = [(r, b) for r, b in plate if not r.startswith("TP")]
    assert not (strict and [r for r, b in low if b[0] <= box[1]]), "a part stands on top -X of the cells: %s" % [
        r for r, b in low if b[0] <= box[1]]
    # THE +Y END, past the cells: the emitter regulator's group and the parts +X of the ribbon header
    # stay on top. The guard runs on to the board's +Y end beside them, up to GUARD_GAP from their
    # nearest LAND (the regulator's pins reach 1.3 past its body); they are under the shelf.
    # THE TWO Y ENDS ARE THE ENDPLATE'S (the user, 2026-12-02: "the comb doesn't extend to the edge of the
    # endplate. It should be fixed to match the endplate"): its raised band runs 1.0 past the board at
    # -Y and ends with it at +Y, and the comb, its wall and the shelf end flush with that band.
    from . import deck_v2_region as _VR
    from .direct_bench import ep_raised_y
    yc = (_VR.OPT_R2_Y[0] + _VR.OPT_R2_Y[1]) / 2.0
    lo, hl = (v - yc for v in ep_raised_y())
    assert (not strict) or lo <= -g["outline_mm"][1] / 2.0 and hl >= g["outline_mm"][1] / 2.0, "the endplate's band is shorter than the board"
    # THE WALL IS STRAIGHT (the user, 2026-12-02: "a straight wall with no turn"): the comb's own -X rim,
    # carried on. The regulator stands centred between it and the +X wall (optical_board_intent): its
    # LANDS reach 0.1 under each wall's inner face, its leads stop 0.37 short. toes = (x0, x1, y0, y1)
    # of every land that comes under the wall, relieved TOE_H high in the foot's inner face only.
    wall_x1 = box[0] + RIM
    toes, bodies = [], []
    for f in g["footprints"]:
        if f["side"] == "F" and not f["ref"].startswith(("PD", "TP")) and f.get("fab") and f["fab"][2] >= box[3] - 0.5:
            bodies.append(f["fab"][0])
            for l in f.get("lands", ()):
                pts = [tuple(float(v) for v in q.split(",")) for q in l["poly"].split()]
                lx0, lx1 = min(q[0] for q in pts), max(q[0] for q in pts)
                if lx0 < wall_x1 + TOE_CLR:
                    toes.append((lx0, lx1, min(q[1] for q in pts), max(q[1] for q in pts)))
    assert (not strict) or all(t[0] > box[0] + 0.15 for t in toes), "a land reaches through the wall: %s" % toes
    assert (not strict) or min(bodies) > wall_x1 + 0.5, "a part's body stands in the wall"
    north_x = box[0]
    toes2 = []
    # THE +Y END IS THE COMB'S TOO (the user, 2026-12-02: a 0.8 wall on from the +X rim and one across the
    # +Y end, "bridge from it to the -x wall and let the comb take the full Y length rather than needing
    # the endplate to jump in at the end"). Every part there is either inside that box or +X of it.
    for f in g["footprints"]:
        if f["side"] == "F" and not f["ref"].startswith(("PD", "TP")) and f.get("fab") and f["fab"][2] >= box[3] - 0.5:
            pts = [tuple(float(v) for v in q.split(",")) for l in f.get("lands", ()) for q in l["poly"].split()]
            lx0, lx1, ly1 = min(q[0] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts)
            if lx0 < x1:
                assert (not strict) or lx0 > box[0] + 0.4 and ly1 < hl - RIM - 0.1, "%s is under a wall of the +Y box" % f["ref"]
                # the regulator's tab LAND (bare past the tab) reaches 0.33 under the +X wall's inner
                # face: the foot is relieved over it, TOE_H high, and the wall's outer face stays whole
                for l in f.get("lands", ()):
                    q = [tuple(float(v) for v in w.split(",")) for w in l["poly"].split()]
                    if max(v[0] for v in q) > x1 - TOE_CLR:
                        assert (not strict) or max(v[0] for v in q) < x1 + RIM - 0.4, "%s reaches through the +X wall" % f["ref"]
                        toes2.append((x1, max(v[0] for v in q), min(v[1] for v in q), max(v[1] for v in q)))
            else:
                assert (not strict) or lx0 > x1 + RIM + 0.1, "%s is under the +Y box's +X wall" % f["ref"]
    low = [(r, b) for r, b in low if b[0] > box[1]]
    return dict(t=g["thickness_mm"], ems=ems, pds=pds, x=(x0, x1), y=(y0, y1), wall_next=wall_next,
                under=[b for _, b in low], hw=hw, hl=hl, lo=lo, north_x=north_x, toes=toes, toes2=toes2)


def parts() -> dict:
    """{"comb": solid, "filter": solid}, board frame."""
    d = dims()
    t = d["t"]
    (px0, px1), (py0, py1) = d["x"], d["y"]
    bx0, bx1 = px0 - RIM, px1 + RIM
    by0, by1 = d["lo"], py1 + END_PLUS
    comb = (cq.Workplane("XY").box(bx1 - bx0, by1 - by0, STACK_TOP + LIP, centered=False)
            .translate((bx0, by0, t)))
    # the +X rim's foot is RIM_FOOT wide (the +X strip's parts), 45 degrees out to RIM above them
    fx = px1 + RIM_FOOT
    comb = comb.cut(cq.Workplane("XZ").polyline([(fx, t - 0.01), (bx1 + 0.01, t - 0.01),
                                                 (bx1 + 0.01, t + RIM_FOOT_H + (bx1 + 0.01 - fx)), (fx, t + RIM_FOOT_H)])
                    .close().extrude(-(by1 - by0 + 0.02)).translate((0, by0 - 0.01, 0)))
    # the strip's seat: everything inside the rim, above the walls
    sx0, sx1, sy0, sy1 = bx0 + RIM, bx1 - RIM, by0 + RIM, by1 - RIM
    # ...open at the -Y end: the strip slides in from there, under the two long rims' LIPS and up to
    # the +Y end's (45 degrees, so they print without support; they start at the strip's top edge
    # and stop over the walls' tops, short of every cell's opening)
    seat = (cq.Workplane("XY").box(sx1 - sx0, sy1 - by0 + 1.0, STRIP_T + SEAT_CLR, centered=False)
            .translate((sx0, by0 - 1.0, t + COMB_H)))
    comb = comb.cut(seat)
    z0 = t + COMB_H + STRIP_T + SEAT_CLR
    # the mouth over the strip opens only over the cells: past the last photodiode the block that
    # fills the board's -Y end is roofed over, and the strip goes in through a HOLE in its end face
    my0 = py0 - MOUTH_END
    mouth = (cq.Workplane("XY").workplane(offset=z0)
             .polyline([(sx0, my0), (sx1, my0), (sx1, sy1), (sx0, sy1)]).close()
             .workplane(offset=LIP + 0.01)
             .polyline([(sx0 + LIP, my0 + LIP), (sx1 - LIP, my0 + LIP), (sx1 - LIP, sy1 - LIP), (sx0 + LIP, sy1 - LIP)]).close()
             .loft(combine=True))
    comb = comb.cut(mouth)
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
    guard = (cq.Workplane("XY").box(bx0 + hw, by1 - by0, GUARD_T, centered=False).translate((-hw, by0, t)))
    north = (cq.Workplane("XY").box(d["north_x"] + hw, d["hl"] - by1, GUARD_T, centered=False).translate((-hw, by1, t)))
    # ...and the comb's -X rim carried STRAIGHT on to the board's +Y end, full height (the user,
    # 2026-12-02: no air gap under the shelf's edge, and no turn in the wall)
    wall = (cq.Workplane("XY").box(RIM, d["hl"] - by1 + RIM, STACK_TOP + LIP, centered=False)
            .translate((bx0, by1 - RIM, t)))
    for lx0, lx1, ly0, ly1 in d["toes"]:
        wall = wall.cut(cq.Workplane("XY").box(bx0 + RIM - lx0 + TOE_CLR + 0.01, ly1 - ly0 + 2 * TOE_CLR, TOE_H + 0.01,
                                               centered=False).translate((lx0 - TOE_CLR, ly0 - TOE_CLR, t - 0.01)))
    # ...the same from the +X rim, a wall across the +Y end, and a roof bridged between them: ROOF_T
    # thick under the comb's top, so its underside is 2.25 over the board and 0.65 over the regulator
    # (1.6): a bridge sags (the user, 2026-12-02: "aim for extra clearance ... drop that to .8")
    wall2 = (cq.Workplane("XY").box(RIM, d["hl"] - by1 + RIM, STACK_TOP + LIP, centered=False)
             .translate((bx1 - RIM, by1 - RIM, t)))
    for lx0, lx1, ly0, ly1 in d["toes2"]:
        wall2 = wall2.cut(cq.Workplane("XY").box(lx1 - lx0 + TOE_CLR + 0.01, ly1 - ly0 + 2 * TOE_CLR, TOE_H + 0.01,
                                                 centered=False).translate((lx0 - 0.01, ly0 - TOE_CLR, t - 0.01)))
    endw = (cq.Workplane("XY").box(bx1 - bx0, RIM, STACK_TOP + LIP, centered=False).translate((bx0, d["hl"] - RIM, t)))
    roof = (cq.Workplane("XY").box(bx1 - bx0, d["hl"] - by1, ROOF_T, centered=False)
            .translate((bx0, by1, t + STACK_TOP + LIP - ROOF_T)))
    comb = comb.union(guard).union(north).union(wall).union(wall2).union(endw).union(roof)
    return {"comb": comb, "filter": strip}

def shelf() -> cq.Workplane:
    """The endplate's shelf over the board's +X strip, board frame (see parts' rim for bx1, by0, by1)."""
    d = dims(strict=False)       # (2026-12-03: the shelf's own extents hold on the narrow board; the comb's cells do not)
    t, hw = d["t"], d["hw"]
    (px0, px1), (py0, py1) = d["x"], d["y"]
    bx1 = px1 + RIM
    by0, by1 = d["lo"], py1 + END_PLUS
    # THE SHELF over the +X strip's parts (the user, 2026-12-02: "the comb can't extend +x because there
    # are components in the way. We can cover that section by extending the endplate with a 1.6mm thick
    # shelf"). PART OF THE ENDPLATE (direct_bench._endplate unions shelf_world(); branner, 2026-12-02):
    # from the endplate's joint face (SHELF_REACH past the board's +X edge) to the comb's rim,
    # SHELF_CLR above the board. The endplate prints +X -> -X, so the shelf grows off its joint face
    # along its own length, every layer the same section.
    shelf = (cq.Workplane("XY").box(hw + EDGE_IN + SHELF_REACH - bx1 - SHELF_GAP, by1 - by0, SHELF_T, centered=False)
             .translate((bx1 + SHELF_GAP, by0, t + SHELF_CLR)))
    # ...and on past the comb's +Y box to the board's end, one straight strip. Its underside there is
    # NORTH_CLR up (the regulators and bulk capacitors +X of the box).
    top = SHELF_CLR + SHELF_T
    shelf = shelf.union(cq.Workplane("XY").box(hw + EDGE_IN + SHELF_REACH - bx1 - SHELF_GAP, d["hl"] - by1,
                                               top - NORTH_CLR, centered=False)
                        .translate((bx1 + SHELF_GAP, by1 - 0.005, t + NORTH_CLR)))
    return shelf


def shelf_world() -> cq.Workplane:
    """shelf() in the instrument: the board's frame is its outline's centre, underside on the plinth."""
    from . import deck_v2_region as DV
    (x0, x1), (y0, y1) = DV.OPT_R2_X, DV.OPT_R2_Y
    return shelf().translate(((x0 + x1) / 2.0, (y0 + y1) / 2.0, DV.PLINTH_TOP))


if __name__ == "__main__":
    d = dims()
    p = parts()
    print("comb x %.2f..%.2f  y %.2f..%.2f  top %.2f above the board" % (
        d["x"][0] - RIM, d["x"][1] + RIM, d["lo"], d["y"][1] + END_PLUS, STACK_TOP))
    print("wall between two strings' cells %.2f, chimney to cell %.2f" % (d["wall_next"], WALL_EMIT))
    print("volume: comb %.0f mm3, strip %.0f mm3" % (p["comb"].val().Volume(), p["filter"].val().Volume()))
