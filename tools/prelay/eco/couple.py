"""couple.py <board>: how close the switching nets come to the photodiode summing nodes (TIA_IN_*).
For each aggressor class: the copper of that class within 0.6 mm (edge to edge, same layer) of any TIA_IN
track, pad or via barrel, as total length of aggressor track inside that band and the closest approach."""
import sys, re, math, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; MM = pcbnew.FromMM
CLS = [("LED_ROW (48 kHz, 0.64 A)", r"LED_ROW$"), ("LED_K / LED_A (48 kHz, 64 mA)", r"LED_[KA]\d+$"), ("LED_GATE / OPT_EMIT (48 kHz edge)", r"LED_GATE$|OPT_EMIT$"),
       ("V_LED (rail, 48 kHz ripple)", r"V_LED$"), ("SAI clock / frame / data", r"SAI_"), ("I2C (set-up only)", r"I2C2_|ADC_S[CD][AL]\d"),
       ("EMIT_EN / SHDNZ / LED_EN (static)", r"EMIT_EN|SHDNZ|LED_EN$")]
tr = [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T]; vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
vic_t = [t for t in tr if t.GetNetname().startswith("TIA_IN")]; vic_v = [v for v in vias if v.GetNetname().startswith("TIA_IN")]
vic_p = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname().startswith("TIA_IN")]
print("summing-node copper: %d tracks %.0f mm, %d vias, %d pads" % (len(vic_t), sum(mm(t.GetLength()) for t in vic_t), len(vic_v), len(vic_p)))
def dseg(p, a, c):
    ax, ay, cx, cy = a.x, a.y, c.x, c.y; dx, dy = cx - ax, cy - ay; L2 = dx * dx + dy * dy
    u = 0 if L2 == 0 else max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    return math.hypot(p[0] - ax - u * dx, p[1] - ay - u * dy)
BAND = MM(0.6)
for name, rx in CLS:
    R = re.compile(rx); tot = 0.0; best = (9e9, None); per = collections.Counter()
    for t in tr:
        if not R.search(t.GetNetname()): continue
        L = t.GetLayer(); n = max(1, int(mm(t.GetLength()) / 0.1)); s, e = t.GetStart(), t.GetEnd(); step = mm(t.GetLength()) / n
        vt = [v for v in vic_t if v.GetLayer() == L]; vp = [p for p in vic_p if p.IsOnLayer(L)]
        for i in range(n + 1):
            pt = (s.x + (e.x - s.x) * i / n, s.y + (e.y - s.y) * i / n); d = 9e9; who = None
            for v in vt:
                q = dseg(pt, v.GetStart(), v.GetEnd()) - v.GetWidth() / 2 - t.GetWidth() / 2
                if q < d: d, who = q, v.GetNetname()
            for v in vic_v:
                q = math.hypot(pt[0] - v.GetPosition().x, pt[1] - v.GetPosition().y) - MM(0.225) - t.GetWidth() / 2
                if q < d: d, who = q, v.GetNetname() + " via"
            for p in vp:
                q = math.hypot(pt[0] - p.GetPosition().x, pt[1] - p.GetPosition().y) - max(p.GetSize().x, p.GetSize().y) / 2 - t.GetWidth() / 2
                if q < d: d, who = q, v.GetNetname() + " pad" if False else p.GetNetname() + " pad"
            if d < BAND: tot += step; per[b.GetLayerName(L)] += step
            if d < best[0]: best = (d, "%s by %s on %s at (%.1f, %.1f)" % (t.GetNetname(), who, b.GetLayerName(L), mm(pt[0]) - 100, 100 - mm(pt[1])))
    print("%-36s within 0.6 mm: %6.1f mm  %s | closest %.2f mm: %s" % (name, tot, dict((k, round(v, 1)) for k, v in per.items()), mm(best[0]), best[1]))
