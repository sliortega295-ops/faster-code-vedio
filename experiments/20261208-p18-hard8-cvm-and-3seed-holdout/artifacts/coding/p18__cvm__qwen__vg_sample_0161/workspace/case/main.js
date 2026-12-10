import * as THREE from '../vendor/three.module.js';

const W = 960, H = 544, FPS = 24, FRAMES = 124;
const DURATION = (FRAMES - 1) / FPS;

const canvas = document.createElement('canvas');
canvas.width = W; canvas.height = H;
document.body.appendChild(canvas);
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setSize(W, H);
renderer.setPixelRatio(1);
renderer.outputColorSpace = THREE.SRGBColorSpace;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x333350);

// === MAIN CAMERA: films the pillar's front mirror face ===
const camera = new THREE.PerspectiveCamera(40, W / H, 0.1, 60);
camera.position.set(0, 1.7, -4.4);
camera.lookAt(0, 1.55, 0);
camera.updateMatrixWorld();

// Mirror on the front face of the pillar, facing -z (toward camera)
const MIRROR_Z = -0.285;
const mirrorRT = new THREE.WebGLRenderTarget(W, H, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
const mirrorCamera = new THREE.PerspectiveCamera(40, W / H, 0.1, 60);

function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
function easeInOut(t) { return t < 0.5 ? 2*t*t : 1 - Math.pow(-2*t+2, 2)/2; }
function lerp(a, b, t) { return a + (b - a) * t; }

// === LIGHTS ===
scene.add(new THREE.AmbientLight(0xa8b8dd, 1.05));
const key = new THREE.DirectionalLight(0xffffff, 1.8);
key.position.set(2, 6, -2);
scene.add(key);
const fill = new THREE.PointLight(0xaaccff, 1.1, 14);
fill.position.set(-2.5, 3, -1);
scene.add(fill);
const top = new THREE.PointLight(0xffffff, 0.85, 12);
top.position.set(0, 4.4, 0.5);
scene.add(top);
// Back light illuminates elevator + courier (for the reflection) — bright for legibility
const backLight = new THREE.PointLight(0xf0f4ff, 2.0, 15);
backLight.position.set(0, 3.2, 2.9);
scene.add(backLight);
const cabGlow = new THREE.PointLight(0xffffff, 1.0, 4);
cabGlow.position.set(0, 1.6, 2.2);
scene.add(cabGlow);
const elevGlowLight = new THREE.PointLight(0x44ff88, 0.3, 6);
elevGlowLight.position.set(0, 3.1, 2.4);
scene.add(elevGlowLight);

// === ROOM ===
const floorMat = new THREE.MeshStandardMaterial({ color: 0x606088, roughness: 0.7 });
const floor = new THREE.Mesh(new THREE.PlaneGeometry(15, 17), floorMat);
floor.rotation.x = -Math.PI / 2;
scene.add(floor);

const tlMat = new THREE.LineBasicMaterial({ color: 0x8888bb, transparent: true, opacity: 0.2 });
for (let i = -8; i <= 8; i++) {
  scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(i, 0.003, -8.5), new THREE.Vector3(i, 0.003, 8.5)]), tlMat));
  scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(-8.5, 0.003, i), new THREE.Vector3(8.5, 0.003, i)]), tlMat));
}

const wMat = new THREE.MeshStandardMaterial({ color: 0x545480, roughness: 0.8 });
const bWall = new THREE.Mesh(new THREE.PlaneGeometry(15, 6), wMat);
bWall.position.set(0, 3, 8);
bWall.rotation.y = Math.PI;
scene.add(bWall);
const lWall = new THREE.Mesh(new THREE.PlaneGeometry(17, 6), wMat);
lWall.position.set(-7.5, 3, 0);
lWall.rotation.y = Math.PI / 2;
scene.add(lWall);
const rWall = new THREE.Mesh(new THREE.PlaneGeometry(17, 6), wMat);
rWall.position.set(7.5, 3, 0);
rWall.rotation.y = -Math.PI / 2;
scene.add(rWall);
const ceil = new THREE.Mesh(new THREE.PlaneGeometry(15, 17), new THREE.MeshStandardMaterial({ color: 0x484878, roughness: 0.9 }));
ceil.position.set(0, 5, 0);
ceil.rotation.x = Math.PI / 2;
scene.add(ceil);

const cpmat = new THREE.MeshBasicMaterial({ color: 0xeff0ff });
for (let i = -2; i <= 2; i++) {
  const cp = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.03, 0.18), cpmat);
  cp.position.set(i * 1.6, 4.98, -0.6);
  scene.add(cp);
}

// === PILLAR (tall, wide enough to occlude the elevator behind it) ===
const pMat = new THREE.MeshStandardMaterial({ color: 0x8088c8, metalness: 0.55, roughness: 0.28 });
const PW = 1.5;   // full width
const pillar = new THREE.Mesh(new THREE.BoxGeometry(PW, 4.2, 0.55), pMat);
pillar.position.set(0, 2.1, 0);
scene.add(pillar);

// Mirror face (front), large vertical inset
const mirrorMat = new THREE.MeshBasicMaterial({ color: 0x6a78b0 });
const mirrorPlane = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 2.7), mirrorMat);
mirrorPlane.position.set(0, 2.8, MIRROR_Z);
mirrorPlane.rotation.y = Math.PI;
scene.add(mirrorPlane);

// Metallic frame around the mirror
const frMat = new THREE.MeshStandardMaterial({ color: 0x9aa0d8, metalness: 0.8, roughness: 0.15 });
const frT = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.08, 0.06), frMat);
frT.position.set(0, 4.19, MIRROR_Z);
scene.add(frT);
const frB = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.08, 0.06), frMat);
frB.position.set(0, 1.41, MIRROR_Z);
scene.add(frB);
const frL = new THREE.Mesh(new THREE.BoxGeometry(0.08, 2.86, 0.06), frMat);
frL.position.set(-0.58, 2.8, MIRROR_Z);
scene.add(frL);
const frR = new THREE.Mesh(new THREE.BoxGeometry(0.08, 2.86, 0.06), frMat);
frR.position.set(0.58, 2.8, MIRROR_Z);
scene.add(frR);

// Pillar base
const pBase = new THREE.Mesh(new THREE.BoxGeometry(PW + 0.25, 0.16, 0.75), new THREE.MeshStandardMaterial({ color: 0x7078b8, metalness: 0.4, roughness: 0.3 }));
pBase.position.set(0, 0.08, 0);
scene.add(pBase);
// Pillar cap
const pCap = new THREE.Mesh(new THREE.BoxGeometry(PW + 0.1, 0.12, 0.65), new THREE.MeshStandardMaterial({ color: 0x7078b8, metalness: 0.4, roughness: 0.3 }));
pCap.position.set(0, 4.26, 0);
scene.add(pCap);

// QR code on the pillar front, below the mirror
const qrGrp = new THREE.Group();
const qrBg = new THREE.Mesh(new THREE.PlaneGeometry(0.2, 0.2), new THREE.MeshBasicMaterial({ color: 0xffffff }));
qrGrp.add(qrBg);
const qrDk = new THREE.MeshBasicMaterial({ color: 0x111111 });
const qrP = [[1,1,1,0,1,1,1],[1,0,1,0,1,0,1],[1,0,1,0,1,0,1],[0,0,0,1,0,0,0],[1,1,0,0,0,1,1],[0,1,1,0,1,0,0],[1,0,0,0,1,1,0]];
for (let r = 0; r < 7; r++) for (let c = 0; c < 7; c++) {
  if (qrP[r][c]) {
    const s = new THREE.Mesh(new THREE.PlaneGeometry(0.022, 0.022), qrDk);
    s.position.set((c-3)*0.024, (3-r)*0.024, 0.001);
    qrGrp.add(s);
  }
}
qrGrp.position.set(0, 0.85, MIRROR_Z);
qrGrp.rotation.y = Math.PI;
scene.add(qrGrp);
// small label bar under QR
const lbl = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.05, 0.02), new THREE.MeshStandardMaterial({ color: 0x5058a0, emissive: 0x223060, emissiveIntensity: 0.4 }));
lbl.position.set(0, 0.68, MIRROR_Z);
scene.add(lbl);

// === ELEVATOR (behind pillar, reflected in the mirror) ===
const EX = 0, EZ = 2.0;
const efMat = new THREE.MeshStandardMaterial({ color: 0xbcc0e0, metalness: 0.7, roughness: 0.15 });
const eT = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.18, 0.28), efMat);
eT.position.set(EX, 2.75, EZ);
scene.add(eT);
const eB = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.08, 0.28), efMat);
eB.position.set(EX, 0.04, EZ);
scene.add(eB);
const eL2 = new THREE.Mesh(new THREE.BoxGeometry(0.18, 2.75, 0.28), efMat);
eL2.position.set(EX - 1.0, 1.35, EZ);
scene.add(eL2);
const eR2 = new THREE.Mesh(new THREE.BoxGeometry(0.18, 2.75, 0.28), efMat);
eR2.position.set(EX + 1.0, 1.35, EZ);
scene.add(eR2);
const eIn = new THREE.Mesh(new THREE.PlaneGeometry(1.75, 2.6), new THREE.MeshStandardMaterial({ color: 0x3a3a5c }));
eIn.position.set(EX, 1.35, EZ + 0.12);
eIn.rotation.y = Math.PI;
scene.add(eIn);
// Cabin interior (lighter, so the figure reads against it)
const eCab = new THREE.Mesh(new THREE.PlaneGeometry(1.7, 2.5), new THREE.MeshStandardMaterial({ color: 0x9a9ac0, emissive: 0x3a3a6a, emissiveIntensity: 0.6 }));
eCab.position.set(EX, 1.32, EZ + 0.14);
eCab.rotation.y = Math.PI;
scene.add(eCab);
// Doors (sliding, open by default)
const dMat = new THREE.MeshStandardMaterial({ color: 0xcdd2ee, metalness: 0.85, roughness: 0.1 });
const doorL = new THREE.Mesh(new THREE.BoxGeometry(0.86, 2.6, 0.06), dMat);
doorL.position.set(EX - 0.43, 1.35, EZ - 0.04);
scene.add(doorL);
const doorR = new THREE.Mesh(new THREE.BoxGeometry(0.86, 2.6, 0.06), dMat);
doorR.position.set(EX + 0.43, 1.35, EZ - 0.04);
scene.add(doorR);
const dCtr = new THREE.Mesh(new THREE.BoxGeometry(0.014, 2.6, 0.07), new THREE.MeshBasicMaterial({ color: 0xe0e4ff }));
dCtr.position.set(EX, 1.35, EZ - 0.04);
scene.add(dCtr);
const dSeam = new THREE.Mesh(new THREE.BoxGeometry(0.022, 2.6, 0.055), new THREE.MeshStandardMaterial({ color: 0x9a9fc0 }));
dSeam.position.set(EX, 1.35, EZ - 0.035);
scene.add(dSeam);

// Panel above doors (floor indicator)
const pMat2 = new THREE.MeshStandardMaterial({ color: 0x44446c, metalness: 0.4 });
const panel = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.45, 0.14), pMat2);
panel.position.set(EX, 3.1, EZ);
scene.add(panel);
const indMat = new THREE.MeshBasicMaterial({ color: 0x1c3a26 });
const ind = new THREE.Mesh(new THREE.PlaneGeometry(0.32, 0.32), indMat);
ind.position.set(EX, 3.1, EZ - 0.08);
ind.rotation.y = Math.PI;
scene.add(ind);
const digMat = new THREE.MeshBasicMaterial({ color: 0x1c4426 });
const digGrp = new THREE.Group();
const d7a = new THREE.Mesh(new THREE.BoxGeometry(0.15, 0.024, 0.005), digMat);
d7a.position.set(0, 0.09, 0);
digGrp.add(d7a);
const d7b = new THREE.Mesh(new THREE.BoxGeometry(0.024, 0.18, 0.005), digMat);
d7b.position.set(0.048, -0.02, 0);
digGrp.add(d7b);
const d7c = new THREE.Mesh(new THREE.BoxGeometry(0.065, 0.024, 0.005), digMat);
d7c.position.set(-0.012, -0.05, 0);
digGrp.add(d7c);
digGrp.position.set(EX, 3.1, EZ - 0.085);
digGrp.rotation.y = Math.PI;
scene.add(digGrp);

// Call button beside elevator
const btnP = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.5, 0.08), new THREE.MeshStandardMaterial({ color: 0x50507a }));
btnP.position.set(EX + 1.3, 1.35, EZ);
scene.add(btnP);
const btnU = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, 0.016, 8), new THREE.MeshBasicMaterial({ color: 0x66ffaa }));
btnU.position.set(EX + 1.3, 1.5, EZ - 0.05);
btnU.rotation.x = Math.PI / 2;
scene.add(btnU);

// === COURIER (behind pillar, in the reflection; approaches the mirror) ===
const courier = new THREE.Group();
const lgMat = new THREE.MeshStandardMaterial({ color: 0x4a4a6c });
const cLL = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.065, 0.5, 6), lgMat);
cLL.position.set(-0.09, 0.25, 0);
courier.add(cLL);
const cLR = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.065, 0.5, 6), lgMat);
cLR.position.set(0.09, 0.25, 0);
courier.add(cLR);
const shMat = new THREE.MeshStandardMaterial({ color: 0x333344 });
const cSL = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.045, 0.15), shMat);
cSL.position.set(-0.09, 0.022, 0.03);
courier.add(cSL);
const cSR = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.045, 0.15), shMat);
cSR.position.set(0.09, 0.022, 0.03);
courier.add(cSR);
const cBody = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.18, 0.62, 8), new THREE.MeshStandardMaterial({ color: 0x505074 }));
cBody.position.y = 0.72;
courier.add(cBody);
// NEON VEST (front +z, faces the mirror camera)
const vMat = new THREE.MeshStandardMaterial({ color: 0xffff33, emissive: 0xffee00, emissiveIntensity: 1.6, roughness: 0.25 });
const vest = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.44, 0.09), vMat);
vest.position.set(0, 0.74, 0.13);
courier.add(vest);
const rMat = new THREE.MeshBasicMaterial({ color: 0xffffff });
const rs1 = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.034, 0.096), rMat);
rs1.position.set(0, 0.85, 0.13);
courier.add(rs1);
const rs2 = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.034, 0.096), rMat);
rs2.position.set(0, 0.63, 0.13);
courier.add(rs2);
const rv1 = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.44, 0.096), rMat);
rv1.position.set(-0.16, 0.74, 0.13);
courier.add(rv1);
const rv2 = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.44, 0.096), rMat);
rv2.position.set(0.16, 0.74, 0.13);
courier.add(rv2);
// Head
const cHead = new THREE.Mesh(new THREE.SphereGeometry(0.12, 10, 10), new THREE.MeshStandardMaterial({ color: 0xd4a574 }));
cHead.position.y = 1.18;
courier.add(cHead);
const cCap = new THREE.Mesh(new THREE.CylinderGeometry(0.125, 0.125, 0.05, 10), new THREE.MeshStandardMaterial({ color: 0x3a3ac0 }));
cCap.position.y = 1.25;
courier.add(cCap);
const cBrm = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.015, 0.15), new THREE.MeshStandardMaterial({ color: 0x3a3ac0 }));
cBrm.position.set(0, 1.23, 0.13);
courier.add(cBrm);
// Left arm
const cAL = new THREE.Group();
const cALM = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 0.46, 6), lgMat);
cALM.position.y = -0.23;
cAL.add(cALM);
cAL.position.set(-0.22, 0.88, 0);
courier.add(cAL);
// Right arm (raises to scan)
const cAR = new THREE.Group();
const cARM = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 0.46, 6), lgMat);
cARM.position.y = -0.23;
cAR.add(cARM);
const phone = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.12, 0.013), new THREE.MeshStandardMaterial({ color: 0x3a3a5a, emissive: 0x4a6cff, emissiveIntensity: 0.65 }));
phone.position.set(0, -0.48, 0.03);
cAR.add(phone);
const phoneSc = new THREE.Mesh(new THREE.PlaneGeometry(0.054, 0.1), new THREE.MeshBasicMaterial({ color: 0x77ccff }));
phoneSc.position.set(0, -0.48, 0.039);
cAR.add(phoneSc);
cAR.position.set(0.22, 0.88, 0);
courier.add(cAR);
// Delivery backpack
const bp = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.34, 0.11), new THREE.MeshStandardMaterial({ color: 0x708050, roughness: 0.6 }));
bp.position.set(0, 0.74, -0.17);
courier.add(bp);

// Courier starts mid (z=1.5), approaches mirror cam to z=3.0 (gets bigger)
courier.position.set(0, 0, 1.5);
courier.rotation.y = 0; // front (+z) faces mirror camera
scene.add(courier);

// === WOMAN WITH SUITCASE (camera side, OUTSIDE the reflection) ===
const woman = new THREE.Group();
const wLMat = new THREE.MeshStandardMaterial({ color: 0x5a4a6c });
const wLL = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.045, 0.36, 6), wLMat);
wLL.position.set(-0.06, 0.18, 0);
woman.add(wLL);
const wLR = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.045, 0.36, 6), wLMat);
wLR.position.set(0.06, 0.18, 0);
woman.add(wLR);
const wShM = new THREE.MeshStandardMaterial({ color: 0x3a2848 });
const wShL = new THREE.Mesh(new THREE.BoxGeometry(0.062, 0.03, 0.115), wShM);
wShL.position.set(-0.06, 0.015, 0.02);
woman.add(wShL);
const wShR = new THREE.Mesh(new THREE.BoxGeometry(0.062, 0.03, 0.115), wShM);
wShR.position.set(0.06, 0.015, 0.02);
woman.add(wShR);
const wBody = new THREE.Mesh(new THREE.CylinderGeometry(0.125, 0.17, 0.82, 8), new THREE.MeshStandardMaterial({ color: 0xb060b0, roughness: 0.6 }));
wBody.position.y = 0.57;
woman.add(wBody);
const wHead = new THREE.Mesh(new THREE.SphereGeometry(0.108, 10, 10), new THREE.MeshStandardMaterial({ color: 0xd4a574 }));
wHead.position.y = 1.09;
woman.add(wHead);
const wHair = new THREE.Mesh(new THREE.SphereGeometry(0.118, 8, 8, 0, Math.PI*2, 0, Math.PI*0.5), new THREE.MeshStandardMaterial({ color: 0x3a2410 }));
wHair.position.y = 1.13;
woman.add(wHair);
const wAL = new THREE.Mesh(new THREE.CylinderGeometry(0.029, 0.029, 0.36, 6), wLMat);
wAL.position.set(-0.16, 0.64, 0);
woman.add(wAL);
const wAR = new THREE.Mesh(new THREE.CylinderGeometry(0.029, 0.029, 0.36, 6), wLMat);
wAR.position.set(0.16, 0.64, 0);
woman.add(wAR);
// Suitcase on her left hand side
const sMat = new THREE.MeshStandardMaterial({ color: 0xc08050, roughness: 0.5 });
const case_ = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.3, 0.075), sMat);
case_.position.set(0.26, 0.15, 0.02);
woman.add(case_);
const sHdl = new THREE.Mesh(new THREE.CylinderGeometry(0.009, 0.009, 0.16, 6), new THREE.MeshStandardMaterial({ color: 0xa0a0a0, metalness: 0.7 }));
sHdl.position.set(0.26, 0.38, 0.02);
woman.add(sHdl);
const wM = new THREE.MeshStandardMaterial({ color: 0x555555 });
const wh1 = new THREE.Mesh(new THREE.SphereGeometry(0.02, 6, 6), wM);
wh1.position.set(0.2, 0.02, 0.04);
woman.add(wh1);
const wh2 = new THREE.Mesh(new THREE.SphereGeometry(0.02, 6, 6), wM);
wh2.position.set(0.32, 0.02, 0.04);
woman.add(wh2);

// Woman on camera side, in front-left of the pillar (appears on the right of frame)
woman.position.set(-1.35, 0, -2.0);
woman.rotation.y = 0.5;
scene.add(woman);

// === SCAN BEAM (shown in the reflection) ===
const sbMat = new THREE.LineBasicMaterial({ color: 0xff3300, transparent: true, opacity: 0 });
const sbGeo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()]);
const scanBeam = new THREE.Line(sbGeo, sbMat);
scanBeam.visible = false;
scene.add(scanBeam);

// Hidden in the mirror render (front-face items + camera-side woman)
const hideInMirror = [mirrorPlane, pillar, pBase, pCap, qrGrp, lbl, woman, scanBeam, frT, frB, frL, frR];

// === ANIMATION ===
function updateScene(t) {
  let cz, armAng, dOff, iGlow, qrFl, sOp;

  if (t < 1.6) {
    // Approach: courier moves toward mirror cam (z 1.5 -> 3.0) => bigger => approaches
    const p = easeInOut(clamp(t / 1.6, 0, 1));
    cz = lerp(1.5, 3.0, p);
    armAng = 0; dOff = 0.86; iGlow = 0; qrFl = 0; sOp = 0;
  } else if (t < 2.6) {
    // Raise phone, begin scanning
    const p = easeInOut(clamp(t - 1.6, 0, 1));
    cz = 3.0;
    armAng = p * 1.7;
    dOff = 0.86; iGlow = 0; qrFl = 0;
    sOp = p > 0.35 ? (p - 0.35) / 0.65 * 0.85 : 0;
  } else if (t < 3.05) {
    // Scan complete -> unlock, indicator activates
    cz = 3.0; armAng = 1.7; dOff = 0.86;
    iGlow = clamp((t - 2.6) / 0.45, 0, 1);
    qrFl = 1 + Math.sin((t - 2.6) * 32) * 2;
    sOp = 0.7;
  } else if (t < 4.3) {
    // Doors slide shut behind the reflected figure
    const p = easeInOut(clamp((t - 3.05) / 1.25, 0, 1));
    cz = 3.0; armAng = 1.7;
    dOff = 0.86 * (1 - p);
    iGlow = 1; qrFl = 0; sOp = 0;
  } else {
    cz = 3.0; armAng = 1.7; dOff = 0;
    iGlow = 1 + Math.sin(t * 4) * 0.18;
    qrFl = 0; sOp = 0;
  }

  courier.position.z = cz;
  courier.position.y = (t < 1.6) ? Math.abs(Math.sin(t * 7)) * 0.012 : 0;

  if (t < 1.6) {
    cLL.rotation.x = Math.sin(t * 7) * 0.34;
    cLR.rotation.x = -Math.sin(t * 7) * 0.34;
  } else {
    cLL.rotation.x = 0; cLR.rotation.x = 0;
  }

  // Right arm raises to scan the QR on the pillar
  cAR.rotation.x = -armAng;
  cAR.rotation.z = -armAng * 0.12;

  // Elevator doors
  doorL.position.x = EX - dOff;
  doorR.position.x = EX + dOff;
  dCtr.visible = dOff < 0.05;
  dSeam.visible = dOff > 0.06;

  // Floor indicator glow
  const g = clamp(iGlow, 0, 1.3);
  indMat.color.setHSL(0.38, 1.0, 0.06 + g * 0.46);
  digMat.color.setHSL(0.38, 1.0, 0.06 + g * 0.6);
  elevGlowLight.intensity = 0.4 + g * 2.2;

  // QR flash on scan
  const qb = clamp(1 - qrFl * 0.2, 0.35, 1);
  qrBg.material.color.setRGB(qb, qb, qb);

  // Scan beam (phone -> QR on pillar front)
  if (sOp > 0.01) {
    scanBeam.visible = true;
    sbMat.opacity = sOp;
    const pw = new THREE.Vector3();
    phone.getWorldPosition(pw);
    sbGeo.setFromPoints([pw, new THREE.Vector3(0, 0.85, MIRROR_Z)]);
  } else {
    scanBeam.visible = false;
  }
}

function render(t) {
  t = clamp(t, 0, DURATION);
  // Subtle deterministic camera dolly (slow push-in) for the ad feel
  const push = 0.25 * (t / DURATION);
  camera.position.z = -4.4 + push;
  camera.position.y = 1.7 - 0.05 * (t / DURATION);
  camera.lookAt(0, 1.55 - 0.03 * (t / DURATION), 0);
  camera.updateMatrixWorld();
  updateScene(t);

  // Mirror camera = reflection of main camera across z = MIRROR_Z plane
  const cp = camera.position;
  mirrorCamera.position.set(cp.x, cp.y, 2 * MIRROR_Z - cp.z);
  const ct = new THREE.Vector3(0, 1.55, 0);
  const mt = new THREE.Vector3(ct.x, ct.y, 2 * MIRROR_Z - ct.z);
  mirrorCamera.lookAt(mt);
  mirrorCamera.updateMatrixWorld();

  for (const o of hideInMirror) o.visible = false;
  renderer.setRenderTarget(mirrorRT);
  renderer.clear();
  renderer.render(scene, mirrorCamera);
  for (const o of hideInMirror) o.visible = true;

  mirrorRT.texture.wrapS = THREE.ClampToEdgeWrapping;
  mirrorRT.texture.wrapT = THREE.ClampToEdgeWrapping;
  mirrorMat.map = mirrorRT.texture;
  mirrorMat.needsUpdate = true;

  renderer.setRenderTarget(null);
  renderer.clear();
  renderer.render(scene, camera);
}

window.reconstruction = {
  paused: true,
  seek(t) {
    this.paused = true;
    render(clamp(t, 0, DURATION));
  },
  pause() {
    this.paused = true;
  },
  getCameraState() {
    camera.updateMatrixWorld();
    return {
      position: [camera.position.x, camera.position.y, camera.position.z],
      quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w],
      fov: camera.fov
    };
  }
};

render(0);
