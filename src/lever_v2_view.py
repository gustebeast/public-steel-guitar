"""Show the v2 lever's first-pass layout in this worktree's viewer tab:
  py -3.12 -m src.lever_v2_view [angle]      0 rest, 15 half stop, 30 full, -90 folded; "all" = the four side by side"""
import pathlib, sys
from src import lever_v2 as L
from cadkit.web import show
from cadkit.web.finishes import made_of
from cadkit.mesh_parts import placed

ROOT = pathlib.Path(__file__).resolve().parents[1]
ARG = sys.argv[1] if len(sys.argv) > 1 else "all"
ANGLES = (0.0, 15.0, 30.0, -90.0) if ARG == "all" else (float(ARG),)
COL = {"lv_magnet": "#b03030", "lv_set": "#3c3c3c", "lv_key": "#f2b628", "lv_wave": "#e04040", "lv_ring": "#f2b628", "lv_board": "#2e7d32", "lv_chip": "#202020", "lv_header": "#58b85c", "lv_plug": "#8fd08f",
       "lv_housing": "#3a7bd5", "lv_cap": "#7fb2f0", "lv_lever": "#f28c28", "lv_block": "#4caf7a", "lv_spring": "#2f6fd0",
       "lv_axle": "#d0d0d4", "lv_pin": "#d0d0d4", "lv_brg": "#d0d0d4", "lv_roller": "#d0d0d4", "lv_washer": "#b0b0b0",
       "lv_tension_insert": "#c9a13b", "lv_rod_insert": "#c9a13b", "lv_stop_insert": "#c9a13b",
       "lv_tension": "#3c3c3c", "lv_rod": "#3c3c3c", "lv_stop": "#3c3c3c", "lv_clamp": "#3c3c3c", "lv_clamp_insert": "#c9a13b"}
parts = []
for i, deg in enumerate(ANGLES):
    for name, wp in L.assembly(deg):
        key = next(k for k in sorted(COL, key=len, reverse=True) if name.startswith(k))
        h = COL[key]
        rgb = tuple(int(h[k:k + 2], 16) / 255 for k in (1, 3, 5))
        mat = ("petg-gf" if name in L.PRINTED else "brass" if "insert" in name else
               "polished" if key in ("lv_axle", "lv_pin", "lv_brg", "lv_roller") else "steel")
        shown = placed(wp, lambda w, i=i: w.translate((0, i * 70.0, 0))) if i else wp
        tag = {0.0: "rest", 15.0: "half", 30.0: "full", -90.0: "fold"}.get(deg, f"{deg:g}")
        # one underscore: "__" would make it a component of a parent part, not a part of its own
        parts.append((name if len(ANGLES) == 1 else f"{name}_{tag}", made_of(shown, mat), rgb))
print(L.report())
print(show(parts, root=ROOT, title="Lever v2, first pass (rest / half stop / full / folded)"))
