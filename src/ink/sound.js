// =====================================================================================
//  Ink sound: brush swish, taiko and plucked strings, drawn with the game's own synth helpers.
//  Overrides handlers on this one GameAudio instance; every sound that is not listed here stays.
// =====================================================================================
const SCALE = [294, 330, 392, 440, 523, 587];             // D yo scale: the string walks it as the bolts fly

export function installSound(audio) {
  const cast = audio._onCast, killed = audio._onEnemyKilled;
  let step = 0, last = -1;
  const drum = (gain, freq, delay = 0) => {               // taiko: skin slap, falling body, short room
    audio._tone({ type: 'sine', freq, freqEnd: freq * 0.36, dur: 0.34, gain, attack: 0.003, delay });
    audio._noise({ dur: 0.05, gain: gain * 0.55, attack: 0.002, filterType: 'lowpass', freqStart: 1400, freqEnd: 260, delay });
  };
  const pluck = (freq, gain, delay = 0) => {              // shamisen: bright attack over a short string
    audio._tone({ type: 'sawtooth', freq, freqEnd: freq * 0.985, dur: 0.24, gain, attack: 0.003, delay, filter: { type: 'lowpass', freq: 2600, Q: 2 } });
    audio._tone({ type: 'square', freq: freq * 2, freqEnd: freq * 1.98, dur: 0.07, gain: gain * 0.4, attack: 0.002, delay });
  };

  audio._onCast = function (e) {
    if (e.def.element !== 'fire') return cast.call(this, e);
    if (!this._canPlaySound('fire', 2, 100)) return;
    try {
      const now = this._now(), strong = now - last > 0.9; last = now;
      this._noise({ dur: 0.10, gain: 0.13, attack: 0.03, filterType: 'bandpass', freqStart: 700, freqEnd: 4200, Q: 1.6 });
      drum(strong ? 0.17 : 0.09, strong ? 150 : 130, 0.05);                      // held fire is a roll, not a wall of downbeats
      pluck(SCALE[step++ % SCALE.length], strong ? 0.035 : 0.022, 0.06);
    } catch { /* audio is never worth a crash */ }
  };

  audio._onEnemyKilled = function (e) {
    if (e.enemy.boss || e.enemy.elite) return killed.call(this, e);
    if (!this._canPlaySound('enemy_killed', 3, 100)) return;
    try {                                                                         // a wet flick and a woodblock
      this._noise({ dur: 0.05, gain: 0.05, attack: 0.004, filterType: 'bandpass', freqStart: 2600, freqEnd: 700, Q: 1.2 });
      this._tone({ type: 'triangle', freq: 620 + Math.random() * 240, freqEnd: 420, dur: 0.045, gain: 0.05, attack: 0.002 });
    } catch { /* same */ }
  };

  return {
    // the big hit: everything drops out for a breath, then the great drum
    bigHit(hush = 0.09) {
      const bus = audio.sfxBus, ctx = audio.ctx;
      if (!bus || !ctx || !audio._canPlaySound('ink_big', 1, 400)) return;
      const t = ctx.currentTime;
      try {
        bus.gain.cancelScheduledValues(t); bus.gain.setValueAtTime(1, t); bus.gain.linearRampToValueAtTime(0.02, t + 0.012); bus.gain.setValueAtTime(0.02, t + hush); bus.gain.linearRampToValueAtTime(1, t + hush + 0.006);
        drum(0.34, 118, hush + 0.004); drum(0.20, 84, hush + 0.012); pluck(147, 0.06, hush + 0.02);
        audio._noise({ dur: 0.5, gain: 0.07, attack: 0.01, filterType: 'lowpass', freqStart: 900, freqEnd: 120, delay: hush });
      } catch { /* same */ }
    },
  };
}
