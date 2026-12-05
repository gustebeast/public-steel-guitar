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
       "lv_tension": "#3c3c3c", "lv_rod": "#3c3c3c", "lv_stop": "#3c3c3c", "lv_clamp": "#3c3c3c", "lv_clamp_insert": "#c9a13b",
       "lv_jack": "#3c3c3c", "lv_jack_insert": "#c9a13b"}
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
    if kind == "knee" and tag.endswith("rest"):
        # THE BODY SIDE OF THE JOINT, a stand-in strip over each rail with cadkit's slot in it (lead, 2026-12-05)
        for i, sol in enumerate(mv(L.body_slots()).val().Solids()):      # one entry per solid (see the plugs above)
            parts.append((f"lv_body_slot_{tag}_{i}", made_of(sol, "petg-gf"), BODY_RGB))


BODY_RGB = (0.55, 0.57, 0.60)
for i, (deg, tag) in enumerate(((0.0, "rest"), (15.0, "half"), (30.0, "full"), (-90.0, "fold"))):
    add("knee", deg, "knee_" + tag, 0.0, i * 70.0)
# THE VERTICAL KNEE LEVER AS IT LIES IN THE INSTRUMENT (user, 2026-12-04: "align it along the Y axis"; "pointing the
# lever away from the springs so it can travel all the way to the instrument underside"). lever_v2 draws this kind
# in the pedal's frame; HERE IT IS MIRRORED TOP TO BOTTOM, springs and pin above the axle, so the knee's push UP is
# its pressing sense. Its housing and cap are lever_v2's own vert=True parts (mirrored inside, THE JOINT ON TOP, the
# board's clips at the board's height); its lever is mirrored; everything else is turned half round X (the same
# thing for a part with no hand, and its look stays right); what sits on the axle stays put, and so does THE BOARD
# -- upright on the same face, plugs opening down. Then the whole lever is turned to lie along Y, the arm toward
# the player (-Y), the end cap and its adjusting screws away from them.
VERT_TURN = -90.0                                        # unit +X (the arm) -> instrument -Y
VERT_KEEP = ("lv_axle", "lv_magnet", "lv_ring", "lv_brg", "lv_wave", "lv_board")
VERT_OWN = {"lv_housing": lambda: L.housing(vert=True), "lv_cap": lambda: L.cap(vert=True)}   # drawn as they are


def add_vert(deg, tag, dx, dy):
    def lie(w):
        return w.rotate((0, 0, 0), (0, 0, 1), VERT_TURN).translate((dx, dy, 0))
    n0 = len(parts)
    for name, wp in L.assembly(deg, "vert"):
        key = next(k for k in sorted(COL, key=len, reverse=True) if name.startswith(k))
        if key == "lv_board":
            solid, ink, plug, heads = (lie(q) for q in L.sensor_board(view=True))
            for nm, grp, mat, rgb in (("plug", plug, "nylon", (0.10, 0.45, 0.20)), ("screws", heads, "steel", (0.75, 0.75, 0.78))):
                for i, sol in enumerate(grp.val().Solids() if hasattr(grp, "val") else grp.Solids()):
                    parts.append((f"lever_sensor_tb_{nm}_{tag}_{i}", made_of(sol, mat), rgb))
            parts.append((f"lever_sensor_pcb_{tag}", made_of(solid, "board"), mask_rgb("green")))
            parts.append((f"lever_sensor_pcb_{tag}_silk", made_of(ink, "ink"), (0.95, 0.95, 0.95)))
            continue
        h = COL[key]
        rgb = tuple(int(h[k:k + 2], 16) / 255 for k in (1, 3, 5))
        mat = ("petg-gf" if name in L.PRINTED else "brass" if "insert" in name else
               "polished" if key in ("lv_axle", "lv_pin", "lv_brg", "lv_roller") else "steel")
        if name in VERT_OWN:
            shown = lie(VERT_OWN[name]())
        elif name == "lv_lever":
            shown = lie(wp.mirror("XY"))
        elif any(name.startswith(k) for k in VERT_KEEP):
            shown = placed(wp, lie)
        else:
            shown = placed(wp, lambda w: lie(w.rotate((0, 0, 0), (1, 0, 0), 180.0)))
        parts.append((f"{name}_{tag}", made_of(shown, mat), rgb))
    for name, wp in L.jack_parts(True):                    # the vertical unit's own jack, as built (not flipped)
        rgb = tuple(int(COL["lv_jack_insert" if "insert" in name else "lv_jack"][k:k + 2], 16) / 255 for k in (1, 3, 5))
        parts.append((f"{name}_{tag}", made_of(placed(wp, lie), "brass" if "insert" in name else "steel"), rgb))
    if tag.endswith("rest"):
        for i, sol in enumerate(lie(L.body_slots(True)).val().Solids()):
            parts.append((f"lv_body_slot_{tag}_{i}", made_of(sol, "petg-gf"), BODY_RGB))
    return min(w.val().BoundingBox().zmin for _n, w, _c in parts[n0:] if hasattr(w, "val"))


t = L.THROWS["vert"]
for i, (deg, tag) in enumerate(((0.0, "rest"), (t / 2, "half"), (t, "full"))):
    low = add_vert(deg, "vert_" + tag, 200.0 + i * 90.0, 0.0)
    print("vertical lever %s: its lowest point is %.1f under the body" % (tag, -L.Z_BOT - low))
print("vertical lever: %.0f of travel at the end of a %.0f arm, %.1f deg" % (L.VERT_TRAVEL, L.VERT_ARM, t))
t = L.THROWS["pedal"]
PX = -260.0
for i, (deg, tag) in enumerate(((0.0, "rest"), (t, "full"))):
    add("pedal", deg, "pedal_" + tag, PX, i * PEDAL_PITCH)
bar = box_at(L.X_BAY - L.X_END, 2 * PEDAL_PITCH, BAR_H, x=PX + (L.X_BAY + L.X_END) / 2, y=PEDAL_PITCH / 2, z=L.Z_BOT - BAR_H / 2)
parts.append(("pedal_bar_standin", made_of(bar, "petg-gf"), (0.35, 0.35, 0.38)))
print(L.report())
from src import board_geom as BG
print(show(parts, root=ROOT, boards=BG.BOARDS, title="Lever v2: knee (rest / half / full / folded), vertical knee along Y (rest / half / full), two pedals on a bar"))
