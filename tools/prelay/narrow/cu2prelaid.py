"""cu2prelaid.py <routed cu.json> <start cu.json (pads + the declared segments)> <out prelaid.json>

The bench's copper as elec/optical_board_prelaid.json: every track and via that the start file does not hold
(the start file's tracks are the generator's declared photodiode links, which stay declared), plus the list of
plane pads that reach a via through the copper here ("stitched": the flow's own stitcher leaves those alone).
Bench frame = board frame (centre origin), so nothing is moved."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import maze2 as M, maze3 as Z

d = json.load(open(sys.argv[1])); b0 = json.load(open(sys.argv[2]))
key = lambda t: json.dumps([t[0], t[1], [round(v, 3) for v in t[2]], [round(v, 3) for v in t[3]]])
old = {key(t) for t in b0["tracks"]} | {key([t[0], t[1], t[3], t[2]]) for t in b0["tracks"]}
tracks = [[t[0], t[1], t[4], [t[2], t[3]]] for t in d["tracks"] if key(t) not in old
          and not t[0].startswith(("GHOST_", "LANE", "FENCE", "EDGE"))]
vias = [[v[0], v[1][0], v[1][1], 0.3 if v[2] > 0.5 else 0.2, v[2]] for v in d["vias"] if not v[0].startswith(("GHOST_", "LANE", "FENCE", "EDGE"))]
stitched = []
b = M.Board(d)
for net in ("GND", "+3V3A"):
    nv = [v for v in d["vias"] if v[0] == net]
    for ms in Z.components(b, net):
        def inside(x, y, k=None):
            i, j = M.ij(x, y)
            return any(ms[kk][j, i] for kk in (range(len(M.LAYERS)) if k is None else [k]))
        if any(inside(*v[1]) for v in nv):
            stitched += ["%s.%s" % (p[0], p[1]) for p in d["pads"] if p[2] == net and p[1] and p[6] in M.LAYERS
                         and inside(p[3][0], p[3][1], M.LAYERS.index(p[6]))]
# a plated-hole ground land (the emitters' hole) is on every layer: it is its own way to the plane
stitched += ["%s.%s" % (p[0], p[1]) for p in d["pads"] if p[2] in ("GND", "+3V3A") and p[1] and p[6] == "*"]
allp = {"%s.%s" % (p[0], p[1]) for p in d["pads"] if p[2] == "GND" and p[1] and p[6] in ("F.Cu", "B.Cu")}
pour_only = sorted(allp - set(stitched))          # ground lands with no via of their own: on the face's ground pour
out = {"pour_only": pour_only, "tracks": tracks, "vias": vias, "remove_tracks": [], "remove_vias": [], "stitched": sorted(set(stitched))}
json.dump(out, open(sys.argv[3], "w"), indent=0)
print("%d tracks, %d vias, %d stitched pads; pour only: %s" % (len(tracks), len(vias), len(out["stitched"]), " ".join(pour_only)))
