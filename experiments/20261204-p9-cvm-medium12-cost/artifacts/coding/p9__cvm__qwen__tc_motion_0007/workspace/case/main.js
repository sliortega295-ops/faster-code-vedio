import * as THREE from '../vendor/three.module.js';

const FPS = 24;
const DURATION = 5.0;
const W = 960, H = 544;

// Renderer
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H);
renderer.setPixelRatio(1);
document.body.appendChild(renderer.domElement);

// Scene
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x7EC8E3);

// Camera - closer for better composition
const camera = new THREE.PerspectiveCamera(52, W / H, 0.1, 100);
camera.position.set(0, 1.6, 5.2);
camera.lookAt(0, 0.5, 0);

// Lights
const ambient = new THREE.AmbientLight(0xffffff, 0.5);
scene.add(ambient);
const dirLight = new THREE.DirectionalLight(0xfff5e0, 1.0);
dirLight.position.set(3, 6, 5);
scene.add(dirLight);
const fillLight = new THREE.DirectionalLight(0x8ec8ff, 0.3);
fillLight.position.set(-4, 3, -2);
scene.add(fillLight);

// Ground - wider, with horizon
const groundGeo = new THREE.PlaneGeometry(30, 14);
const groundMat = new THREE.MeshLambertMaterial({ color: 0x4A8C32 });
const ground = new THREE.Mesh(groundGeo, groundMat);
ground.rotation.x = -Math.PI / 2;
ground.position.y = 0;
scene.add(ground);

// Horizon strip (darker green for depth cue)
const hzGeo = new THREE.PlaneGeometry(30, 1.5);
const hzMat = new THREE.MeshLambertMaterial({ color: 0x3D7A28 });
const hz = new THREE.Mesh(hzGeo, hzMat);
hz.rotation.x = -Math.PI / 2;
hz.position.set(0, 0.001, -5);
scene.add(hz);

// ===== BALL (rolls left) =====
const BALL_R = 0.62;
const ballGeo = new THREE.SphereGeometry(BALL_R, 32, 24);
const ballMat = new THREE.MeshLambertMaterial({ color: 0xE03030 });
const ball = new THREE.Mesh(ballGeo, ballMat);
ball.position.set(4.0, BALL_R, 0.15);
scene.add(ball);

// Stripe ring to show rolling
const stripeGeo = new THREE.TorusGeometry(BALL_R * 0.95, 0.04, 8, 48);
const stripeMat = new THREE.MeshLambertMaterial({ color: 0xFFFFFF });
const stripe = new THREE.Mesh(stripeGeo, stripeMat);
stripe.rotation.x = Math.PI / 2;
ball.add(stripe);

// Second stripe at 90 deg for extra visibility
const stripe2Geo = new THREE.TorusGeometry(BALL_R * 0.95, 0.04, 8, 48);
const stripe2 = new THREE.Mesh(stripe2Geo, stripeMat);
stripe2.rotation.x = Math.PI / 2;
stripe2.rotation.y = Math.PI / 2;
ball.add(stripe2);

const BALL_START_X = 4.0;
const BALL_END_X = -4.0;
const BALL_Z = 0.15;

// ===== PUPPY (dashes right) =====
const puppyGroup = new THREE.Group();
puppyGroup.position.set(-4.0, 0, -0.15);

// Body (elongated box)
const bodyGeo = new THREE.BoxGeometry(1.4, 0.6, 0.55);
const bodyMat = new THREE.MeshLambertMaterial({ color: 0xC8843C });
const body = new THREE.Mesh(bodyGeo, bodyMat);
body.position.set(0, 0.65, 0);
puppyGroup.add(body);

// Chest/belly lighter patch
const bellyGeo = new THREE.BoxGeometry(0.7, 0.3, 0.55);
const bellyMat = new THREE.MeshLambertMaterial({ color: 0xE8C8A0 });
const belly = new THREE.Mesh(bellyGeo, bellyMat);
belly.position.set(0.25, 0.55, 0);
puppyGroup.add(belly);

// Head
const headGeo = new THREE.SphereGeometry(0.35, 24, 18);
const headMat = new THREE.MeshLambertMaterial({ color: 0xB87430 });
const head = new THREE.Mesh(headGeo, headMat);
head.position.set(0.85, 0.9, 0);
puppyGroup.add(head);

// Muzzle
const muzzleGeo = new THREE.BoxGeometry(0.3, 0.2, 0.25);
const muzzleMat = new THREE.MeshLambertMaterial({ color: 0xDEBC90 });
const muzzle = new THREE.Mesh(muzzleGeo, muzzleMat);
muzzle.position.set(1.08, 0.82, 0);
puppyGroup.add(muzzle);

// Nose
const noseGeo = new THREE.SphereGeometry(0.055, 10, 8);
const noseMat = new THREE.MeshLambertMaterial({ color: 0x1a1a1a });
const nose = new THREE.Mesh(noseGeo, noseMat);
nose.position.set(1.24, 0.85, 0);
puppyGroup.add(nose);

// Eyes
const eyeGeo = new THREE.SphereGeometry(0.055, 10, 8);
const eyeMat = new THREE.MeshLambertMaterial({ color: 0x111111 });
const eyeL = new THREE.Mesh(eyeGeo, eyeMat);
eyeL.position.set(0.98, 0.98, 0.14);
puppyGroup.add(eyeL);
const eyeR = new THREE.Mesh(eyeGeo, eyeMat);
eyeR.position.set(0.98, 0.98, -0.14);
puppyGroup.add(eyeR);

// Eye whites for visibility
const ewGeo = new THREE.SphereGeometry(0.07, 10, 8);
const ewMat = new THREE.MeshLambertMaterial({ color: 0xFFFFFF });
const ewL = new THREE.Mesh(ewGeo, ewMat);
ewL.position.set(0.98, 0.98, 0.14);
puppyGroup.add(ewL);
const ewR = new THREE.Mesh(ewGeo, ewMat);
ewR.position.set(0.98, 0.98, -0.14);
puppyGroup.add(ewR);

// Ears (floppy)
const earGeo = new THREE.ConeGeometry(0.12, 0.3, 8);
const earMat = new THREE.MeshLambertMaterial({ color: 0x905020 });
const earL = new THREE.Mesh(earGeo, earMat);
earL.position.set(0.72, 1.15, 0.2);
earL.rotation.z = 0.4;
puppyGroup.add(earL);
const earR = new THREE.Mesh(earGeo, earMat);
earR.position.set(0.72, 1.15, -0.2);
earR.rotation.z = 0.4;
puppyGroup.add(earR);

// Legs with pivot groups
const legGeo = new THREE.CylinderGeometry(0.09, 0.08, 0.4, 10);
const legMat = new THREE.MeshLambertMaterial({ color: 0xB87430 });
const pawGeo = new THREE.SphereGeometry(0.09, 10, 8);
const pawMat = new THREE.MeshLambertMaterial({ color: 0xDEBC90 });

function makeLeg(x, z) {
  const g = new THREE.Group();
  const leg = new THREE.Mesh(legGeo, legMat);
  leg.position.y = -0.2;
  g.add(leg);
  const paw = new THREE.Mesh(pawGeo, pawMat);
  paw.position.y = -0.4;
  g.add(paw);
  g.position.set(x, 0.35, z);
  puppyGroup.add(g);
  return g;
}

const fLegL = makeLeg(0.5, 0.2);
const fLegR = makeLeg(0.5, -0.2);
const bLegL = makeLeg(-0.5, 0.2);
const bLegR = makeLeg(-0.5, -0.2);

// Tail (wagging)
const tailGeo = new THREE.CylinderGeometry(0.03, 0.05, 0.4, 8);
const tailMat = new THREE.MeshLambertMaterial({ color: 0x905020 });
const tail = new THREE.Mesh(tailGeo, tailMat);
tail.position.set(-0.8, 0.85, 0);
tail.rotation.z = 0.9;
puppyGroup.add(tail);

scene.add(puppyGroup);

// ===== GROUNDING SHADOWS =====
const ballShadowGeo = new THREE.CircleGeometry(BALL_R * 1.1, 32);
const ballShadowMat = new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.28, depthWrite: false });
const ballShadow = new THREE.Mesh(ballShadowGeo, ballShadowMat);
ballShadow.rotation.x = -Math.PI / 2;
ballShadow.position.y = 0.005;
scene.add(ballShadow);

const pupShadowGeo = new THREE.PlaneGeometry(1.6, 0.7);
const pupShadowMat = new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.24, depthWrite: false });
const pupShadow = new THREE.Mesh(pupShadowGeo, pupShadowMat);
pupShadow.rotation.x = -Math.PI / 2;
pupShadow.position.y = 0.006;
scene.add(pupShadow);

const PUPPY_START_X = -4.0;
const PUPPY_END_X = 4.0;
const PUPPY_Z = -0.15;

// ===== DETERMINISTIC SEEK =====
function seek(t) {
  const frac = t / DURATION;

  // Ball: linear leftward roll
  const bx = BALL_START_X + (BALL_END_X - BALL_START_X) * frac;
  ball.position.x = bx;
  ball.position.y = BALL_R;
  ball.position.z = BALL_Z;
  // Rotation around Z for rolling (leftward = positive z-rotation)
  const dist = BALL_START_X - bx;
  ball.rotation.z = dist / BALL_R;
  ballShadow.position.x = bx;
  ballShadow.position.z = BALL_Z;

  // Puppy: linear rightward dash
  // Puppy dashes with a slight ease-in (acceleration) to read as a dash
  const dashEase = 1 - Math.pow(1 - frac, 1.35);
  const px = PUPPY_START_X + (PUPPY_END_X - PUPPY_START_X) * dashEase;
  puppyGroup.position.x = px;
  puppyGroup.position.z = PUPPY_Z;
  pupShadow.position.x = px;
  pupShadow.position.z = PUPPY_Z;

  // Running gait (4-beat trot)
  const gaitFreq = 16;
  const s1 = Math.sin(t * gaitFreq) * 0.6;
  const s2 = Math.sin(t * gaitFreq + Math.PI) * 0.6;

  fLegL.rotation.x = s1;
  fLegR.rotation.x = s2;
  bLegL.rotation.x = s2;
  bLegR.rotation.x = s1;

  // Body bob
  const bob = Math.abs(Math.sin(t * gaitFreq * 0.5)) * 0.05;
  body.position.y = 0.65 + bob;
  belly.position.y = 0.5 + bob;
  head.position.y = 0.9 + bob;
  muzzle.position.y = 0.82 + bob;
  nose.position.y = 0.85 + bob;
  eyeL.position.y = 0.98 + bob;
  eyeR.position.y = 0.98 + bob;
  ewL.position.y = 0.98 + bob;
  ewR.position.y = 0.98 + bob;
  earL.position.y = 1.15 + bob;
  earR.position.y = 1.15 + bob;
  tail.position.y = 0.85 + bob;
  fLegL.position.y = 0.35 + bob * 0.5;
  fLegR.position.y = 0.35 + bob * 0.5;
  bLegL.position.y = 0.35 + bob * 0.5;
  bLegR.position.y = 0.35 + bob * 0.5;

  // Tail wag
  tail.rotation.x = Math.sin(t * 12) * 0.45;

  // Ear flop while running
  earL.rotation.x = Math.sin(t * gaitFreq * 0.5 + 1) * 0.15;
  earR.rotation.x = Math.sin(t * gaitFreq * 0.5 + 1.5) * 0.15;

  renderer.render(scene, camera);
}

// ===== API =====
window.reconstruction = {
  pause() {},
  seek(t) {
    t = Math.max(0, Math.min(DURATION, t));
    seek(t);
  },
  getCameraState() {
    return {
      position: [camera.position.x, camera.position.y, camera.position.z],
      quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w],
      fov: camera.fov
    };
  }
};

// Initial render
seek(0);
