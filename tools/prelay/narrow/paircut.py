"""paircut.py <base cu.json> <k 0..4> <out>: one converter pair's cell as a bench: pads in its window (re-centred on y),
the photodiode links, no other copper. The window is the pair's 18.727 pitch, shifted +SH so the upper string's
switch band is inside. Prints the window's centre."""
import json, sys
d = json.load(open(sys.argv[1])); k = int(sys.argv[2]); SH = 0.0; PITCH = 9.3635 * 2; M = 5.0
P = {}
for p in d["pads"]:
    P.setdefault(p[0], {})[p[1]] = p
sy = [P["D%d" % i]["3"][3][1] for i in range(1, 11)]
yc = (sy[2 * k] + sy[2 * k + 1]) / 2.0 + SH
lo, hi = yc - PITCH / 2, yc + PITCH / 2
ins = lambda y: lo - M <= y < hi + M
out = {"pads": [[p[0], p[1], p[2], [p[3][0], round(p[3][1] - yc, 4)]] + p[4:] for p in d["pads"] if ins(p[3][1])],
       "tracks": [[t[0], t[1], [t[2][0], round(t[2][1] - yc, 4)], [t[3][0], round(t[3][1] - yc, 4)], t[4]] for t in d["tracks"]
                  if t[0].startswith("TIA_IN") and ins(t[2][1]) and ins(t[3][1])], "vias": []}
json.dump(out, open(sys.argv[3], "w")); print("%d pads, %d link tracks; window centre y %.4f" % (len(out["pads"]), len(out["tracks"]), yc))
