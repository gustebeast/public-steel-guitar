"""THE NEW INSTRUMENT'S BOARDS IN PLACE -- a VIEW of the direct-drive instrument (src.direct_bench)
with the routed brain and brain boards where their frames put them. Not a fit study: no overlap
gate, and the positions are the intents' frames, not a mount.

  * brain (320 x 70): on its side, -Y of the motors, component side facing -Y (away from the
    motors, JSTs mouth-up). Board X = instrument X + 360, board Y = instrument Z. (To move: user
    2026-11-13, flat in the -X +Y corner -- not drawn there until it is re-placed.)
  * brain_board (166.43 x 100 since 2026-12-10, ONE board, instrument x -166.0 .. 0.43; it drops in -Z at its FINAL x with the +X endplate
    off, then the endplate slides back on over it: user 2026-11-19): back face on the -Y side at y -87.5 (branner: +1.7 so
    unclipped 3.4 tails clear the wall at -91.7), parts facing +Y; geom x -> instrument x by OB_X (read, below), board y =
    instrument z + 58.24. The panel (board -X edge) sits 1.6 behind the outer face; flush panel (2026-11-23): USB-C shells 1.5 past the edge, J5 stub tip 1.55 back, nut in a face counterbore; parts in the pocket: elec/brain_board.pocket.json.
  * the optical board is NOT drawn: it is being redesigned (user 2026-11-13: no forwarder MCU,
    a ribbon to the brain board).

The geometry is elec/geom/<board>.geom.json: bronner exports the CHOSEN trial into it (cadkit
kicad_geom.py --out), since trial runs all write there. Each board's solids are KEPT (cadkit.kept,
keyed on that file): a render rebuilds only a board whose geometry changed.

    view: agent_sync.py scope --set src.new_boards_view --attr assembly; agent_sync.py view --solo
"""
from __future__ import annotations

from functools import lru_cache

import math
import os
import sys

import cadquery as cq

from cadkit.board_geom import Boards

from . import board_geom as BG

# Footprints these three boards use that the project's HEIGHT table does not have yet. VIEW ONLY,
# kept out of board_geom.HEIGHT on purpose (lead, 2026-11-13: placement heights live in each
# board's part_heights); each from the part's drawing where one was read, else marked.
VIEW_HEIGHT = {
    "CP_Elec_10x10.5": 13.0,                 # brain C113/C114 polymer, part_heights 13.0
    "D_SOD-323": 1.10,                       # brain part_heights D13
    # the CM5 mezzanine's RECEPTACLE (ours): the 1.5 mated stack (CM5 datasheet) is drawn as two
    # halves, this and the CM5's plug (_cm5) -- the 1.0 / 0.5 split ESTIMATED, not off Hirose's print
    "Hirose_DF40C-100DS-0.4V_2x50_P0.4mm": 1.0,
    "L_Bourns_SRP1770TA_16.9x16.9mm": 7.0,   # brain part_heights L4 (before 2026-11-17)
    "L_Bourns_SRP1513CA_15.5x16.5mm": 7.3,   # brain L4 APS1513M100F: 7.0 +- 0.3
    "PinHeader_2x08_P1.27mm_Vertical": 5.3,  # brain part_heights J5 (HX PZ1.27-2x8P ZZ)
    "PinHeader_2x10_P1.27mm_Vertical_SMD": 5.3,   # brain_board J4 PZ1.27-2x10P: AS its 2x8 sibling
    "TDSON-8-1": 1.10,                       # brain part_heights Q8/Q9
    "Texas_PWP0020A": 1.20,                  # HTSSOP-20, TI PWP0020A outline: 1.2 max
    "QFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm": 1.0,   # ESTIMATED, a 4 x 4 QFN's usual 1.0 max
    "JST_XH_S6B-XH-SM4-TB_1x06-1MP_P2.50mm_Horizontal": 6.0,   # JST eXH p.6, as its 4-way sibling
    # the board-to-board pair: ESTIMATED so the mated stack spans the 15 mm between the boards
    "PinHeader_2x12_P1.27mm_Vertical_SMD": 7.0,
    "PinSocket_2x12_P1.27mm_Vertical_SMD": 8.0,
    # the connector board's (2026-11-14)
    "PinHeader_2x15_P1.27mm_Vertical_SMD": 5.3,   # J1 PZ1.27-2x15P: AS its 2x8 / 2x10 siblings
    "JST_PH_B4B-PH-SM4-TB_1x04-1MP_P2.00mm_Vertical": 5.5,   # AS cadkit's PH side-entry (PH_SIDE_H); mated -> ph_mated_h
    "C_2220_5750Metric": 2.5,                # ESTIMATED: a 22 uF / 50 V 2220's usual 2.5 max
    # brain_board parts with no height in the project table (the view raised KeyError
    # at HEAD, 2026-11-14; geom = the mL2 trial): from the drawings where read
    "L_CommonModeChoke_Coilank_ACM2012": 1.3,     # TDK ACM2012: 2.0 x 1.2 x 1.3
    # read 2026-11-30 (the view raised KeyError on the kept v6 geom): each from its TI outline
    "SSOP-8_2.95x2.8mm_P0.65mm": 1.3,        # U214 SN74LVC1G139DCT: DCT0008A, "SSOP - 1.3 mm max height"
    "TSOT-23-6": 1.1,                        # TLV6700DDC: DDC0006A, "SOT-23 - 1.1 max height"
    "Converter_DCDC_Murata_MEE1SxxxxSC_THT": 10.0,   # U30 B0509S-1WR3: 11.50 x 6.0 x 10.0 (Mornsun)
    "L_CommonModeChoke_TDK_ACM90V": 4.5,          # brain FL1 / FL2: 4.5 max (TDK ACM90V datasheet p.3)
    "L_CommonModeChoke_Wuerth_WE-SL5-HC": 5.0,    # ESTIMATED: Wurth's PDF refused the fetch -- read it
    "Fuse_2920_7451Metric": 2.0,             # F204 2920L200/60GR: ESTIMATED (conservative) -- read Littelfuse's drawing
    "L_Changjiang_FXL0630": 3.0,             # L1: the series' 0630 = 6.6 x 7.0 x 3.0
    "TerminalBlock_Phoenix_PT-1,5-2-3.5-H_1x02_P3.50mm_Horizontal": 8.5,   # J8: ESTIMATED, a 3.5 mm PT's usual body
    # the U5 rework and the service port (2026-11-17): ESTIMATED, the packages' usual max --
    # read TI's DSG0008A / RYQ0021B outlines and WCH's CH334 drawing before any clearance rides on them
    "Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm": 0.8,   # U221 TPS22965
    "Texas_RYQ0021B_VQFN-HR-21_3x5mm_P0.5mm": 1.0,               # U205 TPS552892
    "Texas_DDA0008_HSOP-8-1EP_3.9x4.9mm_P1.27mm": 1.7,   # U5 LMR33640: DDA0008J/B "1.7 mm max height" (SNVSB99C p.38/41)
    "WCH_QFN-16-1EP_3x3mm_P0.5mm_EP1.8x1.8mm": 0.85,             # U37 CH334P
    "Texas_RPW0010A_VQFN-HR-10_2x2mm_P0.45mm": 1.0,   # U221 TPS259470A: "VQFN-HR - 1 mm max height" (TI RPW0010A outline, datasheet p.72)
}

# built EXACTLY as src.board_geom.BOARDS (silk font, revisions), heights extended: the web export
# finds a board by its lettering drawn by THAT instance, so a different font is a different board
BOARDS = BG._with_revs(Boards(BG.GEOM_DIR, height={**BG.HEIGHT, **VIEW_HEIGHT}, tail=BG.TAIL,
                              tht_legs=BG.THT_LEGS, panel=BG.PANEL, side_plug_run=BG.SIDE_PLUG_RUN,
                              body_material=BG.BODY_MATERIAL,
                              **({"silk_font": BG._FONT, "silk_cap": BG.SILK_FONT_CAP}
                                 if BG._FONT else {})))

BRAIN_Y, BRAIN_DX, BRAIN_Z = -66.0, -360.0, -71.0
# connector_board R1 (routed, a7c42580): FLAT on the body's posts, component side up (+Z), its own
# frame's centre (the 100 x 100 outline's) at instrument (-572.65, -14.0), underside z -102.2.
# Drawn MATED: J11-J20's plugs (side_plug_run) and the LED plugs, what the nut block, the
# endplates and the cable path have to clear. _cb_check() holds it to the body's seat.
CB_X, CB_Y, CB_Z = -572.65, -14.0, -102.2
OB_BACK_Y, OB_Z = -87.5, -58.24                    # brain_board's back face, centre z (branner)
# ITS X IS READ, NOT TYPED (lead, 2026-11-19): geom.json is centred on the outline's bounding box
# (cadkit kicad_geom), so every outline change moves its origin -- the 167.73 board's sits 8.45
# off the old 150.83's. bronner's pocket export records where that origin lands in the
# instrument; the drawn edges are checked against the export's own edge_x / minus_x_edge.
def _ob_x() -> float:
    import json as _j
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pk = _j.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   "brain_board_pocket.json"), encoding="utf-8"))
    g = _j.load(open(os.path.join(root, "elec", "geom", "brain_board.geom.json"), encoding="utf-8"))
    x = pk["geom_frame_origin_instrument_x"]
    w = g["outline_mm"][0]
    lo, hi = -w / 2 + x, w / 2 + x                     # instrument x = -(geom x) + x
    assert abs(lo - pk["minus_x_edge"]) < 0.05 and abs(hi - pk["edge_x"]) < 0.05, (
        "brain board drawn at x %.3f..%.3f, the pocket export says %.3f..%.3f: geom.json and "
        "pocket.json are not one trial's pair" % (lo, hi, pk["minus_x_edge"], pk["edge_x"]))
    return x


OB_X = _ob_x()


def _build(board):
    """(board, lettering) of `board` in its own frame, as the shipped boards are drawn: ONE
    solid (laminate + every part, BOARDS.solid) and its silkscreen (BOARDS.ink). The web
    export finds the board by its lettering and swaps the boxes for KiCad's coloured models
    (cadkit.web.boards), so the two must be posed alike and the parts must not be split off."""
    # the pluggable screw headers are drawn with their plugs by src/pluggable_terminal.py (2026-12-08: the
    # board's own block for a header was a solid at the mated height, and the plug clipped into it)
    from . import pluggable_terminal as PT
    solid = BOARDS.solid(board, skip=tuple(SKIP.get(board, ())) + tuple(PT.refs(board)), mated=board in MATED)
    if board == "optical_board":
        # the ten emitters shine UP THROUGH the board: their 2.3 mm plated holes are open (the user,
        # 2026-12-02: "there still aren't holes for the emitters"). BOARDS.solid drills nothing.
        import json as _json
        import os as _os
        import cadquery as _cq
        g = _json.load(open(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),
                                          "elec", "geom", "optical_board.geom.json")))
        n = 0
        for f in g["footprints"]:
            if "Hole" not in f["fpid"]:
                continue
            hole = next(l["hole"] for l in f["lands"] if l.get("hole"))
            pts = [tuple(float(v) for v in q.split(",")) for q in hole.split()]
            solid = solid.cut(_cq.Workplane("XY").polyline(pts).close().extrude(g["thickness_mm"] + 0.02)
                              .translate((0, 0, -0.01)))
            n += 1
        assert n == 10, "expected ten emitter holes, cut %d" % n
    return (solid, BOARDS.ink(board))


# parts the project draws as THE PART, not a box (as output_panel's J8 is: src/screw_terminal.py,
# the slotted MX128 -- one flat blade for it and the motors' terminals)
# brain_board's J8 is a 3.5 mm terminal now (screw_terminal draws the 5.00-pitch MX128 and
# asserts it): drawn as its box until screw_terminal learns the part (2026-11-14)
# optical_board's J4 (the ribbon header underneath) is drawn by src.deck_v2_region with its socket
SKIP = {"optical_board": ("J4",)}
# boards drawn with their plugs in (BOARDS.solid(mated=True)): NONE. This is a view, not a fit
# study, and a mated solid carries each side-entry plug's RUN as a bare box (SIDE_PLUG_RUN)
# that no model replaces -- J11-J20 showed as big boxes in front of the screw terminals
# (user, 2026-11-14: "that shouldn't appear in the render"). The JST crimp housings are drawn
# by the web export from its own plug models either way.
MATED = set()


@lru_cache(maxsize=None)
def _parts(board):
    # kept: keyed on the code and the geom.json it opens, so an unchanged board is a read
    from cadkit.kept import kept
    return tuple(kept(_build, board))


def _facing_plus_y_mirrored(w, x, y, z):
    """Own frame -> instrument, component side toward +Y and board X = -instrument X."""
    return (w.rotate((0, 0, 0), (1, 0, 0), -90).rotate((0, 0, 0), (0, 1, 0), 180)
            .translate((x, y, z)))


def _flat_up(w, x, y, z):
    """Own frame -> instrument, component side up: a translation."""
    return w.translate((x, y, z))


# Raspberry Pi's own CM5 model, RP-007222-DD-2 "rpi-cm5 3D_STEP" (CM5R5-3dsteps.step, Spatial
# InterOp AP214, 2024-12-17), from pip.raspberrypi.com Compute Module 5 design files. *.step is
# git-ignored, so the file lives here locally; without it the view keeps the drawn stand-in.
CM5_STEP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "elec", "models", "CM5R5-3dsteps.step")


def _cm5_seat():
    """The pin-1-side CM5 hole AS THE BOARD HAS IT (cm5_mech.check_fit on the brain board's
    geom.json): the view draws the module on the board's own holes, never on cm5_mech.HOLE0.

    ⚠ WHY (user, 2026-11-25: "enforce that the render places the CM5 accurately"): the routed
    board's CM5 group (J201/J202 and the four holes) sat 8.4 mm -X of HOLE0, the view drew the
    module at HOLE0, and J201 showed bare beside the module. A board the module cannot fit
    (holes not one CM5IO rectangle, or a DF40 pad > 0.1 mm off its seat on them) STOPS the
    view rather than drawing a module where it would not go."""
    import json as _json
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "elec"))
    import cm5_mech as CM5
    g = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "elec", "geom",
                     "brain_board.geom.json")
    h0, bad = CM5.check_fit(_json.load(open(g)))
    if bad:
        raise SystemExit("new_boards_view: the CM5 does not fit the brain board -- %s" % "; ".join(bad))
    return h0


def _plugs_on_receptacles(plugs, tol=0.15):
    """The STEP's two DF40 plugs (already moved into the board frame) must sit centred on J201 /
    J202's receptacles: a wrong turn or offset in _cm5_step stops the view."""
    have = []
    for s in plugs:
        b = s.BoundingBox()
        have.append(((b.xmin + b.xmax) / 2.0, (b.ymin + b.ymax) / 2.0))
    for ref in ("J201", "J202"):
        fx0, fx1, fy0, fy1 = BG.footprint("brain_board", ref)["fab"]
        cx, cy = (fx0 + fx1) / 2.0, (fy0 + fy1) / 2.0
        near = [p for p in have if abs(p[0] - cx) < 5.0 and abs(p[1] - cy) < 15.0]
        if len(near) != 1:
            raise SystemExit("new_boards_view: no CM5 STEP plug over %s at (%.2f, %.2f); plugs at %s"
                             % (ref, cx, cy, [(round(x, 2), round(y, 2)) for x, y in have]))
        px = sum(p[0] for p in near) / len(near)
        py = sum(p[1] for p in near) / len(near)
        if math.hypot(px - cx, py - cy) > tol:
            raise SystemExit("new_boards_view: the CM5 STEP's plug over %s is %.2f mm off it (%.2f, %.2f vs %.2f, %.2f)"
                             % (ref, math.hypot(px - cx, py - cy), px, py, cx, cy))


def _cm5_step(t):
    """(pcb, top parts, plugs) of Raspberry Pi's CM5 STEP in the brain board's frame, or None.

    THE MODEL'S FRAME (read off the file, 2026-11-15): the module 55 (x) by 40 (y), PCB z 0..1.1,
    holes at (3.5, 3.5) .. (51.5, 36.5), the DF40 plugs under it at y 1.5-4.5 and 35.5-38.5
    (z down to -1.11), the SoC centred at (31.99, 16.98) -- RP-008180-DS-7 Fig. 4's 31.99 from
    the pin-99 edge and 16.98 from the pin-200 edge. In OUR frame (_cm5's docstring) the pin-101
    row is the +X edge and the pin-1 end +Y, so the model's y = 0 edge is our +X edge and its
    x = 0 edge our -Y edge: a +90 degree turn about Z (det +1, no mirror), then its corner at
    (x1, y0) and its underside on the 1.5 mm DF40 stack."""
    if not os.path.exists(CM5_STEP):
        return None
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "elec"))
    import cm5_mech as CM5
    x0, y0, x1, y1 = CM5.outline(_cm5_seat())
    z0 = t + CM5.STANDOFF_H
    sols = cq.importers.importStep(CM5_STEP).solids().vals()
    pcb = max(sols, key=lambda s: s.Volume())
    move = lambda s: s.rotate((0, 0, 0), (0, 0, 1), 90).translate((x1, y0, z0 - 0.03))
    # the two DF40 plugs: the solids hanging to the stack's full depth (z -1.11) and 21.5 long; the
    # module's ~400 other underside parts (passives, z > -0.85) ride with the top parts
    is_plug = lambda s: (s is not pcb and s.BoundingBox().zmin < -1.0
                         and max(s.BoundingBox().xlen, s.BoundingBox().ylen) > 15.0)
    plugs = [move(s) for s in sols if is_plug(s)]
    if len(plugs) != 2:
        raise SystemExit("new_boards_view: the CM5 STEP has %d DF40 plug(s), not 2" % len(plugs))
    _plugs_on_receptacles(plugs)
    tops = [move(s) for s in sols if s is not pcb and not is_plug(s)]
    W = lambda ss: cq.Workplane("XY").newObject([cq.Compound.makeCompound(ss)])
    return cq.Workplane("XY").newObject([move(pcb)]), W(tops), W(plugs)


def _cm5(t):
    """(module, soc) in the brain board's own frame: the Compute Module 5 on its two DF40s.

    Holes and outline from elec/cm5_mech.py (Raspberry Pi's CM5IO carrier); the 1.5 mm stack,
    the 1.24 module PCB and the 2.2 SoC (4.94 mounted height) from RP-008180-DS-7 4.1.1; the
    SoC's centre from Fig. 4 (31.99 from the pin-99 edge, 16.98 from the pin-200 edge -- the
    module's +Y edge is its pin-1 end, its +X edge the pin-101 row). The SoC is drawn 15 x 15
    (scaled off Fig. 4): a stand-in, not a datasheet dimension."""
    import sys as _sys
    import os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "elec"))
    import cm5_mech as CM5
    h0 = _cm5_seat()
    x0, y0, x1, y1 = CM5.outline(h0)
    z0 = t + CM5.STANDOFF_H
    mod = (cq.Workplane("XY").box(x1 - x0, y1 - y0, CM5.MODULE_PCB_T, centered=False)
           .edges("|Z").fillet(3.0).translate((x0, y0, z0)))
    for hx, hy in CM5.holes(h0):
        mod = mod.cut(cq.Workplane("XY").circle(CM5.HOLE_D / 2).extrude(5.0).translate((hx, hy, z0 - 1.0)))
    sx, sy, ss, sh = x1 - 16.975, y0 + 31.9875, 15.0, 2.2
    soc = cq.Workplane("XY").box(ss, ss, sh).translate((sx, sy, z0 + CM5.MODULE_PCB_T + sh / 2))
    # HOW IT PLUGS IN (user, 2026-11-14: "how does the CM5 attach ... I don't see pins"): no
    # pins -- two 100-way 0.4 mm Hirose DF40 mezzanines under the module, J201 / J202 on our
    # side. Each is drawn as the pair it is: our receptacle (the footprint body, VIEW_HEIGHT 1.0),
    # the CM5's plug hanging from the module's underside to meet it (1.5 stack), and a gold
    # lead on each of the 200 pads, past the receptacle's body, where the solder joints are.
    plug = leads = None
    for ref in ("J201", "J202"):
        f = BG.footprint("brain_board", ref)
        fx0, fx1, fy0, fy1 = f["fab"]
        cx, cy = (fx0 + fx1) / 2.0, (fy0 + fy1) / 2.0
        w, l = (fx1 - fx0) - 0.6, (fy1 - fy0) - 0.6          # the plug inside the receptacle's walls
        hp = CM5.STANDOFF_H - VIEW_HEIGHT[f["fpid"].split(":")[-1]]
        pb = cq.Workplane("XY").box(w, l, hp).translate((cx, cy, z0 - hp / 2.0))
        plug = pb if plug is None else plug.union(pb)
        pts = []
        for x, y in f["pads"].values():
            s = 1.0 if x > cx else -1.0
            pts.append((x + s * 0.2, y))                       # the pad's outer half, past the body
        ld = (cq.Workplane("XY").pushPoints(pts).rect(0.35, 0.2).extrude(0.12).translate((0, 0, t)))
        leads = ld if leads is None else leads.union(ld)
    return mod, soc, plug, leads


# HOW THE CM5 IS HELD (owner 2026-12-10: "we already have a requirement for a small flathead that can fit in the
# screw terminals. We could use that same size flathead to attach the cm5"): four SLOTTED M2.5 x 6 cheese-head
# screws (DIN 84: head 4.5 x 1.6, slot 0.6) from the module's side, each through a printed 1.5 mm ring between
# the module and the board (the DF40 stack height, elec/cm5_mech.STANDOFF_H) into an M2.5 hex nut behind the
# board. The 2.0 x 0.4 blade of the motor terminals (INSTALL_NOTES) turns them; no new tool. Fitted on the
# bench before the board slides in. Behind the board the screw's end stands 1.66 and the nut 2.0: the body is
# 4.2 behind the board there (measured in the model 2026-12-10), so a longer screw (x 8: 3.66) is NOT used.
CM5_SCREW_L = 6.0
CM5_HEAD = (4.5, 1.6)              # DIN 84 M2.5: head diameter, height
CM5_SLOT = (0.6, 0.7)              # its slot: wide, deep
CM5_NUT = (5.0, 2.0)               # ISO 4032 M2.5: across flats, thick
CM5_RING_OD = 4.5                  # the hole + one 0.9 bead a side: inside cm5_mech.STANDOFF_OD's copper keep-out (5.0)


def _cm5_hardware(t):
    """(screws, rings, nuts), each a list of four, in the brain board's own frame (top face at z = t)."""
    import sys as _sys
    import os as _os
    _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "elec"))
    import cm5_mech as CM5
    assert CM5_RING_OD <= CM5.STANDOFF_OD + 1e-6, "the ring is wider than the board's keep-out"
    z_mod = t + CM5.STANDOFF_H + CM5.MODULE_PCB_T          # the module's top: the head's seat
    tip = z_mod - CM5_SCREW_L                               # the screw's end, behind the board (z < 0)
    assert -tip >= 0.75 * CM5_NUT[1], "the M2.5 x %g has %.2f of thread in its nut" % (CM5_SCREW_L, -tip)
    assert -tip <= 2.2, "the M2.5 x %g stands %.2f behind the board: only 2.2 is checked clear" % (CM5_SCREW_L, -tip)
    screws, rings, nuts = [], [], []
    for hx, hy in CM5.holes(_cm5_seat()):
        sc = (cq.Workplane("XY").circle(1.25).extrude(CM5_SCREW_L).translate((hx, hy, tip))
              .union(cq.Workplane("XY").circle(CM5_HEAD[0] / 2).extrude(CM5_HEAD[1]).translate((hx, hy, z_mod))))
        sc = sc.cut(cq.Workplane("XY").box(CM5_HEAD[0] + 1.0, CM5_SLOT[0], CM5_SLOT[1] + 0.01, centered=(True, True, False))
                    .translate((hx, hy, z_mod + CM5_HEAD[1] - CM5_SLOT[1])))
        screws.append(sc)
        rings.append(cq.Workplane("XY").circle(CM5_RING_OD / 2).circle(CM5.HOLE_D / 2).extrude(CM5.STANDOFF_H)
                     .translate((hx, hy, t)))
        nuts.append(cq.Workplane("XY").polygon(6, CM5_NUT[0] / 0.8660254).circle(1.25).extrude(CM5_NUT[1])
                    .translate((hx, hy, -CM5_NUT[1])))
    return screws, rings, nuts


def _cb_check() -> None:
    """The connector board as drawn sits on the seat the body draws for it (src.direct_bench CB_*):
    its outline, its M4 hole over the boss, its underside on the boss's top."""
    from . import direct_bench as DB
    g = BG.load("connector_board")
    w, h = g["outline_mm"]
    box = ((CB_X - w / 2, CB_X + w / 2), (CB_Y - h / 2, CB_Y + h / 2))
    assert all(abs(a - b) < 0.02 for p, q in zip(box, DB.CB_BOX) for a, b in zip(p, q)), (
        "connector board drawn at %s, the body seats %s" % (box, DB.CB_BOX))
    holes = [((min(x for x, _ in hh) + max(x for x, _ in hh)) / 2 + CB_X,
              (min(y for _, y in hh) + max(y for _, y in hh)) / 2 + CB_Y) for hh in g["holes"]]
    assert any(abs(x - DB.CB_BOSS[0]) < 0.02 and abs(y - DB.CB_BOSS[1]) < 0.02 for x, y in holes), (
        "no connector board hole over the body's boss %s: %s" % (DB.CB_BOSS[:2], holes))
    assert abs(CB_Z - DB.CB_BOSS[2]) < 1e-6 and abs(g["thickness_mm"] - DB.CB_T) < 1e-6


def _opt_at() -> tuple:
    from . import deck_v2_region as DV
    (x0, x1), (y0, y1) = DV.OPT_R2_X, DV.OPT_R2_Y
    return ((x0 + x1) / 2.0, (y0 + y1) / 2.0, DV.PLINTH_TOP)


def boards() -> list:
    _cb_check()
    out = []
    place = (
        # the 320 x 70 brain is NOT drawn: the brain board is the brain now (2026-11-13), and
        # the old board read as a second connector board in the view (user, 2026-11-14)
        # board -X = instrument +X, parts toward +Y: (x, y, z) -> (-x, z, y)
        ("brain_board", _facing_plus_y_mirrored, (OB_X, OB_BACK_Y, OB_Z)),
        ("connector_board", _flat_up, (CB_X, CB_Y, CB_Z)),
        # optical_board R2 (bronner, in progress): its frame is the outline's centre with board
        # +X / +Y = instrument +X / +Y, underside on the plinth (elec/optical_board.py)
        ("optical_board", _flat_up, _opt_at()),
    )
    from cadkit.web.finishes import made_of
    for b, pose, at in place:
        solid, ink = _parts(b)
        out.append(("%s_pcb" % b, made_of(pose(solid, *at), "board")))
        if ink is not None:
            out.append(("%s_pcb_silk" % b, made_of(pose(ink, *at), "ink")))
        if b == "brain_board":
            import json as _json
            import os as _os
            _g = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),
                               "elec", "geom", "brain_board.geom.json")
            _t = _json.load(open(_g))["thickness_mm"]
            mod, soc, plug, leads = _cm5(_t)
            real = _cm5_step(_t)             # Raspberry Pi's own model, when it is on this machine
            if real is not None:
                mod, soc, plug = real
            out.append(("brain_board_cm5", made_of(pose(mod, *at), "board")))
            out.append(("brain_board_cm5_soc", made_of(pose(soc, *at), "polished")))
            out.append(("brain_board_cm5_plug", made_of(pose(plug, *at), "nylon")))
            out.append(("brain_board_df40_leads", made_of(pose(leads, *at), "gold")))
            # the four slotted M2.5 that hold the module, their printed rings and their nuts (_cm5_hardware)
            for i, (sc, rg, nt) in enumerate(zip(*_cm5_hardware(_t))):
                out.append(("brain_board_cm5_screw_%d" % i, made_of(pose(sc, *at), "steel")))
                out.append(("brain_board_cm5_ring_%d" % i, made_of(pose(rg, *at), "petg-gf")))
                out.append(("brain_board_cm5_nut_%d" % i, made_of(pose(nt, *at), "stainless")))
        if b == "optical_board":
            # the comb and the filter strip between the board and the strings (src/optical_comb.py,
            # a draft the user asked to see, 2026-12-02)
            from . import optical_comb as OC
            oc = OC.parts()
            out.append(("optical_comb", made_of(pose(oc["comb"], *at), "pctg-black")))
            out.append(("optical_filter", made_of(pose(oc["filter"], *at), "glass")))
            # the lid's two hidden square nuts and the M3 x 8 that come up into them from under the plinth
            for i, (n, sc) in enumerate(zip(oc["nuts"], oc["screws"])):
                out.append(("optical_lid_nut_%d" % i, made_of(pose(n, *at), "steel")))
                out.append(("optical_lid_screw_%d" % i, made_of(pose(sc, *at), "steel")))
        # the ribbon headers' IDC sockets and a stub of each ribbon (src/ribbon_socket.py)
        from . import ribbon_socket as RS
        rs = RS.parts(b)
        if rs:
            out.append(("%s_idc" % b, made_of(pose(rs["socket"], *at), "nylon")))
            out.append(("%s_idc_ribbon" % b, made_of(pose(rs["ribbon"], *at), "pvc")))
        # the screw plugs in their pluggable headers (src/pluggable_terminal.py): the connector
        # board's J4 / J5 / J11-J20 and, since 2026-12-01, the brain board's J8 (user: "I like that
        # you drew the male part too, the brain board was missing that")
        from . import pluggable_terminal as PT
        if PT.refs(b):
            tb = PT.parts(b)
            out.append(("%s_tb_header" % b, made_of(pose(tb["header"], *at), "nylon")))
            out.append(("%s_tb_plug" % b, made_of(pose(tb["housing"], *at), "nylon")))
            out.append(("%s_tb_screws" % b, made_of(pose(tb["metal"], *at), "steel")))
        if "J8" in SKIP.get(b, ()):
            from . import screw_terminal as ST
            for k, v in ST.parts(b, "J8").items():
                out.append(("%s_term%s" % (b, "" if k == "housing" else "_metal"), pose(v, *at)))
    return out


def assembly() -> list:
    from . import direct_bench as DB
    # ob_board is branner's stand-in for the brain board (the gates' courtyards): the
    # routed board drawn here replaces it
    # ...and optical_board is the lead's stand-in for the optical board, replaced the same way
    return [p for p in DB.assembly() if p[0] not in ("ob_board", "optical_board")] + boards()


# ── WHERE A BOARD'S HEADER IS, IN THE INSTRUMENT (lead, 2026-11-23) ───────────────────────────────
# One answer for every board the harness wires to, read from the code that places each board in
# the model -- never typed: tools/harness_runs.py measured three of its ends from guesses (UI J2,
# fret J1, optical) until this.
#   brain_board, connector_board   as boards() poses them (above)
#   ui_board                       src.ui_panel.ui_pcb() lays the routed board unflipped at
#                                  board_centre() / board_z0(), and src.direct_bench moves the whole
#                                  UI station +Y by ui_parts()[1]
#   optical                        DECLARED, not routed: src.deck_v2_region's J4 (j4_pose), the
#                                  interface the redesigned board keeps (2 x 10 under the strip)
#   fret_led                       src.fret_light's own placing of the routed board (_placed), at
#                                  the deck's board height (src.deck_v2.BOARD_BOT)
def header_pose(board: str, ref: str) -> tuple:
    """(x, y, z) in instrument mm of the middle of footprint `ref`'s F.Fab body on `board`, 1 mm
    tall off the board's component face (what a lead's end is measured from)."""
    import cadquery as cq
    if board == "optical":
        # no routed board yet (being redesigned): its J4 is DECLARED by the panel it sits on
        from . import deck_v2_region as R
        if ref != "J4":
            raise KeyError("header_pose: the optical board declares J4 only, not %s" % ref)
        R.check_j4_mirror()
        return R.j4_pose()
    from . import board_geom as BG
    f = BG.footprint(board, ref)
    x0, x1, y0, y1 = f["fab"]
    if board in ("brain_board", "connector_board"):
        w = cq.Workplane("XY").box(x1 - x0, y1 - y0, 1).translate(((x0 + x1) / 2, (y0 + y1) / 2, 0.5))
        w = (_facing_plus_y_mirrored(w, OB_X, OB_BACK_Y, OB_Z) if board == "brain_board"
             else _flat_up(w, CB_X, CB_Y, CB_Z))
        c = w.val().BoundingBox().center
        return (c.x, c.y, c.z)
    t = BG.load(board)["thickness_mm"]
    up = 1.0 if f["side"] == "F" else -1.0
    zf = t + 0.5 if up > 0 else -0.5                   # the face the part stands on, 0.5 off it
    if board == "ui_board":
        from . import ui_panel as U, direct_bench as DB
        cx, cy = U.board_centre()
        return (cx + (x0 + x1) / 2, cy + DB.ui_parts()[1] + (y0 + y1) / 2, U.board_z0() + zf)
    if board == "fret_led":
        from . import fret_light as FL, deck_v2 as DK
        return (FL.board_cx("all") + (x0 + x1) / 2, (y0 + y1) / 2, DK.BOARD_BOT + zf)
    raise KeyError("header_pose: %s is not placed in the instrument" % board)
