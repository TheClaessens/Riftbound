"""Sculpt → game asset: sparse meshing, decimation, UV atlas, texture baking from the exact SDF,
smooth skin weights on the hero rig, GLB export. See art/README.md."""
import json, struct, io, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from numba import njit, prange
from skimage.measure import marching_cubes
from scipy import ndimage
import fast_simplification, xatlas, trimesh
from PIL import Image
from sdf import F, S, arr, length, fbm, noise, step, mix, smin

POOL = ThreadPoolExecutor(4)
hexc = lambda h: np.array([(h >> 16 & 255) / 255, (h >> 8 & 255) / 255, (h & 255) / 255], F)


def ev(sdf, P, n=60000):
    if len(P) <= n: return sdf(P).astype(F)
    return np.concatenate(list(POOL.map(lambda c: sdf(c).astype(F), [P[i:i + n] for i in range(0, len(P), n)])))


class Part:
    """layers: [(shape, material name)]. The part's surface is their union (smooth by k)."""
    def __init__(self, name, layers, lo, hi, weights, tris=1500, texel=1.0, k=0.0, h=None, xf=None):
        self.name, self.layers, self.lo, self.hi = name, layers, arr(lo), arr(hi)
        self.weights, self.tris, self.texel, self.k, self.h = weights, tris, texel, k, h
        self.xf = xf                      # (pivot, scale, offset): proportion pass applied after sculpting and painting
        def f(P):
            d = layers[0][0](P)
            for s, _ in layers[1:]: d = smin(d, s(P), k) if k else np.minimum(d, s(P))
            return d
        self.sdf = S(f)

    def world(self, P):
        if self.xf is None: return P
        c, k, o = self.xf; return ((P - arr(c)) * F(k) + arr(c) + arr(o)).astype(F)

    def which(self, P):
        """Layer index at each point, and the distance to the next layer (0 = on a seam between materials)."""
        if len(self.layers) == 1: return np.zeros(len(P), np.int32), np.full(len(P), 9, F)
        def f(P): d = np.stack([s(P) for s, _ in self.layers], 1); q = np.partition(d, 1, 1); return d.argmin(1).astype(np.int32), (q[:, 1] - q[:, 0]).astype(F)
        r = list(POOL.map(f, [P[i:i + 60000] for i in range(0, len(P), 60000)])); return np.concatenate([a for a, _ in r]), np.concatenate([b for _, b in r])


def grad(sdf, P, e=.0012):
    k = arr([[1, -1, -1], [-1, -1, 1], [-1, 1, -1], [1, 1, 1]])
    g = sum(k[i] * ev(sdf, P + k[i] * F(e))[:, None] for i in range(4))
    return g / (length(g)[:, None] + 1e-12)


def curvature(sdf, P, e):
    s = 0
    for a in range(3):
        for sg in (1, -1):
            o = np.zeros(3, F); o[a] = sg * e; s = s + ev(sdf, P + o)
    return s / F(6 * e)


def mesh(part, h):
    """Sparse marching cubes: only blocks near the surface are evaluated."""
    h = part.h or h; B = 8
    lo = part.lo - 2 * h; n = np.ceil((part.hi - lo + 2 * h) / (h * B)).astype(int)
    bi = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing='ij'), -1).reshape(-1, 3)
    c = (lo + (bi * B + (B - 1) / 2) * h).astype(F)
    d = ev(part.sdf, c)
    near = np.abs(d) < B * h * .87 * 1.35 + 2 * h
    vol = np.repeat(np.repeat(np.repeat(np.sign(d).reshape(*n).astype(F), B, 0), B, 1), B, 2)
    o = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing='ij'), -1).reshape(-1, 3)
    b = bi[near]
    idx = (b[:, None] * B + o[None]).reshape(-1, 3)
    vol[idx[:, 0], idx[:, 1], idx[:, 2]] = ev(part.sdf, (lo + idx * F(h)).astype(F))
    v, f, _, _ = marching_cubes(vol, 0.0, spacing=(h, h, h))
    v = (v + lo).astype(F); f = f[:, ::-1].astype(np.int64)       # outward winding
    return drop_crumbs(v, f)


def drop_crumbs(v, f, keep=.004):
    m = trimesh.Trimesh(v, f, process=False)
    lab = trimesh.graph.connected_component_labels(m.face_adjacency, node_count=len(f))
    cnt = np.bincount(lab); ok = cnt >= max(12, keep * len(f))
    f = f[ok[lab]]; u, inv = np.unique(f, return_inverse=True)
    return v[u], inv.reshape(-1, 3)


def signed_fix(v, f):
    vol = np.einsum('ij,ij->', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]]))
    return f if vol > 0 else f[:, ::-1]


# ---------------------------------------------------------------- painting
class Ctx:
    """What a material sees at each surface point."""
    def __init__(self, P, N, edge, form, ao, part, sel, seam): self.P, self.N, self.edge, self.form, self.ao, self.part, self.sel, self.seam = P, N, edge, form, ao, part, sel, seam
    def sub(self, m): return Ctx(self.P[m], self.N[m], self.edge[m], self.form[m], self.ao[m], self.part, self.sel[m], self.seam[m])


def shade(part, P, N, ao, mats, e1=.004, e2=.016):
    edge, form = curvature(part.sdf, P, e1), curvature(part.sdf, P, e2)
    (who, seam), n = part.which(P), len(P)
    rgb = np.zeros((n, 3), F); rough = np.full(n, .8, F); metal = np.zeros(n, F); emis = np.zeros((n, 3), F)
    c = Ctx(P, N, edge, form, ao, part, np.arange(n), seam)
    for i, (_, m) in enumerate(part.layers):
        s = who == i
        if not s.any(): continue
        r = mats[m](c.sub(s))
        rgb[s] = np.clip(r['rgb'], 0, 1); rough[s] = r.get('rough', .8); metal[s] = r.get('metal', 0); emis[s] = r.get('emis', 0)
    return rgb, rough, metal, emis


# ---------------------------------------------------------------- baking
@njit(cache=True)
def _raster(uv, F_, res, tri, bc):
    for t in range(F_.shape[0]):
        a, b, c = uv[F_[t, 0]], uv[F_[t, 1]], uv[F_[t, 2]]
        x0 = max(0, int(np.floor(min(a[0], b[0], c[0]) - 1))); x1 = min(res - 1, int(np.ceil(max(a[0], b[0], c[0]) + 1)))
        y0 = max(0, int(np.floor(min(a[1], b[1], c[1]) - 1))); y1 = min(res - 1, int(np.ceil(max(a[1], b[1], c[1]) + 1)))
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-12: continue
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px, py = x + .5, y + .5
                u = ((b[1] - c[1]) * (px - c[0]) + (c[0] - b[0]) * (py - c[1])) / den
                v = ((c[1] - a[1]) * (px - c[0]) + (a[0] - c[0]) * (py - c[1])) / den
                w = 1 - u - v
                if u >= -1e-4 and v >= -1e-4 and w >= -1e-4:
                    tri[y, x] = t; bc[y, x, 0] = u; bc[y, x, 1] = v; bc[y, x, 2] = w


def vnormals(v, f):
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n = np.zeros_like(v)
    for i in range(3): np.add.at(n, f[:, i], fn)
    return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)


def occlusion(scene, P, N, rays=48, R=.35, seed=1):
    """Short-range ambient occlusion, cosine-weighted, distance-attenuated."""
    rng = np.random.default_rng(seed); occ = np.zeros(len(P), F)
    t = np.where(np.abs(N[:, 1:2]) < .9, arr([[0, 1, 0]]), arr([[1, 0, 0]])); X = np.cross(t, N); X /= length(X)[:, None]; Y = np.cross(N, X)
    O = (P + N * F(.004)).astype(F)
    def one(i):
        u1 = (i + rng.random(len(P))) / rays; u2 = rng.random(len(P)); r = np.sqrt(u1); a = 2 * np.pi * u2
        D = (X * (r * np.cos(a))[:, None] + Y * (r * np.sin(a))[:, None] + N * np.sqrt(1 - u1)[:, None]).astype(F)
        dist = scene.run(O, D, dists=np.full(len(P), R, F), query='DISTANCE')
        return np.where(dist < R, 1 - dist / R, 0) ** .7
    for i in range(rays): occ += one(i)
    return np.clip(1 - occ / rays * 1.25, 0, 1)


def embree(v, f):
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    sc = rs.EmbreeScene(); TriangleMesh(sc, v[f].astype(F)); return sc


def collapse(v, f, want):
    """Blender's edge collapse: keeps volume and hard edges at very low budgets."""
    import bpy
    f = np.asarray(f, np.int32); me = bpy.data.meshes.new('d'); me.vertices.add(len(v)); me.vertices.foreach_set('co', np.asarray(v, F).ravel())
    me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype=np.int32)); me.update(calc_edges=True); me.validate()
    ob = bpy.data.objects.new('d', me); bpy.context.scene.collection.objects.link(ob); m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = want / len(f); m.use_collapse_triangulate = True
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; e.calc_loop_triangles(); a = np.empty(len(e.vertices) * 3, F); b = np.empty(len(e.loop_triangles) * 3, np.int32)
    e.vertices.foreach_get('co', a); e.loop_triangles.foreach_get('vertices', b); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me); return a.reshape(-1, 3), b.reshape(-1, 3)


def decimate(v, f, want):
    """To `want` triangles, or as close as the shape survives: a part that loses volume gets a bigger budget."""
    vol = lambda a, b: abs(np.einsum('ij,ij->', a[b[:, 0]].astype(float), np.cross(a[b[:, 1]], a[b[:, 2]])))
    v0 = vol(v, f)
    if len(f) > want * 8: v, f = fast_simplification.simplify(np.asarray(v, F), np.asarray(f, np.int32), target_reduction=1 - want * 8 / len(f), agg=3)
    for _ in range(6):
        if len(f) <= want: break
        a, b = collapse(v, f, want)
        if vol(a, b) > .93 * v0 or want < 100: return a, b
        want *= 1.4
    return v, f


def build(parts, mats, bones, out, res=2048, h=.004, name='hero', log=print, lod=1.0, maps=('rgb', 'orm', 'emi', 'nrm')):
    """parts → decimated, unwrapped, baked, skinned GLB. lod scales every part's triangle budget."""
    t0 = time.time(); low = []
    for p in parts:
        v, f = mesh(p, h); f = signed_fix(v, f)
        v, f = decimate(v, f, max(60, p.tris * lod))
        v, f = drop_crumbs(np.asarray(v, F), np.asarray(f, np.int64)); low.append((v, f))
    log(f'mesh {time.time() - t0:.0f}s, tris {sum(len(f) for _, f in low)}')
    at = xatlas.Atlas()
    for p, (v, f) in zip(parts, low): at.add_mesh(v * p.texel * (p.xf[1] if p.xf else 1), f.astype(np.uint32), vnormals(v, f).astype(F))
    co = xatlas.ChartOptions(); co.max_cost = 6.; co.max_iterations = 2
    po = xatlas.PackOptions(); po.resolution = res; po.padding = 6; po.bilinear = True; po.create_image = False
    at.generate(co, po)
    W, H = at.width, at.height; sc = res / max(W, H)
    log(f'atlas {W}x{H} util {at.utilization:.2f} charts {at.chart_count} {time.time() - t0:.0f}s')
    V, N, UV, FA, PI = [], [], [], [], []; base = 0
    for i, (v, f) in enumerate(low):
        vm, fi, uv = at[i]; n = vnormals(v, f)
        V.append(v[vm]); N.append(n[vm]); UV.append(uv * [W, H] * sc if uv.max() <= 1.001 else uv * sc); FA.append(fi.astype(np.int64) + base); PI.append(np.full(len(fi), i)); base += len(vm)
    V, N, UV, FA, PI = np.vstack(V).astype(F), np.vstack(N).astype(F), np.vstack(UV), np.vstack(FA), np.concatenate(PI)
    tri = np.full((res, res), -1, np.int32); bc = np.zeros((res, res, 3), F); _raster(UV.astype(np.float64), FA, res, tri, bc)
    ys, xs = np.nonzero(tri >= 0); T = tri[ys, xs]; b = bc[ys, xs]
    P = np.einsum('ij,ijk->ik', b, V[FA[T]]); Ni = np.einsum('ij,ijk->ik', b, N[FA[T]]); Ni /= length(Ni)[:, None]
    # ambient occlusion on a half-res subset, then blurred up
    vp = np.zeros(len(V), int); vp[FA.reshape(-1)] = np.repeat(PI, 3); VW = V.copy()
    for i, p in enumerate(parts): VW[vp == i] = p.world(V[vp == i])
    PW = np.einsum('ij,ijk->ik', b, VW[FA[T]])
    scn = embree(VW, FA); ao = np.ones((res, res), F)
    sub = (ys % 2 == 0) & (xs % 2 == 0)
    a = occlusion(scn, PW[sub].astype(F), Ni[sub].astype(F)); half = np.full((res // 2, res // 2), np.nan, F); half[ys[sub] // 2, xs[sub] // 2] = a
    m = np.isnan(half); half = half[tuple(ndimage.distance_transform_edt(m, return_distances=False, return_indices=True))]
    ao = ndimage.zoom(ndimage.gaussian_filter(half, .8), 2, order=1)[:res, :res]
    log(f'ao {time.time() - t0:.0f}s, texels {len(P)}')
    rgb = np.zeros((res, res, 3), F); orm = np.zeros((res, res, 3), F); emi = np.zeros((res, res, 3), F); nrm = np.zeros((res, res, 3), F); nrm[..., 2] = 1
    for i, p in enumerate(parts):
        s = PI[T] == i; Q = P[s].astype(F).copy(); n0 = Ni[s]
        for _ in range(2):                                        # snap the low-poly point to the true surface
            d = ev(p.sdf, Q); Q -= np.clip(d, -.02, .02)[:, None] * grad(p.sdf, Q)
        far = length(Q - P[s]) > .03; Q[far] = P[s][far]
        Nh = grad(p.sdf, Q); bad = np.einsum('ij,ij->i', Nh, n0) < .1; Nh[bad] = n0[bad]
        c, r, me, em = shade(p, Q, Nh, ao[ys[s], xs[s]], mats)
        rgb[ys[s], xs[s]] = c; emi[ys[s], xs[s]] = em
        orm[ys[s], xs[s]] = np.stack([ao[ys[s], xs[s]], r, me], 1)
        # tangent space exactly as three.js rebuilds it from uv derivatives
        t = T[s]; p0, p1, p2 = V[FA[t, 0]], V[FA[t, 1]], V[FA[t, 2]]; u0, u1, u2 = UV[FA[t, 0]], UV[FA[t, 1]], UV[FA[t, 2]]
        e1, e2, d1, d2 = p1 - p0, p2 - p0, u1 - u0, u2 - u0; det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; det = np.where(np.abs(det) < 1e-9, 1e-9, det)[:, None]
        du = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det; dv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det
        Tn = np.cross(dv, n0); Bn = np.cross(n0, du); sg = np.sign(np.einsum('ij,ij->i', np.cross(du, dv), n0))[:, None]; Tn *= sg; Bn *= sg
        sc_ = np.sqrt(np.maximum((Tn ** 2).sum(1), (Bn ** 2).sum(1)))[:, None] + 1e-12; Tn /= sc_; Bn /= sc_
        M = np.stack([Tn, Bn, n0], 2).astype(np.float64) + np.eye(3) * 1e-9
        x = np.linalg.solve(M, Nh[..., None].astype(np.float64))[..., 0]; x[:, 2] = np.maximum(x[:, 2], .15); x /= np.linalg.norm(x, axis=1)[:, None]
        nrm[ys[s], xs[s]] = np.stack([x[:, 0], -x[:, 1], x[:, 2]], 1)
    hole = tri < 0; ix = tuple(ndimage.distance_transform_edt(hole, return_distances=False, return_indices=True))
    rgb, orm, emi, nrm = rgb[ix], orm[ix], emi[ix], nrm[ix]
    log(f'paint {time.time() - t0:.0f}s')
    # skin weights
    J = np.zeros((len(V), 4), np.uint8); Wt = np.zeros((len(V), 4), F)
    bi = {b['name']: k for k, b in enumerate(bones)}
    for i, p in enumerate(parts):
        s = vp == i; w = np.zeros((s.sum(), len(bones)), F)
        for nme, val in p.weights(V[s]).items(): w[:, bi[nme]] += val
        o = np.argsort(-w, 1)[:, :4]; q = np.take_along_axis(w, o, 1); q /= q.sum(1)[:, None]; k = o.shape[1]; J[np.nonzero(s)[0], :k] = o; Wt[np.nonzero(s)[0], :k] = q
    write_glb(out, VW, N, UV / res, FA, J, Wt, bones, {k: v for k, v in dict(rgb=rgb, orm=orm, emi=emi, nrm=nrm).items() if k in maps}, name)
    log(f'done {time.time() - t0:.0f}s, {len(FA)} tris, {len(V)} verts → {out}')
    return dict(tris=len(FA), verts=len(V))


def png(a, q=None):
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)); b = io.BytesIO()
    if q: im.save(b, 'JPEG', quality=q, subsampling=0)
    else: im.save(b, 'PNG', optimize=True)
    return b.getvalue(), 'image/jpeg' if q else 'image/png'


def write_glb(path, V, N, UV, FA, J, W, bones, tex=None, name='hero', color=None, extra=None):
    """extra: {glTF attribute name: float array}."""
    blob = bytearray(); views, acc = [], []
    def view(b, target=None, stride=None):
        while len(blob) % 4: blob.append(0)
        views.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(b), **({'target': target} if target else {}), **({'byteStride': stride} if stride else {})}); blob.extend(b); return len(views) - 1
    def accessor(a, ctype, typ, target=34962, mm=False, norm=False, stride=None):
        d = {'bufferView': view(a.tobytes(), target, stride), 'componentType': ctype, 'count': len(a), 'type': typ}
        if mm: d['min'], d['max'] = [float(x) for x in a.min(0)], [float(x) for x in a.max(0)]
        if norm: d['normalized'] = True
        acc.append(d); return len(acc) - 1
    J, W = (np.pad(a, ((0, 0), (0, 4 - a.shape[1]))) for a in (J, W))      # one-bone props carry fewer influences
    bad = ~(length(N) > .5)                                                                                   # a zero normal is a NaN pixel, and bloom spreads it over the frame
    if bad.any(): N = N.copy(); N[bad] = [0, 1, 0]
    pad4 = lambda a: np.pad(a, ((0, 0), (0, 4 - a.shape[1])), constant_values=a.dtype.type(0)); unorm = lambda a, t: np.round(np.clip(a, 0, 1) * np.iinfo(t).max).astype(t)
    Wq = unorm(W / W.sum(1)[:, None], 'u1').astype(int); Wq[:, 0] += 255 - Wq.sum(1)                          # weights sum to exactly 1
    n8 = pad4(np.round(np.clip(N, -1, 1) * 127).astype('i1'))                                                 # KHR_mesh_quantization, padded to 4 bytes
    att = {'POSITION': accessor(V.astype('<f4'), 5126, 'VEC3', mm=True), 'NORMAL': accessor(n8, 5120, 'VEC3', norm=True, stride=4),
           'JOINTS_0': accessor(J.astype('u1'), 5121, 'VEC4'), 'WEIGHTS_0': accessor(Wq.astype('u1'), 5121, 'VEC4', norm=True)}
    if UV is not None: att['TEXCOORD_0'] = accessor(unorm(UV, '<u2'), 5123, 'VEC2', norm=True)
    if color is not None: att['COLOR_0'] = accessor(unorm(np.pad(color[:, :3], ((0, 0), (0, 1)), constant_values=1), '<u2'), 5123, 'VEC4', norm=True)
    for k, a in (extra or {}).items(): att[k] = accessor(unorm(a, 'u1'), 5121, 'VEC4', norm=True) if a.shape[1] == 4 else accessor(a.astype('<f4'), 5126, {1: 'SCALAR', 2: 'VEC2', 3: 'VEC3'}[a.shape[1]])
    idx = accessor(FA.reshape(-1).astype('<u4'), 5125, 'SCALAR', 34963)
    mat = {'name': name, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0 if tex is None else 1, 'roughnessFactor': 1}}
    images, textures = [], []
    if tex:
        def img(a, q):
            b, mime = png(a, q); images.append({'bufferView': view(b), 'mimeType': mime}); textures.append({'source': len(images) - 1, 'sampler': 0}); return {'index': len(textures) - 1}
        mat['pbrMetallicRoughness']['baseColorTexture'] = img(tex['rgb'], 90)
        if 'orm' in tex: t = img(tex['orm'], 82); mat['pbrMetallicRoughness']['metallicRoughnessTexture'] = t; mat['occlusionTexture'] = t
        if 'nrm' in tex: mat['normalTexture'] = img(tex['nrm'] * .5 + .5, 88)
        if 'emi' in tex and tex['emi'].max() > 0:
            e = np.asarray(Image.fromarray((np.clip(tex['emi'], 0, 1) * 255).astype(np.uint8)).resize([tex['emi'].shape[1] // 2] * 2, Image.BOX)) / 255.
            mat['emissiveTexture'] = img(e, 88); mat['emissiveFactor'] = [1, 1, 1]
    piv = np.array([b.get('pivot', [0, 0, 0]) for b in bones], float); names = [b['name'] for b in bones]
    par = [-1 if i == 0 else names.index(b.get('parent', 'root')) for i, b in enumerate(bones)]
    nodes = [{'name': n, 'translation': [float(x) for x in (piv[i] - (piv[par[i]] if par[i] >= 0 else 0))]} for i, n in enumerate(names)]
    for i, p in enumerate(par):
        if p >= 0: nodes[p].setdefault('children', []).append(i)
    ibm = np.tile(np.eye(4, dtype='<f4'), (len(bones), 1, 1)); ibm[:, 3, :3] = -piv
    skin = {'joints': list(range(len(bones))), 'skeleton': 0, 'inverseBindMatrices': accessor(ibm.reshape(len(bones), 16), 5126, 'MAT4', None)}
    nodes.append({'name': name, 'mesh': 0, 'skin': 0})
    g = {'asset': {'version': '2.0', 'generator': 'Riftbound art/forge'}, 'scene': 0, 'scenes': [{'nodes': [0, len(nodes) - 1]}], 'nodes': nodes, 'skins': [skin],
         'meshes': [{'name': name, 'primitives': [{'attributes': att, 'indices': idx, 'material': 0}]}], 'materials': [mat],
         'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    if images: g['images'], g['textures'], g['samplers'] = images, textures, [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}]
    while len(blob) % 4: blob.append(0)
    g['buffers'][0]['byteLength'] = len(blob)
    js = json.dumps(g, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as fh:
        fh.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(blob))); fh.write(struct.pack('<II', len(js), 0x4E4F534A)); fh.write(js)
        fh.write(struct.pack('<II', len(blob), 0x004E4942)); fh.write(blob)


# ---------------------------------------------------------------- weights
def rigid(b): return lambda P: {b: np.ones(len(P), F)}


def chain(names, pts, soft=.05):
    """Smooth weights along a limb: names[i] owns the span between joint planes pts[i-1]..pts[i]."""
    pts = [arr(p) for p in pts]
    def f(P):
        w = {}; rem = np.ones(len(P), F)
        for i, n in enumerate(names[:-1]):
            a = pts[i]; ax = pts[i + 1] - a if i + 1 < len(pts) else a - pts[i - 1]; ax = ax / np.linalg.norm(ax)
            t = step(-soft, soft, (P - a) @ ax); w[n] = w.get(n, 0) + rem * (1 - t); rem = rem * t
        w[names[-1]] = w.get(names[-1], 0) + rem
        return w
    return f


# ---------------------------------------------------------------- fast sculpt preview
def preview(parts, mats, path, h=.007, views=(('front', 25, 6),), size=(620, 800), center=(0, 1.08, 0), span=2.55, clay=False, samples=24, bg=(.33, .36, .40), gloss=True):
    """Meshes at a coarse voxel, paints vertices, path-traces a contact sheet in Blender Cycles."""
    import bpy
    t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    for p in parts:
        v, f = mesh(p, h); f = signed_fix(v, f); n = grad(p.sdf, v)
        if clay: col = np.full((len(v), 3), .55, F); r = np.full(len(v), .6); m = np.zeros(len(v)); e = np.zeros((len(v), 3))
        else: col, r, m, e = shade(p, v, n, np.ones(len(v), F), mats)
        blender_mesh(bpy, p.name, p.world(v), f, col, r, m, e)
    n = len(parts); t1 = time.time()
    ims = cycles(bpy, sc, views, size, center, span, samples, bg)
    sheet = Image.new('RGB', (size[0] * len(ims), size[1]))
    for i, im in enumerate(ims): sheet.paste(im, (size[0] * i, 0))
    sheet.save(path); print(f'preview {path}: sculpt {t1 - t0:.0f}s render {time.time() - t1:.0f}s')


def blender_mesh(bpy, name, v, f, col, r, m, e):
    me = bpy.data.meshes.new(name); vv = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)          # Y-up → Z-up
    me.from_pydata([], [], []); me.vertices.add(len(vv)); me.vertices.foreach_set('co', vv.astype(F).ravel())
    me.loops.add(len(f) * 3); me.loops.foreach_set('vertex_index', f.astype(np.int32).ravel()); me.polygons.add(len(f))
    me.polygons.foreach_set('loop_start', np.arange(0, len(f) * 3, 3, dtype=np.int32)); me.update(calc_edges=True); me.shade_smooth()
    for nme, a in (('Col', col), ('Emi', e), ('RM', np.stack([r, m, r * 0], 1))):
        at = me.attributes.new(nme, 'FLOAT_COLOR', 'POINT'); lin = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4) if nme == 'Col' else a
        at.data.foreach_set('color', np.hstack([lin, np.ones((len(a), 1))]).astype(F).ravel())
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    mt = bpy.data.materials.get('vc')
    if not mt:
        mt = bpy.data.materials.new('vc'); mt.use_nodes = True; nt = mt.node_tree; b = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED')
        def attr(k): q = nt.nodes.new('ShaderNodeAttribute'); q.attribute_name = k; return q
        nt.links.new(attr('Col').outputs['Color'], b.inputs['Base Color']); s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(attr('RM').outputs['Color'], s.inputs[0])
        nt.links.new(s.outputs[0], b.inputs['Roughness']); nt.links.new(s.outputs[1], b.inputs['Metallic'])
        nt.links.new(attr('Emi').outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 3
    me.materials.append(mt)


def cycles(bpy, sc, views, size, center, span, samples, bg):
    import math, tempfile, os
    sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.samples = samples; cy.use_denoising = True; cy.max_bounces = 3; cy.device = 'CPU'
    sc.render.resolution_x, sc.render.resolution_y = size; sc.render.threads_mode = 'AUTO'; sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bgn = next(x for x in w.node_tree.nodes if x.type == 'BACKGROUND'); bgn.inputs[0].default_value = (*bg, 1); bgn.inputs[1].default_value = .9
    def sun(rot, e, c, ang=.15):
        l = bpy.data.lights.new('s', 'SUN'); l.energy = e; l.color = c; l.angle = ang; o = bpy.data.objects.new('s', l); o.rotation_euler = rot; sc.collection.objects.link(o); return o
    key = sun((0, 0, 0), 3.2, (1, .93, .82)); rim = sun((0, 0, 0), 2.2, (.7, .82, 1))
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = span * max(1, size[0] / size[1]); sc.collection.objects.link(cam); sc.camera = cam
    out = []
    for nme, yaw, pitch, *z in views:
        c = center; 
        if z: cam.data.ortho_scale = z[0] * max(1, size[0] / size[1]); c = z[1] if len(z) > 1 else center
        else: cam.data.ortho_scale = span * max(1, size[0] / size[1])
        a, b = math.radians(yaw), math.radians(pitch); d = 8
        cam.location = (c[0] + d * math.sin(a) * math.cos(b), -c[2] - d * math.cos(a) * math.cos(b), c[1] + d * math.sin(b)); cam.rotation_euler = (math.pi / 2 - b, 0, a)
        key.rotation_euler = (math.radians(48), 0, a - .75); rim.rotation_euler = (math.radians(62), 0, a + 2.6)
        fn = os.path.join(tempfile.mkdtemp(), 'r.png'); sc.render.filepath = fn; bpy.ops.render.render(write_still=True); out.append(Image.open(fn).convert('RGB'))
    return out
