"""Show the v2 lever's layout in this worktree's viewer tab:  py -3.12 -m src.lever_v2_view
Three groups on ONE housing design (lever_v2.THROWS): the knee lever (rest / half stop / full / folded), the
vertical knee lever (rest / half / full), and two pedals side by side at the pedal pitch on a bar stand-in (one at
rest, one pressed)."""
import pathlib
from src import lever_v2 as L
from src.helpers import box_at
from cadkit.web import show
from cadkit.web.finishes import made_of
from cadkit.mesh_parts import placed
from cadkit.board_geom import mask_rgb

ROOT = pathlib.Path(__file__).resolve().parents[1]
PEDAL_PITCH = 62.4                           # v1's pedal_bar.PEDAL_PITCH (78 nozzles); the user's width limit is 62
BAR_H = 27.9                                 # v1's bar height: a STAND-IN, the bar is not designed
COL = {"lv_magnet": "#b03030", "lv_set": "#3c3c3c", "lv_key": "#f2b628", "lv_wave": "#e04040", "lv_ring": "#f2b628", "lv_board": "#2e7d32", "lv_chip": "#202020", "lv_header": "#58b85c", "lv_plug": "#8fd08f",
       "lv_housing": "#3a7bd5", "lv_cap": "#7fb2f0", "lv_lever": "#f28c28", "lv_block": "#4caf7a", "lv_spring": "#2f6fd0",
       "lv_axle": "#d0d0d4", "lv_pin": "#d0d0d4", "lv_brg": "#d0d0d4", "lv_roller": "#d0d0d4", "lv_washer": "#b0b0b0",
       "lv_tension_insert": "#c9a13b", "lv_rod_insert": "#c9a13b", "lv_stop_insert": "#c9a13b",
       "lv_tension": "#3c3c3c", "lv_rod": "#3c3c3c", "lv_stop": "#3c3c3c", "lv_clamp": "#3c3c3c", "lv_clamp_insert": "#c9a13b"}
parts = []


def add(kind, deg, tag, dx, dy):
    for name, wp in L.assembly(deg, kind):
        if name == "lv_board":
            # THE ROUTED BOARD WITH ITS REAL PARTS (user, 2026-12-04): the solid and its lettering, moved together
            # and otherwise untouched, so the web export finds the board and swaps its boxes for component models
            mv = lambda w, dx=dx, dy=dy: w.translate((dx, dy, 0))   # noqa: E731
            solid, ink, plug, heads = (mv(q) for q in L.sensor_board(view=True))
            # one entry per solid: the export splits a multi-solid part, and a split piece no longer matches made_of
            for nm, grp, mat, rgb in (("plug", plug, "nylon", (0.10, 0.45, 0.20)), ("screws", heads, "steel", (0.75, 0.75, 0.78))):
                for i, sol in enumerate(grp.val().Solids() if hasattr(grp, "val") else grp.Solids()):
                    parts.append((f"lever_sensor_tb_{nm}_{tag}_{i}", made_of(sol, mat), rgb))
            parts.append((f"lever_sensor_pcb_{tag}", made_of(solid, "board"), mask_rgb("green")))
            parts.append((f"lever_sensor_pcb_{tag}_silk", made_of(ink, "ink"), (0.95, 0.95, 0.95)))
            continue
        key = next(k for k in sorted(COL, key=len, reverse=True) if name.startswith(k))
        if key == "lv_spring":
            # THE WIRE ON ITS HELIX (user, 2026-12-04), at this pose's length; one part per solid, so each keeps
            # its material through the export
            bb = wp.val().BoundingBox()
            at = (bb.xmin + dx, (bb.ymin + bb.ymax) / 2 + dy, (bb.zmin + bb.zmax) / 2)
            n = 0
            for piece in L.spring_coils(bb.xmax - bb.xmin):
                for sol in piece.translate(at).solids().vals():
                    parts.append((f"{name}_{tag}_{n}", made_of(sol, "steel"), (0.16, 0.50, 0.22)))
                    n += 1
            continue
        h = COL[key]
        rgb = tuple(int(h[k:k + 2], 16) / 255 for k in (1, 3, 5))
        mat = ("petg-gf" if name in L.PRINTED else "brass" if "insert" in name else
               "polished" if key in ("lv_axle", "lv_pin", "lv_brg", "lv_roller") else "steel")
        shown = placed(wp, lambda w, dx=dx, dy=dy: w.translate((dx, dy, 0))) if (dx or dy) else wp
        # one underscore: "__" would make it a component of a parent part, not a part of its own
        parts.append((f"{name}_{tag}", made_of(shown, mat), rgb))


for i, (deg, tag) in enumerate(((0.0, "rest"), (15.0, "half"), (30.0, "full"), (-90.0, "fold"))):
    add("knee", deg, "knee_" + tag, 0.0, i * 70.0)
t = L.THROWS["vert"]
for i, (deg, tag) in enumerate(((0.0, "rest"), (t / 2, "half"), (t, "full"))):
    add("vert", deg, "vert_" + tag, 200.0, i * 70.0)
# THE VERTICAL LEVER WITH A LEVEL PAD (user, 2026-12-03: 'flat and move parallel'): a CONCEPT in stand-in boxes. The
# lever is the vertical one unchanged (springs, half stop, screws and sensor as they are). A second pair of links,
# equal to the line from the axle to the arm's end, hangs from pivots PARA_G under the axle on the housing; a post
# joins the arm's end to the links' ends and carries the pad. The post cannot tilt, so the pad stays level; every
# point of it moves on the arm end's own arc.
import math
import cadquery as cq
PARA_G, PARA_Y, PARA_PAD = 20.0, 19.0, (70.0, 44.0, 4.0)
_xa = (L.FACE_X - L.ARM_T / 2) / 2
_a = math.radians(L.VERT_DROOP)
J1 = (_xa - (L.ARM_LENS["vert"] - 5.0) * math.cos(_a), L.VERT_ELBOW_Z - (L.ARM_LENS["vert"] - 5.0) * math.sin(_a))
_len, _ang = math.hypot(*J1), math.degrees(math.atan2(-J1[1], -J1[0]))


def _j1(deg):
    c = L._rot(cq.Workplane("XY").sphere(0.5).translate((J1[0], 0, J1[1])), deg).val().Center()
    return c.x, c.z


def para(deg, tag, dx, dy):
    out = []
    for sy in (-1, 1):
        link = box_at(_len, 3.2, 8.0, x=-_len / 2, y=sy * PARA_Y).rotate((0, 0, 0), (0, 1, 0), -_ang)
        out.append((f"para_link{'ab'[sy > 0]}", L._rot(link, deg).translate((0, 0, -PARA_G)), "#e0559a"))
        out.append((f"para_hanger{'ab'[sy > 0]}", box_at(10.0, 3.2, L.Z_BOT + PARA_G + 5.0, y=sy * (PARA_Y + 3.4),
                                                        z=(L.Z_BOT - PARA_G - 5.0) / 2), "#3a7bd5"))
    x, z = _j1(deg)
    post = box_at(8.0, 2 * PARA_Y + 3.2, PARA_G + 12.0, x=x, z=z - PARA_G / 2)
    pad = box_at(*PARA_PAD, x=x, z=z - PARA_G - 6.0 - PARA_PAD[2] / 2)
    out.append(("para_pad", post.union(pad), "#f2b628"))
    for name, wp, h in out:
        rgb = tuple(int(h[k:k + 2], 16) / 255 for k in (1, 3, 5))
        parts.append((f"{name}_{tag}", made_of(placed(wp, lambda w, dx=dx, dy=dy: w.translate((dx, dy, 0))), "petg-gf"), rgb))


t = L.THROWS["vert"]
for i, (deg, tag) in enumerate(((0.0, "rest"), (t / 2, "half"), (t, "full"))):
    add("vert", deg, "para_" + tag, 400.0, i * 70.0)
    para(deg, "para_" + tag, 400.0, i * 70.0)
_r, _f = _j1(0.0), _j1(t)
print("level-pad vertical lever (concept): the pad rises %.1f and drifts %.1f along X over the %.0f deg throw" % (
    _f[1] - _r[1], _f[0] - _r[0], t))
t = L.THROWS["pedal"]
PX = -260.0
for i, (deg, tag) in enumerate(((0.0, "rest"), (t, "full"))):
    add("pedal", deg, "pedal_" + tag, PX, i * PEDAL_PITCH)
bar = box_at(L.X_BAY - L.X_END, 2 * PEDAL_PITCH, BAR_H, x=PX + (L.X_BAY + L.X_END) / 2, y=PEDAL_PITCH / 2, z=L.Z_BOT - BAR_H / 2)
parts.append(("pedal_bar_standin", made_of(bar, "petg-gf"), (0.35, 0.35, 0.38)))
print(L.report())
from src import board_geom as BG
print(show(parts, root=ROOT, boards=BG.BOARDS, title="Lever v2: knee (rest / half / full / folded), vertical knee (rest / half / full), the same with a level pad (concept), two pedals on a bar"))
