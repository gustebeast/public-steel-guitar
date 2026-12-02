import numpy as np, sys
sys.path.insert(0, r"C:/Users/gus/Sync/Documents/Archive/3D/public-steel-guitar-branner/bench")
from publicbench.optical import demod, string_inputs
from scipy.signal import butter, sosfiltfilt
d = np.load("shade.npz")
conv, sa, sb = string_inputs(10); x = d["c%d" % conv].astype(float)
A, B = demod(x[:, sa]), demod(x[:, sb])
for lo, hi, nm in ((2000, 20000, "hiss 2-20k"), (20, 200, "20-200"), (200, 2000, "200-2k")):
    sos = butter(4, [lo, hi], btype="band", fs=48000, output="sos")
    a, b = sosfiltfilt(sos, A), sosfiltfilt(sos, B)
    for t0, t1, st in ((0.5, 2.5, "quiet"), (4.0, 8.0, "hand")):
        s = slice(int(t0*48000), int(t1*48000))
        aa, bb = a[s], b[s]
        r = lambda v: np.sqrt(np.mean(v**2))
        print("%-10s %-5s A %6.1f B %6.1f  corr %+.2f  SUM %6.1f  DIFF %6.1f" % (nm, st, r(aa), r(bb), np.corrcoef(aa, bb)[0,1], r(aa+bb), r(aa-bb)))
# carrier per phase: raw phase means, quiet
q = x[: len(x)//4*4].reshape(-1, 4, 4)[:48000]
print("phase means (quiet) per slot [10A,10B]:", q[:, :, sa].mean(0).round(0), q[:, :, sb].mean(0).round(0))
# string pluck at t=0 and 3.0: fundamental?
for t0 in (0.0, 3.0, 9.4):
    s = slice(int(t0*48000), int((t0+0.5)*48000))
    w = (A+B)[s]; w = w - w.mean()
    W = np.abs(np.fft.rfft(w*np.hanning(len(w)))); f = np.fft.rfftfreq(len(w), 1/48000)
    b = (f > 100) & (f < 1500); k = np.argmax(W*b)
    print("t %.1f strongest 100-1500: %.1f Hz" % (t0, f[k]))
