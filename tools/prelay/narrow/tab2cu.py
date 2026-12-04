"""tab2cu.py <table.json> <flow dir> <out cu.json>: the placed board's pads straight from the placement table
(no KiCad): same format as cudump.py, plus the photodiode links the generator declares."""
import json, sys, math
tab = json.load(open(sys.argv[1])); d = sys.argv[2]
parts = json.load(open(d + "/optical_board.parts.json"))["parts"]; notes = json.load(open(d + "/optical_board.board.json"))
pads = []
for ref, (x, y, rot, side) in tab.items():
    a = math.radians(rot); c, s = math.cos(a), math.sin(a); m = -1.0 if side == "B" else 1.0
    for q in parts[ref]["pads"]:
        px, py = q["xy"]; w, h = q["size"]
        pr = (rot + m * q.get("rot", 0.0)) % 180.0
        if abs(pr - 90.0) < 1: w, h = h, w
        lay = "*" if q.get("tht") else ("B.Cu" if side == "B" else "F.Cu")
        pads.append([ref, q["num"], q["net"] or "", [round(x + c * px - s * m * py, 4), round(y + s * px + c * m * py, 4)], w, h, lay])
        if parts[ref]["fpid"] == "SOT-89-5" and q["num"] == "2":       # a custom land: the tab AND the bar across to both
            w2, h2 = (1.0, 5.2) if abs(pr - 90.0) < 1 else (5.2, 1.0)   # lead rows (the parts file gives its anchor only)
            pads.append([ref, q["num"], q["net"] or "", pads[-1][3], w2, h2, lay])
tr = []
for n, lay, w, pts in notes.get("tracks", []):
    for p, q in zip(pts, pts[1:]): tr.append([n, lay, list(p), list(q), w])
json.dump({"pads": pads, "tracks": tr, "vias": []}, open(sys.argv[3], "w")); print(len(pads), "pads,", len(tr), "declared segments")
