"""Concept B — PRISMGLASS. A processional forge-saint of stained glass and lead with a fire burning inside."""
import sys, numpy as np
from sdf import *
from glass import *
from forge import mesh, signed_fix, chain
import fast_simplification

BONES = [
    dict(name='root'), dict(name='hips', pivot=[0, .98, 0]), dict(name='spine', parent='hips', pivot=[0, 1.08, 0]), dict(name='chest', parent='spine', pivot=[0, 1.26, 0]),
    dict(name='head', parent='chest', pivot=[0, 1.62, .02]), dict(name='hood', parent='head', pivot=[0, 1.98, -.07]), dict(name='beard', parent='head', pivot=[0, 1.67, .15]),
    dict(name='armL', parent='chest', pivot=[.27, 1.51, 0]), dict(name='foreL', parent='armL', pivot=[.335, 1.21, .01]), dict(name='handL', parent='foreL', pivot=[.365, .945, .035]),
    dict(name='armR', parent='chest', pivot=[-.27, 1.51, 0]), dict(name='foreR', parent='armR', pivot=[-.37, 1.19, .01]), dict(name='handR', parent='foreR', pivot=[-.415, .84, .04]),
    dict(name='focus', parent='handR', pivot=[-.43, .66, .05]), dict(name='flames', parent='focus', pivot=[-.43, .80, .16]),
    dict(name='thighL', parent='hips', pivot=[.11, .94, 0]), dict(name='shinL', parent='thighL', pivot=[.12, .52, .01]), dict(name='footL', parent='shinL', pivot=[.125, .10, 0]),
    dict(name='thighR', parent='hips', pivot=[-.11, .94, 0]), dict(name='shinR', parent='thighR', pivot=[-.12, .52, .01]), dict(name='footR', parent='shinR', pivot=[-.125, .10, 0]),
    dict(name='apronF', parent='hips', pivot=[0, 1.03, .16]), dict(name='coatB', parent='hips', pivot=[0, 1.03, -.14]),
    dict(name='pack', parent='chest', pivot=[0, 1.42, -.17]), dict(name='chimney', parent='pack', pivot=[.20, 1.56, -.30]), dict(name='shard', parent='spine', pivot=[0, 1.05, .21]),
]
g = Vitrail(BONES)
sin, cos = np.sin, np.cos

# ---------------------------------------------------------------- light and colour
HEART = V3(0, 1.36, .03)
RAMP = [(0, hx(0x260c4a)), (.12, hx(0x4c0d46)), (.24, hx(0x860c2c)), (.38, hx(0xc4121c)), (.52, hx(0xee3a10)), (.66, hx(0xff7212)), (.80, hx(0xffa820)), (.92, hx(0xffd45c)), (1.0, hx(0xfff0b8))]
def ramp(h): return np.array([np.interp(h, [a for a, _ in RAMP], [c[i] for _, c in RAMP]) for i in range(3)])
COBALT, TEAL, OPAL = hx(0x1a34c4), hx(0x1a86c8), hx(0xf4ead8)
def heart_heat(k=.62, c=HEART): return lambda p, r: 1.02 - np.linalg.norm((p - c) * [1, .85, 1]) / k * .62 + (r - .5) * .16
def fire(shift=0, blue=0.0): 
    def f(c, h, r, j): return COBALT if (r * 7.13) % 1 < blue else ramp(np.clip(h + shift + ((r * 3.7) % 1 - .5) * .16, 0, 1))
    return f
rad = lambda c, y0=0: (lambda p: V3(p[0] - c[0], y0, p[2] - c[2]))
stag = lambda n, per=True: (lambda j: (np.arange(n) + (.5 if j % 2 else 0)) / n) if per else (lambda j: np.linspace(0, 1, n + 1) if j % 2 == 0 else np.r_[0, (np.arange(n) + .5) / n, 1])
def rev(prof, c=(0, 0), tw=0.0):
    """prof rows: (v, y, rx, rz, cz). tw twists the panes into a flame."""
    p = np.array(prof, float)
    def S_(u, v): q = [np.interp(v, p[:, 0], p[:, i]) for i in range(1, p.shape[1])]; a = 2 * PI * u + tw * sin(v * 5); return np.stack([c[0] + q[1] * sin(a), q[0], c[1] + (q[3] if len(q) > 3 else 0) + q[2] * cos(a)], 1)
    return S_
def smoothprof(rows, n=24): q = spline([r for r in rows], 8); v = np.linspace(0, 1, len(q)); return [(a, *b) for a, b in zip(v, q)]

# ================================================================ legs: iron sabatons, glass greaves
for s, k in (('L', 1), ('R', -1)):
    X = .125 * k
    g.lathe([(0, 0), (.062, 0), (.070, .03), (.058, .075), (.050, .12), (0, .12)], (X, 0, .0), (0, 1, 0), IRON, 'foot' + s, 8, (1, 1, 1.25))
    for i, (z, r, h) in enumerate(((.045, .062, .085), (.105, .055, .066), (.160, .043, .048))): g.lathe([(r, 0), (r * 1.02, h * .4), (r * .62, h), (0, h * 1.12)], (X, 0, z), (0, 1, 0), GILT_LO if i == 1 else IRON, 'foot' + s, 8, (1, 1, 1.0))
    g.gem((X, .025, .17), (X, .040, .30), .036, GILT, 'foot' + s, 5, .25, 0, cut=.3); g.G[-1][:, 3] = 0
    P = smoothprof([(.12, .046, .050, 0), (.22, .060, .066, -.008), (.36, .070, .076, -.012), (.50, .060, .064, 0)]); g.panes(rev(P, (X, .005)), [0, .5, 1], stag(5), 'shin' + s, fire(-.05, .12), lambda p, r: .22 + (r - .5) * .2, lead=.0085, bevel=.007, K=2, out=rad((X, 0, .005)), edge=GILT_LO, edge_r=.012)
    g.lathe([(0, -.05), (.045, -.045), (.072, 0), (.045, .045), (0, .05)], (X * .98, .525, .035), (0, .1, 1), GILT, 'shin' + s, 7); g.gem((X * .98, .525, .06), (X * .98, .530, .125), .030, ramp(.62), 'shin' + s, 5, .3, .7)
    g.tube([(.112 * k, .95, 0), (.116 * k, .74, .004), (.120 * k, .54, .008)], [.074, .066, .052], IRON, lambda v, s=s: {'thigh' + s: np.ones(len(v))}, 8)

# ================================================================ robe: long flame petals in two layers, then a crown of tassets
def petal(th, wid, y0, y1, w, layer, n=2, rows=5, tip=.96, curl=0.0, flare=1.0, shift=0.0, sway=.10, blue=.12, lift=0.0, h0=.60, h1=.10):
    r0 = .182 + .022 * layer + lift
    def S_(u, v):
        y = y0 + (y1 - y0) * v; ww = wid * np.interp(v, [0, .18, .55, .84, 1], [.80, .96, 1.0, .74, .02]); r = r0 + flare * (.120 * v ** .8 + .050 * v ** 3) + curl * v ** 4
        x = (u * 2 - 1); a = th + x * ww + sway * sin(v * PI) * v; r = r + .020 * np.cos(x * PI / 2) + .008
        return np.stack([r * 1.04 * sin(a), y + .018 * x * x * (1 - v), r * .84 * cos(a) + .004], 1)
    vv = 1 - (1 - np.linspace(0, 1, rows + 1)) ** 1.12
    g.panes(S_, vv, stag(n, False), w, fire(shift, blue), lambda p, r: h0 + (h1 - h0) * np.clip((y0 - p[1]) / (y0 - y1), 0, 1) ** .8 + (r - .5) * .16, amp=.62, lead=.0105, bevel=.010, K=2, periodic=False, out=rad((0, 0, 0), .15), edge=GILT_LO if layer else LEAD, edge_r=.0115 if layer else .0125)
    e = S_(np.array([.5]), np.array([1.]))[0]; g.ball(e - V3(0, .012, 0), .019, GILT, w, 6, 4)
hipT = lambda s: (lambda v: {'thigh' + s: np.clip((1.04 - v[:, 1]) / .22, 0, 1) * .82, 'hips': 1 - np.clip((1.04 - v[:, 1]) / .22, 0, 1) * .82})
petal(0, .60, 1.05, .085, 'apronF', 0, 2, 5, sway=0, lift=.016, h0=.66)
for s, k in (('L', 1), ('R', -1)):
    petal(k * .98, .60, 1.05, .125, hipT(s), 0, 2, 5, sway=.07 * k); petal(k * 1.80, .56, 1.05, .10, hipT(s), 0, 2, 5, sway=.05 * k, lift=.012); petal(k * 2.50, .52, 1.05, .14, 'coatB', 0, 2, 5, sway=.04 * k)
petal(PI, .56, 1.05, .07, 'coatB', 0, 2, 5, sway=0, lift=.016)
for i in range(6):
    a = (i + .5) / 6 * 2 * PI; a = a - 2 * PI if a > PI else a; f = abs(a); w = 'apronF' if f < .4 else 'coatB' if f > 2.4 else hipT('L' if a > 0 else 'R')
    petal(a, .50, 1.075, .66, w, 1, 2, 3, flare=.92, sway=0, blue=0, h0=.74, h1=.40)

# ================================================================ torso: glass cuirass with a rose window over the heart
TP = smoothprof([(1.055, .176, .134, .0), (1.16, .206, .158, .008), (1.30, .268, .194, .012), (1.42, .280, .188, .004), (1.51, .205, .145, 0), (1.575, .105, .090, .004)])
tw = lambda v: (lambda t: {'spine': 1 - t, 'chest': t})(np.clip((v[:, 1] - 1.12) / .10, 0, 1))
rose_c, rose_r = V3(0, 1.325, .196), .118
g.panes(rev(TP), [0, .22, .46, .72, 1], stag(9), tw, fire(-.02, .06), heart_heat(.46), amp=.6, out=rad((0, 0, 0)), lead=.0108, skip=lambda u, v, j: False)
g.lathe([(0, 0), (.128, 0), (.134, .018), (.118, .030), (.112, .022), (0, .020)], rose_c - V3(0, 0, .016), (0, .10, 1), GILT, 'chest', 24)
def disc(c, axis, radii, dome=.0):
    M = frame(axis)
    def S_(u, v): r = np.interp(v, np.linspace(0, 1, len(radii)), radii); a = 2 * PI * u; return V3(*c) + np.stack([r * sin(a), dome * (1 - (r / radii[-1]) ** 2), r * cos(a)], 1) @ M.T.astype(float)
    return S_
g.panes(disc(rose_c + V3(0, .001, .008), (0, .10, 1), [.036, .108], .018), [0, .52, 1], lambda j: (np.arange(8) + .5 * (j % 2)) / 8, 'chest', lambda c, h, r, j: ramp(.96 if j == 0 else (.60 if r < .55 else .80)), lambda p, r: 1.0, amp=.9, lead=.0065, bevel=.007, out=lambda c: V3(0, 0, 1), edge=GILT, edge_r=.0075)
g.gem(rose_c + V3(0, -.004, .018), rose_c + V3(0, .010, .070), .036, ramp(1.0), 'chest', 8, .3, 1.0, cut=.5)
for i in range(8): a = i / 8 * 2 * PI; g.ball(rose_c + V3(.126 * sin(a), .126 * cos(a), .010 - .012 * cos(a)), .0125, GILT, 'chest', 6, 4)
# belt and Crownshard clasp
g.ring((0, 1.062, 0), .196, .022, GILT, 'spine', sx=1.0, sz=.80, n=24); g.ring((0, 1.030, 0), .200, .011, IRON, 'spine', sx=1.0, sz=.80, n=24); g.ring((0, 1.094, 0), .190, .009, IRON, 'spine', sx=1.0, sz=.80, n=24)
CROWN = np.array([[-.095, -.055], [.095, -.055], [.115, .05], [.058, .012], [0, .105], [-.058, .012], [-.115, .05]]) * .82
g.prism(CROWN, .014, (0, 1.066, .184), (0, 0, 0), GILT, 'shard'); g.gem((0, 1.030, .203), (0, 1.115, .203), .034, ramp(.70), 'shard', 6, .45, .95, up=(0, 0, 1)); 
for x, y in ((.094, 1.107), (-.094, 1.107), (0, 1.152)): g.ball((x, y, .186), .013, GILT, 'shard', 6, 4)
g.ring((0, 1.572, .004), .098, .016, GILT, 'chest', sz=.88, n=16)

# ================================================================ head: gilded mask, crystal beard, lancet hood, rose-window halo
hc = V3(0, 1.755, .035)
mask = ellipsoid(hc, (.092, .128, .098)).su(cone(hc + V3(0, .012, .092), hc + V3(0, -.040, .116), .011, .018), .018).su(ellipsoid(hc + V3(.040, .040, .080), (.036, .013, .022)).mirror(), .018).su(ellipsoid(hc + V3(.042, -.022, .070), (.028, .024, .024)).mirror(), .025)
mask = mask.ss(ellipsoid(hc + V3(.037, .014, .098), (.026, .0125, .028)).mirror(), .008).su(torus(hc + V3(0, .078, .074), .058, .006, axis=(0, .75, 1)), .006)
mask = mask & S(lambda P: -(P[:, 2] - F(hc[2] - .03)))
class _P: pass
mp = _P(); mp.lo, mp.hi, mp.h, mp.sdf = arr(hc - .17), arr(hc + .19), .0042, mask
v, f = mesh(mp, .004); f = signed_fix(v, f); v, f = fast_simplification.simplify(v, f.astype(np.int32), target_reduction=max(0, 1 - 1500 / len(f)), agg=4); g.smooth(np.asarray(v, float), np.asarray(f), GILT * .96, 'head')
for k in (1, -1): g.ball(hc + V3(.037 * k, .014, .076), .0205, hx(0xfff2c0), 'head', 7, 5, (1.05, .52, .8), (1, 1, .5, 1))
# beard: rows of hanging cut crystals, opal to amber
rng = np.random.default_rng(8)
for row, (n, y0, z0, L_, sp, rr) in enumerate(((9, 1.712, .118, .22, .094, .0195), (8, 1.690, .142, .31, .080, .0215), (5, 1.668, .160, .39, .048, .0225))):
    for i in range(n):
        t = (i / (n - 1) * 2 - 1); L = L_ * (1 - .42 * t * t) * rng.uniform(.93, 1.05); a = V3(sp * t * 1.02, y0 + .030 * t * t, z0 - .070 * t * t); b = a + V3(.030 * t, -L, .055 + .012 * row + rng.uniform(-.006, .006) + .010 * (1 - t * t)); h = .30 + .12 * row
        g.gem(a, b, rr, OPAL * (1 - .10 * rng.random()) if row < 2 or i % 2 else ramp(.88), 'beard', 5, .30, h, s=(1, .8), cut=.45)
for k in (1, -1): g.gem(hc + V3(.006 * k, -.058, .112), hc + V3(.098 * k, -.100, .068), .0200, OPAL, 'head', 5, .3, .4, up=(0, 0, 1), cut=.4); g.gem(hc + V3(.010 * k, .058, .092), hc + V3(.082 * k, .076, .052), .0120, OPAL, 'head', 4, .35, .35, cut=.4)
# hood: pointed cowl that closes into a lancet arch
VA = .70
def hoodS(u, v):
    a0 = 1.02 * np.sqrt(np.clip(1 - (v / VA) ** 1.7, 0, 1)) + .0; th = a0 + u * (2 * PI - 2 * a0)
    y = np.interp(v, [0, .25, .5, .72, .88, 1], [1.540, 1.668, 1.805, 1.930, 2.020, 2.115]); r = np.interp(v, [0, .12, .25, .5, .62, .75, .88, 1], [.205, .172, .164, .168, .150, .108, .058, .004]); cz = np.interp(v, [0, .5, .8, 1], [.0, .012, -.015, -.060])
    return np.stack([r * sin(th), y + .02 * cos(th) * (v < .3) * (.3 - v), cz + r * 1.08 * cos(th)], 1)
hw = lambda v: (lambda t: {'hood': t, 'head': 1 - t})(np.clip((v[:, 1] - 1.95) / .06, 0, 1))
g.panes(hoodS, [0, .18, .38, .58, .76, 1], stag(7, False), hw, fire(0, .22), lambda p, r: .30 - .20 * np.clip((p[1] - 1.6) / .5, 0, 1) + .10 * (p[2] > .06) + (r - .5) * .18, amp=.7, periodic=False, lead=.0100, bevel=.010, out=lambda c: V3(c[0], .2 * (c[1] - 1.75), c[2] - .0), edge=GILT, edge_r=0)
vv = np.linspace(0, VA, 14)
for u in (0., 1.): p = hoodS(np.full(14, u), vv); g.tube(p, .0190, GILT, 'head', 6)
for u, k in ((0., 1), (1., -1)):
    for t in (.16, .30, .44, .57): p = hoodS(np.array([u]), np.array([t]))[0]; d = V3(.55 * k, .45, .35); g.gem(p, p + d / np.linalg.norm(d) * .050, .0125, GILT, 'head', 4, .3, 0); g.G[-1][:, 3] = 0
p = hoodS(np.array([0.]), np.array([VA]))[0]; g.ball(p + V3(0, .012, .010), .020, GILT, 'head'); g.gem(p + V3(0, .02, .012), p + V3(0, .115, .03), .020, ramp(.86), 'head', 5, .35, 1.0)
g.tube(hoodS(np.linspace(0, 1, 26), np.zeros(26)), .015, GILT, 'head', 6)
top = hoodS(np.array([0.5]), np.array([1.]))[0]; g.ball(top, .017, GILT, 'hood', 6, 4); g.gem(top, top + V3(0, .085, -.035), .018, ramp(.78), 'hood', 5, .35, .9)
# halo: a full rose window behind the head
Hc, Hax = V3(0, 1.840, -.150), V3(0, .16, 1.0); n16 = 12
halo_col = lambda c, h, r, j: [ramp(.94), COBALT if r < .34 else ramp(.62 + .14 * r), ramp(.80 + .12 * r)][j]
g.panes(disc(Hc, Hax, [.175, .345]), [0, .24, .66, 1], lambda j: (np.arange(n16) + .5 * (j % 2)) / n16, 'head', halo_col, lambda p, r: .66 + .15 * r, amp=.85, lead=.0100, K=2, bevel=.008, out=lambda c: V3(0, 0, 1), edge=GILT, edge_r=.0130)
g.panes(disc(Hc - V3(0, 0, .004), Hax, [.175, .345]), [0, .24, .66, 1], lambda j: (np.arange(n16) + .5 * (j % 2)) / n16, 'head', halo_col, lambda p, r: .55, amp=.85, lead=.006, K=2, bevel=.007, out=lambda c: V3(0, 0, -1), edge=GILT, edge_r=0)
Mh = frame(Hax)
for i in range(n16):
    a = i / n16 * 2 * PI; d = Mh @ V3(sin(a), 0, cos(a)); big = i % 2 == 0
    if d[1] < -.55: continue
    q = Hc + d * .350; g.gem(q, q + d * (.105 if big else .055), .020 if big else .013, GILT if not big else ramp(.80), 'head', 4, .28, .9 if big else 0, cut=.4); 
    if not big: g.G[-1][:, 3] = 0
    else: g.ball(q, .016, GILT, 'head', 6, 4)

# ================================================================ arms
def arm(s, k, pts, rad_, bone, n=5, rows=2, shift=0):
    a, b = V3(*pts[0]), V3(*pts[1]); d = b - a; M = frame(d); L = np.linalg.norm(d)
    def S_(u, v): r = np.interp(v, np.linspace(0, 1, len(rad_)), rad_); t = 2 * PI * u; return a + np.stack([r * sin(t), v * L, r * cos(t)], 1) @ M.T.astype(float)
    g.panes(S_, np.linspace(0, 1, rows + 1), stag(n), bone, fire(shift, .08), lambda p, r: .34 + (r - .5) * .25, lead=.0095, bevel=.008, K=2, out=lambda c: (c - a) - d * ((c - a) @ d) / (L * L), edge=GILT_LO, edge_r=.0115)
arm('L', 1, ((.285, 1.47, 0), (.332, 1.235, .008)), [.062, .066, .052], 'armL'); arm('L', 1, ((.337, 1.195, .012), (.364, .965, .034)), [.050, .060, .046, .040], 'foreL')
arm('R', -1, ((-.29, 1.47, 0), (-.362, 1.235, .008)), [.066, .070, .058], 'armR')
g.ball((.334, 1.213, .010), .052, GILT, 'foreL', 8, 6); g.ball((-.368, 1.213, .010), .058, GILT, 'foreR', 8, 6)
g.tube([(.364, .975, .033), (.367, .94, .037)], [.046, .050], GILT, 'handL', 8)
# left hand: jointed gilt fingers offering a flame
o = V3(.368, .935, .038); g.gem(o + V3(0, .01, 0), o + V3(-.004, -.105, .012), .044, IRON, 'handL', 6, .5, 0, s=(.72, 1.05)); g.G[-1][:, 3] = 0
for i, z in enumerate((.046, .018, -.010, -.036)):
    b = o + V3(-.002, -.085, z + .010); m = b + V3(-.022, -.050, .010 - .006 * i); e = m + V3(-.034, -.028, .004)
    g.gem(b + V3(0, .02, 0), m, .0155, GILT_LO, 'handL', 5, .5, 0, cut=.7); g.G[-1][:, 3] = 0; g.gem(m + V3(.003, .006, 0), e, .0135, GILT, 'handL', 5, .4, 0, cut=.5); g.G[-1][:, 3] = 0
g.gem(o + V3(-.012, -.020, .040), o + V3(-.038, -.075, .078), .0165, GILT, 'handL', 5, .4, 0); g.G[-1][:, 3] = 0
# shoulders: left a tiled cap, right a crown of flame blades
def cap(c, ax_, r, h, bone, n, col, hr, rim, drop=.35):
    M = frame(ax_)
    def S_(u, v): t = 2 * PI * u; q = v * (PI / 2 + drop); return V3(*c) + np.stack([r * sin(q) * sin(t), h * cos(q), r * sin(q) * cos(t)], 1) @ M.T.astype(float)
    g.panes(S_, [.10, .42, .74, 1], stag(n), bone, col, lambda p, q: hr + (q - .5) * .2, amp=.7, lead=.0105, bevel=.011, K=2, out=lambda p: p - V3(*c), edge=GILT, edge_r=rim); return S_, M
S1, M1 = cap((.292, 1.500, 0), (.50, 1, 0), .118, .100, 'armL', 7, fire(0, .10), .42, .016); g.ball(V3(.292, 1.50, 0) + M1 @ V3(0, .102, 0), .022, GILT, 'armL'); g.gem(V3(.292, 1.50, 0) + M1 @ V3(0, .108, 0), V3(.292, 1.50, 0) + M1 @ V3(0, .19, 0), .020, ramp(.8), 'armL', 5, .3, .9)
pc = V3(-.315, 1.515, 0); S2, M2 = cap(pc, (-.55, 1, 0), .165, .135, 'armR', 9, fire(0, .10), .36, .020)
for i in range(9):
    a = (i / 9) * 2 * PI + PI / 2; b = pc + M2 @ V3(.150 * sin(a), .035, .150 * cos(a)); H_ = .17 + .14 * max(0, cos(a - PI * 1.5)) + .05 * (i % 2); d = M2 @ V3(.42 * sin(a), 1, .42 * cos(a)); d = d / np.linalg.norm(d) + V3(-.12, .25, 0); d /= np.linalg.norm(d)
    g.gem(b, b + d * H_, .037, ramp(.40 + .26 * (i % 3) / 2), 'armR', 4, .34, .52, s=(1, .42), up=M2 @ V3(sin(a), 0, cos(a)), cut=.55); g.ball(b, .022, GILT, 'armR', 6, 4)
g.ball(pc + M2 @ V3(0, .128, 0), .034, GILT, 'armR', 8, 5); g.gem(pc + M2 @ V3(0, .135, 0), pc + M2 @ V3(0, .235, 0), .030, ramp(1.0), 'armR', 6, .3, 1.0)

# ================================================================ the LANTERN-GAUNTLET: twelve lancets, gables and pinnacles
A0, A1 = V3(-.370, 1.165, .012), V3(-.418, .815, .044); d = A1 - A0; Lg = np.linalg.norm(d); ax = d / Lg; Mg = frame(ax)
gr = lambda v: np.interp(v, [0, .15, .55, .85, 1], [.098, .116, .148, .162, .158])
def gS(u, v): t = 2 * PI * u; k = 1 / np.cos(((u * 6 + .5) % 1 - .5) * 2 * PI / 6) * .955; r = gr(v) * k; return A0 + np.stack([r * sin(t), v * Lg, r * cos(t)], 1) @ Mg.T.astype(float)
gout = lambda c: (c - A0) - ax * ((c - A0) @ ax)
g.panes(gS, [.05, .30, .74, .95], lambda j: (np.arange(12) + (.5 if j == 1 else 0)) / 12, 'foreR', lambda c, h, r, j: ramp([.50, .86, .46][j] + .12 * (r - .5)), lambda p, r: .90, amp=.85, lead=.0120, bevel=.008, out=gout, edge=GILT, edge_r=0, K=3)
for q, r_, c_ in ((.02, .017, GILT), (.09, .010, IRON), (.93, .013, IRON), (1.0, .024, GILT)): g.tube(gS(np.arange(24) / 24, np.full(24, q)) + gout(A0) , r_, c_, 'foreR', 6, closed=True)
for i in range(6):
    u = (i + .5) / 6; ed = gS(np.full(6, u), np.linspace(.02, 1, 6)); g.tube(ed + np.array([gout(e) / np.linalg.norm(gout(e)) * .006 for e in ed]), .0135, GILT, 'foreR', 5)
    e = ed[-1]; o_ = gout(e) / np.linalg.norm(gout(e)); g.ball(e + o_ * .012, .023, GILT, 'foreR', 6, 4); g.gem(e + o_ * .014 - ax * .015, e + o_ * .034 - ax * .115, .017, GILT, 'foreR', 4, .25, 0); g.G[-1][:, 3] = 0
    e = ed[0]; o_ = gout(e) / np.linalg.norm(gout(e)); q = -ax * .9 + o_ * .55; g.gem(e, e + q * .105, .019, ramp(.74), 'foreR', 4, .3, .9); g.ball(e, .018, GILT, 'foreR', 6, 4)
# crystal fist
fc = V3(-.430, .690, .056); g.gem(fc + V3(0, .125, -.010), fc + V3(.0, -.105, -.006), .125, ramp(.30), 'handR', 8, .55, .34, s=(.92, .80), cut=.72); g.ring(fc + V3(.004, .100, -.008), .105, .017, GILT, 'handR', axis=(.08, 1, -.08), n=16)
for i, x in enumerate((.092, .031, -.031, -.092)):
    j = abs(i - 1.5) * .008; b = fc + V3(x, .052, .092 - j); m = fc + V3(x * 1.05, -.050, .150 - j); m2 = fc + V3(x * 1.05, -.128, .108 - j); t = fc + V3(x, -.140, .020)
    for (p, q, h, r_) in ((b + V3(0, .012, 0), m, .46, .034), (m, m2, .60, .032), (m2, t, .40, .029)): g.gem(p, q + (q - p) * .06, r_, ramp(h), 'handR', 6, .5, h, s=(.92, .85), cut=.62)
    g.ball(b + V3(0, .018, .012), .030, GILT, 'handR', 7, 5); g.ball(m, .021, GILT, 'handR', 6, 4); g.ball(m2, .018, GILT, 'handR', 6, 4); g.gem(b + V3(0, .028, .020), b + V3(0, .060, .078), .0165, ramp(.95), 'handR', 4, .3, 1.0)
th = [fc + V3(.100, .030, .020), fc + V3(.150, -.025, .075), fc + V3(.105, -.075, .150)]; g.gem(th[0], th[1], .036, ramp(.42), 'handR', 6, .5, .42, cut=.65); g.gem(th[1], th[2], .032, ramp(.56), 'handR', 6, .4, .55, cut=.5); g.ball(th[1], .024, GILT, 'handR', 6, 4); g.ball(th[0], .028, GILT, 'handR', 6, 4)
g.gem((-.430, .60, .02), (-.430, .525, .02), .048, ramp(1.0), 'focus', 8, .3, 1.0, cut=.6); g.ring((-.430, .585, .02), .054, .012, GILT, 'focus', n=12)

# ================================================================ reliquary pack and flèche (the kiln and its chimney)
kz = -.295; KP = smoothprof([(1.10, .055, .055), (1.16, .128, .105), (1.28, .150, .120), (1.44, .142, .114), (1.53, .100, .085)]); g.panes(rev(KP, (0, kz)), [0, .3, .68, 1], stag(8), 'pack', fire(0, .12), lambda p, r: .44 + (r - .5) * .2, lead=.0100, K=2, amp=.75, out=rad((0, 0, kz)), edge=GILT, edge_r=.014)
g.gem((0, 1.105, kz), (0, 1.015, kz), .040, ramp(.6), 'pack', 6, .3, .8); g.ball((0, 1.10, kz), .040, GILT, 'pack'); g.ring((0, 1.365, kz), .152, .012, GILT, 'pack', sz=.80, n=20)
rc = V3(0, 1.30, kz - .118); g.lathe([(0, 0), (.088, 0), (.092, .012), (.078, .020), (0, .012)], rc, (0, .04, -1), GILT, 'pack', 18); g.panes(disc(rc + V3(0, 0, -.012), (0, .04, -1), [.024, .076], .010), [0, .5, 1], lambda j: (np.arange(6) + .5 * (j % 2)) / 6, 'pack', lambda c, h, r, j: ramp(.95) if j == 0 else (COBALT if r < .4 else ramp(.6)), lambda p, r: 1, amp=.9, lead=.0055, bevel=.006, out=lambda c: V3(0, 0, -1), edge=GILT, edge_r=.006); g.gem(rc + V3(0, 0, -.012), rc + V3(0, 0, -.045), .022, ramp(1), 'pack', 6, .3, 1)
def spire(cx, cz, y0, y1, y2, r, bone, n, base_h=1.0):
    bw = bone; g.lathe([(0, y0 - .09), (r * .35, y0 - .07), (r * 1.25, y0 - .01), (r * 1.25, y0 + .015), (0, y0 + .015)], (cx, 0, cz), (0, 1, 0), GILT, bw, n)
    S_ = rev([(0, y0, r, r), (1, y1, r * .96, r * .96)], (cx, cz)); g.panes(S_, [0, .30, .82, 1], stag(n), bw, lambda c, h, q, j: ramp([.56, .92, .5][j]), lambda p, q: .92 * base_h, amp=.75, K=2, lead=.0090, bevel=.006, out=rad((cx, 0, cz)), edge=GILT, edge_r=.0105)
    g.lathe([(r * .98, y1 - .012), (r * 1.42, y1 + .010), (r * 1.36, y1 + .030), (r * 1.1, y1 + .035)], (cx, 0, cz), (0, 1, 0), GILT, bw, n); R2 = rev([(0, y1 + .03, r * 1.18, r * 1.18), (1, y2, .006, .006)], (cx, cz)); g.panes(R2, [0, .34, .68, 1], stag(max(4, n - 2)), bw, fire(0, .18), lambda p, q: .34 - .2 * (p[1] - y1) / (y2 - y1) + (q - .5) * .2, amp=.7, K=2, lead=.0080, bevel=.006, out=rad((cx, 0, cz), .3), edge=GILT, edge_r=0)
    for i in range(4):
        a = (i + .5) / 4 * 2 * PI
        for t in (.12, .36, .60): p = R2(np.array([a / (2 * PI)]), np.array([t]))[0]; dd = V3(sin(a), .55, cos(a)); g.gem(p, p + dd * .046 * (1.15 - t), .0115, GILT, bw, 4, .3, 0); g.G[-1][:, 3] = 0
        p = V3(cx + r * 1.32 * sin(a), y1 + .02, cz + r * 1.32 * cos(a)); g.gem(p, p + V3(0, .085, 0), .0145, GILT, bw, 4, .22, 0); g.G[-1][:, 3] = 0
    g.ball((cx, y2 + .006, cz), .019, GILT, bw); g.gem((cx, y2 + .012, cz), (cx, y2 + .105, cz), .020, ramp(.92), bw, 5, .33, 1.0)
spire(.205, -.300, 1.56, 1.86, 2.30, .070, 'chimney', 8); spire(-.120, kz - .01, 1.55, 1.68, 1.92, .044, 'pack', 6)
g.tube([(.135, 1.40, kz + .01), (.190, 1.42, kz), (.205, 1.48, kz - .003)], [.020, .024, .030], GILT_LO, 'pack', 6); g.tube([(.10, 1.25, kz + .02), (.235, 1.30, kz + .01), (.245, 1.52, kz)], .0120, GILT, 'pack', 5)

XF = {}
for n in ('armL', 'foreL', 'handL'): XF[n] = (V3(.27, 1.51, 0), 1.10, V3(.045, .004, 0))
for n in ('armR', 'foreR', 'handR', 'focus', 'flames'): XF[n] = (V3(-.27, 1.51, 0), 1.20, V3(-.060, .010, .004))
for n in ('head', 'hood', 'beard'): XF[n] = (V3(0, 1.60, .02), 1.13, V3(0, -.012, .012))
if __name__ == '__main__': g.save(sys.argv[1], 'pyromancer_prismglass', XF)
