import numpy as np, sys
sys.path.insert(0, r"C:/Users/gus/Sync/Documents/Archive/3D/public-steel-guitar-branner/bench")
from publicbench.optical import demod, string_inputs
d = np.load("shade.npz")
def sig(s, which):
    conv, sa, sb = string_inputs(s); x = d["c%d" % conv]
    return demod(x[:, sa if which == "A" else sb].astype(float))
def spec(a, t0, t1):
    w = a[int(t0*48000):int(t1*48000)]; w = w - w.mean()
    W = np.abs(np.fft.rfft(w * np.hanning(len(w)))) / len(w) * 4
    f = np.fft.rfftfreq(len(w), 1/48000)
    return f, W
for s in (1, 10):
    a = sig(s, "A")
    for (t0, t1, nm) in ((0.5, 2.5, "quiet/low"), (4.0, 5.0, "high"), (6.0, 7.0, "high")):
        f, W = spec(a, t0, t1)
        top = np.argsort(W * ((f > 20) & (f < 3000)))[::-1][:8]
        print("str%dA %s: top lines " % (s, nm) + ", ".join("%.0fHz %.1f" % (f[k], W[k]) for k in sorted(top)))
        for lo, hi in ((20, 200), (200, 2000), (2000, 8000), (8000, 20000)):
            b = (f >= lo) & (f < hi)
            print("    band %5d-%5d  rms %.1f" % (lo, hi, np.sqrt(np.sum(W[b] ** 2) / 2)))
# correlation between strings 1 and 10 in the 70-1500 band, high period
from scipy.signal import butter, sosfiltfilt
sos = butter(4, [70, 1500], btype="band", fs=48000, output="sos")
x1, x10, x9 = (sosfiltfilt(sos, sig(s, "A"))[4*48000:8*48000] for s in (1, 10, 9))
print("corr 1A~10A %.2f  9A~10A %.2f" % (np.corrcoef(x1, x10)[0, 1], np.corrcoef(x9, x10)[0, 1]))
c1 = d["c0"]; print("conv0 raw range", c1.min(), c1.max())
