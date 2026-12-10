import * as THREE from '../vendor/three.module.js';

const W = 960, H = 544, FPS = 24, FRAMES = 124;
const DURATION = (FRAMES - 1) / FPS;

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(W, H);
renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x2d4f2d);
scene.fog = new THREE.Fog(0x2d4f2d, 8, 25);

const camera = new THREE.PerspectiveCamera(38, W / H, 0.1, 100);

// ─── Lights ────────────────────────────────────────────────────────────
scene.add(new THREE.AmbientLight(0x5a7a5a, 1.0));

const sunLight = new THREE.DirectionalLight(0xffeedd, 1.5);
sunLight.position.set(4, 7, 5);
sunLight.castShadow = true;
sunLight.shadow.mapSize.set(2048, 2048);
const sc = sunLight.shadow.camera;
sc.left = -8; sc.right = 8; sc.top = 8; sc.bottom = -8; sc.near = 1; sc.far = 25;
scene.add(sunLight);

const fillLight = new THREE.DirectionalLight(0x557755, 0.5);
fillLight.position.set(-4, 3, -2);
scene.add(fillLight);

const vmLight = new THREE.PointLight(0xaaddff, 1.2, 6);
vmLight.position.set(1.5, 2.0, 1.0);
scene.add(vmLight);

const warmKey = new THREE.PointLight(0xffcc88, 0.7, 6);
warmKey.position.set(-1, 2.5, 2.5);
scene.add(warmKey);

const gorillaFill = new THREE.PointLight(0x88aa88, 0.4, 4);
gorillaFill.position.set(-2, 1.5, 1.5);
scene.add(gorillaFill);

// ─── Ground ────────────────────────────────────────────────────────────
const groundGeo = new THREE.PlaneGeometry(50, 50, 32, 32);
const groundMat = new THREE.MeshStandardMaterial({ color: 0x3a5a30, roughness: 0.95 });
const ground = new THREE.Mesh(groundGeo, groundMat);
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(ground);

for (let i = 0; i < 12; i++) {
  const pg = new THREE.CircleGeometry(0.3 + (i * 7.3 % 1) * 0.3, 8);
  const pm = new THREE.MeshStandardMaterial({
    color: new THREE.Color().setHSL(0.28 + (i % 5) * 0.02, 0.4, 0.22 + (i % 3) * 0.04), roughness: 1
  });
  const p = new THREE.Mesh(pg, pm);
  p.rotation.x = -Math.PI / 2;
  p.position.set((i * 4.1 % 10) - 5, 0.005, (i * 2.7 % 8) - 4);
  scene.add(p);
}

// ─── Trees ─────────────────────────────────────────────────────────────
function makeTree(x, z, scale) {
  const g = new THREE.Group();
  const th = 3.0 * scale;
  const tg = new THREE.CylinderGeometry(0.12 * scale, 0.22 * scale, th, 8);
  const tm = new THREE.MeshStandardMaterial({ color: 0x4a3520, roughness: 0.9 });
  const trunk = new THREE.Mesh(tg, tm);
  trunk.position.y = th / 2;
  trunk.castShadow = true;
  g.add(trunk);
  for (let l = 0; l < 4; l++) {
    const r = (1.4 - l * 0.28) * scale;
    const h = (1.1 - l * 0.1) * scale;
    const fg = new THREE.ConeGeometry(r, h, 10);
    const fm = new THREE.MeshStandardMaterial({
      color: new THREE.Color().setHSL(0.28 + l * 0.02, 0.5, 0.18 + l * 0.04), roughness: 0.85
    });
    const fol = new THREE.Mesh(fg, fm);
    fol.position.y = th - 0.3 * scale + l * h * 0.55;
    fol.castShadow = true;
    g.add(fol);
  }
  g.position.set(x, 0, z);
  return g;
}

// Layered trees for depth: near, mid, far
const treeData = [
  // Far background (smaller, darker)
  [-8, -7, 0.9], [8, -8, 1.0], [-3, -9, 1.2], [3, -10, 1.1], [0, -8, 1.3],
  [-6, -8, 1.0], [6, -7, 0.9], [-1, -9, 1.1], [1, -10, 1.0],
  // Mid layer
  [-5, -5, 1.2], [5, -5, 1.3], [-7, -3, 1.1], [7, -4, 1.2],
  [-4, -6, 1.3], [4, -6, 1.2], [-2, -7, 1.1], [2, -8, 1.0],
  // Near sides (framing)
  [-6, -1, 1.0], [6, -1, 1.0], [-5, 1, 0.8], [5, 0, 0.9],
  [-7, 2, 0.7], [7, 1, 0.8]
];
const treeRefs = [];
for (let ti = 0; ti < treeData.length; ti++) {
  const [tx, tz, ts] = treeData[ti];
  const t = makeTree(tx, tz, ts);
  scene.add(t);
  treeRefs.push(t);
}

// ─── Vending Machine ───────────────────────────────────────────────────
function makeVendingMachine() {
  const g = new THREE.Group();
  const bW = 1.4, bH = 2.6, bD = 0.8;

  const body = new THREE.Mesh(
    new THREE.BoxGeometry(bW, bH, bD),
    new THREE.MeshStandardMaterial({ color: 0x2a2a38, roughness: 0.35, metalness: 0.3 })
  );
  body.position.y = bH / 2;
  body.castShadow = true;
  body.receiveShadow = true;
  g.add(body);

  // Glass front
  const glass = new THREE.Mesh(
    new THREE.PlaneGeometry(bW * 0.85, bH * 0.55),
    new THREE.MeshStandardMaterial({ color: 0x88ccff, transparent: true, opacity: 0.15, roughness: 0.05, metalness: 0.1, side: THREE.DoubleSide })
  );
  glass.position.set(0, bH * 0.52, bD / 2 + 0.005);
  g.add(glass);

  // Frame
  const fm = new THREE.MeshStandardMaterial({ color: 0x505068, roughness: 0.25, metalness: 0.5 });
  const fw = 0.06;
  const positions = [
    [0, bH * 0.52 + bH * 0.275, bD / 2 + 0.02, bW * 0.9, fw, 0.04],
    [0, bH * 0.52 - bH * 0.275, bD / 2 + 0.02, bW * 0.9, fw, 0.04],
    [-bW * 0.425, bH * 0.52, bD / 2 + 0.02, fw, bH * 0.55, 0.04],
    [bW * 0.425, bH * 0.52, bD / 2 + 0.02, fw, bH * 0.55, 0.04]
  ];
  for (const [px, py, pz, pw, ph, pd] of positions) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(pw, ph, pd), fm);
    m.position.set(px, py, pz);
    g.add(m);
  }

  // Shelves
  const sm = new THREE.MeshStandardMaterial({ color: 0x606078, roughness: 0.5 });
  for (let s = 0; s < 4; s++) {
    const sh = new THREE.Mesh(new THREE.BoxGeometry(bW * 0.82, 0.04, bD * 0.7), sm);
    sh.position.set(0, 0.65 + s * 0.5, bD * 0.05);
    g.add(sh);
  }

  // Items
  const cols = [0xff5544, 0x55bbee, 0x55ff55, 0xffbb22, 0xff55ff, 0x55ffdd, 0xffee55, 0xff7755,
    0x55ff99, 0x9955ff, 0xff9955, 0x55ffdd, 0xddff55, 0xff5599, 0x99ddff, 0xffddaa, 0x5599ff, 0xffaa77];
  for (let s = 0; s < 4; s++) {
    for (let c = 0; c < 5; c++) {
      const col = cols[(s * 5 + c) % cols.length];
      const isBot = (s + c) % 3 === 0;
      const ig = isBot ? new THREE.CylinderGeometry(0.05, 0.06, 0.28, 8) : new THREE.BoxGeometry(0.12, 0.26, 0.1);
      const im = new THREE.MeshStandardMaterial({ color: col, roughness: 0.4, metalness: 0.1 });
      const item = new THREE.Mesh(ig, im);
      item.position.set(-bW * 0.32 + c * 0.16, 0.82 + s * 0.5, bD * 0.12);
      g.add(item);
    }
  }

  // Header
  const hdr = new THREE.Mesh(
    new THREE.BoxGeometry(bW, 0.35, 0.05),
    new THREE.MeshStandardMaterial({ color: 0x1a3a6a, roughness: 0.4, metalness: 0.2 })
  );
  hdr.position.set(0, bH - 0.18, bD / 2 + 0.01);
  g.add(hdr);

  // Light strip
  const stripMat = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xaaddff, emissiveIntensity: 2.0 });
  const strip = new THREE.Mesh(new THREE.BoxGeometry(bW * 0.8, 0.06, 0.06), stripMat);
  strip.position.set(0, bH * 0.82, bD / 2 + 0.03);
  g.add(strip);

  // Payment area
  const pay = new THREE.Mesh(
    new THREE.BoxGeometry(bW * 0.4, 0.3, 0.04),
    new THREE.MeshStandardMaterial({ color: 0x3a3a4a, roughness: 0.3, metalness: 0.4 })
  );
  pay.position.set(bW * 0.25, 0.25, bD / 2 + 0.02);
  g.add(pay);

  const slot = new THREE.Mesh(
    new THREE.BoxGeometry(0.08, 0.02, 0.02),
    new THREE.MeshStandardMaterial({ color: 0x111111, roughness: 0.5 })
  );
  slot.position.set(bW * 0.25, 0.28, bD / 2 + 0.04);
  g.add(slot);

  // Dispenser
  const disp = new THREE.Mesh(
    new THREE.BoxGeometry(bW * 0.7, 0.08, 0.05),
    new THREE.MeshStandardMaterial({ color: 0x111118, roughness: 0.5 })
  );
  disp.position.set(0, 0.08, bD / 2 + 0.02);
  g.add(disp);

  // Base
  const base = new THREE.Mesh(
    new THREE.BoxGeometry(bW + 0.08, 0.1, bD + 0.08),
    new THREE.MeshStandardMaterial({ color: 0x1a1a25, roughness: 0.5 })
  );
  base.position.y = 0.05;
  base.receiveShadow = true;
  g.add(base);

  // Side panels
  const sid = new THREE.MeshStandardMaterial({ color: 0x353550, roughness: 0.4 });
  const sg = new THREE.BoxGeometry(0.02, bH * 0.4, bD * 0.8);
  const sL = new THREE.Mesh(sg, sid); sL.position.set(-bW / 2 - 0.01, bH * 0.4, 0); g.add(sL);
  const sR = new THREE.Mesh(sg, sid); sR.position.set(bW / 2 + 0.01, bH * 0.4, 0); g.add(sR);

  return g;
}

const vm = makeVendingMachine();
vm.position.set(1.5, 0, 0);
vm.rotation.y = -0.1;
scene.add(vm);

// ─── Gorilla ───────────────────────────────────────────────────────────
function makeGorilla() {
  const g = new THREE.Group();
  const s = 1.5;
  const darkFur = new THREE.MeshStandardMaterial({ color: 0x2a2622, roughness: 0.8, metalness: 0.02 });
  const midFur = new THREE.MeshStandardMaterial({ color: 0x3a3530, roughness: 0.8 });
  const faceMat = new THREE.MeshStandardMaterial({ color: 0x6a5f55, roughness: 0.65 });
  const chestMat = new THREE.MeshStandardMaterial({ color: 0x7a7268, roughness: 0.75 });
  const eyeW = new THREE.MeshStandardMaterial({ color: 0xccccaa, roughness: 0.4 });

  // Torso
  const torso = new THREE.Mesh(new THREE.SphereGeometry(0.5 * s, 16, 12), darkFur);
  torso.position.set(0, 0.6 * s, 0);
  torso.scale.set(1.15, 1.0, 0.9);
  torso.castShadow = true;
  g.add(torso);

  // Hip
  const hip = new THREE.Mesh(new THREE.SphereGeometry(0.42 * s, 16, 10), darkFur);
  hip.position.set(0, 0.2 * s, 0.05 * s);
  hip.scale.set(1.2, 0.7, 1.05);
  hip.castShadow = true;
  g.add(hip);

  // Chest
  const chest = new THREE.Mesh(new THREE.SphereGeometry(0.28 * s, 12, 8), chestMat);
  chest.position.set(0, 0.65 * s, 0.3 * s);
  chest.scale.set(0.7, 1.0, 0.4);
  g.add(chest);

  // Shoulders
  const shGeo = new THREE.SphereGeometry(0.22 * s, 10, 8);
  const shL = new THREE.Mesh(shGeo, darkFur);
  shL.position.set(-0.42 * s, 0.85 * s, 0); shL.scale.set(1, 0.8, 0.9); shL.castShadow = true; g.add(shL);
  const shR = new THREE.Mesh(shGeo, darkFur);
  shR.position.set(0.42 * s, 0.85 * s, 0); shR.scale.set(1, 0.8, 0.9); shR.castShadow = true; g.add(shR);

  // Head group (for animation)
  const headGrp = new THREE.Group();
  headGrp.position.set(0, 1.1 * s, 0.05 * s);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.24 * s, 14, 10), darkFur);
  head.scale.set(1, 0.88, 0.95); head.castShadow = true;
  headGrp.add(head);

  // Crest
  const crest = new THREE.Mesh(new THREE.SphereGeometry(0.12 * s, 10, 6), darkFur);
  crest.position.set(0, 0.15 * s, -0.1 * s); crest.scale.set(1.5, 0.5, 0.8);
  headGrp.add(crest);

  // Face
  const face = new THREE.Mesh(new THREE.SphereGeometry(0.16 * s, 12, 8), faceMat);
  face.position.set(0, -0.05 * s, 0.15 * s); face.scale.set(1, 0.85, 0.55);
  headGrp.add(face);

  // Brow
  const brow = new THREE.Mesh(new THREE.BoxGeometry(0.26 * s, 0.05 * s, 0.08 * s), darkFur);
  brow.position.set(0, 0.05 * s, 0.15 * s);
  headGrp.add(brow);

  // Snout
  const snout = new THREE.Mesh(new THREE.SphereGeometry(0.1 * s, 10, 6), faceMat);
  snout.position.set(0, -0.1 * s, 0.23 * s); snout.scale.set(1.3, 0.8, 0.8);
  headGrp.add(snout);

  // Nostrils
  const nGeo = new THREE.SphereGeometry(0.02 * s, 6, 4);
  const nMat = new THREE.MeshStandardMaterial({ color: 0x2a2222, roughness: 0.5 });
  const nL = new THREE.Mesh(nGeo, nMat); nL.position.set(-0.04 * s, -0.12 * s, 0.27 * s); headGrp.add(nL);
  const nR = new THREE.Mesh(nGeo, nMat); nR.position.set(0.04 * s, -0.12 * s, 0.27 * s); headGrp.add(nR);

  // Eyes
  const eGeo = new THREE.SphereGeometry(0.03 * s, 8, 6);
  const eL = new THREE.Mesh(eGeo, eyeW); eL.position.set(-0.07 * s, 0, 0.2 * s); headGrp.add(eL);
  const eR = new THREE.Mesh(eGeo, eyeW); eR.position.set(0.07 * s, 0, 0.2 * s); headGrp.add(eR);
  const pGeo = new THREE.SphereGeometry(0.015 * s, 6, 4);
  const pMat = new THREE.MeshStandardMaterial({ color: 0x111111, roughness: 0.2 });
  const pL = new THREE.Mesh(pGeo, pMat); pL.position.set(-0.07 * s, 0, 0.22 * s); headGrp.add(pL);
  const pR = new THREE.Mesh(pGeo, pMat); pR.position.set(0.07 * s, 0, 0.22 * s); headGrp.add(pR);

  g.add(headGrp);

  // Back
  const back = new THREE.Mesh(new THREE.SphereGeometry(0.38 * s, 14, 10), darkFur);
  back.position.set(0, 0.75 * s, -0.25 * s); back.scale.set(1.1, 1.3, 0.55); back.castShadow = true;
  g.add(back);

  // Arms
  const uaGeo = new THREE.CylinderGeometry(0.1 * s, 0.12 * s, 0.4 * s, 8);
  const uaL = new THREE.Mesh(uaGeo, darkFur);
  uaL.position.set(-0.5 * s, 0.55 * s, 0.1 * s); uaL.rotation.z = 0.25; uaL.rotation.x = -0.2; uaL.castShadow = true;
  g.add(uaL);
  const uaR = new THREE.Mesh(uaGeo, darkFur);
  uaR.position.set(0.5 * s, 0.55 * s, 0.1 * s); uaR.rotation.z = -0.25; uaR.rotation.x = -0.2; uaR.castShadow = true;
  g.add(uaR);

  const faGeo = new THREE.CylinderGeometry(0.09 * s, 0.11 * s, 0.35 * s, 8);
  const faL = new THREE.Mesh(faGeo, midFur);
  faL.position.set(-0.55 * s, 0.25 * s, 0.3 * s); faL.rotation.z = 0.05; faL.rotation.x = -1.3; faL.castShadow = true;
  g.add(faL);
  const faR = new THREE.Mesh(faGeo, midFur);
  faR.position.set(0.55 * s, 0.25 * s, 0.3 * s); faR.rotation.z = -0.05; faR.rotation.x = -1.3; faR.castShadow = true;
  g.add(faR);

  const hGeo = new THREE.SphereGeometry(0.09 * s, 8, 6);
  const hL = new THREE.Mesh(hGeo, darkFur); hL.position.set(-0.55 * s, 0.08 * s, 0.45 * s); hL.scale.set(1, 0.6, 1.2);
  g.add(hL);
  const hR = new THREE.Mesh(hGeo, darkFur); hR.position.set(0.55 * s, 0.08 * s, 0.45 * s); hR.scale.set(1, 0.6, 1.2);
  g.add(hR);

  // Legs extended forward (sitting)
  const thGeo = new THREE.CylinderGeometry(0.13 * s, 0.15 * s, 0.4 * s, 8);
  const thL = new THREE.Mesh(thGeo, darkFur);
  thL.position.set(-0.22 * s, 0.15 * s, 0.3 * s); thL.rotation.x = -1.35; thL.castShadow = true;
  g.add(thL);
  const thR = new THREE.Mesh(thGeo, darkFur);
  thR.position.set(0.22 * s, 0.15 * s, 0.3 * s); thR.rotation.x = -1.35; thR.castShadow = true;
  g.add(thR);

  const shGeo2 = new THREE.CylinderGeometry(0.09 * s, 0.11 * s, 0.3 * s, 8);
  const shnL = new THREE.Mesh(shGeo2, midFur);
  shnL.position.set(-0.22 * s, 0.1 * s, 0.6 * s); shnL.rotation.x = -0.3; shnL.castShadow = true;
  g.add(shnL);
  const shnR = new THREE.Mesh(shGeo2, midFur);
  shnR.position.set(0.22 * s, 0.1 * s, 0.6 * s); shnR.rotation.x = -0.3; shnR.castShadow = true;
  g.add(shnR);

  const fGeo = new THREE.SphereGeometry(0.11 * s, 8, 6);
  const fL = new THREE.Mesh(fGeo, darkFur); fL.position.set(-0.22 * s, 0.06 * s, 0.8 * s); fL.scale.set(1, 0.5, 1.3);
  g.add(fL);
  const fR = new THREE.Mesh(fGeo, darkFur); fR.position.set(0.22 * s, 0.06 * s, 0.8 * s); fR.scale.set(1, 0.5, 1.3);
  g.add(fR);

  // Store head group for animation
  g.userData.headGroup = headGrp;
  g.userData.torso = torso;

  return g;
}

const gorilla = makeGorilla();
gorilla.position.set(-1.0, 0, 0.3);
gorilla.rotation.y = 0.2;
scene.add(gorilla);

// ─── Rocks and bushes ──────────────────────────────────────────────────
for (let i = 0; i < 6; i++) {
  const rg = new THREE.DodecahedronGeometry(0.12 + (i * 3.7 % 1) * 0.12, 0);
  const rm = new THREE.MeshStandardMaterial({ color: 0x5a5a55, roughness: 0.9 });
  const r = new THREE.Mesh(rg, rm);
  r.position.set((i * 3.1 % 7) - 3.5, 0.06, (i * 1.9 % 5) - 1);
  r.scale.y = 0.5; r.castShadow = true;
  scene.add(r);
}

for (let i = 0; i < 8; i++) {
  const bg = new THREE.SphereGeometry(0.25 + (i * 2.1 % 1) * 0.2, 8, 6);
  const bm = new THREE.MeshStandardMaterial({
    color: new THREE.Color().setHSL(0.28, 0.5, 0.2 + (i % 3) * 0.04), roughness: 0.9
  });
  const b = new THREE.Mesh(bg, bm);
  b.position.set((i * 3.3 % 9) - 4.5, 0.12, -1.5 - (i * 0.7 % 2.5));
  b.scale.y = 0.55; b.castShadow = true;
  scene.add(b);
}

// ─── Foreground depth elements ─────────────────────────────────────────
// Small bushes/rocks near camera for depth layering
const fgMat1 = new THREE.MeshStandardMaterial({ color: 0x3a6a30, roughness: 0.9 });
const fg1 = new THREE.Mesh(new THREE.SphereGeometry(0.5, 8, 6), fgMat1);
fg1.position.set(-2.5, 0.2, 2.5); fg1.scale.set(1.5, 0.4, 1); fg1.castShadow = true;
scene.add(fg1);

const fgMat2 = new THREE.MeshStandardMaterial({ color: 0x4a7a3a, roughness: 0.9 });
const fg2 = new THREE.Mesh(new THREE.SphereGeometry(0.4, 8, 6), fgMat2);
fg2.position.set(3.0, 0.15, 2.2); fg2.scale.set(1.3, 0.35, 0.9); fg2.castShadow = true;
scene.add(fg2);

const fgRock = new THREE.Mesh(new THREE.DodecahedronGeometry(0.2, 0),
  new THREE.MeshStandardMaterial({ color: 0x6a6a60, roughness: 0.9 }));
fgRock.position.set(2.0, 0.08, 2.8); fgRock.scale.y = 0.5;
scene.add(fgRock);

// ─── Camera ────────────────────────────────────────────────────────────
function getCameraPos(t) {
  const p = t / DURATION;
  // Gentle arc: subtle sweep from slightly right to slightly left
  // Stay at consistent distance to keep both subjects in frame
  const angle = 0.25 - p * 0.2;
  const radius = 5.5 - p * 0.2;
  const x = Math.sin(angle) * radius;
  const z = Math.cos(angle) * radius;
  const y = 1.6 + Math.sin(p * Math.PI) * 0.1;
  return new THREE.Vector3(x, y, z);
}

function getCameraTarget(t) {
  // Keep target stable between gorilla and VM
  return new THREE.Vector3(0.2, 1.0, 0.1);
}

// ─── Update ────────────────────────────────────────────────────────────
let stripRef = null;
vm.traverse(c => { if (c.isMesh && c.material.emissiveIntensity > 1.5) stripRef = c; });

function updateScene(t) {
  const cp = getCameraPos(t);
  const ct = getCameraTarget(t);
  camera.position.copy(cp);
  camera.lookAt(ct);

  // Breathing
  const br = Math.sin(t * 2.2) * 0.015;
  const torso = gorilla.userData.torso;
  if (torso) torso.scale.set(1.15 + br, 1.0 + br * 0.5, 0.9 + br * 0.3);

  // Head movement
  const hg = gorilla.userData.headGroup;
  if (hg) {
    hg.rotation.y = Math.sin(t * 0.7) * 0.06;
    hg.rotation.x = Math.sin(t * 0.5 + 1.0) * 0.03;
  }

  // VM light
  if (stripRef) stripRef.material.emissiveIntensity = 1.8 + Math.sin(t * 3.5) * 0.4;
  vmLight.intensity = 1.1 + Math.sin(t * 5.0) * 0.15;

  // Subtle tree sway
  for (let i = 0; i < treeRefs.length; i++) {
    treeRefs[i].rotation.z = Math.sin(t * 0.8 + i * 1.7) * 0.015;
    treeRefs[i].rotation.x = Math.sin(t * 0.6 + i * 2.3) * 0.01;
  }

  renderer.render(scene, camera);
}

// ─── API ───────────────────────────────────────────────────────────────
window.reconstruction = {
  pause() {},
  seek(seconds) {
    const t = Math.max(0, Math.min(DURATION, seconds));
    updateScene(t);
  },
  getCameraState() {
    return {
      position: [camera.position.x, camera.position.y, camera.position.z],
      quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w],
      fov: camera.fov
    };
  }
};

updateScene(0);
