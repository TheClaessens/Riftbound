import * as THREE from 'three';

// =====================================================================================
//  INKFIRE render core: every lit surface in the game becomes flat ink.
//  Instead of patching materials one by one, install() replaces three.js' last lighting chunk,
//  so today's models are inked as well until they get their own sculpt.
//    light  → one hard step (sun + shadow map decide, light colours are ignored)
//    shade  → the same pigment pushed to violet; world surfaces get brush hatching on top
//    glow   → strong emissive becomes flat colour (eyes, coals, hit flash), weak emissive tints
//  World materials set `defines.INK_WORLD` (they carry vEnvWorld from env/common.js).
// =====================================================================================

export const INK = {
  ink: 0x120d18, ink2: 0x2b2236, bone: 0xf6ead2, paper: 0xeadfc6, vermilion: 0xf0381c, ochre: 0xf2a51e,
  cinnabar: 0xb8432c,          // Act I spot colour: foliage only, duller than fire so it never reads as a hit
  wash: 0xd4c6ac, water: 0x8496a4, waterDeep: 0x566a80,
};

const uniforms = { uInkTime: { value: 0 } };
export const inkTime = uniforms.uInkTime;
/** The one-frame inked freeze: { on 0/1, where on screen (uv) }. */
export const inkFreeze = { uInkFreeze: { value: 0 }, uInkAt: { value: new THREE.Vector2(0.5, 0.5) } };


const INK_FRAGMENT = /* glsl */`
#if ( defined( LAMBERT ) || defined( STANDARD ) ) && NUM_DIR_LIGHTS > 0
{
  vec3 inkP = diffuseColor.rgb;                                   // pigment
  float inkLum = dot( inkP, vec3( 0.3, 0.59, 0.11 ) );
  // how much light arrived, read back from the diffuse term (shadow map and point lights included)
  float inkL = dot( reflectedLight.directDiffuse, vec3( 1.0 ) ) * 3.14159 / max( dot( inkP * directionalLights[ 0 ].color, vec3( 1.0 ) ), 1e-4 );
  float inkN = dot( normal, directionalLights[ 0 ].direction );
  vec3 inkShade = inkP * vec3( 0.52, 0.36, 0.62 ) + vec3( 0.026, 0.012, 0.050 ) * smoothstep( 0.0, 0.2, inkLum );
  vec3 inkDeep = inkP * vec3( 0.28, 0.16, 0.38 ) + vec3( 0.012, 0.004, 0.026 );
  #ifdef INK_WORLD
    vec2 inkQ = ( mat3( viewMatrix ) * vEnvWorld ).xy;            // screen-aligned but pinned to the world: strokes never swim
    float inkB = envNoise( inkQ * vec2( 2.6, 5.4 ) ) - 0.5;
    float inkW = 0.05 + fwidth( inkL );
    float t1 = smoothstep( 0.24 - inkW, 0.24 + inkW, inkL + inkB * 0.30 );
    // hatching: diagonal strokes, broken and pressure-sensitive, one weight for form and one for cast shadow
    float inkD = ( inkQ.x + inkQ.y * 0.8 ) * 2.9 + envNoise( inkQ * 0.9 ) * 0.9;
    float inkH = abs( fract( inkD ) - 0.5 ) * 2.0;
    float inkPr = 0.40 + 0.34 * envNoise( vec2( floor( inkD ) * 7.3, ( inkQ.x - inkQ.y ) * 0.55 ) );
    float hat = smoothstep( inkPr - 0.16, inkPr + 0.16, inkH ) ;
    vec3 inkMid = mix( inkP, inkShade, INK_WORLD );
    vec3 c = mix( mix( inkMid, inkShade, hat ), inkP, t1 );
    c = mix( c, inkDeep, ( 1.0 - smoothstep( -0.52, -0.40, inkN + inkB * 0.3 ) ) * 0.75 );
  #else
    float inkW = 0.03 + fwidth( inkL );
    float t1 = smoothstep( 0.14 - inkW, 0.14 + inkW, inkL );
    float t2 = smoothstep( -0.42, -0.34, inkN );
    vec3 c = mix( mix( inkDeep, inkShade, t2 ), inkP, t1 );
    c = mix( c, min( inkP * 1.18 + 0.025, vec3( 1.0 ) ), smoothstep( 0.80, 0.84, inkN ) * t1 * step( 0.06, inkLum ) );
  #endif
  float inkE = max( totalEmissiveRadiance.r, max( totalEmissiveRadiance.g, totalEmissiveRadiance.b ) );
  float inkF = smoothstep( 0.30, 0.42, inkE );
  outgoingLight = mix( c + totalEmissiveRadiance, totalEmissiveRadiance / max( inkE, 0.5 ), inkF );       // flat and at full strength: a half-lit flame is just brown
  if ( ! ( dot( outgoingLight, vec3( 1.0 ) ) < 1e4 ) ) outgoingLight = inkShade;   // a NaN normal must never reach bloom
}
#endif
`;

/** Before the first material compiles. */
export function installShader() {
  THREE.ShaderChunk.opaque_fragment = INK_FRAGMENT + THREE.ShaderChunk.opaque_fragment;
}

/** Print the palette as authored: no tone curve, barely any bloom, HDR spells keep their hue instead of clipping to yellow. */
export function setupEngine(engine) {
  const r = engine.renderer;
  r.toneMapping = THREE.NoToneMapping;
  r.toneMappingExposure = 1;
  engine.bloom.strength = 0.12; engine.bloom.radius = 0.3; engine.bloom.threshold = 1.0;
  engine.sun.shadow.intensity = 1;
  const g = engine.grade.material;
  // The hero is always cut out with a paper edge (the engine draws it only when something covers them): a dark
  // figure in a dark crowd has to be found in one glance. The warm / red danger rim still takes over on top.
  const swap = (from, to) => { if (!g.fragmentShader.includes(from)) console.warn('[ink] grade shader changed, skipped:', from.slice(0, 48)); g.fragmentShader = g.fragmentShader.replace(from, to); };
  swap('if (isHero < 0.5 && (gate > 0.0 || lowRim > 0.0))', 'if (isHero < 0.5)');
  swap('vUv + dir * uHeroPx.x', 'vUv + dir * uHeroPx.x * 1.45');
  swap('col = mix(col, lightC, hin * rimK);', 'col = mix(col, mix(vec3(1.0, 0.95, 0.84), lightC, rimK), hin);');
  swap('gl_FragColor = vec4(max(col, vec3(0.0)), 1.0);', /* glsl */`
      col = max(col, vec3(0.0));
      float peak = max(col.r, max(col.g, col.b));
      if (peak > 1.0) col = mix(col / peak, vec3(1.0), 0.35 * smoothstep(1.6, 6.0, peak));
      if (uInkFreeze > 0.5) {                                             // the big hit: one drawing in two inks, with speed lines
        float lum = dot(col, vec3(0.3, 0.59, 0.11)), sat = peak - min(col.r, min(col.g, col.b));
        vec2 fd = (vUv - uInkAt) * vec2(1.7778, 1.0); float fr = length(fd), fa = atan(fd.y, fd.x) * 38.0, id = floor(fa);
        float h = fract(sin(id * 12.9898 + 4.1) * 43758.5453), ray = step(0.42 + 0.5 * h, fr) * step(abs(fract(fa) - 0.5), 0.10 + 0.34 * h * smoothstep(0.3, 1.1, fr));
        vec3 two = mix(vec3(0.0061, 0.004, 0.0091), vec3(0.93, 0.84, 0.66), step(0.115, lum));
        two = mix(two, vec3(0.87, 0.040, 0.012), step(0.66, col.r) * step(0.30, sat) * step(col.b * 2.2, col.r) * step(col.g * 1.25, col.r));   // only fire keeps its colour, not the maples
        col = mix(two, vec3(0.0061, 0.004, 0.0091), ray);
      }
      gl_FragColor = vec4(col, 1.0);`);
  swap('void main()', 'uniform float uInkFreeze; uniform vec2 uInkAt;\n    void main()');
  Object.assign(g.uniforms, inkFreeze);
  g.needsUpdate = true;
}
