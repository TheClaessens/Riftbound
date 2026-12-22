"""Inkfire goblin (the game's Goblin Grunt). Same 12 bones and pivots as src/game/creatures/greenskins.js, so its animate() drives it.
A joint called `bone!1` is elite trim (turns gold), `bone!2` only shows on elites: src/ink/bodies.js folds both back into `bone`."""
import sys, numpy as np
from sdf import *
from forge import Part, rigid, chain, build, preview
from paint import C, lerp
from concept_c import ink, wedge, poly, INK, BONE, OCH, INKMAPS, SIDE

PI = np.pi; sin, cos = np.sin, np.cos
V = lambda *a: np.array(a, float)
HEAD, ARML, ARMR, WPN = [0, .95, .08], [.31, .9, 0], [-.31, .9, 0], [-.31, .4, .04]
BONES = [
    dict(name='root'), dict(name='hips', pivot=[0, .45, 0]), dict(name='spine', parent='hips', pivot=[0, .5, 0]), dict(name='head', parent='spine', pivot=HEAD), dict(name='jaw', parent='head', pivot=[0, 1.0, .14]),
    dict(name='earL', parent='head', pivot=[.2, 1.2, -.02]), dict(name='earR', parent='head', pivot=[-.2, 1.2, -.02]), dict(name='armL', parent='spine', pivot=ARML), dict(name='armR', parent='spine', pivot=ARMR),
    dict(name='weapon', parent='armR', pivot=WPN), dict(name='legL', parent='hips', pivot=[.12, .45, 0]), dict(name='legR', parent='hips', pivot=[-.12, .45, 0]),
    dict(name='head!2', parent='head', pivot=HEAD), dict(name='armR!1', parent='armR', pivot=ARMR), dict(name='weapon!1', parent='weapon', pivot=WPN),
]
parts = []
add = lambda *a, **k: parts.append(Part(*a, **k))
tri = lambda x: np.abs(((x / PI) % 2) - 1)

# ---- head: a wide hatchet of a face, hooked nose, a grin cut from ear to ear
hd = ellipsoid((0, 1.185, .10), (.255, .185, .235)).su(ellipsoid((0, 1.06, .20), (.200, .085, .190)), .06).su(box((0, 1.245, .275), (.215, .034, .050), .012, rot=(.25, 0, 0)), .03)
nose = Locks([[(0, 1.215, .28, .052), (0, 1.185, .40, .054), (0, 1.12, .485, .040), (0, 1.055, .500, .004)]], flat=.85, out=lambda p: (0, 1, .3))
mouth = lambda g: S(lambda P: (np.maximum(np.abs(P[:, 1] - 1.030 - 1.35 * P[:, 0] ** 2) - .030 - g + .10 * np.abs(P[:, 0]), np.maximum(np.abs(P[:, 0]) - .215, .12 - P[:, 2])) * .75).astype(F))
eye = lambda s: poly([(-.075, -.012), (-.020, -.040), (.052, -.034), (.082, .040), (.0, .018)], .030, (.108 * s, 1.185, .318), (0, .30, 0) if s > 0 else rotmat(0, -.30, 0) @ np.diag([-1., 1, 1]).astype(F), .003)
sock = lambda s: ellipsoid((.108 * s, 1.180, .318), (.090, .050, .050), rot=(0, .3 * s, .28 * s))
cap = S(lambda P: hd.grow(.022)(P)) & S(lambda P: (1.262 + .030 * tri(np.arctan2(P[:, 0], P[:, 2]) * 7) - P[:, 1] + .22 * np.clip(P[:, 2] - .10, 0, 1)) * .8)
knot = Locks([[(0, 1.36, .05, .060), (.02, 1.44, .0, .046), (-.03, 1.47, -.10, .036), (.05, 1.44, -.22, .003)], [(0, 1.36, .04, .050), (-.06, 1.45, .02, .032), (-.14, 1.46, -.04, .003)]], flat=.8, out=lambda p: (0, 1, 0))
add('head', [(hd.su(nose, .025) - mouth(0) - sock(1) - sock(-1), 'skin'), (hd.grow(-.030), 'void'), (eye(1), 'eye'), (eye(-1), 'eye'), (cap, 'cloth'), (knot, 'cloth'),
             (union(*[wedge((x, 1.066 + 1.35 * x * x, .312 - 1.2 * x * x), (x * 1.02, 1.012 + 1.35 * x * x, .325 - 1.2 * x * x), .020, .016, .003, .004, r=.002) for x in (-.15, -.095, -.036, .036, .095, .15)]), 'bone')],
    (-.32, .92, -.26), (.32, 1.52, .54), rigid('head'), tris=520, texel=1.5, h=.006)
jw = (ellipsoid((0, .985, .185), (.185, .055, .175)).su(wedge((0, .97, .24), (0, .955, .375), .10, .030, .060, .020), .03)) & S(lambda P: P[:, 1] - 1.012 - 1.2 * P[:, 0] ** 2)
tusk = Locks([[(s * .115, .985, .300, .034), (s * .150, 1.060, .335, .032), (s * .165, 1.150, .315, .020), (s * .150, 1.215, .285, .002)] for s in (1, -1)], out=lambda p: (0, 0, 1))
add('jaw', [(jw, 'skin'), (tusk, 'bone')], (-.22, .90, .0), (.22, 1.24, .42), rigid('jaw'), tris=170, texel=1.4, h=.006)

# ---- ears: two torn banners of skin
def ear(s):
    e = poly([(-.03, -.090), (.10, -.105), (.20, -.045), (.25, -.075), (.36, .055), (.40, .035), (.62, .245), (.34, .175), (.12, .120), (-.03, .080)], .021, (.185, 1.195, -.02), rotmat(-.75, .35, .0), .006)
    i = poly([(.02, -.050), (.10, -.060), (.21, .000), (.42, .130), (.14, .070), (.02, .045)], .026, (.185, 1.195, -.005), rotmat(-.75, .35, .0), .004)
    return [((a if s > 0 else a.flipx()), m) for a, m in ((e, 'skin'), (i, 'inner'))]
for n, s in (('L', 1), ('R', -1)): add('ear' + n, ear(s), *((.12, 1.02, -.36) if s > 0 else (-.84, 1.02, -.36), (.84, 1.50, .16) if s > 0 else (-.12, 1.50, .16)), rigid('ear' + n), tris=110, texel=1.0, h=.006)

# ---- hunched body in a torn wrap, belly out, rope and a paper charm
body = ellipsoid((0, .78, -.03), (.250, .200, .185), rot=(.35, 0, 0)).su(ellipsoid((0, .58, .055), (.190, .150, .165)), .10)
hem = lambda P: .315 + .075 * tri(np.arctan2(P[:, 0], P[:, 2]) * 9) + .030 * tri(np.arctan2(P[:, 0], P[:, 2]) * 4 + 1)
skirt = S(lambda P: ((np.maximum(np.abs(np.hypot(P[:, 0], P[:, 2] * 1.18) - np.interp(P[:, 1], [.24, .50, .56], [.275, .200, .185])) - .014, np.maximum(hem(P) - P[:, 1], P[:, 1] - .545))) * .75).astype(F))
vest = body.grow(.018) & S(lambda P: (.60 - .55 * P[:, 0] + .030 * tri(P[:, 0] * 42 + 1) - P[:, 1]) * .8)
rope = S(lambda P: (np.maximum(np.abs(np.hypot(P[:, 0] / .205, (P[:, 2] - .02) / .185) - 1) * .19 - .026 - .008 * np.abs(sin(P[:, 1] * 70 + np.arctan2(P[:, 0], P[:, 2]) * 9)), np.abs(P[:, 1] - .520) - .030) * .8).astype(F))
charm = poly([(-.052, -.110), (-.010, -.125), (.052, -.105), (.046, .085), (-.046, .085)], .008, (.075, .415, .262), (-.16, .10, .05), .002)
spw = lambda P: (lambda a: {'hips': 1 - a, 'spine': a})(step(.44, .62, P[:, 1]))
add('body', [(body, 'skin'), (vest, 'cloth'), (skirt, 'cloth'), (rope, 'bone'), (charm, 'charm')], (-.32, .20, -.33), (.32, 1.02, .34), spw, tris=520, texel=1.05, h=.007)

# ---- long arms, bandaged wrists, hands like rakes
def arm(s, fist):
    x = .31; up = cone((x, .90, 0), (x + .03, .66, .0), .072, .054).su(ellipsoid((x - .01, .92, 0), (.085, .078, .080)), .03).su(cone((x + .03, .66, 0), (x, .45, .03), .052, .064), .03)
    wr = union(*[torus((x + .012 - .004 * i, .555 - .048 * i, .012 + .007 * i), .060, .021, axis=(.1, 1, -.15 * i)) for i in range(3)])
    if fist: h = box((x, .385, .040), (.072, .068, .072), .022).su(wedge((x - .06, .41, .08), (x - .015, .355, .125), .024, .026, .020, .020), .01)
    else: h = box((x, .395, .035), (.060, .055, .052), .02).su(Locks([[(x + dx, .37, .035 + dz, .026), (x + dx * 1.7, .30, .055 + dz * 1.4, .023), (x + dx * 1.8, .225, .100 + dz, .003)] for dx, dz in ((-.042, .02), (0, .03), (.042, .02))] + [[(x - .05, .40, .06, .024), (x - .10, .35, .10, .020), (x - .085, .295, .14, .003)]], out=lambda p: (0, 0, 1)), .012)
    return [((a if s > 0 else a.flipx()), m) for a, m in ((up.su(h, .02), 'skin'), (wr, 'bone'))]
add('armL', arm(1, False), (.18, .19, -.12), (.44, 1.03, .20), rigid('armL'), tris=230, texel=1.0, h=.006)
add('armR', arm(-1, True), (-.44, .27, -.12), (-.18, 1.03, .20), rigid('armR'), tris=190, texel=1.0, h=.006)
pad = poly([(-.13, -.030), (.10, -.060), (.115, -.010), (0, .062), (-.12, .045)], .110, (-.345, .985, -.005), (0, 0, .42), .012)
spk = Locks([[(-.36, 1.02, z, .044), (-.43, 1.12, z * 1.3, .032), (-.455, 1.24, z * 1.6, .002)] for z in (-.055, .06)], out=lambda p: (0, 0, 1))
add('pad', [(pad, 'iron')], (-.51, .86, -.15), (-.18, 1.12, .15), rigid('armR'), tris=60, texel=.9, h=.007)
add('spikes', [(spk, 'bone')], (-.52, .97, -.17), (-.28, 1.27, .17), rigid('armR!1'), tris=60, texel=.8, h=.007)

# ---- short bowed legs, wrapped, with clawed feet
def leg(s):
    x = .12; l = cone((x, .45, 0), (x + .035, .26, .015), .092, .064).su(cone((x + .035, .26, .015), (x + .015, .09, -.01), .060, .048), .03)
    ft = poly([(-.075, 0), (.150, 0), (.165, .035), (.06, .090), (-.02, .125), (-.080, .06)], .052, (x + .015, 0, .01), SIDE, .016)
    cl = Locks([[(x + .015 + dx, .040, .125, .026), (x + .015 + dx * 1.35, .038, .195, .020), (x + .015 + dx * 1.5, .008, .250, .002)] for dx in (-.042, 0, .042)], out=lambda p: (0, 1, 0))
    wr = union(*[torus((x + .024 - .004 * i, .215 - .052 * i, .005 - .005 * i), .056, .021, axis=(.14 * (-1) ** i, 1, .1)) for i in range(3)])
    return [((a if s > 0 else a.flipx()), m) for a, m in ((l.su(ft, .025), 'skin'), (wr, 'bone'), (cl, 'bone'))]
for n, s in (('L', 1), ('R', -1)): add('leg' + n, leg(s), *((.0, -.01, -.12) if s > 0 else (-.26, -.01, -.12), (.26, .56, .28) if s > 0 else (.0, .56, .28)), rigid('leg' + n), tris=190, texel=.9, h=.006)

# ---- the cleaver: a slab of iron with one clean paper edge
U = lambda pts: [(a, b) for a, b in pts]
bl = poly(U([(-.055, .0), (.060, .0), (.235, .055), (.245, .130), (.225, .150), (.250, .175), (.262, .470), (.175, .610), (-.060, .555), (-.075, .30)]), .022, (-.31, .55, .04), SIDE, .004) - cyl((-.40, 1.02, .100), (-.22, 1.02, .100), .034)
edg = poly(U([(.225, .050), (.285, .085), (.295, .125), (.250, .150), (.298, .180), (.318, .480), (.190, .660), (.165, .605), (.250, .455), (.235, .180)]), .026, (-.31, .55, .04), SIDE, .003)
grip = cyl((-.31, .245, .04), (-.31, .57, .04), .034, .006); wrp = union(*[torus((-.31, .30 + .05 * i, .04), .036, .013, axis=(.12, 1, 0)) for i in range(5)])
add('blade', [(bl, 'iron'), (grip, 'iron'), (wrp, 'bone')], (-.38, .22, -.06), (-.24, 1.18, .33), rigid('weapon'), tris=170, texel=1.0, h=.006)
add('edge', [(edg, 'edge')], (-.35, .58, .16), (-.27, 1.23, .38), rigid('weapon!1'), tris=70, texel=1.0, h=.005)

# ---- elites: a crown of tusks
crown = union(S(lambda P: (np.maximum(np.abs(np.hypot(P[:, 0], P[:, 2] - .06) - .195) - .020, np.abs(P[:, 1] - 1.325) - .034) * .9).astype(F)), Locks([[(sin(a) * .195, 1.32, .06 + cos(a) * .195, .040), (sin(a) * .235, 1.44, .06 + cos(a) * .230, .030), (sin(a) * .215, 1.44 + h, .06 + cos(a) * .215, .002)] for a, h in ((0, .24), (1.05, .15), (-1.05, .15), (2.2, .12), (-2.2, .12), (PI, .10))], out=lambda p: (p[0], 0, p[2] - .06)))
add('crown', [(crown, 'gold')], (-.31, 1.26, -.24), (.31, 1.72, .36), rigid('head!2'), tris=150, texel=.7, h=.007)

SKIN, SKIN_D = 0x63b06a, 0x2f7a5c
def charm_m(c):
    r = ink(0xfff6e0, 0xe6d6b4, cav=.2)(c); x, y = c.P[:, 0] - .075, c.P[:, 1] - .415
    m = np.minimum(np.abs(x + .3 * y) - .008 - .008 * np.abs(sin(y * 40)), np.maximum(np.abs(y - .02 + .3 * x) - .011, np.abs(x) - .030)); r['rgb'] = np.where(((m < 0) & (np.abs(y + .015) < .075))[:, None], C(INK), r['rgb']); return r
def eye_m(c): g = np.where((c.P[:, 1] + .35 * np.abs(c.P[:, 0]) > 1.224)[:, None], C(0xffd23c), C(0xfff6c8)); return dict(rgb=g, emis=g)
MATS = dict(skin=ink(SKIN, SKIN_D, hi=0xb4e48a, tone_=.50, cav=.05, wl=1.25), inner=ink(0x2a5a52, 0x173a3c), void=lambda c: dict(rgb=np.tile(C(0x120d18), (len(c.P), 1))), eye=eye_m, bone=ink(BONE, 0xcdb892, wl=1.1), charm=charm_m,
            cloth=ink(0x2e2440, 0x171022, hi=0x6d5c88), iron=ink(0x3a3548, 0x1c1826, hi=0x8d86a0, wl=1.1), edge=ink(0xfff8e8, 0xcfc4b4, cav=.2), gold=ink(OCH, 0xb8661a, hi=0xffe9a0))
if __name__ == '__main__':
    mode, out = sys.argv[1], sys.argv[2]
    if mode == 'preview': preview([p for p in parts if p.name != 'crown'], MATS, out, h=.008, views=(('front', 0, 6), ('q', 38, 14), ('side', 100, 6), ('back', 205, 20)), size=(460, 460), center=(0, .72, 0), span=1.75)
    else: build(parts, MATS, BONES, out, res=512, h=.006, name='goblin_inkfire', maps=INKMAPS, lod=.5)      # ~1,700 triangles: two hundred of them share the screen
