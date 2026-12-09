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
  * THE FILTER STRIP lies in the comb's top, over the cells: one plain cut strip of infrared-pass
    acrylic, 1.0 thick, no holes in it (the user, 2026-12-03: Southern Acrylics IRT 720, passes from
    about 650 nm; CLAREX NIR-85N if its quote is good -- elec/prices.json filter_strip_ir). It removes
    the room's visible light ahead of the photodiodes. It
    sits ABOVE the walls, not on the photodiodes: lying on them it would carry emitter light
    sideways over the walls' feet.

HEIGHT. The strings' undersides are 4.0 above the board (optical_pickup.R2_STRING_GAP). The strip's
top is 2.70 above the board and the lips over its edges 3.05, 0.95 under the strings; the old board
kept 1.10 between a string and the tallest part under it (optical_pickup.PART_STRING_CLR).

THE LID (2026-12-02 evening, the user: the board is narrow and parts stand on top again on both sides of
the photodiodes, so picking room over the board is given up; "the comb needs only 0.8 mm walls round the
perimeter, bridging a roof with room under it for parts"). The cell block stands on the board over the
photodiodes' column only, on feet one bead wide (the parts beside it start 0.5 away); a 0.8 wall runs
round the board's edge; and a roof 0.8 thick bridges from that wall to the block, 2.25 over the board
(the tallest part, the SOT-89 regulator, stands 1.6). The probe pads are under it: the lid comes off to
probe. Its top is the old comb's, 3.05 over the board (z 14.89 in the instrument, the user's ceiling).
Prints foot down (builds -Z -> +Z as drawn); the roof is bridges in X between the wall and the block.
The endplate's shelf over the +X strip is gone: the lid covers that strip (branner, 2026-12-02).

THE STRIP IS HELD BY LIPS, NOT GLUE (the user, 2026-12-02: "add 45 lips on the comb that hold it in place
physically ... such that it doesn't mess with the optics"). The seat is open at the -Y end; the strip
slides in under a 45-degree lip on each long rim and stops under the +Y end's. The lips are LIP wide,
the width the cells' X walls already come in by at the top (X_TAPER), so they cover wall, not opening.
They add LIP to the stack: its top is 3.05 above the board, 0.95 under the strings.

HELD DOWN since 2026-12-03 by a tab under a plinth lip at +Y and one M3 through an ear at -Y (TAB_W
below); it is what clamps the board. NOT DECIDED: what stops the strip sliding back out of its open
-Y end, and whether the lean is worth its printing trouble (a bench question).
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
RIM_FOOT = 0.40          # ...except the two long rims' FEET: parts stand 0.5 from the cells on both sides, so a
RIM_FOOT_H = 0.65        # rim is one bead wide up to here (the parts beside it stand 0.5) and comes out
                         # at 45 degrees to the full RIM above. Its other walls are not ours to widen: 0.56
                         # between two strings' cells (the photodiodes' pitch), 0.40 chimney to cell.
# (the comb runs to the board's -Y edge: the user, 2026-12-02, "fill this space (minus a hole for the
# filter to enter)" -- the strip's seat and its mouth run out through that end)
END_PLUS = 0.80          # ...and at the +Y end
END_FOOT = 0.28          # ...whose foot is this thin (one narrow bead): resistors stand 0.35 from the last cell
PD_CLR = 0.05            # round a photodiode's body
PD_POCKET_H = 0.60       # straight-walled part of a cell: the photodiode stands 0.48
CHIMNEY_D = 2.60         # over the 2.3 mm emitter hole
WALL_EMIT = 0.40         # chimney to cell: one bead of a 0.4 mm nozzle
LEAN = 1.00              # how far a cell's outer wall comes in over its photodiode by the top
X_TAPER = 0.35           # the cell's two X walls come in this much by the top
TOE_CLR = 0.10           # the wall's foot round a land that reaches under it
TOE_H = 0.40             # ...and over it: copper, solder, no lead
ROOF_T = 0.80            # the lid's bridged roof: four 0.2 layers
EDGE_IN = 0.10           # the foot stops this far inside the board's edge
MOUTH_END = 1.00         # the mouth's -Y end past the outermost photodiode
LIP = 0.35               # the rims' lips over the strip's edges: X_TAPER wide, so none overhangs a cell's opening
SEAT_CLR = 0.05          # strip to lip
STACK_TOP = COMB_H + STRIP_T


def _load():
    g = json.load(open(_GEOM))
    fp = {f["ref"]: f for f in g["footprints"]}
    return g, fp


def _lands(f):
    return [(min(q[0] for q in pts), max(q[0] for q in pts), min(q[1] for q in pts), max(q[1] for q in pts))
            for pts in ([tuple(float(v) for v in q.split(",")) for q in l["poly"].split()] for l in f.get("lands", ()))]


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
    # THE LID'S TWO Y ENDS ARE THE BOARD'S, EDGE_IN inside its edge like the long sides (2026-12-03: the
    # board grew past each end for its two locating holes, elec/optical_board.py MOUNT_EXT; before that
    # the lid ended on the endplate's raised band -- the user, 2026-12-02 -- which follows the board).
    # The cell block still starts BLOCK_LEAD past the last photodiode, where it did: the -Y pin stands
    # in the lid's room beyond it.
    hy = g["outline_mm"][1] / 2.0
    blk0, lo, hl = y0 - BLOCK_LEAD, -hy + EDGE_IN, hy - EDGE_IN
    hw = g["outline_mm"][0] / 2.0 - EDGE_IN
    holes = _mount_holes(g)
    # every part that stands on top beside the photodiodes: (ref, body box, its lands)
    top = [(f["ref"], f["fab"], _lands(f)) for f in g["footprints"]
           if f["side"] == "F" and not f["ref"].startswith("PD") and f.get("fab")]
    return dict(t=g["thickness_mm"], ems=ems, pds=pds, x=(x0, x1), y=(y0, y1), wall_next=wall_next,
                hw=hw, hl=hl, lo=lo, blk0=blk0, hy=hy, holes=holes, top=top)


def _mount_holes(g):
    """Board-frame (x, y) of the board's two locating holes -- the round one and the slot -- as
    the centres of the two inner cuts in the routed outline."""
    out = []
    for poly in g.get("holes", ()):
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        out.append(((min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0))
    assert len(out) == 2, "the optical board has %d inner cuts; the lid is drawn for its two locating holes" % len(out)
    return sorted(out, key=lambda q: q[1])


# THE LID IS THE BOARD'S CLAMP (quality A35, owner 2026-12-03; agreed with brenner): the board sits on
# two printed pins in the plinth and the lid holds it down. THE SCREW IS AT +Y (owner, 2026-12-04: "move
# that to the +y side so we can keep the -y side more clear for the picking hand"): at -Y a flat TAB off
# the lid's end hooks under a lip on the plinth, at +Y an EAR takes one M3 socket screw into an insert in
# the plinth. Hook the tab, swing the +Y end down, one screw. Both stand on the plane of the lid's foot
# (the board's top face), so the lid still prints foot down. The deck draws the lip, the pins and the boss
# (src/deck_v2_region.py r2_mount). The deck's +Y face is 8.25 past the board's end (bronner ended the
# board 2.0 earlier for it): the insert keeps 1.6 of plastic on both sides, and the ear ends on that face.
TAB_W, TAB_T, TAB_REACH = 8.0, 1.2, 2.5          # the -Y tab: across X, thick, past the lid's end. 1.2 thick (was
                                                 # 1.6): the lip over it then tops out 3.0 over the board, under
                                                 # the lid's own top -- nothing new stands up at the picking hand
# THE SCREW GOES THROUGH THE BOARD (owner, 2026-12-09: "instead of a plastic nub and then an M3 further +y ...
# just have the M3 go through the board directly"). The ear is now a solid column INSIDE the lid's +Y end, on the
# board's top over its round hole (3.10, elec/optical_board.py MOUNT_SCREW_D): one M3 x 10 through the column and
# the board into the insert in the plinth below. It clamps the lid, the board under it, and locates the board
# in x and y where the +Y pin did. Nothing stands past the board's +Y end any more.
EAR_W, EAR_BACK = 8.0, 3.8                       # the column: 8.0 wide, this far either side of the screw along Y
                                                 # (3.8: the head's 6.0 counterbore keeps 0.8 of wall; the hole is
                                                 # 2.75 from the board's end, so the column stands 1.05 past it,
                                                 # over the plinth's end stop, which is LIP_CLR under the board's top)
EAR_HOLE_D, EAR_CBORE_D, EAR_CBORE = 3.4, 6.0, 1.5     # M3 clearance; the head's counterbore, 1.5 deep
BLOCK_LEAD = 3.46                                # the cell block's run -Y of the last photodiode's cell
PIN_ROOM = (2.80 / 2.0 + 0.30, 0.80 + 0.30)      # round a pin: brenner's 2.80, 0.8 over the board, 0.3 to spare


def ear_axis() -> tuple:
    """Board-frame (x, y) of the lid's screw: the board's round hole at its +Y end."""
    return dims()["holes"][1]


def tab_box() -> tuple:
    """Board-frame (x0, x1, y0, y1, z0, z1) of the -Y tab; z from the board's underside."""
    d = dims()
    return -TAB_W / 2.0, TAB_W / 2.0, d["lo"] - TAB_REACH, d["lo"], d["t"], d["t"] + TAB_T


def _hits(box, r):
    return r[1] > box[0] and r[0] < box[1] and r[3] > box[2] and r[2] < box[3]


def parts() -> dict:
    """{"comb": solid, "filter": solid}, board frame."""
    d = dims()
    t, hw = d["t"], d["hw"]
    (px0, px1), (py0, py1) = d["x"], d["y"]
    bx0, bx1 = px0 - RIM, px1 + RIM
    by0, by1 = d["blk0"], py1 + END_PLUS        # the cell block
    ly0, hl = d["lo"], d["hl"]                  # the lid: the board's own ends
    H = STACK_TOP + LIP
    # THE CELL BLOCK: solid from the board to the top over the photodiodes' column
    comb = (cq.Workplane("XY").box(bx1 - bx0, by1 - by0, H, centered=False).translate((bx0, by0, t)))
    # ...its two long rims stand on a FOOT one bead wide (parts on both sides), 45 degrees out to RIM above them
    fxm, fxp = px0 - RIM_FOOT, px1 + RIM_FOOT
    comb = comb.cut(cq.Workplane("XZ").polyline([(fxp, t - 0.01), (bx1 + 0.01, t - 0.01),
                                                 (bx1 + 0.01, t + RIM_FOOT_H + (bx1 + 0.01 - fxp)), (fxp, t + RIM_FOOT_H)])
                    .close().extrude(-(by1 - by0 + 0.02)).translate((0, by0 - 0.01, 0)))
    comb = comb.cut(cq.Workplane("XZ").polyline([(fxm, t - 0.01), (bx0 - 0.01, t - 0.01),
                                                 (bx0 - 0.01, t + RIM_FOOT_H + (fxm - bx0 + 0.01)), (fxm, t + RIM_FOOT_H)])
                    .close().extrude(-(by1 - by0 + 0.02)).translate((0, by0 - 0.01, 0)))
    # ...and so does its +Y end: the emitter rail's four resistors start 0.35 past the last photodiode
    fy = py1 + END_FOOT
    comb = comb.cut(cq.Workplane("YZ").polyline([(fy, t - 0.01), (by1 + 0.01, t - 0.01),
                                                 (by1 + 0.01, t + RIM_FOOT_H + (by1 + 0.01 - fy)), (fy, t + RIM_FOOT_H)])
                    .close().extrude(bx1 - bx0 + 0.02).translate((bx0 - 0.01, 0, 0)))
    feet = ((fxm, px0, by0, fy), (px1, fxp, by0, fy), (fxm, fxp, py1, fy))
    block = (fxm, fxp, by0, fy)
    # THE LID (the user, 2026-12-02 evening: parts stand on top again, so the comb is 0.8 walls round the
    # board's edge with a roof bridged from them to the cell block, the parts in the room under it). The
    # roof is ROOF_T under the comb's top: its underside is 2.25 over the board, 0.65 over the tallest part
    # (the SOT-89 regulator, 1.6) -- a bridge sags (the user, 2026-12-02: "aim for extra clearance").
    walls = ((-hw, -hw + RIM, ly0, hl), (hw - RIM, hw, ly0, hl), (-hw, hw, ly0, ly0 + RIM), (-hw, hw, hl - RIM, hl))
    lid = (cq.Workplane("XY").box(2 * hw, hl - ly0, H, centered=False).translate((-hw, ly0, t)))
    lid = lid.cut(cq.Workplane("XY").box(2 * hw - 2 * RIM, hl - ly0 - 2 * RIM, H - ROOF_T + 0.01, centered=False)
                  .translate((-hw + RIM, ly0 + RIM, t - 0.01)))
    comb = comb.union(lid)
    # the -Y tab and the +Y ear (see TAB_W): on the foot's plane, fused into the end walls
    tb = tab_box()
    comb = comb.union(cq.Workplane("XY").box(tb[1] - tb[0], tb[3] - tb[2] + 0.1, tb[5] - tb[4], centered=False)
                      .translate((tb[0], tb[2], tb[4])))
    ex, ey = ear_axis()
    ear_box = (ex - EAR_W / 2.0, ex + EAR_W / 2.0, ey - EAR_BACK, ey + EAR_BACK)
    ear = (cq.Workplane("XY").box(EAR_W, 2 * EAR_BACK, H, centered=False)
           .translate((ex - EAR_W / 2.0, ey - EAR_BACK, t)))
    ear = ear.cut(cq.Workplane("XY").circle(EAR_HOLE_D / 2.0).extrude(H + 0.02).translate((ex, ey, t - 0.01)))
    ear = ear.cut(cq.Workplane("XY").circle(EAR_CBORE_D / 2.0).extrude(EAR_CBORE + 0.01)
                  .translate((ex, ey, t + H - EAR_CBORE)))
    comb = comb.union(ear)
    for ref, fab, lands in d["top"]:
        assert not _hits(ear_box, fab), "%s stands under the lid's screw column" % ref
        for l in lands:
            assert not _hits(ear_box, l), "%s has a land under the lid's screw column" % ref
    # the -Y pin stands in the lid's room, clear of every wall and of the block (the +Y hole takes the screw)
    for hx, hyy in d["holes"][:1]:
        pin = (hx - PIN_ROOM[0], hx + PIN_ROOM[0], hyy - PIN_ROOM[0], hyy + PIN_ROOM[0])
        for w in walls + (block,):
            assert not _hits(w, pin), "a locating pin at (%.2f, %.2f) stands in the lid's wall or block %s" % (hx, hyy, w)
        assert H - ROOF_T >= PIN_ROOM[1], "the roof is under a pin's top"
    # nothing but a photodiode stands under the block, and no body in a wall or a foot; a LAND that reaches
    # under one is relieved TOE_H high (copper and solder, no lead), from the inner face only
    for ref, fab, lands in d["top"]:
        assert not _hits(block, fab), "%s stands under the cell block" % ref
        for w in walls:
            assert not _hits(w, fab), "%s stands in the lid's wall" % ref
        for l in lands:
            for w in walls + feet:
                g = (w[0] - TOE_CLR, w[1] + TOE_CLR, w[2] - TOE_CLR, w[3] + TOE_CLR)
                if _hits(g, l):
                    c = (max(l[0] - TOE_CLR, w[0] - 0.01), min(l[1] + TOE_CLR, w[1] + 0.01),
                         max(l[2] - TOE_CLR, w[2] - 0.01), min(l[3] + TOE_CLR, w[3] + 0.01))
                    # what is left of the wall beside the land, across its thin way (a nick at a wall's
                    # end, under 0.2 along it, is no matter)
                    thin_x = w[1] - w[0] < w[3] - w[2]
                    across, along = (c[1] - c[0], c[3] - c[2]) if thin_x else (c[3] - c[2], c[1] - c[0])
                    left = (w[1] - w[0] if thin_x else w[3] - w[2]) + 0.01 - across
                    assert along < 0.2 or left >= (0.4 if w in walls else 0.15), "%s's land takes the wall at %s (%.2f left)" % (ref, w, left)
                    comb = comb.cut(cq.Workplane("XY").box(c[1] - c[0], c[3] - c[2], TOE_H + 0.01, centered=False)
                                    .translate((c[0], c[2], t - 0.01)))
    # the strip's seat: everything inside the block's rim, above the cells' walls
    sx0, sx1, sy0, sy1 = bx0 + RIM, bx1 - RIM, by0 + RIM, by1 - RIM
    # ...open at the -Y end: the strip slides in from there through a hole in the lid's end wall, under the
    # two long rims' LIPS and up to the +Y end's (45 degrees, so they print without support; they start at
    # the strip's top edge and stop over the walls' tops, short of every cell's opening)
    seat = (cq.Workplane("XY").box(sx1 - sx0, sy1 - by0 + 1.0, STRIP_T + SEAT_CLR, centered=False)
            .translate((sx0, by0 - 1.0, t + COMB_H)))
    comb = comb.cut(seat)
    # ...and between the block and the lid's -Y end the roof is OPEN over the strip's line, down to the
    # seat's floor: the strip is laid in there and pushed +Y under the lips (the lid's end wall is 4.4
    # past the block now, and a roof left over the seat's cut would be 0.3 thick)
    comb = comb.cut(cq.Workplane("XY").box(sx1 - sx0, by0 - ly0 - RIM, H, centered=False)
                    .translate((sx0, ly0 + RIM, t + COMB_H)))
    z0 = t + COMB_H + STRIP_T + SEAT_CLR
    my0 = py0 - MOUTH_END
    mouth = (cq.Workplane("XY").workplane(offset=z0)
             .polyline([(sx0, my0), (sx1, my0), (sx1, sy1), (sx0, sy1)]).close()
             .workplane(offset=LIP + 0.01)
             .polyline([(sx0 + LIP, my0 + LIP), (sx1 - LIP, my0 + LIP), (sx1 - LIP, sy1 - LIP), (sx0 + LIP, sy1 - LIP)]).close()
             .loft(combine=True))
    comb = comb.cut(mouth)
    strip = (cq.Workplane("XY").box(sx1 - sx0 - 0.2, sy1 - sy0 - 0.2, STRIP_T, centered=False)
             .translate((sx0 + 0.1, sy0 + 0.1, t + COMB_H)))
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
    return {"comb": comb, "filter": strip}


if __name__ == "__main__":
    d = dims()
    p = parts()
    print("comb x %.2f..%.2f  y %.2f..%.2f  top %.2f above the board" % (
        d["x"][0] - RIM, d["x"][1] + RIM, d["lo"], d["y"][1] + END_PLUS, STACK_TOP))
    print("wall between two strings' cells %.2f, chimney to cell %.2f" % (d["wall_next"], WALL_EMIT))
    print("volume: comb %.0f mm3, strip %.0f mm3" % (p["comb"].val().Volume(), p["filter"].val().Volume()))
