import * as THREE from '../vendor/three.module.js';

// --- Scene setup ---
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x87CEEB);
scene.fog = new THREE.Fog(0x87CEEB, 12, 25);

const camera = new THREE.PerspectiveCamera(52, 960 / 544, 0.1, 100);

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(960, 544);
renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
document.body.appendChild(renderer.domElement);

// --- Lights ---
const ambientLight = new THREE.AmbientLight(0xffffff, 0.5);
scene.add(ambientLight);

const sunLight = new THREE.DirectionalLight(0xfff4e0, 1.4);
sunLight.position.set(4, 7, 3);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(2048, 2048);
sunLight.shadow.camera.left = -6;
sunLight.shadow.camera.right = 6;
sunLight.shadow.camera.top = 6;
sunLight.shadow.camera.bottom = -6;
sunLight.shadow.camera.near = 0.5;
sunLight.shadow.camera.far = 20;
scene.add(sunLight);

const fillLight = new THREE.DirectionalLight(0xb0c8ff, 0.35);
fillLight.position.set(-3, 3, -2);
scene.add(fillLight);

const rimLight = new THREE.DirectionalLight(0xffe8cc, 0.2);
rimLight.position.set(0, 2, -5);
scene.add(rimLight);

// --- Ground ---
const groundGeo = new THREE.PlaneGeometry(30, 30, 1, 1);
const groundMat = new THREE.MeshLambertMaterial({ color: 0x4a8c3f });
const ground = new THREE.Mesh(groundGeo, groundMat);
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(ground);

// Subtle ground path (dirt area)
const pathGeo = new THREE.CircleGeometry(2.5, 24);
const pathMat = new THREE.MeshLambertMaterial({ color: 0x6b8c42 });
const path = new THREE.Mesh(pathGeo, pathMat);
path.rotation.x = -Math.PI / 2;
path.position.set(0, 0.005, 0.3);
path.receiveShadow = true;
scene.add(path);

// --- Tree (at x = 2.0) ---
const treeGroup = new THREE.Group();
treeGroup.position.set(2.0, 0, -0.2);

// Trunk
const trunkGeo = new THREE.CylinderGeometry(0.18, 0.3, 3.0, 10);
const trunkMat = new THREE.MeshLambertMaterial({ color: 0x5c3a1e });
const trunk = new THREE.Mesh(trunkGeo, trunkMat);
trunk.position.y = 1.5;
trunk.castShadow = true;
trunk.receiveShadow = true;
treeGroup.add(trunk);

// Branch stubs
const branchGeo = new THREE.CylinderGeometry(0.04, 0.06, 0.8, 6);
const branch1 = new THREE.Mesh(branchGeo, trunkMat);
branch1.position.set(0.25, 2.8, 0);
branch1.rotation.z = -0.7;
branch1.castShadow = true;
treeGroup.add(branch1);

const branch2 = new THREE.Mesh(branchGeo, trunkMat);
branch2.position.set(-0.2, 3.0, 0.1);
branch2.rotation.z = 0.5;
branch2.rotation.x = 0.2;
branch2.castShadow = true;
treeGroup.add(branch2);

// Canopy - layered spheres for organic look
const canopyDarkMat = new THREE.MeshLambertMaterial({ color: 0x1e5c1e });
const canopyMidMat = new THREE.MeshLambertMaterial({ color: 0x2d7a2d });
const canopyLightMat = new THREE.MeshLambertMaterial({ color: 0x3a8a3a });

const canopyData = [
  { pos: [0, 4.0, 0], r: 1.1, mat: canopyMidMat },
  { pos: [-0.6, 3.7, 0.3], r: 0.75, mat: canopyDarkMat },
  { pos: [0.6, 3.8, -0.25], r: 0.8, mat: canopyMidMat },
  { pos: [0, 3.5, 0.55], r: 0.65, mat: canopyLightMat },
  { pos: [0.3, 4.3, 0.15], r: 0.6, mat: canopyLightMat },
  { pos: [-0.35, 4.2, -0.2], r: 0.55, mat: canopyMidMat },
  { pos: [0.1, 3.6, -0.5], r: 0.6, mat: canopyDarkMat },
  { pos: [-0.4, 3.9, 0.4], r: 0.5, mat: canopyLightMat },
  { pos: [0.2, 4.5, -0.1], r: 0.45, mat: canopyLightMat },
];
for (const { pos, r, mat } of canopyData) {
  const cGeo = new THREE.SphereGeometry(r, 12, 10);
  const cMesh = new THREE.Mesh(cGeo, mat);
  cMesh.position.set(pos[0], pos[1], pos[2]);
  cMesh.castShadow = true;
  treeGroup.add(cMesh);
}
scene.add(treeGroup);

// --- Tripod (at x = 0.3, between photographer and tree) ---
const tripodGroup = new THREE.Group();
tripodGroup.position.set(0.3, 0, 0.2);
tripodGroup.scale.set(1.3, 1.3, 1.3);

const tripodMat = new THREE.MeshLambertMaterial({ color: 0x222222 });
const tripodJointMat = new THREE.MeshLambertMaterial({ color: 0x444444 });

// Tripod hub at top of legs
const hubGeo = new THREE.SphereGeometry(0.05, 8, 6);
const hub = new THREE.Mesh(hubGeo, tripodJointMat);
hub.position.y = 1.05;
tripodGroup.add(hub);

// Center column
const centerColGeo = new THREE.CylinderGeometry(0.025, 0.025, 0.35, 6);
const centerCol = new THREE.Mesh(centerColGeo, tripodMat);
centerCol.position.y = 1.22;
tripodGroup.add(centerCol);

// Tripod head
const headPlateGeo = new THREE.CylinderGeometry(0.08, 0.08, 0.04, 8);
const headPlate = new THREE.Mesh(headPlateGeo, tripodJointMat);
headPlate.position.y = 1.4;
tripodGroup.add(headPlate);

// Small camera body on tripod
const tripCamBodyGeo = new THREE.BoxGeometry(0.16, 0.11, 0.22);
const tripCamBodyMat = new THREE.MeshLambertMaterial({ color: 0x0a0a0a });
const tripCamBody = new THREE.Mesh(tripCamBodyGeo, tripCamBodyMat);
tripCamBody.position.y = 1.48;
tripCamBody.castShadow = true;
tripodGroup.add(tripCamBody);

// Tripod camera lens
const tripLensGeo = new THREE.CylinderGeometry(0.035, 0.04, 0.12, 8);
const tripLensMat = new THREE.MeshLambertMaterial({ color: 0x1a1a2e });
const tripLens = new THREE.Mesh(tripLensGeo, tripLensMat);
tripLens.rotation.x = Math.PI / 2;
tripLens.position.set(0, 1.48, 0.17);
tripodGroup.add(tripLens);

// Lens cap (small circle on front)
const capGeo = new THREE.CircleGeometry(0.033, 8);
const lensCapMat = new THREE.MeshLambertMaterial({ color: 0x222244, side: THREE.DoubleSide });
const lensCap = new THREE.Mesh(capGeo, lensCapMat);
lensCap.position.set(0, 1.48, 0.231);
tripodGroup.add(lensCap);

// Viewfinder bump
const vfGeo = new THREE.BoxGeometry(0.04, 0.03, 0.03);
const vf = new THREE.Mesh(vfGeo, tripCamBodyMat);
vf.position.set(0.06, 1.55, 0);
tripodGroup.add(vf);

// Three legs
function createTripodLeg() {
  const legGroup = new THREE.Group();
  legGroup.position.y = 1.05;
  
  const upperGeo = new THREE.CylinderGeometry(0.03, 0.024, 0.55, 6);
  const upper = new THREE.Mesh(upperGeo, tripodMat);
  upper.position.y = -0.275;
  upper.castShadow = true;
  legGroup.add(upper);
  
  const lowerGeo = new THREE.CylinderGeometry(0.024, 0.018, 0.55, 6);
  const lower = new THREE.Mesh(lowerGeo, tripodMat);
  lower.position.y = -0.825;
  lower.castShadow = true;
  legGroup.add(lower);
  
  // Lock joint
  const lockGeo = new THREE.CylinderGeometry(0.028, 0.028, 0.03, 6);
  const lock = new THREE.Mesh(lockGeo, tripodJointMat);
  lock.position.y = -0.55;
  legGroup.add(lock);
  
  // Rubber foot
  const footGeo = new THREE.ConeGeometry(0.035, 0.06, 6);
  const footMat = new THREE.MeshLambertMaterial({ color: 0x111111 });
  const foot = new THREE.Mesh(footGeo, footMat);
  foot.position.y = -1.1;
  foot.rotation.x = Math.PI;
  legGroup.add(foot);
  
  return legGroup;
}

const leg1 = createTripodLeg();
const leg2 = createTripodLeg();
const leg3 = createTripodLeg();
const legs = [leg1, leg2, leg3];
tripodGroup.add(leg1, leg2, leg3);
scene.add(tripodGroup);

// --- Photographer (at x = -1.8, clearly left of tree) ---
const photographerGroup = new THREE.Group();
photographerGroup.position.set(-1.8, 0, 0.2);

const skinMat = new THREE.MeshLambertMaterial({ color: 0xd4a574 });
const shirtMat = new THREE.MeshLambertMaterial({ color: 0x2266bb });
const pantsMat = new THREE.MeshLambertMaterial({ color: 0x333350 });
const hairMat = new THREE.MeshLambertMaterial({ color: 0x1a0e05 });
const shoeMat = new THREE.MeshLambertMaterial({ color: 0x1a1a1a });
const capMat = new THREE.MeshLambertMaterial({ color: 0x2a4a2a });

// Legs
const legGeo = new THREE.BoxGeometry(0.13, 0.72, 0.13);
const legL = new THREE.Mesh(legGeo, pantsMat);
legL.position.set(-0.09, 0.36, 0);
legL.castShadow = true;
photographerGroup.add(legL);

const legR = new THREE.Mesh(legGeo, pantsMat);
legR.position.set(0.09, 0.36, 0);
legR.castShadow = true;
photographerGroup.add(legR);

// Shoes
const shoeGeo = new THREE.BoxGeometry(0.12, 0.06, 0.2);
const shoeL = new THREE.Mesh(shoeGeo, shoeMat);
shoeL.position.set(-0.09, 0.03, 0.02);
photographerGroup.add(shoeL);
const shoeR = new THREE.Mesh(shoeGeo, shoeMat);
shoeR.position.set(0.09, 0.03, 0.02);
photographerGroup.add(shoeR);

// Torso (slightly wider, more visible)
const torsoGeo = new THREE.BoxGeometry(0.45, 0.55, 0.28);
const torso = new THREE.Mesh(torsoGeo, shirtMat);
torso.position.y = 1.05;
torso.castShadow = true;
photographerGroup.add(torso);

// Neck
const neckGeo = new THREE.CylinderGeometry(0.06, 0.07, 0.1, 8);
const neck = new THREE.Mesh(neckGeo, skinMat);
neck.position.y = 1.37;
photographerGroup.add(neck);

// Head
const headGeo2 = new THREE.SphereGeometry(0.16, 14, 12);
const headMesh = new THREE.Mesh(headGeo2, skinMat);
headMesh.position.y = 1.55;
headMesh.castShadow = true;
photographerGroup.add(headMesh);

// Cap
const capTopGeo = new THREE.CylinderGeometry(0.14, 0.15, 0.08, 12);
const capTop = new THREE.Mesh(capTopGeo, capMat);
capTop.position.y = 1.67;
photographerGroup.add(capTop);
const capBrimGeo = new THREE.BoxGeometry(0.28, 0.03, 0.12);
const capBrim = new THREE.Mesh(capBrimGeo, capMat);
capBrim.position.set(0, 1.64, 0.15);
photographerGroup.add(capBrim);

// Left arm group (will reach toward tripod)
const armLGroup = new THREE.Group();
armLGroup.position.set(-0.28, 1.28, 0);
const armLGeo = new THREE.BoxGeometry(0.11, 0.5, 0.11);
const armLUpper = new THREE.Mesh(armLGeo, shirtMat);
armLUpper.position.y = -0.25;
armLUpper.castShadow = true;
armLGroup.add(armLUpper);
// Left forearm + hand
const foreLGroup = new THREE.Group();
foreLGroup.position.y = -0.5;
const foreLGeo = new THREE.BoxGeometry(0.09, 0.35, 0.09);
const foreL = new THREE.Mesh(foreLGeo, shirtMat);
foreL.position.y = -0.175;
foreLGroup.add(foreL);
const handLGeo = new THREE.SphereGeometry(0.05, 8, 6);
const handL = new THREE.Mesh(handLGeo, skinMat);
handL.position.y = -0.38;
foreLGroup.add(handL);
armLGroup.add(foreLGroup);
photographerGroup.add(armLGroup);

// Right arm group (holding handheld camera)
const armRGroup = new THREE.Group();
armRGroup.position.set(0.28, 1.28, 0);
const armRGeo = new THREE.BoxGeometry(0.11, 0.5, 0.11);
const armRUpper = new THREE.Mesh(armRGeo, shirtMat);
armRUpper.position.y = -0.25;
armRUpper.castShadow = true;
armRGroup.add(armRUpper);
const foreRGroup = new THREE.Group();
foreRGroup.position.y = -0.5;
const foreRGeo = new THREE.BoxGeometry(0.09, 0.35, 0.09);
const foreR = new THREE.Mesh(foreRGeo, shirtMat);
foreR.position.y = -0.175;
foreRGroup.add(foreR);
const handRGeo = new THREE.SphereGeometry(0.05, 8, 6);
const handR = new THREE.Mesh(handRGeo, skinMat);
handR.position.y = -0.38;
foreRGroup.add(handR);

// Handheld camera (in right hand area)
const hhCamBodyGeo = new THREE.BoxGeometry(0.14, 0.1, 0.18);
const hhCamBodyMat = new THREE.MeshLambertMaterial({ color: 0x0a0a0a });
const hhCamBody = new THREE.Mesh(hhCamBodyGeo, hhCamBodyMat);
hhCamBody.position.set(0, -0.38, 0.08);
hhCamBody.castShadow = true;
foreRGroup.add(hhCamBody);

// Handheld lens
const hhLensGeo = new THREE.CylinderGeometry(0.03, 0.035, 0.1, 8);
const hhLensMat = new THREE.MeshLambertMaterial({ color: 0x1a1a2e });
const hhLens = new THREE.Mesh(hhLensGeo, hhLensMat);
hhLens.rotation.x = Math.PI / 2;
hhLens.position.set(0, -0.38, 0.16);
foreRGroup.add(hhLens);

// Strap (thin box from neck to camera)
const strapGeo = new THREE.BoxGeometry(0.03, 0.02, 0.5);
const strapMat = new THREE.MeshLambertMaterial({ color: 0x331a0a });
const strap = new THREE.Mesh(strapGeo, strapMat);
strap.position.set(0.08, 1.2, 0.15);
strap.rotation.x = 0.5;
strap.rotation.z = -0.3;
photographerGroup.add(strap);

photographerGroup.add(armRGroup, foreRGroup);
scene.add(photographerGroup);

// --- Some grass tufts for detail ---
const grassMat = new THREE.MeshLambertMaterial({ color: 0x5a9a4a });
const grassTuftPositions = [
  [-2.5, 0.02, 1.5], [-1.0, 0.02, -1.5], [1.5, 0.02, 1.8],
  [3.0, 0.02, -1.0], [-3.0, 0.02, -0.5], [0.5, 0.02, 2.0],
  [-0.5, 0.02, -2.0], [2.5, 0.02, 1.2],
];
for (const [gx, gy, gz] of grassTuftPositions) {
  const tGeo = new THREE.ConeGeometry(0.08, 0.25, 5);
  const tuft = new THREE.Mesh(tGeo, grassMat);
  tuft.position.set(gx, gy + 0.12, gz);
  scene.add(tuft);
}

// --- Deterministic animation (pure function of time t) ---
const FPS = 24;
const TOTAL_FRAMES = 124;
const DURATION = (TOTAL_FRAMES - 1) / FPS; // 5.0833...

function clamp01(t) { return Math.max(0, Math.min(1, t)); }
function remap(t, a, b) { return clamp01((t - a) / (b - a)); }
function easeInOut(t) { return t < 0.5 ? 2*t*t : 1 - Math.pow(-2*t+2, 2)/2; }
function easeOut(t) { return 1 - Math.pow(1-t, 3); }
function easeIn(t) { return t*t*t; }

// Camera keyframes
const camPos0 = new THREE.Vector3(-1.8, 2.5, 5.5);
const camPos1 = new THREE.Vector3(-0.5, 2.0, 5.0);
const camPos2 = new THREE.Vector3(0.8, 2.5, 6.0);
const camLook0 = new THREE.Vector3(0, 2.0, 0);
const camLook1 = new THREE.Vector3(0.3, 2.0, 0);
const camLook2 = new THREE.Vector3(0.5, 2.2, 0);

const _camPos = new THREE.Vector3();
const _camLook = new THREE.Vector3();
const _tmpA = new THREE.Vector3();
const _tmpB = new THREE.Vector3();

function updateScene(t) {
  // === Camera ===
  const camT = clamp01(t / DURATION);
  if (camT < 0.5) {
    const lt = easeInOut(camT / 0.5);
    _tmpA.lerpVectors(camPos0, camPos1, lt);
    _camPos.copy(_tmpA);
    _tmpB.lerpVectors(camLook0, camLook1, lt);
    _camLook.copy(_tmpB);
  } else {
    const lt = easeInOut((camT - 0.5) / 0.5);
    _tmpA.lerpVectors(camPos1, camPos2, lt);
    _camPos.copy(_tmpA);
    _tmpB.lerpVectors(camLook1, camLook2, lt);
    _camLook.copy(_tmpB);
  }
  camera.position.copy(_camPos);
  camera.lookAt(_camLook);

  // === Tripod legs unfolding ===
  // t=0.3 to 2.8: legs unfold from vertical to splayed
  const unfoldT = easeOut(remap(t, 0.3, 2.8));
  const openAngle = 0.42 * unfoldT;
  
  for (let i = 0; i < 3; i++) {
    const baseAngle = i * (2 * Math.PI / 3);
    const leg = legs[i];
    leg.rotation.y = baseAngle;
    leg.rotation.z = openAngle;
    // Splay position
    const spread = 0.08 + 0.25 * unfoldT;
    leg.position.x = Math.sin(baseAngle) * spread;
    leg.position.z = Math.cos(baseAngle) * spread;
    leg.position.y = 1.05 - unfoldT * 0.05;
  }
  
  // Center column and camera height adjust
  const colBase = 1.05 - unfoldT * 0.05;
  const colH = 0.25 + 0.15 * unfoldT;
  centerCol.position.y = colBase + colH / 2;
  centerCol.scale.y = colH / 0.35;
  headPlate.position.y = colBase + colH + 0.02;
  tripCamBody.position.y = colBase + colH + 0.1;
  tripLens.position.y = colBase + colH + 0.1;
  lensCap.position.y = colBase + colH + 0.1;
  vf.position.y = colBase + colH + 0.18;
  
  // === Photographer animation ===
  // Phase A: t=0 to 1.2 - standing, looking at tripod, slight lean forward
  // Phase B: t=1.2 to 3.2 - bending down to adjust tripod (core "setting up" action)
  // Phase C: t=3.2 to 5.0 - standing back up, stepping back, looking through camera
  
  let bend = 0;
  let zOffset = 0;
  let leftArmX = -0.2;
  let leftForeX = -0.3;
  let rightArmX = -0.3;
  let rightForeX = -0.5;
  let bodyRotY = 0;
  let headRotY = 0;
  let headRotX = 0;
  
  if (t < 1.2) {
    // Standing, slight lean toward tripod
    const lt = t / 1.2;
    bend = 0.08 * lt;
    leftArmX = -0.2 - 0.3 * lt;
    leftForeX = -0.3 - 0.2 * lt;
    rightArmX = -0.3;
    rightForeX = -0.5;
    headRotY = 0.25 * lt;
    bodyRotY = 0.1 * lt;
  } else if (t < 3.2) {
    // Bending down to tripod
    const lt = easeInOut((t - 1.2) / 2.0);
    bend = 0.08 + 0.82 * lt;
    zOffset = 0.45 * lt;
    leftArmX = -0.5 - 1.3 * lt;
    leftForeX = -0.5 - 1.0 * lt;
    rightArmX = -0.3 - 0.5 * lt;
    rightForeX = -0.5 - 0.4 * lt;
    headRotY = 0.25 + 0.15 * lt;
    headRotX = 0.3 * lt;
    bodyRotY = 0.1 + 0.1 * lt;
  } else {
    // Standing back up
    const lt = easeOut((t - 3.2) / 1.8);
    bend = 0.9 * (1 - lt);
    zOffset = 0.4 * (1 - lt) + 0.15 * lt;
    leftArmX = -1.6 + 1.3 * lt;
    leftForeX = -1.3 + 1.0 * lt;
    rightArmX = -0.7 + 0.5 * lt;
    rightForeX = -0.8 + 0.4 * lt;
    headRotY = 0.4 - 0.3 * lt;
    headRotX = 0.2 * (1 - lt);
    bodyRotY = 0.2 - 0.15 * lt;
  }
  
  // Apply to photographer
  photographerGroup.position.z = 0.2 + zOffset;
  photographerGroup.rotation.y = bodyRotY;
  
  // Torso bend (rotate around hip area)
  torso.rotation.x = bend * 0.55;
  
  // Head follows torso but also has own look
  headMesh.position.y = 1.55 - bend * 0.35;
  headMesh.position.z = bend * 0.25;
  headMesh.rotation.y = headRotY;
  headMesh.rotation.x = headRotX;
  
  // Cap follows head
  capTop.position.y = headMesh.position.y + 0.12;
  capTop.position.z = headMesh.position.z;
  capBrim.position.set(headMesh.position.x, headMesh.position.y + 0.09, headMesh.position.z + 0.15);
  
  // Neck follows
  neck.position.y = 1.37 - bend * 0.25;
  neck.position.z = bend * 0.15;
  
  // Arms
  armLGroup.rotation.x = leftArmX;
  armRGroup.rotation.x = rightArmX;
  foreLGroup.rotation.x = leftForeX;
  foreRGroup.rotation.x = rightForeX;
  
  // === Subtle tripod wobble during active setup ===
  const wobbleAmp = 0.008 * remap(t, 0.3, 1.0) * (1 - remap(t, 3.0, 3.5));
  tripodGroup.rotation.y = Math.sin(t * 6) * wobbleAmp;
  
  // === Slight tree sway (very subtle) ===
  treeGroup.rotation.z = Math.sin(t * 1.5) * 0.005;
}

// --- API ---
window.reconstruction = {
  pause() {},
  seek(seconds) {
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

// Initial render at t=0
updateScene(0);
renderer.render(scene, camera);
