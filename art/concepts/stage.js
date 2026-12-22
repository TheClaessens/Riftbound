import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { loadHero, loadGround, ConceptHero } from './hero.js';
import { LOOKS, studio, backdrop } from './looks.js';
import { Flame, Motes } from './flame.js';

// One concept on its own stage: own scene, light, material, fire and post.
export class Exhibit {
  constructor(stage, look, asset, ground = null) {
    this.look = look; this.stage = stage;
    const sc = this.scene = new THREE.Scene();
    sc.background = new THREE.Color(look.bg); if (look.sky) sc.add(this.sky = backdrop(look.sky));
    if (look.env) { sc.environment = studio(stage.renderer, look.env); }
    const dir = ([c, k, p], shadow) => { const l = new THREE.DirectionalLight(c, k); l.position.set(...p); if (shadow) { l.castShadow = true; l.shadow.mapSize.set(2048, 2048); Object.assign(l.shadow.camera, { left: -2.2, right: 2.2, top: 2.8, bottom: -1.6, near: 0.5, far: 14 }); l.shadow.bias = -0.0004; l.shadow.normalBias = 0.012; l.shadow.radius = 5; } sc.add(l); return l; };
    this.key = dir(look.key, true); if (look.rim) dir(look.rim); if (look.fill) sc.add(new THREE.HemisphereLight(...look.fill));
    this.mat = look.material(asset);
    if (ground) { this.ground = new THREE.Mesh(ground.geometry, look.material(ground)); this.ground.receiveShadow = this.ground.castShadow = true; sc.add(this.ground); }
    this.hero = new ConceptHero(asset, this.mat); sc.add(this.hero.root); look.dress?.(this, asset);
    this.flames = look.flames.map(([name, size], i) => { const f = new Flame({ style: look.flame, size, seed: i + 1 }); f.at = name; sc.add(f.mesh); return f; });
    this.motes = new Motes({ style: look.flame }); sc.add(this.motes.mesh);
    this.glow = new THREE.PointLight(look.glow ?? 0xff7a30, 1.4, 2.6, 1.8); sc.add(this.glow);
    this.wind = new THREE.Vector3(); this.t = 0; this._e = 0; this._p = new THREE.Vector3(); this.pulse = 0;
  }
  update(dt) {
    const h = this.hero, H = h.H; this.t += dt;
    h.update(dt); h.root.updateMatrixWorld(true);
    // the run is a treadmill: fire and embers stream against the facing direction
    const f = h.root.rotation.y; this.wind.set(-Math.sin(f), 0, -Math.cos(f)).multiplyScalar(6.5 * H.moving * (H.act === 'dash' ? 1.6 : 1));
    if (h.fired) { this.pulse = h.fired; for (const q of this.flames) if (q.at === 'knuckles') q.pow = 0.8 * h.fired; h.point('knuckles', this._p); this.motes.emit(this._p, 6 * h.fired, 0.08, 1.3); }
    this.pulse *= Math.exp(-dt * 5); if (this.mat.userData.pulse) this.mat.userData.pulse.value = 0.25 * Math.sin(this.t * 5.3) * Math.sin(this.t * 2.1) + this.pulse;
    const w = this.wind; w.multiplyScalar(0.55); for (const q of this.flames) q.update(dt, this.t, h.point(q.at, this._p), this.stage.camera, w, q.at === 'chimney' ? 1 : 1);
    this._e += dt * 9; while (this._e > 1) { this._e--; h.point(Math.random() < 0.55 ? 'chimney' : 'knuckles', this._p); this.motes.emit(this._p, 1, 0.05); }
    this.motes.update(dt, this.t, w); h.point('knuckles', this._p); this.glow.position.copy(this._p); this.glow.intensity = 1.3 + 0.3 * Math.sin(this.t * 13) + 1.6 * this.pulse;
    this.look.tick?.(this, dt);
  }
}

export class Stage {
  constructor(canvas, { pixelRatio = Math.min(devicePixelRatio, 2) } = {}) {
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
    this.renderer.setPixelRatio(pixelRatio); this.renderer.shadowMap.enabled = true; this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.camera = new THREE.PerspectiveCamera(24, 1, 0.1, 90); this.target = new THREE.Vector3(0, 1.12, 0); this.orbit = { yaw: 0.45, pitch: 0.16, dist: 7.4 };
    const rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 });
    this.composer = new EffectComposer(this.renderer, rt); this.pass = new RenderPass(new THREE.Scene(), this.camera); this.bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), 0.3, 0.5, 0.9); this.out = new OutputPass();
    this.composer.addPass(this.pass); this.composer.addPass(this.bloom); this.composer.addPass(this.out); this.exhibits = {}; this.panels = 1;
  }
  async load(id, base = './', onProgress) {
    if (this.exhibits[id]) return this.exhibits[id];
    const l = LOOKS[id], [a, g] = await Promise.all([loadHero(base + l.model, { id: 'concept-' + id, emitters: l.emitters, stride: l.stride, onProgress }), l.ground ? loadGround(base + l.ground, onProgress) : null]);
    return (this.exhibits[id] = new Exhibit(this, l, a, g));
  }
  show(id) { const e = this.current = this.exhibits[id], l = e.look; this.pass.scene = e.scene; this.renderer.toneMapping = l.toneMapping ?? THREE.NeutralToneMapping; this.renderer.toneMappingExposure = l.exposure ?? 1; [this.bloom.strength, this.bloom.radius, this.bloom.threshold] = l.bloom; return e; }
  resize(w, h, panels = 1) {
    this.renderer.setSize(w, h, false); this.w = w; this.h = h; this.panels = panels; this.pw = Math.ceil(w / panels);
    this.composer.setPixelRatio(this.renderer.getPixelRatio()); this.composer.setSize(this.pw, h); this.camera.aspect = this.pw / h; this.camera.updateProjectionMatrix();
  }
  // Distance that frames a w × h metre box in the current panel.
  fit(w, h) { const t = Math.tan(this.camera.fov * Math.PI / 360) * 2; return Math.max(h / t, w / (t * this.camera.aspect)); }
  render() {
    const o = this.orbit, c = Math.cos(o.pitch); this.camera.position.set(Math.sin(o.yaw) * c, Math.sin(o.pitch), Math.cos(o.yaw) * c).multiplyScalar(o.dist).add(this.target); this.camera.lookAt(this.target); this.camera.updateMatrixWorld();
    const sky = this.current?.sky?.userData.u; if (sky) { sky.uT.value = this.current.t; sky.uYaw.value = o.yaw; sky.uPitch.value = o.pitch; sky.uAsp.value = this.camera.aspect; }
    this.composer.render();
  }
  // Several worlds side by side on one canvas, same camera, same moment.
  renderPanels(ids) {
    const r = this.renderer; r.setScissorTest(true);
    ids.forEach((id, i) => { const x = Math.round(i * this.w / ids.length); r.setViewport(x, 0, this.pw, this.h); r.setScissor(x, 0, this.pw, this.h); this.show(id); this.render(); });
    r.setScissorTest(false); r.setViewport(0, 0, this.w, this.h);
  }
}
