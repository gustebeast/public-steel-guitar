"""The drill press's whole-assembly overlap gate (cadkit overlap_check): every setup, at both ends
of the stroke.  python3.12 tools/dp_overlaps.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from cadkit.overlap_check import run
from src import drill_press as P

if __name__ == "__main__":
    bad = 0
    for setup in P.SETUPS:
        for f in (0.0, P.travel_max()):
            print(f"--- {setup}, fed {f:.1f}")
            bad += run([(n, w.val()) for n, w in P.assembly(f, setup)], P.intended_contact, jobs=1)
    sys.exit(bad)
