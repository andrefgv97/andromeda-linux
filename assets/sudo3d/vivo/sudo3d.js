/* Sudo vivo: el pingüino de Andromeda en tiempo real, con plumas, ojos que siguen lo que pasa y trajes.
   Aquí está el muñeco (malla, luz, plumas y física) y los movimientos están en poses.js.
   index.html es un ejemplo de cómo ponerlo en una página.

   Sudo Space Penguin © Andromeda Phantom / Andromeda Linux, CC BY-NC 4.0. */
import * as T from 'https://cdn.jsdelivr.net/npm/three@0.187.0/build/three.module.min.js';
import { HUESOS, MOV, Pose, mezcla } from './poses.js';

/* El mismo revelado de los retratos: AgX con más contraste y color. */
const REV = 'vec3 CustomToneMapping( vec3 color ) { return color; }';
if (T.ShaderChunk.tonemapping_pars_fragment.includes(REV)) T.ShaderChunk.tonemapping_pars_fragment = T.ShaderChunk.tonemapping_pars_fragment.replace(REV, `vec3 CustomToneMapping( vec3 color ) {
  color = AgXToneMapping( color ); color = .20 * pow( max( vec3( 0. ), color ) / .20, vec3( 1.20 ) );
  float l = dot( color, vec3( .2126, .7152, .0722 ) ); return clamp( mix( vec3( l ), color, 1.06 ), 0., 1. ); }`);

const G = Math.PI / 180, lim = (v, a, b) => Math.max(a, Math.min(b, v)), mix = (a, b, k) => a + (b - a) * k;
const suave = t => { t = lim(t, 0, 1); return t * t * (3 - 2 * t); };
const color = h => new T.Color(h);

/* ---------- De archivo a malla ---------- */
const bytes = s => { const t = atob(s), n = t.length, a = new Uint8Array(n); for (let i = 0; i < n; i++) a[i] = t.charCodeAt(i); return a; };
function malla(m) {
  const g = new T.BufferGeometry(), q = new Uint16Array(bytes(m.p).buffer), p = new Float32Array(q.length);
  for (let i = 0; i < q.length; i++) p[i] = m.min[i % 3] + q[i] / 65535 * m.esc[i % 3];
  g.setAttribute('position', new T.BufferAttribute(p, 3));
  const tres = (s, n, k) => { const o = new Int8Array(bytes(s).buffer), a = new Float32Array(o.length); for (let i = 0; i < o.length; i++) a[i] = o[i] / 127; g.setAttribute(n, new T.BufferAttribute(a, k)); };
  tres(m.nor, 'normal', 3); if (m.flujo) tres(m.flujo, 'flujo', 3);
  if (m.uv) g.setAttribute('uv', new T.BufferAttribute(new Uint16Array(bytes(m.uv).buffer), 2, true));
  if (m.c) { // de sRGB a luz lineal
    const o = bytes(m.c), a = new Uint16Array(o.length); for (let i = 0; i < o.length; i++) { const c = o[i] / 255; a[i] = 65535 * (c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4); }
    g.setAttribute('color', new T.BufferAttribute(a, 3, true));
  }
  if (m.m) g.setAttribute('mat', new T.BufferAttribute(bytes(m.m), 4, true));
  if (m.h) { g.setAttribute('skinIndex', new T.BufferAttribute(bytes(m.h), 4)); g.setAttribute('skinWeight', new T.BufferAttribute(bytes(m.w), 4, true)); }
  if (m.largo) g.setAttribute('largo', new T.BufferAttribute(bytes(m.largo), 1, true));
  if (m.ao) g.setAttribute('ao', new T.BufferAttribute(bytes(m.ao), 1, true));
  if (m.alfa) g.setAttribute('alfa', new T.BufferAttribute(bytes(m.alfa), 1, true));
  g.setIndex(new T.BufferAttribute(new Uint16Array(bytes(m.t).buffer), 1));
  return g;
}

/* ---------- Luces ----------
   Las mismas de sus retratos: una cálida al frente, relleno azul y dos de contorno, cian y violeta. */
const LUZ = {
  llave: { de: new T.Vector3(-1.25, 1.95, 2.1).normalize(), c: color('#fff0e0') },
  relleno: { de: new T.Vector3(1.6, .7, 1.9).normalize(), c: color('#bccaff') },
  cian: { de: new T.Vector3(1.55, .85, -1.05).normalize(), c: color('#36d6ff') },
  violeta: { de: new T.Vector3(-1.65, .65, -1.05).normalize(), c: color('#a95cff') },
};
function entorno(R) { // el cuarto que se refleja en el metal y el cristal
  const e = new T.Scene(), pon = (x, y, z, w, h, c, f) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: color(c).multiplyScalar(f), side: T.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); e.add(m); };
  e.add(new T.Mesh(new T.SphereGeometry(20, 16, 12), new T.ShaderMaterial({ side: T.BackSide, vertexShader: 'varying float y;void main(){y=normalize(position).y;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying float y;void main(){gl_FragColor=vec4(mix(vec3(.05,.03,.14),mix(vec3(.16,.13,.36),vec3(.38,.40,.72),smoothstep(0.,1.,y)),smoothstep(-.5,.1,y)),1.);}' })));
  pon(-5, 7, 8, 5, 5, '#fff2e4', 9); pon(7, 3, 8, 6, 4, '#c4d0ff', 2.2); pon(8, 4, -5, 3, 7, '#36d6ff', 8); pon(-8, 3, -5, 3, 7, '#a95cff', 8); pon(0, 10, -2, 7, 4, '#e4e0ff', 3.4); pon(0, -7, 4, 9, 5, '#5a3fd0', .8);
  const p = new T.PMREMGenerator(R), t = p.fromScene(e, .035).texture; p.dispose(); e.traverse(o => { o.geometry?.dispose(); o.material?.dispose(); }); return t;
}

/* ---------- Plumas ----------
   La piel se dibuja muchas veces, cada una un poco más afuera, y en cada capa solo quedan los
   puntos donde hay una pluma: así se ve pelo de verdad sin dibujar uno por uno. */
function rizos() { // una nube de raíces en 3D: a qué distancia queda la más cercana y cuál es
  const N = 48, C = 12, d = new Uint8Array(N * N * N * 2), s = N / C, P = []; let z = 7;
  const azar = () => (z = (z * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < C ** 3; i++) P.push([azar() * .8 + .1, azar() * .8 + .1, azar() * .8 + .1, azar()]);
  for (let k = 0, o = 0; k < N; k++) for (let j = 0; j < N; j++) for (let i = 0; i < N; i++, o += 2) {
    const x = (i + .5) / s, y = (j + .5) / s, w = (k + .5) / s, X = x | 0, Y = y | 0, W = w | 0; let m = 9, id = 0;
    for (let c = -1; c < 2; c++) for (let b = -1; b < 2; b++) for (let a = -1; a < 2; a++) {
      const q = P[((W + c + C) % C * C + (Y + b + C) % C) * C + (X + a + C) % C], u = X + a + q[0] - x, v = Y + b + q[1] - y, t = W + c + q[2] - w, r = u * u + v * v + t * t;
      if (r < m) { m = r; id = q[3]; }
    }
    d[o] = Math.min(255, Math.sqrt(m) * 255); d[o + 1] = id * 255;
  }
  const t = new T.Data3DTexture(d, N, N, N); t.format = T.RGFormat; t.type = T.UnsignedByteType; t.wrapS = t.wrapT = t.wrapR = T.RepeatWrapping; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.unpackAlignment = 1; t.needsUpdate = true; return t;
}
const PLUMA_V = `
#include <common>
#include <skinning_pars_vertex>
attribute vec3 flujo; attribute float largo, ao, capa;
uniform vec3 uViento; uniform float uCresta;
varying vec2 vUv; varying vec3 vN, vF, vP, vR, vD; varying float vH, vAo, vL, vCr;
void main(){
  vUv = uv; vR = position; vD = flujo * largo * .0170 * (capa * .28 + capa * capa * .62); vH = capa; vAo = ao; vL = largo; vCr = smoothstep(.885, .905, position.z);
  float l = largo * .0170, h = capa;
  vec3 transformed = position + normal * l * (h * .86 - h * h * .30) + flujo * l * (h * .28 + h * h * .62);
  vec3 objectNormal = normal, objectTangent = flujo;
  #include <skinbase_vertex>
  #ifdef USE_SKINNING
    mat4 sm = mat4(0.); sm += skinWeight.x * boneMatX; sm += skinWeight.y * boneMatY; sm += skinWeight.z * boneMatZ; sm += skinWeight.w * boneMatW; sm = bindMatrixInverse * sm * bindMatrix;
    objectNormal = mat3(sm) * objectNormal; objectTangent = mat3(sm) * objectTangent;
  #endif
  #include <skinning_vertex>
  transformed += uViento * l * h * h * 26.;
  vec4 w = modelMatrix * vec4(transformed, 1.);
  vN = mat3(modelMatrix) * objectNormal; vF = mat3(modelMatrix) * objectTangent; vP = cameraPosition - w.xyz;
  gl_Position = projectionMatrix * viewMatrix * w;
}`;
const PLUMA_F = `
precision highp sampler3D;
uniform sampler2D uPlumas, uEstrellas; uniform sampler3D uRizos; uniform float uDens, uT, uBrillo, uTinte;
uniform vec3 uL0, uC0, uL1, uC1, uL2, uC2, uL3, uC3, uCr0, uCr1;
varying vec2 vUv; varying vec3 vN, vF, vP, vR, vD; varying float vH, vAo, vL, vCr;
/* Dónde cae en la textura la punta de la pluma (y no su raíz): así las estrellas salen nítidas. */
vec2 enPunta(){
  vec3 a = dFdx(vR), b = dFdy(vR); float p = dot(a, a), q = dot(a, b), s = dot(b, b), d = p * s - q * q, u = dot(a, vD), w = dot(b, vD); if (d < 1e-18) return vUv;
  vec2 m = (dFdx(vUv) * (s * u - q * w) + dFdy(vUv) * (p * w - q * u)) / d; return length(m) < .03 ? vUv + m : vUv;
}
void main(){
  vec2 punta = enPunta();
  vec2 r = texture(uRizos, vR * uDens).rg; float mech = texture(uRizos, vR * uDens * .17).r;
  float alto = mix(.66, 1., r.g) * mix(1.08, .78, mech), k = vH / alto;
  if (vH > .001 && (k >= 1. || r.r > .62 * pow(1. - k, .62))) discard;
  if (vH > .001 && vL < .02) discard;
  vec3 c = texture2D(uPlumas, vUv).rgb; float es = texture2D(uEstrellas, punta).r; { vec2 q = fwidth(vUv) * 2048.; es = mix(es, smoothstep(.34, .66, es), clamp(1.6 - 1.5 * max(q.x, q.y), 0., 1.)); }
  c = mix(c, mix(uCr0, uCr1, smoothstep(.885, .955, vR.z)), vCr * uTinte); es *= 1. - vCr * uTinte;
  c *= (.84 + .28 * r.g) * mix(.80, 1., smoothstep(.06, .4, dot(c, vec3(.3, .59, .11))));
  vec3 N = normalize(vN), F = normalize(vF), V = normalize(vP), H;
  vec3 t = normalize(N * (.86 - .60 * vH) + F * (.28 + 1.24 * vH));          // hacia dónde apunta la pluma
  float claro = dot(c, vec3(.3, .59, .11)), raiz = mix(mix(.20, .56, smoothstep(.05, .5, claro)), 1.04, smoothstep(0., 1., k));
  float o = mix(.35, 1., vAo) ; vec3 luz = vec3(0.);
  float nl = dot(N, uL0), a = clamp((nl + .38) / 1.38, 0., 1.), s = sqrt(max(0., 1. - pow(dot(t, uL0), 2.)));
  luz += uC0 * a * a * mix(.72, 1., s) * mix(.55, 1., vAo);
  luz += uC1 * clamp((dot(N, uL1) + .5) / 1.5, 0., 1.) * o;
  luz += mix(vec3(.105, .085, .24), vec3(.36, .37, .66), N.y * .5 + .5) * o * .80;
  float fil = 1. - max(0., dot(N, V)); vec3 bor = uC2 * pow(clamp(dot(N, uL2) * .75 + .25, 0., 1.), 1.7) + uC3 * pow(clamp(dot(N, uL3) * .75 + .25, 0., 1.), 1.7);
  vec3 col = c * luz * raiz + c * bor * raiz * .95 + (c * .55 + .045) * bor * pow(fil, 2.2) * smoothstep(.15, 1., k) * .9;
  H = normalize(uL0 + V); col += uC0 * pow(max(0., 1. - pow(dot(t, H), 2.)), 34.) * a * .050 * smoothstep(.3, 1., k) * vAo;
  float tit = .62 + .38 * sin(uT * (1.3 + 2.2 * fract(r.g * 7.)) + dot(floor(vR * 70.), vec3(1.7, 2.9, 4.1)));
  col = mix(col, vec3(.80, .88, 1.) * (.62 + .62 * tit) , es * smoothstep(.0, .55, k + .3)) * uBrillo;
  gl_FragColor = vec4(col, 1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

/* ---------- Metal, cuero, esmalte y luces: todo en una malla, con el material en cada punto ---------- */
function mixto(uni, extra = {}) {
  const m = new T.MeshStandardMaterial({ vertexColors: true, envMapIntensity: .78, ...extra });
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, uni);
    if (uni.uRim) s.vertexShader = s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed += (position.x > 0. ? uRim.x * vec3(-.27, .96, -.03) : uRim.y * vec3(.27, .96, -.03)) * .040 * mat.a;').replace('#include <common>', '#include <common>\nuniform vec2 uRim;');
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 mat; varying vec4 vMat; uniform vec3 uFlex;').replace('#include <skinning_vertex>', '#include <skinning_vertex>\nvMat = mat; transformed += uFlex * mat.a;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec4 vMat; uniform float uLuz;').replace('#include <roughnessmap_fragment>', 'float roughnessFactor = max(.05, vMat.r);').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = vMat.g;').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += diffuseColor.rgb * vMat.b * uLuz;');
  };
  return m;
}
const CRISTAL_F = `uniform float uFil; varying vec3 vN, vP; void main(){ vec3 N = normalize(vN), V = normalize(vP); float f = pow(1. - abs(dot(N, V)), uFil); vec3 c = mix(vec3(.62, .45, 1.), vec3(.45, .90, 1.), smoothstep(-.8, .8, N.x)); c = mix(c, vec3(1.), .35); gl_FragColor = vec4(c, f * .72 + .035);
  #include <colorspace_fragment>
}`;
const LISO_V = `
#include <common>
#include <skinning_pars_vertex>
attribute float alfa; varying float vA; varying vec3 vN, vP; varying vec2 vUv;
void main(){ vec3 transformed = position, objectNormal = normal; vA = alfa; vUv = uv;
  #include <skinbase_vertex>
  #include <skinnormal_vertex>
  #include <skinning_vertex>
  vec4 w = modelMatrix * vec4(transformed, 1.); vN = mat3(modelMatrix) * objectNormal; vP = cameraPosition - w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`;

/* ---------- Resortes: copete, cola, borla y llave siguen con retraso ---------- */
class Resorte {
  constructor(n, dureza, freno) { this.x = new Float32Array(n); this.v = new Float32Array(n); this.k = dureza; this.c = freno; }
  sigue(meta, dt) { for (let i = 0; i < this.x.length; i++) { this.v[i] += ((meta[i] - this.x[i]) * this.k - this.v[i] * this.c) * dt; this.x[i] += this.v[i] * dt; } return this.x; }
}

const ENCUADRE = { cuerpo: { y: .50, alto: 1.16 }, aire: { y: .706, alto: 1.593 }, casco: { y: .53, alto: 1.20 }, gorro: { y: .57, alto: 1.32 }, busto: { y: .69, alto: .66 }, cara: { y: .705, alto: .50 }, vuelo: { y: .60, alto: 1.62 }, bustoGorro: { y: .77, alto: .84 }, plato: { y: .475, alto: 1.36 } };

export async function carga(ruta, avance = () => {}) {
  const tl = new T.TextureLoader(), tx = (n, srgb = true) => tl.loadAsync(ruta + n + '.webp').then(t => { if (srgb) t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; return t; });
  const [d, plumas, estrellas, iris, medalla, capa, vinilo] = await Promise.all([fetch(ruta + 'sudo.json').then(r => { if (!r.ok) throw new Error('sudo.json ' + r.status); return r.json(); }), tx('plumas'), tx('estrellas', false), tx('iris'), tx('medalla'), tx('capa'), tx('vinilo')]);
  return { d, tx: { plumas, estrellas, iris, medalla, capa, vinilo } };
}

export function crear({ d, tx }, { capas = 22, maxPix = 1.1e6 } = {}) {
  const lienzo = document.createElement('canvas'); lienzo.className = 'sudo-vivo'; lienzo.style.cssText = 'display:block;width:100%;height:100%'; lienzo.setAttribute('aria-hidden', 'true');
  const R = new T.WebGLRenderer({ canvas: lienzo, antialias: true, alpha: true, premultipliedAlpha: true, powerPreference: 'high-performance' });
  if (!R.capabilities.isWebGL2) throw new Error('sin WebGL2');
  R.toneMapping = T.CustomToneMapping; R.toneMappingExposure = 1.0; R.setClearColor(0, 0);
  const E = new T.Scene(), C = new T.PerspectiveCamera(22, 1, .1, 30), pie = new T.Group(), giro = new T.Group(); E.add(giro); giro.add(pie); pie.rotation.x = -Math.PI / 2; E.environment = entorno(R);
  const sol = new T.DirectionalLight(LUZ.llave.c, 2.5); sol.position.copy(LUZ.llave.de); E.add(sol);
  for (const [n, f] of [['cian', 2.6], ['violeta', 2.4]]) { const l = new T.DirectionalLight(LUZ[n].c, f); l.position.copy(LUZ[n].de); E.add(l); }

  /* Esqueleto: los huesos sin girar, cada uno a partir de su papá. */
  const H = {}, ini = {}, lista = HUESOS.map(([n, papa, p]) => { const b = new T.Bone(); b.name = n; H[n] = b; ini[n] = new T.Vector3(...p); b.userData.o = ini[n].clone().sub(papa ? ini[papa] : new T.Vector3()); b.position.copy(b.userData.o); (papa ? H[papa] : pie).add(b); return b; });
  const suelto = new T.Group(); suelto.add(H.raiz); suelto.updateMatrixWorld(true); const esq = new T.Skeleton(lista); pie.add(H.raiz);
  const M = d.mallas, uFlex = { base: { value: new T.Vector3() }, gorro: { value: new T.Vector3() }, piloto: { value: new T.Vector3() } }, uLuz = { value: 1 }, desecha = [];
  const conPiel = (g, m, orden = 0) => { const o = new T.SkinnedMesh(g, m); o.bind(esq, new T.Matrix4()); o.frustumCulled = false; o.renderOrder = orden; pie.add(o); desecha.push(g, m); return o; };
  const enHueso = (o, h) => { o.position.copy(ini[h]).negate(); H[h].add(o); return o; };

  /* Plumas */
  const g0 = malla(M.cuerpo), g = new T.InstancedBufferGeometry(); for (const n in g0.attributes) g.setAttribute(n, g0.attributes[n]); g.setIndex(g0.index);
  const aCapa = new T.InstancedBufferAttribute(new Float32Array(capas), 1), lleva = n => { n = Math.min(n, capas); for (let i = 0; i < n; i++) aCapa.array[i] = i / (n - 1); aCapa.needsUpdate = true; g.instanceCount = n; }; g.setAttribute('capa', aCapa); lleva(capas);
  const riz = rizos(), uP = { uPlumas: { value: tx.plumas }, uEstrellas: { value: tx.estrellas }, uRizos: { value: riz }, uDens: { value: 22 }, uT: { value: 0 }, uBrillo: { value: 1 }, uTinte: { value: 0 }, uCresta: { value: 0 }, uViento: { value: new T.Vector3() }, uCr0: { value: color('#ff2f92') }, uCr1: { value: color('#ffb4dc') } };
  [['llave', 2.15], ['relleno', .62], ['cian', 2.5], ['violeta', 2.2]].forEach(([n, f], i) => { uP['uL' + i] = { value: LUZ[n].de }; uP['uC' + i] = { value: LUZ[n].c.clone().multiplyScalar(f) }; });
  const mP = new T.ShaderMaterial({ uniforms: uP, vertexShader: PLUMA_V, fragmentShader: PLUMA_F }); const plumas = conPiel(g, mP);

  /* Lo que siempre trae */
  const uRim = { value: new T.Vector2() }, mB = mixto({ uFlex: uFlex.base, uLuz, uRim }); mB.customProgramCacheKey = () => 'base'; conPiel(malla(M.base), mB); conPiel(malla(M.mandibula), mB);
  const cristal = (fil, orden) => new T.ShaderMaterial({ uniforms: { uFil: { value: fil } }, vertexShader: LISO_V, fragmentShader: CRISTAL_F, transparent: true, depthWrite: false });
  const mV = cristal(2.2); for (const k of ['medalla_cristal', 'cristal_puno.L', 'cristal_puno.R']) conPiel(malla(M[k]), mV, 3);
  const fondo = new T.Mesh(malla(M.medalla_fondo), new T.MeshStandardMaterial({ map: tx.medalla, emissiveMap: tx.medalla, emissive: 0xffffff, emissiveIntensity: .55, roughness: .3 })); enHueso(fondo, 'pecho');
  const uEq = { value: new Float32Array(7).fill(.4) }, mEq = new T.ShaderMaterial({ uniforms: { uEq }, vertexShader: 'varying vec2 u;void main(){u=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: `uniform float uEq[7]; varying vec2 u; void main(){ float r = length(u); vec3 c = mix(vec3(.010,.035,.10), vec3(.002,.004,.015), smoothstep(.1,.9,r)); float i = floor(u.x / .19 + 3.5), x = (i - 3.) * .19; int k = int(clamp(i, 0., 6.)); float y = (u.y + .55) / 1.1; if (i >= 0. && i <= 6. && abs(u.x - x) < .062 && y > 0. && y < uEq[k] && fract(y * 8.8) > .24) c = mix(vec3(.10,.75,1.), vec3(.62,.28,1.), y) * 1.25; c += vec3(.05,.55,.8) * smoothstep(.03, .0, abs(r - .90)) * .8; gl_FragColor = vec4(c, 1.);
    #include <colorspace_fragment>
  }` }); for (const l of 'LR') enHueso(new T.Mesh(malla(M['pantalla.' + l]), mEq), 'aleta.' + l);

  /* Ojos: una esfera estirada (cuenca), orientada (marco), con el iris y los párpados que giran sueltos. */
  const esfera = (() => { const nu = 26, nv = 40, p = [], u = [], x = []; for (let i = 0; i <= nu; i++) for (let j = 0; j < nv; j++) { const a = i / nu * Math.PI, b = j / nv * 2 * Math.PI, r = a < Math.PI / 2 ? Math.sin(a) : 1; p.push(Math.sin(a) * Math.cos(b), -Math.cos(a), Math.sin(a) * Math.sin(b)); u.push(.5 + .5 * r * Math.cos(b), .5 + .5 * r * Math.sin(b)); if (i < nu) { const q = (j + 1) % nv, A = i * nv; x.push(A + j, A + nv + q, A + q, A + j, A + nv + j, A + nv + q); } } const e = new T.BufferGeometry(); e.setAttribute('position', new T.Float32BufferAttribute(p, 3)); e.setAttribute('normal', new T.Float32BufferAttribute(p, 3)); e.setAttribute('uv', new T.Float32BufferAttribute(u, 2)); e.setIndex(x); return e; })();
  const mOjo = new T.ShaderMaterial({ uniforms: { uM: { value: tx.iris }, uL: { value: LUZ.llave.de }, uPu: { value: 1 } }, vertexShader: 'varying vec2 u;varying vec3 n,p;void main(){u=uv;n=normalize(normalMatrix*normal);n=normalize((vec4(n,0.)*viewMatrix).xyz);vec4 w=modelMatrix*vec4(position,1.);p=cameraPosition-w.xyz;gl_Position=projectionMatrix*viewMatrix*w;}', fragmentShader: `uniform sampler2D uM;uniform vec3 uL;uniform float uPu;varying vec2 u;varying vec3 n,p;
    void main(){ vec2 w = u - .5; float q = length(w) / .29; if (q < 1.) w *= pow(max(q, .002), uPu - 1.); /* la pupila se abre y se cierra */
      vec3 N = normalize(n), V = normalize(p), c = texture2D(uM, .5 + w).rgb; float a = clamp((dot(N, uL) + .7) / 1.7, 0., 1.); c *= .62 + .62 * a; vec3 r = reflect(-V, N); float v = pow(1. - max(0., dot(N, V)), 3.);
      c += vec3(.42, .55, 1.) * smoothstep(.15, .95, r.y) * (.05 + .30 * v) + vec3(.10, .55, .75) * smoothstep(.55, 1., r.x) * v * .5 + vec3(.45, .20, .8) * smoothstep(.55, 1., -r.x) * v * .5; gl_FragColor = vec4(c * 1.02, 1.);
      #include <colorspace_fragment>
    }` }), 
    /* El filo del párpado se curva: ⌒ cuando sonríe, ‿ cuando duerme. uArco: cuánto y a qué altura va el párpado. */
    mPar = () => { const u = { value: new T.Vector2() }, m = mixto({ uFlex: { value: new T.Vector3() }, uLuz, uArco: u }, { side: T.DoubleSide, envMapIntensity: .8 }), f = m.onBeforeCompile; m.onBeforeCompile = s => { f(s); s.vertexShader = s.vertexShader.replace('uniform vec3 uFlex;', 'uniform vec3 uFlex; uniform vec2 uArco;').replace('transformed += uFlex * mat.a;', 'float R = length(transformed), ca = cos(uArco.y), sa = sin(uArco.y); vec3 k = vec3(transformed.x, transformed.y * ca - transformed.z * sa, transformed.y * sa + transformed.z * ca); k.z -= uArco.x * .62 * mat.a; k = normalize(k) * R; transformed = vec3(k.x, k.y * ca + k.z * sa, -k.y * sa + k.z * ca);'); }; m.customProgramCacheKey = () => 'parpado'; m.userData.u = u; return m; }, mDes = new T.MeshBasicMaterial({ color: 0xffffff, toneMapped: false }), gS = malla(M.parpado_sup), gI = malla(M.parpado_inf), gD = malla(M.destello);
  const ojos = ['L', 'R'].map(l => { const o = d.ojos[l], cu = new T.Group(), ma = new T.Group(); cu.position.set(...o.lugar).sub(ini.cabeza); cu.scale.set(...o.radios); ma.quaternion.set(...o.marco); H.cabeza.add(cu); cu.add(ma); const ojo = new T.Mesh(esfera, mOjo), sup = new T.Mesh(gS, mPar()), inf = new T.Mesh(gI, mPar()), des = new T.Mesh(gD, mDes); ma.add(ojo, sup, inf, des); return { ojo, sup, inf, des, s: l === 'L' ? 1 : -1 }; });

  /* Trajes */
  const TR = { piloto: [], super: [], dj: [], navidad: [] }, pon = (t, o) => { o.visible = false; TR[t].push(o); return o; };
  pon('piloto', conPiel(malla(M.piloto), mixto({ uFlex: uFlex.piloto, uLuz }))); pon('super', conPiel(malla(M.super), mB)); pon('dj', conPiel(malla(M.dj), mB)); pon('navidad', conPiel(malla(M.navidad), mixto({ uFlex: uFlex.gorro, uLuz })));
  const mCas = cristal(3.4); mCas.side = T.FrontSide; pon('piloto', conPiel(malla(M.piloto_burbuja), mCas, 6));
  pon('piloto', conPiel(malla(M.piloto_reflejos), new T.ShaderMaterial({ vertexShader: LISO_V, fragmentShader: 'varying float vA;void main(){gl_FragColor=vec4(.95,.97,1.,vA*.62);}', transparent: true, depthWrite: false, side: T.DoubleSide }), 7));
  const tela = new T.MeshStandardMaterial({ map: tx.capa, emissiveMap: tx.capa, emissive: 0xffffff, emissiveIntensity: .30, roughness: .72, envMapIntensity: .55, side: T.DoubleSide }), gC = malla(M.super_capa), capa = pon('super', new T.Mesh(gC, tela)); capa.frustumCulled = false; pie.add(capa); pon('super', enHueso(new T.Mesh(malla(M.super_cuello), tela), 'pecho'));
  const disco = pon('dj', new T.Mesh(malla(M.dj_disco), new T.MeshStandardMaterial({ map: tx.vinilo, roughness: .28, metalness: .1, envMapIntensity: .9, emissiveMap: tx.vinilo, emissive: 0xffffff, emissiveIntensity: .22 }))), eje = pon('dj', new T.Group()); pie.add(eje); eje.add(disco); disco.visible = true;
  /* La borla y el ribete: borrego con las mismas capas que las plumas, pero blanco y sin peinar. */
  const uB = { ...uP, uDens: { value: 30 } }, mBor = new T.ShaderMaterial({ uniforms: { ...uB, uFlex: uFlex.gorro }, vertexShader: PLUMA_V.replace('attribute vec3 flujo; attribute float largo, ao, capa;', 'attribute float capa; attribute vec4 mat; uniform vec3 uFlex; const vec3 flujo = vec3(0.); const float largo = 1., ao = .9;').replace('vUv = uv;', 'vUv = position.xy;').replace('transformed += uViento * l * h * h * 26.;', 'transformed += uFlex * mat.a;'), fragmentShader: PLUMA_F.replace('vec3 c = texture2D(uPlumas, vUv).rgb; float es = texture2D(uEstrellas, punta).r;', 'vec3 c = vec3(.86, .84, .96); float es = 0.;') });
  for (const k of ['navidad_ribete', 'navidad_pompon']) { const a = malla(M[k]), b = new T.InstancedBufferGeometry(); for (const n in a.attributes) b.setAttribute(n, a.attributes[n]); b.setIndex(a.index); b.setAttribute('capa', new T.InstancedBufferAttribute(Float32Array.from({ length: 12 }, (_, i) => i / 11), 1)); b.instanceCount = 12; pon('navidad', conPiel(b, mBor)); }

  /* Llamas de la mochila cohete */
  const uF = { uT: uP.uT, uE: { value: 0 } }, gF = new T.CylinderGeometry(.034, .004, .30, 20, 14, true); gF.translate(0, -.15, 0); gF.rotateX(Math.PI / 2); // hacia -Z de Blender
  const mF = new T.ShaderMaterial({ uniforms: uF, transparent: true, depthWrite: false, blending: T.AdditiveBlending, side: T.DoubleSide, vertexShader: 'uniform float uT,uE; varying float v; varying vec3 n,p; void main(){ v = -position.z / .30; vec3 q = position; float o = sin(v * 18. - uT * 38.) * .006 * v + sin(v * 31. - uT * 57.) * .004 * v; q.x += o; q.y += o * .6; q.xy *= 1. + .9 * sin(min(1., v * 1.6) * 3.14159) * .55; q.z *= uE; n = normalize(mat3(modelMatrix) * normal); vec4 w = modelMatrix * vec4(q, 1.); p = cameraPosition - w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }', fragmentShader: 'uniform float uE; varying float v; varying vec3 n,p; void main(){ float f = pow(abs(dot(normalize(n), normalize(p))), 1.4); vec3 c = mix(vec3(1.,.98,1.), mix(vec3(.25,.85,1.), vec3(.62,.25,1.), smoothstep(.35,.95,v)), smoothstep(0.,.38,v)); gl_FragColor = vec4(c, f * (1. - smoothstep(.25,1.,v)) * min(1., uE * 1.6)); }' });
  for (const s of [1, -1]) { const f = new T.Mesh(gF, mF); f.position.set(.218 * s, .206, .352 - .158).sub(ini.torso); f.renderOrder = 4; H.torso.add(f); pon('piloto', f); }

  /* El plato: un disco grande que gira con él, para verlo de cerca. */
  const plato = new T.Group(); plato.visible = false; pie.add(plato); { const c = new T.Mesh(new T.CircleGeometry(.60, 96), new T.MeshStandardMaterial({ map: tx.vinilo, roughness: .30, metalness: .15, envMapIntensity: 1.1, emissiveMap: tx.vinilo, emissive: 0xffffff, emissiveIntensity: .30 })), o = new T.Mesh(new T.CylinderGeometry(.60, .592, .022, 96, 1, true), new T.MeshStandardMaterial({ color: 0x15122e, roughness: .3, metalness: .4 })); c.position.z = -.002; o.rotation.x = Math.PI / 2; o.position.z = -.0135; plato.add(c, o); }

  /* La sombra en el suelo */
  const uS = { uA: { value: .5 } }, sombra = new T.Mesh(new T.PlaneGeometry(1, 1), new T.ShaderMaterial({ uniforms: uS, transparent: true, depthWrite: false, vertexShader: 'varying vec2 u;void main(){u=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'uniform float uA;varying vec2 u;void main(){float r=length(u);gl_FragColor=vec4(.015,.008,.05,uA*pow(max(0.,1.-r),1.6));}' })); sombra.scale.set(.66, .46, 1); sombra.position.set(0, -.012, .002); sombra.renderOrder = -1; pie.add(sombra);

  /* Chispas: notas cuando baila, letras cuando duerme, estrellas cuando celebra. */
  const NP = 20, gP = new T.BufferGeometry(), aP = new Float32Array(NP * 3), aD = new Float32Array(NP * 4); gP.setAttribute('position', new T.BufferAttribute(aP, 3)); gP.setAttribute('dato', new T.BufferAttribute(aD, 4));
  const atlas = (() => { const c = document.createElement('canvas'); c.width = 512; c.height = 128; const x = c.getContext('2d'); x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillStyle = '#fff'; x.strokeStyle = '#fff'; x.lineCap = 'round'; x.lineJoin = 'round';
    x.lineWidth = 9; x.beginPath(); x.ellipse(46, 92, 17, 13, -.35, 0, 7); x.fill(); x.beginPath(); x.ellipse(94, 80, 17, 13, -.35, 0, 7); x.fill(); x.beginPath(); x.moveTo(60, 88); x.lineTo(60, 34); x.lineTo(108, 22); x.lineTo(108, 76); x.stroke(); x.lineWidth = 15; x.beginPath(); x.moveTo(62, 40); x.lineTo(106, 29); x.stroke();
    x.lineWidth = 9; x.beginPath(); x.ellipse(178, 94, 18, 14, -.35, 0, 7); x.fill(); x.beginPath(); x.moveTo(193, 90); x.lineTo(193, 24); x.quadraticCurveTo(200, 46, 222, 58); x.stroke();
    x.lineWidth = 13; x.beginPath(); x.moveTo(294, 34); x.lineTo(346, 34); x.lineTo(294, 94); x.lineTo(346, 94); x.stroke();
    x.beginPath(); for (let i = 0; i <= 64; i++) { const a = i / 64 * 2 * Math.PI, r = 58 * (.16 + .84 * Math.abs(Math.cos(a * 2)) ** 4); x.lineTo(448 + Math.cos(a) * r, 64 + Math.sin(a) * r); } x.fill(); const t = new T.CanvasTexture(c); t.anisotropy = 2; return t; })();
  const mC = new T.ShaderMaterial({ uniforms: { uM: { value: atlas }, uP: { value: 1 } }, transparent: true, depthWrite: false, vertexShader: 'attribute vec4 dato;uniform float uP;varying vec4 d;void main(){d=dato;vec4 p=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*p;gl_PointSize=dato.y*uP/-p.z;}', fragmentShader: 'uniform sampler2D uM;varying vec4 d;void main(){vec2 q=gl_PointCoord-.5;float s=sin(d.w),c=cos(d.w);q=vec2(q.x*c-q.y*s,q.x*s+q.y*c)+.5;if(q.x<0.||q.x>1.||q.y<0.||q.y>1.)discard;float a=texture2D(uM,vec2((d.x+q.x)/4.,1.-q.y)).a*d.z;if(a<.01)discard;gl_FragColor=vec4(mix(vec3(.45,.93,1.),vec3(.95,.55,1.),fract(d.x*.37+d.w)),1.)*vec4(1.,1.,1.,a);}' });
  const chispas = new T.Points(gP, mC); chispas.frustumCulled = false; chispas.renderOrder = 9; pie.add(chispas); const vida = Array.from({ length: NP }, () => ({ t: 9, d: 1 })); let turno = 0;
  const chispa = (tipo, x, y, z, { sube = .22, lado = .06, dura = 1.7, tam = 90 } = {}) => { const v = vida[turno = (turno + 1) % NP]; Object.assign(v, { t: 0, d: dura, tipo, x, y, z, sube, lado, tam, f: Math.random() * 6.28, g: (Math.random() - .5) * .7 }); };

  /* ---------- La capa: cada tramo sigue a su lugar con retraso, y más mientras más abajo ---------- */
  const NU = 57, NV = 34, uvC = gC.attributes.uv, rep = new Float32Array(NU * NV * 3), deV = new Int32Array(NU * NV), posC = gC.attributes.position, norC = gC.attributes.normal;
  for (let i = 0; i < posC.count; i++) { const u = Math.round(uvC.getX(i) * (NU - 1)), v = Math.round((1 - uvC.getY(i)) * (NV - 1)), k = v * NU + u; deV[k] = i; rep[k * 3] = posC.getX(i); rep[k * 3 + 1] = posC.getY(i); rep[k * 3 + 2] = posC.getZ(i); }
  const CU = 15, CV = 12, xs = new Float32Array(CU * CV * 3), vs = new Float32Array(CU * CV * 3), me = new Float32Array(CU * CV * 3), mp = new Float32Array(CU * CV * 3), de = new Float32Array(CU * CV * 3), fin = new Float32Array(NU * NV * 3); let capaLista = false;
  const v1 = new T.Vector3(), v2 = new T.Vector3(), v3 = new T.Vector3(), m1 = new T.Matrix4(), m2 = new T.Matrix4(), m3 = new T.Matrix4();
  /* La espalda empuja la capa: a cada tramo le tocan tres puntos del cuerpo, los más cercanos cuando está quieto. Si al levantar
     las aletas o agacharse el cuerpo lo alcanza, lo saca hacia afuera; sin esto la capa se metía entre las plumas. */
  const pB = g0.attributes.position, nB = g0.attributes.normal, hB = g0.attributes.skinIndex, wB = g0.attributes.skinWeight, deAla = lista.map(b => /^(aleta|punta)/.test(b.name)), toca = new Int32Array(CU * CV * 3), hueco = new Float32Array(CU * CV * 3), lleno = lista.map(() => new Float32Array(12));
  { const c = []; for (let i = 0; i < pB.count; i += 2) { let w = 0; for (let q = 0; q < 4; q++) if (deAla[hB.getComponent(i, q)]) w += wB.getComponent(i, q); if (w < .55 && pB.getZ(i) > .08 && pB.getZ(i) < .60 && pB.getY(i) > -.10) c.push(i); }
    for (let n = 0; n < CU * CV; n++) for (let s = 0; s < 3; s++) { const q = ((n / CU | 0) * 3 * NU + n % CU * 4) * 3, x = rep[q], y = rep[q + 1], z = rep[q + 2] + (n < CU ? [-.02, -.045, -.07] : [0, -.035, .03])[s]; let m = 9, b = c[0]; for (const i of c) { const l = (pB.getX(i) - x) ** 2 + (pB.getY(i) - y) ** 2 + (pB.getZ(i) - z) ** 2; if (l < m) { m = l; b = i; } }
      toca[n * 3 + s] = b; hueco[n * 3 + s] = lim((x - pB.getX(b)) * nB.getX(b) + (y - pB.getY(b)) * nB.getY(b) + (rep[q + 2] - pB.getZ(b)) * nB.getZ(b), .005, .024); } }
  function empuja(n) {
    const k = n * 3; for (let s = 0; s < 3; s++) { const b = toca[k + s], X = pB.getX(b), Y = pB.getY(b), Z = pB.getZ(b), U = nB.getX(b), V = nB.getY(b), W = nB.getZ(b); let x = 0, y = 0, z = 0, u = 0, v = 0, w = 0;
      for (let q = 0; q < 4; q++) { const p = wB.getComponent(b, q); if (!p) continue; const l = lleno[hB.getComponent(b, q)]; x += p * (l[0] * X + l[3] * Y + l[6] * Z + l[9]); y += p * (l[1] * X + l[4] * Y + l[7] * Z + l[10]); z += p * (l[2] * X + l[5] * Y + l[8] * Z + l[11]); u += p * (l[0] * U + l[3] * V + l[6] * W); v += p * (l[1] * U + l[4] * V + l[7] * W); w += p * (l[2] * U + l[5] * V + l[8] * W); }
      const r = 1 / (Math.hypot(u, v, w) || 1); u *= r; v *= r; w *= r; const dx = xs[k] - x, dy = xs[k + 1] - y, dz = xs[k + 2] - z, en = hueco[k + s] - dx * u - dy * v - dz * w; if (en <= 0 || dx * dx + dy * dy + dz * dz > .04) continue; const f = Math.min(.10, en + Math.min(.020, en * 1.6)); // y un poco más, por las plumas
      xs[k] += u * f; xs[k + 1] += v * f; xs[k + 2] += w * f; const c = vs[k] * u + vs[k + 1] * v + vs[k + 2] * w; if (c < 0) { vs[k] -= u * c; vs[k + 1] -= v * c; vs[k + 2] -= w * c; } }
  }
  function mueveCapa(dt, t) {
    m1.copy(pie.matrixWorld).invert().multiply(H.pecho.matrixWorld); m2.makeTranslation(-ini.pecho.x, -ini.pecho.y, -ini.pecho.z); m1.multiply(m2); const e = m1.elements;
    m3.copy(pie.matrixWorld).invert(); lista.forEach((b, i) => { m2.multiplyMatrices(m3, b.matrixWorld); const l = m2.elements, o = lleno[i], p = ini[b.name]; for (let c = 0; c < 3; c++) { o[c] = l[c]; o[c + 3] = l[c + 4]; o[c + 6] = l[c + 8]; o[c + 9] = l[c + 12] - l[c] * p.x - l[c + 4] * p.y - l[c + 8] * p.z; } });
    const lleva = (x, y, z, o, k) => { o[k] = e[0] * x + e[4] * y + e[8] * z + e[12]; o[k + 1] = e[1] * x + e[5] * y + e[9] * z + e[13]; o[k + 2] = e[2] * x + e[6] * y + e[10] * z + e[14]; };
    for (let j = 0; j < CV; j++) for (let i = 0; i < CU; i++) {
      const k = (j * CU + i) * 3, q = (j * 3 * NU + i * 4) * 3, v = j / (CV - 1); lleva(rep[q], rep[q + 1], rep[q + 2], me, k);
      const w = v ** 1.5, a = t * 1.7 + i * .55 - j * .55; me[k + 1] += w * (.016 + .014 * Math.sin(a)) + api.viento * w * .30; me[k + 2] += api.viento * w * w * .22; me[k] += w * .008 * Math.sin(a * .8 + 1);
      if (!capaLista) { xs[k] = mp[k] = me[k]; xs[k + 1] = mp[k + 1] = me[k + 1]; xs[k + 2] = mp[k + 2] = me[k + 2]; vs[k] = vs[k + 1] = vs[k + 2] = 0; continue; }
      const fijo = 1 - Math.min(1, v * 1.15) ** .75; for (let c = 0; c < 3; c++) { xs[k + c] += (me[k + c] - mp[k + c]) * fijo; mp[k + c] = me[k + c]; } // arriba va cosida al cuello; abajo se queda atrás
      const du = mix(900, 46, Math.min(1, v * 1.15) ** .5), fr = 2 * Math.sqrt(du) * .34; for (let c = 0; c < 3; c++) { vs[k + c] += ((me[k + c] - xs[k + c]) * du - vs[k + c] * fr) * dt; xs[k + c] += vs[k + c] * dt; } empuja(j * CU + i); if (xs[k + 2] < .012) xs[k + 2] = .012;
    }
    capaLista = true; for (let k = 0; k < xs.length; k++) de[k] = xs[k] - me[k];
    for (let j = 0; j < NV; j++) { const y = Math.min(j / 3, CV - 1.001), J = y | 0, fy = y - J; for (let i = 0; i < NU; i++) { const x = Math.min(i / 4, CU - 1.001), I = x | 0, fx = x - I, a = (J * CU + I) * 3, b = a + 3, c = a + CU * 3, s = c + 3, k = (j * NU + i) * 3, v = j / (NV - 1), w = v ** 1.5, g_ = t * 1.7 + i / 4 * .55 - j / 3 * .55; lleva(rep[k], rep[k + 1], rep[k + 2], fin, k);
      fin[k] += w * .008 * Math.sin(g_ * .8 + 1); fin[k + 1] += w * (.016 + .014 * Math.sin(g_)) + api.viento * w * .30; fin[k + 2] += api.viento * w * w * .22;
      for (let q = 0; q < 3; q++) fin[k + q] += (de[a + q] * (1 - fx) + de[b + q] * fx) * (1 - fy) + (de[c + q] * (1 - fx) + de[s + q] * fx) * fy; } }
    for (let j = 0; j < NV; j++) for (let i = 0; i < NU; i++) { const k = j * NU + i, l = (j * NU + Math.max(0, i - 1)) * 3, r = (j * NU + Math.min(NU - 1, i + 1)) * 3, u = (Math.max(0, j - 1) * NU + i) * 3, b = (Math.min(NV - 1, j + 1) * NU + i) * 3, ax = fin[r] - fin[l], ay = fin[r + 1] - fin[l + 1], az = fin[r + 2] - fin[l + 2], bx = fin[b] - fin[u], by = fin[b + 1] - fin[u + 1], bz = fin[b + 2] - fin[u + 2]; let nx = by * az - bz * ay, ny = bz * ax - bx * az, nz = bx * ay - by * ax; const n = -Math.hypot(nx, ny, nz) || 1; posC.setXYZ(deV[k], fin[k * 3], fin[k * 3 + 1], fin[k * 3 + 2]); norC.setXYZ(deV[k], nx / n, ny / n, nz / n); }
    posC.needsUpdate = norC.needsUpdate = true;
  }

  /* ---------- Qué está haciendo ---------- */
  let base = 'reposo', ahora = { n: 'reposo', t: 0 }, antes = null, cruce = 1, cola = null, traje = null, corre = false, reloj = 0, tAnt = 0, hecho = null, ultimo = 0;
  let parpadea = 1.5, pt = 9, hablaT = 0, giroM = 0, giroX = 0, enc = { ...ENCUADRE.cuerpo }, encM = 'cuerpo', caja = null, ancho = 0, alto = 0, dens = 1, zoom = 0, vistazo = 2, ox = 0, oy = 0, OX = 0, OY = 0;
  const mira = { x: 0, y: 0, X: 0, Y: 0, f: 0, F: 0 }, rC = new Resorte(2, 170, 9), rT = new Resorte(2, 150, 7), rG = new Resorte(3, 70, 5), rK = new Resorte(3, 60, 3.2), ant = { q: new T.Quaternion(), p: new T.Vector3(), v: new T.Vector3(), lx: 0 }, op = { asoma: 0, sube: 1 };
  const rm = matchMedia('(prefers-reduced-motion: reduce)');

  function entra(n, alAcabar) { if (!MOV[n]) return; if (ahora.n === n && MOV[n].ciclo && !alAcabar) return; antes = { ...ahora }; ahora = { n, t: 0 }; cruce = 0; hecho = alAcabar || null; }
  function pose(dt) {
    const m = MOV[ahora.n], vel = ahora.n === 'bailar' || ahora.n === 'presumir' || ahora.n === 'mezclar' ? api.tempo / 120 : ahora.n === 'caminar' ? api.paso : 1; ahora.t += dt * vel; if (antes) antes.t += dt; cruce = Math.min(1, cruce + dt / .28);
    if (!m.ciclo && ahora.t >= m.dura) { const h = hecho; ahora.t = m.dura; if (cola) { const c = cola; cola = null; entra(c.n, c.f); } else entra(base); h?.(); }
    const k = MOV[ahora.n]; let p = k.f(k.ciclo ? ahora.t % k.dura : Math.min(ahora.t, k.dura), op);
    if (cruce < 1 && antes) { const a = MOV[antes.n]; p = mezcla(a.f(a.ciclo ? antes.t % a.dura : Math.min(antes.t, a.dura), op), p, suave(cruce)); }
    return p;
  }
  function parpados(ci, so, ce) { const a = Math.min(1, so * 2), b = Math.max(0, so * 2 - 1); let s = 34 - 4 * a - 8 * Math.max(ce, 0), i = -58 + 30 * a; s += (15 - s) * b; i += (17 - i) * b; return [s + (-28 - s) * ci * (1 - b), i + (-25 - i) * ci * (1 - b), 1.05 * b - .62 * ci * (1 - b)]; }

  function paso(dt) {
    reloj += dt; uP.uT.value = reloj; const p = pose(dt), c = p.c, dormido = ahora.n === 'dormir', tapado = ahora.n === 'tapaojos';
    /* Mirada: la cabeza y los ojos van juntos, los ojos primero. */
    const atento = dormido || tapado ? 0 : 1; mira.f += ((mira.F * atento) - mira.f) * Math.min(1, dt * 6); mira.X += (mira.x * mira.f - mira.X) * Math.min(1, dt * 7); mira.Y += (mira.y * mira.f - mira.Y) * Math.min(1, dt * 7);
    /* Si nadie lo llama, echa vistazos por ahí. */
    vistazo -= dt; if (vistazo < 0) { vistazo = 1.1 + Math.random() * 3.2; const q = Math.random() < .45 || dormido || tapado || mira.F || !MOV[ahora.n].ciclo; OX = q ? 0 : (Math.random() - .5) * 1.25; OY = q ? 0 : (Math.random() - .42) * .55; } const kv = Math.min(1, dt * 16); ox += (OX * (1 - mira.f) - ox) * kv; oy += (OY * (1 - mira.f) - oy) * kv; mira.X += ox * .30 * dt * 7; mira.Y += oy * .25 * dt * 7;
    const giroDe = giro.rotation.y / G, frente = Math.abs(((giroDe % 360) + 540) % 360 - 180) < 70 ? 1 : 0; if (frente) p.gira('cabeza', [0, 0, 1], mira.X * 26).gira('cabeza', [1, 0, 0], -mira.Y * 15).gira('pecho', [0, 0, 1], mira.X * 5);
    /* Boca: al hablar abre y cierra como si dijera sílabas. */
    if (hablaT > 0) { hablaT -= dt; c.abre = Math.max(c.abre, .25 + .55 * Math.abs(Math.sin(reloj * 13) * Math.sin(reloj * 5.3 + 1))); p.gira('cabeza', [1, 0, 0], 1.6 * Math.sin(reloj * 9)); }
    if (c.abre) p.gira('pico', [1, 0, 0], 24 * c.abre);
    /* Copete y cola: resortes que persiguen a la cabeza y al cuerpo. */
    const q = p.q.cabeza || [0, 0, 0, 1], vx = (q[0] - ant.q.x) / Math.max(dt, .004), vy = (q[1] - ant.q.y) / Math.max(dt, .004); ant.q.set(...q); const rz = p.t.raiz || [0, 0, 0], vz = (rz[2] - ant.p.z) / Math.max(dt, .004), ax = vz - ant.v.z; ant.p.set(...rz); ant.v.z = vz;
    const cr = rC.sigue([lim(-vx * 9 - vz * 16, -34, 34), lim(-vy * 9 + api.empuja * 10, -34, 34)], dt), co = rT.sigue([lim(vz * 22, -30, 30), 0], dt); p.gira('cresta', [1, 0, 0], cr[0]).gira('cresta', [0, 1, 0], cr[1]).gira('cola', [1, 0, 0], co[0]);
    if (traje === 'navidad') p.s.cresta = [.45, .45, .16];
    for (const b of lista) { const o = b.userData.o, t = p.t[b.name], r = p.q[b.name], s = p.s[b.name]; b.position.set(o.x + (t ? t[0] : 0), o.y + (t ? t[1] : 0), o.z + (t ? t[2] : 0)); r ? b.quaternion.set(...r) : b.quaternion.identity(); s ? b.scale.set(...s) : b.scale.set(1, 1, 1); }
    /* Párpados: parpadeo cada tantos segundos, además de lo que pida la pose. */
    parpadea -= dt; if (parpadea < 0) { parpadea = 1.8 + Math.random() * 4.2; pt = 0; if (Math.random() < .18) parpadea = .28; } pt += dt; const bl = pt < .16 ? Math.sin(pt / .16 * Math.PI) : 0;
    /* La pupila crece cuando algo le interesa y se encoge del susto. */
    mOjo.uniforms.uPu.value += (c.pupila * (1 + .30 * mira.f) - mOjo.uniforms.uPu.value) * Math.min(1, dt * 8);
    const cerrado = i => suave(Math.max(c.cierra[i] * 1.4 - .4, c.sonrie[i] * 2.4 - 1.4)); uRim.value.set(cerrado(0), cerrado(1));
    ojos.forEach((o, i) => { const so = c.sonrie[i], ci = Math.max(c.cierra[i], bl * (so > .7 ? 0 : 1)), [s, n, a] = parpados(ci, so, c.ceja), ex = lim(c.mira[0] - mira.X * 1.1 - ox * .7, -1, 1), ey = lim(c.mira[1] + mira.Y + oy * .7, -1, 1); o.sup.rotation.set(-s * G, -c.ceja * 17 * o.s * G, 0, 'YXZ'); o.inf.rotation.set(-n * G, 0, 0); o.sup.material.userData.u.value.set(a, -s * G); o.inf.material.userData.u.value.set(a, -n * G); o.ojo.rotation.set(-ey * 13 * G, 0, -ex * 15 * G, 'ZXY'); o.des.visible = s > n + 26; o.des.scale.setScalar(1); });
    /* Cosas que cuelgan. */
    const fx = rG.sigue([lim(-vy * .02 - api.empuja * .05, -.06, .06), lim(vx * .012, -.04, .04), lim(-ax * .02 - vz * .035, -.06, .05)], dt); uFlex.gorro.value.set(fx[0], fx[1], fx[2]); const ky = rK.sigue([lim(-vy * .03 - api.empuja * .06, -.05, .05), 0, lim(-vz * .02, -.03, .03)], dt); uFlex.piloto.value.set(ky[0] + .003 * Math.sin(reloj * 2.1), -Math.abs(ky[0]) * .3, ky[2]);
    uP.uViento.value.set(-api.empuja * .010 + .0016 * Math.sin(reloj * 1.3), api.viento * .02, -vz * .010);
    /* Luces que laten con la música y el ecualizador del puño. */
    const la = ahora.n === 'bailar' || ahora.n === 'mezclar' || ahora.n === 'presumir', lat = la ? Math.pow(1 - (ahora.t * 2 % 1), 2) : .35 + .15 * Math.sin(reloj * 1.8); uLuz.value = 1.05 + 1.1 * lat; for (let i = 0; i < 7; i++) { const m = la ? .30 + .62 * Math.abs(Math.sin(reloj * (3.1 + i * .7) + i * 1.9) * Math.cos(reloj * 1.3 + i)) * (.6 + .4 * lat) : .16 + .10 * Math.sin(reloj * 1.2 + i * .8); uEq.value[i] += (m - uEq.value[i]) * Math.min(1, dt * 14); }
    uF.uE.value += ((ahora.n === 'cohete' ? .85 + .12 * Math.sin(reloj * 41) : ahora.n === 'despegue' && ahora.t > .45 ? 1.6 : 0) - uF.uE.value) * Math.min(1, dt * 9);
    /* Suelo */
    const al = Math.max(0, rz[2]) + api.altura; sombra.position.z = .002 - api.altura; uS.uA.value = api.sombra * .62 * Math.max(0, 1 - al * 1.5); sombra.scale.set(.66 * (1 - Math.min(.45, al * .6)), .46 * (1 - Math.min(.45, al * .6)), 1);
    /* Vuelta con el dedo */
    if (!api.agarrado) { giroM += (giroX - giroM) * Math.min(1, dt * 5); giro.rotation.y = giroM; } else giroM = giro.rotation.y;
    pie.updateMatrixWorld(true);
    if (traje === 'super') mueveCapa(Math.min(dt, .033), reloj);
    if (traje === 'dj') { v1.set(-.497, .010, .494).sub(ini['punta.R']).applyMatrix4(H['punta.R'].matrixWorld); pie.worldToLocal(v1); eje.position.copy(v1); eje.position.z += .008; eje.rotation.set(-34 * G + .05 * Math.sin(reloj * 7), -9 * G + .05 * Math.cos(reloj * 7), 0); disco.rotation.y += dt * 5.2 * api.tempo / 120; }
    /* Chispas */
    if (dormido && (api.suelta -= dt) < 0) { api.suelta = 1.5; chispa(2, .10, -.18, .80, { sube: .30, lado: .10, dura: 2.6, tam: 74 }); } else if (la && (api.suelta -= dt) < 0) { api.suelta = 60 / api.tempo; chispa(Math.random() * 2 | 0, (Math.random() < .5 ? -1 : 1) * (.24 + Math.random() * .1), -.05, .62 + Math.random() * .2, { tam: 92 }); } else if (ahora.n === 'celebrar' && (api.suelta -= dt) < 0) { api.suelta = .16; chispa(3, (Math.random() - .5) * .8, -.1 + Math.random() * .2, .3 + Math.random() * .6, { sube: .16, dura: 1, tam: 60 }); }
    vida.forEach((v, i) => { v.t += dt; const k = v.t / v.d, a = k < 1 ? Math.sin(Math.PI * Math.min(1, k * 1.02)) ** .7 : 0; aP[i * 3] = (v.x || 0) + (v.lado || 0) * Math.sin(v.t * 2.4 + (v.f || 0)); aP[i * 3 + 1] = v.y || 0; aP[i * 3 + 2] = (v.z || 0) + (v.sube || 0) * Math.max(0, k); aD[i * 4] = v.tipo || 0; aD[i * 4 + 1] = a > 0 ? (v.tam || 0) * (.6 + .5 * Math.min(1, k * 2)) : 0; aD[i * 4 + 2] = a; aD[i * 4 + 3] = (v.g || 0) + .25 * Math.sin(v.t * 2 + (v.f || 0)); }); gP.attributes.position.needsUpdate = gP.attributes.dato.needsUpdate = true;
    /* Cámara */
    const e = ENCUADRE[encM]; let Y = e.y, al_ = e.alto; if (api.ajusta) { const ex = Math.max(0, Math.max(0, rz[2]) + ({ navidad: 1.22, piloto: 1.09 }[traje] || 1.02) - Y - al_ / 2); al_ += ex; Y += ex / 2; } /* si salta o vuela, la cámara se abre */
    zoom += (api.acerca - zoom) * Math.min(1, dt * 10); if (zoom > .001) { const c = ENCUADRE.cara, k = suave(zoom); Y = mix(Y, c.y + Math.max(0, rz[2]), k); al_ = mix(al_, c.alto, k); }
    const kc = zoom > .001 ? Math.min(1, dt * 14) : Math.min(1, dt * (al_ > enc.alto ? 9 : 4)); enc.y += (Y - enc.y) * kc; enc.alto += (al_ - enc.alto) * kc; encuadra();
  }
  function encuadra() { const as = ancho / Math.max(1, alto), f = 22 * G, h = Math.max(enc.alto, enc.alto * .80 / as), di = h / 2 / Math.tan(f / 2); C.fov = 22; C.aspect = as; C.position.set(0, enc.y + .10 * di * .35, di); C.lookAt(0, enc.y, 0); C.updateProjectionMatrix(); }
  function mide() { if (!caja) return; const r = caja.getBoundingClientRect(), w = Math.max(8, Math.round(caja.clientWidth || r.width)), h = Math.max(8, Math.round(caja.clientHeight || r.height)); ancho = w; alto = h; const real = Math.max(.2, r.width / w) * (window.devicePixelRatio || 1), px = lim(real * api.nitidez, .75, 3), tope = Math.sqrt(maxPix / (w * h)); dens = Math.min(px, tope); R.setPixelRatio(dens); R.setSize(w, h, false); mC.uniforms.uP.value = h * dens / 640 * 4.2; const mmPx = enc.alto / (h * dens); uP.uDens.value = 1 / (12 * lim(mmPx * 3.0, .0026, .0105)); mBor.uniforms.uDens.value = uP.uDens.value * 1.1; }
  const mira_ = new ResizeObserver(() => mide());
  function cuadro(t) { if (!corre) return; const lapso = t - tAnt; if (lapso < 1000 / api.fps - 3) return; tAnt = t; const dt = lim(lapso / 1000, .001, .06); paso(dt * (api.quieto() ? .0001 : 1)); R.render(E, C); api.alPintar?.(dt, api); }

  const api = {
    /* Prepara los materiales sin trabar la página; después se puede mostrar. */
    async alista() { try { await R.compileAsync?.(E, C); } catch (_) {} return api; },
    lienzo, R, E, C, H, MOV, tempo: 120, paso: 1, viento: 0, empuja: 0, altura: 0, sombra: 1, nitidez: 1.25, fps: 60, suelta: 0, agarrado: false, ajusta: false, acerca: 0, alPintar: null, quieto: () => rm.matches,
    get traje() { return traje; }, get haciendo() { return ahora.n; }, get base() { return base; }, get caja() { return caja; }, get gira() { return giro.rotation.y; },
    /* Lo pone dentro de un elemento de la página (solo hay un Sudo: si estaba en otro lado, se muda). */
    pon(el, { encuadre = 'cuerpo' } = {}) { if (caja) mira_.unobserve(caja); caja = el; el.appendChild(lienzo); encM = encuadre; Object.assign(enc, ENCUADRE[encuadre]); mira_.observe(el); mide(); api.sigue(); return api; },
    quita() { api.para(); if (caja) mira_.unobserve(caja); caja = null; lienzo.remove(); },
    encuadre(n, ya) { if (ENCUADRE[n]) { encM = n; if (ya) { Object.assign(enc, ENCUADRE[n]); encuadra(); mide(); } } }, mide,
    sigue() { if (!corre) { corre = true; tAnt = performance.now(); R.setAnimationLoop(cuadro); } }, para() { corre = false; R.setAnimationLoop(null); },
    /* Movimientos: `quedate` es lo que hace mientras no pasa nada; `haz`, algo de una vez. */
    quedate(n) { if (!MOV[n]) return; base = n; if (MOV[ahora.n].ciclo) entra(n); }, haz(n, f) { entra(n, f); }, luego(n, f) { cola = { n, f }; },
    viste(t) { if (t === traje) return; traje = t && TR[t] ? t : null; for (const k in TR) for (const o of TR[k]) o.visible = k === traje; uP.uTinte.value = traje === 'dj' ? 1 : 0; Pose.tope = traje === 'piloto' ? 26 : 90; capaLista = false; },
    mira(x, y) { mira.x = lim(x, -1, 1); mira.y = lim(y, -1, 1); mira.F = 1; }, distrae() { mira.F = 0; }, espia(k) { op.asoma = k; }, sube(k) { op.sube = k; }, plato(v) { plato.visible = v; uS.uA.value = 0; }, habla(s = 1.2) { hablaT = s; }, vuelta(a) { giroX = a; }, agarra(a) { giro.rotation.y = giroM = giroX = a; }, chispa,
    capas(n) { lleva(n); }, paso1(dt = 1 / 60) { paso(dt); }, pinta() { R.render(E, C); }, salta(n, t) { ahora = { n, t }; antes = null; cruce = 1; }, parpadea() { pt = 0; }, quietoOjo() { parpadea = 99; pt = 9; },
    tira() { api.quita(); E.traverse(o => { o.geometry?.dispose(); if (o.material) (Array.isArray(o.material) ? o.material : [o.material]).forEach(m => m.dispose()); }); Object.values(tx).forEach(t => t.dispose()); riz.dispose(); atlas.dispose(); E.environment.dispose(); esq.dispose(); R.dispose(); },
  };
  lienzo.addEventListener('webglcontextlost', e => { e.preventDefault(); api.para(); api.alPerder?.(); });
  return api;
}
