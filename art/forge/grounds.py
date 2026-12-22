"""A patch of each concept's world for the hero to stand on: python grounds.py a|b|c out.glb"""
import sys, numpy as np
from sdf import *
from forge import Part, rigid, build
import paint as pt
from paint import C, lerp

PI = np.pi; V = lambda *a: np.array(a, float); ROOT = [dict(name='root')]
polar = lambda P: (np.hypot(P[:, 0], P[:, 2]), np.arctan2(P[:, 0], P[:, 2]))
flat = lambda P: np.stack([P[:, 0], P[:, 2] * 0 + 7.3, P[:, 2]], 1).astype(F)
def wedge(a, b, wa, da, wb, db, up=(0, 0, 1), r=.008): a, b = V(*a), V(*b); return box((a + b) / 2, (wa, np.linalg.norm(b - a) / 2, da), r, rot=frame(b - a, up), taper=(wb / wa, db / da))
def tufts(at, n, h, spread, w, rng, lean=.5):
    ch = []
    for _ in range(n):
        a = rng.uniform(0, 2 * PI); d = V(np.sin(a), 0, np.cos(a)); b = V(*at) + d * rng.uniform(0, spread); k = h * rng.uniform(.6, 1.15); ch.append([(*b, w), (*(b + d * k * lean * .35 + V(0, k * .55, 0)), w * .8), (*(b + d * k * lean + V(0, k, 0)), .001)])
    return Locks(ch, flat=.6, n=5)


def world_a(out):
    rng = np.random.default_rng(4)
    def rad(th): return 1.10 + .07 * np.sin(th * 3 + 1) + .05 * np.sin(th * 7)
    def stones(P):
        q = flat(P); d1, d2, i = cells(q, 3.1, 5); r, th = polar(P); g = np.clip((d2 - d1) / .22, 0, 1); top = -.004 - .050 * (1 - g) ** 2.2 + .016 * (((i * 7.31) % 1) - .5) + .006 * noise(q, 7, 2) - .05 * np.clip((r - .8) / .35, 0, 1) ** 2
        return (np.maximum(np.maximum(P[:, 1] - top, r - rad(th) - .035 * (g - .5)), -.20 - P[:, 1]) * .62).astype(F)
    def earth(P): r, th = polar(P); y = np.clip(-P[:, 1] / .62, 0, 1); return (np.maximum(np.maximum(r - rad(th) * (1 - y ** 1.6) ** .75 * .97 - .05 * noise(P, (6, 2.5, 6), 3) - .02 * noise(P, 16, 4), P[:, 1] + .07), -.62 - P[:, 1]) * .55).astype(F)
    def moss(P):
        q = flat(P); d1, d2, i = cells(q, 3.1, 5); r, th = polar(P); m = fbm(q, 1.7, 3, 8) + .95 * np.clip((r - .62) / .45, 0, 1) - .34 + .22 * (1 - np.clip((d2 - d1) / .25, 0, 1))
        top = -.035 + .075 * np.clip(m, 0, .8) ** .7 + .010 * noise(P, 32, 6) - .05 * np.clip((r - .85) / .3, 0, 1) ** 2; return (np.maximum(np.maximum(P[:, 1] - top, r - rad(th) - .045 - .025 * noise(P, 9, 7)), -.13 - .06 * noise(P, (12, 1, 12), 9) - P[:, 1]) * .5).astype(F)
    parts = [Part('ground', [(S(stones), 'stone'), (S(earth), 'earth'), (S(moss), 'moss')], (-1.35, -.66, -1.35), (1.35, .08, 1.35), rigid('root'), tris=5200, texel=1.0, h=.011)]
    st = V(-.72, 0, -.66); col = cyl(st + V(0, -.05, 0), st + V(.02, .50, -.01), .185, .02, .165).disp(lambda P: -.014 * np.abs(np.sin(np.arctan2(P[:, 0] - st[0], P[:, 2] - st[2]) * 6)) ** .5 + .006) - S(lambda P: (.40 + .22 * (P[:, 0] - st[0]) + .10 * noise(P, 5, 3) - P[:, 1]) * .7)
    foot = box(st + V(0, .035, 0), (.235, .055, .235), .018, rot=(0, .35, 0)); blk = box((.80, .055, -.62), (.17, .105, .12), .02, rot=(.12, .7, .2)).disp(lambda P: .008 * noise(P, 12, 3)); crown = extrude(V([-.095, -.055], [.095, -.055], [.115, .05], [.058, .012], [0, .105], [-.058, .012], [-.115, .05]) if 0 else np.array([[-.095, -.055], [.095, -.055], [.115, .05], [.058, .012], [0, .105], [-.058, .012], [-.115, .05]]) * .9, .02, st + V(.105, .235, .148), (0, .62, 0), round=.004)
    vine = tube([(-.90, .03, -.50), (-.86, .12, -.47), (-.74, .20, -.475), (-.61, .28, -.50), (-.545, .36, -.60), (-.58, .42, -.72)], .012); leaf = Locks([[(*(p := V(*q)), .010), (*(p + V(dx, .035, .035)), .022), (*(p + V(dx * 2.1, .045, .055)), .001)] for q, dx in (((-.86, .12, -.47), -.03), ((-.80, .165, -.472), .03), ((-.70, .22, -.48), -.02), ((-.64, .265, -.49), .035), ((-.56, .345, -.57), .03), ((-.55, .38, -.64), .02))], flat=.4)
    parts.append(Part('ruin', [(col, 'stone'), (foot, 'stone'), (blk, 'stone'), (crown, 'gold'), (vine, 'grass'), (leaf, 'grass')], (-1.02, -.12, -.98), (1.04, .58, -.36), rigid('root'), tris=2400, texel=1.3, h=.006))
    g = [tufts((np.sin(a) * r, -.03, np.cos(a) * r), 9, h, .055, .013, rng) for a, r, h in ((.55, .96, .20), (.9, .93, .15), (-1.0, .98, .19), (2.4, .92, .26), (-2.5, .60, .16), (1.9, 1.0, .20), (-1.6, .97, .17), (3.0, .95, .22), (-.35, 1.01, .13))]
    caps, stems, dots = [], [], []
    for x, z, s in ((.80, .40, 1.0), (.90, .27, .7), (.71, .50, .55), (-.86, .28, .8), (-.93, .16, .5)):
        c = V(x, .125 * s, z); stems.append(cone((x, -.05, z), c, .024 * s, .016 * s)); caps.append(ellipsoid(c, (.062 * s, .050 * s, .062 * s)) & S(lambda P, c=c: c[1] - .010 - P[:, 1])); dots += [sphere(c + V(np.sin(a) * .045, .028, np.cos(a) * .045) * s, .010 * s) for a in (0, 1.6, 3.0, 4.5)]
    fl = [sphere((np.sin(a) * r, .125, np.cos(a) * r), .017) for a, r in ((.50, .95), (.60, 1.0), (.9, .95), (-1.02, 1.0), (-.98, .94), (1.9, 1.0), (-1.6, .98))]
    parts.append(Part('flora', [(union(*g), 'grass'), (union(*stems), 'linen'), (union(*caps), 'cap'), (union(*dots), 'linen'), (union(*fl), 'petal')], (-1.2, -.10, -1.15), (1.2, .30, 1.2), rigid('root'), tris=4200, texel=1.2, h=.006))
    mats = dict(stone=pt.cloth(0x5d6070, 0x969485, 0xd6cba8, 0x2c2e3c, 0xf2e6c0, blot=.3), earth=pt.cloth(0x2c1d1c, 0x57392b, 0x8a5f40, 0x170f12, 0xb98a5c), moss=pt.cloth(0x2c4a26, 0x5f8a30, 0xaecb4e, 0x182c20, 0xd8e878, blot=.3), grass=pt.cloth(0x2f5a2a, 0x74a236, 0xcfe05c, 0x1b3622, 0xecf490),
                cap=pt.cloth(0x8c1c14, 0xd8401c, 0xff8a40, 0x4a0f12, 0xffc080), linen=pt.cloth(0xb8a684, 0xe8dab4, 0xfff8e0, 0x6a5648, 0xffffff), petal=pt.cloth(0xd89028, 0xffc83c, 0xfff0a0, 0x8a5014, 0xffffff), gold=pt.metal(0xa86a1c, 0xe0a83c, 0xffe08a, 0x5a3212, 0xfff4c0, rough=.42, m=.5))
    build(parts, mats, ROOT, out, res=1024, h=.01, name='ground_hearthforged')


def world_c(out):
    from concept_c import ink, burn, INK, BONE, VERM, OCH
    def splat(th): s = np.abs(np.sin(th * 5.5 + .8)) ** 9 * (.40 + .25 * np.sin(th * 2.3)) + np.abs(np.sin(th * 9.5 + 2.1)) ** 14 * .28; return 1.02 + .05 * np.sin(th * 3) + s
    def pool(P): r, th = polar(P); return (np.maximum(r - splat(th), np.abs(P[:, 1] + .100) - .012 - .035 * np.clip(1.15 - r, 0, 1)) * .30).astype(F)
    drops = union(*[ellipsoid((np.sin(a) * r, -.100, np.cos(a) * r), (s, .014, s * 1.3), rot=(0, a, 0)) for a, r, s in ((.3, 1.55, .035), (.42, 1.72, .020), (1.5, 1.5, .04), (-.8, 1.62, .045), (-1.1, 1.5, .02), (2.2, 1.7, .03), (-2.4, 1.6, .04), (3.0, 1.6, .025))])
    def slab(P):
        q = flat(P); d1, d2, i = cells(q, 1.75, 11); r, th = polar(P); g = d2 - d1; h = ((i * 5.17) % 1); top = -.002 - .030 * h * (r > .5) + (.06 * h - .02) * np.clip(r - .55, 0, 1) * 2
        return (np.maximum(np.maximum(np.maximum(P[:, 1] - top, .042 - g * .55), r - .98 - .10 * ((i * 9.7) % 1) + .04 * noise(q, 4, 3)), -.10 - P[:, 1]) * .55).astype(F)
    under = S(lambda P: (np.maximum(polar(P)[0] - .90, np.abs(P[:, 1] + .070) - .030) * .9).astype(F))
    parts = [Part('ground', [(S(pool), 'black'), (drops, 'black'), (S(slab), 'rock'), (under, 'hot')], (-1.80, -.14, -1.80), (1.80, .10, 1.80), rigid('root'), tris=5000, texel=1.0, h=.012)]
    sp = [((-.62, -.12, -.66), (-.98, .78, -1.00), .17, .10), ((-.88, -.12, -.40), (-1.28, .42, -.56), .13, .08), ((-.30, -.12, -.88), (-.46, .50, -1.20), .14, .08), ((.76, -.12, -.62), (1.10, .40, -.86), .15, .09), ((.94, -.12, -.30), (1.26, .16, -.40), .10, .07), ((.90, -.12, .50), (1.10, .10, .62), .09, .06)]
    rocks = union(*[wedge(a, b, w, d, w * .10, d * .12, (-b[2], 0, b[0]), .004).disp(lambda P: .012 * noise(P, 7, 5), .9) for a, b, w, d in sp])
    pole = union(cone((.66, -.10, -.78), (.80, 1.16, -.92), .020, .013), wedge((.70, 1.14, -.98), (.89, 1.12, -.85), .011, .011, .009, .009))
    def flag(P):
        o = arr([.795, 1.10, -.915]); d = arr([.80, 0, -.60]); q = P - o; u = q @ d; w = q @ arr([.60, 0, .80]); y = q[:, 1] + .16 * u * u; z = w - .050 * np.sin(u * 9 + 1) - .02 * np.sin(y * 9 + u * 4)
        e = np.maximum(np.maximum(-u, y), np.maximum(-.40 + .20 * u - .10 * (np.abs(np.sin(u * 17)) - .5) - y, u - .52 - .12 * (np.abs(np.sin(y * 21 + 1)) - .5))); return (np.maximum(np.abs(z) - .008, e) * .6).astype(F)
    parts.append(Part('blades', [(rocks, 'rock'), (pole, 'black'), (S(flag), 'flag')], (-1.40, -.14, -1.38), (1.45, 1.22, .75), rigid('root'), tris=2600, texel=.95, h=.007))
    fq = lambda P: np.clip(((P - arr([.795, 1.10, -.915])) @ arr([.80, 0, -.60]) - .20) / .36, 0, 1)
    mats = dict(black=ink(0x161020, 0x0c0812, hi=0x3a2c4c), rock=ink(0xd9c7a6, 0x9c8690, hi=0xfff6de, cav=.03, wl=1.3), hot=lambda c: dict(rgb=np.tile(C(VERM), (len(c.P), 1)), emis=np.tile(C(VERM), (len(c.P), 1))), flag=burn(ink(VERM, 0xb51d14, hi=0xff8248), fq, f=14))
    build(parts, mats, ROOT, out, res=1024, h=.01, name='ground_inkfire', maps=('rgb', 'emi'))


def world_b(out):
    from glass import Vitrail, V3, hx, LEAD, GILT, GILT_LO, BRASS
    g = Vitrail(ROOT); R = rotmat(-PI / 2, 0, 0); up = lambda r, a, y=0.: V3(r * np.sin(a), y, r * np.cos(a)); rng = np.random.default_rng(2)
    COL = dict(gold=hx(0xffb42c), ruby=hx(0xc4121c), rose=hx(0xe8406a), violet=hx(0x5a1c8c), cobalt=hx(0x1a34c4), teal=hx(0x1a86c8), sky=hx(0x6ac0f0), green=hx(0x1a8a5a))
    def pane(pts, col, heat, y=-.012, d=.014):                       # pts: (r, angle)
        g.prism([(r * np.sin(a), -r * np.cos(a)) for r, a in pts], d, (0, y, 0), R, COL[col] * (.85 + .3 * rng.random()), 'root', (heat, .8, rng.random(), 1), .10)
        q = [up(r, a, y + .004) for r, a in pts]; g.tube(q, .0095, LEAD, 'root', 4, closed=True)
    n = 12; s = 2 * PI / n; H = lambda r: float(np.clip(1.0 - r * .72, .16, 1))
    for k in range(6): a = k * s * 2; pane([(.02, a), (.20, a - s * .92), (.27, a), (.20, a + s * .92)], 'gold', .92)
    for k in range(n):
        a = k * s; pane([(.27, a - s * .5), (.27, a + s * .5), (.42, a + s * .42), (.53, a), (.42, a - s * .42)], ('ruby', 'rose')[k % 2], H(.4))
        pane([(.45, a + s * .44), (.56, a + s * .06), (.70, a + s * .16), (.76, a + s * .5), (.70, a + s * .84), (.56, a + s * .94), (.45, a + s * .56)], ('violet', 'cobalt')[k % 2], H(.62)); pane([(.58, a), (.70, a + s * .10), (.82, a), (.70, a - s * .10)], 'gold', .74)
        pane([(.84, a + s * .02), (.73, a + s * .14), (.79, a + s * .5), (.73, a + s * .86), (.84, a + s * .98), (.98, a + s * .82), (1.0, a + s * .5), (.98, a + s * .18)], ('cobalt', 'teal')[k % 2], H(.9)); pane([(.86, a), (.98, a + s * .13), (1.0, a), (.98, a - s * .13)], 'ruby', .50)
    for r, w, c in ((.275, .011, GILT_LO), (1.02, .026, GILT), (1.12, .018, BRASS)): g.ring((0, 0, 0), r, w, c, 'root', n=60, sides=6)
    prof = [(.02, -.03), (1.10, -.03), (1.13, -.02), (1.15, -.06), (1.10, -.10), (1.12, -.20), (.98, -.26), (.30, -.30), (0, -.30)]; g.lathe(prof, (0, 0, 0), (0, 1, 0), LEAD * 1.1, 'root', 48)
    for k in range(48): a = (k + .5) * 2 * PI / 48; g.gem(up(1.125, a, -.185), up(1.125, a, -.095), .022, COL[('ruby', 'cobalt', 'gold', 'violet')[k % 4]], 'root', 5, .5, .35)
    for k, (a, h) in enumerate(((PI - 1.15, .62), (PI - .72, .86), (PI + .72, .86), (PI + 1.15, .62))):         # candle spires behind him
        b, t = up(1.07, a, -.02), up(1.07, a, h); g.tube([b, t], [.020, .012], BRASS, 'root', 6)
        for q in (.0, .30, .62, .94): g.ball(b * (1 - q) + t * q, .032 - .008 * q, GILT, 'root', 8, 6, (1, .7, 1))
        for i in range(5): v = 2 * PI * i / 5; o = up(.055, v); g.gem(t + o * .55, t + o * 1.15 + V3(0, .13, 0), .017, COL['violet' if i % 2 else 'cobalt'], 'root', 5, .45, .4)
        g.gem(t + V3(0, .01, 0), t + V3(0, .25, 0), .036, COL['gold'], 'root', 6, .32, .95)
    g.save(out, 'ground_prismglass', {})


if __name__ == '__main__': dict(a=world_a, b=world_b, c=world_c)[sys.argv[1]](sys.argv[2])
