import * as THREE from 'three';

// =====================================================================================
//  Fire in three dialects. One camera-facing card per emitter; the shader decides the look.
//    paint : soft posterised tongues, painted colour bands
//    glass : hard faceted shards of light that rise and wink out
//    ink   : cut-paper brush flames, three flat tones, black contour, animated on twos
// =====================================================================================
const FRAG = /* glsl */`
uniform float uT, uSeed, uPow; uniform int uStyle; varying vec2 vUv;
float h21(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f);
  return mix(mix(h21(i), h21(i+vec2(1,0)), f.x), mix(h21(i+vec2(0,1)), h21(i+vec2(1,1)), f.x), f.y); }
float fb(vec2 p){ return vn(p)*.55 + vn(p*2.1+7.)*.3 + vn(p*4.3+3.)*.15; }
// 0 outside, rises to 1 in the heart of the flame
float body(vec2 u, float t, float wob){
  float y = u.y, x = (u.x-.5)*2.;
  x += (fb(vec2(y*2.2+uSeed, t*1.1))-.5)*1.1*y*wob;
  float w = mix(.85,.0,pow(y,.85)) * smoothstep(-.02,.16,y);
  float n = fb(vec2(x*2.6+uSeed*3., y*2.4 - t*2.6));
  return (w - abs(x)) * 2.1 + (n-.5)*1.25*smoothstep(.0,.55,y) - y*.10;
}
void main(){
  vec2 u = vUv; vec3 c; float a;
  if (uStyle == 0) {
    float f = body(u, uT, 1.) + uPow*.12;
    float q = floor(f*5.5 + fb(u*14.+uT)*.8)/5.5; f = mix(f, q, .6);
    c = mix(vec3(.55,.03,.01), vec3(1.,.20,.02), smoothstep(.0,.28,f));
    c = mix(c, vec3(1.,.55,.08), smoothstep(.25,.55,f)); c = mix(c, vec3(1.,.93,.55), smoothstep(.62,1.,f));
    a = smoothstep(.02,.16,f); c *= 1.5 + 1.4*smoothstep(.4,1.,f);
  } else if (uStyle == 1) {
    c = vec3(0.); a = 0.;
    for (int k=0;k<3;k++){ float fk=float(k); vec2 g = vec2(u.x*(5.+fk*2.), u.y*(3.+fk) - uT*(.8+.35*fk)) + fk*3.7; vec2 i = floor(g), p = fract(g)-.5;
      float r = h21(i+uSeed); p.x += (r-.5)*.5; float y = (i.y+.5 + uT*(.8+.35*fk) - fk*3.7)/(3.+fk);
      float env = smoothstep(1.,.35,y)*smoothstep(-.1,.15,y) * smoothstep(.55*(1.1-y),.0,abs((i.x+.5-fk*3.7)/(5.+fk*2.)-.5));
      float d = abs(p.x)*2.6 + abs(p.y)*1.05 - .48*r*env*1.6; float s = smoothstep(.02,-.02,d)*step(.35,r)*env;
      vec3 k1 = mix(vec3(1.,.12,.03), vec3(1.,.72,.2), h21(i+9.)); k1 = mix(k1, vec3(1.,.95,.8), step(p.x,0.)*.35); c = mix(c, k1*2.4, s); a = max(a, s*.92); }
    float f = body(u, uT*.7, .6); float g2 = smoothstep(.1,.9,f); c += vec3(1.,.42,.08)*g2*1.6; a = max(a, g2*.8);
  } else {
    float t = floor(uT*12.)/12.; float f = body(u, t, 1.35) + uPow*.15 + (fb(u*vec2(26.,5.)+t*3.)-.5)*.14;
    float w = min(fwidth(f), .10); a = smoothstep(-.17-w,-.17+w,f);
    c = vec3(.045,.02,.05); c = mix(c, vec3(.87,.04,.012), smoothstep(-w,w,f)); c = mix(c, vec3(.92,.38,.02), smoothstep(.26-w,.26+w,f)); c = mix(c, vec3(1.,.86,.34), smoothstep(.62-w,.62+w,f)); c = mix(c, vec3(1.,.97,.84), smoothstep(1.-w,1.+w,f));
    
  }
  if (a < .01) discard;
  gl_FragColor = vec4(c*mix(1.,1.0,a), a);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

export class Flame {
  // size [w, h] in metres; lean = drag against the hero's motion
  constructor({ style = 0, size = [0.3, 0.55], seed = 1, order = 5 } = {}) {
    this.u = { uT: { value: 0 }, uSeed: { value: seed * 7.13 }, uPow: { value: 0 }, uStyle: { value: style } };
    const mat = new THREE.ShaderMaterial({ uniforms: this.u, transparent: true, depthWrite: false, side: THREE.DoubleSide, fragmentShader: FRAG, vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }' });
    const g = new THREE.PlaneGeometry(1, 1); g.translate(0, 0.5, 0);
    this.mesh = new THREE.Mesh(g, mat); this.mesh.renderOrder = order; this.size = size; this.pull = 0.1; this._p = new THREE.Vector3(); this.pow = 0; this.vel = new THREE.Vector3(); this.prev = null;
    this._x = new THREE.Vector3(); this._y = new THREE.Vector3(); this._z = new THREE.Vector3();
  }
  update(dt, t, at, camera, wind = null, k = 1) {
    if (this.prev && dt > 0) this.vel.lerp(this._x.copy(at).sub(this.prev).divideScalar(dt), Math.min(1, dt * 8)); (this.prev ??= new THREE.Vector3()).copy(at);
    this.pow *= Math.exp(-dt * 6);
    const y = this._y.set(0, 1, 0).addScaledVector(this.vel, -0.09); if (wind) y.addScaledVector(wind, 0.09); const len = Math.min(1.7, y.length()); y.normalize();
    camera.getWorldDirection(this._z).negate(); const x = this._x.crossVectors(y, this._z).normalize(); this._z.crossVectors(x, y);
    const s = 1 + 0.55 * this.pow, m = this.mesh; m.matrixAutoUpdate = false;
    m.matrix.makeBasis(x.multiplyScalar(this.size[0] * s * k), y.multiplyScalar(this.size[1] * s * len * k), this._z).setPosition(this._p.copy(at).addScaledVector(this._z, this.pull)); m.matrixWorldNeedsUpdate = true;
    this.u.uT.value = t; this.u.uPow.value = this.pow;
  }
}

// Embers / glass motes / ink flecks: a small CPU pool, one draw call.
export class Motes {
  constructor({ style = 0, count = 70 } = {}) {
    this.n = count; this.i = 0; this.p = Array.from({ length: count }, () => ({ l: 0 })); this.style = style;
    const geo = [new THREE.IcosahedronGeometry(0.012, 0), new THREE.OctahedronGeometry(0.022, 0).scale(0.55, 1.35, 0.3), new THREE.TetrahedronGeometry(0.022, 0).scale(1, 1.6, 0.3)][style];
    this.mesh = new THREE.InstancedMesh(geo, new THREE.MeshBasicMaterial({ toneMapped: true }), count); this.mesh.frustumCulled = false; this.mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(count * 3), 3);
    this.o = new THREE.Object3D(); this.c = new THREE.Color();
    this.ramp = [[0xfff0b0, 0xff8a20, 0xb01a08], [0xffe9b0, 0xff5a20, 0xb0102a], [0xfff4c8, 0xff3a14, 0x140a14]][style].map((h) => new THREE.Color(h));
  }
  emit(at, n = 1, spread = 0.05, up = 0.9, out = null) {
    for (; n > 0; n--) { const q = this.p[this.i++ % this.n], r = () => (Math.random() - 0.5) * 2; Object.assign(q, { x: at.x + r() * spread, y: at.y + r() * spread, z: at.z + r() * spread, vx: r() * 0.35, vy: up * (0.6 + Math.random() * 0.7), vz: r() * 0.35, l: 1, d: 0.8 + Math.random() * 0.9, s: 0.6 + Math.random() * 0.9, a: Math.random() * 6 });
      if (out) { q.vx += out.x * (1 + Math.random()); q.vy += out.y; q.vz += out.z * (1 + Math.random()); } }
  }
  update(dt, t, wind = null) {
    const tt = this.style === 2 ? Math.floor(t * 12) / 12 : t; let i = 0;
    for (const q of this.p) {
      if (q.l > 0) { q.l -= dt / q.d; q.vx += Math.sin(t * 3 + q.a) * dt * 0.8; q.x += (q.vx + (wind?.x ?? 0)) * dt; q.y += q.vy * dt; q.z += (q.vz + (wind?.z ?? 0)) * dt; q.vy *= 1 - dt * 0.4; }
      const s = q.l > 0 ? q.s * Math.min(1, q.l * 2.2) : 0; this.o.position.set(q.x ?? 0, q.y ?? 0, q.z ?? 0); this.o.rotation.set(q.a + tt * 2, q.a * 2 + tt * 3, q.a); this.o.scale.setScalar(s); this.o.updateMatrix(); this.mesh.setMatrixAt(i, this.o.matrix);
      const k = 1 - Math.max(0, q.l), R = this.ramp; this.c.copy(R[0]).lerp(R[1], Math.min(1, k * 2.2)).lerp(R[2], Math.max(0, k * 2 - 1)); this.c.multiplyScalar(this.style === 2 ? 1 : 2.2); this.mesh.setColorAt(i++, this.c);
    }
    this.mesh.instanceMatrix.needsUpdate = true; this.mesh.instanceColor.needsUpdate = true;
  }
}
