"""Show the wood bench in this worktree's viewer tab; `nut` shows only the nut end (the housing, its steel,
the string and the plank), `coupons` adds the housing's two fit coupons beside it:
  py -3.12 -m src.wood_bench_view [nut] [coupons]"""
import pathlib
import sys

from src import wood_bench as W
from cadkit.web import show
from cadkit.web.finishes import made_of

ROOT = pathlib.Path(__file__).resolve().parents[1]
parts = W.assembly()
if "nut" in sys.argv:
    parts = [(nm, w) for nm, w in parts if nm.startswith(("nut_", "wb_nut_", "wb_string", "ghost_plank"))]
if "coupons" in sys.argv:
    parts += [("wb_nut_coupon_end", made_of(W.nh_coupon_end().translate((0.0, 120.0, 0.0)), "petg-gf")),
              ("wb_nut_coupon_frame", made_of(W.nh_coupon_frame().translate((0.0, -120.0, 0.0)), "petg-gf"))]
COL = {"wb_nut_housing": "#3a7bd5", "wb_nut_coupon": "#f28c28", "wb_": "#4caf7a", "nut_green": "#58b368",
       "nut_shoe": "#d8a03c", "nut_datum": "#c4c4c8", "nut_floor": "#b0b0b6", "nut_head_plate": "#9a9aa2",
       "nut_standoff": "#d0d0d4", "ghost_plank": "#b08a5a", "wb_string": "#e8e8e8"}


def _rgb(nm):
    if nm == "optical_r1":
        from cadkit.board_geom import mask_rgb
        return mask_rgb("black")                 # the R1 board in hand
    k = next((k for k in sorted(COL, key=len, reverse=True) if nm.startswith(k)), None)
    h = COL.get(k, "#8a8a90")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


parts = [(nm, w, _rgb(nm)) for nm, w in parts]
print(show(parts, root=ROOT, title="Wood bench: the nut clamp housing"))
