import * as THREE from 'three';
import * as KIT from '../game/env/props.js';
import { patchEnv, mulberry32 } from '../game/env/common.js';
import { loadGLB, weldNormals } from './bodies.js';

// =====================================================================================
//  The sculpted Thornwood kit (art/forge/thornwood.py): one GLB, one atlas, one joint per prop.
//  Each recipe keeps the signature of env/props.js and first runs the original, so it consumes
//  exactly the same random numbers: trees, rocks and collisions stand where they always stood.
// =====================================================================================

let map = null, emissiveMap = null;
const pieces = {};

export async function loadKit() {
  const gltf = await loadGLB('thornwood.glb');
  let src = null;
  gltf.scene.traverse((o) => { if (o.isSkinnedMesh) src ??= o; });
  map = src.material.map; emissiveMap = src.material.emissiveMap;
  for (const t of [map, emissiveMap]) if (t) t.anisotropy = 8;
  const g = src.geometry, J = g.attributes.skinIndex, ix = g.index.array, byJoint = new Map();
  for (let t = 0; t < ix.length; t += 3) { const j = J.getX(ix[t]); let l = byJoint.get(j); if (!l) byJoint.set(j, l = []); l.push(ix[t], ix[t + 1], ix[t + 2]); }
  for (const [j, list] of byJoint) {
    const geo = new THREE.BufferGeometry();                         // PropBatch merges non-indexed triangles
    for (const [name, size] of [['position', 3], ['normal', 3], ['uv', 2]]) {
      const A = g.attributes[name], a = new Float32Array(list.length * size);
      list.forEach((v, i) => { for (let c = 0; c < size; c++) a[i * size + c] = A.getComponent(v, c); });
      geo.setAttribute(name, new THREE.BufferAttribute(a, size));
    }
    geo.setAttribute('color', new THREE.BufferAttribute(new Float32Array(list.length * 3).fill(1), 3));
    weldNormals(geo).computeBoundingBox();
    pieces[src.skeleton.bones[j].name] = geo;
  }
}

// A piece resized, turned and given wind (sway grows with the square of the height).
function piece(name, { s = 1, sx = 1, sz = 1, rot = 0, sway = 0, flutter = 0, h = 4 } = {}) {
  const g = pieces[name].clone();
  g.applyMatrix4(new THREE.Matrix4().makeRotationY(rot).premultiply(new THREE.Matrix4().makeScale(s * sx, s, s * sz)));
  const a = g.attributes.aSmooth, q = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), rot), v = new THREE.Vector3();
  for (let i = 0; i < a.count; i++) v.fromBufferAttribute(a, i).applyQuaternion(q).toArray(a.array, i * 3);
  const p = g.attributes.position, sw = new Float32Array(p.count * 2);
  for (let i = 0; i < p.count; i++) { const w = Math.min(1, Math.max(0, p.getY(i) / h)) ** 2; sw[i * 2] = sway * w; sw[i * 2 + 1] = flutter * w; }
  g.setAttribute('sway', new THREE.BufferAttribute(sw, 2));
  return g;
}

/** Recipes for one biome build. Variants cycle through the sculpts in call order. */
export function makeKit() {
  const n = {}, turn = mulberry32(99);
  const recipe = (orig, names, opt) => (rng, pal, o = {}) => {
    KIT[orig](rng, pal, o).dispose();
    const k = n[orig] = (n[orig] ?? -1) + 1, r = opt?.(o, k) ?? {};
    return piece((r.names ?? names)[k % (r.names ?? names).length], { rot: r.turn === false ? 0 : turn() * 6.28, ...r });
  };
  const tree = { sway: 0.10, flutter: 0.012, h: 5 };
  return {
    makeBroadleaf: recipe('makeBroadleaf', ['maple1', 'maple2', 'maple3'], (o, k) => ((o.size ?? 1) > 1.1 ? { ...tree, names: ['maple3'], s: 1.12 } : { ...tree, s: k === 2 ? 0.85 : 1 })),
    makePine: recipe('makePine', ['pine1', 'pine2'], (o, k) => ({ ...tree, s: k === 2 ? 0.86 : 1 })),
    makeBirch: recipe('makeBirch', ['thorn1', 'thorn2'], () => ({ ...tree, sway: 0.05 })),
    makeCanopy: recipe('makeCanopy', ['far1', 'far2', 'far3']),
    makeBush: recipe('makeBush', ['bush1', 'bush2', 'bush1'], (o) => (o.dots ? { names: ['bush3'], flutter: 0.01, h: 1 } : { flutter: 0.01, h: 1 })),
    makeFern: recipe('makeFern', ['fern1', 'fern2'], () => ({ sway: 0.05, flutter: 0.01, h: 0.7 })),
    makeRock: recipe('makeRock', ['rock1', 'rock2', 'rock3'], (o) => (o.flat ? { names: ['slab1', 'slab2'] } : (o.size ?? 1) > 1.2 ? { names: ['crag1', 'crag2'] } : {})),
    makeStump: recipe('makeStump', ['stump']),
    makeLog: recipe('makeLog', ['log'], (o) => ({ turn: false, sx: (o.length ?? 3.4) / 3.4 })),
    makeMushrooms: recipe('makeMushrooms', ['shroom1', 'shroom2']),
    makeReeds: recipe('makeReeds', ['reeds'], () => ({ sway: 0.12, h: 1.4 })),
    makeLilies: recipe('makeLilies', ['lily']),
    makeTent: recipe('makeTent', ['tent'], (o) => ({ turn: false, s: o.size ?? 1 })),
    makePalisade: recipe('makePalisade', ['palisade'], (o) => ({ turn: false, sx: (o.length ?? 4) / 4 })),
    makeTotem: recipe('makeTotem', ['totem'], () => ({ turn: false })),
    makeCampfire: recipe('makeCampfire', ['campfire'], () => ({ turn: false })),
    makeTrophy: recipe('makeTrophy', ['trophy'], () => ({ turn: false })),
    makeCrates: recipe('makeCrates', ['crates'], () => ({ turn: false })),
    makeBanner: recipe('makeBanner', ['banner'], () => ({ turn: false, sway: 0.05, h: 2.6 })),
  };
}

export function propMaterial({ fade = true, key = 'props' } = {}) {
  const m = new THREE.MeshLambertMaterial({ vertexColors: true, map, emissiveMap, emissive: 0xffffff });
  m.defines = { INK_WORLD: '0.55' };
  return patchEnv(m, { key: `ink-${key}`, sway: true, fade, cloud: false, haze: false, grade: false });
}

/** Brush outline for a chunk mesh: an inverted hull whose width swells and thins like a loaded brush. */
export function lineMaterial(width) {
  const m = new THREE.MeshLambertMaterial({ color: 0x000000, emissive: 0x0d0812, side: THREE.BackSide });
  return patchEnv(m, {
    key: `ink-line${width}`, sway: true, fade: true, cloud: false, haze: false, grade: false,
    vertexPars: 'attribute vec3 aSmooth;',
    vertexMain: `transformed += aSmooth * ${width.toFixed(4)} * (0.35 + 1.15 * envNoise(position.xz * 1.7 + position.y * 2.3)) * (1.0 - 0.35 * clamp(aSmooth.y, -1.0, 1.0));`,
  });
}
