import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { defineCreature } from '../game/creatures/rig.js';

// =====================================================================================
//  Sculpted bodies on the game's own creature rig. A GLB (made by art/forge) brings skin weights,
//  a flat ink texture and joints named after the rig's bones; the matching procedural animate()
//  poses it unchanged, instanced, with the usual flash, status and elite channels.
//  A joint called `bone!1` is elite trim, `bone!2` appears on elites only: both fold back into `bone`.
// =====================================================================================

// Textures go through <img>, not fetch(blob:): strict content policies allow the first and block the second.
const loader = new GLTFLoader().register((parser) => { parser.textureLoader = new THREE.TextureLoader(parser.options.manager); return { name: 'img-textures' }; });
export const loadGLB = (file) => loader.loadAsync(new URL(`./models/${file}`, import.meta.url).href);

/** Normals averaged over vertices that share a position (uv seams split them): the outline must not tear. */
export function weldNormals(geo) {
  const p = geo.attributes.position, n = geo.attributes.normal, sum = new Map(), key = (i) => `${Math.round(p.getX(i) * 5e3)},${Math.round(p.getY(i) * 5e3)},${Math.round(p.getZ(i) * 5e3)}`;
  for (let i = 0; i < p.count; i++) { const k = key(i), s = sum.get(k) ?? [0, 0, 0]; s[0] += n.getX(i); s[1] += n.getY(i); s[2] += n.getZ(i); sum.set(k, s); }
  const out = new Float32Array(p.count * 3), v = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) { v.fromArray(sum.get(key(i))); if (v.lengthSq() < 1e-8) v.set(0, 1, 0); v.normalize().toArray(out, i * 3); }
  geo.setAttribute('aSmooth', new THREE.BufferAttribute(out, 3));
  return geo;
}

/**
 * file: GLB in src/ink/models. base: the creature / hero def it replaces (its animate, stride, emitters…).
 * over: spec fields to change. Bone order follows the GLB, looked up by name.
 */
export async function sculptedBody(file, base, over = {}) {
  const gltf = await loadGLB(file);
  let src = null;
  gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse((o) => { if (o.isSkinnedMesh) src ??= o; });
  const joints = src.skeleton.bones, at = new THREE.Vector3(), bones = [], index = [], flag = [];
  for (const j of joints) {
    const [name, f] = j.name.split('!');
    flag.push(+(f ?? 0));
    if (f) { index.push(bones.findIndex((b) => b.name === name)); continue; }
    index.push(bones.length);
    const parent = joints.includes(j.parent) ? j.parent.name : undefined;
    bones.push({ name, pivot: j.getWorldPosition(at).toArray(), ...(parent ? { parent } : {}) });
  }
  for (const name in base.B) if (!bones.some((b) => b.name === name)) throw new Error(`${file}: the rig's bone "${name}" is missing`);

  const g = src.geometry, n = g.attributes.position.count, J = g.attributes.skinIndex, W = g.attributes.skinWeight;
  const geo = new THREE.BufferGeometry().setIndex(g.index);
  for (const k of ['position', 'normal', 'uv']) geo.setAttribute(k, g.attributes[k]);
  const skinI = new Float32Array(n * 4), skinW = new Float32Array(n * 4), rig = new Float32Array(n * 3), white = new Float32Array(n * 3).fill(1);
  for (let i = 0; i < n; i++) {
    for (let c = 0; c < 4; c++) { skinI[i * 4 + c] = index[J.getComponent(i, c)]; skinW[i * 4 + c] = W.getComponent(i, c); }
    rig[i * 3] = skinI[i * 4]; rig[i * 3 + 2] = flag[J.getX(i)];
  }
  const set = (k, a, s) => geo.setAttribute(k, new THREE.BufferAttribute(a, s));
  set('aSkinI', skinI, 4); set('aSkinW', skinW, 4); set('aRig', rig, 3); set('color', white, 3);
  weldNormals(geo).computeBoundingBox();
  const map = src.material.map, emissiveMap = src.material.emissiveMap;
  for (const t of [map, emissiveMap]) if (t) t.anisotropy = 4;

  const def = defineCreature({ ...base.spec, bones, build: null, material: { outline: 0x0d0812, skin: true, map, emissiveMap }, ...over });
  def._geometry = geo;
  def.animate = base.animate;
  for (const k of ['isHero', 'muzzle', 'hand', 'emitters', 'gaitParams', 'castHands']) if (k in base) def[k] = base[k];
  return def;
}
