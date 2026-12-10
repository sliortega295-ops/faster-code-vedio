import * as THREE from '../vendor/three.module.js';

const WIDTH = 960;
const HEIGHT = 544;
const FPS = 24;
const TOTAL_FRAMES = 124;

// --- Scene Setup ---
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x87CEEB);
scene.fog = new THREE.Fog(0x87CEEB, 50, 130);

const camera = new THREE.PerspectiveCamera(42, WIDTH / HEIGHT, 0.1, 200);
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(WIDTH, HEIGHT);
renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.body.appendChild(renderer.domElement);

// --- Lights ---
const ambientLight = new THREE.AmbientLight(0xffffff, 0.55);
scene.add(ambientLight);

const sunLight = new THREE.DirectionalLight(0xfff8e8, 1.1);
sunLight.position.set(6, 10, 8);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(1024, 1024);
sunLight.shadow.camera.near = 0.5;
sunLight.shadow.camera.far = 60;
sunLight.shadow.camera.left = -12;
sunLight.shadow.camera.right = 12;
sunLight.shadow.camera.top = 12;
sunLight.shadow.camera.bottom = -12;
scene.add(sunLight);

const fillLight = new THREE.DirectionalLight(0xa8d8ea, 0.3);
fillLight.position.set(-4, 2, -5);
scene.add(fillLight);

// --- Hot Air Balloon ---
const balloonGroup = new THREE.Group();

// Envelope - teardrop shape with colored panels
function createEnvelope() {
  const group = new THREE.Group();
  const numPanels = 12;
  const panelColors = [
    0xE63946, 0xF4A261, 0x2A9D8F, 0xE9C46A,
    0x264653, 0xE76F51, 0x6A4C93, 0x1982C4,
    0xF1FAEE, 0xFF6B6B, 0x06D6A0, 0xFFD166,
  ];
  
  function getRadius(t) {
    if (t < 0.02) return 0.03;
    if (t > 0.98) return 0.03;
    const peak = 0.35;
    const spread = 0.45;
    const bell = Math.exp(-Math.pow(t - peak, 2) / (2 * spread * spread));
    const topNarrow = t > 0.5 ? 1.0 - (t - 0.5) * 0.3 : 1.0;
    return Math.max(bell * topNarrow * 3.5, 0.03);
  }
  
  function getHeight(t) {
    return (t - 0.5) * 9.0;
  }
  
  const segT = 28;
  
  for (let pi = 0; pi < numPanels; pi++) {
    const aStart = (pi / numPanels) * Math.PI * 2;
    const aEnd = ((pi + 1) / numPanels) * Math.PI * 2;
    
    const positions = [];
    const indices = [];
    
    for (let i = 0; i <= segT; i++) {
      const t = i / segT;
      const r = getRadius(t);
      const h = getHeight(t);
      positions.push(Math.cos(aStart) * r, h, Math.sin(aStart) * r);
      positions.push(Math.cos(aEnd) * r, h, Math.sin(aEnd) * r);
    }
    
    for (let i = 0; i < segT; i++) {
      const a = i * 2;
      const b = i * 2 + 1;
      const c = (i + 1) * 2;
      const d = (i + 1) * 2 + 1;
      indices.push(a, c, b, b, c, d);
    }
    
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
    geo.setIndex(indices);
    geo.computeVertexNormals();
    
    const mat = new THREE.MeshPhongMaterial({
      color: panelColors[pi],
      shininess: 35,
      specular: 0x444444,
      side: THREE.DoubleSide
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.castShadow = true;
    group.add(mesh);
  }
  
  return group;
}

const envelope = createEnvelope();
balloonGroup.add(envelope);

const bandMat = new THREE.MeshPhongMaterial({ color: 0xFFD700, shininess: 60, specular: 0xffffff });

const band1Geo = new THREE.TorusGeometry(3.4, 0.07, 8, 48);
const band1 = new THREE.Mesh(band1Geo, bandMat);
band1.position.y = -1.0;
band1.rotation.x = Math.PI / 2;
balloonGroup.add(band1);

const band2Geo = new THREE.TorusGeometry(2.8, 0.07, 8, 48);
const band2 = new THREE.Mesh(band2Geo, bandMat);
band2.position.y = 1.8;
band2.rotation.x = Math.PI / 2;
balloonGroup.add(band2);

const mouthGeo = new THREE.TorusGeometry(0.55, 0.06, 8, 16);
const mouth = new THREE.Mesh(mouthGeo, bandMat);
mouth.position.y = -4.3;
mouth.rotation.x = Math.PI / 2;
balloonGroup.add(mouth);

const basketGeo = new THREE.CylinderGeometry(0.65, 0.55, 0.9, 8);
const basketMat = new THREE.MeshPhongMaterial({ color: 0x9B6B3E, shininess: 12, specular: 0x221100 });
const basket = new THREE.Mesh(basketGeo, basketMat);
basket.position.y = -5.8;
basket.castShadow = true;
balloonGroup.add(basket);

const basketRimGeo = new THREE.TorusGeometry(0.65, 0.05, 6, 8);
const basketRim = new THREE.Mesh(basketRimGeo, bandMat);
basketRim.position.y = -5.35;
basketRim.rotation.x = Math.PI / 2;
balloonGroup.add(basketRim);

const ropeMat = new THREE.MeshPhongMaterial({ color: 0x4A3728 });
for (let i = 0; i < 4; i++) {
  const angle = (i / 4) * Math.PI * 2;
  const ropeGeo = new THREE.CylinderGeometry(0.035, 0.035, 1.3, 4);
  const rope = new THREE.Mesh(ropeGeo, ropeMat);
  rope.position.set(
    Math.cos(angle) * 0.45,
    -5.0,
    Math.sin(angle) * 0.45
  );
  balloonGroup.add(rope);
}

const flameGeo = new THREE.ConeGeometry(0.2, 0.5, 8);
const flameMat = new THREE.MeshPhongMaterial({ color: 0xFFAA00, emissive: 0xFF6600, emissiveIntensity: 1.0 });
const flame = new THREE.Mesh(flameGeo, flameMat);
flame.position.y = -4.8;
flame.rotation.x = Math.PI;
balloonGroup.add(flame);

balloonGroup.position.set(0, 0, 0);
scene.add(balloonGroup);

// --- Sheep ---
const sheepGroup = new THREE.Group();

const woolMat = new THREE.MeshPhongMaterial({ color: 0xF5F5EE, shininess: 8, specular: 0x111111 });

const bodyGeo = new THREE.SphereGeometry(1.6, 20, 20);
const body = new THREE.Mesh(bodyGeo, woolMat);
body.scale.set(1.2, 1.0, 1.0);
body.castShadow = true;
sheepGroup.add(body);

const puffData = [
  [0.7, 0.5, 0.4, 0.85], [-0.7, 0.5, -0.4, 0.8],
  [0.8, -0.2, 0.4, 0.75], [-0.8, -0.2, -0.4, 0.75],
  [0, 0.8, 0, 0.85], [0.9, 0.15, 0, 0.7],
  [-0.9, 0.15, 0, 0.7], [0, 0.5, 0.8, 0.7],
  [0, 0.5, -0.8, 0.7], [0.5, -0.5, 0.6, 0.65],
  [-0.5, -0.5, -0.6, 0.65], [0.4, 0.6, 0.5, 0.6],
  [-0.4, 0.6, -0.5, 0.6],
];
for (const p of puffData) {
  const puffGeo = new THREE.SphereGeometry(p[3], 14, 14);
  const puff = new THREE.Mesh(puffGeo, woolMat);
  puff.position.set(p[0], p[1], p[2]);
  puff.castShadow = true;
  sheepGroup.add(puff);
}

const headMat = new THREE.MeshPhongMaterial({ color: 0x6B5B45, shininess: 25 });
const headGeo = new THREE.SphereGeometry(0.65, 16, 16);
const head = new THREE.Mesh(headGeo, headMat);
head.position.set(0, 0.4, 1.7);
head.scale.set(0.8, 1.0, 0.85);
head.castShadow = true;
sheepGroup.add(head);

const muzzleGeo = new THREE.SphereGeometry(0.35, 12, 12);
const muzzleMat = new THREE.MeshPhongMaterial({ color: 0xC4A87C, shininess: 15 });
const muzzle = new THREE.Mesh(muzzleGeo, muzzleMat);
muzzle.position.set(0, 0.15, 2.1);
muzzle.scale.set(0.7, 0.6, 0.45);
sheepGroup.add(muzzle);

const noseGeo = new THREE.SphereGeometry(0.09, 8, 8);
const noseMat = new THREE.MeshPhongMaterial({ color: 0x2a2a2a });
const nose = new THREE.Mesh(noseGeo, noseMat);
nose.position.set(0, 0.15, 2.3);
sheepGroup.add(nose);

const eyeWhiteGeo = new THREE.SphereGeometry(0.12, 10, 10);
const eyeWhiteMat = new THREE.MeshPhongMaterial({ color: 0xffffff, shininess: 60 });
const pupilGeo = new THREE.SphereGeometry(0.06, 8, 8);
const pupilMat = new THREE.MeshPhongMaterial({ color: 0x111111, shininess: 80 });

for (const side of [-1, 1]) {
  const eyeWhite = new THREE.Mesh(eyeWhiteGeo, eyeWhiteMat);
  eyeWhite.position.set(side * 0.25, 0.55, 2.0);
  sheepGroup.add(eyeWhite);
  const pupil = new THREE.Mesh(pupilGeo, pupilMat);
  pupil.position.set(side * 0.25, 0.55, 2.1);
  sheepGroup.add(pupil);
}

const earMat = new THREE.MeshPhongMaterial({ color: 0x5C4D3C, shininess: 15 });
for (const side of [-1, 1]) {
  const earGeo = new THREE.SphereGeometry(0.3, 10, 10);
  const ear = new THREE.Mesh(earGeo, earMat);
  ear.position.set(side * 0.65, 0.7, 1.4);
  ear.scale.set(0.35, 1.1, 0.55);
  ear.rotation.z = side * 0.6;
  sheepGroup.add(ear);
}

const legMat = new THREE.MeshPhongMaterial({ color: 0x4A3D30, shininess: 10 });
const legGeo = new THREE.CylinderGeometry(0.14, 0.12, 1.5, 8);
const hoofGeo = new THREE.CylinderGeometry(0.15, 0.15, 0.2, 8);
const hoofMat = new THREE.MeshPhongMaterial({ color: 0x1a1a1a, shininess: 50 });

const legOffsets = [
  [0.6, -1.3, 0.6, 0.08], [-0.6, -1.3, 0.6, -0.08],
  [0.5, -1.3, -0.6, 0.05], [-0.5, -1.3, -0.6, -0.05]
];
for (const lo of legOffsets) {
  const leg = new THREE.Mesh(legGeo, legMat);
  leg.position.set(lo[0], lo[1], lo[2]);
  leg.rotation.z = lo[3];
  leg.castShadow = true;
  sheepGroup.add(leg);
  
  const hoof = new THREE.Mesh(hoofGeo, hoofMat);
  hoof.position.set(lo[0] * 0.95, -2.1, lo[2] * 0.95);
  sheepGroup.add(hoof);
}

const tailGeo = new THREE.SphereGeometry(0.3, 10, 10);
const tail = new THREE.Mesh(tailGeo, woolMat);
tail.position.set(0, 0.4, -1.7);
sheepGroup.add(tail);

sheepGroup.position.set(0, 6.5, 0);
sheepGroup.scale.setScalar(1.15);
scene.add(sheepGroup);

// --- Clouds ---
function createCloud(x, y, z, scale, opacity) {
  const cloudGroup = new THREE.Group();
  const cloudMat = new THREE.MeshPhongMaterial({
    color: 0xffffff, shininess: 3,
    transparent: true, opacity: opacity
  });
  const puffs = [
    [0, 0, 0, 1.0], [0.9, 0.15, 0.2, 0.7],
    [-0.8, 0.05, -0.15, 0.75], [0.4, 0.35, 0.1, 0.6],
    [-0.4, 0.25, -0.35, 0.6], [1.5, 0, 0.1, 0.5],
    [-1.3, 0.1, 0.1, 0.55],
  ];
  for (const p of puffs) {
    const geo = new THREE.SphereGeometry(p[3] * scale, 10, 10);
    const puff = new THREE.Mesh(geo, cloudMat);
    puff.position.set(p[0] * scale, p[1] * scale, p[2] * scale);
    cloudGroup.add(puff);
  }
  cloudGroup.position.set(x, y, z);
  return cloudGroup;
}

const cloud1 = createCloud(-12, 9, -18, 1.4, 0.8);
const cloud2 = createCloud(10, 5, -20, 1.1, 0.75);
const cloud3 = createCloud(-8, -1, -14, 1.2, 0.7);
const cloud4 = createCloud(14, 11, -22, 1.6, 0.65);
const cloud5 = createCloud(0, -6, -28, 2.0, 0.6);
const cloud6 = createCloud(-15, 4, -25, 1.3, 0.6);
scene.add(cloud1, cloud2, cloud3, cloud4, cloud5, cloud6);

// --- Distant ground ---
const groundGeo = new THREE.PlaneGeometry(400, 400);
const groundMat = new THREE.MeshPhongMaterial({ color: 0x6BBF5E, shininess: 3 });
const ground = new THREE.Mesh(groundGeo, groundMat);
ground.rotation.x = -Math.PI / 2;
ground.position.y = -16;
ground.receiveShadow = true;
scene.add(ground);

// --- Update & Camera ---
function updateScene(t) {
  // Balloon gentle bob with secondary sway
  balloonGroup.position.y = 0 + Math.sin(t * 1.0) * 0.4;
  balloonGroup.position.x = Math.sin(t * 0.5 + 0.5) * 0.15;
  balloonGroup.rotation.y = Math.sin(t * 0.3) * 0.05;
  balloonGroup.rotation.z = Math.sin(t * 0.7) * 0.012;
  
  // Sheep hovers above, slightly out of phase with balloon
  sheepGroup.position.y = 6.5 + Math.sin(t * 0.8 + 1.2) * 0.5;
  sheepGroup.position.x = Math.sin(t * 0.5) * 0.3 + Math.sin(t * 1.1) * 0.1;
  sheepGroup.rotation.y = Math.sin(t * 0.4) * 0.06;
  sheepGroup.rotation.z = Math.sin(t * 0.6 + 0.5) * 0.015;
  
  // Clouds drift
  cloud1.position.x = -12 + Math.sin(t * 0.12) * 2.0;
  cloud2.position.x = 10 + Math.sin(t * 0.15 + 1) * 1.5;
  cloud3.position.x = -8 + Math.sin(t * 0.1 + 2) * 1.8;
  cloud4.position.x = 14 + Math.sin(t * 0.08 + 3) * 1.2;
  cloud5.position.x = Math.sin(t * 0.07 + 4) * 1.5;
  cloud6.position.x = -15 + Math.sin(t * 0.09 + 5) * 1.0;
  
  // Camera: slow orbital drift looking at midpoint
  const camAngle = t * 0.22 + 0.4;
  const camRadius = 20;
  const camX = Math.sin(camAngle) * camRadius;
  const camZ = Math.cos(camAngle) * camRadius;
  const camY = 4.0 + Math.sin(t * 0.35) * 0.5;
  camera.position.set(camX, camY, camZ);
  camera.lookAt(0, 3.0, 0);
}

function render(t) {
  updateScene(t);
  renderer.render(scene, camera);
}

let paused = false;
let currentTime = 0;

window.reconstruction = {
  pause() { paused = true; },
  seek(seconds) {
    currentTime = seconds;
    updateScene(seconds);
    renderer.render(scene, camera);
  },
  getCameraState() {
    return {
      position: [camera.position.x, camera.position.y, camera.position.z],
      quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w],
      fov: camera.fov
    };
  }
};

render(0);
