"""maze3.py <cu.json> <out.json> [nets-regex] [max_rips]: route whole nets on a placed board, shortest spans first.
Skips plane / power nets. Transactional rip-up (small budget) per connection."""
import copy, json, math, os, re, sys, time
import numpy as np
from scipy.ndimage import label
import maze2 as M

SKIP = re.compile(r"^(GND|\+3V3A|\+3V3D|\+5V|\+5V_A|V_LED|LED_ROW|LED_A\d+|LED_K\d+|MID)$")
WIDTH = {}
if os.environ.get("MAZE_SKIP"):
    SKIP = re.compile(os.environ["MAZE_SKIP"])
if os.environ.get("MAZE_WIDTHS"):
    WIDTH.update({a.split("=")[0]: float(a.split("=")[1]) for a in os.environ["MAZE_WIDTHS"].split(",")})


def components(b, net):
    """own copper, labelled: a list of per-component [4 masks]"""
    H, S, Mz, O, OP, OV = b.masks(net)
    lab, off = [], 0
    for k in range(len(M.LAYERS)):
        l, n = label(O[k], structure=np.ones((3, 3)))
        l[l > 0] += off
        off += n
        lab.append(l)
    par = list(range(off + 1))

    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        return x

    def join(cells):
        ls = [int(lab[k][j, i]) for k, j, i in cells if lab[k][j, i] > 0]
        for a in ls[1:]:
            par[find(a)] = find(ls[0])
    for n, p, w, mz in b.vias:
        if n == net:
            i, j = M.ij(*p)
            join([(k, j, i) for k in range(len(M.LAYERS))])
    for ref, num, n, p, w, h, lay_ in b.pads:
        if n == net and lay_ == "*":
            i, j = M.ij(p[0] + w / 2 - 0.06, p[1])
            join([(k, j, i) for k in range(len(M.LAYERS))])
    roots = {}
    for k in range(len(M.LAYERS)):
        for v in np.unique(lab[k]):
            if v > 0:
                roots.setdefault(find(int(v)), []).append((k, int(v)))
    comps = []
    for r, items in roots.items():
        ms = [np.zeros_like(O[0]) for _ in range(len(M.LAYERS))]
        for k, v in items:
            ms[k] |= lab[k] == v
        comps.append(ms)
    return comps


def snap(b, net, lay_, p):
    """a point on own copper -> the centre line / centre of what it lies on"""
    best = None
    for n, L, a, e, w, mz in b.tracks:
        if n == net and L == lay_:
            dx, dy = e[0] - a[0], e[1] - a[1]
            L2 = dx * dx + dy * dy
            t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2)) if L2 > 0 else 0.0
            q = (a[0] + t * dx, a[1] + t * dy)
            d = math.hypot(q[0] - p[0], q[1] - p[1])
            if d <= w / 2 + 0.04 and (best is None or d < best[0]):
                best = (d, [round(q[0], 3), round(q[1], 3)])
    if best:
        return best[1]
    for n, q, w, mz in b.vias:
        if n == net and math.hypot(q[0] - p[0], q[1] - p[1]) <= w / 2 + 0.04:
            return [q[0], q[1]]
    for ref, num, n, q, w, h, pl in b.pads:
        if n == net and (pl == "*" or pl == lay_) and abs(q[0] - p[0]) <= w / 2 + 0.03 and abs(q[1] - p[1]) <= h / 2 + 0.03:
            if pl == "*":
                return None
            # to the pad's centre line across its short side only
            if w <= h:
                return [q[0], round(min(max(p[1], q[1] - (h - w) / 2), q[1] + (h - w) / 2), 3)]
            return [round(min(max(p[0], q[0] - (w - h) / 2), q[0] + (w - h) / 2), 3), q[1]]
    return None


def lay(b, net, tracks, vias):
    for t in tracks:
        for a, e in zip(t[3], t[3][1:]):
            if math.hypot(a[0] - e[0], a[1] - e[1]) < 1e-6:
                continue
            item = [t[0], t[1], a, e, t[2], True]
            b.tracks.append(item)
            b.new_t.append(item)
    for v in vias:
        item = [v[0], [v[1], v[2]], 2 * M.VIA_R, True]
        b.vias.append(item)
        b.new_v.append(item)


def close(b, job, max_rips):
    """one connection with its rip cascade, all or nothing"""
    snapst = copy.deepcopy((b.tracks, b.vias, b.rm_t, b.rm_v, b.new_t, b.new_v, b.ripcount))
    queue, rips = [job], 0
    while queue:
        jb = queue.pop(0)
        r = b.route(jb)
        fail = r is None
        if not fail:
            tracks, vias, cost = r
            net = jb["net"]
            if "src" in jb and tracks:           # snap both ends onto what they touch
                t0, t1 = tracks[0], tracks[-1]
                s0 = snap(b, net, t0[1], t0[3][0])
                s1 = snap(b, net, t1[1], t1[3][-1])
                if s0 and s0 != t0[3][0]:
                    t0[3].insert(0, s0)
                if s1 and s1 != t1[3][-1]:
                    t1[3].append(s1)
            ct, cv, segs = b.conflicts(net, tracks, vias)
            hardfor = {v for (a_, v), c in b.ripcount.items() if a_ == net and c >= 2}
            hits = {b.tracks[i][0] for i in ct} | {b.vias[i][0] for i in cv}
            rips += len(ct) + len(cv)
            fail = bool(hits & hardfor) or any(M.locked(n_) for n_ in hits) or rips > max_rips
        if fail:
            b.tracks, b.vias, b.rm_t, b.rm_v, b.new_t, b.new_v, b.ripcount = snapst
            b.new_t = [t for t in b.tracks if any(t is q or t == q for q in b.new_t)]
            b.new_v = [v for v in b.vias if any(v is q or v == q for q in b.new_v)]
            return False, rips
        new = []
        vobj = [b.vias[i] for i in cv]
        tobj = [b.tracks[i] for i in ct]
        for v in vobj:
            if v in b.vias:
                new += b.rip_via(b.vias.index(v))
        for t in tobj:
            if t in b.tracks:
                new += b.cut_track(b.tracks.index(t), segs, vias)
        for v_ in hits:
            b.ripcount[(net, v_)] = b.ripcount.get((net, v_), 0) + 1
        lay(b, net, tracks, vias)
        queue = new + queue
    return True, rips


def main():
    d = json.load(open(sys.argv[1]))
    b = M.Board(d)
    pat = re.compile(sys.argv[3]) if len(sys.argv) > 3 else None
    max_rips = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    pads = {}
    for ref, num, n, p, w, h, layr in b.pads:
        pads.setdefault(n, []).append(p)
    nets = [n for n in pads if len(pads[n]) >= 2 and not SKIP.match(n) and (pat is None or pat.search(n))]
    span = lambda n: max(p[0] for p in pads[n]) - min(p[0] for p in pads[n]) + max(p[1] for p in pads[n]) - min(p[1] for p in pads[n])
    nets.sort(key=span)
    if os.environ.get("MAZE_MAXSPAN"): nets = [n for n in nets if span(n) <= float(os.environ["MAZE_MAXSPAN"])]
    prio = json.load(open(os.environ["MAZE_PRIO"])) if os.environ.get("MAZE_PRIO") else []
    nets = [n for n in prio if n in nets] + [n for n in nets if n not in prio]
    left, t00 = [], time.time()
    for n in nets:
        w = WIDTH.get(n, 0.15)
        t0 = time.time()
        nconn = fails = rr = 0
        stuck = set()
        while True:
            comps = components(b, n)
            if len(comps) <= 1:
                break
            comps.sort(key=lambda ms: sum(int(m.sum()) for m in ms))
            okc = False
            key = lambda ms: next((k, int(np.argmax(ms[k]))) for k in range(len(M.LAYERS)) if ms[k].any())
            cand = [c for c in comps[:-1] if key(c) not in stuck] or []
            for src in cand[:int(os.environ.get("MAZE_TRY", "3"))]:   # try from the smallest pieces
                dst = [np.zeros_like(src[0]) for _ in range(len(M.LAYERS))]
                for c in comps:
                    if c is not src:
                        for k in range(len(M.LAYERS)):
                            dst[k] |= c[k]
                okc, r_ = close(b, {"net": n, "src": src, "dst": dst, "w": w}, max_rips)
                if okc:
                    rr += r_
                    break
                stuck.add(key(src))
            if not okc:
                if cand:
                    continue
                fails = len(comps) - 1
                break
            nconn += 1
        if fails:
            left.append(n)
        print("  %-14s span %5.1f  %d laid%s%s  %.0f s" % (n, span(n), nconn, (", %d rip(s)" % rr) if rr else "",
                                                        ("  LEFT OPEN x%d" % fails) if fails else "", time.time() - t0), flush=True)
    out = {"tracks": [[t[0], t[1], t[4], [t[2], t[3]]] for t in b.new_t],
           "vias": [[v[0], v[1][0], v[1][1]] for v in b.new_v],
           "remove_tracks": [[t[0], t[1], t[2], t[3]] for t in b.rm_t],
           "remove_vias": [[v[0], v[1]] for v in b.rm_v], "left": left}
    json.dump(out, open(sys.argv[2], "w"))
    print("%d net(s), %d left open: %s  (%.0f s)" % (len(nets), len(left), " ".join(left), time.time() - t00))


if __name__ == "__main__":
    main()
