import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { defineCreature, Pose, POSE_STRIDE, solvePose } from '../../src/game/creatures/rig.js';
import { newHeroState } from '../../src/game/heroes/hero.js';
import { pyromancerHero } from '../../src/game/heroes/pyromancer.js';

// =====================================================================================
//  A concept hero: a sculpted, skinned GLB driven by the GAME'S OWN procedural animation.
//  The GLB's joints carry the rig's bone names, so pyromancer.js animate() poses it unchanged
//  (idle, run, cast, slam, dash, victory…). Only the pivots differ, and they come from the GLB.
// =====================================================================================

// Textures go through <img> rather than fetch(blob:): strict content policies allow the first and block the second.
const loader = new GLTFLoader().register((parser) => { parser.textureLoader = new THREE.TextureLoader(parser.options.manager); return { name: 'img-textures' }; });

// glTF skins on a Skeleton whose matrices are written straight from solvePose().
class RigSkeleton extends THREE.Skeleton {
  update() { if (this.boneTexture) this.boneTexture.needsUpdate = true; }
}

export async function loadHero(url, { id = 'concept', emitters = {}, stride = 1.95, onProgress } = {}) {
  const gltf = await loader.loadAsync(url, onProgress && ((e) => onProgress(url, e.loaded)));
  let src = null;
  gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse((o) => { if (o.isSkinnedMesh) src ??= o; });
  const joints = src.skeleton.bones, at = new THREE.Vector3();
  const bones = joints.map((b, i) => ({ name: b.name, pivot: b.getWorldPosition(at).toArray(), ...(i && joints.includes(b.parent) ? { parent: b.parent.name } : {}) }));
  const spec = pyromancerHero.spec;
  const def = defineCreature({ id, bones, stride: stride * 1.12, blob: 0.62, deathTime: 1e9, build: (pb) => pb.box(0.001, 0.001, 0.001, { bone: 'root' }), animate: spec.animate });
  if (def.boneCount !== pyromancerHero.boneCount) throw new Error(`${url}: ${def.boneCount} bones, the rig has ${pyromancerHero.boneCount}`);
  Object.assign(def, { isHero: true, emitters, muzzle: emitters.palm, hand: emitters.hand, castHands: 'alt', gaitParams: spec.gait });
  return { def, geometry: src.geometry, material: src.material, boneCount: bones.length };
}

// The patch of world the hero stands on: a plain static mesh.
export async function loadGround(url, onProgress) {
  const gltf = await loader.loadAsync(url, onProgress && ((e) => onProgress(url, e.loaded))); let m = null;
  gltf.scene.traverse((o) => { if (o.isMesh) m ??= o; });
  return { geometry: m.geometry, material: m.material };
}

export class ConceptHero {
  constructor(asset, material = asset.material) {
    this.def = asset.def;
    const n = asset.boneCount;
    this.skeleton = new RigSkeleton(Array.from({ length: n }, () => new THREE.Bone()), Array.from({ length: n }, () => new THREE.Matrix4()));
    this.mesh = new THREE.SkinnedMesh(asset.geometry, material);
    this.mesh.bindMode = 'detached';
    this.mesh.bind(this.skeleton, new THREE.Matrix4());
    this.mesh.castShadow = this.mesh.receiveShadow = true;
    this.mesh.frustumCulled = false;
    this.root = new THREE.Group();
    this.root.add(this.mesh);
    this.pose = new Pose();
    this.buf = new Float32Array(n * POSE_STRIDE);
    this.H = newHeroState();
    this.s = { t: 0, dt: 0, walk: 0, move: 0, speed: 0, action: null, k: 0, hit: 0, seed: 0.37, h: { hero: this.H }, dying: 0 };
    this.clip = 'idle'; this.ct = 0;
    this.solve();
  }
  // three.js swaps this array for the bone texture's own copy on first render: always read it live
  get mats() { return this.skeleton.boneMatrices; }
  // Second mesh sharing the pose (outline hulls, inner shells).
  addShell(material, geometry = this.mesh.geometry) {
    const m = new THREE.SkinnedMesh(geometry, material);
    m.bindMode = 'detached'; m.bind(this.skeleton, new THREE.Matrix4()); m.frustumCulled = false;
    this.root.add(m);
    return m;
  }
  solve() {
    this.pose.reset(this.buf, this.def.boneCount);
    this.def.animate(this.pose, this.s, this.def.B);
    solvePose(this.def, this.buf, this.mats, 0);
  }
  // Model-space point carried by a bone → world.
  point(name, out) {
    const e = this.def.emitters[name], o = this.def.B[e.bone] * 16, m = this.mats, [x, y, z] = e.at;
    out.set(m[o] * x + m[o + 4] * y + m[o + 8] * z + m[o + 12], m[o + 1] * x + m[o + 5] * y + m[o + 9] * z + m[o + 13], m[o + 2] * x + m[o + 6] * y + m[o + 10] * z + m[o + 14]);
    return out.applyMatrix4(this.root.matrixWorld);
  }

  // ---- demo clips: the same channels HeroModel writes in the game
  play(clip) { this.clip = clip; this.ct = 0; }
  update(dt) {
    const { H, s } = this, c = this.clip, ease = (v, to, r) => v + (to - v) * (1 - Math.exp(-r * dt));
    this.ct += dt; s.t += dt; s.dt = dt;
    const run = c === 'run' || c === 'runcast' ? 1 : 0;
    s.move = H.moving = ease(H.moving, run, 9); H.standing = 1 - H.moving;
    s.speed = 6.5 * H.moving; H.sp = H.moving;
    const w0 = s.walk; s.walk += dt * 6.5 / this.def.stride * Math.PI * 2 * H.moving;
    if (Math.floor(w0 / Math.PI - 0.4) !== Math.floor(s.walk / Math.PI - 0.4) && H.moving > 0.5) H.stomp = 1;
    H.stomp = Math.max(0, H.stomp - dt / 0.06);
    const cast = c === 'cast' || c === 'runcast';
    H.hold = cast ? Math.min(1, H.hold + dt / 0.08) : Math.max(0, H.hold - dt / 0.3);
    H.shot *= Math.exp(-dt / 0.09); this.fired = 0;
    if (cast) { this._shot = (this._shot ?? 0.25) - dt; if (this._shot <= 0) { this._shot = 0.42; H.shot = 1; H.shotN++; this.fired = 1; } }
    const ACT = { heavy: [0.9, 0.7], throw: [0.7, 0.6], nova: [0.75, 0.7], dash: [0.5, 0.8], victory: [1.8, 2.2] }[c];
    if (ACT) {
      const [dur, rest] = ACT, u = this.ct % (dur + rest);
      if (this._u > u) this.fired = 0;
      const k0 = H.k; H.act = u < dur ? c : c === 'victory' ? c : ''; H.k = u < dur ? u / dur : c === 'victory' ? 1 : 0;
      if (k0 < 0.36 && H.k >= 0.36) this.fired = 2;
    } else { H.act = ''; H.k = 0; }
    this.solve();
  }
  // Freeze on a given moment (screenshots, thumbnails).
  hold(clip, k = 0, t = 0.7) {
    const { H, s } = this; Object.assign(H, newHeroState()); s.t = t; s.walk = 0; s.move = 0; s.speed = 0; this.clip = clip;
    if (clip === 'run') { s.move = H.moving = H.sp = 1; H.standing = 0; s.speed = 6.5; s.walk = k; }
    else if (clip === 'cast') { H.hold = 1; H.shotN = 1; H.shot = k; }
    else if (clip !== 'idle') { H.act = clip; H.k = k; }
    this.solve();
  }
}
