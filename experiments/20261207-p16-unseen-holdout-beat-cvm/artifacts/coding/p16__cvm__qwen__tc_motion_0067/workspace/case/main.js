import * as THREE from '../vendor/three.module.js';

const WIDTH = 960;
const HEIGHT = 544;
const DURATION = 5.0;

// Renderer
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(WIDTH, HEIGHT);
renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);

// Scene
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xBFB5A6);
scene.fog = new THREE.Fog(0xBFB5A6, 8, 18);

// Camera
const camera = new THREE.PerspectiveCamera(35, WIDTH / HEIGHT, 0.1, 100);
camera.position.set(0.7, 0.5, 1.15);
camera.lookAt(0, 0.16, 0);

// --- Table ---
const TABLE_Y = 0.15; // top surface height
const tableTop = new THREE.Mesh(
  new THREE.BoxGeometry(4.5, 0.10, 2.0),
  new THREE.MeshStandardMaterial({ color: 0x8B6914, roughness: 0.6, metalness: 0.05 })
);
tableTop.position.set(0, TABLE_Y - 0.05, 0);
tableTop.castShadow = true;
tableTop.receiveShadow = true;
scene.add(tableTop);

// Table legs
const legGeo = new THREE.BoxGeometry(0.08, 1.0, 0.08);
const legMat = new THREE.MeshStandardMaterial({ color: 0x6B4E2A, roughness: 0.8 });
[[-2.0, -0.85], [2.0, -0.85], [-2.0, 0.85], [2.0, 0.85]].forEach(([x, z]) => {
  const leg = new THREE.Mesh(legGeo, legMat);
  leg.position.set(x, TABLE_Y - 0.10 - 0.50, z);
  leg.castShadow = true;
  scene.add(leg);
});

// Floor
const floor = new THREE.Mesh(
  new THREE.PlaneGeometry(16, 12),
  new THREE.MeshStandardMaterial({ color: 0x5A4A3A, roughness: 0.95 })
);
floor.rotation.x = -Math.PI / 2;
floor.position.y = TABLE_Y - 0.10 - 1.0;
floor.receiveShadow = true;
scene.add(floor);

// --- Egg ---
const RX = 0.13; // equatorial radius
const RY = 0.21; // half-height along long axis

function createEggGeometry() {
  const points = [];
  const n = 48;
  for (let i = 0; i <= n; i++) {
    const t = (i / n) * Math.PI;
    const asym = 1.0 - 0.35 * Math.cos(t); // wider at blunt end (bottom)
    const x = Math.max(RX * Math.sin(t) * asym, 0.002);
    const y = RY * Math.cos(t);
    points.push(new THREE.Vector2(x, y));
  }
  return new THREE.LatheGeometry(points, 48);
}

const eggGeo = createEggGeometry();
const eggMat = new THREE.MeshStandardMaterial({
  color: 0xFFF5E0,
  roughness: 0.18,
  metalness: 0.02
});
const egg = new THREE.Mesh(eggGeo, eggMat);
egg.castShadow = true;
scene.add(egg);

// Rotation marker (small red dot on egg surface)
const dotGeo = new THREE.SphereGeometry(0.022, 12, 12);
const dotMat = new THREE.MeshStandardMaterial({ color: 0xCC2222, roughness: 0.3 });
const dot = new THREE.Mesh(dotGeo, dotMat);
dot.position.set(0, RX * 1.0, 0);
egg.add(dot);

// --- Lighting ---
const ambient = new THREE.AmbientLight(0xFFF8F0, 0.5);
scene.add(ambient);

const key = new THREE.DirectionalLight(0xFFF0D0, 1.1);
key.position.set(3, 5, 2);
key.castShadow = true;
key.shadow.mapSize.set(1024, 1024);
key.shadow.camera.near = 0.5;
key.shadow.camera.far = 15;
key.shadow.camera.left = -3;
key.shadow.camera.right = 3;
key.shadow.camera.top = 3;
key.shadow.camera.bottom = -3;
key.shadow.bias = -0.001;
scene.add(key);

const fill = new THREE.DirectionalLight(0xD0E0FF, 0.35);
fill.position.set(-2, 2, -1);
scene.add(fill);

const rim = new THREE.DirectionalLight(0xFFFFFF, 0.15);
rim.position.set(0, 1, -3);
scene.add(rim);

// --- Animation ---
const X_START = -0.95;
const X_END = 0.95;
const EGG_Y = TABLE_Y + RX;
const ROLL_R = RX;

const baseQuat = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -Math.PI / 2);
const rollAxis = new THREE.Vector3(0, 0, 1);
const rollQuat = new THREE.Quaternion();

function seek(t) {
  const ct = Math.max(0, Math.min(DURATION, t));
  const progress = ct / DURATION;
  const x = X_START + (X_END - X_START) * progress;

  egg.position.set(x, EGG_Y, 0);

  const dist = x - X_START;
  const rollAngle = dist / ROLL_R;
  rollQuat.setFromAxisAngle(rollAxis, rollAngle);
  egg.quaternion.copy(rollQuat).multiply(baseQuat);

  renderer.render(scene, camera);
}

function pause() {}

window.reconstruction = {
  pause,
  seek,
  getCameraState: () => ({
    position: [camera.position.x, camera.position.y, camera.position.z],
    quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w],
    fov: camera.fov
  })
};

seek(0);
