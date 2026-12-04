"""cuplot.py <cu.json> <out.png> x0 x1 y0 y1 [layers,comma] [hilite nets,comma]: one panel per layer."""
import json, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
d = json.load(open(sys.argv[1])); out = sys.argv[2]
x0, x1, y0, y1 = [float(v) for v in sys.argv[3:7]]
layers = sys.argv[7].split(",") if len(sys.argv) > 7 else ["F.Cu", "In2.Cu", "In3.Cu", "B.Cu"]
hi = set(sys.argv[8].split(",")) if len(sys.argv) > 8 else set()
W = x1 - x0; H = y1 - y0
sc = min(14.0 / W, 12.0 / H)
fig, axs = plt.subplots(1, len(layers), figsize=(W * sc * len(layers) / 1.0, H * sc))
if len(layers) == 1: axs = [axs]
def inb(p, m=1.0): return x0 - m <= p[0] <= x1 + m and y0 - m <= p[1] <= y1 + m
for ax, L in zip(axs, layers):
    for ref, num, net, p, w, h, lay in d["pads"]:
        if not inb(p, 2): continue
        if lay != "*" and lay != L: continue
        c = "red" if net in hi else ("0.6" if net == "GND" else "tab:orange")
        ax.add_patch(Rectangle((p[0] - w / 2, p[1] - h / 2), w, h, fc=c, ec="none", alpha=0.7))
        ax.text(p[0], p[1], "%s.%s\n%s" % (ref, num, net[:10]), fontsize=3.2, ha="center", va="center")
    for net, lay, a, e, w in d["tracks"]:
        if lay != L or not (inb(a) or inb(e)): continue
        c = "red" if net in hi else ("0.5" if net == "GND" else "tab:blue")
        ax.plot([a[0], e[0]], [a[1], e[1]], color=c, lw=w * sc * 72 / 2.54 / 10 * 2.54, solid_capstyle="round", alpha=0.75)
        if (abs(a[0] - e[0]) + abs(a[1] - e[1])) > 0.8:
            ax.text((a[0] + e[0]) / 2, (a[1] + e[1]) / 2, net[:10], fontsize=2.8, color="k")
    for net, p, w in d["vias"]:
        if not inb(p): continue
        ax.add_patch(Circle(p, w / 2, fc="red" if net in hi else ("0.4" if net == "GND" else "green"), ec="k", lw=0.2, alpha=0.8))
        ax.text(p[0], p[1], net[:8], fontsize=2.6, ha="center", va="center", color="w")
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.set_title(L, fontsize=7); ax.grid(lw=0.15)
    ax.tick_params(labelsize=5)
fig.savefig(out, dpi=220, bbox_inches="tight")
