"""Fast SINGLE-PART build for iteration -- imports only the part's own module, not all of
`src.build` (26s of module-level geometry you don't need). ~20x faster per part, and with
ZERO staleness risk: it builds fresh from the current source every time -- the only thing
cached is the name->module MAP (rebuilt whenever build.py changes), never geometry.

  python3.12 -m tools.fast_build carriage            # rebuild carriage and queue it in step_files/, fast
  python3.12 -m tools.fast_build kv_housing kv_lever # a few parts
  python3.12 -m tools.fast_build --list              # parts this fast path can handle
  python3.12 -m tools.fast_build --refresh           # force-rebuild the name->module map

The canonical GUARANTEED build stays `python3.12 -m src.build` (full set + assembly). This is
an opt-in accelerator for the inner loop. Parts whose builder can't be reconstructed from the
map (fused/multi-module ones like the pedal bar) fall back with a message to use src.build.

HOW: most PARTS builders are `[heal](__import__("src.X", ...).ATTR)`. We import src.build ONCE
(the slow 26s) to read PARTS, disassemble each builder to recover (module, attr, heal?), and
cache that tiny map keyed by build.py's hash. Thereafter a part rebuild imports ONLY src.X.
"""

from __future__ import annotations

import argparse
import dis
import hashlib
import json
import pathlib
import sys
import time
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]
BUILD_PY = ROOT / "src" / "build.py"
MAP_FILE = pathlib.Path(__file__).with_name("fast_build_map.json")
_MISSING = object()        # tells a STALE map from a legitimate rot of None


def _reconstruct(builder, buildmod):
    """Recover {module, attr, heal} from a builder we can rebuild via a LAZY import:
      * [heal](__import__("src.X", ...).ATTR)                  -> module src.X, member ATTR
      * [heal](ALIAS.member[()]) where ALIAS is a module bound -> that module, member
        at build.py top (`import components as C`, ...)
    Returns None for shapes we can't (partial(pre-built object), fused multi-module bars, ...).
    At REBUILD the member is called iff it's callable, so both a function (LG.leg_sleeve())
    and a pre-built object (mod.kv_housing) come out right."""
    code = getattr(builder, "__code__", None)
    if code is None:
        return None                                   # functools.partial etc. -> fall back
    heal = "heal" in code.co_names
    instrs = list(dis.get_instructions(builder))
    members = [i.argval for i in instrs if i.opname in ("LOAD_ATTR", "LOAD_METHOD")]

    srcs = [c for c in code.co_consts if isinstance(c, str) and c.startswith("src.")]
    if len(srcs) == 1 and members:                    # __import__("src.X").MEMBER
        return {"module": srcs[0], "attr": members[-1], "heal": heal}

    for k, ins in enumerate(instrs):                  # ALIAS.member, ALIAS a build.py module
        if ins.opname in ("LOAD_GLOBAL", "LOAD_NAME", "LOAD_DEREF") and isinstance(ins.argval, str):
            obj = getattr(buildmod, ins.argval, None)
            if isinstance(obj, types.ModuleType) and obj.__name__.split(".")[0] in ("src", "cadkit"):
                mem = next((i.argval for i in instrs[k + 1:k + 3]
                            if i.opname in ("LOAD_ATTR", "LOAD_METHOD")), None)
                if mem:
                    return {"module": obj.__name__, "attr": mem, "heal": heal}
    return None


def _build_map():
    """Import src.build ONCE (slow) and disassemble every PARTS builder into a lazy-rebuild map."""
    print("building name->module map (one-time src.build import ~26s)...", flush=True)
    from src import build as B
    entries = {}
    for name, (builder, path, _note) in B.PARTS.items():
        rec = _reconstruct(builder, B)
        if rec:
            rec["path"] = path
            # THE PART'S BED FACE TRAVELS WITH IT. This writes to the REAL
            # part STEP, so a fast rebuild that exported un-posed would
            # quietly replace a posed file with an un-posed one -- two export
            # paths disagreeing about the one fact cadkit.orientation exists
            # to keep single. The rotation is carried in the map (which is
            # invalidated by build.py's hash, so it cannot go stale) rather
            # than re-derived here, because src.build is the only place that
            # knows which module declares which part.
            _o = B.PRINT_ORIENTATION[name]
            rec["print_rot"] = _o.rot
            rec["print_why"] = _o.why
            rec["print_confirmed"] = _o.confirmed
            entries[name] = rec
    payload = {"build_hash": hashlib.sha256(BUILD_PY.read_bytes()).hexdigest(),
               "total_parts": len(B.PARTS), "entries": entries}
    MAP_FILE.write_text(json.dumps(payload, indent=2))
    return payload


def _load_map(refresh=False):
    cur = hashlib.sha256(BUILD_PY.read_bytes()).hexdigest()
    if not refresh and MAP_FILE.exists():
        try:
            m = json.loads(MAP_FILE.read_text())
            if m.get("build_hash") == cur:
                return m
        except Exception:
            pass
    return _build_map()


def fast_build(name, entries):
    """Rebuild one part by importing ONLY its module. Returns seconds, or None if unsupported."""
    rec = entries.get(name)
    if rec is None:
        return None
    from importlib import import_module
    from cadkit.step_export import export_print
    from cadkit.orientation import PrintOrientation as PO
    t = time.perf_counter()
    mod = import_module(rec["module"])
    obj = getattr(mod, rec["attr"])
    if callable(obj):                    # a function (LG.leg_sleeve()) -> call it; a pre-built
        obj = obj()                      # Workplane/Assembly (mod.kv_housing) is not callable
    if rec["heal"]:
        from src.helpers import heal
        obj = heal(obj)
    # STEPs only into step_files/, queued (user, 2026-12-03): <material>-<name>.step
    from cadkit import print_queue as pq
    mat = rec["path"].split("/")[0]
    if mat not in ("petg-gf", "pctg", "tpu", "steel"):
        return None                      # a shop tool: src.build --part reads its filament from its note
    dest = pq.register(pq.file_name(mat, name), [name], "fast_build", None, "part", ROOT)
    rot = rec.get("print_rot", _MISSING)
    if rot is _MISSING:                  # a map written before bed faces were
        return None                      # recorded -- refresh it, do not guess
    if not rec.get("print_confirmed", True):
        print("  🚩 %s's print orientation is UNCONFIRMED: %s"
              % (name, rec.get("print_why", "")), flush=True)
    export_print(obj, PO(tuple(rot) if isinstance(rot, list) else rot,
                         rec.get("print_why") or "from the fast-build map",
                         rec.get("print_confirmed", True)),
                 str(dest), dest.stem)
    return time.perf_counter() - t


def main() -> None:
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(prog="fast_build")
    ap.add_argument("parts", nargs="*", help="part name(s) to rebuild fast")
    ap.add_argument("--list", action="store_true", help="list parts this fast path can handle")
    ap.add_argument("--refresh", action="store_true", help="rebuild the name->module map")
    a = ap.parse_args()

    m = _load_map(refresh=a.refresh)
    entries = m["entries"]
    if a.list or not a.parts:
        print(f"fast path handles {len(entries)}/{m['total_parts']} parts "
              f"(the rest are fused/multi-module -- use src.build --part <name>):")
        for n in sorted(entries):
            print(f"  {n:22s} <- {entries[n]['module']}")
        return

    for name in a.parts:
        dt = fast_build(name, entries)
        if dt is None:
            print(f"  {name}: not fast-buildable (fused/multi-module) -- "
                  f"python3.12 -m src.build --part {name}", file=sys.stderr)
        else:
            print(f"  {name}: rebuilt in {dt:.2f}s, queued in step_files/")


if __name__ == "__main__":
    main()
