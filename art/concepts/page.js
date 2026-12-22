import { Stage } from './stage.js';
import { cast, wake } from './sound.js';

// ---------------------------------------------------------------- the stage
const IDS = ['a', 'b', 'c'], HASH = { a: 'hearthforged', b: 'prismglass', c: 'inkfire' }, TOTAL = 16687848;
const $ = (q) => document.querySelector(q), $$ = (q) => [...document.querySelectorAll(q)];
const box = $('#stage'), canvas = $('#view'), note = $('#load'), still = matchMedia('(prefers-reduced-motion: reduce)');
const base = new URL('.', import.meta.url).href;
let stage = null, sel = null, clip = 'idle', angle = 'eye', paused = still.matches, seen = true, dirty = true, cam = { yaw: 0.42, pitch: 0.13 }, want = { ...cam }, held = false, t = 0;

const narrow = () => box.clientWidth < 640;
const shown = () => (sel ? [sel] : IDS);
function layout() {
  if (!stage) return;
  const w = box.clientWidth, h = box.clientHeight, n = shown().length;
  stage.renderer.setPixelRatio(Math.min(devicePixelRatio, n > 1 ? 1.5 : 2)); stage.resize(w, h, n); dirty = true;
}
function mark() {
  for (const b of $$('#plates button')) b.setAttribute('aria-pressed', String(b.dataset.id === sel));
  $('#all').setAttribute('aria-pressed', String(!sel)); box.dataset.sel = sel ?? 'all';
}
function pick(id, push = true) {
  sel = id; mark(); layout();
  if (push) history.replaceState(null, '', id ? '#' + HASH[id] : location.pathname + location.search);
}
function play(c) {
  clip = c; dirty = true; for (const b of $$('#clips button')) b.setAttribute('aria-pressed', String(b.dataset.clip === c));
  if (stage) for (const id of IDS) stage.exhibits[id]?.hero.play(c);
  if (paused && c !== 'idle') setPaused(false);
}
function setPaused(v) { paused = v; $('#pause').textContent = v ? 'Play' : 'Pause'; dirty = true; }

let last = 0;
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  if (!seen || document.hidden || (paused && !dirty && !held)) return;
  dirty = false; if (!paused) t += dt;
  const k = 1 - Math.exp(-dt * 7), sway = held || paused ? 0 : Math.sin(t * 0.32) * 0.22;
  cam.yaw += (want.yaw + sway - cam.yaw) * k; cam.pitch += (want.pitch - cam.pitch) * k;
  if (paused && Math.abs(want.yaw - cam.yaw) + Math.abs(want.pitch - cam.pitch) > 0.002) dirty = true;
  const ids = shown(); Object.assign(stage.orbit, cam); stage.orbit.dist = stage.fit(2.8, 3.75); stage.target.set(0.06, 1.24, 0);
  for (const id of ids) if (!paused || !stage.exhibits[id].t) stage.exhibits[id].update(dt);
  stage.renderPanels(ids);
}

function controls() {
  let from = null, moved = 0;
  canvas.addEventListener('pointerdown', (e) => { from = { x: e.clientX, y: e.clientY, ...want }; moved = 0; held = true; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener('pointermove', (e) => {
    if (!from) return; const dx = e.clientX - from.x, dy = e.clientY - from.y; moved = Math.max(moved, Math.hypot(dx, dy));
    want.yaw = from.yaw - dx * 0.0085; want.pitch = Math.min(1.1, Math.max(-0.04, from.pitch + dy * 0.005)); dirty = true;
  });
  const up = (e) => { if (e.type === 'pointerup' && from && moved < 6 && !sel) { const r = canvas.getBoundingClientRect(); pick(IDS[Math.min(2, Math.floor((e.clientX - r.left) / r.width * 3))]); } from = null; held = false; };
  canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
  canvas.addEventListener('keydown', (e) => { const d = { ArrowLeft: [-0.2, 0], ArrowRight: [0.2, 0], ArrowUp: [0, 0.1], ArrowDown: [0, -0.1] }[e.key]; if (!d) return; e.preventDefault(); want.yaw += d[0]; want.pitch = Math.min(1.1, Math.max(-0.04, want.pitch + d[1])); dirty = true; });
  for (const b of $$('#plates button')) b.onclick = () => pick(sel === b.dataset.id && !narrow() ? null : b.dataset.id);
  $('#all').onclick = () => pick(null);
  for (const b of $$('#clips button')) b.onclick = () => play(b.dataset.clip);
  $('#pause').onclick = () => setPaused(!paused);
  $('#angle').onclick = () => { angle = angle === 'eye' ? 'game' : 'eye'; $('#angle').setAttribute('aria-pressed', String(angle === 'game')); want.pitch = angle === 'game' ? 0.711 : 0.13; want.yaw = angle === 'game' ? Math.PI / 4 : 0.42; dirty = true; };
  addEventListener('hashchange', route);
  new ResizeObserver(layout).observe(box);
  new IntersectionObserver(([e]) => { seen = e.isIntersecting; }).observe(box);
}
function route() { const id = IDS.find((i) => '#' + HASH[i] === location.hash); if (id) pick(id, false); else if (!location.hash) pick(narrow() ? 'c' : null, false); }

async function boot() {
  for (const b of $$('[data-sound]')) b.onclick = () => { wake(); cast(b.dataset.sound); };
  try { stage = new Stage(canvas); } catch { note.textContent = 'This browser has WebGL turned off, so this is a still picture. The rest of the page works as normal.'; return; }
  const got = new Map(), tell = (url, n) => { got.set(url, n); const s = [...got.values()].reduce((a, b) => a + b, 0); note.textContent = `Loading the models: ${(Math.min(s, TOTAL) / 1e6).toFixed(0)} of ${(TOTAL / 1e6).toFixed(0)} MB`; $('#bar').style.width = Math.min(100, s / TOTAL * 100) + '%'; };
  try { await Promise.all(IDS.map((id) => stage.load(id, base, tell))); } catch (e) { note.textContent = 'The models did not load. Reload the page to try again.'; console.error(e); return; }
  setPaused(paused); controls(); route(); play('idle'); box.classList.add('live'); window.stage = stage; requestAnimationFrame(frame);
}

// ---------------------------------------------------------------- HUD samples, one per direction
const FLAME = 'M0-15C7-7 11-2 9 6 7 13-7 13-9 6-10 1-5-1-4-6-1-4 0-8 0-15Z', STAR = 'M0-14 4-5 14-7 7 1 12 11 1 7-8 13-6 3-14-3-4-4Z', WAVE = 'M-13 5C-9-9 3-13 12-7 5-7 3-2 7 3 1 0-4 4-3 10-7 10-11 9-13 5Z', RUN = 'M-13-8 0-8 12 0 0 8-13 8-3 0Z';
const ICONS = [FLAME, STAR, WAVE, RUN], KEYS = ['1', '2', '3', 'Space'];
const HUD = {
  a: () => `<defs><radialGradient id="ha" cx=".38" cy=".3"><stop offset="0" stop-color="#ffc06a"/><stop offset=".45" stop-color="#e2541a"/><stop offset="1" stop-color="#7a1c10"/></radialGradient><linearGradient id="hb" x2="0" y2="1"><stop offset="0" stop-color="#ffe08a"/><stop offset=".5" stop-color="#c98a34"/><stop offset="1" stop-color="#7a4a1c"/></linearGradient></defs>
    <path d="M64 46h360q8 0 8 9v38q0 9-8 9H64z" fill="#5b3420"/><path d="M66 52h354M66 96h354" stroke="#d9a765" stroke-width="2" stroke-dasharray="7 5"/>
    <circle cx="66" cy="74" r="50" fill="url(#hb)"/><circle cx="66" cy="74" r="40" fill="#2a1614"/><path d="M27 66q20-9 39-1t39-2a40 40 0 0 1-78 3Z" fill="url(#ha)" transform="translate(0 -4)"/><circle cx="66" cy="74" r="40" fill="none" stroke="#4a2414" stroke-width="3"/><path d="M42 54q8-12 22-13" stroke="#fff3cf" stroke-width="5" stroke-linecap="round" fill="none" opacity=".7"/>
    ${[0, 1, 2, 3, 4, 5].map((i) => `<circle cx="${66 + 45 * Math.cos(i * 1.047)}" cy="${74 + 45 * Math.sin(i * 1.047)}" r="3.4" fill="#fff0b8" stroke="#7a4a1c"/>`).join('')}
    ${ICONS.map((d, i) => `<g transform="translate(${166 + i * 70} 74)"><rect x="-27" y="-27" width="54" height="54" rx="10" fill="url(#hb)"/><rect x="-22" y="-22" width="44" height="44" rx="7" fill="#f1dcae"/><path d="${d}" fill="${['#e2541a', '#c23a16', '#3f8f7a', '#7d5a2c'][i]}" stroke="#4a2414" stroke-width="2" stroke-linejoin="round" transform="scale(1.1)"/><text y="42" class="k">${KEYS[i]}</text></g>`).join('')}`,
  b: () => { const pane = ['#ffb42c', '#ff7a1c', '#e23a1c', '#c4123a', '#8a1c78', '#5a2ab0', '#2a48d8', '#1a86c8'];
    return `<path d="M64 60H430V96H64z" fill="#1a1230" stroke="#c98a34" stroke-width="3"/>
    ${pane.map((c, i) => { const a = i * Math.PI / 4 - Math.PI / 2, b = a + Math.PI / 4, p = (r, x) => `${(66 + r * Math.cos(x)).toFixed(1)} ${(74 + r * Math.sin(x)).toFixed(1)}`; return `<path d="M${p(14, a)}L${p(42, a)}Q${p(52, (a + b) / 2)} ${p(42, b)}L${p(14, b)}Z" fill="${i < 6 ? c : '#241c3c'}" stroke="#0c0818" stroke-width="4" stroke-linejoin="round"/>${i < 6 ? `<path d="M${p(20, a + 0.12)}L${p(38, a + 0.12)}" stroke="#fff" opacity=".45" stroke-width="2.5"/>` : `<path d="M${p(18, a + 0.3)}L${p(30, a + 0.5)}L${p(42, a + 0.3)}" stroke="#6a5a90" fill="none"/>`}`; }).join('')}
    <circle cx="66" cy="74" r="13" fill="#ffe9a8" stroke="#0c0818" stroke-width="4"/><circle cx="66" cy="74" r="50" fill="none" stroke="#e0a83c" stroke-width="4"/>
    ${ICONS.map((d, i) => { const c = [['#ff7a1c', '#c4121c'], ['#ffb42c', '#e23a1c'], ['#3aa0e8', '#2a48d8'], ['#b05ae0', '#5a2ab0']][i]; return `<g transform="translate(${166 + i * 70} 72)"><path d="M-25 34V-12Q-22-30 0-46 22-30 25-12V34Z" fill="${c[1]}" stroke="#e0a83c" stroke-width="4"/><path d="M-25-8 0-20 25-8M-25 20H25M0-46V-20M-14 20V34M14 20V34" stroke="#0c0818" stroke-width="3" fill="none"/><path d="M-22-12Q-19-27-2-39V-22L-22-12Z" fill="${c[0]}" opacity=".8"/><path d="${d}" transform="translate(0 6)" fill="#fff3cf"/><text y="54" class="k">${KEYS[i]}</text></g>`; }).join('')}`; },
  c: () => `<defs><pattern id="dots" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><circle cx="3.5" cy="3.5" r="2.1" fill="#120d18"/></pattern></defs>
    <path d="M4 92 18 40 60 44 230 34 236 50 222 88 120 98 60 94Z" fill="#120d18"/><path d="M22 84 32 50 70 52 176 45 164 80 90 88Z" fill="#f0381c"/><path d="M110 86 128 48 176 45 164 80Z" fill="url(#dots)" opacity=".55"/><path d="M168 80 180 45 222 42 212 78Z" fill="#3a2c4c"/><text x="40" y="78" class="n">812</text>
    <path d="M10 104 70 100 190 104 196 110 60 114Z" fill="#f2a51e"/>
    ${ICONS.map((d, i) => `<g transform="translate(${272 + i * 47} ${70 + (i % 2) * 6})"><path d="M-14-34 27-38 15 32-27 36Z" fill="${i ? '#120d18' : '#f0381c'}"/><path d="M-10-29 20-32 10 26-20 29Z" fill="${i ? '#f6ead2' : '#120d18'}"/><path d="${d}" fill="${['#f2a51e', '#f0381c', '#120d18', '#120d18'][i]}" transform="translate(0 -2) scale(.95)"/><text x="-3" y="54" class="k">${KEYS[i]}</text></g>`).join('')}`,
};
for (const el of $$('[data-hud]')) el.innerHTML = HUD[el.dataset.hud]();
boot();
