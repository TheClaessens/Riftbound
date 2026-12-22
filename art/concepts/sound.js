// Three sound sketches of the same fire bolt, synthesised on the spot. Direction samples, not final audio.
let ac = null, bus = null, noise = null;
export function wake() {
  if (!ac) {
    ac = new (window.AudioContext ?? window.webkitAudioContext)(); bus = graph(ac);
  }
  ac.resume();
}
export function graph(ctx) {
  const out = ctx.createGain(), lim = ctx.createDynamicsCompressor(); out.gain.value = 0.5; out.connect(lim).connect(ctx.destination);
  const len = ctx.sampleRate * 2, room = ctx.createBuffer(2, len, ctx.sampleRate), n = ctx.createBuffer(1, len, ctx.sampleRate), nd = n.getChannelData(0);
  for (let c = 0; c < 2; c++) { const d = room.getChannelData(c); for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / len) ** 5; }
  for (let i = 0; i < len; i++) nd[i] = Math.random() * 2 - 1;
  const verb = ctx.createConvolver(), wet = ctx.createGain(); verb.buffer = room; wet.gain.value = 0.5; verb.connect(wet).connect(out); noise = n;
  return { ctx, out, verb };
}
export function cast(id, k = 1) { if (ac) VOICES[id](bus, ac.currentTime + 0.005, k); }

const env = (g, t, peak, a, d) => { g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(peak, t + a); g.gain.exponentialRampToValueAtTime(0.0001, t + a + d); };
function tone(b, t, { type = 'sine', f, to = f, peak, a = 0.004, d, wet = 0, slide = d }) {
  const o = b.ctx.createOscillator(), g = b.ctx.createGain(); o.type = type; o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(to, t + slide); env(g, t, peak, a, d);
  o.connect(g).connect(b.out); if (wet) { const w = b.ctx.createGain(); w.gain.value = wet; g.connect(w).connect(b.verb); } o.start(t); o.stop(t + a + d + 0.05);
}
function hiss(b, t, { type = 'bandpass', f, to = f, q = 1, peak, a = 0.01, d, wet = 0 }) {
  const s = b.ctx.createBufferSource(), l = b.ctx.createBiquadFilter(), g = b.ctx.createGain(); s.buffer = noise; l.type = type; l.Q.value = q; l.frequency.setValueAtTime(f, t); l.frequency.exponentialRampToValueAtTime(to, t + a + d); env(g, t, peak, a, d);
  s.connect(l).connect(g).connect(b.out); if (wet) { const w = b.ctx.createGain(); w.gain.value = wet; g.connect(w).connect(b.verb); } s.start(t, Math.random()); s.stop(t + a + d + 0.05);
}
export const VOICES = {
  // bellows, a soft anvil, crackle
  a(b, t, k) {
    hiss(b, t, { type: 'lowpass', f: 500, to: 2400, peak: 0.55 * k, a: 0.07, d: 0.38 }); tone(b, t + 0.05, { f: 130, to: 46, peak: 0.8 * k, d: 0.32 });
    tone(b, t + 0.05, { type: 'triangle', f: 622, peak: 0.10, d: 0.5, wet: 0.4 }); tone(b, t + 0.05, { f: 1660, peak: 0.05, d: 0.35, wet: 0.4 });
    for (let i = 0; i < 7; i++) hiss(b, t + 0.14 + i * 0.05 + Math.random() * 0.04, { f: 2200 + Math.random() * 2600, q: 5, peak: 0.28 * Math.random() + 0.08, a: 0.002, d: 0.022 });
  },
  // struck glass in open fifths, long stone tail
  b(b, t, k) {
    [[880, 1], [1320, 0.7], [1980, 0.45], [2637, 0.35]].forEach(([f, v], i) => { tone(b, t + i * 0.035, { f, peak: 0.17 * v * k, d: 1.1 - i * 0.15, wet: 1.1 }); tone(b, t + i * 0.035, { f: f * 2.756, peak: 0.05 * v, d: 0.22, wet: 0.8 }); });
    tone(b, t, { type: 'triangle', f: 110, peak: 0.22 * k, a: 0.09, d: 0.9, wet: 0.7 }); hiss(b, t, { type: 'highpass', f: 5200, peak: 0.10, a: 0.004, d: 0.10, wet: 0.6 });
  },
  // brush swish, taiko, plucked string
  c(b, t, k) {
    hiss(b, t, { f: 700, to: 4200, q: 1.6, peak: 0.6, a: 0.07, d: 0.05 }); const h = t + 0.11;
    tone(b, h, { f: 190, to: 62, slide: 0.09, peak: 1.0 * k, a: 0.002, d: 0.42, wet: 0.25 }); hiss(b, h, { type: 'lowpass', f: 1400, to: 200, peak: 0.7 * k, a: 0.001, d: 0.06 });
    tone(b, h + 0.02, { type: 'sawtooth', f: 294, to: 290, peak: 0.13, a: 0.002, d: 0.34, wet: 0.2 }); tone(b, h + 0.02, { type: 'square', f: 588, to: 583, peak: 0.05, a: 0.002, d: 0.14 });
  },
};
