"""Hole checker: every round hole in a printed part comes from cadkit's hole cutter, not a bare cylinder.

  python3.12 -m tools.check_holes                 every src module against the baseline; exit 1 on anything new
  python3.12 -m tools.check_holes --only lever_v2 list one module's sites
  python3.12 -m tools.check_holes --all           list every site, the baseline's too
  python3.12 -m tools.check_holes --accept        rewrite the baseline to what is there now (only ever DOWN: see below)

WHY (user, 2026-12-08: "the bearing holes aren't using cadkit's hole cutter. Do we have a way to flag that so it
doesn't happen again? Holes should always use the cadkit hole cutter. If there's a special exception we can add a
flag to the hole cutter to skip the teardrop"). The lever's bearing seats were `cut(cyl_y(11.1, ..))` in a housing
built along X: a round ceiling 11 wide over each bearing, and a fit size nobody had measured for a sideways hole.
cadkit's cutters take the part's build direction and give back the right shape AND the right size:

  cadkit.supports.printable_bore(d, length, point, axis, print_up, fit=..)   any round hole
  cadkit.holes.shaft_hole(shaft_d, length, point, axis, print_up)             a shaft's or a bearing's seat
  cadkit.holes.teardrop_hole / house_hole, and cadkit.fasteners' cutters      (screws: see check_fasteners)

THE EXCEPTION is said at the cutter, with its reason: printable_bore(.., round_because="...") /
teardrop_hole(.., round_because="...") leaves the hole round. Never a bare cylinder.

WHAT IT FLAGS: a bare cylinder primitive (helpers.cyl / cyl_x / cyl_y, Solid.makeCylinder, or circle().extrude())
anywhere inside the argument of a `.cut(...)`. It reads source, not solids: a cylinder bound to a name first and
cut later is NOT seen, and a module that is not a printed part (a drawn motor, a bought bearing) is flagged the
same -- which is what the baseline is for.

THE BASELINE (tools/check_holes_baseline.json) is how many such sites each module had when this was written.
A module may go DOWN, never up: one more site than its baseline fails, a new module starts at zero. --accept
refuses to raise a number; lower them as modules are cleaned.
"""

from __future__ import annotations

import argparse
import ast
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASELINE = pathlib.Path(__file__).with_name("check_holes_baseline.json")
RAW = {"cyl", "cyl_x", "cyl_y", "makeCylinder"}


def _name(node):
    f = node.func
    return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else None


def _is_circle_extrude(node) -> bool:
    """`<..>.circle(r).extrude(h)`: a cylinder drawn by hand."""
    if _name(node) != "extrude" or not isinstance(node.func, ast.Attribute):
        return False
    inner = node.func.value
    return isinstance(inner, ast.Call) and _name(inner) == "circle"


def scan(path) -> list:
    """[(line, what)]: the bare cylinders cut out of something in one file."""
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    out = set()
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and _name(node) == "cut" and node.args):
            continue
        for sub in ast.walk(node.args[0]):
            if not isinstance(sub, ast.Call):
                continue
            if _name(sub) in RAW:
                out.add((sub.lineno, _name(sub)))
            elif _is_circle_extrude(sub):
                out.add((sub.lineno, "circle().extrude()"))
    return sorted(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", help="comma-separated module stems: list their sites")
    ap.add_argument("--all", action="store_true", help="list every site")
    ap.add_argument("--accept", action="store_true", help="lower the baseline to what is there now")
    a = ap.parse_args()
    want = {s.strip() for s in a.only.split(",")} if a.only else None
    base = json.loads(BASELINE.read_text(encoding="utf-8")) if BASELINE.exists() else {}
    found = {f.stem: scan(f) for f in sorted((ROOT / "src").glob("*.py"))}
    found = {k: v for k, v in found.items() if v}
    if a.accept:
        up = {k: (len(v), base.get(k, 0)) for k, v in found.items() if BASELINE.exists() and len(v) > base.get(k, 0)}
        if up:
            print("NOT accepted, these went up: " + ", ".join("%s %d (was %d)" % (k, n, b) for k, (n, b) in up.items()))
            return 1
        BASELINE.write_text(json.dumps({k: len(v) for k, v in found.items()}, indent=1, sort_keys=True) + "\n",
                            encoding="utf-8", newline="\n")
        print("baseline: %d site(s) in %d module(s)" % (sum(len(v) for v in found.values()), len(found)))
        return 0
    bad = 0
    for stem, hits in found.items():
        over = len(hits) - base.get(stem, 0)
        show = a.all or (want and stem in want) or (over > 0 and not want)
        if over > 0:
            bad += over
        if show:
            print("  -- src/%s.py: %d bare cylinder cut(s), baseline %d%s --" % (
                stem, len(hits), base.get(stem, 0), "   <-- %d NEW" % over if over > 0 else ""))
            for line, what in hits:
                print("    :%-5d %s" % (line, what))
    total, allowed = sum(len(v) for v in found.values()), sum(base.values())
    print("%d bare cylinder cut(s) in src (baseline %d)." % (total, allowed))
    if bad:
        print("%d NEW. Cut holes with cadkit: supports.printable_bore / holes.shaft_hole (pass the part's print_up);"
              " a hole that must stay round says so there, round_because=\"...\"." % bad)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
