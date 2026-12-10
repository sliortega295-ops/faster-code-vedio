import * as THREE from "../vendor/three.module.js";

const W = 960, H = 544, FPS = 24, FRAMES = 124;
const DURATION = (FRAMES - 1) / FPS; // 5.083...

// ---- Renderer / scene -----------------------------------------------------
const renderer = new THREE.WebGLRenderer({ antialias: true, canvas: document.querySelector("canvas") });
renderer.setSize(W, H, false);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.setClearColor(0x8fb4d9, 1);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x8fb4d9);
scene.fog = new THREE.Fog(0x8fb4d9, 70, 160);

const camera = new THREE.PerspectiveCamera(42, W / H, 0.1, 500);
camera.position.set(0, 9.5, 27);
camera.lookAt(0, 3.2, 0);

// ---- Lights ---------------------------------------------------------------
const hemi = new THREE.HemisphereLight(0xcfe6ff, 0x4a3a24, 0.55);
scene.add(hemi);

const sun = new THREE.DirectionalLight(0xfff2d8, 1.35);
sun.position.set(-28, 40, 24);
sun.castShadow = true;
sun.shadow.mapSize.set(1024, 1024);
sun.shadow.camera.near = 1;
sun.shadow.camera.far = 140;
sun.shadow.camera.left = -60;
sun.shadow.camera.right = 60;
sun.shadow.camera.top = 40;
sun.shadow.camera.bottom = -20;
sun.shadow.bias = -0.0006;
scene.add(sun);

// ---- Field / soil ---------------------------------------------------------
const soilMat = new THREE.MeshStandardMaterial({ color: 0x6b4a2b, roughness: 1.0, metalness: 0.0 });
const ground = new THREE.Mesh(new THREE.PlaneGeometry(220, 140), soilMat);
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(ground);

// Subtle furrow strips running along Z (field rows).
const furrowMat = new THREE.MeshStandardMaterial({ color: 0x5a3d22, roughness: 1.0 });
const stripMat = new THREE.MeshStandardMaterial({ color: 0x7d5a34, roughness: 1.0 });
for (let i = -11; i <= 11; i++) {
  const z = i * 6.5;
  const strip = new THREE.Mesh(new THREE.BoxGeometry(220, 0.02, 0.5), i % 2 ? furrowMat : stripMat);
  strip.position.set(0, 0.01, z);
  strip.receiveShadow = true;
  scene.add(strip);
}

// A distant tree line band for depth (procedural low boxes).
const treeMat = new THREE.MeshStandardMaterial({ color: 0x3f6b34, roughness: 1.0 });
for (let i = -9; i <= 9; i++) {
  const h = 5 + ((i * 37) % 5);
  const tree = new THREE.Mesh(new THREE.ConeGeometry(2.2, h, 8), treeMat);
  tree.position.set(i * 8, h / 2 - 0.2, -52);
  tree.castShadow = true;
  scene.add(tree);
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.4, 1.4, 6),
    new THREE.MeshStandardMaterial({ color: 0x4a3320, roughness: 1 }));
  trunk.position.set(i * 8, 0.5, -52);
  scene.add(trunk);
}

// ---- Tractor --------------------------------------------------------------
const tractor = new THREE.Group();

const bodyRed = new THREE.MeshStandardMaterial({ color: 0xc0392b, roughness: 0.55, metalness: 0.15 });
const bodyDark = new THREE.MeshStandardMaterial({ color: 0x8a2b20, roughness: 0.6, metalness: 0.1 });
const cabGlass = new THREE.MeshStandardMaterial({ color: 0x9fd3e8, roughness: 0.25, metalness: 0.1, transparent: true, opacity: 0.85 });
const wheelMat = new THREE.MeshStandardMaterial({ color: 0x222222, roughness: 0.9 });
const rimMat = new THREE.MeshStandardMaterial({ color: 0xd8c48a, roughness: 0.4, metalness: 0.5 });

function box(w, h, d, mat, x, y, z) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.position.set(x, y, z);
  m.castShadow = true;
  m.receiveShadow = true;
  tractor.add(m);
  return m;
}

// Chassis / main body (front is -X)
box(5.0, 2.0, 3.4, bodyRed, -0.6, 2.4, 0);       // hood
box(2.6, 1.2, 3.6, bodyDark, -2.6, 1.9, 0);      // front nose
box(4.0, 0.6, 3.8, bodyDark, 1.6, 1.5, 0);       // frame
// Cab (rear, +X)
box(2.8, 2.6, 3.6, bodyRed, 2.2, 4.2, 0);
box(2.6, 1.7, 3.4, cabGlass, 2.2, 4.35, 0);      // glass
box(0.2, 2.6, 3.8, bodyRed, 0.8, 4.2, 0);        // cab front pillar
box(3.0, 0.3, 3.8, bodyDark, 2.2, 5.55, 0);      // roof
// Exhaust pipe on hood
const exhaust = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.16, 1.6, 10), rimMat);
exhaust.position.set(-1.4, 4.0, -1.1);
exhaust.castShadow = true;
tractor.add(exhaust);
// Front grille
box(0.3, 1.0, 2.8, bodyDark, -3.95, 1.9, 0);

// Wheels: rear big (radius 2.6), front small (radius 1.5). Front is -X.
function makeWheel(radius, width, x, z) {
  const g = new THREE.Group();
  const tire = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, width, 28), wheelMat);
  tire.rotation.x = Math.PI / 2; // axis along Z
  tire.castShadow = true;
  g.add(tire);
  const rim = new THREE.Mesh(new THREE.CylinderGeometry(radius * 0.42, radius * 0.42, width + 0.06, 20), rimMat);
  rim.rotation.x = Math.PI / 2;
  g.add(rim);
  // Tread lugs (defined tread) around circumference
  const lugMat = new THREE.MeshStandardMaterial({ color: 0x141414, roughness: 0.95 });
  const lugs = 14;
  for (let i = 0; i < lugs; i++) {
    const a = (i / lugs) * Math.PI * 2;
    const lug = new THREE.Mesh(new THREE.BoxGeometry(width + 0.12, 0.5, 0.5), lugMat);
    lug.position.set(Math.cos(a) * (radius + 0.05), 0, Math.sin(a) * (radius + 0.05));
    lug.rotation.y = -a;
    g.add(lug);
  }
  g.position.set(x, radius, z);
  tractor.add(g);
  return g;
}

const rearL = makeWheel(2.6, 1.4, 1.6, -2.35);
const rearR = makeWheel(2.6, 1.4, 1.6, 2.35);
const frontL = makeWheel(1.5, 0.9, -2.7, -1.95);
const frontR = makeWheel(1.5, 0.9, -2.7, 1.95);

// Lower the whole tractor so wheels rest on ground (rear bottom at y=0).
tractor.position.y = 0;
scene.add(tractor);

// ---- Tire tracks (deterministic, revealed as tractor passes) --------------
// Tractor moves LEFT = -X. Starts right, ends left.
const X_START = 18;
const X_END = -20;
const SPEED = (X_START - X_END) / DURATION;

const trackGroup = new THREE.Group();
scene.add(trackGroup);

const grooveMat = new THREE.MeshStandardMaterial({ color: 0x241609, roughness: 1.0 });
const lipMat = new THREE.MeshStandardMaterial({ color: 0x9c7440, roughness: 0.95 });

function buildTrackRow(tireZ, tireWidth, deep, step) {
  const segs = [];
  const half = tireWidth / 2;
  // groove (recessed dark) + two raised defined lips
  const grooveLen = 1.05;
  const lipH = 0.55;
  for (let x = X_START; x >= X_END; x -= step) {
    const seg = new THREE.Group();
    const groove = new THREE.Mesh(new THREE.BoxGeometry(grooveLen, 0.22, tireWidth + 0.35), grooveMat);
    groove.position.y = -0.02;
    groove.receiveShadow = true;
    seg.add(groove);
    for (const s of [-1, 1]) {
      const lip = new THREE.Mesh(new THREE.BoxGeometry(grooveLen, lipH, 0.16), lipMat);
      lip.position.set(0, lipH / 2 - 0.06, s * (half + 0.12));
      lip.castShadow = true;
      lip.receiveShadow = true;
      seg.add(lip);
    }
    seg.position.set(x, deep, tireZ);
    seg.userData.x = x;
    seg.visible = false;
    trackGroup.add(seg);
    segs.push(seg);
  }
  return segs;
}

const rearTrack = buildTrackRow(-2.35, 1.7, 0.0, 0.8);   // deep defined rear tracks
const rearTrackR = buildTrackRow(2.35, 1.7, 0.0, 0.8);
const frontTrack = buildTrackRow(-1.95, 1.15, 0.0, 0.95);
const frontTrackR = buildTrackRow(1.95, 1.15, 0.0, 0.95);
const allTracks = [...rearTrack, ...rearTrackR, ...frontTrack, ...frontTrackR];

// ---- Time control ---------------------------------------------------------
const REAR_R = 2.6, FRONT_R = 1.5;

function tractorX(t) {
  return X_START - SPEED * t;
}

function applyState(t) {
  const x = tractorX(t);
  tractor.position.x = x;

  // Reveal tracks the tractor has already passed (region to the RIGHT, x > tractorX).
  for (const seg of allTracks) {
    seg.visible = (seg.userData.x >= x) && (seg.userData.x <= X_START + 0.001);
  }

  // Spin wheels: distance traveled / radius. Moving -X => positive rotation about Z.
  const dist = SPEED * t;
  rearL.rotation.z = dist / REAR_R;
  rearR.rotation.z = dist / REAR_R;
  frontL.rotation.z = dist / FRONT_R;
  frontR.rotation.z = dist / FRONT_R;

  // Gentle deterministic follow so the tractor stays composed.
  const fx = x * 0.55;
  camera.position.set(fx, 8.0, 22.5);
  camera.lookAt(fx, 3.4, 0);
  renderer.render(scene, camera);
}

let paused = false;
window.reconstruction = {
  pause() { paused = true; },
  seek(t) {
    const clamped = Math.max(0, Math.min(DURATION, t));
    applyState(clamped);
  },
  getCameraState() {
    return {
      position: [camera.position.x, camera.position.y, camera.position.z],
      quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w],
      fov: camera.fov,
    };
  },
};

// Render initial frame.
applyState(0);
