"""The motor connectors on the connector board (J11-J20), drawn as the screw-terminal PLUG.

MAX (Cixi Maixu) MX15EDGRC-3.5-04P header (LCSC C5188297) + its MX15EDGK-3.5-04P plug
(C5188251): the wires go into the plug and are clamped by M2 slotted screws (2.0 mm blade,
the instrument's one flat tool). KiCad's model for the land is Phoenix's MC 1,5/4-G-3.5 --
the HEADER only, a shrouded socket that reads as a JST in the render (user, 2026-11-14:
"they look like JSTs"). The plug is what a player sees and works on, so it is drawn here,
seated in each header, the way src/screw_terminal.py draws brain_board's J8.

FROM THE MAKER'S DRAWINGS (as elec/connector_board.py and src/board_geom.py read them):
  * pitch 3.50; the plug 15.90 long, 5.30 of it inside the header; the header's open face
    5.9 from the pin row, so the plug's wire face is 16.5 from the pins
  * the mated pair 11.10 tall off the board
  * the plug's width: the header body's (the footprint's F.Fab), 15.0 for four ways
ESTIMATED (no plug drawing read for these -- check one pair):
  * the plug's underside 1.0 off the board outside the header
  * wire holes square 2.4, centre 4.0 above the plug's underside, 6.0 deep
  * screw wells O3.2, 3.0 deep, centred 4.5 behind the wire face; the M2 slotted head
    O3.0 x 1.0 in each well's bottom, slot 0.5 wide x 0.5 deep

SINCE 2026-11-30 THE TEN MOTOR PLUGS ARE THE 2.54 mm FAMILY (owner: the smallest that takes the
wire and the current): DORABO DB2ERC-2.54-04P header (C2927505) + DB2EK-2.54-04P plug (C2927485),
M1.6 slotted screws. From DORABO's drawings: the plug 13.15 long, 5.85 of it inside the header;
the header's open face 8.9 from the pin row, so the wire face is 16.2 from the pins; the plug
10.50 tall. Its wire holes, wells and screw heads are estimated as the MX15's are. The two LED
leads (J4, J5) and the arm ports (J2, J3) are this 2.54 mm part too since 2026-12-04. FAMILY below carries all.

THE HEADER IS DRAWN HERE TOO SINCE 2026-12-08 (owner: "render the male and female screw terminals
more accurately, they currently clip into each other"). Before, the board's solid stood the header
as a full block at the MATED height and the plug was a box of the header's own width pushed its
insertion depth into that block. Now, from the same two drawings:
  * the header is its own height (DORABO 2.54: 8.10; MX15: 9.20; DORABO 3.81: 7.30), a shroud with
    a cavity open at the mouth
  * the plug is a NOSE inside that cavity (its insertion depth long, N x pitch wide) and a BODY
    outside the mouth (DORABO: N x pitch + 0.60 wide, narrower than the header's N x pitch + 1.86)
  * the solder tails under the board (0.8 square, 1.9 long) are drawn as metal
A view that draws these must leave the headers out of the board's solid: BOARDS.solid(board,
skip=refs(board)). ESTIMATED: the shroud's wall (the cavity is the nose plus 0.15 a side) and the
nose's height (the header's less 1.15 top and bottom).

THE WIRE FACE is the side of the pin row the header's body runs to (its F.Fab), read per
part, so it follows the placement (every J11-J20 faces -Y, the user's two rows).
"""
from __future__ import annotations

import cadquery as cq

from . import board_geom as BG

PREFIX = "MAX_MX15EDGRC-3.5-"
PITCH = 3.50
PLUG_L, PLUG_IN = 15.90, 5.30          # long; of which inside the header
FACE_FROM_PINS = 16.5                  # the plug's wire face from the pin row
MATED_H = 11.10
LIFT = 1.0                              # estimated: underside off the board outside the header
HOLE, HOLE_Z, HOLE_DEPTH = 2.4, 4.0, 6.0               # estimated
WELL_D, WELL_DEPTH, WELL_BACK = 3.2, 3.0, 4.5           # estimated
HEAD_D, HEAD_H, SLOT_W, SLOT_D = 3.0, 1.0, 0.5, 0.5     # estimated, M2 slotted
# footprint prefix -> (plug length, wire face from the pin row, mated height, wire hole, hole z,
#                      well diameter, well back from the wire face, head diameter, slot width,
#                      plug length inside the header, header height, plug body wider than N x pitch, pin)
FAMILY = {
    PREFIX: (PLUG_L, FACE_FROM_PINS, MATED_H, HOLE, HOLE_Z, WELL_D, WELL_BACK, HEAD_D, SLOT_W, PLUG_IN, 9.20, 0.60, 1.0),
    "DORABO_DB2ERC-2.54-": (13.15, 16.2, 10.50, 1.6, 3.5, 2.3, 3.6, 2.1, 0.4, 5.85, 8.10, 0.60, 0.8),   # holes / wells / heads estimated
    "DORABO_DB2ERC-3.81-": (16.20, 17.5, 11.20, 2.4, 4.0, 3.2, 4.5, 3.0, 0.5, 6.70, 7.30, 0.60, 1.0),   # connector board J2 / J3 (2026-12-04); holes / wells / heads as the 3.5 mm part's
}
NOSE_MARGIN, CAVITY_GAP, TAIL_L = 1.15, 0.15, 1.9      # estimated; the tail is DORABO's 3.50 less a 1.6 board


def _box(w, l, h, x, y, z):
    return cq.Workplane("XY").box(w, l, h).translate((x, y, z))


def refs(board):
    """The board's pluggable headers, either family."""
    return [f["ref"] for f in BG.load(board)["footprints"] if f["fpid"].startswith(tuple(FAMILY))]


def _one(board, ref):
    """(plug, screw heads and tails, header) of `ref`, any quarter turn: the pads give the row's
    axis, the F.Fab (the header body) which side of the row the plug comes out on."""
    f = BG.footprint(board, ref)
    (PLUG_L, FACE_FROM_PINS, MATED_H, HOLE, HOLE_Z, WELL_D, WELL_BACK, HEAD_D, SLOT_W,
     PLUG_IN, HDR_H, BODY_OVER, PIN) = next(
        v for k, v in FAMILY.items() if f["fpid"].startswith(k))
    rot = float(f.get("rot") or 0.0) % 90.0
    assert min(rot, 90.0 - rot) < 1e-6, "%s %s is turned %s: quarter turns only" % (board, ref, f.get("rot"))
    t = BG.load(board)["thickness_mm"]
    P = list(f["pads"].values())
    xs, ys = [p[0] for p in P], [p[1] for p in P]
    along_x = (max(xs) - min(xs)) >= (max(ys) - min(ys))           # the pad row's axis
    fx0, fx1, fy0, fy1 = f["fab"]
    if along_x:
        row, a0, a1, c0, c1 = ys[0], fy0, fy1, fx0, fx1
    else:
        row, a0, a1, c0, c1 = xs[0], fx0, fx1, fy0, fy1
    s = -1.0 if (row - a0) > (a1 - row) else 1.0                     # the side the body runs to
    face = row + s * FACE_FROM_PINS
    out_l = PLUG_L - PLUG_IN                                         # the plug's length outside the header
    mouth = face - s * out_l
    cw, cm = c1 - c0, (c0 + c1) / 2.0
    ways = sorted(xs if along_x else ys)
    span = len(ways) * (ways[1] - ways[0])                           # N x pitch
    nose_w = min(span, cw - 1.2)
    body_w = min(span + BODY_OVER, cw)
    h = MATED_H - LIFT

    def at(u, v, z):                    # (across-row, along-row) -> board x, y
        return (v, u, z) if along_x else (u, v, z)

    def box(du, dv, dz, u, v, z):
        w_, l_ = (dv, du) if along_x else (du, dv)
        return _box(w_, l_, dz, *at(u, v, z))

    # the plug: its body outside the mouth, its nose inside the header's cavity
    body = box(out_l, body_w, h, face - s * out_l / 2.0, cm, t + LIFT + h / 2.0)
    nose_h = HDR_H - 2.0 * NOSE_MARGIN
    body = body.union(box(PLUG_IN, nose_w, nose_h, mouth - s * PLUG_IN / 2.0, cm, t + HDR_H / 2.0))
    # the header: the F.Fab body at its own height, a cavity open at the mouth
    back = a0 if s > 0 else a1                                       # the body's end behind the pins
    header = box(abs(mouth - back), cw, HDR_H, (mouth + back) / 2.0, cm, t + HDR_H / 2.0)
    cav_l = PLUG_IN + 0.3
    header = header.cut(box(cav_l + 1.0, nose_w + 2.0 * CAVITY_GAP, nose_h + 2.0 * CAVITY_GAP,
                            mouth - s * (cav_l - 1.0) / 2.0, cm, t + HDR_H / 2.0))
    metal = None
    for q in ways:
        tail = box(PIN, PIN, TAIL_L, row, q, -TAIL_L / 2.0)
        metal = tail if metal is None else metal.union(tail)
    for q in (xs if along_x else ys):
        body = body.cut(box(HOLE_DEPTH * 2.0, HOLE, HOLE, face, q, t + LIFT + HOLE_Z))
        wu = face - s * WELL_BACK
        z0 = t + MATED_H - WELL_DEPTH
        x_, y_, _ = at(wu, q, 0.0)
        body = body.cut(cq.Workplane("XY").circle(WELL_D / 2.0).extrude(WELL_DEPTH).translate((x_, y_, z0)))
        head = cq.Workplane("XY").circle(HEAD_D / 2.0).extrude(HEAD_H).translate((x_, y_, z0))
        head = head.cut(box(HEAD_D + 0.2, SLOT_W, SLOT_D * 2.0, wu, q, z0 + HEAD_H))
        metal = head if metal is None else metal.union(head)
    return body, metal, header


def parts(board="connector_board"):
    """{"housing": every plug, "metal": every screw head and solder tail, "header": every header}
    in the board's own frame. The headers are for a view whose board solid leaves them out
    (BOARDS.solid(board, skip=refs(board)))."""
    housing = metal = header = None
    for ref in refs(board):
        b, m, hd = _one(board, ref)
        housing = b if housing is None else housing.union(b)
        metal = m if metal is None else metal.union(m)
        header = hd if header is None else header.union(hd)
    return {"housing": housing, "metal": metal, "header": header}


def overlap(board="connector_board"):
    """mm3 the plugs share with their headers and with the screws and tails: 0 when they are drawn right."""
    tb = parts(board)
    v = 0.0
    for a, b in (("housing", "header"), ("housing", "metal"), ("header", "metal")):
        c = tb[a].intersect(tb[b])
        v += sum(sd.Volume() for sd in c.vals() if hasattr(sd, "Volume"))
    return v


if __name__ == "__main__":
    for _b in ("connector_board", "brain_board", "lever_sensor"):
        if refs(_b):
            print("%-16s %2d header(s), plug x header x metal overlap %.3f mm3" % (_b, len(refs(_b)), overlap(_b)))
