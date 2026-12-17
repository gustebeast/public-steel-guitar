"""The plug, the collar, the spring and the spring jig of one string, in this worktree's viewer tab:
    python3.12 -m src.spring_ends_view
At the origin's string: as assembled with the jig on (nut at T_TIP). 60 toward -Y: the same, the jig 30 above it.
120 toward -Y: the plug and the collar alone. 90 toward +Y: string 6's plug beside string 8's, its neighbour, as they
sit in the instrument (the slotted ears face each other)."""
import pathlib
from src import direct_bench as DB, spring_gauge as G
from cadkit.web import show
from cadkit.web.finishes import made_of
from cadkit.mesh_parts import placed

ROOT = pathlib.Path(__file__).resolve().parents[1]
I = 5
RGB = {"plug": (0.16, 0.16, 0.17), "collar": (0.12, 0.42, 0.20), "spring": (0.75, 0.76, 0.78), "jig": (0.95, 0.55, 0.16)}
src = {n.split("_")[0]: w for n, w in DB.string_parts(I, DB.T_TIP, raw=True) if n in ("plug_%d" % I, "collar_%d" % I, "spring_%d" % I)}
parts = []


def add(kind, tag, dx, dy, w=None):
    w = src[kind] if w is None else w
    mat = "steel" if kind == "spring" else "petg-gf"
    parts.append(("%s_%s" % (kind, tag), made_of(placed(w, lambda q: q.translate((dx, dy, 0))), mat), RGB[kind]))


for tag, dy in (("with_jig", 0.0), ("jig_off", -60.0)):
    for k in ("plug", "collar", "spring"):
        add(k, tag, 0.0, dy)
add("jig", "on", 0.0, 0.0, G.placed(I))
add("jig", "above", 0.0, -60.0, G.placed(I, 30.0))
add("plug", "alone", 0.0, -120.0)
add("collar", "alone", 0.0, -120.0)
add("plug", "s6_by_s8", 0.0, 90.0)
parts.append(("plug_s8_by_s6", made_of(placed(DB._anchor_plug(7), lambda q: q.translate((0, 90.0, 0))), "petg-gf"), (0.23, 0.48, 0.84)))
print(show(parts, root=ROOT, title="Spring ends, one OD (19.3): jig on / jig above / plug and collar alone / plugs 6 and 8 side by side"))
