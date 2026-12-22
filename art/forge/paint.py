"""Hand-painted surface kit: every material is value-shifted by form, cavities, worn edges and brush noise."""
import numpy as np
from sdf import F, arr, fbm, noise, cells, step, mix, length

C = lambda h: arr([(h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255])
def lerp(a, b, t): return a + (b - a) * np.asarray(t, F)[:, None]


def tone(c, lo, mid, hi, form=.30, brush=.16, blot=.22, stroke=(46, 13, 46), poster=.45, seed=0, bias=0.0):
    """Three-colour ramp driven by facing, large blots and directional brush strokes, softly posterised."""
    P, N = c.P, c.N
    b = noise(P, stroke, seed) * .6 + noise(P, arr(stroke) * 2.3, seed + 3) * .4
    t = .5 + bias + form * N[:, 1] + .10 * N[:, 2] + blot * fbm(P, 5, 3, seed + 9) + brush * b
    q = (np.floor(t * 7 + .5 + .35 * b)) / 7; t = np.clip(t + (q - t) * poster, 0, 1)
    return np.where((t < .5)[:, None], lerp(C(lo), C(mid), step(0, .5, t)), lerp(C(mid), C(hi), step(.5, 1, t)))


def finish(c, rgb, deep, worn, cav=1.0, wear=1.0, ao=.75, wn=.55, seed=0):
    """Cavity paint, broken edge highlights, occlusion tinted toward `deep`."""
    n = noise(c.P, 38, seed + 21) * .5 + noise(c.P, 90, seed + 22) * .5
    k = np.clip(-c.edge * 7 - .10, 0, 1) * .8 + np.clip(-c.form * 3.2 - .05, 0, 1) * .55
    rgb = lerp(rgb, C(deep), np.clip(k * cav, 0, .92))
    e = step(.05, .20, c.edge + n * wn * .07) * wear + step(.08, .28, c.form + n * .05) * wear * .35
    rgb = lerp(rgb, C(worn), np.clip(e, 0, .95))
    o = 1 - np.clip(c.ao, 0, 1)
    return lerp(rgb, C(deep) * .75, np.clip(o * ao, 0, .9)), np.clip(e, 0, 1), np.clip(k, 0, 1)


def cloth(lo, mid, hi, deep, worn, **kw):
    def f(c):
        rgb, e, k = finish(c, tone(c, lo, mid, hi, **kw), deep, worn, wear=.55)
        return dict(rgb=rgb, rough=np.full(len(rgb), .92, F))
    return f


def leather(lo, mid, hi, deep, worn, scuff=.5, rough=.62, **kw):
    def f(c):
        rgb = tone(c, lo, mid, hi, stroke=(30, 30, 30), **kw)
        s = step(.25, .75, fbm(c.P, 24, 3, 5)) * scuff; rgb = lerp(rgb, C(hi), s * .5)
        d1, d2, _ = cells(c.P, 120, 2); rgb = rgb * (1 - .16 * (1 - step(.0, .22, d2 - d1)))[:, None]
        rgb, e, k = finish(c, rgb, deep, worn)
        return dict(rgb=rgb, rough=np.clip(rough - .15 * e + .2 * k, .2, 1))
    return f


def metal(lo, mid, hi, deep, worn, rough=.38, patina=None, soot=.0, m=.85, **kw):
    def f(c):
        kw2 = dict(form=.34, brush=.12, blot=.28, stroke=(18, 18, 18)); kw2.update(kw)
        rgb = tone(c, lo, mid, hi, **kw2); r = np.full(len(rgb), rough, F) + .12 * fbm(c.P, 14, 3, 4)
        rgb, e, k = finish(c, rgb, deep, worn, wear=1.0)
        met = np.full(len(rgb), m, F)
        if patina is not None:
            p = np.clip(k * 1.1 + step(.18, .5, fbm(c.P, 7, 4, 31)) * .55 - e, 0, .85); rgb = lerp(rgb, C(patina), p); r += p * .4; met *= 1 - p * .8
        if soot: s = step(.0, .6, fbm(c.P, 5, 4, 77) + soot - .3); rgb = lerp(rgb, C(0x17131a), s * .7 * (1 - e)); r += s * .3
        return dict(rgb=rgb, rough=np.clip(r - .1 * e, .12, 1), metal=np.clip(met, 0, 1))
    return f


def skin(lo, mid, hi, deep, blush):
    def f(c):
        rgb = tone(c, lo, mid, hi, form=.26, brush=.08, blot=.16, stroke=(26, 26, 26), poster=.3)
        b = step(-.05, .4, noise(c.P, 16, 3)) * .25 + step(.05, .25, c.form) * .45; rgb = lerp(rgb, C(blush), np.clip(b, 0, .6))
        rgb, e, k = finish(c, rgb, deep, hi, wear=.35)
        return dict(rgb=rgb, rough=np.full(len(rgb), .62, F))
    return f


def ember(core=0xfff0b0, hot=0xff8a24, cool=0xb01a08, crust=0x1c1012, f0=26, amt=1.0, crustiness=.5):
    """Burning coal: glowing cracks under a dark crust."""
    def f(c):
        d1, d2, i = cells(c.P, f0, 3); g = 1 - step(.02, .30, d2 - d1); h = np.clip(g + .35 * fbm(c.P, 30, 3, 6) + (1 - crustiness) - .5, 0, 1)
        glow = np.where((h < .5)[:, None], lerp(C(cool), C(hot), h * 2), lerp(C(hot), C(core), h * 2 - 1))
        return dict(rgb=lerp(C(crust)[None], C(hot), h * .4), rough=np.full(len(h), .9, F), emis=glow * (h ** 1.4 * amt)[:, None])
    return f


def flat_glow(col, amt=1.0):
    return lambda c: dict(rgb=np.tile(C(col), (len(c.P), 1)), rough=np.full(len(c.P), .3, F), emis=np.tile(C(col) * amt, (len(c.P), 1)))
