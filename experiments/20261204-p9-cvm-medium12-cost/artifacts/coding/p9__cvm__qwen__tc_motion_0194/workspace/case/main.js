import * as THREE from '../vendor/three.module.js';

const WIDTH = 960;
const HEIGHT = 544;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x7EB3D8);

const camera = new THREE.PerspectiveCamera(52, WIDTH / HEIGHT, 0.1, 100);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(WIDTH, HEIGHT);
renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.body.appendChild(renderer.domElement);

// === MATERIALS ===
const craneMat = new THREE.MeshStandardMaterial({ color: 0xE86A10, roughness: 0.35, metalness: 0.5 });
const craneDarkMat = new THREE.MeshStandardMaterial({ color: 0x5A2200, roughness: 0.5, metalness: 0.4 });
const statueMat = new THREE.MeshStandardMaterial({ color: 0xF5ECD8, roughness: 0.25, metalness: 0.05 });
const statueDarkMat = new THREE.MeshStandardMaterial({ color: 0xA08A65, roughness: 0.4, metalness: 0.05 });
const vaseMat = new THREE.MeshStandardMaterial({ color: 0x2060B0, roughness: 0.12, metalness: 0.2 });
const vaseAccentMat = new THREE.MeshStandardMaterial({ color: 0x102E60, roughness: 0.18, metalness: 0.25 });
const pedestalMat = new THREE.MeshStandardMaterial({ color: 0x9A9A9A, roughness: 0.55, metalness: 0.2 });
const pedestalTrim = new THREE.MeshStandardMaterial({ color: 0x606060, roughness: 0.4, metalness: 0.3 });
const groundMat = new THREE.MeshStandardMaterial({ color: 0x5A8848, roughness: 0.9, metalness: 0.0 });
const cableMat = new THREE.MeshStandardMaterial({ color: 0x0A0A0A, roughness: 0.5, metalness: 0.4 });

// === LIGHTS ===
scene.add(new THREE.AmbientLight(0xffffff, 0.5));

const sunLight = new THREE.DirectionalLight(0xFFF2D8, 1.4);
sunLight.position.set(7, 12, 9);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(2048, 2048);
sunLight.shadow.camera.left = -12;
sunLight.shadow.camera.right = 12;
sunLight.shadow.camera.top = 14;
sunLight.shadow.camera.bottom = -2;
sunLight.shadow.camera.near = 1;
sunLight.shadow.camera.far = 30;
scene.add(sunLight);

const fillLight = new THREE.DirectionalLight(0xA0C8FF, 0.35);
fillLight.position.set(-6, 5, -3);
scene.add(fillLight);

// === GROUND ===
const ground = new THREE.Mesh(new THREE.PlaneGeometry(40, 24), groundMat);
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(ground);

// === PEDESTAL (left) ===
const pedX = -4;
const pedestalGroup = new THREE.Group();

const pedBase = new THREE.Mesh(new THREE.BoxGeometry(3.4, 0.5, 3.4), pedestalMat);
pedBase.position.y = 0.25;
pedBase.castShadow = true; pedBase.receiveShadow = true;
pedestalGroup.add(pedBase);

const pedCol = new THREE.Mesh(new THREE.BoxGeometry(2.6, 1.8, 2.6), pedestalMat);
pedCol.position.y = 1.4;
pedCol.castShadow = true; pedCol.receiveShadow = true;
pedestalGroup.add(pedCol);

const pedTop = new THREE.Mesh(new THREE.BoxGeometry(3.0, 0.25, 3.0), pedestalTrim);
pedTop.position.y = 2.43;
pedTop.castShadow = true; pedTop.receiveShadow = true;
pedestalGroup.add(pedTop);

const pedBand = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.12, 2.8), pedestalTrim);
pedBand.position.y = 0.75;
pedestalGroup.add(pedBand);

pedestalGroup.position.set(pedX, 0, 0);
scene.add(pedestalGroup);

// === CRANE (center) ===
const craneZ = -1.8;
const craneGroup = new THREE.Group();

const craneBase = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.7, 2.4), craneDarkMat);
craneBase.position.y = 0.35;
craneBase.castShadow = true;
craneGroup.add(craneBase);

const mast = new THREE.Mesh(new THREE.BoxGeometry(0.8, 8, 0.8), craneMat);
mast.position.y = 4.7;
mast.castShadow = true;
craneGroup.add(mast);

for (let i = 0; i < 4; i++) {
  const brace = new THREE.Mesh(new THREE.BoxGeometry(1.0, 0.15, 1.0), craneDarkMat);
  brace.position.y = 1.5 + i * 1.8;
  craneGroup.add(brace);
}

const boom = new THREE.Mesh(new THREE.BoxGeometry(16, 0.55, 0.55), craneMat);
boom.position.set(0, 8.9, 0);
boom.castShadow = true;
craneGroup.add(boom);

const boomEndL = new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.7, 0.6), craneDarkMat);
boomEndL.position.set(-8, 8.5, 0);
boomEndL.castShadow = true;
craneGroup.add(boomEndL);

const boomEndR = new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.7, 0.6), craneDarkMat);
boomEndR.position.set(8, 8.5, 0);
boomEndR.castShadow = true;
craneGroup.add(boomEndR);

const cw = new THREE.Mesh(new THREE.BoxGeometry(2.0, 1.0, 1.6), craneDarkMat);
cw.position.set(0, 8.2, -0.7);
cw.castShadow = true;
craneGroup.add(cw);

const cab = new THREE.Mesh(new THREE.BoxGeometry(1.3, 1.0, 1.3), craneDarkMat);
cab.position.set(0, 9.7, 0);
cab.castShadow = true;
craneGroup.add(cab);

const beacon = new THREE.Mesh(new THREE.SphereGeometry(0.18, 8, 8),
  new THREE.MeshStandardMaterial({ color: 0xFF4400, emissive: 0xFF2200, emissiveIntensity: 0.6 }));
beacon.position.set(0, 10.4, 0);
craneGroup.add(beacon);

craneGroup.position.set(0, 0, craneZ);
scene.add(craneGroup);

// === STATUE ===
// Start on pedestal, end in front of pedestal (swung forward by crane)
const STATUE_START = { x: pedX, y: 2.55, z: 0 };
const STATUE_END = { x: pedX, y: 0.5, z: 2.5 };

const statueGroup = new THREE.Group();

const sPlinth = new THREE.Mesh(new THREE.CylinderGeometry(0.65, 0.75, 0.25, 16), statueDarkMat);
sPlinth.position.y = 0.125;
sPlinth.castShadow = true;
statueGroup.add(sPlinth);

const sTorso = new THREE.Mesh(new THREE.BoxGeometry(0.65, 1.1, 0.45), statueMat);
sTorso.position.y = 0.8;
sTorso.castShadow = true;
statueGroup.add(sTorso);

const sHead = new THREE.Mesh(new THREE.SphereGeometry(0.32, 16, 14), statueMat);
sHead.position.y = 1.7;
sHead.castShadow = true;
statueGroup.add(sHead);

const sArmL = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.8, 0.18), statueMat);
sArmL.position.set(-0.5, 0.85, 0);
sArmL.rotation.z = 0.1;
sArmL.castShadow = true;
statueGroup.add(sArmL);

const sArmR = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.8, 0.18), statueMat);
sArmR.position.set(0.5, 0.85, 0);
sArmR.rotation.z = -0.1;
sArmR.castShadow = true;
statueGroup.add(sArmR);

const sHoop = new THREE.Mesh(new THREE.TorusGeometry(0.22, 0.05, 8, 16), craneDarkMat);
sHoop.position.y = 2.1;
statueGroup.add(sHoop);

statueGroup.position.set(STATUE_START.x, STATUE_START.y, STATUE_START.z);
scene.add(statueGroup);

// === VASE ===
const VASE_X = 4;
const VASE_START_Y = 0.8;
const VASE_END_Y = 5.5;

const vaseGroup = new THREE.Group();

const vaseProfile = [
  [0.0, 0.0], [0.30, 0.0], [0.36, 0.1], [0.33, 0.25],
  [0.22, 0.55], [0.15, 0.8], [0.13, 1.0], [0.17, 1.2],
  [0.26, 1.4], [0.33, 1.55], [0.30, 1.65], [0.22, 1.75],
  [0.19, 1.8]
];
const vPoints = vaseProfile.map(([x, y]) => new THREE.Vector2(x, y));
const vGeom = new THREE.LatheGeometry(vPoints, 28);
const vMesh = new THREE.Mesh(vGeom, vaseMat);
vMesh.castShadow = true;
vaseGroup.add(vMesh);

const vRim = new THREE.Mesh(new THREE.TorusGeometry(0.2, 0.035, 8, 24), vaseAccentMat);
vRim.position.y = 1.8;
vRim.rotation.x = Math.PI / 2;
vaseGroup.add(vRim);

const vBase = new THREE.Mesh(new THREE.TorusGeometry(0.3, 0.04, 8, 24), vaseAccentMat);
vBase.position.y = 0.02;
vBase.rotation.x = Math.PI / 2;
vaseGroup.add(vBase);

const vHoop = new THREE.Mesh(new THREE.TorusGeometry(0.14, 0.04, 8, 16), craneDarkMat);
vHoop.position.y = 1.95;
vaseGroup.add(vHoop);

vaseGroup.position.set(VASE_X, VASE_START_Y, 0);
scene.add(vaseGroup);

// === PLATFORM for vase ===
const platGroup = new THREE.Group();
const platTop = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.15, 2.2), pedestalTrim);
platTop.position.y = 0.7;
platTop.castShadow = true; platTop.receiveShadow = true;
platGroup.add(platTop);

const platBase = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.1, 2.4), pedestalMat);
platBase.position.y = 0.05;
platBase.castShadow = true;
platGroup.add(platBase);

for (const [lx, lz] of [[-0.9, 0.9], [0.9, 0.9], [-0.9, -0.9], [0.9, -0.9]]) {
  const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 0.6, 8), pedestalMat);
  leg.position.set(lx, 0.35, lz);
  leg.castShadow = true;
  platGroup.add(leg);
}
platGroup.position.set(VASE_X, 0, 0);
scene.add(platGroup);

// === CABLES ===
const sCable = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 1, 8), cableMat);
scene.add(sCable);
const vCable = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 1, 8), cableMat);
scene.add(vCable);

const sHook = new THREE.Mesh(new THREE.SphereGeometry(0.1, 8, 8), craneDarkMat);
scene.add(sHook);
const vHook = new THREE.Mesh(new THREE.SphereGeometry(0.1, 8, 8), craneDarkMat);
scene.add(vHook);

// === CAMERA ===
function setCamera(t) {
  const p = Math.max(0, Math.min(1, t / 5.0));
  // Subtle drift: pan slightly right and tilt down
  const camX = -0.3 + p * 0.6;
  const camY = 5.5 - p * 0.5;
  const camZ = 12.5;
  camera.position.set(camX, camY, camZ);
  camera.lookAt(0, 4.0 + p * 0.8, 0.5);
}

// === EASING ===
function easeInOutCubic(t) {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

// === STATE ===
const DURATION = 5.0;

function computeState(t) {
  const raw = Math.max(0, Math.min(1, t / DURATION));
  const e = easeInOutCubic(raw);
  return {
    statueX: STATUE_START.x + (STATUE_END.x - STATUE_START.x) * e,
    statueY: STATUE_START.y + (STATUE_END.y - STATUE_START.y) * e,
    statueZ: STATUE_START.z + (STATUE_END.z - STATUE_START.z) * e,
    vaseY: VASE_START_Y + (VASE_END_Y - VASE_START_Y) * e
  };
}

function updateCable(mesh, topX, topY, topZ, botX, botY, botZ) {
  const dx = botX - topX;
  const dy = botY - topY;
  const dz = botZ - topZ;
  const len = Math.sqrt(dx * dx + dy * dy + dz * dz);
  if (len < 0.001) {
    mesh.scale.y = 0.001;
    mesh.position.set(topX, topY, topZ);
    return;
  }
  mesh.scale.set(1, len, 1);
  mesh.position.set((topX + botX) / 2, (topY + botY) / 2, (topZ + botZ) / 2);
  const dir = new THREE.Vector3(dx, dy, dz).normalize();
  const up = new THREE.Vector3(0, 1, 0);
  mesh.quaternion.setFromUnitVectors(up, dir);
}

const BL = { x: -8, y: 8.5, z: craneZ };
const BR = { x: 8, y: 8.5, z: craneZ };

function renderAt(t) {
  const { statueX, statueY, statueZ, vaseY } = computeState(t);

  statueGroup.position.set(statueX, statueY, statueZ);
  statueGroup.rotation.y = Math.sin(statueY * 1.5) * 0.04;

  vaseGroup.position.y = vaseY;
  vaseGroup.rotation.z = Math.sin(vaseY * 2.0) * 0.02;

  setCamera(t);

  // Statue cable: from boom tip L to statue hoop
  const sBotX = statueX;
  const sBotY = statueY + 2.1;
  const sBotZ = statueZ;
  updateCable(sCable, BL.x, BL.y, BL.z, sBotX, sBotY, sBotZ);
  sHook.position.set(sBotX, sBotY, sBotZ);

  // Vase cable: from boom tip R to vase hoop
  const vBotX = VASE_X;
  const vBotY = vaseY + 1.95;
  updateCable(vCable, BR.x, BR.y, BR.z, vBotX, vBotY, 0);
  vHook.position.set(vBotX, vBotY, 0);

  renderer.render(scene, camera);
}

// === API ===
window.reconstruction = {
  pause() {},
  seek(seconds) {
    renderAt(seconds);
  },
  getCameraState() {
    return {
      position: [camera.position.x, camera.position.y, camera.position.z],
      quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w],
      fov: camera.fov
    };
  }
};

renderAt(0);
