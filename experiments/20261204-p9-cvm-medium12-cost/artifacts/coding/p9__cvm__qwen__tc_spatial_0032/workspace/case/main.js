import * as THREE from '../vendor/three.module.js';

const W = 960, H = 544, FPS = 24, FRAMES = 124;

// --- Renderer ---
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(W, H);
renderer.setPixelRatio(1);
document.body.appendChild(renderer.domElement);

// --- Scene ---
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x87CEEB);
scene.fog = new THREE.Fog(0x87CEEB, 22, 55);

// --- Camera ---
const camera = new THREE.PerspectiveCamera(50, W / H, 0.1, 200);

// --- Lights ---
const ambient = new THREE.AmbientLight(0xffffff, 0.6);
scene.add(ambient);
const sun = new THREE.DirectionalLight(0xfff5d6, 1.0);
sun.position.set(6, 15, 8);
scene.add(sun);
const fillLight = new THREE.DirectionalLight(0xa0c0e0, 0.35);
fillLight.position.set(-5, 4, -4);
scene.add(fillLight);

// --- Ground (curved green meadow) ---
const groundGeo = new THREE.CircleGeometry(30, 64);
const ground = new THREE.Mesh(
  groundGeo,
  new THREE.MeshLambertMaterial({ color: 0x4a8f2e })
);
ground.rotation.x = -Math.PI / 2;
ground.position.y = -0.05;
scene.add(ground);

// Add some darker patches on the ground for visual interest
const patchMat = new THREE.MeshLambertMaterial({ color: 0x3d7a24 });
const patchPositions = [[-4, -0.02, -2], [5, -0.02, 3], [-7, -0.02, 5], [3, -0.02, -5], [8, -0.02, -1]];
for (const [px, py, pz] of patchPositions) {
  const patch = new THREE.Mesh(new THREE.CircleGeometry(1.5 + Math.abs(px) * 0.2, 16), patchMat);
  patch.rotation.x = -Math.PI / 2;
  patch.position.set(px, py, pz);
  scene.add(patch);
}

// --- Clouds (fluffy white) ---
function makeCloud(x, y, z, scale) {
  const g = new THREE.Group();
  const mat = new THREE.MeshLambertMaterial({ color: 0xf0f0f0 });
  const spheres = [
    [0, 0, 0, 1.0], [0.9, 0.1, 0.1, 0.75], [-0.8, 0.05, -0.1, 0.7],
    [0.4, 0.45, 0, 0.65], [-0.4, 0.4, 0.05, 0.6], [0, 0.2, 0.5, 0.5],
    [0, 0.15, -0.5, 0.45], [0.6, 0.3, 0.3, 0.4], [-0.5, 0.3, -0.3, 0.4]
  ];
  for (const [sx, sy, sz, sr] of spheres) {
    const m = new THREE.Mesh(new THREE.SphereGeometry(sr, 14, 10), mat);
    m.position.set(sx, sy, sz);
    g.add(m);
  }
  g.position.set(x, y, z);
  g.scale.setScalar(scale);
  return g;
}
const cloud1 = makeCloud(-9, 14, -13, 1.5);
const cloud2 = makeCloud(10, 16, -15, 1.2);
const cloud3 = makeCloud(6, 11, -10, 1.0);
const cloud4 = makeCloud(-11, 12, -9, 0.8);
scene.add(cloud1, cloud2, cloud3, cloud4);

// Soft shadow under sheep (grounding)
const sheepShadow = new THREE.Mesh(
  new THREE.CircleGeometry(2.0, 32),
  new THREE.MeshBasicMaterial({ color: 0x2d5e1a, transparent: true, opacity: 0.35 })
);
sheepShadow.rotation.x = -Math.PI / 2;
sheepShadow.position.set(0, 0.01, 0);
scene.add(sheepShadow);

// Soft shadow under balloon (floating height cue)
const balloonShadow = new THREE.Mesh(
  new THREE.CircleGeometry(1.6, 32),
  new THREE.MeshBasicMaterial({ color: 0x2d5e1a, transparent: true, opacity: 0.2 })
);
balloonShadow.rotation.x = -Math.PI / 2;
balloonShadow.position.set(0, 0.02, 0);
scene.add(balloonShadow);

// --- Hot Air Balloon ---
function createBalloon() {
  const group = new THREE.Group();

  // Envelope using LatheGeometry for classic balloon shape
  const profile = [];
  const N = 64;
  for (let i = 0; i <= N; i++) {
    const t = i / N; // 0 = bottom (mouth), 1 = top
    const y = t * 7.0;
    let r;
    if (t < 0.04) {
      // Mouth opening
      r = 0.6 + 0.4 * (t / 0.04);
    } else if (t < 0.12) {
      // Quick transition to body
      const u = (t - 0.04) / 0.08;
      r = 1.0 + 1.0 * u;
    } else if (t < 0.60) {
      // Main body - wide, classic balloon shape
      const u = (t - 0.12) / 0.48;
      // Use a super-ellipse-like shape
      r = 2.0 * Math.pow(Math.sin(Math.min(u * 1.1, 1.0) * Math.PI * 0.5), 0.85);
      r = Math.max(r, 1.0);
    } else {
      // Taper to top
      const u = (t - 0.60) / 0.40;
      r = 2.0 * Math.pow(1 - u, 1.2) * 0.7;
      r = Math.max(r, 0.05);
    }
    profile.push(new THREE.Vector2(r, y));
  }

  const envGeo = new THREE.LatheGeometry(profile, 48);

  // Striped texture
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = 128;
  const ctx = canvas.getContext('2d');
  const colors = ['#d94040', '#f5c842', '#4a9e5c', '#4a7ec8', '#e08830', '#8b5ea0', '#d94040', '#f5c842'];
  const sw = canvas.width / colors.length;
  for (let i = 0; i < colors.length; i++) {
    ctx.fillStyle = colors[i];
    ctx.fillRect(i * sw, 0, sw + 2, canvas.height);
  }
  // Subtle highlight band
  const grad = ctx.createLinearGradient(0, 0, 0, canvas.height);
  grad.addColorStop(0, 'rgba(255,255,255,0.15)');
  grad.addColorStop(0.5, 'rgba(255,255,255,0)');
  grad.addColorStop(1, 'rgba(0,0,0,0.1)');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  const stripeTex = new THREE.CanvasTexture(canvas);
  stripeTex.wrapS = THREE.RepeatWrapping;
  stripeTex.wrapT = THREE.ClampToEdgeWrapping;

  const envMat = new THREE.MeshLambertMaterial({ map: stripeTex });
  const envelope = new THREE.Mesh(envGeo, envMat);
  group.add(envelope);

  // Skirt (gores below envelope)
  const skirt = new THREE.Mesh(
    new THREE.CylinderGeometry(0.65, 0.85, 1.0, 16, 1, true),
    new THREE.MeshLambertMaterial({ color: 0xc49828, side: THREE.DoubleSide })
  );
  skirt.position.y = -0.5;
  group.add(skirt);

  // Burner ring
  const burnerRing = new THREE.Mesh(
    new THREE.TorusGeometry(0.5, 0.06, 8, 16),
    new THREE.MeshLambertMaterial({ color: 0x333333 })
  );
  burnerRing.rotation.x = Math.PI / 2;
  burnerRing.position.y = -1.0;
  group.add(burnerRing);

  // Ropes (4 lines from skirt to basket)
  const ropeMat = new THREE.LineBasicMaterial({ color: 0x3a3a3a });
  const ropeOffsets = [
    [0.5, 0.5], [-0.5, 0.5], [0.5, -0.5], [-0.5, -0.5]
  ];
  for (const [rx, rz] of ropeOffsets) {
    const geo = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(rx, -1.0, rz),
      new THREE.Vector3(rx * 0.7, -2.5, rz * 0.7)
    ]);
    group.add(new THREE.Line(geo, ropeMat));
  }

  // Basket
  const basketW = 1.3, basketH = 0.8, basketD = 1.3;
  const basket = new THREE.Mesh(
    new THREE.BoxGeometry(basketW, basketH, basketD),
    new THREE.MeshLambertMaterial({ color: 0x8B6932 })
  );
  basket.position.y = -2.9;
  group.add(basket);

  // Basket rim
  const rim = new THREE.Mesh(
    new THREE.BoxGeometry(basketW + 0.12, 0.12, basketD + 0.12),
    new THREE.MeshLambertMaterial({ color: 0x5C4218 })
  );
  rim.position.y = -2.48;
  group.add(rim);

  // Basket weave lines (horizontal)
  const weaveMat = new THREE.LineBasicMaterial({ color: 0x6B4E1F });
  for (let y = -2.7; y <= -2.55; y += 0.15) {
    const wGeo = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(-basketW/2, y, -basketD/2),
      new THREE.Vector3(basketW/2, y, -basketD/2),
      new THREE.Vector3(basketW/2, y, basketD/2),
      new THREE.Vector3(-basketW/2, y, basketD/2),
      new THREE.Vector3(-basketW/2, y, -basketD/2)
    ]);
    group.add(new THREE.Line(wGeo, weaveMat));
  }

  return group;
}

// --- Sheep ---
function createSheep() {
  const group = new THREE.Group();
  const woolMat = new THREE.MeshLambertMaterial({ color: 0xf5f2e8 });
  const darkMat = new THREE.MeshLambertMaterial({ color: 0x1c1c1c });

  // Body - main fluffy mass
  const body = new THREE.Mesh(new THREE.SphereGeometry(1.1, 20, 16), woolMat);
  body.scale.set(1.5, 1.15, 1.25);
  body.position.y = 1.5;
  group.add(body);

  // Woolly bumps around the body for fluffy look
  const bumps = [
    [0.0, 0.7, 0.0, 0.65], [0.5, 0.6, 0.3, 0.55], [-0.5, 0.65, 0.2, 0.5],
    [0.3, 0.5, -0.5, 0.5], [-0.4, 0.5, -0.4, 0.5], [0.7, 0.2, 0.1, 0.5],
    [-0.7, 0.3, -0.1, 0.5], [0.2, -0.5, 0.5, 0.45], [-0.3, -0.5, -0.5, 0.45],
    [0.5, 0.3, 0.6, 0.4], [-0.5, 0.2, 0.5, 0.4], [0.0, 0.7, 0.5, 0.4],
    [0.0, 0.7, -0.5, 0.4]
  ];
  for (const [bx, by, bz, br] of bumps) {
    const bump = new THREE.Mesh(new THREE.SphereGeometry(br, 12, 10), woolMat);
    bump.position.set(bx * 1.3, by + 1.5, bz * 1.2);
    group.add(bump);
  }

  // Head - dark, slightly elongated
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.5, 16, 12), darkMat);
  head.position.set(1.75, 1.95, 0);
  head.scale.set(1.0, 1.15, 0.85);
  group.add(head);

  // Muzzle (slightly lighter)
  const muzzleMat = new THREE.MeshLambertMaterial({ color: 0x2a2a2a });
  const muzzle = new THREE.Mesh(new THREE.SphereGeometry(0.28, 10, 8), muzzleMat);
  muzzle.position.set(2.15, 1.8, 0);
  muzzle.scale.set(0.85, 0.7, 0.85);
  group.add(muzzle);

  // Nose
  const noseMat = new THREE.MeshLambertMaterial({ color: 0x444444 });
  const nose = new THREE.Mesh(new THREE.SphereGeometry(0.08, 6, 4), noseMat);
  nose.position.set(2.35, 1.75, 0);
  group.add(nose);

  // Eyes - small white with black pupil
  const eyeWhite = new THREE.MeshBasicMaterial({ color: 0xffffff });
  const eyeBlack = new THREE.MeshBasicMaterial({ color: 0x111111 });
  const eyeL = new THREE.Mesh(new THREE.SphereGeometry(0.09, 6, 4), eyeWhite);
  eyeL.position.set(2.1, 2.1, 0.25);
  group.add(eyeL);
  const pupilL = new THREE.Mesh(new THREE.SphereGeometry(0.05, 6, 4), eyeBlack);
  pupilL.position.set(2.18, 2.12, 0.28);
  group.add(pupilL);
  const eyeR = new THREE.Mesh(new THREE.SphereGeometry(0.09, 6, 4), eyeWhite);
  eyeR.position.set(2.1, 2.1, -0.25);
  group.add(eyeR);
  const pupilR = new THREE.Mesh(new THREE.SphereGeometry(0.05, 6, 4), eyeBlack);
  pupilR.position.set(2.18, 2.12, -0.28);
  group.add(pupilR);

  // Ears - floppy
  const earGeo = new THREE.SphereGeometry(0.22, 10, 8);
  const earL = new THREE.Mesh(earGeo, darkMat);
  earL.position.set(1.65, 2.3, 0.42);
  earL.scale.set(1.0, 0.5, 1.5);
  group.add(earL);
  const earR = new THREE.Mesh(earGeo, darkMat);
  earR.position.set(1.65, 2.3, -0.42);
  earR.scale.set(1.0, 0.5, 1.5);
  group.add(earR);

  // Legs - 4 dark legs
  const legGeo = new THREE.CylinderGeometry(0.1, 0.08, 1.0, 8);
  const legOffsets = [
    [0.55, 0.5, 0.55], [0.55, 0.5, -0.55],
    [-0.55, 0.5, 0.55], [-0.55, 0.5, -0.55]
  ];
  for (const [lx, ly, lz] of legOffsets) {
    const leg = new THREE.Mesh(legGeo, darkMat);
    leg.position.set(lx, ly, lz);
    group.add(leg);
    // Hoof
    const hoof = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.11, 0.08, 8), darkMat);
    hoof.position.set(lx, 0.02, lz);
    group.add(hoof);
  }

  // Tail - small fluffy
  const tail = new THREE.Mesh(new THREE.SphereGeometry(0.22, 10, 8), woolMat);
  tail.position.set(-1.65, 1.65, 0);
  group.add(tail);

  return group;
}

// --- Place objects ---
const balloon = createBalloon();
balloon.scale.setScalar(1.05);
balloon.position.set(0, 10, 0);
scene.add(balloon);

const sheep = createSheep();
sheep.scale.setScalar(1.25);
sheep.position.set(0, 0, 0);
sheep.rotation.y = -0.25;
scene.add(sheep);

// Collect sheep body parts for breathing
const sheepBodyParts = [];
sheep.traverse(obj => {
  if (obj.isMesh && obj.material && obj.material.color) {
    const hex = obj.material.color.getHex();
    if (hex === 0xf5f2e8) {
      sheepBodyParts.push(obj);
      obj.userData.ox = obj.scale.x;
      obj.userData.oy = obj.scale.y;
      obj.userData.oz = obj.scale.z;
    }
  }
});

// --- Update function ---
function updateScene(t) {
  // Balloon: gentle floating bob (smooth, slow, deterministic)
  balloon.position.y = 10 + 0.5 * Math.sin(t * 0.8);
  balloon.position.x = 0.6 * Math.sin(t * 0.3 + 0.4);
  balloon.position.z = 0.35 * Math.cos(t * 0.22);
  balloon.rotation.z = 0.06 * Math.sin(t * 0.55);
  balloon.rotation.x = 0.03 * Math.cos(t * 0.4);
  balloon.rotation.y = 0.02 * Math.sin(t * 0.3);

  // Sheep: subtle breathing (deterministic - no accumulated state)
  const breathe = 1 + 0.02 * Math.sin(t * 2.2);
  sheepBodyParts.forEach(p => {
    p.scale.set(p.userData.ox * breathe, p.userData.oy * breathe, p.userData.oz * breathe);
  });

  // Sheep head slight bob
  sheep.position.y = 0.025 * Math.sin(t * 2.2);

  // Clouds drift
  cloud1.position.x = -7 + 0.4 * Math.sin(t * 0.18);
  cloud2.position.x = 8 + 0.3 * Math.cos(t * 0.14);
  cloud3.position.x = 5 + 0.35 * Math.sin(t * 0.22 + 1.0);
  cloud4.position.x = -10 + 0.25 * Math.cos(t * 0.16);

  // Balloon shadow follows balloon position, scales with height
  const balloonHeight = balloon.position.y;
  balloonShadow.position.x = balloon.position.x * 0.5;
  balloonShadow.position.z = balloon.position.z * 0.5;
  const shadowScale = 1.6 * (1.0 + 0.02 * (balloonHeight - 10));
  balloonShadow.scale.setScalar(shadowScale);
  balloonShadow.material.opacity = 0.2 * Math.max(0, 1.0 - (balloonHeight - 10) * 0.05);

  // Camera: gentle orbit, framed to include full balloon and sheep
  const camAngle = 0.1 * Math.sin(t * 0.3);
  const camDist = 15.5;
  const camY = 8.0 + 0.4 * Math.sin(t * 0.4);
  camera.position.set(
    camDist * Math.sin(camAngle),
    camY,
    camDist * Math.cos(camAngle)
  );
  camera.lookAt(0, 7.4, 0);
}

// --- API ---
let paused = false;

function seek(t) {
  updateScene(t);
  renderer.render(scene, camera);
}

function pause() {
  paused = true;
}

window.reconstruction = {
  pause,
  seek,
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
