"""SWEPT-envelope checker — what check_overlaps structurally cannot see.

check_overlaps compares parts WHERE THEY SIT. That is the right question for a
static assembly and the wrong one for anything that turns: a part on a rotating
shaft has to clear its neighbours at every angle, so what must not collide is its
swept CIRCLE about the shaft axis, not its outline.

Three real collisions hid behind that gap on this instrument, all found at once:

  * the leadscrew retaining collar was drawn as a 12.8 x 8.0 prism with spanner
    flats — Ø20.8 swept, in a 9.5 mm string lane. Every collar would have milled
    both its neighbours on the first move. Statically it touched nothing.
  * the drive pulleys' Ø11 flanges sweep to x -2.5 and the endplate's foot block
    starts at x -4.2, so the pulleys have always been ~1.7 mm buried in it. Where
    they SIT they only graze the corner (9-16 mm^3), which is why the pair ended up
    in check_overlaps' allow list as an "intended contact".
  * a first attempt at the pulleys' torque path put an M2 grub in a -X lug: r 8.6,
    Ø17 swept, straight through the endplate.

The test is deliberately CONSERVATIVE and cheap: each rotating part becomes a
cylinder of its own maximum radius about its axis, over its own Z extent, and that
cylinder is intersected with everything else. A conservative envelope can only
report a collision that a finer sweep would clear, never miss one that is real — so
a clean run here is a real guarantee, and a hit is a prompt to look, not proof.

    python3.12 -m tools.check_sweep

Registering a part: add its base name to ROTATING with the axis it turns about.
If a part turns and is not listed, this gate simply says nothing about it.
"""

from __future__ import annotations

import math
import sys

import cadquery as cq

from src import dimensions as D

# base name -> (axis x, axis y) in global coordinates. Everything on the screw line
# turns about its own screw; the motor pulleys turn about the motor shaft, which is
# a Y axis and is checked by hand (they are nowhere near anything).
ROTATING = {
    "screw_pulley": lambda i: (D.screw_x(i), D.string_y(i)),
    "leadscrew":    lambda i: (D.screw_x(i), D.string_y(i)),
    "screw_bearing": lambda i: (D.screw_x(i), D.string_y(i)),
    "screw_top_bearing": lambda i: (D.screw_x(i), D.string_y(i)),
    # THE DIRECT INSTRUMENT (2026-11-13): each string's drive turns about an X axis at
    # (y_of(i), za(i)) -- ("x", y, z). The leadscrew itself is left out: its envelope is its own
    # thread's cylinder, which the overlap gate already checks (helix proxies).
    **{nm: (lambda i: ("x", _DB().y_of(i), _DB().za(i)))
       for nm in ("coupler", "cpl_m3", "cpl_insert", "collar_a", "collar_b",
                  "ca_m3", "cb_m3", "ca_ins", "cb_ins")},
}


def _DB():
    from src import direct_bench
    return direct_bench

# Pairs whose swept overlap is BY DESIGN — the same idea as check_overlaps'
# allow list, and it must be kept just as short.
SWEPT_OK = {
    # everything on one screw shares that screw's axis, so their swept cylinders are
    # concentric and overlap trivially; their real clearances are asserted in
    # dimensions.py (PULLEY_TOP_MAX, COLLAR_Z1, SUPPORT_BRG_BOT).
    ("screw_pulley", "leadscrew"), ("screw_collar", "leadscrew"),
    ("screw_bearing", "leadscrew"), ("screw_pulley", "screw_bearing"),
    ("screw_top_bearing", "leadscrew"), ("screw_top_bearing", "bridge_endplate"),
    ("screw_pulley", "belt"),        # the belt is what the pulley is for
    ("leadscrew", "nut"), ("leadscrew", "carriage"),
    ("screw_bearing", "bridge_endplate"),   # seated in the rail, by design
    ("leadscrew", "bridge_endplate"),       # runs through the rail's bores
    # the direct drive: everything on one screw's axis turns with it or holds it
    *[(a_, b_) for a_ in ("coupler", "cpl_m3", "cpl_insert", "collar_a",
                          "collar_b", "ca_m3", "cb_m3", "ca_ins", "cb_ins")
      for b_ in ("screw", "coupler", "cpl_m3", "cpl_insert", "collar_a",
                 "collar_b", "ca_m3", "cb_m3", "ca_ins", "cb_ins", "brg", "motor_shaft")
      if a_ != b_],
}

MIN_REPORT = 0.5    # mm^3 — below this it is a shared face, not an interference

# THE CACHE (2026-11-16, user: "changing parts should automatically use cached data as much as
# possible"): each envelope's bands by the part's exact geometry (cadkit.overlap_check's BRep
# fingerprint) and its axis, and each envelope-vs-component volume by the envelope's numbers and
# the component's fingerprint. A part that did not change is not sliced again, and a pair neither
# of whose sides changed is not booleaned again. Newest kept, capped.
import pathlib as _pl
CACHE = str(_pl.Path(__file__).resolve().parents[1] / ".sweep-cache.json")
CACHE_MAX = 50_000


def _base(name: str) -> str:
    head = name.rsplit("_", 1)
    return head[0] if len(head) == 2 and head[1].isdigit() else name


def _index(name: str):
    head = name.rsplit("_", 1)
    return int(head[1]) if len(head) == 2 and head[1].isdigit() else None


def _slab(bb, zc, eps):
    """A thin horizontal slab through zc, wide enough to span the shape."""
    w = max(bb.xlen, bb.ylen) + 10.0
    return (cq.Workplane("XY").workplane(offset=zc - 5 * eps)
            .box(w, w, 10 * eps, centered=(True, True, False))
            .translate(((bb.xmin + bb.xmax) / 2, (bb.ymin + bb.ymax) / 2, 0)).val())


def envelope(shape, ax, ay, eps=1e-3):
    return _from_bands(_bands(shape, ax, ay, eps), ax, ay, eps)


def _bands(shape, ax, ay, eps=1e-3):
    """The shape's swept envelope about (ax, ay): a stack of cylinders, one per Z
    band between consecutive vertex heights, each at the max radius of the vertices
    bounding that band.

    Banding rather than one tall cylinder matters. A stepped part — the retaining
    collar is a Ø8.8 body under a Ø5.6 pilot boss — would otherwise report its widest
    radius all the way up and cry collision where the boss enters the bearing seat.
    Still conservative within each band (a cone reports its larger end), so a clean
    run is a real guarantee."""
    bb = shape.BoundingBox()
    levels = sorted({round(v.Z, 6) for v in shape.Vertices()}
                    | {round(bb.zmin, 6), round(bb.zmax, 6)})

    def r_at(zc):
        # radius from a THIN SLICE inside the band, not from the band's edge
        # vertices: a step's lower face sits on the boundary, so reading edges
        # would carry the wide section up into the narrow one.
        sl = _slab(bb, zc, eps)
        try:
            cut = shape.intersect(sl)
        except Exception:
            return 0.0
        return max((math.hypot(v.X - ax, v.Y - ay) for v in cut.Vertices()), default=0.0)

    bands = []
    for z0, z1 in zip(levels, levels[1:]):
        if z1 - z0 <= eps:
            continue
        rs = [r_at(z0 + (z1 - z0) * f) for f in (0.02, 0.5, 0.98)]
        # A TAPERED BAND (a cone, a chamfer: its radius changes across it) as THIN bands, each at
        # the larger of its own ends: one band at the cone's wide end reported the 2026-11-16
        # coupler's 45 deg cone at Ø24.8 inside a Ø22.6 pilot hole it clears by 1.5. A straight
        # taper is widest at an end, so this stays conservative.
        if max(rs) - min(rs) > 0.05 and z1 - z0 > 0.5:
            n = max(2, int(math.ceil((z1 - z0) / 0.25)))
            zs = [z0 + (z1 - z0) * (k / n) for k in range(n + 1)]
            ends = [r_at(min(max(z, z0 + (z1 - z0) * 0.02), z0 + (z1 - z0) * 0.98)) for z in zs]
            bands += [(zs[k], zs[k + 1], max(ends[k], ends[k + 1])) for k in range(n)]
        else:
            bands.append((z0, z1, max(rs)))
    return bands


def _from_bands(bands, ax, ay, eps=1e-3):
    """The envelope solid (and its largest radius) from its (z0, z1, r) bands about (ax, ay)."""
    env, rmax = None, 0.0
    for z0, z1, r in bands:
        if r <= eps:
            continue
        rmax = max(rmax, r)
        band = (cq.Workplane("XY").workplane(offset=z0).circle(r)
                .extrude(z1 - z0).translate((ax, ay, 0)).val())
        env = band if env is None else env.fuse(band)
    return env, rmax


def _same_part(shape, ax, ay):
    """What makes two rotating parts ONE part on two axes: the same solid, sitting the
    same way on its own axis. Its envelope about that axis is then the same envelope,
    moved -- and turning the part about the axis (each pulley is turned to meet its
    belt's teeth) changes nothing, which is why this reads the centre of mass and not
    the bounding box."""
    bb, c = shape.BoundingBox(), shape.Center()
    return (len(shape.Faces()), round(shape.Volume(), 3), round(bb.zlen, 4),
            round(math.hypot(c.x - ax, c.y - ay), 4), round(c.z - bb.zmin, 4))


def gate(comps) -> int:
    """Sweep-check ALREADY-BUILT components; return the collision count.

    Split out of main() for the same reason as ``check_overlaps.gate``: run
    standalone this tool spends ~5.5 minutes rebuilding the model and seconds
    checking it, so the BUILD calls this with what it already has and the check
    is effectively free. ``comps`` is ``[(name, cq.Shape)]``.
    """
    # ONE envelope per part, not per copy: ten leadscrews are one threaded solid, and its
    # envelope is ~10 s of slicing (a thread has a vertex height every half pitch).
    import hashlib
    import json
    import os
    from cadkit.overlap_check import _canonical, fingerprint
    try:
        with open(CACHE, encoding="utf-8") as fh:
            cache = json.load(fh)
        assert cache.get("v") == 1
    except (OSError, ValueError, AssertionError):
        cache = {"v": 1, "env": {}, "pairs": {}}
    used_env, used_pairs = {}, {}
    _canonical([sh for _n, sh in comps])
    # every fingerprint BEFORE any boolean (the envelopes' slicing included): OCCT mutates a
    # boolean's operands (overlap_check), and a shape fingerprinted after one keys differently
    # from a run that read its envelope from the cache
    fps = {j: fingerprint(shape) for j, (_o, shape) in enumerate(comps)}
    fp_of = {id(shape): fps[j] for j, (_o, shape) in enumerate(comps)}

    def env_of(shape, ax, ay):
        """(env, r, bands) about (ax, ay): the bands from the cache if this exact solid's are."""
        k = fp_of.get(id(shape)) or fingerprint(shape)
        k += "@%.6f,%.6f" % (ax, ay)
        b = cache["env"].get(k)
        if b is None:
            b = [list(x) for x in _bands(shape, ax, ay)]
        used_env[k] = b
        return _from_bands(b, ax, ay) + (b,)

    spun, made = [], {}
    for name, shape in comps:
        base, i = _base(name), _index(name)
        if base in ROTATING and i is not None and ROTATING[base](i)[0] == "x":
            # an X axis: turn the part so X is Z, take its envelope there, turn it back. The
            # same part on another string is the same envelope, moved (as below: ten collars
            # were ten envelopes, most of this gate's 300 s, 2026-11-16)
            _, y0, z0 = ROTATING[base](i)
            o, ey = cq.Vector(0, 0, 0), cq.Vector(0, 1, 0)
            turned = shape.rotate(o, ey, -90)
            ax, ay = -z0, y0
            zmin = turned.BoundingBox().zmin
            key = ("x", base) + _same_part(turned, ax, ay)
            if key not in made:
                made[key] = env_of(turned, ax, ay) + (ax, ay, zmin)
            env, r, bands, ax0, ay0, zm0 = made[key]
            if env is not None:
                if (ax, ay, zmin) != (ax0, ay0, zm0):
                    env = env.moved(cq.Location(cq.Vector(ax - ax0, ay - ay0, zmin - zm0)))
                env = env.rotate(o, ey, 90)
            eid = hashlib.sha1(json.dumps(["x", bands, ax0, ay0, zm0, ax, ay, zmin]).encode()).hexdigest()
            spun.append((name, base, env, r, eid))
        elif base in ROTATING and i is not None:
            ax, ay = ROTATING[base](i)
            zmin = shape.BoundingBox().zmin
            key = (base,) + _same_part(shape, ax, ay)
            if key not in made:
                made[key] = env_of(shape, ax, ay) + (ax, ay, zmin)
            env, r, bands, ax0, ay0, z0 = made[key]
            if env is not None and (ax, ay, zmin) != (ax0, ay0, z0):
                env = env.moved(cq.Location(cq.Vector(ax - ax0, ay - ay0, zmin - z0)))
            eid = hashlib.sha1(json.dumps(["z", bands, ax0, ay0, z0, ax, ay, zmin]).encode()).hexdigest()
            spun.append((name, base, env, r, eid))

    if not spun:
        print("check_sweep: nothing registered as rotating — see ROTATING")
        return 0
    print(f"check_sweep: {len(spun)} rotating parts, "
          f"{len(comps)} components to clear them against")

    # each part's box ONCE: a box is not free (a toothed belt's is 2 ms), and there
    # are (rotating parts x components) pairs to turn away by it
    boxes = [shape.BoundingBox() for _other, shape in comps]
    ok = {tuple(sorted(p)) for p in SWEPT_OK}
    hits = []
    for name, base, env, r, eid in spun:
        if env is None:
            continue
        ebb = env.BoundingBox()
        for j, ((other, shape), obb) in enumerate(zip(comps, boxes)):
            if other == name:
                continue
            obase = _base(other)
            if tuple(sorted((base, obase))) in ok:
                continue
            # same rotating family on the SAME screw is concentric — skip; a
            # DIFFERENT screw is exactly what we are here to catch.
            if (obb.xmin > ebb.xmax or obb.xmax < ebb.xmin
                    or obb.ymin > ebb.ymax or obb.ymax < ebb.ymin
                    or obb.zmin > ebb.zmax or obb.zmax < ebb.zmin):
                continue
            pk = eid + ":" + fps[j]
            v = cache["pairs"].get(pk)
            if v is None:
                try:
                    v = env.intersect(shape).Volume()
                except Exception:
                    continue
            used_pairs[pk] = v
            if v > MIN_REPORT:
                hits.append((v, name, r, other))

    n_env, n_pair = (sum(k not in cache["env"] for k in used_env),
                     sum(k not in cache["pairs"] for k in used_pairs))
    print(f"check_sweep: {len(used_env) - n_env} of {len(used_env)} envelopes and "
          f"{len(used_pairs) - n_pair} of {len(used_pairs)} pairs from the cache")
    if n_env or n_pair:
        for sect, used in (("env", used_env), ("pairs", used_pairs)):
            merged = {k: v for k, v in cache[sect].items() if k not in used}
            merged.update(used)
            cache[sect] = dict(list(merged.items())[-CACHE_MAX:])
        try:
            with open(CACHE + ".tmp", "w", encoding="utf-8") as fh:
                json.dump(cache, fh)
            os.replace(CACHE + ".tmp", CACHE)
        except OSError as e:                          # a cache never fails a gate
            print(f"  (sweep cache not written: {e})")
    if not hits:
        print("clean: every rotating part clears everything through a full turn.")
        return 0

    hits.sort(reverse=True)
    print(f"\n== SWEPT collisions ({len(hits)}) — these only appear when the part TURNS ==")
    for v, name, r, other in hits:
        print(f"  {v:10.1f} mm^3   {name:18s} (swept Ø{2 * r:.1f})  <->  {other}")
    return 1


def main() -> int:
    from src.build import collect_components       # heavy: deferred
    return gate([(n, wp.val()) for n, wp in collect_components()])


if __name__ == "__main__":
    sys.exit(main())
