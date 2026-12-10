import * as THREE from '../vendor/three.module.js';

const WIDTH = 960;
const HEIGHT = 544;
const FPS = 24;
const TOTAL_FRAMES = 124;
const DURATION = TOTAL_FRAMES / FPS;

// Renderer
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
renderer.setSize(WIDTH, HEIGHT);
renderer.setPixelRatio(1);
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);

// Scene
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x87ceeb);

// Camera
const camera = new THREE.PerspectiveCamera(35, WIDTH / HEIGHT, 0.1, 100);

// Lights
const ambientLight = new THREE.AmbientLight(0xffffff, 0.5);
scene.add(ambientLight);

const dirLight = new THREE.DirectionalLight(0xffffff, 1.4);
dirLight.position.set(3, 6, 4);
scene.add(dirLight);

const fillLight = new THREE.DirectionalLight(0xffffff, 0.3);
fillLight.position.set(-3, 2, -1);
scene.add(fillLight);

// Ground
const groundGeo = new THREE.PlaneGeometry(30, 30);
const groundMat = new THREE.MeshLambertMaterial({ color: 0x4a9e4a });
const ground = new THREE.Mesh(groundGeo, groundMat);
ground.rotation.x = -Math.PI / 2;
scene.add(ground);

// Box (left side) - slightly rotated for 3D readability
const boxGeo = new THREE.BoxGeometry(1.5, 1.5, 1.5);
const boxMat = new THREE.MeshLambertMaterial({ color: 0xd46b2f });
const box = new THREE.Mesh(boxGeo, boxMat);
box.position.set(-1.5, 0.75, 0);
box.rotation.y = 0.4;
scene.add(box);

// Box edges
const boxEdges = new THREE.EdgesGeometry(boxGeo);
const boxLineMat = new THREE.LineBasicMaterial({ color: 0x7a2e0a });
const boxLines = new THREE.LineSegments(boxEdges, boxLineMat);
boxLines.position.copy(box.position);
boxLines.rotation.y = 0.4;
scene.add(boxLines);

// Box shadow
const boxShadowGeo = new THREE.CircleGeometry(0.75, 24);
const boxShadowMat = new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.2 });
const boxShadow = new THREE.Mesh(boxShadowGeo, boxShadowMat);
boxShadow.rotation.x = -Math.PI / 2;
boxShadow.position.set(-1.5, 0.01, 0);
scene.add(boxShadow);

// Penguin group (right of box)
const penguinGroup = new THREE.Group();
penguinGroup.position.set(1.3, 0, 0);
scene.add(penguinGroup);

// Body
const bodyGeo = new THREE.SphereGeometry(0.5, 28, 20);
const bodyMat = new THREE.MeshLambertMaterial({ color: 0x16163a });
const body = new THREE.Mesh(bodyGeo, bodyMat);
body.scale.set(0.9, 1.4, 0.75);
body.position.y = 0.8;
penguinGroup.add(body);

// Belly
const bellyGeo = new THREE.SphereGeometry(0.4, 28, 20);
const bellyMat = new THREE.MeshLambertMaterial({ color: 0xf8f8f2 });
const belly = new THREE.Mesh(bellyGeo, bellyMat);
belly.scale.set(0.75, 1.15, 0.5);
belly.position.set(0, 0.72, 0.28);
penguinGroup.add(belly);

// Head
const headGeo = new THREE.SphereGeometry(0.32, 24, 18);
const headMat = new THREE.MeshLambertMaterial({ color: 0x16163a });
const head = new THREE.Mesh(headGeo, headMat);
head.position.set(0, 1.55, 0.05);
penguinGroup.add(head);

// Face patch
const faceGeo = new THREE.SphereGeometry(0.2, 16, 12);
const faceMat = new THREE.MeshLambertMaterial({ color: 0xf8f8f2 });
const face = new THREE.Mesh(faceGeo, faceMat);
face.scale.set(1.1, 0.8, 0.45);
face.position.set(0, 1.52, 0.22);
penguinGroup.add(face);

// Eyes
const eyeGeo = new THREE.SphereGeometry(0.06, 12, 8);
const eyeMat = new THREE.MeshLambertMaterial({ color: 0x111111 });
const leftEye = new THREE.Mesh(eyeGeo, eyeMat);
leftEye.position.set(-0.12, 1.58, 0.35);
penguinGroup.add(leftEye);
const rightEye = new THREE.Mesh(eyeGeo, eyeMat);
rightEye.position.set(0.12, 1.58, 0.35);
penguinGroup.add(rightEye);

// Eye highlights
const eyeHiGeo = new THREE.SphereGeometry(0.02, 8, 6);
const eyeHiMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
const leftEyeHi = new THREE.Mesh(eyeHiGeo, eyeHiMat);
leftEyeHi.position.set(-0.13, 1.6, 0.38);
penguinGroup.add(leftEyeHi);
const rightEyeHi = new THREE.Mesh(eyeHiGeo, eyeHiMat);
rightEyeHi.position.set(0.11, 1.6, 0.38);
penguinGroup.add(rightEyeHi);

// Beak
const beakGeo = new THREE.ConeGeometry(0.08, 0.24, 8);
const beakMat = new THREE.MeshLambertMaterial({ color: 0xf5a623 });
const beak = new THREE.Mesh(beakGeo, beakMat);
beak.position.set(0, 1.47, 0.42);
beak.rotation.x = Math.PI / 2;
penguinGroup.add(beak);

// Wings - wider and more visible
const wingGeo = new THREE.SphereGeometry(0.18, 16, 12);
const wingMat = new THREE.MeshLambertMaterial({ color: 0x16163a });
const leftWing = new THREE.Mesh(wingGeo, wingMat);
leftWing.scale.set(0.4, 1.5, 0.65);
leftWing.position.set(-0.52, 0.78, 0.05);
leftWing.rotation.z = 0.4;
penguinGroup.add(leftWing);

const rightWing = new THREE.Mesh(wingGeo.clone(), wingMat);
rightWing.scale.set(0.4, 1.5, 0.65);
rightWing.position.set(0.52, 0.78, 0.05);
rightWing.rotation.z = -0.4;
penguinGroup.add(rightWing);

// Feet - larger and more visible
const footGeo = new THREE.SphereGeometry(0.14, 14, 10);
const footMat = new THREE.MeshLambertMaterial({ color: 0xf5a623 });
const leftFoot = new THREE.Mesh(footGeo, footMat);
leftFoot.scale.set(1, 0.45, 1.6);
leftFoot.position.set(-0.2, 0.07, 0.05);
penguinGroup.add(leftFoot);

const rightFoot = new THREE.Mesh(footGeo.clone(), footMat);
rightFoot.scale.set(1, 0.45, 1.6);
rightFoot.position.set(0.2, 0.07, 0.05);
penguinGroup.add(rightFoot);

// Penguin shadow
const shadowGeo = new THREE.CircleGeometry(0.5, 24);
const shadowMat = new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.25 });
const shadow = new THREE.Mesh(shadowGeo, shadowMat);
shadow.rotation.x = -Math.PI / 2;
shadow.position.y = 0.01;
penguinGroup.add(shadow);

// ---- Animation ----
function updateScene(t) {
  const progress = t / DURATION;

  // Waddle: ~2s per cycle
  const waddleFreq = 2.0;
  const phase = (t % waddleFreq) / waddleFreq * Math.PI * 2;

  // Body sway (rotation + lateral shift for pronounced waddle)
  const swayAngle = Math.sin(phase) * 0.24;
  const swayX = Math.sin(phase) * 0.08;
  penguinGroup.rotation.z = swayAngle;

  // Bob
  const bobAmount = Math.abs(Math.sin(phase * 2)) * 0.05;
  penguinGroup.position.y = bobAmount;
  penguinGroup.position.x = 1.3 + swayX;

  // Feet
  const stepA = Math.sin(phase * 2);
  const stepB = Math.sin(phase * 2 + Math.PI);
  leftFoot.position.z = 0.05 + stepA * 0.18;
  leftFoot.position.y = 0.07 + Math.max(0, stepA) * 0.07;
  rightFoot.position.z = 0.05 + stepB * 0.18;
  rightFoot.position.y = 0.07 + Math.max(0, stepB) * 0.07;

  // Wings
  leftWing.rotation.z = 0.4 + Math.sin(phase) * 0.2;
  rightWing.rotation.z = -0.4 - Math.sin(phase) * 0.2;

  // Forward drift
  penguinGroup.position.z = progress * 0.6;

  // Head
  head.rotation.z = Math.sin(phase) * 0.1;
  head.rotation.x = Math.sin(phase * 2) * 0.05;

  // Camera
  const camX = -0.2 + progress * 0.4;
  const camY = 2.0 - progress * 0.15;
  const camZ = 5.0 - progress * 0.3;
  camera.position.set(camX, camY, camZ);
  camera.lookAt(0.2, 0.8, 0.2);
}

// ---- API ----
function seek(seconds) {
  const t = Math.max(0, Math.min(seconds, DURATION));
  updateScene(t);
  renderer.render(scene, camera);
}

function pause() {}

function getCameraState() {
  return {
    position: [camera.position.x, camera.position.y, camera.position.z],
    quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w],
    fov: camera.fov
  };
}

window.reconstruction = { pause, seek, getCameraState };

seek(0);
