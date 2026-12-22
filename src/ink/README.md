# Inkfire: the game printed in ink

An opt-in art style. Run `npm start`, then open http://localhost:8080/?style=ink&unlockall and pick the Pyromancer.
Without `?style=ink` nothing in this folder is loaded and the game looks exactly as before.

## What is restyled

| Part | State |
|---|---|
| Hero | Pyromancer: new sculpt on the existing rig, with a paper cut-out edge so the hero is easy to find in a crowd |
| Enemy | Goblin Grunt (`husk`), including its elite look and burn, chill and shock |
| World | Act I, Thornwood: ground, water, grass and 38 props |
| Effects | Cinder Bolt, burning, Wildfire, scorch marks, kill splats, and a one-frame freeze on big hits |
| Interface | Skill bar, vitals, damage numbers and reaction names |
| Sound | Fire casts, normal kills, and the hush and drum of a big hit |

Everything else keeps today's model and is inked by the shader: the other enemies and heroes, the bosses and their
arenas, Acts II and III. The other menus and the top of the screen are untouched.

## Rules of the style

* **Paper is the background.** Dark means a body. Light means ground.
* **Colour has one job each.** Black with orange fire is you. Jade is goblins. Red and magenta are danger. The act's spot
  colour (cinnabar here) belongs to foliage only, and is duller than fire.
* **One hard light step.** Shade is the same colour pushed to violet. Cast shadows on the world are hatched.
* **Drawn on twos.** Flames and splats are redrawn 12 times a second, while they move at full frame rate.
* **Big effects stay on the ground**, under the crowd, so the horde stays readable.
* **The freeze is rare.** An elite, a boss, or five kills in one instant, at most once every 2.5 seconds. With
  `prefers-reduced-motion` the short pause stays and the flash is skipped.

## Files

| File | Job |
|---|---|
| `index.js` | `install()` before the game is built, `attach(game)` after. Big-hit freeze |
| `look.js` | Palette, the ink shader (replaces one three.js chunk for every lit material), final image pass |
| `bodies.js`, `models/*.glb` | Loads a sculpted body onto a game rig |
| `kit.js`, `world.js` | Thornwood props, ground, water, grass |
| `fire.js` | Brush flames, bursts, droplets and splats in two draw calls. Also inks today's effect sprites |
| `sound.js` | Brush swish, taiko and plucked string on the game's own synth |
| `../../css/ink.css` | Interface, every rule under `body.ink` |

The hooks in the rest of the game are small and do nothing unless they are set: `setCreature` (creatures), `RIG_SKIN`
(rig), `def.make` (biomes), `FIRE_STYLE` (fire effects).

## Rebuild the models

Setup is in [`art/README.md`](../../art/README.md). Then, from `art/forge`:

```bash
python goblin_ink.py build ../../src/ink/models/goblin.glb
```

```bash
python thornwood.py build ../../src/ink/models/thornwood.glb
```

`pyromancer.glb` is a copy of `art/concepts/models/c-inkfire-lod.glb`. Joint names carry two marks: `bone!1` turns gold
on elites, `bone!2` appears on elites only.
