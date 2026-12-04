import json, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
d = json.load(open(sys.argv[1])); y0, y1 = float(sys.argv[2]), float(sys.argv[3]); hx = float(sys.argv[4])
import os
L = os.environ.get("PL","F.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,B.Cu").split(",")
fig, ax = plt.subplots(1, len(L), figsize=(13*len(L), 13 * (y1 - y0) / (2 * hx) + 0.6))
opens = set(sys.argv[6].split(",")) if len(sys.argv) > 6 else set()
for a, l in zip([ax] if len(L) == 1 else ax, L):
    a.set_xlim(-hx, hx); a.set_ylim(y0, y1); a.set_aspect("equal"); a.set_title(l); a.set_xticks([]); a.set_yticks([])
    for p in d["pads"]:
        if not (y0 - 1 < p[3][1] < y1 + 1): continue
        if p[6] in (l, "*.Cu"):
            c = "red" if p[2] in opens else ("0.6" if p[2] in ("GND", "+3V3A") else "tab:blue")
            a.add_patch(Rectangle((p[3][0] - p[4] / 2, p[3][1] - p[5] / 2), p[4], p[5], color=c))
            if l in ("F.Cu", "B.Cu") and p[6] != "*.Cu" : a.text(p[3][0]-p[4]/2, p[3][1]-0.1, (p[0]+"."+p[1]+" "+p[2])[:22], fontsize=5.5)
    for t in d["tracks"]:
        if t[1] == l and (y0 - 1 < t[2][1] < y1 + 1):
            a.plot([t[2][0], t[3][0]], [t[2][1], t[3][1]], color="0.5" if t[0] in ("GND", "+3V3A") else "tab:green", lw=72 * t[4] * 13 / (2 * hx) * 0.9, solid_capstyle="round")
    for v in d["vias"]:
        if y0 - 1 < v[1][1] < y1 + 1: a.add_patch(Circle(v[1], v[2] / 2 if len(v) > 2 else 0.3, color="0.4" if v[0] in ("GND", "+3V3A") else "k"))
plt.tight_layout(); plt.savefig(sys.argv[5], dpi=int(os.environ.get("DPI","75")))
