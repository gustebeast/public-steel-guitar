"""Show the v2 lever's layout in this worktree's viewer tab:  py -3.12 -m src.lever_v2_view
Three groups on ONE housing design (lever_v2.THROWS): the knee lever (rest / half stop / full / folded), the
vertical knee lever (rest / half / full), and two pedals side by side at the pedal pitch on a bar stand-in (one at
rest, one pressed)."""
import pathlib
import cadquery as cq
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


def add(kind, deg, tag, dx, dy, turn=0.0, skip=()):
    """One lever at (dx, dy). turn: the unit turned this far about Z first (how it lies in the instrument)."""
    def mv(w):
        return (w.rotate((0, 0, 0), (0, 0, 1), turn) if turn else w).translate((dx, dy, 0))
    for name, wp in L.assembly(deg, kind):
        if name in skip:
            continue
        if name == "lv_board":
            # THE ROUTED BOARD WITH ITS REAL PARTS (user, 2026-12-04): the solid and its lettering, moved together
            # and otherwise untouched, so the web export finds the board and swaps its boxes for component models
            solid, ink, plug, heads = (mv(q) for q in L.sensor_board(view=True))
            # one entry per solid: the export splits a multi-solid part, and a split piece no longer matches made_of
            for nm, grp, mat, rgb in (("plug", plug, "nylon", (0.10, 0.45, 0.20)), ("screws", heads, "steel", (0.75, 0.75, 0.78))):
                for i, sol in enumerate(grp.val().Solids() if hasattr(grp, "val") else grp.Solids()):
                    parts.append((f"lever_sensor_tb_{nm}_{tag}_{i}", made_of(sol, mat), rgb))
            parts.append((f"lever_sensor_pcb_{tag}", made_of(solid, "board"), mask_rgb("green")))
            parts.append((f"lever_sensor_pcb_{tag}_silk", made_of(ink, "ink"), (0.95, 0.95, 0.95)))
            continue
        key = next(k for k in sorted(COL, key=len, reverse=True) if name.startswith(k))
        h = COL[key]
        rgb = tuple(int(h[k:k + 2], 16) / 255 for k in (1, 3, 5))
        mat = ("petg-gf" if name in L.PRINTED else "brass" if "insert" in name else
               "polished" if key in ("lv_axle", "lv_pin", "lv_brg", "lv_roller") else "steel")
        shown = placed(wp, mv) if (dx or dy or turn) else wp
        # one underscore: "__" would make it a component of a parent part, not a part of its own
        parts.append((f"{name}_{tag}", made_of(shown, mat), rgb))


for i, (deg, tag) in enumerate(((0.0, "rest"), (15.0, "half"), (30.0, "full"), (-90.0, "fold"))):
    add("knee", deg, "knee_" + tag, 0.0, i * 70.0)
t = L.THROWS["vert"]
for i, (deg, tag) in enumerate(((0.0, "rest"), (t / 2, "half"), (t, "full"))):
    add("vert", deg, "vert_" + tag, 200.0, i * 70.0)
# THE VERTICAL LEVER AS A SLED (user, 2026-12-04: the scissor "is too tall ... guide rods and bushings, like a sled?";
# "my lever has 12mm travel"; "align it along the Y axis"). A CONCEPT in stand-in boxes; only the spring unit is
# real, THE NORMAL WAY UP (upside down its board's plugs open into the body). Two guide rods hang from the body
# behind the unit's end cap; a CARRIER -- a bushing tower on each rod, joined only by the pad, so the adjusting
# screws stay in reach between them -- slides on them: the knee pushes the pad straight up. The unit's CRANK drops
# from the hub, runs back under the housing and ends in a roller on the pad's top: the pad lifts it SLED_TRAVEL,
# the roller takes up the crank's arc. DRAWN AS IT LIES IN THE INSTRUMENT: its length along Y, the end cap and its
# adjusting screws toward the player (-Y).
import math
SLED_T = L.THROWS["sled"]
SLED_CRANK = L.ARM_LENS["sled"]
SLED_CRANK_T, SLED_ROLL = 8.0, 8.0
SLED_ELBOW = (0.7, L.Z_BOT - 0.5 - SLED_CRANK_T / 2)     # where the crank turns back under the housing
SLED_ROD, SLED_BUSH = 6.0, 20.0                          # the rods; the carrier's bushing length on them
SLED_ROD_X, SLED_ROD_Y = SLED_ELBOW[0] - SLED_CRANK - 14.0, 22.0
SLED_PAD = (70.0, 60.0, 4.0)
SLED_TURN = 90.0                                         # unit -X (the end cap) -> instrument -Y


def sled(deg, tag, dx, dy):
    a = math.radians(SLED_T - deg)
    ex, ez = SLED_ELBOW
    tx, tz = ex - SLED_CRANK * math.cos(a), ez - SLED_CRANK * math.sin(a)   # the crank's end
    crank = box_at(SLED_CRANK, 2 * L.HUB_HW, SLED_CRANK_T, x=-SLED_CRANK / 2).rotate((0, 0, 0), (0, 1, 0), -math.degrees(a)).translate((ex, 0, ez))
    drop = L._rot(box_at(L.ARM_T, 2 * L.HUB_HW, -ez + 0.01, x=ex, z=ez / 2), deg)
    hub = cq.Workplane("XZ").circle(L.HUB_D / 2 + 2.0).extrude(2 * L.HUB_HW).translate((0, L.HUB_HW, 0))
    out = [("sled_crank", crank.union(drop).union(hub), "#f28c28"),
           ("sled_roller", cq.Workplane("XZ").circle(SLED_ROLL / 2).extrude(10.0).translate((tx, 5.0, tz)), "#d0d0d4")]
    pad_top = tz - SLED_ROLL / 2
    x1 = SLED_ROD_X - 8.0
    car = box_at(*SLED_PAD[:2], SLED_PAD[2], x=x1 + SLED_PAD[0] / 2, z=pad_top - SLED_PAD[2] / 2)
    for sy in (-1, 1):
        car = car.union(box_at(16.0, 16.0, SLED_BUSH, x=SLED_ROD_X, y=sy * SLED_ROD_Y, z=pad_top - SLED_PAD[2] + SLED_BUSH / 2))
    out.append(("sled_carrier", car, "#f2b628"))
    zr = ez - SLED_CRANK * math.sin(math.radians(SLED_T)) - SLED_ROLL / 2 - SLED_PAD[2] - 0.5   # under the carrier at rest
    for sy in (-1, 1):
        out.append((f"sled_rod{'ab'[sy > 0]}", cq.Workplane("XY").circle(SLED_ROD / 2).extrude(L.Z_TOP - zr).translate((SLED_ROD_X, sy * SLED_ROD_Y, zr)), "#d0d0d4"))
    out.append(("sled_body_standin", box_at(L.X_FRONT - x1, 2 * L.HOUS_HW + 20.0, 3.0, x=(L.X_FRONT + x1) / 2, z=L.Z_TOP + 1.5), "#555a60"))
    for name, wp, h in out:
        rgb = tuple(int(h[k:k + 2], 16) / 255 for k in (1, 3, 5))
        shown = wp.rotate((0, 0, 0), (0, 0, 1), SLED_TURN).translate((dx, dy, 0))
        parts.append((f"{name}_{tag}", made_of(shown, "polished" if "rod" in name or "roller" in name else "petg-gf"), rgb))
    return pad_top - SLED_PAD[2]


for i, (deg, tag) in enumerate(((0.0, "rest"), (SLED_T / 2, "half"), (SLED_T, "full"))):
    add("sled", deg, "sled_" + tag, 400.0 + i * 100.0, 0.0, turn=SLED_TURN, skip=("lv_lever", "lv_set_screw", "lv_set_nut"))
    low = sled(deg, "sled_" + tag, 400.0 + i * 100.0, 0.0)
    print("sled (concept) %s: the pad's underside is %.1f under the body" % (tag, L.Z_TOP - low))
print("sled (concept): the pad rises %.1f, straight up; the crank turns %.1f deg" % (L.SLED_TRAVEL, SLED_T))
t = L.THROWS["pedal"]
PX = -260.0
for i, (deg, tag) in enumerate(((0.0, "rest"), (t, "full"))):
    add("pedal", deg, "pedal_" + tag, PX, i * PEDAL_PITCH)
bar = box_at(L.X_BAY - L.X_END, 2 * PEDAL_PITCH, BAR_H, x=PX + (L.X_BAY + L.X_END) / 2, y=PEDAL_PITCH / 2, z=L.Z_BOT - BAR_H / 2)
parts.append(("pedal_bar_standin", made_of(bar, "petg-gf"), (0.35, 0.35, 0.38)))
print(L.report())
from src import board_geom as BG
print(show(parts, root=ROOT, boards=BG.BOARDS, title="Lever v2: knee (rest / half / full / folded), vertical knee (rest / half / full), the vertical knee as a sled on guide rods (concept), two pedals on a bar"))
