"""One slow closed-loop move of string 1's nut by a number of encoder counts (+ raises), to put the bench back
after a run that left it off its start.  python3 -m publicbench.jog 6076 [--ma 1000] [--rpm 30]
The axis is zeroed BEFORE the coils come on, so a target left in the board by an earlier run cannot be run to."""
import argparse
import time

from . import servo
from .openloop import RAISE_SIGN, Rig


def main():
    a = argparse.ArgumentParser()
    a.add_argument("counts", type=int)
    a.add_argument("--ma", type=int, default=1000)
    a.add_argument("--rpm", type=int, default=30)
    a.add_argument("--max", type=int, default=7000, help="refuse a longer move than this")
    o = a.parse_args()
    if abs(o.counts) > o.max:
        raise SystemExit("refused: %d counts is over --max %d" % (o.counts, o.max))
    from .link import MotorCtrlLink
    link = MotorCtrlLink()
    rig = Rig(link)
    try:
        link.ask("P 0")                 # the board's own play loop off, as openloop does
    except Exception as e:
        print("play state not set (%s); going on" % e)
    try:
        rig.enable(False)
        rig.mode(servo.SR_VFOC)
        rig.current(o.ma)
        rig.m.set_zero()
        time.sleep(0.3)
        e0 = rig.enc()
        rig.enable(True)
        time.sleep(0.5)
        e1 = rig.enc()
        print("closed loop, %d mA; the shaft moved %+d counts when the coils came on" % (o.ma, e1 - e0), flush=True)
        if abs(e1 - e0) > 100:
            rig.enable(False)
            raise SystemExit("stopped: it moved on enable; coils off")
        rig.m.move_rel(RAISE_SIGN * o.counts, o.rpm, 50)
        t_end = time.monotonic() + 2.0 + abs(o.counts) / 16384.0 / o.rpm * 60.0 * 2
        last = None
        while time.monotonic() < t_end:
            time.sleep(0.25)
            e = rig.enc()
            if last is not None and e == last and abs((e - e1) - RAISE_SIGN * o.counts) < 20:
                break
            last = e
        e2 = rig.enc()
        print("asked %+d counts toward a raise; the shaft moved %+d (encoder sign %+d)"
              % (o.counts, (e2 - e1) * RAISE_SIGN, RAISE_SIGN), flush=True)
        rig.current(servo.DEFAULT_MA)
    finally:
        link.close()


if __name__ == "__main__":
    main()
