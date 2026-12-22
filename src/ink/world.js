import * as THREE from 'three';
import { BIOMES } from '../game/world.js';
import { patchEnv } from '../game/env/common.js';
import { createGround } from '../game/env/ground.js';
import { createField } from '../game/env/field.js';
import { createWaterMaterial } from '../game/env/water.js';
import { INK } from './look.js';
import { makeKit, propMaterial, lineMaterial } from './kit.js';

// =====================================================================================
//  Act I on paper: the same Thornwood layout, collisions and terrain as biomes/forest.js,
//  printed as an ink painting. Ground = paper with pale washes that dry with a dark tide line;
//  the trail is bare paper held by two broken brush strokes; water is a blue-grey wash.
// =====================================================================================

const PAPER_PARS = /* glsl */`
uniform sampler2D uMask; uniform vec2 uMaskOrigin; uniform float uMaskSize;
uniform vec3 uPaper, uWashA, uWashB, uInk;
varying float vEnvNY;
float brushLine(float d, float w, vec2 q) {                 // d: signed distance to the stroke (m); dry gaps along it
  float p = envNoise(q * 0.55) * 0.7 + envNoise(q * 2.3) * 0.3, ww = w * (0.35 + 1.1 * p);
  float dry = smoothstep(0.30, 0.42, envNoise(q * vec2(0.8, 0.8) + 40.0) + 0.25 * envNoise(q * 7.0));
  float aa = fwidth(d) + 0.01;
  return (1.0 - smoothstep(ww - aa, ww + aa, abs(d))) * dry;
}
`;
const PAPER_COLOR = /* glsl */`
{
  vec2 xz = vEnvWorld.xz;
  vec4 m = texture(uMask, (xz - uMaskOrigin) / uMaskSize);
  float fine = envNoise(xz * 2.1), mid = envNoise(xz * 0.31), fib = envNoise(xz * vec2(9.0, 2.2)) * 0.5 + envNoise(xz * vec2(2.4, 8.0) + 9.0) * 0.5;
  vec3 c = uPaper * (0.975 + 0.05 * fib);
  // washes: two pigments, each with the darker rim a puddle leaves when it dries
  float wa = envFbm(xz * 0.052) + (fine - 0.5) * 0.025, wb = envFbm(xz * 0.083 + 31.0) + (fine - 0.5) * 0.03;
  float aa = 0.006 + fwidth(wa);
  c = mix(c, uWashA, 0.50 * smoothstep(0.53 - aa, 0.53 + aa, wa) + 0.22 * (smoothstep(0.515, 0.53, wa) - smoothstep(0.53, 0.56, wa)));
  c = mix(c, uWashB, 0.42 * smoothstep(0.58 - aa, 0.58 + aa, wb) + 0.20 * (smoothstep(0.565, 0.58, wb) - smoothstep(0.58, 0.61, wb)));
  // trail: clean paper between two brush strokes
  float pth = m.r + (mid - 0.5) * 0.22 + (fine - 0.5) * 0.05;
  c = mix(c, uPaper * 1.035, smoothstep(0.44, 0.50, pth));
  float slopeP = max(length(vec2(dFdx(m.r), dFdy(m.r))) / max(length(fwidth(xz)), 1e-4), 0.05);
  c = mix(c, uInk, 0.62 * brushLine((pth - 0.47) / 0.32, 0.075, xz));
  // cart ruts and pebble dots on the trail
  float dot_ = envNoise(xz * 3.3 + 5.0);
  c = mix(c, mix(uWashB, uInk, 0.35), smoothstep(0.86, 0.88, dot_) * smoothstep(0.55, 0.7, pth) * 0.7);
  // shore: one loaded stroke, then a wet wash
  float w = (m.g - 0.5) * 10.0 + (mid - 0.5) * 0.35;
  c = mix(c, uWashB * 0.86, smoothstep(-1.5, -0.4, w) * 0.55);
  c = mix(c, uInk, 0.9 * brushLine(w + 0.10, 0.17, xz));
  // banks and hillsides turn to dry-brushed rock
  float st = 1.0 - smoothstep(0.72, 0.90, vEnvNY);
  float strk = envNoise(vec2(dot(xz, vec2(0.7071)) * 5.0, vEnvWorld.y * 0.9 + dot(xz, vec2(0.7071, -0.7071)) * 0.35));
  c = mix(c, mix(uWashB, uInk, smoothstep(0.52, 0.60, strk) * 0.75), st);
  // the world runs out: beyond the tree line there is only paper
  c = mix(c, uPaper, smoothstep(66.0, 92.0, length(xz)));
  diffuseColor.rgb = c;
}
`;

function paperGround({ mask, heightFn, pal }) {
  const mesh = createGround({ mask, heightFn, pal: { groundA: 0, groundB: 0, groundDark: 0, path: 0, pathEdge: 0, bank: 0, slope: 0 }, segments: 160 });
  mesh.material.dispose();
  const C = (h) => new THREE.Color(h), uniforms = {
    uMask: { value: mask.texture }, uMaskOrigin: { value: mask.origin }, uMaskSize: { value: mask.size },
    uPaper: { value: C(pal.paper) }, uWashA: { value: C(pal.washA) }, uWashB: { value: C(pal.washB) }, uInk: { value: C(INK.ink) },
  };
  const m = new THREE.MeshLambertMaterial({ color: 0xffffff });
  m.defines = { INK_WORLD: '0.42' };
  mesh.material = patchEnv(m, { key: 'ink-ground', uniforms, vertexPars: 'varying float vEnvNY;', vertexMain: 'vEnvNY = normal.y;', fragmentPars: PAPER_PARS, colorFragment: PAPER_COLOR, cloud: false, haze: false, grade: false });
  mesh.userData.uniforms = uniforms;
  const { geometry } = mesh;
  mesh.userData.dispose = () => { geometry.dispose(); mesh.material.dispose(); };
  return mesh;
}

// Grass: loose brush flicks instead of a lawn. Dark at the root, running dry toward the tip.
function brushField(o) {
  const mesh = createField(o), m = mesh.material;
  m.defines = { ...m.defines, INK_WORLD: '0.3' };
  const compile = m.onBeforeCompile, key = m.customProgramCacheKey();
  m.onBeforeCompile = (sh, r) => {
    compile(sh, r);
    sh.fragmentShader = sh.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\nif ( vFieldT > 0.62 + 0.60 * envNoise( vec2( vFieldT * 9.0, vFieldVar * 60.0 ) + vEnvWorld.xz * 3.0 ) ) discard;');
  };
  m.customProgramCacheKey = () => `ink-${key}`;
  return mesh;
}

const WATER = /* glsl */`
{
  float edge = max(vWUv.x, -2.0) + (envNoise(vEnvWorld.xz * 0.7) - 0.5) * 0.4, tw = floor(uInkT * 6.0) / 6.0;      // drawn on fours
  vec2 f = vec2(vWUv.x, vWUv.y - tw * 0.8);
  vec3 c = mix(uShallow, uDeep, smoothstep(0.5, 0.62, edge * 0.34 + envFbm(vEnvWorld.xz * 0.22) * 0.55));
  float n = envNoise(f * vec2(1.5, 0.22)), k = envNoise(f * vec2(3.1, 0.5) + 7.0);
  c = mix(c, uFoam, smoothstep(0.70, 0.73, n) * smoothstep(0.35, 0.45, k));                                       // long paper-white strokes
  c = mix(c, uDeep * 0.55, smoothstep(0.80, 0.83, envNoise(f * vec2(1.9, 0.18) + 19.0)) * 0.6);
  float lap = 0.40 + 0.16 * sin(vWUv.y * 1.3 - tw * 2.0) + 0.35 * envNoise(f * vec2(0.6, 0.9));
  c = mix(c, uFoam, smoothstep(0.10, 0.05, abs(edge - lap)) * step(0.25, k));
  diffuseColor.rgb = c;
}
`;
export function installWorld(inkTime) {
  const waterMaterial = (pal, o) => {
    const base = createWaterMaterial(pal, o), u = { ...base.userData.uniforms, uInkT: inkTime };
    base.dispose();
    const m = new THREE.MeshLambertMaterial({ color: 0xffffff });
    m.defines = { INK_WORLD: '0.3' };
    return patchEnv(m, { key: 'ink-water', uniforms: u, vertexPars: 'varying vec2 vWUv;', vertexMain: 'vWUv = uv;', fragmentPars: 'uniform vec3 uDeep, uShallow, uFoam; uniform float uInkT; varying vec2 vWUv;', colorFragment: WATER, cloud: false, haze: false, grade: false });
  };

  const forest = BIOMES.verge;
  BIOMES.verge = {
    ...forest, id: 'forest-ink',
    atmos: { background: INK.paper, hemiSky: 0xffffff, hemiGround: 0xffffff, hemiIntensity: 1, moon: 0xffffff, moonIntensity: 3, grade: { tint: [1, 1, 1], saturation: 1, contrast: 1, vignette: 0.10 } },
    env: { haze: INK.paper, saturation: 1, lift: 0, dapple: 0, cloudCover: 1, cloudDark: 1, wind: 0.6, windDir: [0.8, 0.6], edgeHaze: [66, 100], edgeHazeMax: 1 },
    rim: [0xffffff, 0],
    ground: { paper: INK.paper, washA: 0xc2c6a4, washB: 0xc8b69e },
    grass: { count: 15000, height: 0.66, width: 0.11, density: 0.95, patchLo: 0.30, clump: [7, 15], clumpRadius: 0.34, colors: { root: 0x5b5a5c, tipA: 0x8f9580, tipB: 0xb3ab84 } },
    flowers: null,
    water: { deep: INK.waterDeep, shallow: INK.water, foam: INK.bone, speed: 0.8, level: -0.08 },
    motes: [{ kind: 'leaf', count: 70, colors: [0xb8432c, 0xd9704a], size: 0.42, height: 7, fall: 0.6, drift: [0.6, -0.2], opacity: 1 }],
    make: {
      kit: makeKit(),
      createGround: paperGround, createField: brushField, createPropMaterial: propMaterial, createWaterMaterial: waterMaterial,
      keep: (x, z, far) => { const r = Math.hypot(x, z); return r < 62 || ((Math.sin(x * 12.9898 + z * 78.233) * 43758.5453) % 1 + 1) % 1 > (far ? 0.45 : 0.3) + (r - 62) / 90; },   // thins out into blank paper
      after({ root, near, owned }) {
        const line = lineMaterial(0.052);
        for (const m of near) {
          const hull = new THREE.Mesh(m.geometry, line);
          hull.name = m.name.replace('env.props', 'env.line');
          hull.matrixAutoUpdate = false;
          hull.receiveShadow = hull.castShadow = false;
          hull.userData.dispose = () => {};
          root.add(hull); owned.push(hull);
        }
        owned.push({ userData: { dispose: () => line.dispose() } });
      },
    },
  };
}
