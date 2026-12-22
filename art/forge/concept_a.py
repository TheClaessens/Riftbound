"""Concept A — HEARTHFORGED. Sculpted, hand-painted heroic fantasy: fat bevels, big folds, warm patina."""
import sys, numpy as np
from sdf import *
from forge import Part, rigid, chain, build, preview, hexc
import paint as pt
from paint import C, lerp, tone, finish

PI = np.pi; sin, cos = np.sin, np.cos
V = lambda *a: np.array(a, float)

BONES = [
    dict(name='root'), dict(name='hips', pivot=[0, .78, 0]), dict(name='spine', parent='hips', pivot=[0, .90, 0]), dict(name='chest', parent='spine', pivot=[0, 1.10, 0]),
    dict(name='head', parent='chest', pivot=[0, 1.45, .04]), dict(name='hood', parent='head', pivot=[-.02, 1.84, -.14]), dict(name='beard', parent='head', pivot=[0, 1.53, .20]),
    dict(name='armL', parent='chest', pivot=[.33, 1.36, 0]), dict(name='foreL', parent='armL', pivot=[.38, 1.07, .02]), dict(name='handL', parent='foreL', pivot=[.40, .82, .05]),
    dict(name='armR', parent='chest', pivot=[-.33, 1.36, 0]), dict(name='foreR', parent='armR', pivot=[-.39, 1.07, .02]), dict(name='handR', parent='foreR', pivot=[-.41, .79, .05]),
    dict(name='focus', parent='handR', pivot=[-.42, .60, .05]), dict(name='flames', parent='focus', pivot=[-.42, .72, .20]),
    dict(name='thighL', parent='hips', pivot=[.14, .76, 0]), dict(name='shinL', parent='thighL', pivot=[.15, .42, .01]), dict(name='footL', parent='shinL', pivot=[.155, .11, .0]),
    dict(name='thighR', parent='hips', pivot=[-.14, .76, 0]), dict(name='shinR', parent='thighR', pivot=[-.15, .42, .01]), dict(name='footR', parent='shinR', pivot=[-.155, .11, .0]),
    dict(name='apronF', parent='hips', pivot=[0, .90, .19]), dict(name='coatB', parent='hips', pivot=[0, .90, -.17]),
    dict(name='pack', parent='chest', pivot=[0, 1.30, -.22]), dict(name='chimney', parent='pack', pivot=[.19, 1.46, -.40]), dict(name='shard', parent='spine', pivot=[0, .93, .29]),
]

# ---------------------------------------------------------------- shape helpers
def drape(rx, rz, folds, t, lo, hi, c=(0, 0), lip=.8, gate=None, round=.006):
    """Cloth wall: elliptical radius profile rx(y), rz(y), radial folds(theta, y), hem lo(theta), top hi(theta)."""
    def f(P):
        x, y, z = P[:, 0] - c[0], P[:, 1], P[:, 2] - c[1]; th = np.arctan2(x, z)
        a, b = rx(y), rz(y); r = np.sqrt(x * x + z * z); R = a * b / np.sqrt((b * sin(th)) ** 2 + (a * cos(th)) ** 2 + 1e-9) + folds(th, y)
        d = np.abs(r - R) - t + round; e = np.maximum(lo(th) - y, y - hi(th)) + round
        if gate is not None: e = np.maximum(e, gate(th, y, r))
        return ((np.sqrt(np.maximum(d, 0) ** 2 + np.maximum(e, 0) ** 2) + np.minimum(np.maximum(d, e), 0) - round) * lip).astype(F)
    return S(f)

ramp = lambda *pts: (lambda y: np.interp(y, [p[0] for p in pts], [p[1] for p in pts]).astype(F))
tri = lambda x: np.abs((x / (2 * PI)) % 1 * 2 - 1)            # 0..1 triangle wave, 1 at x = 0
plane_y = lambda y, s=1: S(lambda P: (P[:, 1] - F(y)) * F(s))
def rivets(pts, r=.012, squash=1): return union(*[sphere(p, r) for p in pts])
def ring_pts(c, R, n, axis=(0, 1, 0), a0=0, a1=2 * PI, sx=1, sz=1):
    M = frame(axis); return [V(*c) + M @ V(R * sx * sin(a), 0, R * sz * cos(a)) for a in np.linspace(a0, a1, n, endpoint=a1 - a0 < 6.2)]
def wrinkle(f, amp, k=1, seed=0, stretch=(1, 1, 1)): return lambda P: F(amp) * (1 - np.abs(noise(P, arr(stretch) * f, seed))) ** 2 * k

# ---------------------------------------------------------------- proportion pass (pivot, scale, offset)
HEAD = ((0, 1.46, .03), .90, (0, .012, .012)); GAUNT = ((-.388, 1.115, .018), 1.24, (-.085, .012, .012)); SLR = ((-.33, 1.36, 0), 1.08, (-.055, .012, 0))
PAUL = ((-.385, 1.415, 0), 1.17, (-.060, .022, 0)); ARML = ((.33, 1.36, 0), 1.06, (.045, .010, 0)); LEG = lambda k: ((.15 * k, .4, 0), 1.0, (.022 * k, 0, 0))
def moved(p, xf): c, s, o = xf; return [round(float((p[i] - c[i]) * s + c[i] + o[i]), 4) for i in range(3)]
for b in BONES:
    n = b['name']; xf = HEAD if n in ('hood', 'beard') else GAUNT if n in ('foreR', 'handR', 'focus', 'flames') else SLR if n == 'armR' else ARML if n in ('armL', 'foreL', 'handL') else LEG(1 if n[-1] == 'L' else -1) if n[:-1] in ('thigh', 'shin', 'foot') else None
    if xf: b['pivot'] = moved(b['pivot'], xf)

parts = []
XF = {}
add = lambda *a, **k: parts.append(Part(*a, **k))

# ================================================================ legs
def boot():
    foot = ellipsoid((.155, .085, .03), (.098, .10, .165)).su(ellipsoid((.155, .075, .15), (.108, .085, .115)), .05)
    shaft = cone((.153, .12, -.01), (.150, .34, 0), .088, .108)
    b = foot.su(shaft, .06).disp(lambda P: .009 * sin(P[:, 1] * 95 + P[:, 2] * 30 + noise(P, 9) * 2.4) * step(.10, .17, P[:, 1]) * (1 - step(.23, .32, P[:, 1])))
    b = b & plane_y(.03, -1)
    ol = lambda g: S(lambda P: (np.maximum(np.minimum(np.hypot((P[:, 0] - .155) / (.112 + g), (P[:, 2] - .145) / (.125 + g)) - 1, np.maximum(np.hypot((P[:, 0] - .155) / (.100 + g), (P[:, 2] - .02) / (.165 + g)) - 1, P[:, 2] - .145)) * .1, 0) + np.minimum(np.minimum(np.hypot((P[:, 0] - .155) / (.112 + g), (P[:, 2] - .145) / (.125 + g)) - 1, np.hypot((P[:, 0] - .155) / (.100 + g), (P[:, 2] - .02) / (.165 + g)) - 1), 0) * .1).astype(F))
    sole = S(lambda P: np.maximum(ol(.006)(P), np.abs(P[:, 1] - .021) - .021 + .012 * step(.03, .0, np.abs(P[:, 2] - .03)) * (P[:, 1] < .02)))
    toe = (foot.grow(.012) & S(lambda P: (.175 - P[:, 2] + .25 * np.abs(P[:, 0] - .155) ** 1.0 * .6) * .8) & plane_y(.03, -1))
    toe = toe | rivets([(.155 + .085 * sin(a), .105 + .0 * a, .185 + .02 * cos(a)) for a in (-1.0, 1.0)], .012)
    cuff = lathe([(.095, .30), (.128, .29), (.146, .345), (.150, .385), (.128, .395), (.100, .37)], c=(.15, 0, 0), round=.008).disp(lambda P: .006 * sin(np.arctan2(P[:, 0] - .15, P[:, 2]) * 5 + 1))
    strap = torus((.153, .175, .012), .106, .016, axis=(0, 1, .28), sq=.62); buck = box((.155, .165, .122), (.030, .026, .012), .007, rot=(-.28, 0, 0)) - box((.155, .165, .13), (.016, .013, .02), .004, rot=(-.28, 0, 0))
    return [(b, 'boot'), (sole, 'sole'), (toe, 'iron'), (cuff, 'bootcuff'), (strap, 'strap'), (buck, 'bronze')]

def leg():
    t = cone((.135, .84, 0), (.148, .46, .012), .135, .118).su(ellipsoid((.150, .435, .005), (.128, .095, .128)), .05)
    t = t.disp(lambda P: .014 * sin(P[:, 1] * 60 + 3 * sin(np.arctan2(P[:, 0] - .14, P[:, 2]) * 2 + 1) + noise(P, 7) * 2) * step(.70, .48, P[:, 1]) + .007 * noise(P, 14, 3))
    knee = (ellipsoid((.150, .455, .085), (.085, .092, .065)) | torus((.150, .455, .105), .066, .012, axis=(0, .1, 1))) | rivets([(.150, .455, .152)], .017)
    kst = torus((.150, .445, .005), .131, .013, axis=(0, 1, -.1), sq=.6)
    return [(t, 'trouser'), (knee, 'bronze'), (kst, 'strap')]

for s, k in (('L', 1), ('R', -1)):
    fx = (lambda S_: S_) if k == 1 else (lambda S_: S_.flipx())
    lo, hi = ((.02, 0, -.16), (.30, .42, .30)); lo2, hi2 = ((-.02, .33, -.17), (.31, .92, .18))
    mx = lambda a, b: ((a, b) if k == 1 else ((-b[0], a[1], a[2]), (-a[0], b[1], b[2])))
    add('boot' + s, [(fx(a), m) for a, m in boot()], *mx(lo, hi), weights=chain(['foot' + s, 'shin' + s], [(.155 * k, .13, 0), (.155 * k, .42, 0)], .05), tris=1500, texel=1.0)
    add('leg' + s, [(fx(a), m) for a, m in leg()], *mx(lo2, hi2), weights=chain(['shin' + s, 'thigh' + s], [(.15 * k, .42, 0), (.14 * k, .76, 0)], .055), tris=900, texel=.8)

# ================================================================ torso, coat, apron
torso = ellipsoid((0, 1.24, -.005), (.345, .27, .245)).su(ellipsoid((0, 1.02, .03), (.292, .23, .238)), .12).su(ellipsoid((0, .86, 0), (.27, .15, .215)), .08)
torso = torso.disp(lambda P: .010 * sin(P[:, 1] * 46 + 5 * np.abs(P[:, 0]) * 6 + noise(P, 6) * 2.5) * step(1.24, 1.0, P[:, 1]) + .006 * noise(P, 10, 2))
buttons = rivets([(.165 - .02 * i, 1.32 - .1 * i, .232 + .012 * i) for i in range(3)], .02)
def torsoW(P):
    t1 = step(.86, .97, P[:, 1]); t2 = step(1.02, 1.17, P[:, 1]); return {'hips': 1 - t1, 'spine': t1 * (1 - t2), 'chest': t1 * t2}
add('torso', [(torso, 'coat')], (-.38, .70, -.28), (.38, 1.52, .30), torsoW, tris=1300, texel=.55)

def folds_skirt(th, y):
    k = step(.92, .46, y); return k * (.030 * sin(th * 8 + 1.2 * sin(th * 3)) + .012 * sin(th * 17 + 2)) + .012 * k * k
skirt = drape(ramp((.40, .385), (.62, .335), (.92, .272)), ramp((.40, .315), (.62, .275), (.92, .222)), folds_skirt, .017,
              lo=lambda th: .395 + .028 * sin(th * 5 + .7) + .020 * sin(th * 11) + .05 * (np.abs(th) < 1.2), hi=lambda th: .95 + 0 * th, gate=lambda th, y, r: (0.62 - np.abs(th)) * r, lip=.75)
vent = S(lambda P: np.where(P[:, 2] < 0, np.abs(P[:, 0] - .02 * sin(P[:, 1] * 9)) - .012 - .05 * step(.70, .40, P[:, 1]), 1).astype(F)) & plane_y(.72)
trim = skirt.grow(.007) & S(lambda P: (P[:, 1] - (.455 + .028 * sin(np.arctan2(P[:, 0], P[:, 2]) * 5 + .7) + .020 * sin(np.arctan2(P[:, 0], P[:, 2]) * 11))).astype(F))
def skirtW(P):
    d = step(.90, .60, P[:, 1]); b = step(.04, -.14, P[:, 2]); s = (1 - b) * d * .55
    L_ = step(0, .1, P[:, 0]); return {'coatB': b * step(.94, .80, P[:, 1]), 'hips': 1 - b * step(.94, .80, P[:, 1]) - s, 'thighL': s * L_, 'thighR': s * (1 - L_)}
add('skirt', [(skirt.ss(vent, .02), 'coat'), (trim.ss(vent, .02), 'coathem')], (-.47, .33, -.40), (.47, .97, .36), skirtW, tris=2600, texel=.75, h=.005)

# leather apron: bib + split front, stitched border, scorched hem
def ap_u(P): return P[:, 0], P[:, 1]
def ap_half(y): return np.interp(y, [.42, .60, .88, 1.0, 1.10, 1.36], [.245, .245, .225, .215, .19, .135]).astype(F)
def ap_surface(P):
    x, y, z = P.T; a = np.interp(y, [.42, .62, .9, 1.0, 1.2, 1.36], [.43, .37, .315, .322, .375, .34]); b = np.interp(y, [.42, .62, .9, .98, 1.08, 1.2, 1.36], [.335, .298, .252, .287, .288, .272, .222])
    fold = .020 * sin(x * 24 + 1.0) * step(.86, .50, y) + .006 * noise(P, 8, 4)
    return z - (b * np.sqrt(np.maximum(1 - (x / a) ** 2, .02)) + fold)
def ap_edge(P):
    x, y, _ = P.T; hem = .435 + .022 * sin(x * 21) + .016 * sin(x * 47 + 1) + .045 * step(.03, 0, np.abs(x - .06)) + .03 * step(.025, 0, np.abs(x + .13))
    return np.maximum(np.abs(x) - ap_half(y), np.maximum(hem - y, y - 1.37 + .35 * x * x))
def apron_f(g=0.0, t=.012, o=0.0):
    def f(P):
        d = np.abs(ap_surface(P) - o) - t + .005; e = ap_edge(P) - g + .005
        return ((np.sqrt(np.maximum(d, 0) ** 2 + np.maximum(e, 0) ** 2) + np.minimum(np.maximum(d, e), 0) - .005) * .72).astype(F)
    return S(f)
border = S(lambda P: (np.maximum(np.abs(ap_surface(P) - .004) - .0165, np.abs(ap_edge(P) + .016) - .016) * .72).astype(F))
stitch = S(lambda P: (np.maximum(np.maximum(np.abs(ap_surface(P) - .011) - .0165, np.abs(ap_edge(P) + .042) - .0035), np.abs(((P[:, 0] + P[:, 1]) * 28) % 1 - .5) / 28 - .011) * .7).astype(F))
pocket = S(lambda P: (np.maximum(np.abs(ap_surface(P) - .010) - .020, np.maximum(np.abs(P[:, 0] - .115) - .062 - .02 * (P[:, 1] - .68), np.maximum(.605 - P[:, 1], P[:, 1] - .735))) * .7).astype(F))
flap = S(lambda P: (np.maximum(np.abs(ap_surface(P) - .018) - .022, np.maximum(np.abs(P[:, 0] - .115) - .070, np.maximum(.690 + .5 * np.abs(P[:, 0] - .115) * -.35 - P[:, 1], P[:, 1] - .742))) * .7).astype(F))
straps = union(*[tube([(s * .115, 1.33, .222), (s * .15, 1.42, .165), (s * .17, 1.48, .05), (s * .16, 1.44, -.12)], .017, flat=2.0, out=lambda p: p - V(0, 1.2, 0)) for s in (1, -1)])
strapb = rivets([(s * .112, 1.315, .243) for s in (1, -1)], .024)
def apronW(P):
    t0 = step(.94, .82, P[:, 1]); t2 = step(1.0, 1.14, P[:, 1]); m = 1 - t0; return {'apronF': t0, 'spine': m * (1 - t2), 'chest': m * t2}
add('apron', [(apron_f(), 'apron'), (border, 'apronrim'), (stitch, 'thread'), (pocket, 'apronrim'), (flap, 'apron'), (straps, 'apronrim'), (strapb, 'bronze')], (-.30, .40, -.16), (.30, 1.52, .36), apronW, tris=2000, texel=1.05, h=.0042)

# belt, Crownshard buckle, pouches, forge hammer, key ring
def belt_f(y0, hh, g, t=.014):
    def f(P):
        x, y, z = P.T; yy = y - y0 - .03 * z; r = np.hypot(x / (.293 + g), (z - .018) / (.258 + g)); d = np.maximum(np.abs((r - 1) * .27) - t, np.abs(yy) - hh)
        return (np.where(d > 0, d, d) * .85).astype(F)
    return S(f).grow(-.0) 
belt = belt_f(.915, .046, .010).grow(.004); beltr = (belt_f(.915, .056, .008, .012) - belt_f(.915, .040, .02, .05)).grow(.003)
CROWN = np.array([[-.095, -.055], [.095, -.055], [.115, .05], [.058, .012], [0, .105], [-.058, .012], [-.115, .05]])
bz = .302
plate = extrude(CROWN, .016, (0, .925, bz), round=.008); plate2 = extrude(CROWN * .72 + [0, -.004], .020, (0, .925, bz + .006), round=.004)
gemS = S(lambda P: ((np.abs(P[:, 0]) * .80 + np.abs(P[:, 1] - .932) * .62 + np.abs(P[:, 2] - bz - .018) * .9) - .040) * .9)
gset = torus((0, .932, bz + .018), .046, .009, axis=(0, 0, 1)); gpts = rivets([(.105, .968, bz + .01), (-.105, .968, bz + .01), (0, 1.02, bz + .01)], .015)
add('buckle', [(plate, 'bronze'), (plate2, 'iron'), (gset, 'bronzehi'), (gemS, 'gem'), (gpts, 'bronzehi')], (-.14, .85, .26), (.14, 1.06, .37), rigid('shard'), tris=900, texel=1.8, h=.0028)
pouch = lambda x, z, a, s=1.0: (box((x, .845, z), (.052 * s, .062 * s, .038 * s), .024, rot=(0, a, 0)), box((x + sin(a) * .012, .875, z + cos(a) * .012), (.056 * s, .034 * s, .040 * s), .014, rot=(0, a, 0)), sphere((x + sin(a) * .058, .853, z + cos(a) * .058), .012))
p1, p2 = pouch(-.245, .160, -.95), pouch(-.305, .02, -1.55, 1.15)
hx, hz = .345, .02
haft = cone((hx, .93, hz), (hx + .035, .565, hz + .04), .019, .021); hb = V(hx, .965, hz)
hhead = box(hb, (.048, .048, .088), .012).su(box(hb + V(0, 0, .085), (.058, .058, .020), .010), .012) | (box(hb + V(0, 0, -.095), (.045, .020, .04), .010))
hband = box(hb, (.053, .053, .022), .006); loop = torus((hx + .005, .885, hz + .01), .034, .012, axis=(.1, 1, .1), sq=.5) ; hgrip = torus((hx + .030, .615, hz + .034), .022, .010, axis=(.1, 1, .1), sq=.35)
add('belt', [(belt, 'strap'), (beltr, 'bronze'), (p1[0], 'boot'), (p1[1], 'apron'), (p1[2], 'bronzehi'), (p2[0], 'boot'), (p2[1], 'apron'), (p2[2], 'bronzehi'), (haft, 'wood'), (hhead, 'iron'), (hband, 'bronzehi'), (loop, 'strap'), (hgrip, 'strap')],
    (-.40, .53, -.30), (.44, 1.05, .32), lambda P: {'spine': step(.86, .90, P[:, 1]) * (np.abs(P[:, 0]) < .33), 'hips': 1 - step(.86, .90, P[:, 1]) * (np.abs(P[:, 0]) < .33)}, tris=2300, texel=1.0, h=.0042)

# ================================================================ head
face = ellipsoid((0, 1.635, .055), (.160, .185, .165)).su(ellipsoid((0, 1.70, .165), (.125, .035, .055)), .04)
face = face.su(ellipsoid((.088, 1.605, .165), (.052, .045, .048)).mirror(), .03).su(cone((0, 1.690, .205), (0, 1.615, .262), .024, .036), .025).su(ellipsoid((0, 1.602, .270), (.046, .040, .044)), .02)
face = face.su(ellipsoid((.036, 1.594, .247), (.026, .023, .028)).mirror(), .014).ss(ellipsoid((.075, 1.662, .215), (.045, .028, .035)).mirror(), .02)
face = face.disp(lambda P: -.004 * step(.015, 0, np.abs(P[:, 1] - 1.742 - .01 * sin(P[:, 0] * 30))) + .0015 * noise(P, 60, 1))
gog = [(.077 * k, 1.672, .232) for k in (1, -1)]; gax = [(.30 * k, .02, 1) for k in (1, -1)]
rims = union(*[torus(g, .057, .017, axis=a, sq=.55) | torus(V(*g) + V(*a) * .012, .050, .010, axis=a) for g, a in zip(gog, gax)]); barrel = union(*[cyl(V(*g) - V(*a) * .05, V(*g) + V(*a) * .004, .058, .006) for g, a in zip(gog, gax)])
lens = union(*[ellipsoid(V(*g) + V(*a) * .004, (.048, .018, .048), rot=frame(a)) for g, a in zip(gog, gax)]); bridge = tube([(-.03, 1.678, .252), (0, 1.688, .262), (.03, 1.678, .252)], .012)
gstrap = S(lambda P: (np.maximum(np.abs(np.hypot(P[:, 0] / .178, (P[:, 2] - .045) / .19) - 1) * .17 - .010, np.abs(P[:, 1] - 1.678 - .03 * (P[:, 2] - .1)) - .022) * .85).astype(F)) & S(lambda P: np.abs(P[:, 0]) * -1 + .11)
gscrew = rivets([(s * (.077 + .06), 1.672, .213) for s in (1, -1)], .012)
brow = Locks([[(s * .018, 1.722, .245, .018), (s * .060, 1.752, .262, .030), (s * .112, 1.758, .238, .026), (s * .160, 1.728, .205, .008)] for s in (1, -1)] +
             [[(s * .045, 1.738, .258, .018), (s * .085, 1.774, .268, .020), (s * .128, 1.790, .240, .005)] for s in (1, -1)], flat=1.25, ridges=5, amp=.35, k=.012, out=lambda p: (0, .4, 1))
headW = lambda P: {'head': np.ones(len(P), F)}
add('face', [(face, 'skin'), (barrel, 'strap'), (rims, 'bronzehi'), (lens, 'lens'), (bridge, 'bronzehi'), (gstrap, 'strap'), (gscrew, 'bronze'), (brow, 'hair')], (-.20, 1.44, -.10), (.20, 1.83, .34), headW, tris=2300, texel=1.9, h=.0032)

# hood: heavy wool cowl with rolled brim, crumpled crown, long liripipe with a bronze ferrule
hc = V(0, 1.665, .005)
hood_out = ellipsoid(hc, (.246, .238, .252)).su(ellipsoid((0, 1.79, -.085), (.155, .12, .16)), .10).su(ellipsoid((0, 1.80, .115), (.135, .075, .165)), .09).su(ellipsoid((0, 1.50, -.03), (.215, .12, .20)), .09)
lir = tube([(0, 1.79, -.06, .130), (-.01, 1.865, -.185, .102), (-.06, 1.868, -.305, .078), (-.155, 1.775, -.400, .062), (-.235, 1.63, -.435, .049), (-.275, 1.49, -.415, .038), (-.300, 1.39, -.375, .034)], n=10)
crump = lambda P: .012 * sin((P[:, 1] * 52 - P[:, 2] * 30) + 2.2 * noise(P, 8, 4)) * step(1.70, 1.86, P[:, 1] - .6 * P[:, 2] * .3) + .008 * noise(P, 11, 6)
hood_solid = hood_out.su(lir, .06).disp(crump)
opening = ellipsoid((0, 1.630, .265), (.192, .182, .235)).su(ellipsoid((0, 1.47, .26), (.21, .13, .22)), .08)
hood = hood_solid.ss(hood_out.grow(-.026), .012).ss(opening, .02)
def brim_f(P):
    a, b = hood_out(P), opening(P); q = np.hypot(np.minimum(a + .008, 1), b + .004) ; return (q - .031 - .004 * sin(np.arctan2(P[:, 0], P[:, 1] - 1.62) * 14)) * .8
brim = S(brim_f) & plane_y(1.49, -1)
fer = lathe([(0, -.03), (.046, -.03), (.050, -.012), (.043, 0), (.050, .014), (.045, .032), (0, .032)], c=(-.300, 1.375, -.372), axis=(.10, .95, -.20)); drop = ellipsoid((-.306, 1.315, -.358), (.030, .044, .030)).su(cone((-.306, 1.30, -.358), (-.310, 1.232, -.348), .022, .004), .02)
def hoodW(P):
    t = step(1.80, 1.90, P[:, 1] - (P[:, 2] + .10) * .9) * step(-.10, -.20, P[:, 2]); t = np.maximum(t, step(-.24, -.29, P[:, 2])); return {'hood': t, 'head': 1 - t}
add('hood', [(hood, 'hood'), (brim, 'hoodrim'), (fer, 'bronzehi'), (drop, 'gemdull')], (-.38, 1.20, -.50), (.27, 2.02, .30), hoodW, tris=2900, texel=1.15, h=.0045)

# mantle: dagged shoulder cape with a stitched flame border
ND = 15
def dag(th): return .062 * tri(th * ND) ** .8
def m_fold(th, y): return .013 * sin(th * ND) * step(1.50, 1.28, y) + .006 * sin(th * 7 + 1)
m_lo = lambda th: 1.285 - dag(th) + .035 * np.abs(sin(th)) ** 2 - .02 * (cos(th) < 0) * np.abs(cos(th)); 
mrx, mrz = ramp((1.18, .475), (1.30, .440), (1.40, .355), (1.47, .255), (1.54, .175)), ramp((1.18, .335), (1.30, .315), (1.40, .262), (1.47, .205), (1.54, .165))
mantle = drape(mrx, mrz, m_fold, .015, m_lo, lambda th: 1.54 + 0 * th, lip=.62)
def border_m(o, w, g): return S(lambda P: (np.maximum(mantle.grow(g)(P), np.abs(P[:, 1] - m_lo(np.arctan2(P[:, 0], P[:, 2])) - o) * .55 - w)).astype(F))
mtrim = border_m(.030, .0075, .005); mtrim2 = border_m(.0, .006, .004)
def mantW(P):
    y = step(1.45, 1.30, P[:, 1]); a = np.clip((np.abs(P[:, 0]) - .26) / .16, 0, 1) * y * .55; L_ = P[:, 0] > 0; return {'chest': 1 - a, 'armL': a * L_, 'armR': a * ~L_}
bclear = cone((0, 1.40, .28), (0, 1.12, .36), .185, .105)
add('mantle', [(mantle - bclear, 'hood'), (mtrim - bclear, 'gold'), (mtrim2 - bclear, 'hoodrim')], (-.52, 1.17, -.38), (.52, 1.56, .38), mantW, tris=2400, texel=1.0, h=.0045)

# beard: a base mass under 30 flowing locks, a bronze cuff, a flared singed tuft
rng = np.random.default_rng(4); chains = []
fwd = lambda p: V(p[0] * .9, .15, 1)
for i, a in enumerate(np.linspace(-1.35, 1.35, 13)):           # outer curtain from the jaw line
    x0 = .150 * sin(a); z0 = .115 + .085 * cos(a); L_ = .40 - .13 * abs(a) + rng.uniform(-.02, .02); x1 = x0 * .95
    chains.append([(x0, 1.575, z0, .030), (x0 * 1.18, 1.50, z0 + .055, .046), (x1 * 1.12, 1.50 - L_ * .45, z0 + .105 + .01 * rng.uniform(-1, 1), .044), (x1 * .62 + rng.uniform(-.012, .012), 1.50 - L_ * .82, z0 + .115, .030), (x1 * .40 + rng.uniform(-.02, .02), 1.50 - L_, z0 + .125, .007)])
for i, x in enumerate(np.linspace(-.075, .075, 6)):              # front layer
    L_ = .27 - 1.0 * abs(x) + rng.uniform(-.015, .015); chains.append([(x * .8, 1.545, .235, .026), (x * 1.2, 1.48, .290, .040), (x * 1.0, 1.48 - L_ * .55, .325, .038), (x * .5, 1.48 - L_, .335, .012)])
for i, (x, z, L_, sw) in enumerate(((-.105, .245, .30, .05), (.098, .25, .27, -.05), (-.045, .30, .335, -.035), (.050, .30, .32, .04), (0, .315, .30, .02))):   # top strands with an S-curve
    chains.append([(x * .9, 1.545, z - .02, .020), (x * 1.1 + sw * .5, 1.47, z + .035, .033), (x - sw * .35, 1.545 - L_ * .55, z + .055, .032), (x * .75 + sw * .45, 1.545 - L_ * .85, z + .055, .022), (x * .55 - sw * .2, 1.545 - L_, z + .06, .005)])
beard = Locks(chains, flat=1.3, ridges=5, amp=.62, k=.008, out=fwd)
bmass = ellipsoid((0, 1.44, .185), (.150, .150, .110)).su(cone((0, 1.40, .235), (0, 1.20, .270), .095, .045), .05)
must = Locks([[(s * .012, 1.572, .292, .024), (s * .060, 1.560, .305, .040), (s * .125, 1.520, .275, .036), (s * .185, 1.495, .225, .024), (s * .222, 1.525, .195, .013), (s * .215, 1.553, .195, .004)] for s in (1, -1)] +
             [[(s * .014, 1.560, .302, .020), (s * .055, 1.532, .322, .030), (s * .095, 1.478, .315, .022), (s * .120, 1.435, .300, .005)] for s in (1, -1)], flat=1.3, ridges=6, amp=.45, k=.014, out=lambda p: (p[0], .3, 1))
cuffb = lathe([(0, -.036), (.058, -.036), (.064, -.020), (.054, -.010), (.054, .010), (.064, .020), (.058, .036), (0, .036)], c=(0, 1.170, .320), axis=(0, 1, .10), round=.002); cuffg = rivets([(0, 1.170, .380), (.052, 1.17, .345), (-.052, 1.17, .345)], .012)
tuft = Locks([[(x * .3, 1.155, .318, .030), (x * .9, 1.095, .325 + .015 * cos(j), .034), (x * 1.5, 1.035, .325, .022), (x * 1.9 + .012 * sin(j * 2), .985 - .02 * cos(j * 3), .330 + .01 * sin(j), .004)] for j, x in enumerate((-.038, -.02, 0, .02, .038))], flat=1.2, ridges=5, amp=.42, k=.012, out=fwd)
def beardW(P):
    t = step(1.57, 1.47, P[:, 1]) * step(.10, .20, P[:, 2]); return {'beard': t, 'head': 1 - t}
add('beard', [(beard.su(bmass, .012), 'hair'), (tuft, 'hair'), (cuffb, 'bronze'), (cuffg, 'gem')], (-.27, .95, .02), (.27, 1.62, .42), beardW, tris=3400, texel=1.45, h=.0038)
add('must', [(must, 'hair')], (-.26, 1.40, .14), (.26, 1.63, .37), lambda P: {'head': np.full(len(P), .6, F), 'beard': np.full(len(P), .4, F)}, tris=900, texel=1.6, h=.0034)

# ================================================================ left arm: rolled sleeve, leather pad, linen wraps, open hand
def sleeve(k): 
    s = cone((.335, 1.375, 0), (.378, 1.115, .015), .118, .104).disp(lambda P: .011 * sin(P[:, 1] * 62 + P[:, 2] * 34 + 2.6 * noise(P, 7, 2)) + .006 * noise(P, 13, 5))
    roll = torus((.381, 1.100, .018), .092, .030, axis=(.16, -1, .06), sq=.8).disp(lambda P: .005 * sin(np.arctan2(P[:, 0] - .38, P[:, 2]) * 6)); return s, roll
sl, ro = sleeve(1)
fore = ellipsoid((.388, 1.03, .025), (.075, .115, .076)).su(cone((.388, 1.03, .025), (.402, .835, .05), .066, .050), .05)
wr = tube([(.402 + .0585 * cos(a) * (1 + .22 * (1 - q)), .835 + .125 * q, .048 + .0585 * sin(a) * (1 + .22 * (1 - q)) - .012 * q, .0155) for q, a in zip(np.linspace(0, 1, 34), np.linspace(0, 8.6 * PI, 34))], n=3, flat=1.35, out=lambda p: p - V(.40, p[1], .045))
ww = cone((.390, .97, .032), (.402, .835, .05), .060, .054)
def hand(o, sp=1.0, curl=(.55, .7), r=.0215):
    """Relaxed left hand hanging from the wrist: palm, four fingers in two joints, thumb."""
    o = V(*o); palm = box(o + V(.004, -.060, .012), (.030, .052, .046), .022, rot=(-.10, 0, .05)).su(ellipsoid(o + V(-.004, -.030, .008), (.036, .045, .046)), .02); ch = []
    for i, z in enumerate((.050, .020, -.010, -.038)):
        b = o + V(.004, -.100 + abs(i - 1.2) * .006, z + .010); a1 = curl[0] + .08 * i; d1 = V(-sin(a1), -cos(a1), .10 - .06 * i); m = b + d1 * .050 * sp; a2 = a1 + curl[1]; d2 = V(-sin(a2), -cos(a2), .05 - .05 * i)
        ch.append([(*b, r), (*(b * .5 + m * .5), r * .98), (*m, r * 1.02), (*(m + d2 * .028 * sp), r * .92), (*(m + d2 * .050 * sp), r * .72)])
    ch.append([(*(o + V(-.012, -.028, .042)), r * 1.1), (*(o + V(-.032, -.058, .070)), r * 1.08), (*(o + V(-.050, -.092, .078)), r * .95), (*(o + V(-.060, -.114, .076)), r * .7)])
    return palm.su(Locks(ch, k=.006, n=5), .010)
hL = hand((.404, .825, .052)); glove = (hL.grow(.006) & S(lambda P: (.755 - P[:, 1]))) ; gcuff = torus((.403, .822, .050), .050, .016, axis=(0, 1, .05), sq=.6)
padL = union(*[ellipsoid((.352 + .022 * i, 1.405 - .052 * i, 0), (.152 - .008 * i, .085, .150 - .004 * i), rot=(0, 0, -.42 - .12 * i)).ss(ellipsoid((.335 + .022 * i, 1.370 - .052 * i, 0), (.150, .085, .16), rot=(0, 0, -.42 - .12 * i)), .008) for i in range(3)])
padr = rivets([V(.352 + .022 * i, 1.405 - .052 * i, 0) + rotmat(0, 0, -.42 - .12 * i) @ V(.10, .052, .105 * s) for i in range(3) for s in (1, -1)], .0135)
aW = lambda s, k: chain(['hand' + s, 'fore' + s, 'arm' + s], [(.402 * k, .825, .05), (.385 * k, 1.075, .02), (.335 * k, 1.36, 0)], .035)
add('armL', [(sl, 'coat'), (ro, 'coathem'), (fore, 'skin'), (wr, 'linen'), (ww, 'linen')], (.20, .81, -.14), (.53, 1.52, .16), aW('L', 1), tris=2000, texel=1.05, h=.0042)
add('padL', [(padL, 'apron'), (padr, 'bronzehi')], (.17, 1.22, -.18), (.56, 1.53, .18), rigid('armL'), tris=900, texel=1.0, h=.0045)
add('handL', [(hL, 'skin'), (glove, 'strap'), (gcuff, 'strap')], (.29, .64, -.03), (.48, .86, .17), rigid('handL'), tris=1300, texel=1.5, h=.0032)

# ================================================================ right arm: the BRAZIER-GAUNTLET
sR, _ = sleeve(1); add('armR', [(sR.flipx(), 'coat')], (-.53, 1.05, -.16), (-.18, 1.52, .16), rigid('armR'), tris=500, texel=.6)
# pauldron: three overlapping bronze lames under a crowned dome
pc = V(-.385, 1.415, 0); lam = []
Rz = rotmat(0, 0, .38)
def dome(c, r, cut, t=.016): return ellipsoid(c, r, rot=Rz).ss(ellipsoid(V(*c) + V(.012, -.030, 0), V(*r) - t, rot=Rz), .006) & S(lambda P: -((P - arr(c)) @ arr(Rz[:, 1])) + F(cut))
d0 = dome(pc, (.215, .165, .205), -.005); d1 = dome(pc + V(-.030, -.055, 0), (.205, .145, .198), -.012); d2 = dome(pc + V(-.052, -.108, 0), (.188, .130, .184), -.012)
erim = lambda c, r, cut: S(lambda P: np.hypot(ellipsoid(c, r, rot=Rz)(P), ((P - arr(c)) @ arr(Rz[:, 1])) - F(cut)) - F(.0125))
r0, r1, r2 = erim(pc, (.215, .165, .205), -.002), erim(pc + V(-.030, -.055, 0), (.205, .145, .198), -.010), erim(pc + V(-.052, -.108, 0), (.188, .130, .184), -.010)
crest = union(*[cone(pc + Rz @ V(.175 * sin(a) * .55, .130, .165 * cos(a) * .55), pc + Rz @ V(.175 * sin(a) * (.95), .085 + .02, .165 * cos(a) * .95), .010, .016) for a in np.linspace(-PI * .85, PI * .85, 9)])
boss = ellipsoid(pc + Rz @ V(0, .160, 0), (.055, .030, .055), rot=Rz); bgem = ellipsoid(pc + Rz @ V(0, .180, 0), (.030, .022, .030), rot=Rz); bring = torus(pc + Rz @ V(0, .168, 0), .042, .010, axis=Rz[:, 1])
prv = rivets([pc + V(-.030 * j, -.055 * j, 0) + Rz @ V((.209 - .008 * j) * sin(a), .028 - .012 * j, (.199 - .006 * j) * cos(a)) for j in range(3) for a in np.linspace(-2.2, 2.2, 7) - PI / 2 * 1.0], .0125)
add('pauldron', [(d0, 'bronze'), (d1, 'iron'), (d2, 'bronze'), (r0, 'bronzehi'), (r1, 'bronzehi'), (r2, 'bronzehi'), (crest, 'bronzehi'), (boss, 'iron'), (bring, 'bronzehi'), (bgem, 'gem'), (prv, 'bronzehi')], (-.66, 1.14, -.26), (-.13, 1.64, .26), rigid('armR'), tris=2800, texel=1.2, h=.0045)
# bracer: iron drum with arched coal windows between bronze hoops, exhaust stubs at the elbow
A0, A1 = V(-.388, 1.115, .018), V(-.410, .800, .048); ax = (A1 - A0) / np.linalg.norm(A1 - A0); Mb = frame(-ax); Lb = np.linalg.norm(A1 - A0)
drum_r = lambda q: np.interp(q, [0, .10, .22, .315], [.118, .138, .165, .176]).astype(F)
def bcoord(P): q = P - arr(A0); y = q @ arr(ax); e = q - y[:, None] * arr(ax); return y, np.sqrt((e * e).sum(1)), np.arctan2(e @ arr(Mb[:, 0]), e @ arr(Mb[:, 2]))
drum = S(lambda P: (lambda y, r, th: np.maximum(r - drum_r(y), np.abs(y - Lb / 2) - Lb / 2 + .012) * .92)(*bcoord(P)))
NW = 6
def win(P):
    y, r, th = bcoord(P); a = ((th / (2 * PI) * NW + .5) % 1 - .5) / NW * 2 * PI; u = a * drum_r(y); h = y - .165
    arch = np.where(h < -.030, np.hypot(u, h + .030) - .046, np.maximum(np.abs(u) - .046, h - .070)); return np.maximum(arch, .5 * (drum_r(y) - .045 - r)).astype(F)
Win = S(win); frame_w = S(lambda P: (lambda y, r, th: np.maximum(np.maximum(Win.grow(.014)(P), -win(P)), np.abs(r - drum_r(y)) - .011) * .85)(*bcoord(P)))
coal = S(lambda P: (lambda y, r, th: np.maximum(r - drum_r(y) + .034, np.abs(y - .165) - .10))(*bcoord(P))).disp(lambda P: .022 * cells(P, 26, 3)[0] - .008, .7)
bars = S(lambda P: (lambda y, r, th: np.maximum(np.minimum(np.hypot(y - .150, r - drum_r(y) + .004), np.hypot(y - .195, r - drum_r(y) + .004)) - .0085, Win.grow(.004)(P)))(*bcoord(P)))
def hoop(q, w, g=.012): return S(lambda P: (lambda y, r, th: (np.hypot(np.maximum(np.abs(y - q) - w, 0), r - drum_r(y) - g * .4) - g) * .95)(*bcoord(P)))
hoops = hoop(.020, .012, .015) | hoop(.075, .004, .010) | hoop(.258, .004, .010) | hoop(.300, .014, .018)
def bpt(y, th, g=0): r = float(drum_r(y)) + g; return A0 + ax * y + Mb[:, 0] * r * sin(th) + Mb[:, 2] * r * cos(th)
hrv = rivets([bpt(.300, a, .016) for a in np.arange(12) / 12 * 2 * PI] + [bpt(.020, a, .012) for a in np.arange(9) / 9 * 2 * PI], .0115)
stub = lambda th: (cyl(bpt(.045, th, -.02), bpt(-.075, th, .075), .026, .005, .032), torus(bpt(-.070, th, .071), .031, .008, axis=bpt(-.075, th, .075) - bpt(.045, th, -.02)), cyl(bpt(-.05, th, .060), bpt(-.078, th, .0775), .023, .002))
st = [stub(th) for th in (PI * .72, PI, PI * 1.28)]
add('bracer', [(drum - Win, 'iron'), (frame_w, 'bronze'), (coal, 'coal'), (bars, 'iron'), (hoops, 'bronze'), (hrv, 'bronzehi'), *[(a, 'bronze') for a, _, _ in st], *[(b, 'bronzehi') for _, b, _ in st], *[(c, 'coal') for _, _, c in st]],
    (-.64, .76, -.24), (-.20, 1.24, .26), rigid('foreR'), tris=4200, texel=1.5, h=.0038)
# fist: iron hand with bronze knuckle plates, glowing palm core
fc = V(-.418, .665, .060); 
fist = box(fc + V(0, .020, .002), (.126, .098, .108), .045).su(cyl((-.411, .80, .048), (-.414, .72, .052), .098, .02), .03)
plates, under, kn, kn2 = [], [], [], []
def seg(a, b, w, d, r=.012, taper=None):
    a, b = V(*a), V(*b); return box((a + b) / 2, (w, np.linalg.norm(b - a) / 2 + .004, d), r, rot=frame(b - a, (0, 0, 1)), taper=taper)
for i, x in enumerate((.096, .032, -.032, -.096)):
    j = abs(i - 1.5) * .008; b = fc + V(x, .050, .118 - j); m = fc + V(x * 1.05, -.052, .170 - j); m2 = fc + V(x * 1.05, -.122, .128 - j); t = fc + V(x, -.128, .035)
    plates += [seg(b + V(0, -.018, .012), m + V(0, .010, 0), .0285, .030), seg(m + V(0, -.012, -.004), m2 + V(0, .006, .004), .0275, .029), seg(m2 + V(0, -.004, -.022), t, .026, .026)]
    under += [[(*b, .026), (*m, .025), (*m2, .025), (*t, .022)]]
    kn.append(ellipsoid(fc + V(x, .074, .128 - j), (.035, .040, .034)).su(cone(fc + V(x, .070, .150 - j), fc + V(x, .062, .182 - j), .020, .006), .012)); kn2.append(seg(m + V(0, .016, .006), m + V(0, -.018, .000), .0315, .033, .010))
fingers = union(*plates); undersk = Locks(under, n=4)
thumb = Locks([[(*(fc + V(.110, .030, .030)), .042), (*(fc + V(.146, -.015, .070)), .040), (*(fc + V(.118, -.062, .128)), .037), (*(fc + V(.060, -.078, .170)), .031)]], n=6); tpl = ellipsoid(fc + V(.140, -.030, .098), (.030, .038, .034), rot=(0, .5, 0))
bplate = box(fc + V(0, .085, .075), (.122, .020, .062), .012, rot=(.55, 0, 0)); bgl = box(fc + V(0, .108, .078), (.050, .010, .026), .008, rot=(.55, 0, 0)); bfr = box(fc + V(0, .102, .076), (.062, .013, .037), .008, rot=(.55, 0, 0))
wrist = torus((-.4115, .772, .050), .108, .017, axis=(.07, 1, -.09), sq=.8)
add('fist', [(fist, 'iron'), (fingers, 'iron'), (undersk, 'sole'), (thumb, 'iron'), (union(*kn), 'bronze'), (union(*kn2), 'bronzehi'), (tpl, 'bronze'), (bplate, 'bronze'), (bfr, 'bronzehi'), (bgl, 'coal'), (wrist, 'bronze')], (-.60, .49, -.10), (-.22, .84, .27), rigid('handR'), tris=3600, texel=1.5, h=.0038)
core = ellipsoid((-.418, .560, -.012), (.055, .024, .050)); cring = torus((-.418, .567, -.012), .060, .014)
add('focus', [(core, 'coalhot'), (cring, 'bronzehi')], (-.52, .52, -.07), (-.32, .60, .12), rigid('focus'), tris=400, texel=1.0, h=.004)

# ================================================================ kiln pack + crooked chimney
kc = V(0, 0, -.395)
kiln = lathe([(0, .985), (.150, .985), (.195, 1.03), (.218, 1.12), (.215, 1.25), (.190, 1.36), (.135, 1.44), (.09, 1.475), (0, 1.485)], c=kc, sx=1.12, round=.006).disp(lambda P: .004 * cells(P, 15, 3)[0] * 2)
kh = lambda y, r, w=.018: lathe([(r - .012, y - w), (r + .012, y - w), (r + .012, y + w), (r - .012, y + w)], c=kc, sx=1.12, round=.004)
hp = kh(1.075, .212) | kh(1.305, .206) | lathe([(.125, 1.425), (.155, 1.425), (.150, 1.452), (.12, 1.46)], c=kc, sx=1.12, round=.004)
krv = rivets([kc + V(.225 * 1.12 * sin(a), y, .225 * cos(a) - (.004 if y > 1.2 else 0)) for y in (1.075, 1.305) for a in np.arange(14) / 14 * 2 * PI], .0125)
dz = -.395 - .214
door = extrude(np.array([[-.085, -.085], [.085, -.085], [.085, .02], [.06, .07], [0, .098], [-.06, .07], [-.085, .02]]), .026, (0, 1.185, dz + .012), round=.010); dhole = extrude(np.array([[-.055, -.055], [.055, -.055], [.055, .015], [.038, .048], [0, .066], [-.038, .048], [-.055, .015]]), .05, (0, 1.185, dz), round=.004)
dcoal = box((0, 1.185, dz + .020), (.060, .070, .012), .005).disp(lambda P: .010 * cells(P, 30, 5)[0], .7); dbars = union(*[cyl((x, 1.115, dz - .006), (x, 1.262, dz - .006), .0085) for x in (-.034, 0, .034)])
hinge = union(*[cyl((.098, 1.185 + s * .05, dz + .022), (.098, 1.185 + s * .05 + .03, dz + .022), .013) for s in (1, -1)]) | box((-.100, 1.19, dz + .006), (.012, .034, .012), .006)
frameL = union(*[tube([(s * .205, 1.45, -.17), (s * .235, 1.30, -.235), (s * .235, 1.02, -.245), (s * .19, .955, -.27)], .020) for s in (1, -1)]) | box((0, .960, -.375), (.20, .018, .155), .012)
logs = union(*[cyl((-.225, .895 + dy, -.375 + dz_), (.225, .895 + dy, -.375 + dz_), .046, .008) for dy, dz_ in ((0, -.052), (0, .050), (.0 - .075, 0))]).disp(lambda P: .004 * noise(P, (8, 70, 70), 4)); lcut = None
lstr = union(*[S(lambda P, x=x: (np.maximum(np.abs(P[:, 0] - x) - .016, np.abs(length(np.stack([(P[:, 1] - .872) / 1.0, (P[:, 2] + .375) / 1.12], 1)) - .102) - .010) * .85).astype(F)) for x in (-.12, .12)])
gauge = cyl((-.212, 1.235, -.50), (-.245, 1.245, -.545), .040, .008); gface = cyl((-.242, 1.2442, -.541), (-.249, 1.246, -.5505), .030, .002)
add('kiln', [(kiln, 'copper'), (hp, 'iron'), (krv, 'bronzehi'), ((door - dhole), 'iron'), (dcoal, 'coal'), (dbars, 'iron'), (hinge, 'bronze'), (frameL, 'wood'), (logs, 'bark'), (lstr, 'strap'), (gauge, 'bronzehi'), (gface, 'linen')], (-.30, .74, -.68), (.30, 1.52, -.10), rigid('pack'), tris=4200, texel=1.0, h=.0048)
ch = [(.165, 1.40, -.40, .070), (.190, 1.52, -.405, .070), (.200, 1.66, -.405, .068), (.225, 1.80, -.395, .066), (.215, 1.94, -.400, .068)]
pipe = tube(ch, n=8); pt0, pt1 = V(.2195, 1.89, -.398), V(.212, 1.985, -.402); pax = pt1 - pt0
col = lambda p, a, R=.074, r=.016: torus(p, R, r, axis=a, sq=.55)
cols = col((.186, 1.50, -.404), (.1, 1, 0)) | col((.200, 1.665, -.405), (.12, 1, .03)) | col((.2215, 1.795, -.396), (.08, 1, .03))
mouth = lathe([(.060, -.02), (.080, -.02), (.112, .055), (.098, .062), (.066, 0)], c=pt1, axis=pax, round=.005); cinder = cyl(pt1 + pax * .02, pt1 + pax * .30, .084, .004).disp(lambda P: .010 * cells(P, 34, 5)[0], .8)
cap = lathe([(0, .185), (.018, .183), (.135, .112), (.140, .098), (.120, .102), (0, .160)], c=pt1, axis=pax, round=.005); legs = union(*[cyl(pt1 + frame(pax) @ V(.093 * sin(a), .05, .093 * cos(a)), pt1 + frame(pax) @ V(.108 * sin(a), .125, .108 * cos(a)), .0085) for a in (0, 2.1, 4.2)]); knob = sphere(pt1 + pax / np.linalg.norm(pax) * .20, .020)
seam = tube([(.230, 1.42, -.450), (.250, 1.60, -.452), (.272, 1.80, -.440), (.266, 1.94, -.445)], .009)
add('chimney', [(pipe, 'iron'), (cols, 'bronze'), (mouth, 'bronzehi'), (cinder, 'coalhot'), (cap, 'iron'), (legs, 'bronze'), (knob, 'bronzehi'), (seam, 'iron')], (.06, 1.38, -.56), (.38, 2.22, -.24), rigid('chimney'), tris=2100, texel=.95, h=.0045)

# ================================================================ proportions
for p in parts:
    p.xf = HEAD if p.name in ('face', 'hood', 'beard', 'must') else GAUNT if p.name in ('bracer', 'fist', 'focus') else PAUL if p.name == 'pauldron' else SLR if p.name == 'armR' else ARML if p.name in ('armL', 'padL', 'handL') else LEG(1) if p.name in ('bootL', 'legL') else LEG(-1) if p.name in ('bootR', 'legR') else None

# ================================================================ materials
SOOT = 0x17131a
def hair(c):
    P = c.P; rgb = tone(c, 0x8f8c98, 0xd9d2c6, 0xfff8e8, form=.22, brush=.20, blot=.14, stroke=(70, 9, 70), poster=.35)
    rgb, e, k = finish(c, rgb, 0x5b5266, 0xffffff, cav=1.0, wear=.4, ao=.6)
    s = step(1.20, 1.00, P[:, 1] + .03 * noise(P, 30, 2)); rgb = lerp(rgb, C(0x4a3a3e), s * .85)                       # singed tip
    g = step(1.045, .985, P[:, 1] + .02 * noise(P, 40, 8)); return dict(rgb=lerp(rgb, C(0xff7a24), g * .8), rough=np.full(len(P), .75, F), emis=C(0xff6a1a) * (g * .8)[:, None])
def coat(c):
    r = pt.cloth(0x2a2029, 0x463640, 0x6b5558, 0x1a131d, 0x8a7068)(c); s = step(.62, .40, c.P[:, 1] + .05 * noise(c.P, 9, 3)); r['rgb'] = lerp(r['rgb'], C(0x9a7a60), s * .16); return r
def hoodm(c):
    r = pt.cloth(0x84260c, 0xc2440c, 0xe87018, 0x561410, 0xffa648, form=.30, blot=.24)(c); w = noise(c.P, (140, 140, 140), 7); r['rgb'] = r['rgb'] * (1 + .05 * w)[:, None]; return r
def apronm(c):
    r = pt.leather(0x5c3018, 0x93552a, 0xc98a4c, 0x35190f, 0xe8b070)(c); P = c.P; s = step(.62, .44, P[:, 1] + .06 * fbm(P, 12, 3, 8)); r['rgb'] = lerp(r['rgb'], C(0x1e1214), s * .85)
    b = step(.25, .5, noise(P, 6, 71) * .6 + noise(P, 19, 72) * .4); r['rgb'] = lerp(r['rgb'], C(0x2a1512), b * .35)          # scorch marks
    e = step(.462, .436, P[:, 1] + .012 * noise(P, 60, 4)); r['emis'] = C(0xff5a14) * (e * step(-.1, .5, noise(P, 34, 5)) * .9)[:, None]; return r
def bark(c):
    r = pt.leather(0x3a2318, 0x6a4326, 0x9a6b3e, 0x22130e, 0xc08a54, scuff=.2, rough=.9)(c); P = c.P; end = np.abs(P[:, 0]) > .2215; rr = np.minimum(np.hypot(P[:, 1] - .895, np.abs(P[:, 2] + .376) - .051), np.hypot(P[:, 1] - .82, P[:, 2] + .375))
    r['rgb'] = np.where(end[:, None], lerp(C(0xd9a765)[None], C(0x9a6433), step(-.2, .8, sin(rr * 520))), r['rgb']); return r
def lens_m(c):
    P = c.P; q = (P[:, 1] - 1.672) / .048; h = step(-.7, .9, q); glow = lerp(C(0xe85a04)[None], C(0xffb420), h); sp = step(.012, .004, np.hypot(np.abs(P[:, 0]) - .092, P[:, 1] - 1.690)); return dict(rgb=glow, rough=np.full(len(P), .08, F), emis=np.clip(glow * .55 + sp[:, None] * .8, 0, 1))
def gem(c):
    n = c.N; f = np.clip(.45 + .5 * n[:, 1] + .3 * n[:, 0], 0, 1); g = lerp(C(0xd42a0c)[None], C(0xffc466), f); return dict(rgb=g, rough=np.full(len(f), .1, F), emis=g * .8)
MATS = dict(boot=pt.leather(0x2a1a18, 0x4b2f26, 0x7d543c, 0x160d10, 0xb08460), bootcuff=pt.leather(0x5a3a26, 0x8d6240, 0xc39464, 0x2e1a14, 0xe8c08c), sole=pt.leather(0x17110f, 0x2a1f1c, 0x46352c, 0x0c0809, 0x6a5444), strap=pt.leather(0x2c1a16, 0x4a2c20, 0x7a4c32, 0x170d0e, 0xb27a50),
            trouser=pt.cloth(0x2d2a3a, 0x4a4556, 0x6d6674, 0x1b1826, 0x8d8590), coat=coat, coathem=pt.cloth(0x5a3a2c, 0x86583c, 0xb58456, 0x301c1a, 0xd8a870), apron=apronm, apronrim=pt.leather(0x3e2014, 0x6b3c20, 0x9a6236, 0x22100c, 0xd29a5c), thread=pt.cloth(0xb88a50, 0xe0b878, 0xfff0c0, 0x6a4020, 0xffffff),
            hood=hoodm, hoodrim=pt.cloth(0x6e1c10, 0xa83814, 0xd96a24, 0x3e100e, 0xf09a4c), gold=pt.metal(0xa86a1c, 0xe0a83c, 0xffe08a, 0x5a3212, 0xfff4c0, rough=.42, m=.5), linen=pt.cloth(0xa8977c, 0xdccdaa, 0xfff6dc, 0x6a5648, 0xffffff), wood=pt.leather(0x4a2c1a, 0x7c5230, 0xad7c4c, 0x2a170f, 0xd6a870, scuff=.2, rough=.8), bark=bark,
            skin=pt.skin(0xa85a3c, 0xd98e62, 0xf8c094, 0x6a2a28, 0xe0603e), hair=hair, iron=pt.metal(0x25212b, 0x443e4c, 0x7a7282, 0x120f16, 0xd2c8d6, rough=.44, soot=.12, m=.75), bronze=pt.metal(0x7a4a1c, 0xb87a30, 0xf0b85c, 0x3c2114, 0xffe2a0, rough=.36, patina=0x4d7a68, m=.8), bronzehi=pt.metal(0x9a6422, 0xd89c42, 0xffd880, 0x4a2a16, 0xfff2c8, rough=.30, m=.8),
            copper=pt.metal(0x6e3420, 0xa85c38, 0xdc9464, 0x34171a, 0xffd0a0, rough=.40, patina=0x5a8478, soot=.05, m=.75), coal=pt.ember(), coalhot=pt.ember(crustiness=.1, amt=1.0), lens=lens_m, gem=gem, gemdull=pt.metal(0xb04a10, 0xf08a30, 0xffd080, 0x5a1a0c, 0xffffff, rough=.3, m=.2))

VIEWS = (('front', 0, 4), ('q', 38, 14), ('side', 100, 6), ('back', 205, 14))
if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'preview'; out = sys.argv[2]
    sel = [p for p in parts if len(sys.argv) < 4 or p.name in sys.argv[3].split(',')]
    if mode == 'preview': preview(sel, MATS, out, h=.007, views=VIEWS, size=(480, 640))
    elif mode == 'close':  # out names yaw pitch span x y z
        y, p, s, *c = map(float, sys.argv[4:]); preview(sel, MATS, out, h=.0045, views=((0, y, p, s, tuple(c)),), size=(900, 900), samples=32)
    elif mode == 'build': build(sel, MATS, BONES, out, res=2048, h=.004, name='pyromancer_hearthforged')
    elif mode == 'lod': build(sel, MATS, BONES, out, res=1024, h=.0055, name='pyromancer_hearthforged_lod', lod=.22)
