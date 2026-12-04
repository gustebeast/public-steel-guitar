"""Hands-off: carrier and noise of strings 9/10 (converter 4) and 1/2 (converter 0) against
emitter on-time, and with the emitters off. Linear TIA => carrier proportional to on-time."""
import os, sys, time
sys.path.insert(0, os.path.expanduser("~/public-steel-guitar/bench"))
import numpy as np
from scipy.signal import butter, sosfiltfilt
from publicbench.optical import OpticalLink, join, demod, string_inputs
o = OpticalLink()
hp = butter(4, [2000, 20000], btype="band", fs=48000, output="sos")
lf = butter(4, [20, 2000], btype="band", fs=48000, output="sos")
def take(secs=1.5):
    o.select([0, 4]); time.sleep(0.3); o.take(); time.sleep(secs); return o.take()
rows = []
for mode in ["off"] + [4, 8, 16, 24, 32, 48, 64, 96, 128]:
    if mode == "off":
        o.emitters(False); time.sleep(0.2)
    else:
        o.emitters(True); o.duty(mode); time.sleep(0.2)
    b = take()
    line = "%-4s" % mode
    for s in (1, 2, 9, 10):
        conv, sa, sb = string_inputs(s)
        _f, x = join(b, conv)
        for sl in (sa, sb):
            r = x[:, sl].astype(float)
            q = r[: len(r)//4*4].reshape(-1, 4).mean(0)
            car = np.hypot(q[0]-q[2], q[1]-q[3]) / 2
            a = demod(r)
            line += " | car %6.0f hiss %5.1f lf %5.1f pk %5d" % (car, np.sqrt(np.mean(sosfiltfilt(hp, a)**2)),
                                                          np.sqrt(np.mean(sosfiltfilt(lf, a)**2)), np.abs(r).max())
    print(line, flush=True)
o.emitters(True); o.duty(32); o.close()
