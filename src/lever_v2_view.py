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
        key = next(k for k in sorted(COL, key=len, reverse=True) if name.startswith(k))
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
t = L.THROWS["pedal"]
PX = -260.0
for i, (deg, tag) in enumerate(((0.0, "rest"), (t, "full"))):
    add("pedal", deg, "pedal_" + tag, PX, i * PEDAL_PITCH)
bar = box_at(L.X_BAY - L.X_END, 2 * PEDAL_PITCH, BAR_H, x=PX + (L.X_BAY + L.X_END) / 2, y=PEDAL_PITCH / 2, z=L.Z_BOT - BAR_H / 2)
parts.append(("pedal_bar_standin", made_of(bar, "petg-gf"), (0.35, 0.35, 0.38)))
print(L.report())
print(show(parts, root=ROOT, title="Lever v2: knee (rest / half / full / folded), vertical knee (rest / half / full), two pedals on a bar"))
