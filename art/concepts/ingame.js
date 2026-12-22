import * as THREE from 'three';
import { HERO_LAYER } from '../../src/core/engine.js';
import { loadHero, ConceptHero } from './hero.js';
import { LOOKS, studio, lineMaterial } from './looks.js';
import { Flame } from './flame.js';

// =====================================================================================
//  Try a concept in the REAL game without touching src/: the Pyromancer keeps its controller,
//  hit logic and VFX, but its body is swapped for a concept GLB posed from the same channels.
//    const w = await wear(game, 'c');  w.off();
// =====================================================================================
const cache = {};
// One hook on game.update, however many bodies come and go.
function hook(game) {
  if (game.wearing) return game.wearing;
  const on = game.wearing = new Set(), update = game.update;
  game.update = function (dt) { for (const w of on) w.before(); update.call(game, dt); for (const w of on) w.after(dt); };
  return on;
}
export async function wear(game, id, { lod = true } = {}) {
  const look = LOOKS[id], url = new URL(look.model.replace('.glb', lod ? '-lod.glb' : '.glb'), import.meta.url).href;
  const asset = await (cache[url] ??= loadHero(url, { id: 'worn-' + id, emitters: look.emitters, stride: look.stride }));
  const mat = look.material(asset);
  if (look.env) mat.envMap = studio(game.engine.renderer, look.env);
  const u = mat.userData.u;
  if (u?.uGain) { u.uGain.value = 1 / game.engine.renderer.toneMappingExposure; u.uFar.value = 1; }   // flat inks stay on palette, small-scale marks drop out
  const body = new ConceptHero(asset, mat), ex = { hero: body, mat, t: 0 };
  // the game's readability rule: every hero carries a ~2 px outline (0.05 m at the default zoom) and draws after its ground ring
  ex.line = body.addShell(lineMaterial({ width: 0.036, color: look.outline }));
  body.mesh.renderOrder = ex.line.renderOrder = 21;
  body.root.matrixAutoUpdate = false;
  body.root.traverse((o) => o.layers.enable(HERO_LAYER));
  game.scene.add(body.root);
  const flames = look.flames.map(([name, size], i) => { const f = new Flame({ style: look.flame, size: size.map((v) => v * 0.62), seed: i + 1, order: 22 }); f.at = name; f.pull = 0.4; f.mesh.layers.enable(HERO_LAYER); game.scene.add(f.mesh); return f; }), at = new THREE.Vector3();

  let model = null;
  const release = () => { if (!model) return; delete model.emitter; delete model.muzzle; delete model.hand; for (const b of model.renderer.batches.values()) { if (b.mesh) b.mesh.visible = true; if (b.hull) b.hull.visible = true; } model = null; };
  const w = {
    body, look,
    before() { const m = game.player?.model; if (m !== model) { release(); if (m?.classId === 'pyromancer') model = m; } },
    after(dt) {
      body.root.visible = !!model && !model.h.hidden;
      for (const f of flames) f.mesh.visible = body.root.visible && !model.h.dying;
      if (!model) return;
      const h = model.h, s = body.s;
      for (const b of model.renderer.batches.values()) { if (b.mesh) b.mesh.visible = false; if (b.hull) b.hull.visible = false; }
      Object.assign(s, { t: h.t, dt, walk: h.walk, move: h.move, speed: h.speed, action: h.action, k: h.k, hit: h.hit, seed: h.seed, h });
      body.solve(); body.root.matrix.copy(h.matrix); body.root.matrixWorldNeedsUpdate = true;
      ex.t += dt; look.tick?.(ex, dt); body.root.updateMatrixWorld(true);
      for (const f of flames) f.update(dt, ex.t, body.point(f.at, at), game.engine.camera);
      // the game's fire, muzzle flashes and trails now leave from the concept's own emitters
      model.emitter = (name, out = new THREE.Vector3()) => (asset.def.emitters[name] ? body.point(name, out) : out.copy(model.pos));
      model.muzzle = (out = new THREE.Vector3()) => body.point('palm', out);
      model.hand = (out = new THREE.Vector3()) => body.point((model.H.shotN & 1) === 0 ? 'hand' : 'palm', out);
    },
    off() { on.delete(w); release(); game.scene.remove(body.root, ...flames.map((f) => f.mesh)); },
  };
  const on = hook(game); on.add(w);
  return w;
}
