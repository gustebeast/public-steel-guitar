"""Every test this project carries, in one command.

    python3.12 -m tools.selftest            all of them
    python3.12 -m tools.selftest elec       only those whose name has `elec` in it
    python3.12 -m tools.selftest --list

    elec/test_*.py    the ORDERED boards walked on their own copper (power states, data paths,
                      jack modes, flash paths, the far boards), and the cell tool. Plain scripts.
    tools             pytest: the datasheet reader, the Pi bench runner, the stepper model
    bench             pytest: the firmware's bench programs against the simulated boards
    cadkit            its own list (cadkit/tools/selftest.py): the shared modules and the board flow

They were four things started four ways, and nothing ran the first: on 2026-12-17 three of the
seven board tests had stood failing, two since parts were swapped on 12-09 and 12-10 (the tests
still looked for the old part names, so two good boards read as 24 faults) and one since 11-26.
Run this before a board is ordered and after any part swap. Exit code = how many failed.
"""
import concurrent.futures
import glob
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMEOUT = 900.0


def tests():
    """[(name, command, folder it runs in)]"""
    py = sys.executable
    out = [("elec." + os.path.basename(f)[:-3], [py, f], ROOT)
           for f in sorted(glob.glob(os.path.join(ROOT, "elec", "test_*.py")))]
    out.append(("tools (pytest)", [py, "-m", "pytest", "-q", "tools"], ROOT))
    out.append(("bench (pytest)", [py, "-m", "pytest", "-q"], os.path.join(ROOT, "bench")))
    out.append(("cadkit", [py, "-m", "cadkit.tools.selftest"], ROOT))
    return out


def _run(test):
    name, cmd, cwd = test
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT)
        rc, said = p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        rc, said = -1, "timed out after %.0f s" % TIMEOUT
    return name, rc, time.time() - t0, said


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--list" in argv:
        for name, cmd, cwd in tests():
            print("%-34s (in %s)  %s" % (name, os.path.relpath(cwd, ROOT), " ".join(
                "python3.12" if c == sys.executable else os.path.relpath(c, cwd) if os.path.isabs(c) else c
                for c in cmd)))
        return 0
    want = [t for t in tests() if not argv or any(a in t[0] for a in argv)]
    if not want:
        print("no test matches %s (see --list)" % " ".join(argv))
        return 1
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(want)) as ex:
        for name, rc, dt, said in ex.map(_run, want):
            lines = [ln for ln in said.splitlines() if ln.strip()]
            print("%-4s %-34s %5.1f s  %s" % ("ok" if rc == 0 else "FAIL", name, dt, lines[-1][:90] if lines else ""),
                  flush=True)
            if rc:
                bad += 1
                print("\n".join("       " + ln for ln in lines[-15:-1]))
    print("selftest: %d of %d failed" % (bad, len(want)) if bad else "selftest: all %d pass" % len(want))
    return bad


if __name__ == "__main__":
    sys.exit(main())
