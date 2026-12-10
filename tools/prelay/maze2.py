"""maze2.py <cu.json> <jobs.json> <out.json> [max_rips]: close connections on a kept board with rip-up.

jobs: [{"net": N, "a": [x, y, layer], "b": [x, y, layer] | "plane", "w": 0.15}]
Foreign PADS and LOCKED nets' copper are hard; other nets' tracks and vias may be crossed at a
price: what the new copper then conflicts with is taken up chain by chain (junction to junction)
and its ends queued as new jobs. out: {"tracks", "vias", "remove_tracks", "remove_vias", "left"}."""
import heapq, json, math, re, sys
import numpy as np
from scipy.ndimage import distance_transform_edt as edt

P = 0.05
import os as _os
HX, HY = float(_os.environ.get("MAZE_HX", 10.705)), float(_os.environ.get("MAZE_HY", 56.75))
NX, NY = int(round(2 * HX / P)) + 1, int(round(2 * HY / P)) + 1
LAYERS = ["F.Cu", "In2.Cu", "In3.Cu", "B.Cu"]
import os
if os.environ.get("MAZE_LAYERS"):
    LAYERS = os.environ["MAZE_LAYERS"].split(",")
CS = float(os.environ.get('MAZE_CS', '0.165'))            # clearance + raster slack
CLR = 0.127
VIA_R = float(os.environ.get("MAZE_VIA", "0.6")) / 2
VIA_COST = 30.0
PEN, PEN_M, PEN_V = 40.0, 80.0, 400.0
MARG = 0.8
EDGE = float(os.environ.get("MAZE_EDGE", "0.305"))
PLANE = {"GND", "+3V3A"}
LOCK = set(os.environ.get("MAZE_LOCK", "V_LED,LED_ROW,+5V,+5V_A").split(","))
LOCK_PREFIX = ("LED_A", "LED_K", "GHOST_") + tuple(x for x in os.environ.get("MAZE_LOCK_PREFIX", "").split(",") if x)
# MAZE_XBIAS="x0:c:regex": a net matching regex pays c more a step where x < x0 (long buses go to the +X strip)
# MAZE_KEEP="0.6": nets matching MAZE_KEEP_RX keep that far from the copper of nets matching MAZE_KEEP_NODE
KEEP = float(os.environ.get("MAZE_KEEP", "0") or 0)
KEEP_RX = re.compile(os.environ.get("MAZE_KEEP_RX", r"^(V_LED$|LED_ROW$|LED_[KA]\d+$|LED_GATE$|SAI_|I2C|ADC_S(CL|DA))"))
KEEP_NODE = re.compile(os.environ.get("MAZE_KEEP_NODE", r"^TIA_IN"))
# MAZE_FACE="In2.Cu:In3.Cu:c": the facing signal pair; see route()
FACE = os.environ["MAZE_FACE"].split(":") if os.environ.get("MAZE_FACE") else None
FACE_NOISY = re.compile(os.environ.get("MAZE_FACE_NOISY", r"^(SAI_|LED_ROW|LED_[KA]\d|LED_GATE|I2C|ADC_S(CL|DA)|OPT_EMIT)"))
FACE_QUIET = re.compile(os.environ.get("MAZE_FACE_QUIET", r"^(TIA_IN|TIA_OUT|ADC\d+_IN|MID|DRAIN_G|LED_ADJ|LED_DAC)"))
XBIAS = os.environ.get("MAZE_XBIAS", "").split(":", 2) if os.environ.get("MAZE_XBIAS") else None
# MAZE_DIR="In2.Cu:y:2.0,In3.Cu:x:2.0": a layer's preferred direction; a step across it costs that much more
# (trunks along the board on one layer, taps across them on the other, so neither walls the other in)
DIRS = {a.split(":")[0]: (a.split(":")[1], float(a.split(":")[2])) for a in os.environ.get("MAZE_DIR", "").split(",") if a}
# MAZE_YBAND="x0:x1:c": a step along Y inside x0..x1 costs c more, on every layer (keeps trunks out of a column
# of pin-escape vias: copper may cross the band, not run along it)
YBAND = [float(v) for v in os.environ["MAZE_YBAND"].split(":")] if os.environ.get("MAZE_YBAND") else None
# MAZE_VPOR="d:c": a new via closer than d (centre to centre) to any other net's via costs c more -- keeps a
# via field porous (0.45 vias need 0.86 between centres for a track to pass on an inner layer)
VPOR = [float(v) for v in os.environ["MAZE_VPOR"].split(":")] if os.environ.get("MAZE_VPOR") else None
# MAZE_XMIN="In4.Cu:x0[:y1[:x2]]": on that layer a track may run only where x >= x0 (or y <= y1 and x >= x2): the layer is a
# PLANE everywhere else (six-layer board: the +3V3A plane's layer carries bus lanes in the +X strip, where no
# part draws from the plane). Vias pass the plane part freely; they are checked against the lanes as usual.
XMIN = {a.split(":")[0]: [float(v) for v in a.split(":")[1:]] for a in os.environ.get("MAZE_XMIN", "").split(",") if a}
# MAZE_NETLAYERS="regex=F.Cu|In4.Cu|B.Cu;regex2=...": nets matching run only on the layers named (the static
# enables keep to the plane layer's strip and the faces; everyone else keeps off that strip)
NETLAYERS = [(re.compile(a.split("=")[0]), a.split("=")[1].split("|")) for a in os.environ.get("MAZE_NETLAYERS", "").split(";") if a]
HOLD = bool(os.environ.get("MAZE_HOLD"))   # copper that was on the board at load is hard: only this run's own copper is ripped


def locked(n):
    # (LED_ADJ, the emitter regulator's set point, is an ordinary signal: only the numbered anode / cathode lines lock)
    return n in LOCK or (n.startswith(LOCK_PREFIX) and n != "LED_ADJ")


def ij(x, y):
    return int(round((x + HX) / P)), int(round((y + HY) / P))


def xy(i, j):
    return round(i * P - HX, 4), round(j * P - HY, 4)


def rect(m, x, y, w, h):
    i0, j0 = int(math.ceil((x - w / 2 + HX) / P - 1e-6)), int(math.ceil((y - h / 2 + HY) / P - 1e-6))
    i1, j1 = int(math.floor((x + w / 2 + HX) / P + 1e-6)), int(math.floor((y + h / 2 + HY) / P + 1e-6))
    m[max(j0, 0):max(j1 + 1, 0), max(i0, 0):max(i1 + 1, 0)] = True


def capsule(m, a, b, w):
    r = w / 2
    x0, x1 = min(a[0], b[0]) - r, max(a[0], b[0]) + r
    y0, y1 = min(a[1], b[1]) - r, max(a[1], b[1]) + r
    i0, j0 = max(int((x0 + HX) / P) - 1, 0), max(int((y0 + HY) / P) - 1, 0)
    i1, j1 = min(int((x1 + HX) / P) + 2, NX), min(int((y1 + HY) / P) + 2, NY)
    if i1 <= i0 or j1 <= j0:
        return
    X = (np.arange(i0, i1) * P - HX)[None, :]
    Y = (np.arange(j0, j1) * P - HY)[:, None]
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy
    t = np.clip(((X - a[0]) * dx + (Y - a[1]) * dy) / L2, 0, 1) if L2 > 0 else 0 * (X + Y)
    d2 = (X - a[0] - t * dx) ** 2 + (Y - a[1] - t * dy) ** 2
    m[j0:j1, i0:i1] |= d2 <= r * r + 1e-9


def pt_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2)) if L2 > 0 else 0.0
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def _ccw(a, b, c):
    return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])


def seg_seg(a, b, c, d):
    if (_ccw(a, b, c) * _ccw(a, b, d) < 0) and (_ccw(c, d, a) * _ccw(c, d, b) < 0):
        return 0.0
    return min(pt_seg(a, c, d), pt_seg(b, c, d), pt_seg(c, a, b), pt_seg(d, a, b))


class Board:
    def __init__(self, d):
        self.pads = d["pads"]
        self.tracks = [t + [False] if len(t) == 5 else t for t in d["tracks"]]   # [net, layer, a, e, w, maze]
        self.vias = [v + [False] if len(v) == 3 else v for v in d["vias"]]        # [net, p, w, maze]
        self.rm_t, self.rm_v, self.new_t, self.new_v = [], [], [], []
        self.ripcount = {}

    def masks(self, net):
        hardfor = {v for (a, v), c in self.ripcount.items() if a == net and c >= 2}
        locked = lambda n: n in hardfor or globals()["locked"](n)
        H = [np.zeros((NY, NX), bool) for _ in LAYERS]
        S = [np.zeros((NY, NX), bool) for _ in LAYERS]
        M = [np.zeros((NY, NX), bool) for _ in LAYERS]
        O = [np.zeros((NY, NX), bool) for _ in LAYERS]
        OP = np.zeros((NY, NX), bool)
        OV = np.zeros((NY, NX), bool)
        for ref, num, n, p, w, h, lay in self.pads:
            for k, L in enumerate(LAYERS):
                if lay == "*" or lay == L:
                    rect((O if n == net else H)[k], p[0], p[1], w, h)
            if n == net and lay != "*":
                rect(OP, p[0], p[1], w, h)
        for n, lay, a, e, w, mz in self.tracks:
            if lay in LAYERS:
                k = LAYERS.index(lay)
                capsule(O[k] if n == net else H[k] if (locked(n) or (HOLD and not mz)) else M[k] if mz else S[k], a, e, w)
        for n, p, w, mz in self.vias:
            for k in range(len(LAYERS)):
                capsule(O[k] if n == net else H[k] if (locked(n) or (HOLD and not mz)) else M[k] if mz else S[k], p, p, w)
            if n == net:
                i, j = ij(*p)
                OV[j, i] = True
        return H, S, M, O, OP, OV

    def route(self, job):
        net, w = job["net"], job.get("w", 0.15)
        H, S, M, O, OP, OV = self.masks(net)
        big = lambda m: edt(~m) * P if m.any() else np.full((NY, NX), 99.0)
        dH, dS, dM = [big(m) for m in H], [big(m) for m in S], [big(m) for m in M]
        e = int(round((EDGE + w / 2) / P))
        inner = np.zeros((NY, NX), bool)
        inner[e:NY - e, e:NX - e] = True
        tt = w / 2 + CS
        ok = [((dH[k] >= tt) | (O[k] & (dH[k] >= w / 2 + 0.13))) & inner for k in range(len(LAYERS))]
        for k, L_ in enumerate(LAYERS):
            if L_ in XMIN:
                reg = np.broadcast_to(((np.arange(NX) * P - HX) >= XMIN[L_][0])[None, :], (NY, NX)).copy()
                if len(XMIN[L_]) > 1:                     # an end zone: y <= y1 (and x >= x2 when given)
                    ez = np.broadcast_to(((np.arange(NY) * P - HY) <= XMIN[L_][1])[:, None], (NY, NX)).copy()
                    if len(XMIN[L_]) > 2:
                        ez &= ((np.arange(NX) * P - HX) >= XMIN[L_][2])[None, :]
                    reg |= ez
                ok[k] &= reg | O[k]
        if KEEP and KEEP_RX.search(net):
            # the board's coupling rule (QUALITY["coupling"]): none of this net's track within KEEP mm of a summing
            # node's copper on the same layer -- its tracks, its lands, and its vias on every layer
            grow = 2 * (KEEP + w / 2 + P)
            for k, L_ in enumerate(LAYERS):
                m = np.zeros((NY, NX), bool)
                for t in self.tracks:
                    if t is not None and t[1] == L_ and KEEP_NODE.search(t[0]):
                        capsule(m, t[2], t[3], t[4] + grow)
                for v in self.vias:
                    if v is not None and KEEP_NODE.search(v[0]):
                        capsule(m, v[1], v[1], v[2] + grow)
                for ref, num, n_, pp, pw, ph, lay in self.pads:
                    if n_ and KEEP_NODE.search(n_) and lay in (L_, "*"):
                        rect(m, pp[0], pp[1], pw + grow, ph + grow)
                ok[k] &= ~m | O[k]
        for rx, lays in NETLAYERS:
            if rx.search(net):
                for k, L_ in enumerate(LAYERS):
                    if L_ not in lays:
                        ok[k] &= O[k]
                break
        pen = [np.where(dS[k] < tt, PEN, 0.0) + np.where(dM[k] < tt, PEN_M, 0.0) for k in range(len(LAYERS))]
        if FACE and (FACE_QUIET.search(net) or FACE_NOISY.search(net)):
            # the two signal layers face each other 0.11 mm apart: a quiet net pays for every step it lies over
            # or under a noisy one there (and a noisy one under a quiet one); crossing square stays cheap
            other = FACE_NOISY if FACE_QUIET.search(net) else FACE_QUIET
            for ka, kb in ((FACE[0], FACE[1]), (FACE[1], FACE[0])):
                if ka in LAYERS and kb in LAYERS:
                    m = np.zeros((NY, NX), bool)
                    for t in self.tracks:
                        if t is not None and t[1] == kb and t[0] != net and other.search(t[0]):
                            capsule(m, t[2], t[3], t[4] + w + 0.4)
                    pen[LAYERS.index(ka)] = pen[LAYERS.index(ka)] + np.where(m, float(FACE[2]), 0.0)
        if XBIAS and re.search(XBIAS[2], net):
            xb = np.where((np.arange(NX) * P - HX) < float(XBIAS[0]), float(XBIAS[1]), 0.0)[None, :]
            pen = [pk + xb for pk in pen]
        for k in range(len(LAYERS)):
            pen[k][O[k]] = 0.0
        ev = int(round((EDGE + VIA_R) / P))
        viaok = np.zeros((NY, NX), bool)
        viaok[ev:NY - ev, ev:NX - ev] = True
        vpen = np.zeros((NY, NX), np.float32)
        tv = VIA_R + CS
        for k in range(len(LAYERS)):
            viaok &= dH[k] >= tv
            vpen += np.where(dS[k] < tv, PEN_V, 0.0) + np.where(dM[k] < tv, 3 * PEN_V, 0.0)
        if VPOR:
            av = np.zeros((NY, NX), bool)
            for n_, p_, w_, mz_ in self.vias:
                if n_ != net:
                    i_, j_ = ij(*p_)
                    if 0 <= j_ < NY and 0 <= i_ < NX:
                        av[j_, i_] = True
            if av.any():
                vpen += np.where(edt(~av) * P < VPOR[0], VPOR[1], 0.0).astype(np.float32)
        if job.get("b") == "plane":          # a plane via may not land on other nets' laid copper (any layer): it cannot rip
            for k in range(len(LAYERS)):
                viaok &= (dS[k] >= tv) & (dM[k] >= tv)
        if OP.any():
            viaok &= edt(~OP) * P >= 0.26
        if OV.any():
            viaok &= edt(~OV) * P >= 0.85
        viaok |= OV
        vpen[OV] = 0.0
        g = np.full((len(LAYERS), NY, NX), np.inf, np.float32)
        par = {}
        S2 = math.sqrt(2)
        multi = "src" in job
        plane = (not multi) and job["b"] == "plane"
        srcset = set()
        if multi:
            src, dst = job["src"], job["dst"]
            anyd = np.logical_or.reduce(dst)
            hd = edt(~anyd)
            h = lambda j, i: float(hd[j, i])
            hp = []
            for k in range(len(LAYERS)):
                ok[k] |= dst[k]
                js, is_ = np.nonzero(src[k])
                g[k][src[k]] = 0
                for j_, i_ in zip(js.tolist(), is_.tolist()):
                    hp.append((h(j_, i_), k, j_, i_))
                    srcset.add((k, j_, i_))
            heapq.heapify(hp)
            la = aj = ai = lb = bj = bi = -1
        else:
            ai, aj = ij(*job["a"][:2])
            la = LAYERS.index(job["a"][2])
            if not plane:
                bi, bj = ij(*job["b"][:2])
                lb = LAYERS.index(job["b"][2])
                ok[lb][bj, bi] = True
            ok[la][aj, ai] = True
            g[la, aj, ai] = 0
            hp = [(0.0, la, aj, ai)]
            srcset.add((la, aj, ai))
            if plane:
                h = lambda j, i: 0.0
            else:
                def h(j, i):
                    dx, dy = abs(i - bi), abs(j - bj)
                    return max(dx, dy) + (S2 - 1) * min(dx, dy)
        MOV = [(0, 1, 1.0), (0, -1, 1.0), (1, 0, 1.0), (-1, 0, 1.0), (1, 1, S2), (1, -1, S2), (-1, 1, S2), (-1, -1, S2)]
        end = None
        nexp = 0
        while hp:
            f, k, j, i = heapq.heappop(hp)
            gc = float(g[k, j, i])
            if f > gc + h(j, i) + 1e-3:
                continue
            if multi:
                if dst[k][j, i]:
                    end = (k, j, i)
                    break
            elif plane:
                if viaok[j, i] and (k, j, i) != (la, aj, ai) or OV[j, i]:
                    end = (k, j, i)
                    break
            elif (k, j, i) == (lb, bj, bi):
                end = (k, j, i)
                break
            nexp += 1
            if nexp > 12000000:
                break
            okk, pk = ok[k], pen[k]; NJ, NI = okk.shape
            dax, dpen = DIRS.get(LAYERS[k], ("", 0.0))
            for dj, di, c in MOV:
                j2, i2 = j + dj, i + di
                if 0 <= j2 < NJ and 0 <= i2 < NI and okk[j2, i2]:
                    if (dax == "y" and di) or (dax == "x" and dj):
                        c = c + dpen
                    if YBAND and dj and YBAND[0] <= i2 * P - HX <= YBAND[1]:
                        c = c + YBAND[2]
                    c2 = gc + c + pk[j2, i2]
                    if c2 < g[k, j2, i2]:
                        g[k, j2, i2] = c2
                        par[(k, j2, i2)] = (k, j, i)
                        heapq.heappush(hp, (c2 + h(j2, i2), k, j2, i2))
            if viaok[j, i] and not plane:
                vc = 0.0 if OV[j, i] else VIA_COST + float(vpen[j, i])
                for k2 in range(len(LAYERS)):
                    if k2 != k and ok[k2][j, i] and gc + vc < g[k2, j, i]:
                        g[k2, j, i] = gc + vc
                        par[(k2, j, i)] = (k, j, i)
                        heapq.heappush(hp, (gc + vc + h(j, i), k2, j, i))
        if end is None:
            return None
        path = [end]
        while path[-1] not in srcset:
            path.append(par[path[-1]])
        path.reverse()
        tracks, vias = [], []

        def flush(run):
            if len(run) < 2:
                return
            out = [run[0]]
            for q, nx_ in zip(run[1:], run[2:] + [None]):
                if nx_ is None or (q[1] - out[-1][1]) * (nx_[2] - q[2]) != (q[2] - out[-1][2]) * (nx_[1] - q[1]) \
                        or (np.sign(q[1] - out[-1][1]), np.sign(q[2] - out[-1][2])) != (np.sign(nx_[1] - q[1]), np.sign(nx_[2] - q[2])):
                    out.append(q)
            tracks.append([net, LAYERS[run[0][0]], w, [list(xy(q[2], q[1])) for q in out]])
        run = [path[0]]
        for q in path[1:]:
            if q[0] != run[-1][0]:
                flush(run)
                if not OV[q[1], q[2]]:
                    vias.append([net] + list(xy(q[2], q[1])))
                run = [q]
            else:
                run.append(q)
        flush(run)
        if plane and not OV[end[1], end[2]]:
            vias.append([net] + list(xy(end[2], end[1])))
        return tracks, vias, float(g[end])

    # ── the net's copper as a graph ─────────────────────────────────────────────────────────
    def terminal(self, net, lay, p, skip):
        """is point p on layer lay a place a chain of `net` must stop?"""
        n = 0
        for idx, t in enumerate(self.tracks):
            if t[0] != net or t[1] != lay or idx in skip:
                continue
            da, de = math.hypot(t[2][0] - p[0], t[2][1] - p[1]), math.hypot(t[3][0] - p[0], t[3][1] - p[1])
            if da < 0.011 or de < 0.011:
                n += 1
            elif pt_seg(p, t[2], t[3]) < 0.011:
                return True, None                      # a T on another segment's middle
        if n != 1:
            return True, None
        for v in self.vias:
            if v[0] == net and math.hypot(v[1][0] - p[0], v[1][1] - p[1]) < 0.06:
                return True, None
        for ref, num, nn, pp, w, h, pl in self.pads:
            if nn == net and (pl == "*" or pl == lay) and abs(pp[0] - p[0]) <= w / 2 + 0.01 and abs(pp[1] - p[1]) <= h / 2 + 0.01:
                return True, None
        for idx, t in enumerate(self.tracks):
            if t[0] == net and t[1] == lay and idx not in skip:
                if math.hypot(t[2][0] - p[0], t[2][1] - p[1]) < 0.011:
                    return False, (idx, t[3])
                if math.hypot(t[3][0] - p[0], t[3][1] - p[1]) < 0.011:
                    return False, (idx, t[2])
        return True, None

    def walk(self, net, lay, idx, frm):
        """from segment idx, leaving through the end that is not `frm`: chain indices and far point"""
        chain = {idx}
        t = self.tracks[idx]
        p = t[3] if math.hypot(t[2][0] - frm[0], t[2][1] - frm[1]) < 0.011 else t[2]
        while True:
            stop, nxt = self.terminal(net, lay, p, chain)
            if stop:
                return chain, p
            chain.add(nxt[0])
            p = nxt[1]

    def at_own_via(self, net, p):
        return any(v[0] == net and math.hypot(v[1][0] - p[0], v[1][1] - p[1]) < 0.06 for v in self.vias)

    def rip_track(self, idx):
        t = self.tracks[idx]
        net, lay = t[0], t[1]
        c1, p1 = self.walk(net, lay, idx, t[2])
        c2, p2 = self.walk(net, lay, idx, t[3])
        chain = c1 | c2
        w = max(self.tracks[i][4] for i in chain)
        self.take(chain, [])
        if net in PLANE:
            return [{"net": net, "a": [p[0], p[1], lay], "b": "plane", "w": w} for p in (p1, p2)
                    if not self.at_own_via(net, p)]
        return [{"net": net, "a": [p2[0], p2[1], lay], "b": [p1[0], p1[1], lay], "w": w}]

    def cut_track(self, idx, segs, vias):
        """take out only the stretch of track idx that the new copper (segs: (layer, a, b, w), vias)
        is too near, plus MARG either side; the two cut ends become one job"""
        net, lay, a, e, w, mz = self.tracks[idx]
        L = math.hypot(e[0] - a[0], e[1] - a[1])
        if L < 1e-6:
            return self.rip_track(idx)
        n = max(int(L / 0.05), 1)
        bad = []
        for q in range(n + 1):
            t = q / n
            p = (a[0] + t * (e[0] - a[0]), a[1] + t * (e[1] - a[1]))
            if any(Ls == lay and pt_seg(p, c, d_) < w / 2 + w2 / 2 + CLR + 0.02 for Ls, c, d_, w2 in segs) or                     any(math.hypot(p[0] - x, p[1] - y) < w / 2 + VIA_R + CLR + 0.02 for vn, x, y in vias):
                bad.append(t)
        if not bad:
            bad = [0.0, 1.0]
        t0, t1 = max(min(bad) - MARG / L, 0.0), min(max(bad) + MARG / L, 1.0)
        if t0 * L < 0.3:
            t0 = 0.0
        if (1 - t1) * L < 0.3:
            t1 = 1.0
        if t0 == 0.0 and t1 == 1.0 and L > 2 * MARG:
            pass
        pa = [round(a[0] + t0 * (e[0] - a[0]), 3), round(a[1] + t0 * (e[1] - a[1]), 3)]
        pe = [round(a[0] + t1 * (e[0] - a[0]), 3), round(a[1] + t1 * (e[1] - a[1]), 3)]
        self.take({idx}, [])
        for s_, f_ in ((a, pa), (pe, e)):
            if math.hypot(s_[0] - f_[0], s_[1] - f_[1]) > 1e-3:
                item = [net, lay, list(s_), list(f_), w, mz]
                self.tracks.append(item)
                self.new_t.append(item)
        return [{"net": net, "a": [pa[0], pa[1], lay], "b": [pe[0], pe[1], lay], "w": w}]

    def rip_via(self, vi):
        v = self.vias[vi]
        net, p = v[0], v[1]
        ends, chain, w = [], set(), 0.15
        for idx, t in enumerate(self.tracks):
            if t[0] != net or idx in chain:
                continue
            for a, far in ((t[2], t[3]), (t[3], t[2])):
                if math.hypot(a[0] - p[0], a[1] - p[1]) < 0.06:
                    c, q = self.walk(net, t[1], idx, a)
                    chain |= c
                    ends.append([q[0], q[1], t[1]])
                    w = max(w, max(self.tracks[i][4] for i in c))
                    break
        for ref, num, nn, pp, pw, ph, pl in self.pads:      # a pad the via stood in
            if nn == net and pl != "*" and abs(pp[0] - p[0]) <= pw / 2 and abs(pp[1] - p[1]) <= ph / 2:
                ends.append([p[0], p[1], pl])
        self.take(chain, [vi])
        if net in PLANE:
            return [{"net": net, "a": e_, "b": "plane", "w": w} for e_ in ends if not self.at_own_via(net, e_)]
        return [{"net": net, "a": a_, "b": b_, "w": w} for a_, b_ in zip(ends, ends[1:])]

    def take(self, tidx, vidx):
        for i in sorted(tidx, reverse=True):
            t = self.tracks.pop(i)
            if t in self.new_t:
                self.new_t.remove(t)
            else:
                self.rm_t.append(t)
        for i in sorted(vidx, reverse=True):
            v = self.vias.pop(i)
            if v in self.new_v:
                self.new_v.remove(v)
            else:
                self.rm_v.append(v)

    def conflicts(self, net, tracks, vias):
        """indices of foreign tracks / vias the new copper is too near"""
        ct, cv = set(), set()
        segs = [(t[1], a, b, t[2]) for t in tracks for a, b in zip(t[3], t[3][1:])]
        for idx, (n, lay, a, e, w, mz) in enumerate(self.tracks):
            if n == net:
                continue
            for L, c, d_, w2 in segs:
                if L == lay and seg_seg(a, e, c, d_) < w / 2 + w2 / 2 + CLR - 1e-4:
                    ct.add(idx)
                    break
            else:
                for vn, x, y in vias:
                    if pt_seg((x, y), a, e) < w / 2 + VIA_R + CLR - 1e-4:
                        ct.add(idx)
                        break
        for idx, (n, p, w, mz) in enumerate(self.vias):
            if n == net:
                continue
            if any(pt_seg(p, c, d_) < w / 2 + w2 / 2 + CLR - 1e-4 for L, c, d_, w2 in segs) or \
                    any(math.hypot(p[0] - x, p[1] - y) < w / 2 + VIA_R + CLR - 1e-4 for vn, x, y in vias):
                cv.add(idx)
        return ct, cv, segs


def main():
    d = json.load(open(sys.argv[1]))
    jobs = json.load(open(sys.argv[2]))
    max_rips = int(sys.argv[4]) if len(sys.argv) > 4 else 40
    b = Board(d)
    if len(sys.argv) > 5:                      # hand edits first: same format as the output
        pre = json.load(open(sys.argv[5]))
        near = lambda p, q: abs(p[0] - q[0]) < 0.002 and abs(p[1] - q[1]) < 0.002
        for nn, L, a_, e_ in pre.get("remove_tracks", []):
            hit = [i for i, t in enumerate(b.tracks) if t[0] == nn and t[1] == L and near(t[2], a_) and near(t[3], e_)]
            assert len(hit) == 1, (nn, L, a_, e_, hit)
            b.take(set(hit), [])
        for nn, p_ in pre.get("remove_vias", []):
            hit = [i for i, v in enumerate(b.vias) if v[0] == nn and near(v[1], p_)]
            assert len(hit) == 1, (nn, p_, hit)
            b.take([], hit)
        for nn, L, w_, pts in pre.get("tracks", []):
            for a_, e_ in zip(pts, pts[1:]):
                item = [nn, L, a_, e_, w_, False]
                b.tracks.append(item); b.new_t.append(item)
        for nn, x_, y_ in pre.get("vias", []):
            item = [nn, [x_, y_], 2 * VIA_R, False]
            b.vias.append(item); b.new_v.append(item)
    import copy
    left, done, total = [], 0, 0
    for top in jobs:
        snap = copy.deepcopy((b.tracks, b.vias, b.rm_t, b.rm_v, b.new_t, b.new_v, b.ripcount))
        queue, rips, fail, log = [top], 0, None, []
        while queue and fail is None:
            job = queue.pop(0)
            tag = "%s %s -> %s" % (job["net"], [round(v, 2) if isinstance(v, float) else v for v in job["a"]], job["b"])
            r = b.route(job)
            if r is None:
                fail = "NO PATH " + tag
                break
            tracks, vias, cost = r
            ct, cv, segs = b.conflicts(job["net"], tracks, vias)
            hardfor = {v for (a_, v), c in b.ripcount.items() if a_ == job["net"] and c >= 2}
            hits = {b.tracks[i][0] for i in ct} | {b.vias[i][0] for i in cv}
            if hits & hardfor or any(locked(n_) for n_ in hits):
                fail = "PINCH (%s) %s" % (", ".join(sorted(hits)), tag)
                break
            rips += len(ct) + len(cv)
            if rips > max_rips:
                fail = "RIP BUDGET at " + tag
                break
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
                b.ripcount[(job["net"], v_)] = b.ripcount.get((job["net"], v_), 0) + 1
            for t in tracks:
                for a, e in zip(t[3], t[3][1:]):
                    item = [t[0], t[1], a, e, t[2], True]
                    b.tracks.append(item)
                    b.new_t.append(item)
            for v in vias:
                item = [v[0], [v[1], v[2]], 2 * VIA_R, True]
                b.vias.append(item)
                b.new_v.append(item)
            ln = sum(math.hypot(a[0] - e[0], a[1] - e[1]) for t in tracks for a, e in zip(t[3], t[3][1:]))
            log.append("    %s: %.1f mm, %d via(s)%s" % (tag, ln, len(vias), (", ripped " + ", ".join(sorted(hits))) if hits else ""))
            queue = new + queue
        ttag = "%s %s -> %s" % (top["net"], top["a"], top["b"])
        if fail:
            b.tracks, b.vias, b.rm_t, b.rm_v, b.new_t, b.new_v, b.ripcount = snap
            # identity: new_t items must be the same objects as in tracks after a restore
            b.new_t = [t for t in b.tracks if any(t is q or t == q for q in b.new_t)]
            b.new_v = [v for v in b.vias if any(v is q or v == q for q in b.new_v)]
            left.append(top)
            print("  FAILED %s  [%s] after %d step(s)" % (ttag, fail, len(log)), flush=True)
        else:
            done += 1
            total += rips
            print("  CLOSED %s  (%d rip(s))" % (ttag, rips), flush=True)
            for l_ in log:
                print(l_, flush=True)
    rips = total
    out = {"tracks": [[t[0], t[1], t[4], [t[2], t[3]]] for t in b.new_t],
           "vias": [[v[0], v[1][0], v[1][1]] for v in b.new_v],
           "remove_tracks": [[t[0], t[1], t[2], t[3]] for t in b.rm_t],
           "remove_vias": [[v[0], v[1]] for v in b.rm_v], "left": left}
    json.dump(out, open(sys.argv[3], "w"))
    print("%d closed, %d left, %d rip(s); +%d seg +%d via, -%d seg -%d via"
          % (done, len(left), rips, len(b.new_t), len(b.new_v), len(b.rm_t), len(b.rm_v)))


if __name__ == "__main__":
    main()
