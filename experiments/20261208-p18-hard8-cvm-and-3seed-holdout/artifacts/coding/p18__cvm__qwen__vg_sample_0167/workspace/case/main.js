import * as THREE from '../vendor/three.module.js';

const W = 960, H = 544, FPS = 24, FRAMES = 124, DURATION = (FRAMES - 1) / FPS;

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H);
renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.4;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xfde8c8);
scene.fog = new THREE.Fog(0xfde8c8, 6, 18);

const camera = new THREE.PerspectiveCamera(55, W / H, 0.05, 50);

const ambient = new THREE.AmbientLight(0xffe4b0, 0.7);
scene.add(ambient);
const sun = new THREE.DirectionalLight(0xffcc66, 1.9);
sun.position.set(1.5, 5, 6); sun.castShadow = true;
sun.shadow.mapSize.set(1024, 1024);
sun.shadow.camera.near = 0.5; sun.shadow.camera.far = 30;
sun.shadow.camera.left = -6; sun.shadow.camera.right = 6;
sun.shadow.camera.top = 6; sun.shadow.camera.bottom = -6;
sun.shadow.bias = -0.002;
scene.add(sun);
const warmFill = new THREE.PointLight(0xffbb66, 0.9, 12);
warmFill.position.set(0, 3, 0); scene.add(warmFill);
const cafeWarm = new THREE.PointLight(0xffdda0, 1.3, 6);
cafeWarm.position.set(0, 2.5, -7); scene.add(cafeWarm);

const wallMat = new THREE.MeshStandardMaterial({ color: 0x9e8060, roughness: 0.85 });
const floorMat = new THREE.MeshStandardMaterial({ color: 0x7a6a58, roughness: 0.8 });
const cartBodyMat = new THREE.MeshStandardMaterial({ color: 0x3a7a5a, roughness: 0.55 });
const cartTopMat = new THREE.MeshStandardMaterial({ color: 0x5a9a6a, roughness: 0.45 });
const boardMat = new THREE.MeshStandardMaterial({ color: 0x1a2a1a, roughness: 0.7 });
const chalkMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.4, emissive: 0xffffff, emissiveIntensity: 0.2 });
const apronMat = new THREE.MeshStandardMaterial({ color: 0xc8a870, roughness: 0.7 });
const skinMat = new THREE.MeshStandardMaterial({ color: 0xd4a070, roughness: 0.55 });
const shirtMat = new THREE.MeshStandardMaterial({ color: 0xf5f0e8, roughness: 0.65 });
const redCupMat = new THREE.MeshStandardMaterial({ color: 0xe01010, roughness: 0.03, metalness: 0.6 });
const saucerMat = new THREE.MeshStandardMaterial({ color: 0xf5f5f5, roughness: 0.08, metalness: 0.2 });
const foamMat = new THREE.MeshStandardMaterial({ color: 0xfff8e8, roughness: 0.6 });
const coffeeMat = new THREE.MeshStandardMaterial({ color: 0x3a2010, roughness: 0.3 });
const grinderMat = new THREE.MeshStandardMaterial({ color: 0x555560, roughness: 0.3, metalness: 0.5 });
const chimeMetalMat = new THREE.MeshStandardMaterial({ color: 0xd8d8e0, roughness: 0.1, metalness: 0.9 });
const ropeMat = new THREE.MeshStandardMaterial({ color: 0x7a6a4a, roughness: 0.9 });
const clothMats = [
  new THREE.MeshStandardMaterial({ color: 0x4499dd, roughness: 0.8 }),
  new THREE.MeshStandardMaterial({ color: 0xdd7744, roughness: 0.8 }),
  new THREE.MeshStandardMaterial({ color: 0x66cc55, roughness: 0.8 }),
  new THREE.MeshStandardMaterial({ color: 0xf5f5f5, roughness: 0.8 }),
  new THREE.MeshStandardMaterial({ color: 0xbb55bb, roughness: 0.8 }),
  new THREE.MeshStandardMaterial({ color: 0xffcc33, roughness: 0.8 }),
];
const counterMat = new THREE.MeshStandardMaterial({ color: 0x5a3828, roughness: 0.5 });
const counterTopMat = new THREE.MeshStandardMaterial({ color: 0x9a7a5a, roughness: 0.35 });
const steamMatBase = new THREE.MeshStandardMaterial({ color: 0xffffff, transparent: true, opacity: 0.25, roughness: 1 });
const pitcherMat = new THREE.MeshStandardMaterial({ color: 0xd0d0d8, roughness: 0.05, metalness: 0.85 });
const woodMat = new THREE.MeshStandardMaterial({ color: 0x6a4a30, roughness: 0.7 });
const hairMat = new THREE.MeshStandardMaterial({ color: 0x2a1808, roughness: 0.8 });
const pantsMat = new THREE.MeshStandardMaterial({ color: 0x2a2a3a, roughness: 0.7 });
const darkMetalMat = new THREE.MeshStandardMaterial({ color: 0x222228, roughness: 0.4, metalness: 0.5 });

// === ALLEY ===
const alleyGroup = new THREE.Group();
const floor = new THREE.Mesh(new THREE.BoxGeometry(3.4, 0.1, 16), floorMat);
floor.position.set(0, -0.05, -3); floor.receiveShadow = true; alleyGroup.add(floor);
const lw = new THREE.Mesh(new THREE.BoxGeometry(0.2, 4.5, 16), wallMat);
lw.position.set(-1.6, 2.25, -3); lw.receiveShadow = true; lw.castShadow = true; alleyGroup.add(lw);
const rw = new THREE.Mesh(new THREE.BoxGeometry(0.2, 4.5, 16), wallMat);
rw.position.set(1.6, 2.25, -3); rw.receiveShadow = true; rw.castShadow = true; alleyGroup.add(rw);
const bw = new THREE.Mesh(new THREE.BoxGeometry(3.4, 4.5, 0.2), wallMat);
bw.position.set(0, 2.25, -10); bw.receiveShadow = true; alleyGroup.add(bw);
const cf = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.12, 3.5), new THREE.MeshStandardMaterial({ color: 0x8a7060, roughness: 0.6 }));
cf.position.set(0, -0.04, -8.8); cf.receiveShadow = true; alleyGroup.add(cf);
const cc = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.1, 3.5), new THREE.MeshStandardMaterial({ color: 0x8a7a65, roughness: 0.8 }));
cc.position.set(0, 2.8, -8.8); alleyGroup.add(cc);
const wf = new THREE.Mesh(new THREE.BoxGeometry(0.9, 1.1, 0.04), new THREE.MeshStandardMaterial({ color: 0x4a3a28, roughness: 0.7 }));
wf.position.set(0, 2.0, -9.87); alleyGroup.add(wf);
const win = new THREE.Mesh(new THREE.BoxGeometry(0.8, 1.0, 0.05), new THREE.MeshStandardMaterial({ color: 0xffeebb, emissive: 0xffdd88, emissiveIntensity: 0.6 }));
win.position.set(0, 2.0, -9.85); alleyGroup.add(win);
scene.add(alleyGroup);

// === LAUNDRY ===
const laundryGroup = new THREE.Group();
function buildLaundryLine(z, y, n) {
  const rope = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 3.2, 6), ropeMat);
  rope.rotation.z = Math.PI / 2; rope.position.set(0, y, z);
  laundryGroup.add(rope);
  for (let i = 0; i < n; i++) {
    const x = -1.2 + i * (2.4 / (n - 1));
    const cm = clothMats[i % clothMats.length];
    const w = 0.35 + (i % 3) * 0.05, h = 0.5 + (i % 2) * 0.12;
    const cloth = new THREE.Mesh(new THREE.BoxGeometry(w, h, 0.03), cm);
    cloth.position.set(x, y - h / 2 - 0.06, z);
    cloth.castShadow = true; cloth.userData.clothIdx = i;
    laundryGroup.add(cloth);
    const pin = new THREE.Mesh(new THREE.BoxGeometry(0.025, 0.04, 0.025), new THREE.MeshStandardMaterial({ color: 0xcc9944 }));
    pin.position.set(x, y - 0.05, z); laundryGroup.add(pin);
  }
}
buildLaundryLine(3.5, 2.0, 5);
buildLaundryLine(4.2, 1.8, 5);
buildLaundryLine(2.8, 2.2, 4);
scene.add(laundryGroup);

// === CARTS ===
function buildCart(x, z, ry) {
  const g = new THREE.Group();
  const body = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.65, 0.9), cartBodyMat);
  body.position.y = 0.325; body.castShadow = true; g.add(body);
  const aw = new THREE.Mesh(new THREE.BoxGeometry(0.65, 0.04, 1.0), cartTopMat);
  aw.position.y = 0.7; aw.castShadow = true; g.add(aw);
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.01, 0.01, 0.35, 4), woodMat);
    pole.position.set(sx * 0.3, 0.52, sz * 0.45); g.add(pole);
  }
  for (const sx of [-1, 1]) {
    const wh = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 0.04, 12), darkMetalMat);
    wh.rotation.z = Math.PI / 2; wh.position.set(sx * 0.3, 0.08, 0.3); g.add(wh);
  }
  for (let i = 0; i < 4; i++) {
    const s = new THREE.Mesh(new THREE.SphereGeometry(0.035, 6, 6), steamMatBase.clone());
    s.userData.baseY = 0.75 + i * 0.12;
    s.userData.baseX = (i % 2 === 0 ? 0.06 : -0.06);
    s.userData.steamIdx = i;
    g.add(s);
  }
  g.position.set(x, 0, z); g.rotation.y = ry; scene.add(g);
  return g;
}
const cart1 = buildCart(-1.15, 0.5, 0.15);
const cart2 = buildCart(1.15, -1.2, -0.1);
const cart3 = buildCart(-1.15, -3.0, 0.1);

// === CHALK BOARD ===
function buildMenuBoard() {
  const g = new THREE.Group();
  const frame = new THREE.Mesh(new THREE.BoxGeometry(0.85, 1.1, 0.05), new THREE.MeshStandardMaterial({ color: 0x3a2a1a, roughness: 0.7 }));
  frame.position.y = 1.3; frame.castShadow = true; g.add(frame);
  const surf = new THREE.Mesh(new THREE.BoxGeometry(0.75, 1.0, 0.02), boardMat);
  surf.position.set(0, 1.3, 0.03); g.add(surf);
  [0.5, 0.4, 0.45, 0.35, 0.42, 0.3].forEach((lw2, i) => {
    const line = new THREE.Mesh(new THREE.BoxGeometry(lw2, 0.025, 0.01), chalkMat);
    line.position.set(-0.05, 1.65 - i * 0.14, 0.045); g.add(line);
  });
  const title = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.035, 0.01), chalkMat);
  title.position.set(0, 1.72, 0.045); g.add(title);
  for (const sx of [-1, 1]) {
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.015, 0.02, 0.75, 6), woodMat);
    leg.position.set(sx * 0.35, 0.375, 0); leg.castShadow = true; g.add(leg);
  }
  g.position.set(1.2, 0, -4.0); g.rotation.y = -0.35; scene.add(g);
}
buildMenuBoard();

// === COUNTER ===
const counterBody = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.85, 0.5), counterMat);
counterBody.position.set(0, 0.425, -7.8); counterBody.castShadow = true; counterBody.receiveShadow = true;
scene.add(counterBody);
const counterTop = new THREE.Mesh(new THREE.BoxGeometry(2.3, 0.06, 0.55), counterTopMat);
counterTop.position.set(0, 0.88, -7.8); counterTop.receiveShadow = true; scene.add(counterTop);

// === BARISTA ===
const baristaGroup = new THREE.Group();
{
  const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.17, 0.5, 8), shirtMat);
  torso.position.y = 0.6; torso.castShadow = true; baristaGroup.add(torso);
  const apron = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.48, 0.035), apronMat);
  apron.position.set(0, 0.55, 0.16); baristaGroup.add(apron);
  const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.045, 0.08, 6), skinMat);
  neck.position.y = 0.9; baristaGroup.add(neck);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.085, 12, 10), skinMat);
  head.position.y = 1.02; head.castShadow = true; baristaGroup.add(head);
  const hair = new THREE.Mesh(new THREE.SphereGeometry(0.09, 12, 6, 0, Math.PI * 2, 0, Math.PI * 0.42), hairMat);
  hair.position.y = 1.05; baristaGroup.add(hair);
  const lArm = new THREE.Group();
  const lU = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, 0.2, 6), shirtMat); lU.position.y = -0.1; lArm.add(lU);
  const lF = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.028, 0.18, 6), skinMat); lF.position.set(0, -0.24, 0.04); lF.rotation.x = -0.25; lArm.add(lF);
  const lH = new THREE.Mesh(new THREE.SphereGeometry(0.025, 6, 6), skinMat); lH.position.set(0, -0.33, 0.06); lArm.add(lH);
  lArm.position.set(-0.16, 0.8, 0.08); lArm.name = 'baristaLArm'; baristaGroup.add(lArm);
  const rArm = new THREE.Group();
  const rU = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, 0.2, 6), shirtMat); rU.position.y = -0.1; rArm.add(rU);
  const rF = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.028, 0.18, 6), skinMat); rF.position.set(0, -0.24, 0.04); rF.rotation.x = -0.25; rArm.add(rF);
  const rH = new THREE.Mesh(new THREE.SphereGeometry(0.025, 6, 6), skinMat); rH.position.set(0, -0.33, 0.06); rArm.add(rH);
  rArm.position.set(0.16, 0.8, 0.08); rArm.name = 'baristaRArm'; baristaGroup.add(rArm);
  for (const sx of [-1, 1]) {
    const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 0.35, 6), pantsMat);
    leg.position.set(sx * 0.07, 0.175, 0); baristaGroup.add(leg);
  }
  baristaGroup.position.set(0.15, 0, -8.4); baristaGroup.rotation.y = -0.35;
  scene.add(baristaGroup);
}
const baristaLArm = baristaGroup.getObjectByName('baristaLArm');
const baristaRArm = baristaGroup.getObjectByName('baristaRArm');

// === GRINDER ===
const grinderGroup = new THREE.Group();
{
  const base = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.1, 0.07), grinderMat); base.position.y = 0.05; grinderGroup.add(base);
  const hop = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.03, 0.05, 8), darkMetalMat); hop.position.y = 0.13; grinderGroup.add(hop);
  const hA = new THREE.Group();
  const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.005, 0.005, 0.045, 4), grinderMat);
  arm.position.set(0.022, 0, 0); arm.rotation.z = -0.5; hA.add(arm);
  const knob = new THREE.Mesh(new THREE.SphereGeometry(0.01, 6, 6), darkMetalMat); knob.position.set(0.045, 0.012, 0); hA.add(knob);
  hA.position.y = 0.18; hA.name = 'grinderHandle'; grinderGroup.add(hA);
  grinderGroup.position.set(-0.35, 0.91, -7.8);
  scene.add(grinderGroup);
}
const grinderHandle = grinderGroup.getObjectByName('grinderHandle');

// === RED CUP + SAUCER ===
const cupGroup = new THREE.Group();
{
  const saucer = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.12, 0.015, 20), saucerMat);
  saucer.receiveShadow = true; cupGroup.add(saucer);
  const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.05, 0.085, 20), redCupMat);
  cup.position.y = 0.05; cup.castShadow = true; cup.name = 'redCup'; cupGroup.add(cup);
  const ch = new THREE.Mesh(new THREE.TorusGeometry(0.025, 0.006, 8, 14, Math.PI * 1.2), redCupMat);
  ch.position.set(0.06, 0.05, 0); ch.rotation.y = Math.PI / 2; cupGroup.add(ch);
  const cof = new THREE.Mesh(new THREE.CircleGeometry(0.055, 20), coffeeMat);
  cof.rotation.x = -Math.PI / 2; cof.position.y = 0.092; cof.name = 'coffeeSurf'; cupGroup.add(cof);
  const rosette = new THREE.Group(); rosette.name = 'rosette';
  const stem = new THREE.Mesh(new THREE.BoxGeometry(0.005, 0.004, 0.055), foamMat); rosette.add(stem);
  for (let i = 0; i < 8; i++) {
    const z = -0.025 + i * 0.007;
    for (const s of [-1, 1]) {
      const leaf = new THREE.Mesh(new THREE.SphereGeometry(0.011, 6, 6), foamMat);
      leaf.position.set(s * (0.013 - i * 0.001), 0.004, z);
      leaf.scale.set(1.1, 0.55, 2.4); rosette.add(leaf);
    }
  }
  const heart = new THREE.Mesh(new THREE.SphereGeometry(0.009, 6, 6), foamMat);
  heart.position.set(0, 0.005, -0.03); heart.scale.set(1.5, 0.85, 0.95); rosette.add(heart);
  rosette.position.y = 0.096; rosette.visible = false; cupGroup.add(rosette);
  cupGroup.position.set(0.15, 0.91, -7.7);
  scene.add(cupGroup);
}
const redCup = cupGroup.getObjectByName('redCup');
const coffeeSurf = cupGroup.getObjectByName('coffeeSurf');
const rosette = cupGroup.getObjectByName('rosette');

// === PITCHER ===
const pitcherGroup = new THREE.Group();
{
  const body = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.04, 0.09, 12), pitcherMat); body.position.y = 0.045; pitcherGroup.add(body);
  const spout = new THREE.Mesh(new THREE.ConeGeometry(0.015, 0.035, 8), pitcherMat); spout.position.set(0.03, 0.08, 0); spout.rotation.z = -1.0; pitcherGroup.add(spout);
  const ph = new THREE.Mesh(new THREE.TorusGeometry(0.022, 0.004, 6, 10, Math.PI), pitcherMat); ph.position.set(-0.035, 0.045, 0); ph.rotation.y = Math.PI / 2; pitcherGroup.add(ph);
  const stream = new THREE.Mesh(new THREE.CylinderGeometry(0.002, 0.003, 0.12, 4), new THREE.MeshStandardMaterial({ color: 0xfff5e0, roughness: 0.8 }));
  stream.name = 'milkStream'; stream.position.y = -0.06; stream.visible = false; pitcherGroup.add(stream);
  pitcherGroup.position.set(0.15, 1.3, -7.55); scene.add(pitcherGroup);
}
const milkStream = pitcherGroup.getObjectByName('milkStream');

// === WIND CHIME (repositioned to be visible in final frame) ===
const chimeGroup = new THREE.Group();
{
  // Counter-level wind chime: small vertical stand with a horizontal top bar and hanging tubes
  const base = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.02, 0.1), woodMat);
  base.position.y = 0.01; chimeGroup.add(base);
  for (const sx of [-1, 1]) {
    const post = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.006, 0.3, 6), woodMat);
    post.position.set(sx * 0.07, 0.16, 0); chimeGroup.add(post);
  }
  const topBar = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.006, 0.18, 6), chimeMetalMat);
  topBar.rotation.z = Math.PI / 2; topBar.position.y = 0.31; chimeGroup.add(topBar);
  const lengths = [0.16, 0.13, 0.19, 0.11, 0.15];
  for (let i = 0; i < 5; i++) {
    const len = lengths[i];
    const tube = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, len, 8), chimeMetalMat);
    const x = -0.06 + i * 0.03;
    tube.position.set(x, 0.29 - len / 2, 0);
    tube.name = `chimeTube_${i}`; tube.castShadow = true; chimeGroup.add(tube);
    const str = new THREE.Mesh(new THREE.CylinderGeometry(0.0008, 0.0008, 0.02, 3), ropeMat);
    str.position.set(x, 0.3, 0); chimeGroup.add(str);
  }
  const clapper = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.18, 4), chimeMetalMat);
  clapper.position.set(0, 0.2, 0.012); clapper.name = 'chimeClapper'; chimeGroup.add(clapper);
  // Place chime on counter surface left of the cup, visible in final frame
  chimeGroup.position.set(-0.42, 0.91, -7.62);
  scene.add(chimeGroup);
}
const chimeTubes = [];
for (let i = 0; i < 5; i++) {
  const t = chimeGroup.getObjectByName(`chimeTube_${i}`);
  if (t) chimeTubes.push(t);
}
const chimeClapper = chimeGroup.getObjectByName('chimeClapper');

// === STEAM ===
const steamParticles = [];
[cart1, cart2, cart3].forEach(c => c.traverse(o => { if (o.userData.steamIdx !== undefined) steamParticles.push(o); }));

// === CAMERA ===
const camKeys = [
  { t: 0.0,   pos: [0, 1.9, 4.5],     look: [0, 1.5, 1],      fov: 60 },
  { t: 0.8,   pos: [0, 1.8, 3.0],     look: [0, 1.4, -1],     fov: 57 },
  { t: 1.6,   pos: [0.1, 1.65, 0.5],  look: [0, 1.2, -3],     fov: 54 },
  { t: 2.4,   pos: [0.2, 1.5, -1.8],  look: [0.2, 1.1, -5],   fov: 51 },
  { t: 3.2,   pos: [0.25, 1.4, -4.5], look: [0.2, 1.0, -7.5], fov: 48 },
  { t: 4.0,   pos: [0.2, 1.3, -6.2],  look: [0.1, 0.95, -7.7],fov: 44 },
  { t: 4.7,   pos: [0.05, 1.12, -6.7],look: [-0.15, 0.95, -7.6],fov: 48 },
  { t: 5.17,  pos: [0.0, 1.08, -6.65],look: [-0.18, 0.92, -7.6],fov: 48 },
];

function smoothstep(t) { return t * t * (3 - 2 * t); }
function lerp(a, b, t) { return a + (b - a) * t; }
function lerpV3(a, b, t) { return [lerp(a[0],b[0],t), lerp(a[1],b[1],t), lerp(a[2],b[2],t)]; }

function getCameraAt(time) {
  let i = 0;
  while (i < camKeys.length - 2 && camKeys[i + 1].t <= time) i++;
  const k0 = camKeys[i], k1 = camKeys[i + 1];
  let f = Math.max(0, Math.min(1, (time - k0.t) / (k1.t - k0.t)));
  f = smoothstep(f);
  return { pos: lerpV3(k0.pos, k1.pos, f), look: lerpV3(k0.look, k1.look, f), fov: lerp(k0.fov, k1.fov, f) };
}

function seek(time) {
  time = Math.max(0, Math.min(DURATION, time));

  const cam = getCameraAt(time);
  camera.position.set(cam.pos[0], cam.pos[1], cam.pos[2]);
  camera.fov = cam.fov;
  camera.lookAt(new THREE.Vector3(cam.look[0], cam.look[1], cam.look[2]));
  camera.updateProjectionMatrix();

  laundryGroup.children.forEach(child => {
    if (child.userData.clothIdx !== undefined) {
      const ci = child.userData.clothIdx;
      child.rotation.x = Math.sin(time * 1.8 + ci * 0.5) * 0.05;
      child.rotation.z = Math.cos(time * 1.2 + ci * 0.7) * 0.03;
    }
  });

  steamParticles.forEach((p, idx) => {
    const phase = (time * 0.6 + idx * 0.45) % 1;
    p.position.y = p.userData.baseY + phase * 0.45;
    p.position.x = p.userData.baseX + Math.sin(phase * 9 + idx * 1.3) * 0.025;
    p.scale.setScalar(0.4 + phase);
    p.material.opacity = 0.22 * (1 - phase);
  });

  if (baristaLArm) {
    if (time < 3.2) { baristaLArm.rotation.x = -0.5 + Math.sin(time * 10) * 0.35; baristaLArm.rotation.z = 0.25; }
    else { baristaLArm.rotation.x = -0.15; baristaLArm.rotation.z = 0; }
  }
  if (baristaRArm) {
    if (time < 3.2) { baristaRArm.rotation.x = -0.15; baristaRArm.rotation.z = -0.1; }
    else if (time < 4.3) { const pt = (time - 3.2) / 1.1; baristaRArm.rotation.x = -0.45 - pt * 0.35; baristaRArm.rotation.z = -0.25 - pt * 0.1; }
    else { baristaRArm.rotation.x = -0.1; baristaRArm.rotation.z = 0; }
  }
  if (grinderHandle) grinderHandle.rotation.y = time < 3.2 ? time * 12 : 38.4;

  if (time >= 3.2 && time < 4.3) {
    const pt = (time - 3.2) / 1.1;
    pitcherGroup.position.set(0.15, 1.3 - pt * 0.12, -7.55);
    pitcherGroup.rotation.z = -0.25 - pt * 0.35;
    if (milkStream) { milkStream.visible = true; const sl = 0.08 + pt * 0.1; milkStream.scale.y = sl / 0.12; milkStream.position.y = -0.05 - sl / 2; }
  } else {
    pitcherGroup.position.set(0.15, 1.3, -7.55); pitcherGroup.rotation.z = 0;
    if (milkStream) milkStream.visible = false;
  }

  if (time < 4.3) { cupGroup.position.y = 0.91; }
  else if (time < 4.55) {
    const ft = (time - 4.3) / 0.25;
    cupGroup.position.y = 0.91 + 0.06 * (1 - ft) * (1 - ft);
    if (ft > 0.85) cupGroup.position.y += Math.sin((ft - 0.85) * 18) * 0.002;
  } else { cupGroup.position.y = 0.91; }

  if (rosette) {
    if (time > 4.35) { rosette.visible = true; const st = Math.min(1, (time - 4.35) / 0.4); rosette.scale.y = 1.0 - st * 0.25; }
    else rosette.visible = false;
  }

  if (coffeeSurf) {
    if (time < 3.2) coffeeSurf.material.color.setHex(0x3a2010);
    else if (time < 4.3) { const mt = (time - 3.2) / 1.1; coffeeSurf.material.color.setRGB(lerp(0x3a,0x9a,mt)/255, lerp(0x20,0x72,mt)/255, lerp(0x10,0x38,mt)/255); }
    else coffeeSurf.material.color.setHex(0x9a7238);
  }

  if (time > 4.5) {
    const ct = time - 4.5, damp = Math.exp(-ct * 2.5), amp = 0.06 * damp;
    chimeTubes.forEach((tube, i) => {
      const freq = 4 + i * 1.2;
      tube.rotation.x = Math.sin(ct * freq * 2.5) * amp * (1 - i * 0.08);
      tube.rotation.z = Math.cos(ct * (freq - 0.5) * 2) * amp * 0.4;
    });
    if (chimeClapper) { chimeClapper.rotation.x = Math.sin(ct * 6) * 0.04 * damp; chimeClapper.rotation.z = Math.cos(ct * 5) * 0.02 * damp; }
  } else {
    chimeTubes.forEach(t => { t.rotation.x = 0; t.rotation.z = 0; });
    if (chimeClapper) { chimeClapper.rotation.x = 0; chimeClapper.rotation.z = 0; }
  }

  renderer.render(scene, camera);
}

window.reconstruction = {
  pause() {},
  seek(t) { seek(t); },
  getCameraState() {
    return { position: [camera.position.x, camera.position.y, camera.position.z], quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w], fov: camera.fov };
  }
};

seek(0);
