"""fence.py <cu> add|drop: tracks of net FENCE just outside the cell's two boundaries, every layer: what is
routed while they stand stays in the cell, so the copies tile"""
import json, sys
d = json.load(open(sys.argv[1]))
d["tracks"] = [t for t in d["tracks"] if t[0] != "GHOST_FENCE"]
if sys.argv[2] == "add":
    for l in ("F.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu", "B.Cu"):
        import os
        F = float(os.environ.get('FENCE', '0.45'))
        for e in (-9.3635 - F, 9.3635 + F): d["tracks"].append(["GHOST_FENCE", l, [-9, e], [9, e], 0.1])
json.dump(d, open(sys.argv[1], "w"))
