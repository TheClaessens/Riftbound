import * as THREE from 'three';
import { FIRE_STYLE, fireTier } from '../game/vfx/elements/fire.js';
import { PARTICLES } from '../game/vfx/presets.js';
import { inkTime } from './look.js';

// =====================================================================================
//  Brush fire: flames, comets, starbursts, droplets and smoke as cut-paper shapes with a wet black
//  edge, redrawn on twos (12 a second) while they move at full frame rate. Two draw calls in all:
//    Strokes  camera-facing cards (flame / burst / drop / smoke)
//    Blots    splats on the paper that glow, then dry into the grain
// =====================================================================================

const NOISE = /* glsl */`
float h21(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h21(i), h21(i+vec2(1,0)), f.x), mix(h21(i+vec2(0,1)), h21(i+vec2(1,1)), f.x), f.y); }
float fb(vec2 p){ return vn(p)*.55 + vn(p*2.1+7.)*.3 + vn(p*4.3+3.)*.15; }
const vec3 INKC = vec3(.0061,.004,.0091), VERM = vec3(.87,.040,.012), ORNG = vec3(.95,.36,.018), YELL = vec3(1.,.80,.22), WHIT = vec3(1.,.97,.82);`;

export const FLAME = 0, BURST = 1, DROP = 2, SMOKE = 3;

const STROKE_VERT = /* glsl */`
attribute vec4 iA, iB, iC;                    // xyz + kind · axis + seed · width, length, age 0..1, power
varying vec2 vUv; varying vec4 vC; varying float vK, vSeed;
void main(){
  vUv = uv; vC = iC; vK = iA.w; vSeed = iB.w;
  vec4 c = viewMatrix * vec4(iA.xyz, 1.); vec3 ax = (viewMatrix * vec4(iB.xyz, 0.)).xyz;
  float l = length(ax.xy); vec2 y = l > 1e-3 ? ax.xy / l : vec2(0., 1.), x = vec2(y.y, -y.x);
  float len = iC.y * (iA.w < .5 || abs(iA.w - 2.) < .5 ? mix(.55, 1., l / max(length(ax), 1e-3)) : 1.), y0 = iA.w < .5 || abs(iA.w - 2.) < .5 ? uv.y : uv.y - .5;
  c.xy += x * (uv.x - .5) * iC.x + y * y0 * len; c.z += .45;
  gl_Position = projectionMatrix * c;
}`;
const STROKE_FRAG = /* glsl */`
uniform float uT; varying vec2 vUv; varying vec4 vC; varying float vK, vSeed; ${NOISE}
void main(){
  vec2 u = vUv, p = (u - .5) * 2.; float t = floor(uT * 12.) / 12. + vSeed * 9.7, a = 0.; vec3 c = INKC;
  if (vK < .5) {                                                       // flame or comet: root at 0, tip at 1
    float x = p.x + (fb(vec2(u.y*2.2 + vSeed*7., t*1.1)) - .5) * 1.5 * u.y, w = mix(.80, 0., pow(u.y, .80)) * smoothstep(-.02, .14, u.y);
    float f = (w - abs(x))*2.1 + (fb(vec2(x*2.6 + vSeed*21., u.y*2.6 - t*2.6)) - .5)*1.25*smoothstep(0., .5, u.y) - u.y*.10 + vC.w*.15 + (fb(u*vec2(26.,5.) + t*3.) - .5)*.14;
    float e = min(fwidth(f), .12); a = smoothstep(-.24 - e, -.24 + e, f);
    c = mix(c, VERM, smoothstep(-e, e, f)); c = mix(c, ORNG, smoothstep(.22 - e, .22 + e, f)); c = mix(c, YELL, smoothstep(.52 - e, .52 + e, f)); c = mix(c, WHIT, smoothstep(.95 - e, .95 + e, f));
  } else if (vK < 1.5) {                                               // starburst: five drawings, the first two held
    float F = floor(vC.z * 5.), n = 9. + floor(vSeed * 4.), th = atan(p.y, p.x) / 6.28318 * n + vSeed * n, id = floor(th), q = abs(fract(th) - .5) * 2.;
    float r = length(p) * (F < .5 ? 1.35 : F < 1.5 ? 1.05 : .98), R = .42 + .55 * h21(vec2(mod(id, n), vSeed*31.)), edge = mix(F < 2.5 ? .30 : .10, R, pow(1. - q, 1.7));
    float d = edge - r, hole = F < 1.5 ? -1. : F < 2.5 ? .34 : F < 3.5 ? .52 : .66, e = fwidth(r) * 1.2 + .004;
    a = smoothstep(-e, e, min(d, r - hole)); float rag = fb(p*7. + vSeed*30. + F*3.); if (F > 2.5) a *= step(.30 + .13*(F-2.), rag);
    if (F < 1.5) { c = mix(c, VERM, smoothstep(.055, .055 + e, d)); c = mix(c, ORNG, smoothstep(.10, .10 + e, d)); c = mix(c, YELL, smoothstep(.10, .10 + e, d - r*.35)); c = mix(c, WHIT, smoothstep(.0, e, (F < .5 ? .40 : .20) - r)); }
    else if (F < 2.5) c = mix(c, mix(VERM, ORNG, step(r, .5)), smoothstep(.06, .06 + e, min(d, r - hole)));
  } else if (vK < 2.5) {                                               // flicked droplet; power 1 = burning
    float w = .62 * pow(u.y, .7) * (1. - smoothstep(.80, 1., u.y)*.9), d = w - abs(p.x), e = fwidth(d) + .01; a = smoothstep(-e, e, d);
    if (vC.w > .5) { c = mix(c, vC.z < .5 ? ORNG : VERM, smoothstep(.16, .16 + e, d)); c = mix(c, YELL, smoothstep(.34, .34 + e, d) * step(vC.z, .4)); }
  } else {                                                             // smoke: a dry brush curl that breaks up
    float r = length(p), th = atan(p.y, p.x), g = fb(vec2(th*1.6 + vSeed*9., r*5. - vC.z*2.)), d = .62 + .25*fb(p*2. + vSeed*20.) - r;
    a = step(0., d) * step(.30 + .55*vC.z, g + .30*smoothstep(.1, .45, d)*(1. - vC.z)); c = vec3(.030,.022,.040);
  }
  if (a < .02) discard;
  gl_FragColor = vec4(c, a);
}`;

const BLOT_VERT = /* glsl */`
attribute vec4 iA, iB;                        // x, z, radius, heading · birth, life, seed, heat
varying vec2 vP, vW; varying vec4 vB;
void main(){
  float s = sin(iA.w), c = cos(iA.w); vec2 p = position.xy * vec2(1., iB.w > 1.5 ? 1. : 1.35) * iA.z; vec2 w = iA.xy + vec2(p.x * c + p.y * s, -p.x * s + p.y * c);
  vP = position.xy; vW = w; vB = iB; gl_Position = projectionMatrix * viewMatrix * vec4(w.x, .035, w.y, 1.);
}`;
const BLOT_FRAG = /* glsl */`
uniform float uT; varying vec2 vP, vW; varying vec4 vB; ${NOISE}
void main(){
  float age = floor((uT - vB.x) * 12.) / 12., k = age / vB.y; if (k >= 1. || age < 0.) discard;
  if (vB.w > 1.5) {                                                                                            // gas flash: a ring of tongues licking out to the true radius
    float R = length(vP), t2 = atan(vP.x, vP.y) / 6.28318 * 13. + vB.z * 13., tip = pow(1. - abs(fract(t2) - .5) * 2., 1.6) * (.55 + .45 * h21(vec2(floor(t2), vB.z * 9.)));
    float o = min(1., .42 + k * 1.5), rim = o * (.70 + .30 * tip) - R, inn = R - o * mix(.18, .86, k) - .10 * vn(vP * 7. + vB.z * 9.), f = min(rim, inn), e1 = fwidth(f) + .003;
    float m = smoothstep(-e1, e1, f) * step(k * 1.1 - .35, vn(vP * 6. + 3.)); if (m < .02) discard;
    vec3 c1 = mix(INKC, VERM, smoothstep(.022, .022 + e1, f) * step(k, .72)); c1 = mix(c1, ORNG, smoothstep(.05, .05 + e1, f) * step(k, .7)); c1 = mix(c1, YELL, smoothstep(.10, .10 + e1, f) * step(k, .45));
    gl_FragColor = vec4(c1, m); return;
  }
  float grow = min(1., .62 + age * 4.6), r = length(vP) / grow, th = atan(vP.x, vP.y), s = vB.z * 40.;
  float ray = vn(vec2(th * 2.6 + s, s)), fin = pow(vn(vec2(th * 6.4 - s, 3.)), 3.);
  float d = .34 + .20 * ray + .62 * fin * (.6 + .4 * cos(th)) - r; vec2 q = vP * 5.5 + s, i = floor(q); vec2 o = vec2(h21(i), h21(i + 9.)) - .5;       // body with fingers, plus loose drops
  float dr = (.05 + .30 * h21(i + 4.)) * step(.62, h21(i + 2.)) - length(fract(q) - .5 - o * .5); d = max(d, r < .98 ? dr * .18 : -1.);
  float e = fwidth(d) + .004, a = smoothstep(-e, e, d); if (a < .02) discard;
  float dry = fb(vW * vec2(5., 11.)) * .7 + vn(vW * 23.) * .3, wet = 1. - smoothstep(.05, .55, k);
  a *= smoothstep(-.06, .06, dry - mix(-.2, .86, k * k * .6 + k * .4));                                       // dries into the grain of the paper
  vec3 c = mix(vec3(.26, .21, .22), INKC, wet * .8 + .2); float hot = vB.w * (1. - smoothstep(.0, .16, k));
  float vein = abs(vn(vW * 4.2 + s) - .5); c = mix(c, vein < .05 * hot + .02 ? YELL : VERM, step(vein, .16 * hot) * step(.03, d));
  gl_FragColor = vec4(c, a * mix(.92, .55, k));
}`;

const CARDS = 640, BLOTS = 96, rnd = (a = 1) => (Math.random() - 0.5) * 2 * a;
const _h = new THREE.Vector3(), _d = new THREE.Vector3();

export class BrushFire {
  constructor(game) {
    this.game = game;
    const attrs = (geo, names, n) => names.map((k) => { const a = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4).setUsage(THREE.DynamicDrawUsage); geo.setAttribute(k, a); return a; });
    const quad = (s, centred) => { const p = new THREE.PlaneGeometry(s, s), g = new THREE.InstancedBufferGeometry(); g.index = p.index; g.setAttribute('position', p.attributes.position); if (!centred) g.setAttribute('uv', p.attributes.uv); g.instanceCount = 0; return g; };
    const mesh = (geo, vertexShader, fragmentShader, order) => {
      const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({ uniforms: { uT: inkTime }, vertexShader, fragmentShader, transparent: true, depthWrite: false, side: THREE.DoubleSide }));
      m.frustumCulled = false; m.renderOrder = order; game.scene.add(m); return m;
    };
    const g1 = quad(1), g2 = quad(2, true);
    this.strokes = mesh(g1, STROKE_VERT, STROKE_FRAG, 23); this.strokes.name = 'ink.strokes';
    this.blots = mesh(g2, BLOT_VERT, BLOT_FRAG, -2); this.blots.name = 'ink.blots';
    [this.A, this.B, this.C] = attrs(g1, ['iA', 'iB', 'iC'], CARDS);
    [this.bA, this.bB] = attrs(g2, ['iA', 'iB'], BLOTS);
    this.live = []; this.pool = []; this.bolts = new Set(); this.steady = []; this.n = 0; this.nb = 0;
  }

  // one-shot card. o: axis [x,y,z], w, h, dur, vel [x,y,z], g (gravity), pow, grow, drag
  add(kind, x, y, z, o) {
    if (this.live.length >= CARDS - 160) return;
    const q = this.pool.pop() ?? {};
    q.kind = kind; q.x = x; q.y = y; q.z = z; q.ax = o.axis?.[0] ?? 0; q.ay = o.axis?.[1] ?? 1; q.az = o.axis?.[2] ?? 0; q.w = o.w; q.h = o.h ?? o.w; q.dur = o.dur; q.t = -(o.delay ?? 0);
    q.vx = o.vel?.[0] ?? 0; q.vy = o.vel?.[1] ?? 0; q.vz = o.vel?.[2] ?? 0; q.g = o.g ?? 0; q.pow = o.pow ?? 0; q.grow = o.grow ?? 0; q.drag = o.drag ?? 0; q.seed = Math.random();
    this.live.push(q);
  }
  blot(x, z, radius, { heading = Math.random() * 6.28, life = 6, heat = 0 } = {}) {
    const i = (this.nb++ % BLOTS) * 4, a = this.bA.array, b = this.bB.array;
    a[i] = x; a[i + 1] = z; a[i + 2] = radius; a[i + 3] = heading; b[i] = inkTime.value; b[i + 1] = life; b[i + 2] = Math.random(); b[i + 3] = heat;
    this.bA.needsUpdate = this.bB.needsUpdate = true; this.blots.geometry.instanceCount = Math.min(BLOTS, this.nb);
  }
  burst(x, y, z, size, drops = 5, dir = null, burning = 1) {
    this.add(BURST, x, y, z, { w: size, dur: 0.30 });
    for (let i = 0; i < drops; i++) {
      const vx = rnd(3) + (dir?.x ?? 0) * 4.5, vz = rnd(3) + (dir?.z ?? 0) * 4.5, vy = 1.5 + Math.random() * 3.5;
      this.add(DROP, x, y, z, { w: 0.13 + Math.random() * 0.10, h: 0.34 + Math.random() * 0.26, dur: 0.30 + Math.random() * 0.2, vel: [vx, vy, vz], g: 13, pow: i % 3 ? burning : 0 });
    }
  }

  // ---------------------------------------------------------------- the four hooks of the starter bolt
  trail(p, dt, L) {
    let f = p._ink;
    if (!f) { f = p._ink = { p, L, seed: Math.random(), e: 0, hx: 0, hy: 0, hz: 0 }; const pl = this.game.player; if (pl?.hand) { pl.hand(_h); f.hx = _h.x - p.pos.x; f.hy = _h.y - p.pos.y; f.hz = _h.z - p.pos.z; } this.bolts.add(f); }
    f.e += dt * (fireTier(this.game) === 0 ? 24 : 9);
    while (f.e >= 1) {
      f.e -= 1; const { x, y, z } = p.pos;
      if (Math.random() < 0.6) this.add(DROP, x - p.dir.x * 0.5, y, z - p.dir.z * 0.5, { w: 0.10, h: 0.26, dur: 0.24, vel: [-p.dir.x * 2 + rnd(1.4), 0.8 + Math.random() * 1.6, -p.dir.z * 2 + rnd(1.4)], g: 9, pow: Math.random() < 0.5 ? 1 : 0 });
      else if (fireTier(this.game) === 0) this.add(SMOKE, x - p.dir.x * 1.7, y + 0.1, z - p.dir.z * 1.7, { w: 0.30, dur: 0.42, vel: [0, 0.7, 0], grow: 0.8, axis: [p.dir.x, 0, p.dir.z] });
    }
  }
  hit(p, L, e, pass) {
    const T = fireTier(this.game), s = L.scale ?? 1, { x, y, z } = p.pos, heading = Math.atan2(p.dir.x, p.dir.z);
    this.burst(x, y, z, (pass ? 1.25 : 1.75) * s, T === 2 ? 2 : pass ? 3 : 6, p.dir);
    if (T < 2) this.blot(x + p.dir.x * 0.5, z + p.dir.z * 0.5, 0.62 * s, { heading, life: 3.5, heat: 1 });
    this.onHit?.(p, L);
  }
  drop(p) {
    this.burst(p.pos.x, 0.25, p.pos.z, 0.95, 2, p.dir);
    if (fireTier(this.game) < 2) this.blot(p.pos.x, p.pos.z, 0.42, { heading: Math.atan2(p.dir.x, p.dir.z), life: 3, heat: 1 });
  }
  // a loose tongue: burning foes, fire patches, dash trails, crater rims
  lick(x, y, z, vx, vy, vz, life, size, delay = 0) {
    const run = Math.hypot(vx, vz);
    this.add(FLAME, x, y - size * 0.4, z, { axis: run > 3 ? [vx / run, 0.55, vz / run] : [0, 1, 0], w: size * 1.05, h: size * 1.9, dur: life * 0.9, vel: [vx, vy * 0.6, vz], drag: run > 3 ? 4.5 : 1.5, pow: 0.15, delay });
  }
  scorch(pos, r, life) { this.blot(pos.x, pos.z, r * 1.2, { life: Math.max(2, life * 1.4), heat: 1 }); return { end() {} }; }
  wildfire(pos, r) {
    const T = fireTier(this.game), now = inkTime.value;
    this.flashes = (this.flashes ?? []).filter((f) => now - f.t < 0.28);
    if (this.flashes.some((f) => Math.hypot(f.x - pos.x, f.z - pos.z) < (T ? 1.8 : 1.1)) || this.flashes.length > 9) return this.add(BURST, pos.x, 0.7, pos.z, { w: 1.0, dur: 0.2 });
    this.flashes.push({ x: pos.x, z: pos.z, t: now });
    this.blot(pos.x, pos.z, r * 0.42, { life: 2.6 });
    this.blot(pos.x, pos.z, r, { life: 0.42, heat: 2 });                // hugs the ground, so the horde stays readable on top
    this.burst(pos.x, 0.8, pos.z, 1.5, T ? 2 : 4);
    const n = T === 0 ? 7 : T === 1 ? 4 : 0, a0 = Math.random() * 6.28;
    for (let i = 0; i < n; i++) { const a = a0 + (i / n) * 6.283, v = r * 4.2; this.lick(pos.x + Math.cos(a) * 0.2, 0.3, pos.z + Math.sin(a) * 0.2, Math.cos(a) * v, 1, Math.sin(a) * v, 0.36, 0.55 + Math.random() * 0.2, 0.02); }
  }
  cast(player, point) {
    const d = player.facing;
    this.add(BURST, point.x + d.x * 0.1, point.y, point.z + d.z * 0.1, { w: 0.95, dur: 0.17 });
    for (let i = 0; i < 2; i++) this.add(DROP, point.x, point.y, point.z, { w: 0.11, h: 0.30, dur: 0.22, vel: [d.x * 5 + rnd(1.5), 1 + Math.random() * 2, d.z * 5 + rnd(1.5)], g: 10, pow: i });
  }

  _write(kind, x, y, z, ax, ay, az, seed, w, h, k, pow) {
    if (this.n >= CARDS) return;
    const i = this.n++ * 4, a = this.A.array, b = this.B.array, c = this.C.array;
    a[i] = x; a[i + 1] = y; a[i + 2] = z; a[i + 3] = kind; b[i] = ax; b[i + 1] = ay; b[i + 2] = az; b[i + 3] = seed; c[i] = w; c[i + 1] = h; c[i + 2] = k; c[i + 3] = pow;
  }
  update(dt) {
    this.n = 0;
    for (const s of this.steady) s(this, dt);                          // hero and campfire flames
    for (const f of this.bolts) {
      const { p, L } = f;
      if (!p.alive) { this.bolts.delete(f); continue; }
      const s = L.scale * (L.rank >= 3 ? 1.12 : 1), k = Math.max(0, 1 - p.age / 0.08), x = p.pos.x + f.hx * k, y = p.pos.y + f.hy * k, z = p.pos.z + f.hz * k, len = 2.15 * s * Math.min(1, 0.35 + p.age / 0.09);
      this._write(FLAME, x + p.dir.x * 0.34 * s, y, z + p.dir.z * 0.34 * s, -p.dir.x, 0.05, -p.dir.z, f.seed, 0.92 * s, len, 0, L.rank >= 5 ? 0.9 : 0.3);
    }
    for (let i = this.live.length - 1; i >= 0; i--) {
      const q = this.live[i];
      q.t += dt;
      if (q.t < 0) continue;
      if (q.t >= q.dur) { this.live[i] = this.live[this.live.length - 1]; this.live.pop(); this.pool.push(q); continue; }
      q.vy -= q.g * dt; if (q.drag) { const d = Math.exp(-q.drag * dt); q.vx *= d; q.vy *= d; q.vz *= d; }
      q.x += q.vx * dt; q.y += q.vy * dt; q.z += q.vz * dt;
      if (q.y < 0.05) { if (q.kind === DROP && q.vy < 0) { q.t = q.dur; continue; } q.y = 0.05; }
      const k = q.t / q.dur, s = 1 + q.grow * k; let ax = q.ax, ay = q.ay, az = q.az, w = q.w * s, h = q.h * s;
      if (q.kind === DROP) { ax = q.vx; ay = q.vy; az = q.vz; w *= 1 - 0.6 * k; h *= 1 - 0.4 * k; }
      else if (q.kind === FLAME) { const e = k < 0.2 ? 0.5 + 2.5 * k : 1 - 0.85 * (k - 0.2); w *= e; h *= e; }
      this._write(q.kind, q.x, q.y, q.z, ax, ay, az, q.seed, w, h, k, q.pow);
    }
    this.strokes.geometry.instanceCount = this.n;
    this.strokes.visible = this.n > 0;
    for (const a of [this.A, this.B, this.C]) { a.clearUpdateRanges(); a.addUpdateRange(0, this.n * 4); a.needsUpdate = true; }
  }
  clear() { this.live.length = 0; this.bolts.clear(); this.nb = 0; this.blots.geometry.instanceCount = 0; }
}

/** Before the game exists: today's effect sprites get the ink line and the three flat fires, for every spell. */
export function inkPresets() {
  const step = (keys) => Object.assign(keys, { step: true }), I = 0x17121b, V = 0xd9301a, O = 0xf2751f, Y = 0xffcf6a, W = 0xfff4d2;
  for (const d of Object.values(PARTICLES)) if (d.layer === 'paint') d.ink = 1;
  const P = (name, o) => { if (PARTICLES[name]) Object.assign(PARTICLES[name], o); };
  P('fireHead', { color: O, shade: V }); P('fireOrb', { color: step([[0, Y], [1, Y]]), shade: O });
  P('fireBillow', { color: step([[0, W], [0.12, Y], [0.26, O], [0.42, V], [0.56, I]]), shade: step([[0, Y], [0.12, O], [0.26, V], [0.42, I], [0.56, I]]), alpha: 1, sizeCurve: [[0, 0.5], [0.2, 0.9], [1, 0.9]], erode: [[0, 0], [0.40, 0.05], [0.72, 1], [1, 1]] });   // the black stage is torn apart at once: smoke must never hide foes
  P('fireSoot', { color: 0x8d8090, shade: 0x6a5d72, alpha: [[0, 0], [0.08, 0.42], [1, 0.3]], ink: 1, sizeCurve: [[0, 0.4], [1, 0.8]], erode: [[0, 0.1], [0.35, 0.2], [0.8, 1], [1, 1]] });
  for (const n of [0, 1, 2]) P('mixedDust' + n, { color: 0xf0e6cc, shade: 0xc2b2a0, alpha: 1, ink: 1, sizeCurve: [[0, 0.35], [0.2, 0.62], [1, 0.5]] });
}

/** Plug the brush into the starter bolt, the hero's own flames, the goblin campfire and every kill. */
export function installFire(game) {
  for (const l of [game.vfx.paint, game.vfx.glow]) { const m = l?.mesh?.material ?? l?.material; if (m?.fragmentShader) { m.fragmentShader = m.fragmentShader.replace('vec3(1.0)) * 0.18', 'vec3(1.0)) * 0.05'); m.needsUpdate = true; } }
  const fire = new BrushFire(game), at = new THREE.Vector3(), last = { knuckles: new THREE.Vector3(), chimney: new THREE.Vector3() };
  Object.assign(FIRE_STYLE, {
    trail: (g, p, dt, L) => fire.trail(p, dt, L), hit: (g, p, L, e, pass) => fire.hit(p, L, e, pass), drop: (g, p) => fire.drop(p), cast: (g, player, point) => fire.cast(player, point),
    lick: (...a) => fire.lick(...a), scorch: (pos, r, life) => fire.scorch(pos, r, life), wildfire: (g, pos, r) => fire.wildfire(pos, r),
  });
  let power = 0;
  fire.steady.push((f, dt) => {
    const m = game.player?.model;
    if (!m || m.classId !== 'pyromancer' || m.h.hidden || m.root.visible === false || m._act?.name === 'death') return;
    power += (Math.max(m.H.shot, m.H.act === 'heavy' || m.H.act === 'throw' ? 1 : 0) - power) * Math.min(1, dt * 14);
    for (const [name, w, h, seed] of [['knuckles', 0.42, 0.62, 0.13], ['chimney', 0.27, 0.44, 0.71]]) {
      m.emitter(name, at);
      const v = last[name], vx = dt > 0 ? (at.x - v.x) / dt : 0, vz = dt > 0 ? (at.z - v.z) / dt : 0; v.copy(at);
      const sp = Math.min(1, 9 / Math.max(1e-3, Math.hypot(vx, vz))); f._write(FLAME, at.x, at.y - 0.04, at.z, -vx * sp * 0.10, 1, -vz * sp * 0.10, seed, w * (1 + 0.5 * power), h * (1 + 0.6 * power), 0, power);
    }
  });
  game.events.on('enemyKilled', ({ enemy }) => {
    if (enemy.type === 'mite' && fireTier(game) > 0) return;
    const r = enemy.baseRadius ?? 0.5, { x, z } = enemy.pos; _d.set(enemy.knock?.x ?? 0, 0, enemy.knock?.z ?? 0);
    fire.blot(x, z, r * (enemy.elite ? 2.6 : 1.9), { heading: _d.lengthSq() > 0.01 ? Math.atan2(_d.x, _d.z) : undefined, life: 5 });
    if (fireTier(game) < 2) for (let i = 0; i < 4; i++) fire.add(DROP, x, 0.7, z, { w: 0.14, h: 0.36, dur: 0.38, vel: [rnd(3) + _d.x * 0.3, 2 + Math.random() * 3, rnd(3) + _d.z * 0.3], g: 13, pow: 0 });
  });
  game.events.on('runStart', () => fire.clear());
  return fire;
}
