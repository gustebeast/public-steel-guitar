"""The drill press's hole table against its sources (slow: it imports the instrument).
python3.12 tools/dp_holes.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src import drill_press as P
from src.test import nut_flex_study as S

if __name__ == "__main__":
    bad = 0

    def chk(what, mine, src, tol=0.01):
        global bad
        ok = all(abs(a - b) <= tol for a, b in zip(mine, src))
        bad += not ok
        print(f"{'ok ' if ok else 'BAD'} {what}: press {tuple(mine)}  source {tuple(round(v, 3) for v in src)}")

    dsec = (*S.LAY["DATUM_X_STOCK"], S.LAY["ZD"], S.LAY["ZD"] + S.STOCK_H)               # the bench's datum: the stock's width
    fsec = (S.X_WALL_IN, S.X_WALL_IN + S.STOCK_W, S.ZF - S.STOCK_H, S.ZF)                # the bench's floor: the stock's thickness
    for name, sec, mine in (("datum", dsec, P.DATUM_HOLES), ("floor", fsec, P.FLOOR_HOLES)):
        chk(f"{name} holes off the +X edge", mine, sorted(sec[1] - x for x in S.X_TIES_BENCH))   # the press drills
        # the BENCH bars; the instrument's come machined, on S.X_TIES
        chk(f"{name} bar width, thickness", (P.TIE_W, P.TIE_T), (sec[1] - sec[0], sec[3] - sec[2]))
    chk("tie bar length, holes off its ends", (P.TIE_L, P.TIE_END), (S._bar_y(), S._bar_y() / 2 - S.Y_TIE))
    from src import direct_bench as DB                                  # minutes
    chk("wall bar end holes off the bottom edge", P.END_HOLES, sorted(z - DB.BAR_Z[0] for z in DB.EP_SCREW_Z))
    chk("wall bar section", (P.BAR_T, P.BAR_H), (DB.BAR_T, DB.BAR_H))
    dx = DB.ANCHOR[1] + DB.ANCHOR_SCREW_DX - DB.ep_x()["bar_end"]
    chk("anchor holes off the +X end", (P.ANCHOR_END,), (-dx,))
    chk("anchor holes over the bottom edge", P.ANCHOR_HOLES, sorted(z - DB.BAR_Z[0] for z in DB._anchor_screw_z()))
    sys.exit(bad)
