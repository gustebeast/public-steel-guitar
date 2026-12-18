"""What stands under each ribbon socket's overhang.     python3.12 elec/socket_room.py

Owner 2026-12-09: "checking for any other connector clearance items that are borderline too tall and
seeing if they can be moved". The 1.27 mm headers are bare posts; the cable's socket (Samtec FFSD,
catalogue F-226) is N x 1.27 + 4.19 long and 5.08 wide, so it overhangs the header by about 2.05 mm at
each end and reaches parts the header's own courtyard does not. On these headers (1.0 plastic, 3.9 to
4.0 of pin, src/ribbon_socket.py) the socket rests on the pin tips with its underside 1.8 to 2.3 mm
over the board, 1.3 at the worst of every tolerance.

RULE: nothing taller than UNDER_MAX stands under the socket's outline, and nothing taller than that
stands within BESIDE_MIN of it (placement +-0.1, the socket's play on its posts). Exit 1 on a breach.
Reads the routed geometry (elec/geom/<board>.geom.json), so run it after export_geom.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from src.board_geom import _HEIGHT  # noqa: E402

UNDER_MAX = 0.80          # mm: 0402 / 0603 parts and chip resistors pass, 0805 capacitors and SOT-23 do not
BESIDE_MIN = 0.20         # mm in plan, for anything taller than UNDER_MAX
# seated heights by package where the model has none (maker maxima, rounded up)
_CAP = {"0402": 0.55, "0603": 0.90, "0805": 1.45, "1206": 1.80, "1210": 2.70, "2220": 2.80}
_RES = {"0402": 0.40, "0603": 0.55, "0805": 0.65, "1206": 0.65}
_PKG = {"SOD-523": 0.70, "SOD-323": 1.10, "SOD-123": 1.35, "SOT-523": 0.90, "SOT-23": 1.45,
        "TSSOP": 1.20, "VSSOP": 1.10, "QFN": 1.00, "LQFP": 1.60}
BOARDS = ("brain_board", "connector_board", "optical_board", "ui_board")
_HDR = re.compile(r"PinHeader_2x(\d+)_P1\.27mm_Vertical")


def height(f):
    fp = f["fpid"]
    chip = re.search(r"_(0402|0603|0805|1206|1210|2220)_", fp)
    if chip:
        return (_RES if fp.split(":")[-1].startswith("R_") else _CAP).get(chip.group(1), 3.0)
    for k, v in _PKG.items():
        if k in fp:
            return v
    h = _HEIGHT.get(fp)
    return 3.0 if h is None else h          # unknown: treat as tall, so it is looked at


def sockets(g):
    for j in g["footprints"]:
        m = _HDR.search(j["fpid"])
        if not m or not j.get("fab"):
            continue
        n = int(m.group(1))
        x0, x1, y0, y1 = j["fab"]
        cx, cy, L, W = (x0 + x1) / 2.0, (y0 + y1) / 2.0, n * 1.27 + 4.19, 5.08
        box = (cx - L / 2, cx + L / 2, cy - W / 2, cy + W / 2) if (x1 - x0) > (y1 - y0) else \
              (cx - W / 2, cx + W / 2, cy - L / 2, cy + L / 2)
        yield j, n, box


def check(board):
    path = os.path.join(HERE, "geom", board + ".geom.json")
    if not os.path.exists(path):         # (returned [] until 2026-12-17: a mistyped board read as clean)
        return ["%s: no %s, nothing checked" % (board, os.path.relpath(path, os.path.dirname(HERE)))]
    g = json.load(open(path, encoding="utf-8"))
    bad = []
    for j, n, (sx0, sx1, sy0, sy1) in sockets(g):
        worst = None
        for f in g["footprints"]:
            if f["ref"] == j["ref"] or f["side"] != j["side"] or not f.get("fab"):
                continue
            h = height(f)
            if h <= UNDER_MAX:
                continue
            a0, a1, b0, b1 = f["fab"]
            gap = max(sx0 - a1, a0 - sx1, sy0 - b1, b0 - sy1)       # < 0: under the socket
            if worst is None or gap < worst[0]:
                worst = (gap, f["ref"], h)
            if gap < BESIDE_MIN:
                bad.append("%s %s (2x%d): %s, %.2f tall, %s" % (
                    board, j["ref"], n, f["ref"], h,
                    "%.2f mm UNDER the socket" % -gap if gap < 0 else "only %.2f mm beside it" % gap))
        print("%-16s %-5s 2x%-2d nearest part over %.2f tall: %s" % (
            board, j["ref"], n, UNDER_MAX,
            "none on its side" if worst is None else "%s (%.2f tall) %.2f mm clear" % (worst[1], worst[2], worst[0])))
    return bad


if __name__ == "__main__":
    bad = [b for board in (sys.argv[1:] or BOARDS) for b in check(board)]
    for b in bad:
        print("FAIL", b)
    print("socket room: %d breach(es)" % len(bad))
    sys.exit(1 if bad else 0)
