"""Concept C — INKFIRE. Graphic ink: blade silhouettes, four flat inks, brush lines baked into the surface."""
import sys, numpy as np
from sdf import *
from forge import Part, rigid, chain, build, preview
from paint import C, lerp
from concept_a import drape, ramp, tri, plane_y, rivets, hand

PI = np.pi; sin, cos = np.sin, np.cos
V = lambda *a: np.array(a, float)
SIDE = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], F)             # extrude() profile drawn as (z, y), thickness along x

BONES = [
    dict(name='root'), dict(name='hips', pivot=[0, 1.00, 0]), dict(name='spine', parent='hips', pivot=[0, 1.10, 0]), dict(name='chest', parent='spine', pivot=[0, 1.28, 0]),
    dict(name='head', parent='chest', pivot=[0, 1.60, .05]), dict(name='hood', parent='head', pivot=[0, 1.93, -.10]), dict(name='beard', parent='head', pivot=[0, 1.67, .17]),
    dict(name='armL', parent='chest', pivot=[.225, 1.50, 0]), dict(name='foreL', parent='armL', pivot=[.295, 1.20, .0]), dict(name='handL', parent='foreL', pivot=[.330, .925, .035]),
    dict(name='armR', parent='chest', pivot=[-.225, 1.50, 0]), dict(name='foreR', parent='armR', pivot=[-.35, 1.19, 0]), dict(name='handR', parent='foreR', pivot=[-.43, .775, .06]),
    dict(name='focus', parent='handR', pivot=[-.45, .56, .07]), dict(name='flames', parent='focus', pivot=[-.45, .74, .20]),
    dict(name='thighL', parent='hips', pivot=[.105, .97, 0]), dict(name='shinL', parent='thighL', pivot=[.135, .54, .015]), dict(name='footL', parent='shinL', pivot=[.15, .11, -.01]),
    dict(name='thighR', parent='hips', pivot=[-.105, .97, 0]), dict(name='shinR', parent='thighR', pivot=[-.135, .54, .015]), dict(name='footR', parent='shinR', pivot=[-.15, .11, -.01]),
    dict(name='apronF', parent='hips', pivot=[0, 1.06, .14]), dict(name='coatB', parent='hips', pivot=[0, 1.06, -.12]),
    dict(name='pack', parent='chest', pivot=[0, 1.42, -.15]), dict(name='chimney', parent='pack', pivot=[.13, 1.58, -.30]), dict(name='shard', parent='spine', pivot=[0, 1.10, .17]),
]
parts = []
add = lambda *a, **k: parts.append(Part(*a, **k))
def poly(pts, h, c=(0, 0, 0), rot=None, r=.006): return extrude(np.array(pts, float), h, c, rot, round=r)
def wedge(a, b, wa, da, wb, db, up=(0, 0, 1), r=.008):
    """Tapered bar from a to b with rectangular ends (half sizes)."""
    a, b = V(*a), V(*b); return box((a + b) / 2, (wa, np.linalg.norm(b - a) / 2, da), r, rot=frame(b - a, up), taper=(wb / wa, db / da))

# ================================================================ legs: blade boots, wrapped shins, slashed trousers
def boot():
    b = poly([(-.095, 0), (.200, 0), (.300, .030), (.175, .078), (.085, .135), (.062, .235), (.082, .325), (-.085, .345), (-.070, .20), (-.082, .10)], .058, (.150, 0, 0), SIDE, .016)
    b = b & S(lambda P: (np.abs(P[:, 0] - .150) - .046 - .016 * step(.12, .02, P[:, 1]) - .022 * step(.24, .33, P[:, 1]) + .34 * np.maximum(P[:, 2] - .09, 0)) * .9)
    sole = poly([(-.105, 0), (.200, 0), (.322, .030), (.290, .046), (.02, .040), (.00, .020), (-.03, .020), (-.035, .040), (-.105, .040)], .066, (.150, 0, 0), SIDE, .004) & S(lambda P: (np.abs(P[:, 0] - .150) - .068 + .36 * np.maximum(P[:, 2] - .10, 0)) * .9)
    plate = poly([(-.090, .190), (.075, .150), (.080, .185), (-.088, .222)], .064, (.150, 0, 0), SIDE, .004)
    return [(b, 'ink'), (sole, 'bone'), (plate, 'ochre')]
def leg():
    shin = cone((.150, .30, -.006), (.140, .56, .012), .054, .066)
    wr = tube([(.145 + .066 * (1 - .12 * q) * cos(a), .305 + .235 * q, .002 + .068 * (1 - .12 * q) * sin(a)) for q, a in zip(np.linspace(0, 1, 40), np.linspace(0, 9.2 * PI, 40))], .0165, n=3, flat=1.5, out=lambda p: p - V(.145, p[1], .002))
    tail = Locks([[(.205, .47, .02, .014), (.245, .44, -.03, .018), (.262, .36, -.085, .016), (.300, .30, -.12, .003)]], flat=2.0, out=lambda p: (1, .3, 0))
    f = lambda P: .018 * np.abs(sin(np.arctan2(P[:, 0] - .125, P[:, 2]) * 3 + P[:, 1] * 9)) - .010
    th = cone((.108, 1.02, 0), (.140, .60, .010), .108, .120).su(cone((.140, .62, .010), (.145, .525, .010), .126, .080), .03).disp(f, .9)
    knee = poly([(-.055, -.07), (.055, -.07), (.070, .03), (0, .115), (-.070, .03)], .018, (.142, .575, .118), (-.12, .0, 0), .006)
    return [(shin, 'bone'), (wr, 'bone'), (tail, 'bone'), (th, 'inkcloth'), (knee, 'iron')]
for s, k in (('L', 1), ('R', -1)):
    fx = (lambda q: q) if k == 1 else (lambda q: q.flipx()); mx = lambda a, b: ((a, b) if k == 1 else ((-b[0], a[1], a[2]), (-a[0], b[1], b[2])))
    add('boot' + s, [(fx(a), m) for a, m in boot()], *mx((.07, -.01, -.12), (.23, .36, .29)), weights=chain(['foot' + s, 'shin' + s], [(.15 * k, .15, 0), (.15 * k, .5, 0)], .05), tris=700, texel=1.0)
    add('leg' + s, [(fx(a), m) for a, m in leg()], *mx((-.02, .27, -.15), (.32, 1.10, .17)), weights=chain(['shin' + s, 'thigh' + s], [(.135 * k, .54, 0), (.105 * k, .97, 0)], .05), tris=1300, texel=.9)

# ================================================================ torso, crossed coat, brush-crest tabard, sash
torso = ellipsoid((0, 1.40, 0), (.235, .20, .150)).su(ellipsoid((0, 1.16, .005), (.165, .20, .125)), .10)
lap = lambda s: S(lambda P: (np.maximum(np.abs(torso(P) - .008) - .010, np.abs((P[:, 0] * s) + (P[:, 1] - 1.30) * .62 - .012) - .030)) * .8) & S(lambda P: -P[:, 2] + .02)
def torsoW(P):
    a = step(1.03, 1.12, P[:, 1]); b = step(1.18, 1.32, P[:, 1]); return {'hips': 1 - a, 'spine': a * (1 - b), 'chest': a * b}
add('torso', [(torso, 'inkcloth'), (lap(1), 'verm'), (lap(-1), 'verm')], (-.27, .92, -.19), (.27, 1.62, .20), torsoW, tris=1000, texel=.9)

spikes = lambda th, n, p=1.0: tri(th * n) ** p
def coat_lo(th): b = np.abs(th) / PI; return (.62 - .36 * b ** 1.4 - .20 * spikes(th + .3, 11) * b - .05 * spikes(th * 1.0, 23) + .16 * (np.abs(th) < 1.0)).astype(F)
coat = drape(ramp((.12, .56), (.40, .455), (.75, .305), (1.02, .200), (1.14, .185)), ramp((.12, .50), (.40, .405), (.75, .255), (1.02, .150), (1.14, .138)), lambda th, y: step(1.08, .30, y) * (.040 * (np.abs(sin(th * 5.5)) - .5) + .016 * sin(th * 13)), .0115,
             lo=coat_lo, hi=lambda th: 1.15 + 0 * th, gate=lambda th, y, r: (.52 + .22 * step(1.0, .5, y) - np.abs(th)) * r, lip=.60, round=.004)
slit = S(lambda P: np.where(P[:, 2] < 0, np.abs(P[:, 0]) - .006 - .11 * step(.80, .20, P[:, 1]), 1).astype(F)) & plane_y(.78)
def coatW(P):
    d = step(1.05, .78, P[:, 1]); b = step(.06, -.10, P[:, 2]); s = (1 - b) * d * .5; L_ = step(-.02, .06, P[:, 0]); return {'coatB': b * d, 'hips': 1 - b * d - s, 'thighL': s * L_, 'thighR': s * (1 - L_)}
add('coat', [(coat - slit, 'coat')], (-.62, .04, -.60), (.62, 1.18, .44), coatW, tris=3000, texel=.85, h=.0045)

tab_z = lambda x, y: np.interp(y, [.36, .7, 1.05, 1.12], [.235, .215, .165, .160]) - x * x * 1.3 + .012 * sin(x * 30 + y * 5)
def tab(P):
    x, y, z = P.T; e = np.maximum(np.abs(x) - np.interp(y, [.36, 1.1], [.135, .095]), np.maximum((.44 - .10 * spikes(x * 26 + 1.1, 1) - .05 * spikes(x * 61, 1)) - y, y - 1.11)); return (np.maximum(np.abs(z - tab_z(x, y)) - .010, e) * .75).astype(F)
add('tabard', [(S(tab), 'crest')], (-.16, .28, .08), (.16, 1.14, .28), lambda P: {'apronF': step(1.10, 1.0, P[:, 1]), 'spine': 1 - step(1.10, 1.0, P[:, 1])}, tris=500, texel=1.4)
sash = S(lambda P: (np.maximum(np.abs(np.hypot(P[:, 0] / .196, P[:, 2] / .150) - 1) * .15 - .020 - .006 * np.abs(sin((P[:, 1] + P[:, 0] * .12) * 95)), np.abs(P[:, 1] - 1.095 - .10 * P[:, 0]) - .056) * .8).astype(F))
knot = box((.150, 1.10, .115), (.045, .042, .032), .012, rot=(.2, .75, .3)); ends = Locks([[(.150, 1.09, .135, .022), (.205, 1.00, .165, .030), (.225, .86, .150, .034), (.265, .74, .175, .030), (.262, .60, .165, .003)], [(.150, 1.08, .130, .020), (.170, .97, .170, .027), (.200, .88, .185, .028), (.190, .76, .200, .003)]], flat=1.9, n=8, out=lambda p: (.5, .1, 1))
add('sash', [(sash, 'verm'), (knot, 'verm'), (ends, 'verm')], (-.25, .56, -.20), (.31, 1.21, .24), lambda P: {'spine': step(.98, 1.06, P[:, 1]), 'apronF': 1 - step(.98, 1.06, P[:, 1])}, tris=1000, texel=1.0)
CROWN = np.array([[-.095, -.055], [.095, -.055], [.115, .05], [.058, .012], [0, .105], [-.058, .012], [-.115, .05]]) * .78
add('buckle', [(extrude(CROWN, .016, (0, 1.10, .178), round=.003), 'ochre'), (S(lambda P: (np.abs(P[:, 0]) * .80 + np.abs(P[:, 1] - 1.103) * .60 + np.abs(P[:, 2] - .192) * .9 - .032) * .85), 'hot')], (-.12, 1.03, .14), (.12, 1.21, .24), rigid('shard'), tris=300, texel=1.8, h=.003)

# ================================================================ collar and hood: a flame that has been cut from cloth
col_lo = lambda th: 1.40 - .115 * spikes(th * 7 + PI, 1, .9) - .035 * np.abs(sin(th)) + .03 * (np.abs(th) < .5)
collar = drape(ramp((1.22, .400), (1.40, .315), (1.50, .235), (1.60, .150), (1.68, .165)), ramp((1.22, .285), (1.40, .225), (1.50, .180), (1.60, .140), (1.68, .160)), lambda th, y: .012 * sin(th * 7 + PI) * step(1.6, 1.3, y), .012, col_lo, lambda th: 1.665 + .02 * cos(th * 3), lip=.60, round=.004)
def colW(P): a = np.clip((np.abs(P[:, 0]) - .22) / .14, 0, 1) * step(1.5, 1.36, P[:, 1]) * .5; return {'chest': 1 - a, 'armL': a * (P[:, 0] > 0), 'armR': a * (P[:, 0] <= 0)}
add('collar', [(collar, 'verm')], (-.44, 1.20, -.32), (.44, 1.72, .32), colW, tris=1500, texel=1.0)
hc = V(0, 1.765, .02)
shellH = ellipsoid(hc, (.172, .185, .195)).su(ellipsoid(hc + V(0, .110, .110), (.080, .070, .135), rot=(.42, 0, 0)), .07).su(cone(hc + V(0, .13, .15), hc + V(0, .075, .285), .040, .006), .05).su(ellipsoid(hc + V(0, -.13, -.02), (.150, .09, .150)), .06)
tongues = Locks([[(0, 1.90, -.04, .120), (.015, 1.99, -.17, .092), (.01, 2.00, -.32, .066), (-.03, 1.92, -.47, .058), (-.05, 1.84, -.62, .050), (-.02, 1.84, -.78, .034), (.03, 1.90, -.92, .003)],
                 [(.05, 1.88, -.06, .085), (.10, 1.97, -.18, .055), (.135, 2.06, -.27, .030), (.150, 2.15, -.33, .003)], [(-.05, 1.87, -.06, .085), (-.115, 1.94, -.16, .055), (-.165, 1.99, -.26, .032), (-.205, 2.06, -.34, .003)],
                 [(0, 1.93, .00, .080), (0, 2.03, -.08, .050), (.0, 2.12, -.17, .026), (.0, 2.22, -.22, .003)], [(-.02, 1.90, -.42, .040), (-.09, 1.81, -.55, .034), (-.13, 1.72, -.68, .024), (-.12, 1.66, -.80, .003)]], flat=.72, n=9, k=.03, out=lambda p: (0, 1, .4))
solid = shellH.su(tongues, .04); opening = ellipsoid(hc + V(0, -.020, .205), (.118, .125, .190)).su(ellipsoid(hc + V(0, -.15, .19), (.12, .10, .16)), .04)
hood = solid.ss(shellH.grow(-.020), .006).ss(opening, .006); lip_ = S(lambda P: (np.hypot(shellH(P) + .004, opening(P) + .002) - .0165) * .85) & plane_y(1.615, -1)
def hoodW(P): t = np.maximum(step(1.92, 2.02, P[:, 1]), step(-.16, -.26, P[:, 2])); return {'hood': t, 'head': 1 - t}
add('hood', [(hood, 'hoodink'), (lip_, 'verm')], (-.25, 1.55, -.96), (.20, 2.26, .34), hoodW, tris=2600, texel=1.15, h=.0042)
face = ellipsoid(hc + V(0, -.02, .035), (.120, .140, .120)).su(cone(hc + V(0, .005, .135), hc + V(0, -.045, .185), .012, .022), .02)
eye = lambda s: poly([(-.044, -.012), (.030, -.017), (.048, .017), (-.030, .002)], .012, hc + V(.046 * s, .012, .150), (0, .28 * s, 0) if s > 0 else rotmat(0, -.28, 0) @ np.diag([-1., 1, 1]).astype(F), .002)
brw = Locks([[(s * .012, 1.795, .182, .012), (s * .060, 1.818, .178, .021), (s * .125, 1.850, .140, .016), (s * .190, 1.905, .095, .002)] for s in (1, -1)], flat=1.2, out=lambda p: (0, .3, 1))
add('face', [(face, 'void'), (eye(1), 'hot'), (eye(-1), 'hot'), (brw, 'bone')], (-.21, 1.58, -.06), (.21, 1.93, .24), rigid('head'), tris=900, texel=1.7, h=.0032)
ch = []
for i, (x, L_, w) in enumerate(((-.095, .24, .032), (-.062, .36, .038), (-.024, .47, .042), (.020, .56, .044), (.060, .40, .038), (.095, .27, .032))):
    ch.append([(x * .8, 1.705, .135 - abs(x) * .4, w * .6), (x * 1.15, 1.64, .200 - abs(x) * .4, w), (x * 1.1, 1.64 - L_ * .45, .235 - abs(x) * .3, w * .85), (x * .7 + .015 * (-1) ** i, 1.64 - L_ * .78, .245, w * .5), (x * .5 - .02 * (-1) ** i, 1.64 - L_, .270, .002)])
beard = Locks(ch, flat=1.25, ridges=2, amp=.30, k=.006, out=lambda p: (p[0] * 1.5, .1, 1)); must = Locks([[(s * .008, 1.712, .190, .016), (s * .055, 1.700, .208, .023), (s * .115, 1.655, .195, .019), (s * .165, 1.640, .160, .012), (s * .225, 1.670, .120, .001)] for s in (1, -1)], flat=1.3, ridges=2, amp=.3, out=lambda p: (0, .4, 1))
add('beard', [(beard, 'beard'), (must, 'bone')], (-.30, 1.05, .05), (.30, 1.78, .32), lambda P: (lambda t: {'beard': t, 'head': 1 - t})(step(1.70, 1.60, P[:, 1])), tris=1500, texel=1.4, h=.0036)

# ================================================================ left arm: torn sleeve, bandages with a loose tail
slv = cone((.225, 1.50, 0), (.290, 1.255, 0), .082, .098).disp(lambda P: .012 * np.abs(sin(np.arctan2(P[:, 0] - .26, P[:, 2]) * 3 + P[:, 1] * 16))) & S(lambda P: ((1.225 + .055 * spikes(np.arctan2(P[:, 0] - .29, P[:, 2]) * 6, 1)) - P[:, 1]) * .7)
fore = cone((.283, 1.25, 0), (.297, 1.17, .003), .050, .052).su(cone((.297, 1.17, .003), (.328, .945, .032), .052, .036), .02)
band = tube([(.297 + .032 * q + .049 * (1 - .25 * q) * cos(a), 1.18 - .235 * q, .003 + .030 * q + .049 * (1 - .25 * q) * sin(a)) for q, a in zip(np.linspace(0, 1, 46), np.linspace(0, 11 * PI, 46))], .0150, n=3, flat=1.4, out=lambda p: p - V(.31, p[1], .015))
bt = Locks([[(.360, 1.00, .02, .013), (.415, .965, -.03, .018), (.450, .90, -.10, .018), (.520, .86, -.16, .014), (.560, .77, -.20, .002)]], flat=2.0, out=lambda p: (.6, .6, 0)); hL = hand((.330, .930, .036), sp=1.12, curl=(.35, .75), r=.0175)
add('armL', [(slv, 'inkcloth'), (fore, 'bone'), (band, 'bone'), (bt, 'bone')], (.13, .74, -.23), (.60, 1.60, .14), chain(['handL', 'foreL', 'armL'], [(.33, .93, .035), (.295, 1.20, 0), (.225, 1.5, 0)], .03), tris=1500, texel=1.0)
add('handL', [(hL, 'inkskin')], (.21, .72, -.05), (.40, .97, .16), rigid('handL'), tris=900, texel=1.3, h=.0032)

# ================================================================ right arm: stacked plates and a slab of a fist
add('armR', [(cone((-.225, 1.50, 0), (-.345, 1.20, 0), .085, .082), 'inkcloth')], (-.45, 1.09, -.11), (-.12, 1.61, .11), rigid('armR'), tris=250, texel=.6)
sh = []
for i in range(3):
    c = V(-.300 - .052 * i, 1.545 - .092 * i, 0); R = rotmat(0, 0, .60 + .20 * i); w = .150 - .006 * i
    sh.append((poly([(-.13 - .012 * i, -.016), (.085, -.024), (.10, .012), (-.02, .040), (-.145 - .012 * i, .020)], w, c, R, .006), 'ochre' if i == 1 else 'iron')); sh.append((poly([(-.155 - .012 * i, -.030), (-.118 - .012 * i, -.030), (-.118 - .012 * i, .030), (-.160 - .012 * i, .034)], w + .010, c, R, .004), 'iron' if i == 1 else 'ochre'))
horn = Locks([[(-.33, 1.60, z, .036), (-.415, 1.70, z * 1.15, .030), (-.455, 1.82, z * 1.3, .017), (-.440, 1.93, z * 1.4, .001)] for z in (-.075, .075)], flat=.8, out=lambda p: (0, 0, 1))
add('shoulder', [*sh, (horn, 'iron')], (-.66, 1.18, -.20), (-.14, 1.96, .20), rigid('armR'), tris=1200, texel=1.2)
E0, E1 = V(-.350, 1.205, .0), V(-.430, .785, .055); ax = (E1 - E0) / np.linalg.norm(E1 - E0); Mb = frame(-ax); Lb = float(np.linalg.norm(E1 - E0))
def loc(P): q = P - arr(E0); y = q @ arr(ax); return q @ arr(Mb[:, 0]), y, q @ arr(Mb[:, 2])
def oct_(r, c=.36): return lambda x, z: np.maximum(np.maximum(np.abs(x), np.abs(z)), (np.abs(x) + np.abs(z)) * (1 / (2 - c))) - r
rb = lambda y: np.interp(y, [-.06, .05, .30, Lb], [.105, .118, .180, .172]).astype(F)
br = S(lambda P: (lambda x, y, z: np.maximum(oct_(0)(x, z) - rb(y), np.abs(y - Lb / 2 + .02) - Lb / 2 - .025) * .88)(*loc(P))).grow(.004)
def bandr(y0, w, g): return S(lambda P: (lambda x, y, z: np.maximum(oct_(0)(x, z) - rb(y) - g, np.abs(y - y0) - w) * .88)(*loc(P)))
vents = S(lambda P: (lambda x, y, z: np.maximum(np.minimum(np.minimum(np.abs(y - .15 - .10 * np.abs(x)), np.abs(y - .215 - .10 * np.abs(x))), np.abs(y - .28 - .10 * np.abs(x))) - .0145, np.maximum(np.minimum(np.abs(x) - .075, np.abs(z) - .075), rb(y) - .055 - np.maximum(np.abs(x), np.abs(z)))))(*loc(P)))
inner = S(lambda P: (lambda x, y, z: np.maximum(oct_(0)(x, z) - rb(y) + .040, np.abs(y - .22) - .13) * .88)(*loc(P)))
bp = lambda x, y, z: E0 + ax * y + Mb[:, 0] * x + Mb[:, 2] * z
pipes = [(wedge(bp(x, .08, -.09), bp(x * 1.5, -.13 - .05 * (i == 1), -.235), .032, .032, .040, .040, r=.004), wedge(bp(x * 1.48, -.115 - .05 * (i == 1), -.225), bp(x * 1.56, -.150 - .05 * (i == 1), -.252), .047, .047, .049, .049, r=.003), wedge(bp(x * 1.5, -.12 - .05 * (i == 1), -.23), bp(x * 1.575, -.156 - .05 * (i == 1), -.2565), .030, .030, .031, .031, r=.002)) for i, x in enumerate((-.075, 0, .075))]
add('bracer', [(br - vents, 'iron'), (inner, 'hot'), (bandr(.02, .020, .016), 'ochre'), (bandr(Lb - .020, .024, .018), 'ochre'), *[(a, 'iron') for a, _, _ in pipes], *[(b, 'ochre') for _, b, _ in pipes], *[(c_, 'hot') for _, _, c_ in pipes]], (-.68, .72, -.36), (-.14, 1.42, .28), rigid('foreR'), tris=1900, texel=1.35, h=.0042)
fc = V(-.450, .635, .070)
palm = box(fc + V(0, .015, -.012), (.142, .108, .112), .014, taper=(1.02, 1.0)); fg, kn = [], []
for i, x in enumerate((.107, .036, -.036, -.107)):
    j = .012 * abs(i - 1.5); b, m, t = fc + V(x, .085, .125 - j), fc + V(x * 1.03, -.070, .165 - j), fc + V(x * 1.03, -.135, .075 - j)
    fg += [wedge(b, m, .0315, .040, .0325, .036, r=.006), wedge(m + V(0, .012, .010), t, .0315, .034, .029, .030, r=.006), wedge(t + V(0, .004, .012), fc + V(x, -.118, -.055), .029, .028, .026, .024, r=.006)]; kn.append(poly([(-.031, -.034), (.031, -.034), (.031, .020), (0, .062), (-.031, .020)], .026, b + V(0, .000, .034), (-.12, 0, 0), .004))
thm = [wedge(fc + V(.130, .055, .02), fc + V(.180, -.020, .085), .036, .040, .038, .038, r=.007), wedge(fc + V(.182, -.010, .080), fc + V(.085, -.080, .180), .036, .034, .028, .028, r=.007)]
glo = box(fc + V(0, -.126, -.030), (.062, .012, .050), .004)
add('fist', [(palm, 'iron'), (union(*fg), 'iron'), (union(*thm), 'iron'), (union(*kn), 'ochre'), (glo, 'hot')], (-.64, .46, -.14), (-.24, .78, .30), rigid('handR'), tris=1700, texel=1.4, h=.004)
add('focus', [(ellipsoid(fc + V(0, -.142, -.030), (.040, .012, .034)), 'hot')], (-.51, .47, -.02), (-.39, .52, .10), rigid('focus'), tris=80, texel=.7)

# ================================================================ the furnace that grins, and its crooked stovepipe
kz = -.300
def kl(P): q = P - arr([0, 1.36, kz]); return q[:, 0], q[:, 1], q[:, 2]
kr = lambda y: np.interp(y, [-.27, -.22, .02, .17, .24], [.115, .158, .188, .160, .085]).astype(F)
drum = S(lambda P: (lambda x, y, z: np.maximum(oct_(0, .42)(x, z * 1.12) - kr(y), np.abs(y + .015) - .25) * .82)(*kl(P))).grow(.004)
def grin(P):
    x, y, z = kl(P); m = np.maximum(np.abs(y + .075 - 2.2 * x * x) - (.052 - 1.4 * x * x), np.abs(x) - .150); e = np.maximum(np.abs(y - .045 - .45 * (np.abs(x) - .075)) - .026 + .10 * np.abs(np.abs(x) - .075), np.abs(np.abs(x) - .078) - .044); return np.maximum(np.minimum(m, e), z + .110).astype(F)
Gr = S(grin); teeth = S(lambda P: (lambda x, y, z: np.maximum(np.maximum(np.abs(((x + .0215) / .043) % 1 - .5) * .043 - .0095, grin(P) - .003), np.abs(z + kr(y) / 1.12 - .012) - .016))(*kl(P))); fire_in = S(lambda P: (lambda x, y, z: np.maximum(oct_(0, .42)(x, z * 1.12) - kr(y) + .040, np.abs(y) - .17) * .82)(*kl(P)))
kb = lambda y0, w, g: S(lambda P: (lambda x, y, z: np.maximum(oct_(0, .42)(x, z * 1.12) - kr(y) - g, np.abs(y - y0) - w) * .82)(*kl(P)))
rope = union(*[tube([(s * .15, 1.52, -.13), (s * .205, 1.42, -.20), (s * .205, 1.24, -.23), (s * .13, 1.10, -.20)], .021, flat=1.0).disp(lambda P: .004 * sin((P[:, 1] * 1.0 + P[:, 0] * .5) * 130)) for s in (1, -1)])
add('kiln', [(drum - Gr, 'iron'), (fire_in, 'hot'), (teeth, 'bone'), (kb(.150, .016, .014), 'ochre'), (kb(-.225, .018, .014), 'ochre'), (rope, 'verm')], (-.26, 1.04, -.54), (.26, 1.66, -.06), rigid('pack'), tris=2000, texel=1.15, h=.0045)
pp = [V(.125, 1.56, -.31), V(.185, 1.80, -.32), V(.325, 1.91, -.31), V(.330, 2.30, -.30)]
sq = lambda a, b, r0, r1: wedge(a, b, r0, r0, r1, r1, r=.006); d_ = (pp[3] - pp[2]) / np.linalg.norm(pp[3] - pp[2]); at = lambda i, t: pp[i] * (1 - t) + pp[i + 1] * t
pipe = union(sq(pp[0], pp[1] + V(.004, .02, 0), .046, .050), sq(pp[1] - V(.02, .01, 0), pp[2] + V(.02, .01, 0), .050, .050), sq(pp[2] - V(0, .025, 0), pp[3], .050, .056))
bnd = union(sq(at(0, .12), at(0, .22), .060, .060), sq(at(0, .86), at(0, .96), .063, .063), sq(at(2, .10), at(2, .20), .063, .063), sq(at(2, .90), at(2, 1.0), .070, .074))
hat = lathe([(0, .175), (.020, .170), (.150, .070), (.165, .050), (.135, .062), (0, .135)], c=pp[3], axis=d_, round=.003).disp(lambda P: .012 * spikes(np.arctan2(P[:, 0] - pp[3][0], P[:, 2] - pp[3][2]) * 5, 1) - .006, .8); post = union(*[sq(pp[3] + frame(d_) @ V(.055 * a, -.01, .055 * b), pp[3] + frame(d_) @ V(.07 * a, .09, .07 * b), .0075, .0075) for a, b in ((1, 1), (-1, 1), (1, -1), (-1, -1))])
add('chimney', [(pipe, 'iron'), (bnd, 'ochre'), (hat, 'iron'), (post, 'iron'), (box(pp[3] + d_ * .012, (.052, .012, .052), .003), 'hot')], (.04, 1.52, -.52), (.56, 2.58, -.11), rigid('chimney'), tris=1300, texel=.95, h=.0045)

# ================================================================ four inks
INK, INK2, BONE, VERM, OCH = 0x120d18, 0x2b2236, 0xf6ead2, 0xf0381c, 0xf2a51e
def ink(base, dark, line=INK, hi=None, wl=1.0, dry=.5, tone_=.42, cav=.05, under=.5, stroke=(16, 70, 70), hw=.10):
    """Flat colour, one hard second tone, brush lines in creases and seams, dry-brush on worn edges."""
    def f(c):
        P, N = c.P, c.N; n = noise(P, 42, 2) * .5 + noise(P, 95, 3) * .3; rgb = np.tile(C(base), (len(P), 1))
        t2 = fbm(P, arr(stroke) * .5, 3, 11) + .55 * -N[:, 1]; rgb = lerp(rgb, C(dark), step(tone_, tone_ + .03, t2))
        dr = noise(P, arr(stroke) * 3.2, 5); rgb = lerp(rgb, C(dark), step(.60, .66, dr) * dry * step(.0, .1, t2))
        if hi is not None: rgb = lerp(rgb, C(hi), step(hw, hw + .03, c.edge + n * .05))
        ln = np.maximum(step(cav, cav + .025, -c.edge * wl + n * .030), step(.0052, .0036, c.seam / wl + n * .0025)); rgb = lerp(rgb, C(line), ln)
        return dict(rgb=rgb, rough=np.full(len(P), .9, F), metal=np.zeros(len(P), F))
    return f
def coatm(c):
    r = ink(0x1c1524, 0x0f0a15, hi=0x5a4a6c)(c); P = c.P; out = c.N[:, 0] * P[:, 0] + c.N[:, 2] * P[:, 2] > 0
    li = ink(VERM, 0xb01c14, hi=0xff8a50)(c)['rgb']; lo = coat_lo(np.arctan2(P[:, 0], P[:, 2])); q = P[:, 1] - lo + .030 * noise(P, (26, 9, 26), 4); low = P[:, 1] < .66
    r['rgb'] = np.where(out[:, None], np.where((low & (q < .024))[:, None], C(OCH), np.where((low & (q < .060))[:, None], C(VERM), r['rgb'])), li); return r
def crest(c):
    r = ink(BONE, 0xdcc8a4, hi=None)(c); P = c.P; x, y = P[:, 0] * (1 + .10 * noise(P, 50, 6)), P[:, 1] + .004 * noise(P, 90, 7)
    a = poly2d(x, y, [(-.070, .60), (-.030, .545), (.030, .545), (.072, .610), (.062, .70), (.030, .755), (.036, .83), (.000, .93), (-.012, .82), (-.045, .77), (-.050, .70), (-.075, .68)]); b = poly2d(x, y, [(-.022, .585), (.020, .580), (.034, .625), (.010, .68), (.008, .735), (-.016, .68), (-.034, .63)])
    r['rgb'] = np.where(((a < 0) & (b > .004) & (noise(P, (60, 9, 60), 8) < .62))[:, None], C(VERM), r['rgb']); e = np.abs(np.abs(P[:, 0]) - np.interp(P[:, 1], [.36, 1.1], [.135, .095]) + .016) < .0035; r['rgb'] = np.where(e[:, None], C(INK), r['rgb']); return r
def hot(c): q = np.clip(.62 + .5 * noise(c.P, 22, 3) + .25 * c.N[:, 1], 0, 1); g = np.where((q > .62)[:, None], C(0xfff3b0), np.where((q > .36)[:, None], C(0xffb01c), C(0xff4a14))); return dict(rgb=g, rough=np.ones(len(q), F), emis=g)
def burn(base, q0, jag=.10, f=26, scale=1.0):
    """Hard-edged flame bands climbing from a cloth's ends: q0(P) is 0 on the garment, 1 at the tip."""
    def g(c):
        r = base(c); P = c.P; q = q0(P) * scale + jag * (noise(P, (f, f * .45, f), 9) + .5 * noise(P, (f * 2.4, f, f * 2.4), 10)); e = np.zeros_like(r['rgb']); ln = np.abs(q - .30) < .025
        for t, col, k in ((.30, VERM, .0), (.56, OCH, .55), (.82, 0xfff0a8, .9)): m = (q > t)[:, None]; r['rgb'] = np.where(m, C(col), r['rgb']); e = np.where(m, C(col) * k, e)
        r['rgb'] = np.where(ln[:, None], C(INK), r['rgb']); r['emis'] = e; return r
    return g
hood_q = lambda P: np.maximum(np.clip((P[:, 1] - 1.93) / .20, 0, 1), np.clip((-P[:, 2] - .36) / .46, 0, 1))
MATS = dict(hoodink=burn(ink(0x241b30, 0x120c1a, hi=0x6a5880), hood_q), beard=burn(ink(BONE, 0xd2bc98, cav=.035, wl=1.2), lambda P: np.clip((1.36 - P[:, 1]) / .26, 0, 1), jag=.08, f=34), ink=ink(0x1c1524, 0x0e0914, hi=0x6a5a80), inkcloth=ink(0x2a2136, 0x140e1c, hi=0x5c4c72), inkskin=ink(0xd98a58, 0x9c4a30, hi=0xffd0a0), bone=ink(BONE, 0xd2bc98, cav=.035, wl=1.2), verm=ink(VERM, 0xb51d14, hi=0xff8248), vermdk=ink(0xa81a14, 0x6c0f14, hi=0xff6a3a), ochre=ink(OCH, 0xb8681a, hi=0xffe690, wl=1.2), iron=ink(0x241c30, 0x110b18, hi=0x8f7fa8, hw=.085), void=ink(0x0b070f, 0x060309), coat=coatm, crest=crest, hot=hot)
VIEWS = (('front', 0, 4), ('q', 38, 14), ('side', 100, 6), ('back', 205, 14))
INKMAPS = ('rgb', 'emi')                  # flat inks need no normal, roughness or occlusion maps
if __name__ == '__main__':
    mode, out = sys.argv[1], sys.argv[2]; sel = [p for p in parts if len(sys.argv) < 4 or p.name in sys.argv[3].split(',')]
    if mode == 'preview': preview(sel, MATS, out, h=.007, views=VIEWS, size=(480, 640), center=(0, 1.15, 0), span=2.65)
    elif mode == 'lod': build(sel, MATS, BONES, out, res=1024, h=.0055, name='pyromancer_inkfire_lod', lod=.22, maps=INKMAPS)
    else: build(sel, MATS, BONES, out, res=2048, h=.004, name='pyromancer_inkfire', maps=INKMAPS)
