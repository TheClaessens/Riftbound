"""Signed-distance sculpting kit.

Every shape is a function P (N,3 float32) -> signed distance (N,). Shapes compose with smooth
unions / cuts, so organic forms (beards, cloth, faces) and forged forms (plates, rivets, grilles)
come from the same tool. Space is the game's: metres, Y up, faces +Z, the hero's LEFT is +X.
"""
import numpy as np
from numba import njit, prange

F = np.float32
arr = lambda a: np.asarray(a, dtype=F)
length = lambda v: np.sqrt(np.einsum('ij,ij->i', v, v))


def rotmat(rx=0, ry=0, rz=0):
    """XYZ euler (three.js order), radians."""
    cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return (X @ Y @ Z).astype(F)


def frame(axis, up=(0, 1, 0)):
    """Rotation whose local Y is `axis` and whose local Z leans to `up`'s perpendicular."""
    y = np.asarray(axis, float); y = y / np.linalg.norm(y)
    u = np.asarray(up, float)
    if abs(np.dot(u, y)) > .95: u = np.array([0, 0, 1.]) if abs(y[2]) < .9 else np.array([1., 0, 0])
    x = np.cross(y, u); x /= np.linalg.norm(x)
    z = np.cross(x, y)
    return np.stack([x, y, z], 1).astype(F)


class S:
    """A shape. | union, - cut, & intersect; .su/.ss/.si are the smooth versions."""
    def __init__(self, f): self.f = f
    def __call__(self, P): return self.f(P)
    def __or__(self, o): return S(lambda P: np.minimum(self(P), o(P)))
    def __and__(self, o): return S(lambda P: np.maximum(self(P), o(P)))
    def __sub__(self, o): return S(lambda P: np.maximum(self(P), -o(P)))
    def su(self, o, k): return S(lambda P: smin(self(P), o(P), k))
    def ss(self, o, k): return S(lambda P: -smin(-self(P), o(P), k))
    def si(self, o, k): return S(lambda P: -smin(-self(P), -o(P), k))
    def grow(self, r): return S(lambda P: self(P) - F(r))
    def shell(self, t): return S(lambda P: np.abs(self(P)) - F(t))
    def disp(self, fn, lip=1.0): return S(lambda P: (self(P) - fn(P)) * F(lip))
    def at(self, p=(0, 0, 0), r=None, s=1.0):
        p = arr(p); s = F(s); R = np.eye(3, dtype=F) if r is None else (r if isinstance(r, np.ndarray) else rotmat(*r))
        return S(lambda P: self(((P - p) @ R) / s) * s)
    def mirror(self):  # author on +X, get both sides
        return S(lambda P: self(np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1)))
    def flipx(self): return S(lambda P: self(P * arr([-1, 1, 1])))
    def warp(self, fn, lip=1.0): return S(lambda P: self(fn(P)) * F(lip))
    def bound(self, c, r):
        """Skip exact evaluation far from a bounding sphere (speed only)."""
        c = arr(c)
        def f(P):
            b = length(P - c) - F(r); near = b < .06
            out = b + F(.02)
            if near.any(): out[near] = self(P[near])
            return out
        return S(f)


def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / F(k)
    return np.minimum(a, b) - h * h * F(k * .25)


def union(*ss, k=0):
    ss = [s for s in ss if s is not None]
    def f(P):
        d = ss[0](P)
        for s in ss[1:]: d = smin(d, s(P), k) if k else np.minimum(d, s(P))
        return d
    return S(f)


# ---------------------------------------------------------------- primitives
def sphere(c, r): c = arr(c); return S(lambda P: length(P - c) - F(r))


def ellipsoid(c, r, rot=None):
    c, r = arr(c), arr(r); R = None if rot is None else (rot if isinstance(rot, np.ndarray) else rotmat(*rot))
    def f(P):
        q = P - c
        if R is not None: q = q @ R
        k0 = length(q / r); k1 = length(q / (r * r))
        return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
    return S(f)


def box(c, h, round=0.01, rot=None, taper=None):
    """h = half extents. taper = (sx, sz) scale of the top face."""
    c, h = arr(c), arr(h); R = None if rot is None else (rot if isinstance(rot, np.ndarray) else rotmat(*rot)); e = F(round)
    def f(P):
        q = P - c
        if R is not None: q = q @ R
        hh = h
        if taper is not None:
            t = np.clip(q[:, 1] / h[1] * .5 + .5, 0, 1)[:, None]
            hh = np.concatenate([h[0] * (1 + (taper[0] - 1) * t), np.full_like(t, h[1]), h[2] * (1 + (taper[1] - 1) * t)], 1)
        a = np.abs(q) - hh + e
        return length(np.maximum(a, 0)) + np.minimum(a.max(1), 0) - e
    return S(f)


def cone(a, b, ra, rb):
    """Round cone (capsule with two radii)."""
    a, b = arr(a), arr(b); ba = b - a; l2 = F(ba @ ba)
    def f(P):
        t = np.clip(((P - a) @ ba) / l2, 0, 1)
        return length(P - a - t[:, None] * ba) - (F(ra) + F(rb - ra) * t)
    return S(f)


def cyl(a, b, r, round=0.005, r2=None):
    """Flat-ended cylinder / frustum from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); ax = arr((b - a) / L); a = arr(a); r2 = r if r2 is None else r2
    def f(P):
        q = P - a; y = q @ ax; rad = np.sqrt(np.maximum(np.einsum('ij,ij->i', q, q) - y * y, 0))
        rr = F(r) + F(r2 - r) * np.clip(y / F(L), 0, 1)
        dx = rad - rr + F(round); dy = np.abs(y - F(L / 2)) - F(L / 2 - round)
        return np.sqrt(np.maximum(dx, 0) ** 2 + np.maximum(dy, 0) ** 2) + np.minimum(np.maximum(dx, dy), 0) - F(round)
    return S(f)


def torus(c, R, r, axis=(0, 1, 0), sq=1.0):
    """sq > 1 flattens the tube along the axis (bands)."""
    c = arr(c); M = frame(axis)
    def f(P):
        q = (P - c) @ M
        x = np.sqrt(q[:, 0] ** 2 + q[:, 2] ** 2) - F(R)
        return np.sqrt(x * x + (q[:, 1] * F(sq)) ** 2) - F(r)
    return S(f)


def poly2d(px, py, pts):
    """Signed distance to a closed 2D polygon."""
    pts = arr(pts); n = len(pts)
    d = np.full(px.shape, 1e9, F); s = np.ones(px.shape, F)
    for i in range(n):
        ax, ay = pts[i]; bx, by = pts[i - 1]
        ex, ey = bx - ax, by - ay; wx, wy = px - ax, py - ay
        t = np.clip((wx * ex + wy * ey) / max(ex * ex + ey * ey, 1e-12), 0, 1)
        d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        c1, c2, c3 = py >= ay, py < by, ex * wy > ey * wx
        s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s)
    return s * np.sqrt(d)


def extrude(pts, h, c=(0, 0, 0), rot=None, round=0.004):
    """2D polygon in local XY, extruded ±h along local Z."""
    c = arr(c); R = np.eye(3, dtype=F) if rot is None else (rot if isinstance(rot, np.ndarray) else rotmat(*rot))
    def f(P):
        q = (P - c) @ R
        dx = poly2d(q[:, 0], q[:, 1], pts) + F(round); dy = np.abs(q[:, 2]) - F(h - round)
        return np.sqrt(np.maximum(dx, 0) ** 2 + np.maximum(dy, 0) ** 2) + np.minimum(np.maximum(dx, dy), 0) - F(round)
    return S(f)


def lathe(pts, c=(0, 0, 0), axis=(0, 1, 0), sx=1.0, sz=1.0, round=0.0):
    """Revolve a closed (r, y) polygon around `axis` through c. sx / sz squash the section."""
    c = arr(c); M = frame(axis)
    def f(P):
        q = (P - c) @ M
        return poly2d(np.sqrt((q[:, 0] / F(sx)) ** 2 + (q[:, 2] / F(sz)) ** 2), q[:, 1], pts) * F(min(sx, sz, 1)) - F(round)
    return S(f)


def spline(pts, n=10):
    """Catmull-Rom through pts (rows may carry extra columns such as radius)."""
    p = np.asarray(pts, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = p[i - 1:i + 3]
            out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(p[-2])
    return np.array(out, F)


@njit(parallel=True, fastmath=True, cache=True)
def _chain(P, A, W, N, flat, cid, k, ridges, amp):
    """Smooth union of flattened tapered tubes. A: (M,4) xyz+r, W: (M,3) side axis, cid: chain id per node.
    Returns distance, nearest chain id, param t along it, and the groove value (for paint)."""
    n = P.shape[0]; d = np.empty(n, np.float32); who = np.empty(n, np.int32); tt = np.empty(n, np.float32); gv = np.empty(n, np.float32)
    M = A.shape[0]
    for i in prange(n):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]
        acc = 1e9; best = 1e9; bw = -1; bt = 0.; bg = 0.
        cur = 1e9; ct = 0.; cg = 0.; cc = cid[0]
        for j in range(M - 1):
            if cid[j] == cid[j + 1]:
                ax, ay, az, ar = A[j, 0], A[j, 1], A[j, 2], A[j, 3]
                bx, by, bz = A[j + 1, 0] - ax, A[j + 1, 1] - ay, A[j + 1, 2] - az
                wx, wy, wz = x - ax, y - ay, z - az
                l2 = bx * bx + by * by + bz * bz + 1e-12
                t = min(1., max(0., (wx * bx + wy * by + wz * bz) / l2))
                qx, qy, qz = wx - bx * t, wy - by * t, wz - bz * t
                r = ar + (A[j + 1, 3] - ar) * t
                q2 = qx * qx + qy * qy + qz * qz
                if q2 < (abs(cur) + r + .08) ** 2:
                    s = qx * W[j, 0] + qy * W[j, 1] + qz * W[j, 2]       # across the lock (wide axis)
                    h = np.sqrt(max(q2 - s * s, 0.))
                    dd = (np.sqrt((s / flat[j]) ** 2 + h * h) - r) * min(1., .55 + .45 / flat[j])
                    if ridges > 0:
                        g = np.cos(s / (r * flat[j] + 1e-5) * ridges)
                        dd += amp * r * (1 - g) * .5
                    else: g = 1.
                    if dd < cur: cur = dd; ct = (N[j] + t); cg = g
            if j == M - 2 or cid[j + 1] != cc:
                if cur < best: best = cur; bw = cc; bt = ct; bg = cg
                if k > 0:
                    h = max(k - abs(acc - cur), 0.) / k; acc = min(acc, cur) - h * h * k * .25
                else: acc = min(acc, cur)
                cur = 1e9; cc = cid[j + 1]
        d[i] = acc; who[i] = bw; tt[i] = bt; gv[i] = bg
    return d, who, tt, gv


class Locks(S):
    """A bundle of flattened, grooved, tapering tubes: hair, beards, rope, straps, tails, fingers."""
    def __init__(self, chains, n=7, flat=1.0, k=0.0, ridges=0, amp=.25, out=None):
        """chains: list of [[x,y,z,r],...]; out: function(point)->outward vector (the thin axis)."""
        A, W, T, C, Fl = [], [], [], [], []
        for ci, c in enumerate(chains):
            fl = flat
            if isinstance(c, tuple): c, fl = c
            q = spline(c, n)
            tan = np.gradient(q[:, :3], axis=0); tan /= np.linalg.norm(tan, axis=1)[:, None] + 1e-9
            o = np.array([out(p[:3]) if out else (0, 0, 1) for p in q], float)
            w = np.cross(tan, o); w /= np.linalg.norm(w, axis=1)[:, None] + 1e-9
            A.append(q); W.append(w); C += [ci] * len(q); T += list(np.arange(len(q)) / (len(q) - 1)); Fl += [fl] * len(q)
        self.a = (np.vstack(A).astype(F), np.vstack(W).astype(F), np.array(T, F), np.array(Fl, F), np.array(C, np.int32), F(k), F(ridges), F(amp))
        # param per node must interpolate within a segment
        self.f = lambda P: self.info(P)[0]
    def info(self, P):
        A, W, T, Fl, C, k, r, a = self.a
        idx = np.arange(len(T), dtype=F)
        d, who, t, g = _chain(np.ascontiguousarray(P), A, W, idx, Fl, C, k, r, a)
        i = np.clip(t.astype(int), 0, len(T) - 2); fr = t - i
        return d, who, T[i] * (1 - fr) + T[np.minimum(i + 1, len(T) - 1)] * fr, g


def tube(pts, r=None, n=8, flat=1.0, out=None, **kw):
    """One tube along points [x,y,z(,r)]."""
    p = np.asarray(pts, float)
    if p.shape[1] == 3: p = np.hstack([p, np.full((len(p), 1), r)])
    return Locks([p], n=n, flat=flat, out=out, **kw)


# ---------------------------------------------------------------- noise
@njit(parallel=True, fastmath=True, cache=True)
def _noise(P, seed):
    n = P.shape[0]; o = np.empty(n, np.float32)
    def h(i, j, k):
        x = (i * 374761393 + j * 668265263 + k * 2147483647 + seed * 1274126177) & 0xffffffff
        x = ((x ^ (x >> 13)) * 1274126177) & 0xffffffff
        return ((x ^ (x >> 16)) & 0xffff) / 65535.
    for a in prange(n):
        x, y, z = P[a, 0], P[a, 1], P[a, 2]
        i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
        u, v, w = x - i, y - j, z - k
        u = u * u * u * (u * (u * 6 - 15) + 10); v = v * v * v * (v * (v * 6 - 15) + 10); w = w * w * w * (w * (w * 6 - 15) + 10)
        r = 0.
        for di in range(2):
            for dj in range(2):
                for dk in range(2):
                    r += (u if di else 1 - u) * (v if dj else 1 - v) * (w if dk else 1 - w) * h(i + di, j + dj, k + dk)
        o[a] = r * 2 - 1
    return o


def noise(P, f=1.0, seed=0):
    """Value noise -1..1. f: scalar or per-axis frequency."""
    return _noise(np.ascontiguousarray((P * arr(f)).astype(F)), seed)


def fbm(P, f=1.0, oct=4, seed=0, gain=.5):
    a, s, o = 1., 0., 0.
    f = arr(f)
    for i in range(oct): o = o + a * noise(P, f * 2 ** i, seed + i * 7); s += a; a *= gain
    return o / s


@njit(parallel=True, fastmath=True, cache=True)
def _cell(P, seed):
    n = P.shape[0]; d1 = np.empty(n, np.float32); d2 = np.empty(n, np.float32); ident = np.empty(n, np.float32)
    def h(i, j, k, s):
        x = (i * 374761393 + j * 668265263 + k * 2147483647 + s * 1274126177) & 0xffffffff
        x = ((x ^ (x >> 13)) * 1274126177) & 0xffffffff
        return ((x ^ (x >> 16)) & 0xffff) / 65535.
    for a in prange(n):
        x, y, z = P[a, 0], P[a, 1], P[a, 2]
        i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); A = 9.; B = 9.; I = 0.
        for di in range(-1, 2):
            for dj in range(-1, 2):
                for dk in range(-1, 2):
                    I0, J0, K0 = i + di, j + dj, k + dk
                    q = (I0 + h(I0, J0, K0, seed) - x) ** 2 + (J0 + h(I0, J0, K0, seed + 1) - y) ** 2 + (K0 + h(I0, J0, K0, seed + 2) - z) ** 2
                    if q < A: B = A; A = q; I = h(I0, J0, K0, seed + 3)
                    elif q < B: B = q
        d1[a] = np.sqrt(A); d2[a] = np.sqrt(B); ident[a] = I
    return d1, d2, ident


def cells(P, f=1.0, seed=0):
    """Worley cells: nearest, second nearest, cell id 0..1."""
    return _cell(np.ascontiguousarray((P * arr(f)).astype(F)), seed)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def mix(a, b, t): return a + (b - a) * t
