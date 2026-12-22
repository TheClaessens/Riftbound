"""Inkfire Thornwood: the prop kit. One GLB, one atlas; every prop is a joint of the same name, so src/ink/kit.js can cut it apart again.
Big things are sculpted small and exported through xf, which keeps ink lines equally bold on a pine and on a mushroom."""
import sys, numpy as np
from sdf import *
from forge import Part, rigid, build, preview
from paint import C, lerp
from concept_c import ink, wedge, poly, INK, BONE, OCH, INKMAPS

PI = np.pi; sin, cos = np.sin, np.cos
V = lambda *a: np.array(a, float)
tri = lambda x: np.abs(((x / PI) % 2) - 1)
parts = []
def prop(name, layers, lo, hi, scale=1.0, tris=300, texel=1.0, h=.008):
    """scale: world metres per sculpt unit. texel: relative texture density in the world."""
    parts.append(Part(name, layers, lo, hi, rigid(name), tris=tris, texel=texel, h=h, xf=((0, 0, 0), scale, (0, 0, 0))))

def leafpad(c, R, H, n, seed, tilt=(0, 0, 0), jag=.24):
    """A cut-paper cushion of leaves: domed on top, hollow below, torn into points around the rim."""
    c = arr(c); M = rotmat(*tilt); ph = seed * 1.7
    def f(P):
        q = (P - c) @ M; r = np.hypot(q[:, 0], q[:, 2]); th = np.arctan2(q[:, 0], q[:, 2])
        rim = R * (1 - jag * tri(th * n + ph) ** 1.2 - .10 * tri(th * (n * 2 + 1) + ph * 2)); t = np.clip(r / rim, 0, 1.4)
        top = H * (1 - t ** 2.0) - .20 * H * tri(th * n + ph) * t; bot = -.35 * H * (1 - t * t) - .30 * H * t
        return (np.maximum(np.maximum(q[:, 1] - top, bot - q[:, 1]) * .62, (r - rim) * .72)).astype(F)
    return S(f)
def limb(*pts, flat=1.0): return ([list(p) for p in pts], flat)

# ---------------------------------------------------------------- crooked maples: black wood, cinnabar cushions (sculpted at 1 : 5)
def maple(name, trunk, pads, seed, tris=760, scale=5.0):
    w = Locks([limb(*t) for t in trunk], n=7, k=.012, ridges=3, amp=.22, out=lambda p: (.3, .1, 1))
    roots = Locks([[(sin(a) * .02, .10, cos(a) * .02, .034), (sin(a) * .075, .028, cos(a) * .075, .030), (sin(a) * .15, -.02, cos(a) * .15, .008)] for a in np.linspace(0, 2 * PI, 6)[:-1] + seed], k=.01, out=lambda p: (0, 1, 0))
    th = Locks([[(*b, .013), (*(V(*b) + V(*d) * .06), .002)] for b, d in ((trunk[0][1][:3], (.8, .5, .3)), (trunk[0][2][:3], (-.8, .5, -.4)), (trunk[0][1][:3], (-.5, .3, .8)), (trunk[0][2][:3], (.3, .4, -.9)))])
    prop(name, [(w.su(roots, .02).su(th, .006), 'wood'), (union(*[leafpad(c, R, H, n, seed + i, tl) for i, (c, R, H, n, tl) in enumerate(pads)]), 'leaf')], (-.58, -.03, -.58), (.60, 1.16, .58), scale, tris, 1.0, .0085)
maple('maple1', [[(0, -.02, 0, .062), (.03, .22, .01, .048), (-.05, .46, -.02, .038), (.03, .72, .02, .024), (.05, .90, .02, .008)], [(-.03, .42, -.01, .030), (-.18, .56, .05, .020), (-.30, .66, .08, .006)], [(.0, .55, .0, .026), (.17, .66, -.08, .018), (.30, .72, -.12, .006)], [(.0, .50, .0, .022), (.06, .60, .18, .014), (.10, .66, .28, .005)]],
      [((.03, .92, .02), .27, .15, 5, (0, 0, .05)), ((-.27, .66, .08), .23, .12, 5, (.05, 0, .18)), ((.29, .74, -.12), .24, .12, 5, (0, 0, -.16)), ((.10, .66, .27), .19, .10, 4, (.18, 0, 0)), ((-.06, .74, -.26), .21, .11, 5, (-.18, 0, 0))], .3)
maple('maple2', [[(0, -.02, 0, .058), (-.05, .20, .02, .046), (.05, .42, .0, .036), (.12, .66, -.02, .022), (.10, .84, .0, .007)], [(.04, .40, .0, .030), (-.12, .56, -.04, .020), (-.26, .72, -.05, .006)], [(.08, .52, .0, .024), (.24, .58, .10, .016), (.34, .60, .15, .005)]],
      [((.10, .86, .0), .25, .14, 5, (0, 0, -.08)), ((-.25, .74, -.05), .26, .13, 6, (0, 0, .16)), ((.33, .62, .14), .20, .10, 4, (.08, 0, -.18)), ((.00, .62, .24), .17, .09, 4, (.2, 0, 0))], 1.1, 660)
maple('maple3', [[(0, -.02, 0, .072), (.05, .20, -.01, .058), (.02, .42, .02, .046), (-.06, .66, .0, .030), (-.03, .92, .0, .008)], [(.03, .38, .01, .036), (.22, .54, .06, .024), (.40, .62, .10, .006)], [(.0, .46, .0, .030), (-.20, .60, .10, .020), (-.36, .66, .16, .006)], [(-.04, .60, .0, .024), (.05, .76, -.20, .014), (.08, .82, -.30, .005)], [(.02, .44, .02, .024), (.06, .54, .22, .016), (.08, .60, .34, .005)]],
      [((-.03, .98, .0), .28, .15, 6, (0, 0, .04)), ((.37, .64, .09), .24, .12, 5, (0, 0, -.14)), ((-.33, .68, .15), .24, .12, 5, (.06, 0, .15)), ((.09, .84, -.27), .23, .12, 5, (-.15, 0, 0)), ((.07, .62, .33), .20, .10, 5, (.16, 0, 0)), ((-.22, .80, -.20), .19, .10, 4, (-.1, 0, .1))], 2.3, 880, 6.0)

# ---------------------------------------------------------------- bare thorn trees: nothing but spikes (sculpted at 1 : 5)
def thorn(name, limbs, seed):
    rng = np.random.default_rng(seed); w = Locks([limb(*t) for t in limbs], n=7, k=.010, ridges=3, amp=.2, out=lambda p: (.3, .1, 1)); sp = []
    for t in limbs:
        q = spline(np.array(t, float), 6)
        for j in range(3, len(q) - 2, 3): a = rng.random() * 6.28; d = V(cos(a), .55, sin(a)); d /= np.linalg.norm(d); r = q[j][3]; sp.append([(*q[j][:3], r * .72), (*(q[j][:3] + d * (r + .065)), .002)])
    lv = [leafpad(V(*t[-1][:3]) + V(0, .0, 0), .085, .05, 4, seed + i, (.2 * (-1) ** i, 0, .2)) for i, t in enumerate(limbs[1:])]
    prop(name, [(w.su(Locks(sp, n=2), .006), 'wood'), (union(*lv), 'leaf')], (-.50, -.03, -.45), (.52, 1.24, .45), 5.0, 560, .9, .0085)
thorn('thorn1', [[(0, -.02, 0, .046), (.05, .24, .0, .036), (-.03, .50, .02, .028), (.06, .78, .0, .018), (.02, 1.08, .0, .003)], [(.02, .32, .0, .026), (.20, .46, .06, .017), (.26, .64, .10, .010), (.40, .74, .10, .003)], [(-.01, .52, .01, .020), (-.18, .62, -.06, .013), (-.22, .80, -.10, .007), (-.34, .90, -.08, .003)], [(.05, .74, .0, .014), (.16, .86, -.10, .009), (.18, 1.0, -.16, .003)]], 4)
thorn('thorn2', [[(0, -.02, 0, .044), (-.06, .22, .02, .034), (.02, .46, .0, .026), (-.08, .72, .0, .016), (-.12, .98, .02, .003)], [(-.02, .36, .0, .024), (-.20, .48, .08, .016), (-.32, .50, .16, .009), (-.40, .62, .18, .003)], [(.0, .50, .0, .018), (.16, .60, .06, .012), (.20, .78, .10, .007), (.32, .84, .10, .003)]], 9)

# ---------------------------------------------------------------- pines: four torn skirts of slate ink (sculpted at 1 : 5)
def pine(name, tiers, lean, seed):
    def skirt(y0, y1, R, n, i):
        def f(P):
            cx = lean * P[:, 1] ** 2; x, z = P[:, 0] - cx, P[:, 2]; r = np.hypot(x, z); th = np.arctan2(x, z); j = tri(th * n + seed + i * 1.3); t = (P[:, 1] - y0) / (y1 - y0); prof = R * np.clip(1 - t, 0, 1.3) ** 1.15 * (1 - .26 * j)
            return (np.maximum(np.maximum((r - prof) * .60, (P[:, 1] - y1) * .7), (y0 + .075 * j + .10 * (R - r) - P[:, 1]) * .62)).astype(F)
        return S(f)
    tr = Locks([[(0, -.02, 0, .050), (.01 + lean * .05, .20, 0, .036), (lean * .3, .55, 0, .022), (lean * 1.0, 1.0, 0, .006)]], out=lambda p: (0, 0, 1)); rt = Locks([[(0, .07, 0, .026), (sin(a) * .11, -.015, cos(a) * .11, .005)] for a in (0.4, 2.4, 4.4)])
    prop(name, [(tr.su(rt, .015), 'wood'), (union(*[skirt(*t, i) for i, t in enumerate(tiers)]), 'pine')], (-.42, -.03, -.42), (.46, 1.20, .42), 5.0, 560, .95, .0085)
pine('pine1', [(.20, .56, .36, 5), (.40, .74, .29, 5), (.58, .93, .22, 4), (.76, 1.15, .15, 4)], .06, .2)
pine('pine2', [(.24, .62, .32, 5), (.50, .88, .25, 4), (.72, 1.12, .17, 4)], -.10, 1.4)

# ---------------------------------------------------------------- the forest beyond: single wash shapes
for k, (pads, m) in enumerate((([((0, .42, 0), .50, .42, 5, (0, 0, 0)), ((.30, .24, .16), .32, .30, 5, (0, 0, -.1))], 'farleaf'), ([((0, .36, 0), .48, .36, 6, (0, 0, .05)), ((-.28, .26, .10), .34, .28, 4, (0, 0, .1))], 'farpine'), ([((0, .46, .02), .42, .48, 5, (0, 0, 0))], 'farpine'))):
    prop(f'far{k + 1}', [(union(*[leafpad(c, R, H, n, k + i, tl, .18) for i, (c, R, H, n, tl) in enumerate(pads)]), m)], (-.70, .0, -.56), (.70, 1.02, .56), 5.0, 90, .35, .016)

# ---------------------------------------------------------------- shrubs, ferns, reeds, mushrooms, lilies
prop('bush1', [(leafpad((0, .05, 0), .46, .50, 6, .3, jag=.20) | leafpad((.28, .02, .16), .34, .34, 5, 1.2, jag=.2) | leafpad((-.26, .02, .20), .30, .30, 5, 2.2, jag=.2), 'bush')], (-.62, -.05, -.52), (.68, .62, .58), 1.75, 200, 1.0, .012)
prop('bush2', [(leafpad((-.10, .04, 0), .42, .44, 6, .9, jag=.22) | leafpad((.24, .02, -.10), .36, .38, 5, 2.0, jag=.22), 'bush')], (-.60, -.05, -.52), (.66, .56, .52), 1.75, 160, 1.0, .012)
berries = union(*[sphere((sin(a) * r, y, cos(a) * r), .040) for a, r, y in ((.2, .30, .33), (1.4, .22, .42), (2.5, .33, .29), (3.6, .25, .40), (4.7, .32, .31), (5.6, .14, .49))])
prop('bush3', [(leafpad((0, .04, 0), .48, .46, 7, .5, jag=.22), 'bush'), (berries, 'bone')], (-.54, -.05, -.54), (.54, .60, .54), 1.75, 240, 1.1, .012)
def fern(name, n, seed, L=.46):
    rng = np.random.default_rng(seed); ch = []
    for i in range(n): a = 2 * PI * i / n + rng.random() * .4; l = L * (.8 + .4 * rng.random()); d = V(sin(a), 0, cos(a)); ch.append([(*(d * .02), .016), (*(d * l * .35 + V(0, .26, 0)), .040), (*(d * l * .75 + V(0, .30, 0)), .034), (*(d * l * 1.1 + V(0, .14, 0)), .002)])
    prop(name, [(Locks(ch, n=3, flat=2.6, out=lambda p: (0, 1, .01)), 'fern')], (-.66, -.03, -.66), (.66, .42, .66), 1.5, 190, .9, .011)
fern('fern1', 7, 1); fern('fern2', 6, 5, .50)
rng = np.random.default_rng(8)
prop('reeds', [(Locks([[(x, -.03, z, .020), (x * 1.15, .28, z * 1.15, .022), (x * 1.5 + b, .55 + hh, z * 1.5, .002)] for x, z, b, hh in zip(rng.uniform(-.17, .17, 7), rng.uniform(-.17, .17, 7), rng.uniform(-.14, .14, 7), rng.uniform(-.1, .12, 7))], n=2, flat=1.8), 'fern'),
               (union(*[cone((x, y, z), (x * 1.03, y + .13, z), .022, .020) for x, y, z in ((.05, .50, .02), (-.08, .58, -.05), (.0, .43, .09))]), 'wood')], (-.34, -.05, -.34), (.34, .74, .34), 2.0, 170, .8, .010)
def shrooms(name, at):
    st = union(*[cone((x, -.03, z), (x * 1.05, .20 * s, z), .045 * s, .032 * s) for x, z, s in at]); cp = union(*[ellipsoid((x * 1.05, .19 * s, z), (.125 * s, .105 * s, .125 * s)) & S(lambda P, y=.17 * s: y - P[:, 1]) for x, z, s in at])
    dt = union(*[sphere((x * 1.05 + sin(a) * .075 * s, .265 * s, z + cos(a) * .075 * s), .022 * s) for x, z, s in at for a in (.5, 2.6, 4.6)]); prop(name, [(st, 'bone'), (cp, 'cap'), (dt, 'bone')], (-.36, -.04, -.36), (.36, .36, .36), 1.1, 200, 1.3, .008)
shrooms('shroom1', ((0, 0, 1.15), (.19, .08, .70), (-.15, .12, .55))); shrooms('shroom2', ((.02, -.04, .85), (-.18, .02, 1.0), (.12, .16, .60)))
pad = lambda c, r, a: S(lambda P: (lambda x, z: (np.maximum(np.maximum(np.hypot(x, z) - r, np.abs(P[:, 1] - .02) - .030), .035 - np.abs(np.arctan2(x, z) - a) * np.hypot(x, z)) * .8))(P[:, 0] - c[0], P[:, 2] - c[1]).astype(F))
prop('lily', [(pad((0, 0), .30, .6), 'lily'), (pad((.42, .22), .20, -1.2), 'lily'), (pad((-.30, .34), .17, 2.2), 'lily'), (leafpad((.04, .04, -.02), .13, .10, 5, .4, jag=.4), 'bone')], (-.52, -.03, -.34), (.66, .20, .56), 1.7, 150, .8, .011)

# ---------------------------------------------------------------- rocks split along hard planes
def rock(name, blades, scale, tris, seed, y0=-.10):
    r = union(*[wedge(a, b, w, d, w * t, d * t, (-b[2] + .01, 0, b[0] + .3), .006).disp(lambda P: .016 * noise(P, 6, seed), .9) for a, b, w, d, t in blades])
    prop(name, [(r & plane(y0), 'rock')], (-.66, -.16, -.62), (.66, 1.0, .62), scale, tris, .9, .011)
plane = lambda y: S(lambda P: y - P[:, 1])
rock('rock1', [((-.05, -.12, 0), (-.16, .58, -.06), .25, .22, .32), ((.20, -.12, .06), (.34, .36, .08), .20, .19, .35), ((-.26, -.12, .20), (-.40, .22, .26), .17, .15, .4)], 1.65, 110, 5)
rock('rock2', [((.05, -.12, 0), (.16, .50, .04), .28, .22, .30), ((-.24, -.12, -.06), (-.36, .30, -.10), .21, .19, .35)], 1.75, 80, 7)
rock('rock3', [((0, -.12, 0), (.02, .40, .02), .34, .27, .50), ((.30, -.12, .16), (.42, .16, .20), .17, .15, .45), ((-.28, -.12, -.16), (-.38, .20, -.22), .19, .15, .4)], 1.75, 110, 9)
rock('crag1', [((0, -.12, 0), (-.10, .86, -.05), .24, .21, .16), ((.24, -.12, .08), (.38, .56, .12), .19, .17, .22), ((-.27, -.12, .12), (-.42, .42, .20), .17, .15, .28), ((.05, -.12, .26), (.10, .30, .40), .17, .13, .35)], 2.7, 170, 3)
rock('crag2', [((.06, -.12, 0), (.20, .74, .06), .27, .22, .18), ((-.22, -.12, -.10), (-.40, .52, -.16), .21, .18, .25), ((-.10, -.12, .24), (-.16, .26, .38), .19, .14, .4)], 2.7, 140, 6)
def slab(name, seed):
    def f(P): r = np.maximum(np.abs(P[:, 0] * .82 + P[:, 2] * .1), np.abs(P[:, 2])) + .32 * np.minimum(np.abs(P[:, 0]), np.abs(P[:, 2])); return (np.maximum(np.maximum(r - .46 - .06 * noise(P, 3, seed), P[:, 1] - .15 - .03 * P[:, 0] * seed), -.10 - P[:, 1]) * .8).astype(F)
    prop(name, [(S(f), 'rock')], (-.72, -.14, -.62), (.72, .26, .62), 2.4, 60, .9, .013)
slab('slab1', 1); slab('slab2', 2)

# ---------------------------------------------------------------- stump and fallen log
rings = lambda ax, o: (lambda P: .006 * (np.abs(sin(np.linalg.norm((P - arr(o))[:, [i for i in range(3) if i != ax]], axis=1) * 60)) < .22))
stu = cone((0, -.10, 0), (.02, .46, .0), .27, .21).su(Locks([[(sin(a) * .10, .14, cos(a) * .10, .080), (sin(a) * .28, .03, cos(a) * .28, .060), (sin(a) * .44, -.06, cos(a) * .44, .010)] for a in (.3, 1.7, 2.9, 4.2, 5.3)]), .05)
cutp = lambda P: P[:, 1] - (.36 + .10 * P[:, 0] - .05 * P[:, 2])
prop('stump', [(stu & S(cutp), 'wood'), ((stu.grow(-.032)) & S(lambda P: cutp(P) - .006), 'cut'), (Locks([[(.05, .30, -.16, .05), (.07, .52, -.18, .03), (.05, .66, -.17, .003)]]), 'wood')], (-.50, -.12, -.50), (.50, .70, .50), 1.15, 180, 1.0, .011)
lg = cone((-.86, .16, 0), (.86, .19, .03), .21, .17).disp(lambda P: .014 * np.abs(sin(np.arctan2(P[:, 1] - .17, P[:, 2]) * 5 + P[:, 0] * 3)), .9); ends = S(lambda P: np.abs(P[:, 0] + .10 * (P[:, 1] - .17)) - .84)
prop('log', [(lg & ends, 'wood'), (cone((-.90, .16, 0), (.90, .19, .03), .165, .128) & S(lambda P: ends(P) - .008), 'cut'), (Locks([[(.25, .28, .02, .060), (.34, .50, .05, .040), (.40, .66, .06, .003)], [(-.30, .28, .0, .050), (-.40, .42, -.12, .030), (-.46, .52, -.20, .003)]]), 'wood')], (-1.0, -.10, -.36), (1.0, .72, .34), 1.95, 220, 1.0, .013)

# ---------------------------------------------------------------- the goblin camp: black poles, paper hides, jade rags
pole = lambda a, b, r=.016: cone(a, b, r, r * .72)
def tent(P):
    x, y, z = P.T; w = .50 * (1 - y / .86) + .02; ridge = np.maximum(np.abs(x) - w - .02 * sin(z * 20) * (1 - y), np.abs(z) - .46 - .05 * tri(y * 22)); return (np.maximum(np.maximum(ridge, y - .84), .02 + .02 * tri(x * 30 + z * 24) - y) * .62).astype(F)
door = S(lambda P: (np.maximum(np.abs(P[:, 0]) - .17 * (1 - P[:, 1] / .62), np.maximum(P[:, 1] - .60, .20 - P[:, 2])) * .7).astype(F))
prop('tent', [(S(tent) - door, 'hide'), (S(tent).grow(-.03), 'void'), (union(*[pole((s * .55, -.05, z), (-s * .10, 1.06, z), .022) for s in (1, -1) for z in (.44, -.44)], pole((0, .86, -.60), (0, .86, .62), .020)), 'wood'), (Locks([[(0, .84, z, .02), (.06, .72, z + .02, .034), (.02, .60, z + .03, .028), (.07, .50, z + .02, .002)] for z in (.56,)], flat=2.4), 'jade')], (-.62, -.06, -.66), (.62, 1.12, .68), 2.7, 420, 1.0, .011)
stk = [wedge((x, -.05, 0), (x * 1.01, h_, .02 * (-1) ** i), .080, .055, .072, .050, r=.008).su(cone((x * 1.01, h_ - .02, .02 * (-1) ** i), (x * 1.01, h_ + .20, .02 * (-1) ** i), .074, .003), .01) for i, (x, h_) in enumerate(zip(np.linspace(-.90, .90, 9), .80 + .10 * np.sin(np.arange(9) * 2.3)))]
prop('palisade', [(union(*stk), 'wood'), (union(pole((-.98, .28, -.07), (.98, .33, -.07), .030), pole((-.98, .62, -.07), (.98, .58, -.07), .030)), 'wood'), (union(*[box((x, y, -.06), (.018, .045, .060), .006) for x in (-.62, .0, .62) for y in (.30, .60)]), 'bone')], (-1.04, -.06, -.14), (1.04, 1.14, .12), 2.0, 420, .8, .012)
face = box((0, .62, .0), (.115, .17, .10), .02, taper=(.86, .9)); eyes = union(*[box((s * .052, .66, .10), (.030, .013, .03), .003, rot=(0, 0, .45 * s)) for s in (1, -1)]); mth = S(lambda P: (np.maximum(np.abs(P[:, 1] - .555 - 2.0 * P[:, 0] ** 2) - .020, np.maximum(np.abs(P[:, 0]) - .085, .06 - P[:, 2])) * .7).astype(F))
prop('totem', [((face - eyes - mth) | wedge((0, -.05, 0), (0, .50, 0), .075, .070, .085, .080), 'wood'), (face.grow(-.02), 'void'), (Locks([[(s * .10, .74, 0, .040), (s * .26, .80, .0, .034), (s * .33, .96, .0, .020), (s * .28, 1.10, .0, .002)] for s in (1, -1)]), 'bone'), (union(*[torus((0, y, 0), .100, .018) for y in (.14, .19, .40)]), 'jade'), (eyes.grow(-.004), 'jade')], (-.40, -.06, -.16), (.40, 1.14, .18), 2.75, 380, 1.0, .010)
lgs = union(*[cone((sin(a) * .34, -.01, cos(a) * .34), (sin(a) * .05, .16, cos(a) * .05), .050, .036) for a in np.linspace(0, 2 * PI, 6)[:-1]]); stn = union(*[box((sin(a) * .46, .03, cos(a) * .46), (.085, .075, .065), .02, rot=(0, a, .1)) for a in np.linspace(.3, .3 + 2 * PI, 10)[:-1]])
prop('campfire', [(lgs, 'wood'), (stn, 'rock'), (ellipsoid((0, .02, 0), (.24, .06, .24)), 'coal')], (-.62, -.08, -.62), (.62, .28, .62), 1.55, 300, 1.0, .011)
skull = ellipsoid((0, .84, .05), (.085, .080, .095)).su(box((0, .77, .11), (.045, .045, .060), .015), .03) - union(*[ellipsoid((s * .038, .835, .135), (.024, .022, .030)) for s in (1, -1)])
prop('trophy', [(pole((0, -.05, 0), (.02, .82, 0), .026), 'wood'), (skull, 'bone'), (Locks([[(s * .06, .89, .03, .026), (s * .17, .93, .02, .021), (s * .20, 1.06, .02, .002)] for s in (1, -1)]), 'bone'), (Locks([[(.02, .70, .03, .022), (.05, .58, .05, .032), (.02, .46, .05, .026), (.06, .36, .06, .002)]], flat=2.4), 'jade')], (-.26, -.06, -.12), (.26, 1.10, .22), 2.3, 220, 1.0, .009)
crt = lambda c, r, s: [(box(c, (s, s, s), .010, rot=(0, r, 0)), 'cut'), (union(*[box(V(*c) + rotmat(0, r, 0) @ V(a * s, b * s, 0), (.018, .018, s * 1.06), .004, rot=(0, r, 0)) for a in (-1, 1) for b in (-1, 1)], *[box(V(*c) + rotmat(0, r, 0) @ V(0, b * s, a * s), (s * 1.06, .018, .018), .004, rot=(0, r, 0)) for a in (-1, 1) for b in (-1, 1)], *[box(V(*c) + rotmat(0, r, 0) @ V(a * s, 0, b * s), (.018, s, .018), .004, rot=(0, r, 0)) for a in (-1, 1) for b in (-1, 1)]), 'wood')]
prop('crates', [*crt((-.34, .16, .05), .2, .17), *crt((.10, .14, .28), -.3, .14), (ellipsoid((.22, .12, -.16), (.17, .15, .15)).su(cone((.22, .24, -.16), (.24, .34, -.15), .05, .07), .03), 'hide')], (-.60, -.06, -.42), (.48, .44, .54), 1.6, 300, .9, .011)
def flag(P):
    x, y, z = P.T; zz = z - .025 * sin(x * 20 + 1) - .015 * sin(y * 14); e = np.maximum(np.maximum(-x, y - .98 + .10 * x), np.maximum(.46 + .10 * tri(x * 38) + .22 * x - y, x - .30 + .03 * tri(y * 26))); return (np.maximum(np.abs(zz) - .010, e) * .6).astype(F)
prop('banner', [(pole((0, -.05, 0), (.0, 1.08, 0), .020), 'wood'), (pole((-.05, 1.0, 0), (.32, .97, 0), .014), 'wood'), (S(flag), 'flag'), (cone((0, 1.06, 0), (0, 1.20, 0), .026, .002), 'bone')], (-.10, -.06, -.10), (.38, 1.22, .10), 2.55, 200, 1.2, .009)

JADE, JADE_D = 0x4f9a63, 0x2a6650
def flagm(c):
    r = ink(JADE, JADE_D, hi=None)(c); x, y = c.P[:, 0] - .15, c.P[:, 1] - .76; n = .012 * noise(c.P, 40, 4)          # two brushed tusks and a slash
    a = np.minimum(np.abs(np.hypot(x - .10, y - .10) - .13) - .022 * np.clip(1 + y * 6, .1, 1), np.abs(np.hypot(x + .10, y - .10) - .13) - .022 * np.clip(1 + y * 6, .1, 1)); a = np.maximum(a, np.maximum(y - .07, np.abs(x) - .11)); b = np.maximum(np.abs(y + .115 + .25 * x) - .014, np.abs(x) - .10)
    r['rgb'] = np.where((np.minimum(a, b) + n < 0)[:, None], C(INK), r['rgb']); return r
def cutm(c):
    r = ink(0xdcc49a, 0xb89468, wl=1.2)(c); q = np.minimum(np.hypot(c.P[:, 0], c.P[:, 2]), np.hypot(c.P[:, 1] - .17, c.P[:, 2])) if False else np.hypot(c.P[:, 2], np.where(np.abs(c.N[:, 0]) > .7, c.P[:, 1] - .17, c.P[:, 0])); r['rgb'] = np.where((np.abs(sin(q * 62 + noise(c.P, 9, 3))) < .20)[:, None], C(0x5a3a30), r['rgb']); return r
def coal(c): q = noise(c.P, 16, 2); g = np.where((q > .15)[:, None], C(0xffb01c), C(0xf0381c)); return dict(rgb=np.where((q > -.25)[:, None], g, C(INK)), emis=np.where((q > -.25)[:, None], g, 0.))
L = dict(cav=.055, wl=2.0)                 # props are seen smaller than heroes: bolder lines
MATS = dict(wood=ink(0x2a2130, 0x140e1a, hi=0x74637e, **L), leaf=ink(0xad3a2e, 0x7e2530, hi=0xcf6248, stroke=(30, 12, 30), tone_=.36, dry=.7, **L), pine=ink(0x5b6c6e, 0x3a4853, hi=0x9aaaa2, stroke=(34, 10, 34), tone_=.36, dry=.7, **L), bush=ink(0x97a08a, 0x6f7a74, hi=0xc2c6a8, stroke=(16, 7, 16), tone_=.40, dry=.5, cav=.09, wl=1.3), farleaf=ink(0xd7a78c, 0xc48e78, cav=.2, dry=.3), farpine=ink(0xb3b0a4, 0x9c9c98, cav=.2, dry=.3),
            fern=ink(0x7c8778, 0x566260, hi=0xa9b294, cav=.12, wl=1.2), bone=ink(BONE, 0xd0bc98, **L), cap=ink(0x8a6a86, 0x5c4262, hi=0xc0a0b4, **L), lily=ink(0x6f8288, 0x4c5c68, hi=0xa8b6b4, cav=.2), rock=ink(0xcdbca0, 0x988490, hi=0xfff6de, cav=.03, wl=1.6), cut=cutm, hide=ink(0xe2cfa8, 0xb89c78, hi=0xfff4da, **L),
            jade=ink(JADE, JADE_D, hi=0x9ad08a, **L), flag=flagm, coal=coal, void=lambda c: dict(rgb=np.tile(C(INK), (len(c.P), 1))))
BONES = [dict(name='root')] + [dict(name=p.name, pivot=[0, 0, 0]) for p in parts]
if __name__ == '__main__':
    mode, out = sys.argv[1], sys.argv[2]
    if mode == 'build': build(parts, MATS, BONES, out, res=2048, name='thornwood_inkfire', maps=INKMAPS)
    else:                                                               # contact sheet: chosen props side by side
        sel = [p for p in parts if p.name in sys.argv[3].split(',')]; x = 0; W = float(sys.argv[4]) if len(sys.argv) > 4 else 1.4
        for p in sel: p.xf = ((0, 0, 0), 1.0, (x, 0, 0)); x += W
        preview(sel, MATS, out, h=.013, views=(('iso', 20, 38),), size=(1500, 520), center=((x - W) / 2, .45, 0), span=x / 2.88 + .15, samples=12)
