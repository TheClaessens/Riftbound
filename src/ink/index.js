import { HEROES } from '../game/heroes/index.js';
import { creatureFor, setCreature } from '../game/creatures/index.js';
import * as THREE from 'three';
import { installShader, setupEngine, inkTime, inkFreeze } from './look.js';
import { sculptedBody } from './bodies.js';
import { loadKit } from './kit.js';
import { installWorld } from './world.js';
import { installFire, inkPresets } from './fire.js';
import { installSound } from './sound.js';

// =====================================================================================
//  INKFIRE: the game printed in ink (?style=ink). main.js calls install() before anything is
//  built and attach(game) right after; without the parameter none of this is loaded.
//  See src/ink/README.md for what is restyled so far.
// =====================================================================================

export async function install() {
  // everything that can fail to load comes first: if it does, nothing has been changed and main.js keeps today's look
  const css = Object.assign(document.createElement('link'), { rel: 'stylesheet', href: new URL('../../css/ink.css', import.meta.url).href });
  const styled = new Promise((ok, no) => { css.onload = ok; css.onerror = () => no(new Error('css/ink.css did not load')); });
  document.head.append(css);
  const [hero, goblin] = await Promise.all([
    sculptedBody('pyromancer.glb', HEROES.pyromancer, {
      id: 'inkPyromancer', stride: HEROES.pyromancer.stride * 1.12,
    }),
    sculptedBody('goblin.glb', creatureFor('husk'), { id: 'inkGoblin' }),
    loadKit(),
    styled,
  ]);

  document.body.classList.add('ink');
  installShader();
  inkPresets();
  hero.emitters = {
    chimney: { bone: 'chimney', at: [0.331, 2.35, -0.299] }, palm: { bone: 'focus', at: [-0.45, 0.49, 0.04] }, knuckles: { bone: 'flames', at: [-0.45, 0.74, 0.18] },
    coal: { bone: 'foreR', at: [-0.39, 1.0, 0.03] }, door: { bone: 'pack', at: [0, 1.30, -0.50] }, footL: { bone: 'footL', at: [0.15, 0.02, 0.06] }, footR: { bone: 'footR', at: [-0.15, 0.02, 0.06] },
  };
  hero.muzzle = hero.emitters.palm;
  hero.hand = { bone: 'handL', at: [0.34, 0.80, 0.08] };
  HEROES.pyromancer = hero;
  setCreature('husk', goblin);
  installWorld(inkTime);
}

const FREEZE = 0.085, FREEZE_GAP = 2.5;          // seconds held, and the least time between two of them

export function attach(game) {
  const { engine } = game;
  setupEngine(engine);
  for (const r of [game.creatures, game.heroes]) { r.setRim(0xffffff, 0); r.setRim = () => {}; }   // flat ink has no fresnel rim
  const fire = installFire(game), sound = installSound(game.audio);

  // Big hits (an elite or boss falls, or five foes in one instant) hold one two-ink drawing while the sound drops out.
  const calm = matchMedia?.('(prefers-reduced-motion: reduce)'), at = new THREE.Vector3();
  let freeze = 0, gap = 0, kills = 0;
  const bigHit = (pos) => {
    if (gap > 0) return;
    gap = FREEZE_GAP; freeze = FREEZE;
    game.hitStop(FREEZE); sound.bigHit(FREEZE);
    at.copy(pos).setY(0.8).project(engine.camera); inkFreeze.uInkAt.value.set(at.x * 0.5 + 0.5, at.y * 0.5 + 0.5);
  };
  game.events.on('enemyKilled', ({ enemy }) => { kills++; if (enemy.elite || enemy.boss || kills === 5) bigHit(enemy.pos); });

  const update = game.update;
  game.update = function (dt) {
    const t0 = game.time;
    const real = Math.max(0, dt);                 // the very first frame after a long load can carry a negative step
    kills = 0; gap = Math.max(0, gap - real); freeze = Math.max(0, freeze - real);
    update.call(game, dt);
    const sim = game.state === 'title' ? real : Math.max(0, game.time - t0);   // hit-stops and pauses hold the drawing too
    inkTime.value += sim;
    inkFreeze.uInkFreeze.value = freeze > 0 && !calm?.matches ? 1 : 0;       // reduced motion keeps the pause, not the flash
    fire.update(sim);
  };
  game.ink = { fire, bigHit };
}
