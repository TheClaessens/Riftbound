import * as THREE from 'three';

// =====================================================================================
//  The three art directions: how each hero is lit, shaded and set on stage.
// =====================================================================================
const hex = (h) => new THREE.Color(h);

// Small procedural light studio → PMREM environment. cards: [color, intensity, dir, size]
export function studio(renderer, { top, mid, bottom, cards = [] }) {
  const s = new THREE.Scene(), g = new THREE.SphereGeometry(10, 32, 16), c = new Float32Array(g.attributes.position.count * 3);
  const T = hex(top), M = hex(mid), B = hex(bottom), q = new THREE.Color();
  for (let i = 0; i < g.attributes.position.count; i++) { const y = g.attributes.position.getY(i) / 10; q.copy(M).lerp(y > 0 ? T : B, Math.min(1, Math.abs(y) * 1.4)).toArray(c, i * 3); }
  g.setAttribute('color', new THREE.BufferAttribute(c, 3));
  s.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
  for (const [col, k, d, w, h] of cards) { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: hex(col).multiplyScalar(k), side: THREE.DoubleSide })); m.position.set(...d).normalize().multiplyScalar(6); m.lookAt(0, 0, 0); s.add(m); }
  const p = new THREE.PMREMGenerator(renderer), rt = p.fromScene(s, 0.03); p.dispose();
  return rt.texture;
}

// Painted backdrops: one full-screen card per world, panned by the orbit.
const SKY_HEAD = /* glsl */`
uniform float uT, uYaw, uPitch, uAsp, uPx; varying vec2 vP;
vec3 L(float r, float g, float b){ return pow(vec3(r, g, b), vec3(2.2)); }
float h21(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h21(i), h21(i+vec2(1,0)), f.x), mix(h21(i+vec2(0,1)), h21(i+vec2(1,1)), f.x), f.y); }
float fb(vec2 p){ float s = 0., a = .5; for (int i=0;i<5;i++){ s += a*vn(p); p = p*2.03 + 17.; a *= .5; } return s; }
`;
export function backdrop(body) {
  const u = { uT: { value: 0 }, uYaw: { value: 0 }, uPitch: { value: 0 }, uAsp: { value: 1 }, uPx: { value: 0.002 } };
  const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: u, depthTest: false, depthWrite: false, vertexShader: 'varying vec2 vP; void main(){ vP = position.xy; gl_Position = vec4(position.xy, 1., 1.); }',
    fragmentShader: `${SKY_HEAD} void main(){ vec2 s = vec2(vP.x*uAsp, vP.y), p = vec2(s.x + uYaw*2.4, s.y + uPitch*1.6); vec3 c; ${body} gl_FragColor = vec4(c, 1.); #include <tonemapping_fragment>\n#include <colorspace_fragment>\n}`.replace('#include <tonemapping_fragment>', '\n#include <tonemapping_fragment>') }));
  m.frustumCulled = false; m.renderOrder = -100; m.userData.u = u;
  return m;
}
const HEARTH_SKY = /* glsl */`
  float y = p.y + (fb(p*vec2(3.,9.))-.5)*.10; y = mix(y, floor(y*9.)/9., .35);
  c = mix(L(.98,.80,.55), L(.52,.70,.78), smoothstep(-.35,.45,y)); c = mix(c, L(.20,.38,.60), smoothstep(.25,1.15,y));
  float cl = fb(vec2(p.x*1.1 + uT*.006, p.y*2.6 + 3.)), e = cl + .10*(fb(p*9.)-.5); c = mix(c, L(1.,.90,.74), smoothstep(.52,.60,e)*smoothstep(-.4,.2,p.y)*.85); c = mix(c, L(.80,.66,.66), smoothstep(.60,.70,e - .10*smoothstep(.3,-.3,p.y))*.45);
  float sun = length((s - vec2(-.55*uAsp,.30))*vec2(1.,1.)); c += L(1.,.74,.42)*.55*exp(-sun*2.2);
  for (int i=0;i<4;i++){ float k = float(i), hx_ = p.x*(1.+.22*k) + k*5.1, r = .06 - .15*k + (.34-.05*k)*(fb(vec2(hx_*.75, k*3.))-.5) + .035*vn(vec2(hx_*13., k));
    if (i==1){ float cx = mod(hx_, 3.4)-1.7; float t = max(max(.30 - abs(cx)*9., .20 - abs(cx-.10)*8.), .22 - abs(cx+.09)*10.); float wall = step(abs(cx),.15)*.10; r = max(r, -.02 + max(t, wall)*.9); }
    float br = (fb(p*vec2(16.,30.)+k*7.)-.5)*.35; vec3 hc = mix(L(.50,.62,.68), L(.20,.33,.28), k/3.); hc = mix(hc, L(.86,.72,.48), .30*smoothstep(-.10,.0,p.y-r)*(1.-k*.2)); c = mix(c, hc*(1.+br), smoothstep(.004,-.004,p.y-r)); }
  c = mix(c, L(.60,.70,.62), .30*smoothstep(-.1,-1.,p.y)); c *= 1. - .30*dot(vP*.7,vP*.7);`;
const GLASS_NAVE = /* glsl */`
  c = mix(L(.075,.05,.13), L(.11,.08,.22), smoothstep(-1.,.8,p.y)); float glow = 0.;
  for (int i=0;i<2;i++){ float k = float(i), sc = 1.25 + k*.9, x = p.x*sc*(1.-.45*k) + k*.37, cell = floor(x/.62), fx = (fract(x/.62)-.5)*.62, wy = p.y*sc*.9 - .16;
    float hw = .155, arch = wy < .52 ? abs(fx) - hw : length(vec2(abs(fx)+.17, wy-.52)) - (hw+.17), d = max(arch, -.62 - wy); float in_ = smoothstep(.014,-.014,d);
    vec2 g = vec2(fx*17. + step(.5, fract(wy*4.5))*.5, wy*9.); vec2 id = floor(g); vec2 q = abs(fract(g)-.5); float ld = smoothstep(.34,.50,max(q.x,q.y)); float r = h21(id + cell*7.3 + k*31.);
    vec3 pc = r < .30 ? L(.16,.28,.86) : r < .52 ? L(.45,.14,.70) : r < .70 ? L(.80,.10,.18) : r < .86 ? L(.10,.55,.72) : L(1.,.68,.18);
    float ros = length(vec2(fx, wy-.30)); pc = mix(pc, L(1.,.62,.16), smoothstep(.10,.08,ros)); float lit = (.55 + .45*r) * (.55 + .45*smoothstep(-.6,.5,wy)) * mix(.75,.30,1.-k);
    vec3 w = mix(pc, pc*.10, ld*.8)*lit*.42; c = mix(c, w, in_*mix(.85,.6,k)); c += vec3(.25,.20,.55)*.10*exp(-max(d,0.)*9.)*(1.-in_); }
  float sh = s.x*.80 + s.y*.55; float beam = pow(vn(vec2(sh*3.2 + uYaw*1.2, 2.)), 2.5)*smoothstep(-1.1,.9,p.y); c += mix(L(.95,.55,.30), L(.40,.45,.95), vn(vec2(sh*2.,9.)))*beam*.16;
  c *= mix(.35,1.,smoothstep(-.95,-.15,p.y)); c *= 1. - .42*dot(vP*.75,vP*.75);`;
const INK_PAGE = /* glsl */`
  float grain = (fb(p*vec2(46.,52.))-.5); c = L(.925,.868,.745)*(1. + grain*.05); c = mix(c, L(.86,.77,.62), smoothstep(.58,.72,fb(p*1.6+4.))*.35);
  vec2 q = s - vec2(.02, .20 + uPitch*.8); float r = length(q), a = atan(q.y,q.x), ed = .74 + .030*fb(vec2(a*3.,2.))+ .012*vn(vec2(a*30.,r*5.)); float dry = fb(vec2(a*3.2 + r*2., r*42.)); float sun = smoothstep(.006,-.006, r-ed) * step(dry, .80 - .25*smoothstep(.45,.74,r)*smoothstep(-.4,1.,sin(a+.6)));
  c = mix(c, L(.90,.20,.11)*(1.+grain*.10), sun);
  vec2 dg = mat2(.707,-.707,.707,.707)*s*52.; float dt = length(fract(dg)-.5), tone = .46*smoothstep(.30,-.85,s.y)*step(r,ed); c = mix(c, L(.55,.07,.10), smoothstep(tone+.05,tone-.05,dt)*sun);
  for (int i=0;i<2;i++){ float k = float(i), mx = p.x*(.8+.5*k) + k*4.3, m = 1.-abs(2.*fract(mx*.55 + .2*vn(vec2(mx*2.,k)))-1.); float top = -.62 - .10*k + .55*pow(m,1.7)*(.45+.75*h21(vec2(floor(mx*.55),k))) + .03*vn(vec2(mx*30.,1.)); float d = p.y - top;
    float br = fb(vec2(p.x*5. - p.y*9., p.y*3. + p.x*16.)); float inkd = smoothstep(.006,-.006,d) * step(br + .55*smoothstep(-.02,-.42 - .2*k,d), .74 + .0*k); vec3 ic = mix(L(.42,.34,.44), L(.085,.065,.10), k); c = mix(c, mix(L(.90,.835,.70), ic, inkd), smoothstep(.006,-.006,d)); }
  c = mix(c, L(.925,.868,.745), smoothstep(-.70,-1.02,p.y)*.85);
  float sp = 0.; for (int i=0;i<14;i++){ float k = float(i); vec2 o = vec2((h21(vec2(k,1.))-.5)*2.6*uAsp, h21(vec2(k,2.))*1.7-.6); sp = max(sp, smoothstep(.004,-.002, length((s-o)*vec2(1.,1.+.5*h21(vec2(k,4.)))) - .003 - .016*pow(h21(vec2(k,3.)),3.))); } c = mix(c, L(.085,.065,.10), sp);`;

// Emitters are given in the sculpt's own (pre-proportion) space of each concept script.
const xf = ([c, s, o], p) => p.map((v, i) => (v - c[i]) * s + c[i] + o[i]);

// ---------------------------------------------------------------- A · HEARTHFORGED
const A_G = [[-0.388, 1.115, 0.018], 1.24, [-0.085, 0.012, 0.012]], A_H = [[0.33, 1.36, 0], 1.06, [0.045, 0.01, 0]];
const A = {
  id: 'a', outline: 0x1c0f10, name: 'Hearthforged', model: 'models/a-hearthforged.glb', ground: 'models/a-ground.glb', sky: HEARTH_SKY, bg: 0x55748f, exposure: 1.0, toneMapping: THREE.NeutralToneMapping, bloom: [0.30, 0.45, 1.0], flame: 0,
  emitters: {
    chimney: { bone: 'chimney', at: [0.212, 2.0, -0.402] }, palm: { bone: 'focus', at: xf(A_G, [-0.418, 0.54, -0.012]) }, hand: { bone: 'handL', at: xf(A_H, [0.38, 0.70, 0.10]) },
    knuckles: { bone: 'flames', at: xf(A_G, [-0.418, 0.735, 0.165]) }, coal: { bone: 'foreR', at: xf(A_G, [-0.40, 0.94, 0.03]) }, door: { bone: 'pack', at: [0, 1.185, -0.62] }, footL: { bone: 'footL', at: [0.17, 0.02, 0.06] }, footR: { bone: 'footR', at: [-0.17, 0.02, 0.06] },
  },
  flames: [['knuckles', [0.62, 0.80]], ['chimney', [0.40, 0.62]]],
  env: { top: 0x7fa6cc, mid: 0xb09a80, bottom: 0x3a2e28, cards: [[0xfff0d0, 7, [-1, 1.4, 1.2], 5, 5], [0x9ac0ff, 3, [1.4, 0.6, -1], 4, 6], [0xffa860, 2, [0, -0.4, 1.4], 6, 2]] },
  key: [0xffe2b8, 2.5, [-2.4, 4.2, 3.2]], rim: [0x9cc8ff, 2.2, [2.6, 2.6, -3.0]], fill: [0x9cb8e8, 0x5a4034, 0.25],
  material(asset) {
    const m = asset.material.clone(); m.envMapIntensity = 0.62; m.aoMapIntensity = 1.0; m.emissiveIntensity = 1.15;
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uPulse = m.userData.pulse = { value: 0 };
      // painterly: warm wrap in the half-tones, cool fresnel rim on up-facing forms, breathing coals
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uPulse;').replace('#include <opaque_fragment>', /* glsl */`
        { float f = pow(1.0 - saturate(dot(normal, normalize(vViewPosition))), 3.2); outgoingLight += diffuseColor.rgb * vec3(0.55, 0.72, 1.0) * f * smoothstep(-0.2, 0.7, normal.y) * 0.9;
          outgoingLight += totalEmissiveRadiance * uPulse; if (!(dot(outgoingLight, vec3(1.0)) < 1e4)) outgoingLight = diffuseColor.rgb * 0.3; }
        #include <opaque_fragment>`);
    };
    return m;
  },
};

// ---------------------------------------------------------------- B · PRISMGLASS
const NOISE = /* glsl */`
  float gh(vec3 p){ return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
  float gn(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(mix(gh(i), gh(i+vec3(1,0,0)), f.x), mix(gh(i+vec3(0,1,0)), gh(i+vec3(1,1,0)), f.x), f.y), mix(mix(gh(i+vec3(0,0,1)), gh(i+vec3(1,0,1)), f.x), mix(gh(i+vec3(0,1,1)), gh(i+vec3(1,1,1)), f.x), f.y), f.z); }`;
export function glassMaterial({ glow = 1, reflect = 1 } = {}) {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, metalness: 1, envMapIntensity: reflect });
  const u = m.userData.u = { uTime: { value: 0 }, uPulse: { value: 0 }, uGlow: { value: glow } }; m.userData.pulse = u.uPulse;
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>
      attribute vec4 _glass; attribute float _ao; varying vec4 vG; varying float vAO; varying vec3 vRest, vEyeW;`).replace('#include <project_vertex>', `#include <project_vertex>
      vG = _glass; vAO = _ao; vRest = position; vEyeW = transpose(mat3(modelViewMatrix)) * (isOrthographic ? vec3(0., 0., 1.) : normalize(-mvPosition.xyz));`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
      uniform float uTime, uPulse, uGlow; varying vec4 vG; varying float vAO; varying vec3 vRest, vEyeW; ${NOISE}`)
      .replace('#include <color_fragment>', /* glsl */`#include <color_fragment>
        vec3 pane = diffuseColor.rgb; float isG = step(.5, vG.w), lum = dot(pane, vec3(.3, .59, .11));
        diffuseColor.rgb = mix(pane * mix(.55, 1., vAO), pane * .22, isG);`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = mix(mix(.62, .30, smoothstep(.05, .35, lum)), .10 + .10 * gn(vRest * 40.), isG);')
      .replace('#include <metalnessmap_fragment>', 'float metalnessFactor = mix(.92, .0, isG);')
      .replace('#include <emissivemap_fragment>', /* glsl */`
        if (isG > .5) {
          vec3 e = normalize(vEyeW);                                       // look through the pane at the fire behind it
          float t = uTime, f1 = gn((vRest - e * .07) * vec3(15., 7., 15.) - vec3(0., t * 2.6, 0.)), f2 = gn((vRest - e * .16) * vec3(9., 4.2, 9.) - vec3(3.1, t * 1.7, 0.));
          float fireL = smoothstep(.30, .80, f1 * .55 + f2 * .55), heat = vG.x, breathe = 1. + .08 * sin(t * 2.3 + vG.z * 6.) + uPulse * (.5 + heat);
          float streak = .84 + .32 * gn(vRest * vec3(34., 6., 34.) + vG.z * 20.), rim = mix(.30, 1., smoothstep(.0, .42, vG.y)), k = mix(.62, 1.45, fireL * smoothstep(.15, .75, heat));
          vec3 c = mix(pane, pane * pane * 1.25, .35 * (1. - heat));
          totalEmissiveRadiance += c * (.10 + .42 * heat + .62 * heat * heat) * k * streak * rim * breathe * uGlow;
          totalEmissiveRadiance += vec3(1., .66, .22) * pow(heat, 7.) * fireL * .5 * rim * breathe * uGlow;
        }`)
      .replace('#include <opaque_fragment>', /* glsl */`
        { float f = pow(1. - saturate(dot(normal, normalize(vViewPosition))), 4.); outgoingLight += (isG > .5 ? vec3(.55, .62, 1.) * .35 : vec3(.8, .85, 1.) * .15) * f * vAO; }
        #include <opaque_fragment>`);
  };
  return m;
}
const B_L = [[0.27, 1.51, 0], 1.10, [0.045, 0.004, 0]], B_R = [[-0.27, 1.51, 0], 1.20, [-0.06, 0.01, 0.004]];
const B = {
  id: 'b', outline: 0x0c0818, name: 'Prismglass', model: 'models/b-prismglass.glb', ground: 'models/b-ground.glb', sky: GLASS_NAVE, bg: 0x171226, exposure: 1.0, toneMapping: THREE.NeutralToneMapping, bloom: [0.42, 0.6, 0.95], flame: 1, glow: 0xff6a28,
  emitters: {
    chimney: { bone: 'chimney', at: [0.205, 2.36, -0.30] }, palm: { bone: 'focus', at: xf(B_R, [-0.43, 0.54, 0.02]) }, hand: { bone: 'handL', at: xf(B_L, [0.34, 0.80, 0.10]) }, knuckles: { bone: 'flames', at: xf(B_R, [-0.43, 0.79, 0.16]) },
    coal: { bone: 'foreR', at: xf(B_R, [-0.39, 1.0, 0.03]) }, door: { bone: 'pack', at: [0, 1.30, -0.44] }, footL: { bone: 'footL', at: [0.125, 0.02, 0.06] }, footR: { bone: 'footR', at: [-0.125, 0.02, 0.06] },
  },
  flames: [['knuckles', [0.62, 0.85]], ['chimney', [0.26, 0.42]]],
  env: { top: 0x2c3a78, mid: 0x4a3460, bottom: 0x140d1c, cards: [[0xffe8c8, 10, [-1.2, 1.2, 1.0], 2.2, 6], [0x86a8ff, 7, [1.5, 0.5, -0.6], 2, 7], [0xffffff, 6, [0.5, 1.6, 1.3], 1.2, 5], [0xff8a50, 2.5, [0, -0.5, 1.4], 6, 1.5]] },
  key: [0xffe4c4, 1.5, [-2.4, 4.2, 3.2]], rim: [0x7f9cff, 2.4, [2.6, 2.6, -3.0]], fill: [0x5a68b8, 0x2a1428, 0.35],
  material: () => glassMaterial(),
  tick(ex) { ex.mat.userData.u.uTime.value = ex.t; const g = ex.ground?.material.userData.u; if (g) g.uTime.value = ex.t; },
};


// ---------------------------------------------------------------- C · INKFIRE
// Flat inks, one hard terminator with a brushed hatch in it, violet shadows, a cut-paper rim.
export function inkMaterial(map, emissiveMap) {
  const m = new THREE.MeshLambertMaterial({ map, emissiveMap, emissive: 0xffffff }), u = m.userData.u = { uTime: { value: 0 }, uPulse: { value: 0 }, uHatch: { value: 1 }, uGain: { value: 1 }, uFar: { value: 0 } };
  m.userData.pulse = u.uPulse;
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vRest;').replace('#include <project_vertex>', '#include <project_vertex>\nvRest = position;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>\nuniform float uTime, uPulse, uHatch, uGain, uFar; varying vec3 vRest; ${NOISE}`)
      .replace('#include <opaque_fragment>', /* glsl */`
        { vec3 L = directionalLights[0].direction, V = normalize(vViewPosition); float shd = 1.;
          #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
            shd = getShadow(directionalShadowMap[0], directionalLightShadows[0].shadowMapSize, directionalLightShadows[0].shadowIntensity, directionalLightShadows[0].shadowBias, directionalLightShadows[0].shadowRadius, vDirectionalShadowCoord[0]);
          #endif
          vec3 pig = diffuseColor.rgb; float lum = dot(pig, vec3(.3, .59, .11)), nl = dot(normal, L), px = length(fwidth(vRest));
          float brush = (gn(vRest * vec3(46., 14., 46.)) - .5) * .20 * (1. - uFar), lit = min(nl + brush, shd * 1.6 - .8 + brush);
          float w = .02, hs = vRest.y * 1. + vRest.x * .62 - vRest.z * .62, hz = 34.;      // hatch strokes ride on the body, not the screen
          float hat = abs(fract(hs * hz + gn(vRest * 9.) * .7) - .5) * 2., on = uHatch * smoothstep(.018, .006, px);
          float t1 = smoothstep(.02 - w, .02 + w, lit), t2 = smoothstep(-.30 - w, -.30 + w, lit), band = smoothstep(-.30, .02, lit) * (1. - t1);
          float stroke = smoothstep(band - .12, band + .02, hat);
          vec3 shade = pig * vec3(.50, .30, .56) + vec3(.030, .012, .055) * smoothstep(.0, .2, lum), deep = pig * vec3(.24, .12, .34) + vec3(.012, .004, .026);
          vec3 c = mix(mix(deep, shade, t2), pig, t1); c = mix(c, mix(pig, shade, stroke), band * on * step(.08, lum));
          float top = smoothstep(.80 - w, .80 + w, nl + brush * .6) * t1; c = mix(c, min(pig * 1.22 + .03, vec3(1.)), top * step(.10, lum));
          float fr = 1. - saturate(dot(normal, V)), rimd = dot(normal, normalize(vec3(.75, .45, -.2)));
          float rim = smoothstep(.50, .54, fr + brush * .5) * smoothstep(.45, .50, rimd + brush * .4); c = mix(c, mix(vec3(1., .13, .03), vec3(1., .47, .07), step(.05, lum)), rim * .92 * (1. - uFar));
          c = mix(c, c * 1.25 + vec3(.018, .008, .03), uFar); float em = max(totalEmissiveRadiance.r, totalEmissiveRadiance.g); outgoingLight = mix(c, pig, saturate(em * 1.6)) * (1. + uPulse * .25 * em) * uGain; }
        #include <opaque_fragment>`);
  };
  return m;
}
// Inverted hull with a pressure-sensitive line: thick on the shadow side, thin in the light.
export function lineMaterial({ width = 0.0125, color = 0x0d0812 } = {}) {
  const m = new THREE.MeshBasicMaterial({ color, side: THREE.BackSide }), u = m.userData.u = { uW: { value: width }, uBoil: { value: 0 } };
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, u);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>\nuniform float uW, uBoil; ${NOISE}`)
      .replace('#include <project_vertex>', 'vec3 nO = normalize(normal);\n#ifdef USE_SKINNING\n nO = normalize(objectNormal);\n#endif\n transformed += nO * uW * (.55 + .95 * gn(position * 11. + uBoil)) * (1. + .55 * clamp(dot(nO, normalize(vec3(.5, -.7, -.3))), -.6, 1.));\n#include <project_vertex>');
  };
  return m;
}
const C = {
  id: 'c', outline: 0x0d0812, name: 'Inkfire', model: 'models/c-inkfire.glb', ground: 'models/c-ground.glb', sky: INK_PAGE, bg: 0xe9dcc0, exposure: 1.0, toneMapping: THREE.NoToneMapping, bloom: [0.10, 0.35, 1.0], flame: 2,
  emitters: {
    chimney: { bone: 'chimney', at: [0.331, 2.35, -0.299] }, palm: { bone: 'focus', at: [-0.45, 0.49, 0.04] }, hand: { bone: 'handL', at: [0.34, 0.80, 0.08] }, knuckles: { bone: 'flames', at: [-0.45, 0.74, 0.18] },
    coal: { bone: 'foreR', at: [-0.39, 1.0, 0.03] }, door: { bone: 'pack', at: [0, 1.30, -0.50] }, footL: { bone: 'footL', at: [0.15, 0.02, 0.06] }, footR: { bone: 'footR', at: [-0.15, 0.02, 0.06] },
  },
  flames: [['knuckles', [0.66, 0.90]], ['chimney', [0.40, 0.64]]],
  key: [0xffffff, 2.0, [-2.6, 4.0, 3.4]],
  material: (asset) => inkMaterial(asset.material.map, asset.material.emissiveMap),
  dress(ex) { ex.line = ex.hero.addShell(lineMaterial()); if (ex.ground) { const m = new THREE.Mesh(ex.ground.geometry, lineMaterial({ width: 0.011 })); ex.scene.add(m); } },
  tick(ex) { const b = Math.floor(ex.t * 8) / 8; ex.line.material.userData.u.uBoil.value = (b * 13.7) % 7; },
};

export const LOOKS = { a: A, b: B, c: C };
