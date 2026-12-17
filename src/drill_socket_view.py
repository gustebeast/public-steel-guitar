"""Show the horizontal drill press in this worktree's viewer tab: a wall bar flat on the shelf for its low end
hole (setup 'end0'; 'end1', 'datum', 'floor' and 'anchor' are the others), the sled retracted -- or fed:
  python3.12 -m src.drill_press_view end0 full"""
import pathlib, sys
from src import drill_socket as P
from cadkit.web import show
from cadkit.web.finishes import made_of

ROOT = pathlib.Path(__file__).resolve().parents[1]
SETUP = sys.argv[1] if len(sys.argv) > 1 else "end0"
FEED = (15.0 if sys.argv[2] == "full" else float(sys.argv[2])) if len(sys.argv) > 2 else 0.0   # mm fed, or "full"
COL = {"dp_base": "#3a7bd5", "dp_sled": "#f28c28", "dp_jaw": "#f2b628", "dp_rest": "#4caf7a", "dp_bed": "#7ac74c", "dp_cradle": "#7ac74c", "dp_spacer": "#4caf7a",
       "work_": "#b8b8b8", "dp_rod": "#c8c8c8", "dp_lm8uu": "#d8d8d8", "dp_stop_screw": "#a0a0a0",
       "dp_lock_screw": "#a0a0a0", "dp_screw": "#3c3c3c", "dp_insert": "#c9a13b", "dp_clamp_screw": "#3c3c3c",
       "dp_clamp_insert": "#c9a13b", "dp_set_screw": "#3c3c3c", "dp_set_insert": "#c9a13b",
       "dp_stop_insert": "#c9a13b",
       "dp_socket_ring": "#f2b628", "dp_socket": "#4cc7c0", "dp_retainer": "#b07cd8", "dp_tpu_ring": "#e0457b", "dp_brg_spacer": "#e8e060", "dp_big_brg": "#d0d0d4", "drill_chuck": "#2a2a2e", "drill_body": "#c9342c", "drill_bit": "#b0b0b0", "dp_roller_screw": "#3c3c3c", "dp_roller_insert": "#c9a13b"}
from cadkit.mesh_parts import placed
SIDE = 260.0                                 # several setups ("end0+datum"): each a whole press, this far apart along Y
parts = []
for i, setup in enumerate(SETUP.split("+")):
    for name, wp in P.assembly(FEED, setup):
        key = next((k for k in sorted(COL, key=len, reverse=True) if name.startswith(k)), None)
        h = COL.get(key, "#cccccc")
        rgb = tuple(int(h[k:k + 2], 16) / 255 for k in (1, 3, 5))
        mat = ("petg-gf" if name in P.PRINTED else "brass" if "insert" in name else
               "polished" if name.startswith("dp_big_brg") else "steel")
        if name == "chuck":
            mat = "nylon"                                    # its plastic faces; the metal ones say so themselves
        shown = placed(wp, lambda w: w.translate((0, i * SIDE, 0))) if i else wp
        parts.append((name if not i else f"{setup}__{name}", made_of(shown, mat), rgb))
print(show(parts, root=ROOT, title="Drill press, horizontal (drill chuck in bearings, concept)"))
