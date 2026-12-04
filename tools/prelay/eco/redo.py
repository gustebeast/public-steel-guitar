"""redo.py <worktree>: the hand edits after eco.py (run on the committed table + prelaid, nudges nud8.json)."""
import json, sys, os
f = os.path.join(sys.argv[1], "elec", "optical_board_prelaid.json"); p = json.load(open(f))
# the emitter row trunk's detours on In5 go with the drain supply vias they hug (A halves: +0.03, +0.055)
n = 0
for t in p["tracks"]:
    if t[0] == "LED_ROW" and t[1] == "In5.Cu":
        for e in t[3]:
            if 3.9 <= e[0] <= 4.8 and any(abs(e[1] - y) < 1.0 for y in (-23.73, -5.0, 13.72)):
                e[0] = round(e[0] + 0.03, 4); e[1] = round(e[1] + 0.055, 4); n += 1
assert n == 39, n
# a ground via for every ground land that stood on a pour island with none
p["vias"] += [["GND", x, y, 0.2, 0.45] for x, y in (
    (5.7, -48.45), (5.7, -29.75), (5.7, -11.0), (5.7, 7.7), (5.7, 26.45), (-5.85, 51.4),   # in the lands (filled vias)
    (4.51, -49.1),      # Cs58.2: SHDNZ's In3 track steps 0.12 aside for it
    (3.39, 54.5),       # R38.2: R36 / R38 slid -X off the ballast's land underneath
    (4.3, -53.05),      # U3.15 (spare pin, grounded in the netlist): string 10's gate parts
    (5.95, 53.715),     # Q1.2, the emitter row switch's source: the +3V3D track under it steps 0.07 down
    # U4's tab land (the emitter regulator, up to 0.33 W with the gate running): four more into the ground plane
    (2.68, 42.89), (3.43, 43.09), (5.28, 43.84), (5.53, 43.09))]
out = []; k = 0
for t in p["tracks"]:
    if t[0] == "SHDNZ" and t[1] == "In3.Cu" and t[3] == [[4.17, -45.9542], [4.17, -50.4042]]:
        pts = [[4.17, -45.9542], [4.17, -48.5], [4.05, -48.62], [4.05, -49.58], [4.17, -49.7], [4.17, -50.4042]]
        out += [["SHDNZ", "In3.Cu", 0.15, [a, b]] for a, b in zip(pts, pts[1:])]; k += 1
    elif t[0] == "+3V3D" and t[1] == "F.Cu" and t[3] in ([[5.32, 53.3], [5.37, 53.35]], [[6.27, 53.35], [6.37, 53.25]]):
        k += 1
    elif t[0] == "+3V3D" and t[1] == "F.Cu" and t[3] == [[5.37, 53.35], [6.27, 53.35]]:
        pts = [[5.32, 53.3], [5.34, 53.28], [6.34, 53.28], [6.37, 53.25]]
        out += [["+3V3D", "F.Cu", 0.15, [a, b]] for a, b in zip(pts, pts[1:])]; k += 1
    else:
        out.append(t)
assert k == 4, k
p["tracks"] = out
got = {"Cg10B.2", "Rk10B.2", "Cg8B.2", "Rk8B.2", "Cg6B.2", "Rk6B.2", "Cg4B.2", "Rk4B.2", "Cg2B.2", "Rk2B.2", "R35.2", "Cs58.2",
       "R38.2", "Q1.2", "Cg10A.2", "Rk10A.2", "U3.15"}
p["stitched"] = sorted(set(p["stitched"]) | got); p["pour_only"] = [x for x in p["pour_only"] if x not in got]
json.dump(p, open(f, "w"), indent=0); print("hand edits in;", len(p["vias"]), "vias; pour only:", " ".join(p["pour_only"]))
