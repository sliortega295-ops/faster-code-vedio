import * as THREE from '../vendor/three.module.js';

// ---- Exact target (from settings.json) ----
const W = 960, H = 544, FPS = 24, FRAMES = 124;
const DUR = (FRAMES - 1) / FPS; // 5.125 s last rendered frame

// ---- Helpers ----
function clamp01(x){ return Math.min(1, Math.max(0, x)); }
function smooth(x){ x = clamp01(x); return x*x*(3-2*x); }
function easeOutCubic(x){ x = clamp01(x); return 1 - Math.pow(1-x, 3); }

// Deterministic low-frequency dune field (no randomness).
function dune(x, z){
  let n = Math.sin(x*0.16 + 2.0) * Math.cos(z*0.13 - 1.0);
  n += 0.5 * Math.sin(x*0.34 + 5.0) * Math.sin(z*0.30 + 1.5);
  n += 0.25 * Math.sin(x*0.70 - 1.0) * Math.cos(z*0.66 + 3.0);
  const d = Math.sqrt(x*x + z*z);
  const flat = Math.min(1, Math.max(0, (d - 2.6) / 4.0)); // flatten near rest spot
  return n * 0.34 * flat;
}

// ---- Renderer / scene / camera ----
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
renderer.setSize(W, H);
renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.12;
renderer.domElement.style.display = 'block';
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const SKY = 0x9FD4EE;
scene.background = new THREE.Color(SKY);
scene.fog = new THREE.Fog(SKY, 26, 84);

const camera = new THREE.PerspectiveCamera(46, W/H, 0.1, 200);
const _tgt = new THREE.Vector3();

// ---- Lights ----
const hemi = new THREE.HemisphereLight(0xcdeaff, 0xECDBA4, 0.75);
scene.add(hemi);

const sun = new THREE.DirectionalLight(0xffe9c0, 1.45);
sun.position.set(-9, 14, 7);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.near = 1;
sun.shadow.camera.far = 60;
sun.shadow.camera.left = -16;
sun.shadow.camera.right = 16;
sun.shadow.camera.top = 16;
sun.shadow.camera.bottom = -16;
sun.shadow.bias = -0.0004;
scene.add(sun);
scene.add(sun.target);

// ---- Beach ----
const beachGeo = new THREE.PlaneGeometry(150, 150, 180, 180);
beachGeo.rotateX(-Math.PI/2);
const bpos = beachGeo.attributes.position;
const bcolors = new Float32Array(bpos.count*3);
const sandBase = new THREE.Color(0xF3E4B0);
for (let i=0;i<bpos.count;i++){
  const x = bpos.getX(i), z = bpos.getZ(i);
  bpos.setY(i, dune(x,z));
  const speck = 0.5 + 0.5*Math.sin(x*3.2)*Math.cos(z*2.8);
  const g = 0.90 + 0.12*speck;
  bcolors[i*3]   = sandBase.r*g;
  bcolors[i*3+1] = sandBase.g*g;
  bcolors[i*3+2] = sandBase.b*g;
}
beachGeo.setAttribute('color', new THREE.BufferAttribute(bcolors,3));
beachGeo.computeVertexNormals();
const beach = new THREE.Mesh(beachGeo, new THREE.MeshStandardMaterial({
  vertexColors: true, color: 0xffffff, roughness: 0.98, metalness: 0.0
}));
beach.receiveShadow = true;
scene.add(beach);

// ---- A few deterministic pebbles for beach read ----
const pebbleMat = new THREE.MeshStandardMaterial({ color: 0xCBB684, roughness: 0.9, metalness: 0.0 });
const pebbleSpots = [[2.6,1.6,0.16],[-2.3,2.4,0.13],[3.4,-1.9,0.11],[-3.1,-1.4,0.12],[1.7,-2.6,0.14]];
for (const [px,pz,pr] of pebbleSpots){
  const g = new THREE.DodecahedronGeometry(pr, 0);
  const m = new THREE.Mesh(g, pebbleMat);
  m.position.set(px, dune(px,pz)+pr*0.5, pz);
  m.rotation.set(px*1.7, pz*2.1, px); 
  m.castShadow = true; m.receiveShadow = true;
  scene.add(m);
}

// ---- Balloon group ----
const BALLOON_R = 1.0;
const BALLOON_SY = 1.3;     // vertical scale -> half-height 1.3
const REST_Y = 1.32;        // center y when resting (sphere bottom ~0)
const START_Y = 6.6;        // center y in mid-air
const T0 = 0.5, T1 = 4.35;  // descent window

const balloonGroup = new THREE.Group();
scene.add(balloonGroup);

// Sphere with a top-light/bottom-dark vertex gradient for roundness.
const sphereGeo = new THREE.SphereGeometry(BALLOON_R, 56, 56);
const spos = sphereGeo.attributes.position;
const scol = new Float32Array(spos.count*3);
for (let i=0;i<spos.count;i++){
  const yN = spos.getY(i)/BALLOON_R; // -1..1
  const g = 0.72 + 0.42*(yN*0.5+0.5);
  scol[i*3]=g; scol[i*3+1]=g; scol[i*3+2]=g;
}
sphereGeo.setAttribute('color', new THREE.BufferAttribute(scol,3));
const sphereMat = new THREE.MeshStandardMaterial({
  color: 0xE23B3B, vertexColors: true, roughness: 0.32, metalness: 0.0
});
const sphere = new THREE.Mesh(sphereGeo, sphereMat);
sphere.scale.set(1, BALLOON_SY, 1);
sphere.castShadow = true;
sphere.receiveShadow = true;
balloonGroup.add(sphere);

// Knot at the bottom.
const knotMat = new THREE.MeshStandardMaterial({ color: 0xC22F2F, roughness: 0.5, metalness: 0.0 });
const knot = new THREE.Mesh(new THREE.ConeGeometry(0.13, 0.22, 20), knotMat);
knot.position.set(0, -(BALLOON_R*BALLOON_SY) - 0.02, 0);
knot.rotation.x = Math.PI;
knot.castShadow = true;
balloonGroup.add(knot);

// String (rebuilt deterministically each seek).
const stringMat = new THREE.MeshStandardMaterial({ color: 0x4a3320, roughness: 0.85, metalness: 0.0, transparent: true, opacity: 1 });
const stringMesh = new THREE.Mesh(new THREE.BufferGeometry(), stringMat);
stringMesh.castShadow = true;
scene.add(stringMesh);
const _kw = new THREE.Vector3();

// Soft grounding blob that darkens as the balloon approaches the beach.
const blobGeo = new THREE.CircleGeometry(1.3, 40);
blobGeo.rotateX(-Math.PI/2);
const blobMat = new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.0, depthWrite: false });
const blob = new THREE.Mesh(blobGeo, blobMat);
blob.position.y = 0.02;
scene.add(blob);

// ---- Balloon pose (pure function of t) ----
function balloonY(t){
  if (t <= T0) return START_Y;
  if (t >= T1){
    const s = t - T1;
    return REST_Y + Math.sin(s*9.5) * Math.exp(-s*6.0) * 0.045;
  }
  return START_Y + (REST_Y - START_Y) * easeOutCubic((t-T0)/(T1-T0));
}
function balloonSway(t){
  const fall = clamp01((t-T0)/(T1-T0));
  const amp = 0.34 * (1 - fall);
  return { x: Math.sin(t*0.7)*amp, z: Math.cos(t*0.5)*amp*0.6, amp };
}

function buildString(t){
  balloonGroup.updateMatrixWorld(true);
  knot.getWorldPosition(_kw);
  const S = 2.1;
  const endY = Math.max(_kw.y - S, 0.04);
  const dx = Math.sin(t*0.8)*0.30;
  const dz = Math.cos(t*0.6)*0.22;
  const P0 = _kw.clone();
  const P2 = new THREE.Vector3(_kw.x + dx, endY, _kw.z + dz);
  const P1 = new THREE.Vector3(_kw.x + dx*0.4, (_kw.y+endY)/2 - 0.12, _kw.z + dz*0.4);
  const curve = new THREE.QuadraticBezierCurve3(P0, P1, P2);
  const geo = new THREE.TubeGeometry(curve, 24, 0.026, 6, false);
  if (stringMesh.geometry) stringMesh.geometry.dispose();
  stringMesh.geometry = geo;
  // Fade the string out as the balloon settles onto the sand.
  const landed = clamp01((t - T1) / 0.6);
  stringMat.opacity = 1 - landed;
  stringMesh.visible = stringMat.opacity > 0.02;
}

// ---- Camera path (pure function of t) ----
const camPosA = new THREE.Vector3(-6.4, 4.3, 9.4);
const camPosB = new THREE.Vector3(-3.7, 2.2, 6.7);
const camTgtA = new THREE.Vector3(0.0, 4.7, 0.0);
const camTgtB = new THREE.Vector3(0.0, 0.95, 0.0);
function updateCamera(t){
  const p = smooth((t - 0.25) / (DUR - 0.7));
  camera.position.lerpVectors(camPosA, camPosB, p);
  _tgt.lerpVectors(camTgtA, camTgtB, p);
  camera.lookAt(_tgt);
  camera.updateMatrixWorld();
}

// ---- Apply state at exact time t ----
function apply(t){
  const cy = balloonY(t);
  const sw = balloonSway(t);
  balloonGroup.position.set(sw.x, cy, sw.z);
  balloonGroup.rotation.z = Math.sin(t*0.7) * 0.09 * (1-clamp01((t-T0)/(T1-T0)));
  balloonGroup.rotation.x = Math.cos(t*0.5) * 0.06 * (1-clamp01((t-T0)/(T1-T0)));

  buildString(t);

  // Grounding blob: darkens + shrinks as balloon approaches.
  const bottomH = Math.max(0, cy - BALLOON_R*BALLOON_SY);
  const near = clamp01(1 - bottomH / START_Y);
  blobMat.opacity = 0.06 + 0.42 * near * near;
  const bs = 0.8 + 0.7 * (1 - near);
  blob.scale.set(bs, 1, bs);
  blob.position.x = sw.x + 0.6;
  blob.position.z = sw.z - 0.5;

  updateCamera(t);
}

let lastT = 0;
function seek(t){
  lastT = t;
  apply(t);
  renderer.render(scene, camera);
}
let raf = null;
function pause(){ if (raf){ cancelAnimationFrame(raf); raf = null; } }

window.reconstruction = {
  pause,
  seek,
  getCameraState(){
    return {
      position: camera.position.toArray(),
      quaternion: camera.quaternion.toArray(),
      fov: camera.fov
    };
  }
};

seek(0);
