# Art direction concepts: the Pyromancer three ways

A baseline for restyling the game. Same hero, same 26-bone rig, same procedural animation code, three styles:

| | Style | In one line |
|---|---|---|
| `a` | **Hearthforged** | Sculpted, hand-painted storybook fantasy |
| `b` | **Prismglass** | Leaded stained glass with a fire burning inside it |
| `c` | **Inkfire** | Graphic ink: blade shapes, flat colour, a line that boils |

Nothing in `src/` imports this folder. The shipped game is unchanged.

**Inkfire was chosen.** The first full slice of it runs in the real game with `?style=ink`: see [`src/ink/README.md`](../src/ink/README.md).

## Look at them

Run `npm start` in the repo root, then open:

* http://localhost:8080/art/concepts/index.html : the comparison page (live 3D, play-size crops, direction notes)
* http://localhost:8080/art/concepts/play.html?unlockall : the real game with a switcher that swaps the Pyromancer's body. Add `&concept=a`, `b` or `c` to start in one. Pick the Pyromancer.

## How a model is made

The models are still written as code, but the code now sculpts instead of stacking primitives.

1. **Sculpt** (`forge/sdf.py`): shapes are signed distance functions, so they blend, carve, drape and wrinkle.
2. **Mesh** (`forge/forge.py`): sparse marching cubes at 4 mm, then edge collapse to a triangle budget. A part that would lose its volume gets a bigger budget.
3. **Paint** (`forge/paint.py`, or `ink()` in `concept_c.py`): every texel is projected back on the exact sculpt and painted from its curvature, facing, occlusion and distance to the next material.
4. **Skin**: smooth weights on the game's bone names, so `src/game/heroes/pyromancer.js` animates it as is.
5. **Export**: one GLB per hero. `-lod.glb` is the version for play distance.

Prismglass skips 1 to 3. `forge/glass.py` lays bevelled panes and lead cames on parametric surfaces, and a shader lights them from the fire inside.

## Rebuild

Python 3.13, which the current `bpy` wheel needs. Nothing here is needed to run the game or view the models.

```bash
pip install numpy scipy numba scikit-image pillow xatlas fast-simplification trimesh embreex bpy
```

```bash
cd art/forge
python concept_a.py build ../concepts/models/a-hearthforged.glb      # lod: play-distance version, preview: Cycles contact sheet
python concept_b.py ../concepts/models/b-prismglass.glb              # GLASS_LOD=1 for the play-distance version
python concept_c.py build ../concepts/models/c-inkfire.glb
python grounds.py a ../concepts/models/a-ground.glb                  # a | b | c
```

A full build takes one to two minutes, Prismglass a few seconds.

## Runtime files (`concepts/`)

| File | Role |
|---|---|
| `looks.js` | One entry per style: material or shader, light, backdrop, fire, emitters |
| `hero.js` | Loads a GLB and poses it with the game's own `animate()` |
| `flame.js` | Fire in three dialects: paint, glass, ink |
| `stage.js`, `page.js`, `index.html` | The comparison page |
| `sound.js` | Three synthesised cast sounds, as direction samples only |
| `ingame.js`, `play.html` | Swaps the body inside the live game |

## Known limits

* Only the hero is restyled. In `play.html` the world, enemies, effects and interface are today's.
* The play-distance models are 4 to 15 times heavier than today's 1,921-triangle hero. That is fine for one hero on screen. Enemies need their own, much smaller budget.
* Status tints and the hit flash are not wired up for the concept bodies.
