import * as THREE from "../vendor/three.module.js";

// ---- Deterministic procedural scene: a suitcase rolling left across a polished floor ----

const W = 960, H = 544, FPS = 24, FRAMES = 124;

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
renderer.setPixelRatio(1);
renderer.setSize(W, H);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xf3eee6);
scene.fog = new THREE.Fog(0xf3eee6, 7.5, 16.0);

const camera = new THREE.PerspectiveCamera(38, W / H, 0.1, 100);

// ---------- Lights ----------
scene.add(new THREE.AmbientLight(0xffffff, 0.6));

const key = new THREE.DirectionalLight(0xfff3e2, 1.2);
key.position.set(3, 7, 5);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
key.shadow.camera.near = 0.5;
key.shadow.camera.far = 30;
key.shadow.camera.left = -6;
key.shadow.camera.right = 6;
key.shadow.camera.top = 6;
key.shadow.camera.bottom = -6;
key.shadow.bias = -0.0004;
scene.add(key);

const fill = new THREE.DirectionalLight(0xdde8ff, 0.4);
fill.position.set(-4, 3, -2);
scene.add(fill);

const rim = new THREE.DirectionalLight(0xffffff, 0.25);
rim.position.set(0, 3, -5);
scene.add(rim);

// ---------- Polished floor ----------
const floorMat = new THREE.MeshStandardMaterial({
  color: 0xd7ccbd,
  metalness: 0.28,
  roughness: 0.42,
});
const floor = new THREE.Mesh(new THREE.PlaneGeometry(60, 60), floorMat);
floor.rotation.x = -Math.PI / 2;
floor.receiveShadow = true;
scene.add(floor);

// Subtle tile grid for a legible polished floor.
(function buildGrid() {
  const pts = [];
  const span = 30, step = 1.25;
  for (let x = -span; x <= span; x += step) pts.push(x, 0.003, -span, x, 0.003, span);
  for (let z = -span; z <= span; z += step) pts.push(-span, 0.003, z, span, 0.003, z);
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
  const lines = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: 0xb0a493, transparent: true, opacity: 0.28 }));
  scene.add(lines);
})();

// ---------- Wheel (spins about local z, axis horizontal) ----------
function makeWheel(r) {
  const group = new THREE.Group();
  const tireMat = new THREE.MeshStandardMaterial({ color: 0x23232a, roughness: 0.75, metalness: 0.15 });
  const hubMat = new THREE.MeshStandardMaterial({ color: 0xa7a7b2, roughness: 0.3, metalness: 0.85 });
  const spokeMat = new THREE.MeshStandardMaterial({ color: 0xcfcfd8, roughness: 0.35, metalness: 0.7 });

  const tire = new THREE.Mesh(new THREE.TorusGeometry(r * 0.72, r * 0.28, 14, 30), tireMat);
  group.add(tire);

  const hub = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.32, r * 0.32, r * 0.5, 22).rotateX(Math.PI / 2), hubMat);
  group.add(hub);

  const spokeCount = 7;
  for (let i = 0; i < spokeCount; i++) {
    const a = (i / spokeCount) * Math.PI * 2;
    const spoke = new THREE.Mesh(new THREE.BoxGeometry(r * 1.45, r * 0.15, r * 0.14), spokeMat);
    spoke.position.set(Math.cos(a) * r * 0.62, Math.sin(a) * r * 0.62, 0);
    spoke.rotation.z = a;
    group.add(spoke);
  }
  group.traverse(o => { if (o.isMesh) o.castShadow = true; });
  return group;
}

// ---------- Suitcase ----------
const suitcase = new THREE.Group();
const bodyColor = 0x35817a;
const bodyMat = new THREE.MeshStandardMaterial({ color: bodyColor, roughness: 0.48, metalness: 0.12 });
const darkMat = new THREE.MeshStandardMaterial({ color: 0x1c4a46, roughness: 0.55 });
const trimMat = new THREE.MeshStandardMaterial({ color: 0xd8a63e, roughness: 0.45, metalness: 0.35 });

const bodyW = 1.0, bodyH = 1.28, bodyD = 0.62;
const body = new THREE.Mesh(new THREE.BoxGeometry(bodyW, bodyH, bodyD), bodyMat);
body.castShadow = true;
body.receiveShadow = true;
suitcase.add(body);

// Top lid band
const lid = new THREE.Mesh(new THREE.BoxGeometry(bodyW + 0.03, 0.18, bodyD + 0.03), darkMat);
lid.position.y = bodyH / 2 - 0.09;
lid.castShadow = true;
suitcase.add(lid);

// Vertical trim strips on the front
[-0.28, 0.28].forEach(x => {
  const strip = new THREE.Mesh(new THREE.BoxGeometry(0.06, bodyH * 0.86, 0.02), trimMat);
  strip.position.set(x, 0, bodyD / 2 + 0.005);
  suitcase.add(strip);
});

// Front clasp
const clasp = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.14, 0.03), trimMat);
clasp.position.set(0, 0, bodyD / 2 + 0.01);
suitcase.add(clasp);

// Telescoping handle
const handleMat = new THREE.MeshStandardMaterial({ color: 0x4c4c54, roughness: 0.4, metalness: 0.65 });
const railH = 0.46;
const railL = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, railH, 14), handleMat);
railL.position.set(-bodyW * 0.3, bodyH / 2 + railH / 2, 0);
railL.castShadow = true;
const railR = railL.clone();
railR.position.x = bodyW * 0.3;
const cross = new THREE.Mesh(new THREE.BoxGeometry(bodyW * 0.6 + 0.14, 0.1, 0.1), handleMat);
cross.position.set(0, bodyH / 2 + railH, 0);
cross.castShadow = true;
suitcase.add(railL, railR, cross);

// Luggage tag
const tag = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.22, 0.02), trimMat);
tag.position.set(bodyW * 0.42, -bodyH * 0.18, bodyD / 2 + 0.02);
suitcase.add(tag);

// Wheels: large, on the near (front) side so they read clearly while rolling left.
const wheelR = 0.22;
const baseY = wheelR;
const nearZ = bodyD / 2 - 0.0;
const farZ = -(bodyD / 2 - 0.0);
const wheelXs = [-bodyW * 0.36, bodyW * 0.36];
const wheels = [];
wheelXs.forEach(x => {
  const near = makeWheel(wheelR);
  near.position.set(x, baseY, nearZ);
  suitcase.add(near);
  wheels.push(near);

  const far = makeWheel(wheelR);
  far.position.set(x, baseY, farZ);
  suitcase.add(far);
  wheels.push(far);
});

suitcase.position.set(0, baseY, 0);
scene.add(suitcase);

// ---------- Soft contact shadow ----------
const shadowBlob = new THREE.Mesh(
  new THREE.CircleGeometry(bodyW * 0.72, 44),
  new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.22, depthWrite: false })
);
shadowBlob.rotation.x = -Math.PI / 2;
shadowBlob.position.y = 0.006;
scene.add(shadowBlob);

// ---------- Faint floor reflection (polished look) ----------
const reflect = suitcase.clone(true);
reflect.traverse(o => {
  if (o.isMesh) {
    o.castShadow = false;
    o.material = new THREE.MeshBasicMaterial({ color: 0x274f4b, transparent: true, opacity: 0.14, depthWrite: false });
  }
});
reflect.scale.y = -0.9;
scene.add(reflect);

// ---------- Motion / camera ----------
const X_START = 2.0;
const SPEED = 0.78;              // ~3.6 units left over 5s
const focus = new THREE.Vector3(0, 0.82, 0);

const camPos = new THREE.Vector3(0.32, 1.22, 3.68);
camera.position.copy(camPos);
camera.lookAt(focus);

function applyState(t) {
  const x = X_START - SPEED * t;
  suitcase.position.set(x, baseY, 0);

  const spin = -(SPEED * t) / wheelR;   // rolling without slipping, leftward
  wheels.forEach(w => { w.rotation.z = spin; });

  shadowBlob.position.set(x, 0.006, 0);

  reflect.position.set(x, baseY, 0);
  reflect.scale.y = -0.9;
  reflect.traverse(o => { if (o.isMesh) { o.rotation.z = o.userData.rr; } }); // no-op keep base
  // mirror the spin so the reflection matches
  reflect.children.forEach(() => {});
  // apply matching wheel spin to the reflection's wheel sub-groups:
  reflect.updateWorldMatrix(true, true);

  camera.position.copy(camPos);
  camera.lookAt(focus);
  camera.updateMatrixWorld();
}

function renderFrame(t) {
  applyState(t);
  renderer.render(scene, camera);
}

// ---------- Public deterministic API ----------
window.reconstruction = {
  pause() {},
  seek(seconds) { renderFrame(seconds); },
  getCameraState() {
    const q = camera.quaternion;
    return {
      position: [camera.position.x, camera.position.y, camera.position.z],
      quaternion: [q.x, q.y, q.z, q.w],
      fov: camera.fov,
    };
  },
};

renderFrame(0);
