import numpy as np, sys
sys.path.insert(0, r"C:/Users/gus/Sync/Documents/Archive/3D/public-steel-guitar-branner/bench")
from publicbench.optical import demod, string_inputs
from scipy.signal import butter, sosfiltfilt
d = np.load("shade.npz")
FS = 192000
for s in (10, 9, 1):
    conv, sa, sb = string_inputs(s)
    x = d["c%d" % conv]
    for nm, sl in (("A", sa), ("B", sb)):
        r = x[:, sl].astype(float)
        print("string %d%s: raw min %d max %d, clipped %d" % (s, nm, r.min(), r.max(), np.sum(np.abs(r) > 32000)))
        q = r[: len(r) // 4 * 4].reshape(-1, 4)       # the 4 phases of the 48 kHz carrier
        seg = 48000 // 2                               # 0.5 s windows (in carrier periods)
        a = demod(r)
        hp = sosfiltfilt(butter(4, [2000, 20000], btype="band", fs=48000, output="sos"), a)
        lo = sosfiltfilt(butter(4, [70, 1500], btype="band", fs=48000, output="sos"), a)
        rows = []
        for k in range(0, len(q) // seg):
            w = q[k * seg:(k + 1) * seg]
            ph = w.mean(axis=0)
            rows.append((k * 0.5, ph.mean(), (ph[0] - ph[2]), (ph[1] - ph[3]),
                         np.sqrt(np.mean(hp[k * seg:(k + 1) * seg] ** 2)),
                         np.sqrt(np.mean(lo[k * seg:(k + 1) * seg] ** 2))))
        print("   t    dc(mean)  I-car   Q-car   hiss2-20k  string70-1500")
        for t, dc, i, qq, h, l in rows:
            print("  %4.1f %8.0f %7.0f %7.0f %8.1f %8.1f" % (t, dc, i, qq, h, l))
