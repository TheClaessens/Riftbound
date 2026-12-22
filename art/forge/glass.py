"""Leaded-glass kit: bevelled panes laid out on a parametric surface, joined by real lead cames.

A vessel is a map S(u, v) -> xyz plus a brick pattern of pointed cells. Every pane carries
_GLASS = (heat, edge, random, kind): kind 1 = glass, 0 = metal. The runtime shader lights panes
from the fire inside the figure.
"""
import os
import numpy as np
from sdf import F, frame, rotmat, fbm, arr
from forge import write_glb, embree, occlusion, vnormals

PI = np.pi
LOD = bool(os.environ.get('GLASS_LOD'))     # game-distance variant: three-sided cames, flat-topped panes
V3 = lambda *a: np.array(a, float)
hx = lambda h: np.array([(h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255])
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)

LEAD, IRON, GILT, GILT_LO, BRASS = hx(0x2a2830), hx(0x3a3442), hx(0xf0b84a), hx(0xa8691c), hx(0xc98a34)


class Vitrail:
    def __init__(self, bones, seed=3):
        self.bones, self.B = bones, {b['name']: i for i, b in enumerate(bones)}
        self.V, self.N, self.C, self.G, self.J, self.W, self.n = [], [], [], [], [], [], 0
        self.rng = np.random.default_rng(seed)

    # ---- raw triangles (already split per corner)
    def tris(self, T, col, glass, w, nrm=None):
        T = np.asarray(T, float).reshape(-1, 3, 3)
        fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(fn, axis=1); ok = L > 1e-10; T, fn = T[ok], fn[ok] / L[ok][:, None]
        v = T.reshape(-1, 3); k = len(v)
        n = np.repeat(fn, 3, 0) if nrm is None else np.asarray(nrm).reshape(-1, 3, 3)[ok].reshape(-1, 3)
        exp = lambda a, d: np.broadcast_to(np.asarray(a, float), (len(ok) * 3, d)).reshape(-1, 3, d)[ok].reshape(-1, d)
        self.V.append(v); self.N.append(n); self.C.append(exp(col, 3)); self.G.append(exp(glass, 4))
        ww = {w: np.ones(k)} if isinstance(w, str) else w(v)
        M = np.zeros((k, len(self.bones)))
        for b, x in ww.items(): M[:, self.B[b]] += x
        o = np.argsort(-M, 1)[:, :4]; q = np.take_along_axis(M, o, 1); self.J.append(o); self.W.append(q / q.sum(1)[:, None]); self.n += k // 3

    def smooth(self, v, f, col, w, glass=(0, 0, 0, 0)):
        n = vnormals(np.asarray(v, float), f); self.tris(np.asarray(v)[f], col, glass, w, n[f])

    # ---- metalwork
    def tube(self, pts, r, col, w, sides=5, closed=False, caps=True):
        if LOD: sides = min(sides, 3)
        p = np.asarray(pts, float); r = np.broadcast_to(np.asarray(r, float), (len(p),))
        t = np.gradient(p, axis=0) if not closed else np.roll(p, -1, 0) - np.roll(p, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-12
        x = np.cross(t[0], [.3, 1, .2]); x /= np.linalg.norm(x); R = []
        for i in range(len(p)):
            x = x - t[i] * (x @ t[i]); x /= np.linalg.norm(x); y = np.cross(t[i], x)
            a = np.arange(sides) / sides * 2 * PI; R.append(p[i] + r[i] * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y))
        v = np.vstack(R); f = []; m = len(p)
        for i in range(m if closed else m - 1):
            for k in range(sides):
                a, b = i * sides + k, i * sides + (k + 1) % sides; c, d = ((i + 1) % m) * sides + k, ((i + 1) % m) * sides + (k + 1) % sides; f += [[a, b, d], [a, d, c]]
        if caps and not closed: f += [[0, k + 1, k] for k in range(1, sides - 1)] + [[(m - 1) * sides, (m - 1) * sides + k, (m - 1) * sides + k + 1] for k in range(1, sides - 1)]
        self.smooth(v, np.array(f), col, w)

    def ring(self, c, R, r, col, w, axis=(0, 1, 0), n=20, sx=1, sz=1, sides=6):
        M = frame(axis); a = np.arange(n) / n * 2 * PI; self.tube(V3(*c) + np.stack([R * sx * np.sin(a), 0 * a, R * sz * np.cos(a)], 1) @ M.T, r, col, w, sides, closed=True)

    def ball(self, c, r, col, w, n=7, m=5, s=(1, 1, 1), glass=(0, 0, 0, 0)):
        self.lathe([(r * np.sin(a), -r * np.cos(a)) for a in np.linspace(0, PI, m)], c, (0, 1, 0), col, w, n, s, glass)

    def lathe(self, prof, c, axis, col, w, n=8, s=(1, 1, 1), glass=(0, 0, 0, 0), flat=False, a0=0):
        M = frame(axis); p = np.asarray(prof, float); a = np.arange(n) / n * 2 * PI + a0
        v = np.stack([np.outer(p[:, 0], np.sin(a)) * s[0], np.repeat(p[:, 1:2], n, 1) * s[1], np.outer(p[:, 0], np.cos(a)) * s[2]], -1).reshape(-1, 3) @ M.T + V3(*c); f = []
        for i in range(len(p) - 1):
            for k in range(n): A, B = i * n + k, i * n + (k + 1) % n; f += [[A, B, B + n], [A, B + n, A + n]]
        f = np.array(f); self.tris(v[f], col, glass, w) if flat else self.smooth(v, f, col, w, glass)

    def gem(self, a, b, r, col, w, sides=6, waist=.4, heat=.6, s=(1, 1), up=(0, 0, 1), cut=.35, rnd=None):
        """Elongated cut crystal from a to b, widest at `waist`, with chamfered shoulders."""
        a, b = V3(*a), V3(*b); d = b - a; L = np.linalg.norm(d); M = frame(d, up); an = (np.arange(sides) + .5) / sides * 2 * PI
        prof = [(cut * .55, 0), (1, waist * .55), (1, waist), (cut, .90), (0, 1)]; rows = [np.stack([np.sin(an) * k * r * s[0], np.full(sides, y * L), np.cos(an) * k * r * s[1]], 1) @ M.T + a for k, y in prof]
        T = [[rows[0][0], rows[0][(k + 1) % sides], rows[0][k]] for k in range(1, sides - 1)]
        for i in range(len(rows) - 1):
            for k in range(sides): j = (k + 1) % sides; T += [[rows[i][k], rows[i][j], rows[i + 1][j]], [rows[i][k], rows[i + 1][j], rows[i + 1][k]]]
        self.tris(T, col, (heat, .75, self.rng.random() if rnd is None else rnd, 1), w)

    def prism(self, pts2, depth, c, rot, col, w, glass=(0, 0, 0, 0), bevel=.25):
        """Flat ornament from a star-shaped 2D outline, bevelled both sides."""
        R = rot if isinstance(rot, np.ndarray) else rotmat(*rot); p = np.asarray(pts2, float); n = len(p); ce = p.mean(0)
        if np.cross(np.append(p[1] - p[0], 0), np.append(p[2] - p[1], 0))[2] < 0: p = p[::-1]
        o = np.c_[p, np.zeros(n)]; q = ce + (p - ce) * (1 - bevel); up, dn = np.c_[q, np.full(n, depth)], np.c_[q, np.full(n, -depth)]; T = []
        for k in range(n):
            j = (k + 1) % n; T += [[o[k], o[j], up[j]], [o[k], up[j], up[k]], [o[j], o[k], dn[k]], [o[j], dn[k], dn[j]], [up[k], up[j], [*ce, depth]], [dn[j], dn[k], [*ce, -depth]]]
        self.tris(np.asarray(T, float).reshape(-1, 3) @ R.T + V3(*c), col, glass, w)

    # ---- leaded panes
    def panes(self, S, rows, joints, w, color, heat, amp=.5, lead=.009, bevel=.010, periodic=True, K=3, col_lead=LEAD, edge=None, edge_r=None, out=None, solder=True, inset=.80, skip=None, pow_=1.5, off=.004):
        """rows: v breakpoints (R+1). joints: j -> sorted u joints of row j (periodic: in [0, 1)).
        amp: pointedness as a fraction of the row height. S maps (u, v) arrays to (N, 3)."""
        if LOD: K = min(K, 1)
        R = len(rows) - 1; J = [np.asarray(joints(j), float) for j in range(R)]; eps = 1e-6
        def brk(j):                                                # breakpoints of boundary j: (u, -1 valley | +1 peak | 0)
            if j == 0 or j == R: a = J[0 if j == 0 else R - 1]; return [(u, 0.) for u in a]
            d = {}
            for u in J[j - 1]: d[round(float(u), 6)] = -1.
            for u in J[j]: k = round(float(u), 6); d[k] = 0. if k in d else 1.
            return sorted(d.items())
        bk = [brk(j) for j in range(R + 1)]
        def line(j, u0, u1):                                       # boundary j sampled between u0 and u1
            b = bk[j]; ex = [(u + s, a) for s in ((-1, 0, 1) if periodic else (0,)) for u, a in b]; ins = [(u, a) for u, a in ex if u0 - eps <= u <= u1 + eps]; h = min(rows[j] - rows[j - 1] if j else 9, rows[j + 1] - rows[j] if j < R else 9) * amp * .5; P = []
            for (ua, a), (ub, b_) in zip(ins[:-1], ins[1:]):
                t = np.arange(K) / K; s = np.where(b_ >= a, t ** pow_, 1 - (1 - t) ** pow_); P += [(ua + (ub - ua) * x, rows[j] + h * (a + (b_ - a) * y)) for x, y in zip(t, s)]
            P.append((ins[-1][0], rows[j] + h * ins[-1][1])); return np.array(P)
        def smap(P): P = np.atleast_2d(P); return S(P[:, 0], P[:, 1])
        nodes = []
        for j in range(R):
            Jn = np.append(J[j], J[j][0] + 1) if periodic else J[j]
            for u0, u1 in zip(Jn[:-1], Jn[1:]):
                bot, top = line(j, u0, u1), line(j + 1, u0, u1); KV = 2
                side = lambda A, B: np.array([A + (B - A) * t for t in (np.arange(1, KV) / KV)])
                poly = np.vstack([bot, side(bot[-1], top[-1]), top[::-1], side(top[0], bot[0])]); cu = poly.mean(0)
                if skip and skip(cu[0], cu[1], j): continue
                X = smap(poly); dd = np.linalg.norm(np.roll(X, -1, 0) - X, axis=1); keep = dd > 1e-4; X = X[keep]
                if len(X) < 3: continue
                c = X.mean(0); nn = np.zeros(3)
                for a, b_ in zip(X, np.roll(X, -1, 0)): nn += np.cross(a - c, b_ - c)
                nn /= np.linalg.norm(nn) + 1e-12; flip = out is not None and nn @ out(c) < 0
                if flip: X = X[::-1]; nn = -nn
                flat = X - np.outer((X - c) @ nn, nn); rnd = self.rng.random()
                base = X + nn * off; cap = c + (flat - c) * inset + nn * (bevel + off + .6 * max(0, ((X - c) @ nn).max())); mid = c + nn * (bevel + off + .6 * max(0, ((X - c) @ nn).max())) ; m = len(X); T, E = [], []
                for k in range(m):
                    q = (k + 1) % m
                    if LOD: T += [[base[k], base[q], mid]]; E += [[.1, .1, 1]]; continue
                    T += [[base[k], base[q], cap[q]], [base[k], cap[q], cap[k]], [cap[k], cap[q], mid]]; E += [[0, 0, .5], [0, .5, .5], [.5, .5, 1]]
                h = float(np.clip(heat(c, rnd), 0, 1)); g = np.zeros((len(T) * 3, 4)); g[:, 0] = h; g[:, 1] = np.array(E).ravel(); g[:, 2] = rnd; g[:, 3] = 1
                self.tris(T, color(c, h, rnd, j), g, w)
        for j in range(R + 1):
            b = [u for u, _ in bk[j]]; b = b + [b[0] + 1] if periodic else b
            e = edge is not None and j in (0, R)
            if e and edge_r == 0: continue
            for u0, u1 in zip(b[:-1], b[1:]): self.tube(smap(line(j, u0, u1)), edge_r if e else lead, edge if e else col_lead, w, 4 if not e else 6, caps=False)
            if solder and not e: nodes += [(u, a) for u, a in [(u, line(j, u, u)[0] if False else None) for u in ()]]
        for j in range(R):
            for u in J[j]:
                A, B = self._bv(bk, rows, j, u, amp, R), self._bv(bk, rows, j + 1, u, amp, R); e = edge is not None and not periodic and (abs(u - J[j][0]) < eps or abs(u - J[j][-1]) < eps)
                if e and edge_r == 0: continue
                self.tube(smap(np.array([[u, A + (B - A) * t] for t in np.linspace(0, 1, 3)])), edge_r if e else lead, edge if e else col_lead, w, 4 if not e else 6, caps=False)

    @staticmethod
    def _bv(bk, rows, j, u, amp, R):
        h = min(rows[j] - rows[j - 1] if j else 9, rows[j + 1] - rows[j] if j < R else 9) * amp * .5
        for q, a in bk[j]:
            if abs(q - u) < 1e-5: return rows[j] + h * a
        return rows[j]

    # ---- finish
    def save(self, path, name, xf=None):
        """xf: {bone: (pivot, scale, offset)}: proportion pass on everything a bone owns (its pivot moves too)."""
        V, N, C, G = np.vstack(self.V), np.vstack(self.N), np.vstack(self.C), np.vstack(self.G); J, W = np.vstack(self.J), np.vstack(self.W)
        for b, (c, k, o) in (xf or {}).items():
            m = J[:, 0] == self.B[b]; V[m] = (V[m] - c) * k + c + o; p = self.bones[self.B[b]]; p['pivot'] = [round(float((p['pivot'][i] - c[i]) * k + c[i] + o[i]), 4) for i in range(3)]
        key = np.round(np.hstack([V * 2e4, N * 60, C * 200, G * 200, J, W * 50])).astype(np.int64)
        _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); f = inv.reshape(-1, 3); V, N, C, G, J, W = V[idx], N[idx], C[idx], G[idx], J[idx], W[idx]
        sc = embree(V.astype(F), f); ao = occlusion(sc, (V + N * .006).astype(F), N.astype(F), rays=40, R=.22)
        write_glb(path, V, N, None, f, J.astype(np.uint8), W.astype(F), self.bones, None, name, color=lin(np.clip(C, 0, 1)), extra={'_GLASS': G, '_AO': ao[:, None]})
        print(f'{path}: {len(f)} tris, {len(V)} verts')
