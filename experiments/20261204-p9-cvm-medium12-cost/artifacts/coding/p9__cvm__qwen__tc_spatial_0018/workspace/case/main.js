import * as THREE from '../vendor/three.module.js';

// ---- Target constants ----
const W = 960, H = 544, FPS = 24, FRAMES = 124;
const MAXT = (FRAMES - 1) / FPS;            // 5.125

// ---- Motion model (pure functions of t) ----
const WALK = 0.7;                            // forward speed (units/s)
const OMEGA = 2 * Math.PI * 1.15;            // walk angular frequency
const DOG_START = 1.0, TOD_START = 1.9;      // toddler to the RIGHT of the dog
const DOG_Z = 0.10, TOD_Z = 0.08;
const dogX = t => DOG_START - WALK * t;
const todX = t => TOD_START - WALK * t;

// ---- Renderer / scene / camera ----
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(1);
renderer.setSize(W, H);
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);
renderer.domElement.style.display = 'block';

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x9fd3ef);
scene.fog = new THREE.Fog(0x9fd3ef, 8.5, 26.0);

const camera = new THREE.PerspectiveCamera(40, W / H, 0.1, 100);

// ---- Lights ----
const hemi = new THREE.HemisphereLight(0xcfe8ff, 0x6f9e52, 0.75);
scene.add(hemi);
const sun = new THREE.DirectionalLight(0xfff2d6, 1.25);
sun.position.set(4, 7, 5);
scene.add(sun);
scene.add(new THREE.AmbientLight(0xffffff, 0.32));

// ---- Ground + path ----
const ground = new THREE.Mesh(
  new THREE.PlaneGeometry(70, 70),
  new THREE.MeshStandardMaterial({ color: 0x74ad49, roughness: 1.0 })
);
ground.rotation.x = -Math.PI / 2;
scene.add(ground);

const path = new THREE.Mesh(
  new THREE.PlaneGeometry(70, 1.5),
  new THREE.MeshStandardMaterial({ color: 0xcdb083, roughness: 1.0 })
);
path.rotation.x = -Math.PI / 2;
path.position.set(0, 0.012, 0);
scene.add(path);

// ---- Trees and bushes (deterministic placement) ----
function makeTree(x, z, s) {
  const g = new THREE.Group();
  const trunkMat = new THREE.MeshStandardMaterial({ color: 0x8a5a30, roughness: 1.0 });
  const leafMat = new THREE.MeshStandardMaterial({ color: 0x4f9a3f, roughness: 1.0 });
  const leafMat2 = new THREE.MeshStandardMaterial({ color: 0x5aa848, roughness: 1.0 });
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.12 * s, 0.17 * s, 1.2 * s, 8), trunkMat);
  trunk.position.y = 0.6 * s;
  g.add(trunk);
  const c1 = new THREE.Mesh(new THREE.SphereGeometry(0.52 * s, 14, 12), leafMat);
  c1.position.set(0, 1.25 * s, 0); g.add(c1);
  const c2 = new THREE.Mesh(new THREE.SphereGeometry(0.34 * s, 12, 10), leafMat2);
  c2.position.set(0.28 * s, 1.5 * s, 0.05 * s); g.add(c2);
  const c3 = new THREE.Mesh(new THREE.SphereGeometry(0.3 * s, 12, 10), leafMat2);
  c3.position.set(-0.26 * s, 1.45 * s, -0.05 * s); g.add(c3);
  g.position.set(x, 0, z);
  scene.add(g);
}
function makeBush(x, z, s) {
  const g = new THREE.Group();
  const m = new THREE.MeshStandardMaterial({ color: 0x57a045, roughness: 1.0 });
  const b = new THREE.Mesh(new THREE.SphereGeometry(0.42 * s, 12, 10), m);
  b.scale.y = 0.7; b.position.y = 0.3 * s;
  g.add(b);
  const b2 = new THREE.Mesh(new THREE.SphereGeometry(0.28 * s, 10, 8), m);
  b2.position.set(0.3 * s, 0.26 * s, 0.1 * s); g.add(b2);
  g.position.set(x, 0, z);
  scene.add(g);
}
const TREES = [[-6,-5,1.3],[-3,-8,1.6],[-1,-6,1.2],[2,-9,1.8],[4,-5,1.4],[6,-7,1.5],[-4.5,-4,1.0],[1,-3.6,0.95]];
for (const [x, z, s] of TREES) makeTree(x, z, s);
const BUSHES = [[-2.2,-1.9,0.6],[3,-2.1,0.65],[-5,-2.2,0.55],[5.2,-2.0,0.55],[-0.2,-2.3,0.5],[-7,-3,0.5],[7,-3,0.5]];
for (const [x, z, s] of BUSHES) makeBush(x, z, s);
// near foreground bushes (in front of the path, z>0) for a layered depth cue
for (const [x, z, s] of [[-1.5, 1.5, 0.55], [3.4, 1.6, 0.5]]) makeBush(x, z, s);

// ---- Shared limb builder ----
function makeLeg(mat, footMat, length, radius, footSize) {
  const g = new THREE.Group();
  const m = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius * 0.72, length, 10), mat);
  m.position.y = -length / 2;
  g.add(m);
  const foot = new THREE.Mesh(new THREE.BoxGeometry(footSize * 2.0, radius * 1.1, footSize * 1.7), footMat || mat);
  foot.position.set(-footSize, -length + 0.01, 0);
  g.add(foot);
  return g;
}
function makeArm(mat, handMat, length, radius) {
  const g = new THREE.Group();
  const m = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius * 0.7, length, 10), mat);
  m.position.y = -length / 2;
  g.add(m);
  const hand = new THREE.Mesh(new THREE.SphereGeometry(radius * 1.5, 10, 8), handMat || mat);
  hand.position.y = -length;
  g.add(hand);
  return g;
}
function makeShadow(r, y = 0.02) {
  const m = new THREE.Mesh(
    new THREE.CircleGeometry(r, 24),
    new THREE.MeshBasicMaterial({ color: 0x16200f, transparent: true, opacity: 0.32, depthWrite: false })
  );
  m.rotation.x = -Math.PI / 2;
  m.position.y = y;
  return m;
}

// ---- DOG ----
const dog = new THREE.Group();
const dogJ = {};
{
  const fur = new THREE.MeshStandardMaterial({ color: 0xb5834f, roughness: 0.9 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x6b4a2a, roughness: 0.9 });
  const nose = new THREE.MeshStandardMaterial({ color: 0x2a2018, roughness: 0.6 });
  const collar = new THREE.MeshStandardMaterial({ color: 0x2f6fd6, roughness: 0.5 });

  const body = new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.28, 0.24), fur);
  body.position.set(0.02, 0.36, 0);
  dog.add(body);

  const head = new THREE.Group();
  head.position.set(-0.4, 0.46, 0);
  const skull = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.18, 0.18), fur); head.add(skull);
  const snout = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.1, 0.12), fur); snout.position.set(-0.16, 0, 0); head.add(snout);
  const nos = new THREE.Mesh(new THREE.SphereGeometry(0.035, 8, 8), nose); nos.position.set(-0.245, 0, 0); head.add(nos);
  const earL = new THREE.Mesh(new THREE.ConeGeometry(0.05, 0.12, 8), dark); earL.position.set(0.02, 0.12, 0.07); earL.rotation.z = 0.3; head.add(earL);
  const earR = earL.clone(); earR.position.z = -0.07; head.add(earR);
  const eyeL = new THREE.Mesh(new THREE.SphereGeometry(0.02, 8, 8), nose); eyeL.position.set(-0.13, 0.05, 0.095); head.add(eyeL);
  const eyeR = eyeL.clone(); eyeR.position.z = -0.095; head.add(eyeR);
  const coll = new THREE.Mesh(new THREE.TorusGeometry(0.09, 0.02, 8, 16), collar); coll.rotation.y = Math.PI / 2; coll.position.set(0.12, 0.02, 0); head.add(coll);
  dog.add(head);
  dogJ.head = head;

  const tail = new THREE.Group();
  tail.position.set(0.42, 0.42, 0);
  const tailM = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.05, 0.24, 8), fur);
  tailM.position.set(0.06, 0.1, 0); tailM.rotation.z = -0.6; tail.add(tailM);
  dog.add(tail);
  dogJ.tail = tail;

  // trot: diagonal pairs in phase
  const legDefs = [
    { x: -0.28, z: 0.12, base: 0 },          // front-left
    { x: -0.28, z: -0.12, base: Math.PI },   // front-right
    { x: 0.28, z: 0.12, base: Math.PI },     // back-left
    { x: 0.28, z: -0.12, base: 0 },          // back-right
  ];
  dogJ.legs = [];
  for (const d of legDefs) {
    const leg = makeLeg(fur, dark, 0.30, 0.045, 0.04);
    leg.position.set(d.x, 0.30, d.z);
    dog.add(leg);
    dogJ.legs.push({ g: leg, base: d.base });
  }
  dog.add(makeShadow(0.36));
  scene.add(dog);
}

// ---- TODDLER ----
const toddler = new THREE.Group();
const todJ = {};
{
  const shirt = new THREE.MeshStandardMaterial({ color: 0xd94f4f, roughness: 0.8 });
  const pants = new THREE.MeshStandardMaterial({ color: 0x3a5a9a, roughness: 0.8 });
  const skin = new THREE.MeshStandardMaterial({ color: 0xf0c39a, roughness: 0.7 });
  const hair = new THREE.MeshStandardMaterial({ color: 0x5a3a22, roughness: 0.9 });
  const shoe = new THREE.MeshStandardMaterial({ color: 0x2f2f3a, roughness: 0.6 });

  const torso = new THREE.Mesh(new THREE.BoxGeometry(0.24, 0.34, 0.16), shirt);
  torso.position.set(0, 0.63, 0);
  toddler.add(torso);

  const head = new THREE.Group();
  head.position.set(0, 0.92, 0);
  const skull = new THREE.Mesh(new THREE.SphereGeometry(0.13, 16, 14), skin); head.add(skull);
  const hairCap = new THREE.Mesh(new THREE.SphereGeometry(0.138, 16, 12, 0, Math.PI * 2, 0, Math.PI / 2), hair);
  hairCap.position.y = 0.01; head.add(hairCap);
  const noseL = new THREE.Mesh(new THREE.SphereGeometry(0.018, 8, 8), skin); noseL.position.set(-0.13, -0.01, 0); head.add(noseL);
  const eyeL = new THREE.Mesh(new THREE.SphereGeometry(0.016, 8, 8), new THREE.MeshStandardMaterial({ color: 0x2a2018 })); eyeL.position.set(-0.12, 0.02, 0.07); head.add(eyeL);
  const eyeR = eyeL.clone(); eyeR.position.z = -0.07; head.add(eyeR);
  toddler.add(head);
  todJ.head = head;

  // legs (opposite phase)
  todJ.legs = [];
  const legL = makeLeg(pants, shoe, 0.46, 0.05, 0.05); legL.position.set(0, 0.46, 0.08); toddler.add(legL); todJ.legs.push({ g: legL, base: 0 });
  const legR = makeLeg(pants, shoe, 0.46, 0.05, 0.05); legR.position.set(0, 0.46, -0.08); toddler.add(legR); todJ.legs.push({ g: legR, base: Math.PI });

  // arms (opposite to same-side leg)
  todJ.arms = [];
  const armL = makeArm(shirt, skin, 0.28, 0.04); armL.position.set(0, 0.78, 0.16); toddler.add(armL); todJ.arms.push({ g: armL, base: Math.PI });
  const armR = makeArm(shirt, skin, 0.28, 0.04); armR.position.set(0, 0.78, -0.16); toddler.add(armR); todJ.arms.push({ g: armR, base: 0 });

  toddler.add(makeShadow(0.30));
  scene.add(toddler);
}

// ---- Per-time update (deterministic, no accumulation) ----
function update(t) {
  const phase = OMEGA * t;

  // Dog
  dog.position.set(dogX(t), 0.03 * Math.sin(2 * phase), DOG_Z);
  for (const l of dogJ.legs) l.g.rotation.z = 0.68 * Math.sin(phase + l.base);
  dogJ.head.rotation.z = 0.13 * Math.sin(phase);
  dogJ.head.rotation.y = 0.0;
  dogJ.tail.rotation.z = 0.35 * Math.sin(t * 9.0);

  // Toddler
  toddler.position.set(todX(t), 0.04 * Math.sin(2 * phase), TOD_Z);
  for (const l of todJ.legs) l.g.rotation.z = 0.62 * Math.sin(phase + l.base);
  for (const a of todJ.arms) a.g.rotation.z = 0.55 * Math.sin(phase + a.base);
  todJ.head.rotation.z = 0.09 * Math.sin(phase);

  // Camera: gentle tracking pan while the pair walks across the frame
  const midX = (dogX(t) + todX(t)) / 2;
  const camX = 0.38 * midX;
  const camY = 1.18 + 0.03 * Math.sin(t * 0.7);
  camera.position.set(camX, camY, 4.3);
  camera.lookAt(camX, 0.92, 0);
}

// ---- Public API ----
function seek(seconds) {
  let t = Number(seconds);
  if (!Number.isFinite(t)) t = 0;
  t = Math.max(0, Math.min(MAXT, t));
  update(t);
  renderer.render(scene, camera);
}

window.reconstruction = {
  pause() {},
  seek,
  getCameraState() {
    return {
      position: camera.position.toArray(),
      quaternion: camera.quaternion.toArray(),
      fov: camera.fov,
    };
  },
};

seek(0);
