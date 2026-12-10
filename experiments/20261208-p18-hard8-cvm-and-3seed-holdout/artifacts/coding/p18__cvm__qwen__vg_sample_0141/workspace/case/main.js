import * as THREE from '/vendor/three.module.js';

const W = 960, H = 544, FPS = 24, FRAMES = 124;
const DURATION = (FRAMES - 1) / FPS;

const clamp01 = t => Math.max(0, Math.min(1, t));
const lerp = (a, b, t) => a + (b - a) * t;
const smoothstep = (a, b, t) => {
  const x = clamp01((t - a) / (b - a));
  return x * x * (3 - 2 * x);
};

// Renderer
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(W, H);
renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.15;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x757575);
const camera = new THREE.PerspectiveCamera(38, W / H, 0.05, 50);

// ─── Lights ───────────────────────────────────────────────
scene.add(new THREE.AmbientLight(0xffffff, 0.45));

const key = new THREE.DirectionalLight(0xfff8f0, 1.5);
key.position.set(2, 5, 3);
key.castShadow = true;
key.shadow.mapSize.set(1024, 1024);
Object.assign(key.shadow.camera, { near: 0.5, far: 15, left: -3, right: 3, top: 5, bottom: -1 });
scene.add(key);

const fill = new THREE.DirectionalLight(0xd0e0ff, 0.45);
fill.position.set(-3, 2, 2);
scene.add(fill);

const sbLight = new THREE.PointLight(0xffffff, 1.2, 14);
sbLight.position.set(-0.2, 2.2, -3.5);
scene.add(sbLight);

// Rim/back light for figure separation from background
const rimLight = new THREE.DirectionalLight(0xffffff, 0.6);
rimLight.position.set(0, 3, -5);
scene.add(rimLight);

// Warm accent from below for pedestal grounding
const groundLight = new THREE.PointLight(0xfff0e0, 0.3, 3);
groundLight.position.set(-0.3, 0.3, 0.5);
scene.add(groundLight);

// ─── Seamless gray backdrop ──────────────────────────────
const wallMat = new THREE.MeshStandardMaterial({ color: 0x808080, roughness: 0.95 });
const backWall = new THREE.Mesh(new THREE.PlaneGeometry(18, 12), wallMat);
backWall.position.set(0, 5, -4.5);
backWall.receiveShadow = true;
scene.add(backWall);

const sideWallL = new THREE.Mesh(new THREE.PlaneGeometry(10, 12), wallMat);
sideWallL.rotation.y = Math.PI / 2;
sideWallL.position.set(-6, 5, 1);
scene.add(sideWallL);

const sideWallR = new THREE.Mesh(new THREE.PlaneGeometry(10, 12), wallMat);
sideWallR.rotation.y = -Math.PI / 2;
sideWallR.position.set(6, 5, 1);
scene.add(sideWallR);

const floorMat = new THREE.MeshStandardMaterial({ color: 0x8e8e8e, roughness: 0.92 });
const floor = new THREE.Mesh(new THREE.PlaneGeometry(18, 18), floorMat);
floor.rotation.x = -Math.PI / 2;
floor.receiveShadow = true;
scene.add(floor);

// ─── Large circular softbox (background) ─────────────────
const sbGroup = new THREE.Group();
const sbRing = new THREE.Mesh(
  new THREE.TorusGeometry(1.3, 0.055, 12, 64),
  new THREE.MeshStandardMaterial({ color: 0x181818, roughness: 0.3, metalness: 0.7 })
);
sbGroup.add(sbRing);

const sbDisc = new THREE.Mesh(
  new THREE.CircleGeometry(1.25, 64),
  new THREE.MeshStandardMaterial({
    color: 0xffffff, emissive: 0xffffff, emissiveIntensity: 2.0,
    roughness: 0.05, side: THREE.DoubleSide
  })
);
sbGroup.add(sbDisc);

const sbInner = new THREE.Mesh(
  new THREE.TorusGeometry(0.6, 0.018, 8, 48),
  new THREE.MeshStandardMaterial({ color: 0x333333, roughness: 0.3, metalness: 0.5 })
);
sbGroup.add(sbInner);

sbGroup.position.set(-0.2, 2.3, -4.2);
scene.add(sbGroup);

// ─── Rotating pedestal (foreground center-left) ──────────
const pedGroup = new THREE.Group();
const pedMat = new THREE.MeshStandardMaterial({ color: 0x1e1e1e, roughness: 0.25, metalness: 0.5 });

const pedBase = new THREE.Mesh(new THREE.CylinderGeometry(0.72, 0.78, 0.05, 32), pedMat);
pedBase.position.y = -0.025;
pedBase.receiveShadow = true;
pedGroup.add(pedBase);

const pedCyl = new THREE.Mesh(new THREE.CylinderGeometry(0.56, 0.60, 0.15, 32), pedMat);
pedCyl.position.y = 0.075;
pedCyl.castShadow = true;
pedCyl.receiveShadow = true;
pedGroup.add(pedCyl);

const pedTop = new THREE.Mesh(new THREE.CylinderGeometry(0.52, 0.52, 0.035, 32), pedMat);
pedTop.position.y = 0.172;
pedTop.castShadow = true;
pedGroup.add(pedTop);

pedGroup.position.set(-0.3, 0, 0.2);
scene.add(pedGroup);

// Soft contact shadow disc under pedestal
const shadowDisc = new THREE.Mesh(
  new THREE.CircleGeometry(0.85, 32),
  new THREE.MeshStandardMaterial({ color: 0x303030, roughness: 1, transparent: true, opacity: 0.3 })
);
shadowDisc.rotation.x = -Math.PI / 2;
shadowDisc.position.set(-0.3, 0.002, 0.2);
scene.add(shadowDisc);

// ─── Sneaker builder ─────────────────────────────────────
function buildSneaker(xOff, zOff, yRot) {
  const g = new THREE.Group();
  const white = new THREE.MeshStandardMaterial({ color: 0xf5f5f5, roughness: 0.95 });
  const sole  = new THREE.MeshStandardMaterial({ color: 0xd0d0d0, roughness: 0.88 });
  const acc   = new THREE.MeshStandardMaterial({ color: 0xe8e8e8, roughness: 0.9 });
  const lace  = new THREE.MeshStandardMaterial({ color: 0xf0f0f0, roughness: 0.82 });

  const os = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.05, 0.18), sole);
  os.position.set(0, 0.025, 0); os.castShadow = true; g.add(os);

  const ms = new THREE.Mesh(new THREE.BoxGeometry(0.44, 0.04, 0.17), acc);
  ms.position.set(0, 0.07, 0); g.add(ms);

  const lb = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.10, 0.16), white);
  lb.position.set(0, 0.14, 0); lb.castShadow = true; g.add(lb);

  const ub = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.10, 0.15), white);
  ub.position.set(-0.02, 0.22, 0); ub.castShadow = true; g.add(ub);

  const toe = new THREE.Mesh(
    new THREE.CylinderGeometry(0.08, 0.08, 0.16, 12, 1, false, 0, Math.PI), white
  );
  toe.rotation.z = Math.PI / 2; toe.rotation.y = Math.PI / 2;
  toe.position.set(0.20, 0.13, 0); toe.castShadow = true; g.add(toe);

  const heel = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.20, 0.15), white);
  heel.position.set(-0.17, 0.22, 0); heel.castShadow = true; g.add(heel);

  const col = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.05, 0.12), acc);
  col.position.set(-0.15, 0.33, 0); g.add(col);

  const tongue = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.07, 0.018), acc);
  tongue.position.set(-0.02, 0.30, 0.078);
  tongue.castShadow = true;
  g.add(tongue);

  for (let i = 0; i < 4; i++) {
    const lx = 0.08 - i * 0.045;
    const ly = 0.19 + i * 0.03;
    const l1 = new THREE.Mesh(new THREE.BoxGeometry(0.025, 0.007, 0.14), lace);
    l1.position.set(lx, ly, 0); l1.rotation.z = 0.35; g.add(l1);
    const l2 = new THREE.Mesh(new THREE.BoxGeometry(0.025, 0.007, 0.14), lace);
    l2.position.set(lx, ly + 0.006, 0); l2.rotation.z = -0.35; g.add(l2);
  }

  const es1 = new THREE.Mesh(new THREE.BoxGeometry(0.19, 0.015, 0.01), acc);
  es1.position.set(0, 0.20, 0.082); g.add(es1);
  const es2 = new THREE.Mesh(new THREE.BoxGeometry(0.19, 0.015, 0.01), acc);
  es2.position.set(0, 0.20, -0.082); g.add(es2);

  g.position.set(xOff, 0.19, zOff);
  g.rotation.y = yRot;
  return { group: g, tongue };
}

const sk1 = buildSneaker(0.10, -0.03, 0.18);
const sk2 = buildSneaker(-0.10, 0.03, -0.12);
pedGroup.add(sk1.group);
pedGroup.add(sk2.group);

// ─── Catchlight rings ────────────────────────────────────
const clGeo = new THREE.TorusGeometry(0.05, 0.008, 8, 24);
const clMat1 = new THREE.MeshStandardMaterial({
  color: 0xffffff, emissive: 0xffffff, emissiveIntensity: 3,
  transparent: true, opacity: 0, roughness: 0.05, metalness: 0.9
});
const clMat2 = clMat1.clone();

const cl1 = new THREE.Mesh(clGeo, clMat1);
cl1.position.set(0.17, 0.18, 0.07);
cl1.rotation.set(0.3, 0.8, 0);
sk1.group.add(cl1);

const cl2 = new THREE.Mesh(clGeo, clMat2);
cl2.position.set(0.15, 0.17, -0.05);
cl2.rotation.set(0.2, -0.5, 0);
sk2.group.add(cl2);

// ─── Stylist (midground right) ──────────────────────────
const styGroup = new THREE.Group();
const navy = new THREE.MeshStandardMaterial({ color: 0x1b2844, roughness: 0.85 });
const skin = new THREE.MeshStandardMaterial({ color: 0xd4a574, roughness: 0.7 });
const dark = new THREE.MeshStandardMaterial({ color: 0x252525, roughness: 0.85 });

// Torso (0.50 tall, center at y=1.10 → bottom at 0.85, top at 1.35)
const torso = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.50, 0.20), navy);
torso.position.y = 1.10; torso.castShadow = true; styGroup.add(torso);

// Head
const headM = new THREE.Mesh(new THREE.SphereGeometry(0.10, 16, 12), skin);
headM.position.y = 1.48; headM.castShadow = true; styGroup.add(headM);

// Neck
const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.045, 0.08, 8), skin);
neck.position.y = 1.38; styGroup.add(neck);

// Right arm (animated – reaches toward sneakers)
const rArmGroup = new THREE.Group();
const rUpper = new THREE.Mesh(new THREE.BoxGeometry(0.065, 0.28, 0.065), navy);
rUpper.position.y = -0.14; rArmGroup.add(rUpper);
const rFore = new THREE.Mesh(new THREE.BoxGeometry(0.055, 0.26, 0.055), navy);
rFore.position.y = -0.39; rArmGroup.add(rFore);
const rHand = new THREE.Mesh(new THREE.SphereGeometry(0.032, 8, 6), skin);
rHand.position.y = -0.53; rArmGroup.add(rHand);
rArmGroup.position.set(0.20, 1.32, 0);
styGroup.add(rArmGroup);

// Left arm (resting at side)
const lArm = new THREE.Mesh(new THREE.BoxGeometry(0.065, 0.50, 0.065), navy);
lArm.position.set(-0.20, 1.03, 0);
lArm.rotation.z = 0.08;
styGroup.add(lArm);

// Hips (connector between torso bottom and legs)
const hips = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.12, 0.18), dark);
hips.position.y = 0.83; hips.castShadow = true; styGroup.add(hips);

// Legs (connected to hips at y≈0.77, each leg 0.77 tall → foot at y≈0)
const lLeg = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.77, 0.10), dark);
lLeg.position.set(0.09, 0.385, 0); lLeg.castShadow = true; styGroup.add(lLeg);
const rLeg = new THREE.Mesh(new THREE.BoxGeometry(0.10, 0.77, 0.10), dark);
rLeg.position.set(-0.09, 0.385, 0); rLeg.castShadow = true; styGroup.add(rLeg);

// Feet
const lFoot = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.06, 0.14), dark);
lFoot.position.set(0.09, 0.03, 0.02); styGroup.add(lFoot);
const rFoot = new THREE.Mesh(new THREE.BoxGeometry(0.09, 0.06, 0.14), dark);
rFoot.position.set(-0.09, 0.03, 0.02); styGroup.add(rFoot);

styGroup.position.set(0.9, 0, 0.5);
styGroup.rotation.y = -0.55;
scene.add(styGroup);

// ─── Ribbon (satin strip) ────────────────────────────────
const ribMat = new THREE.MeshStandardMaterial({
  color: 0xffffff, roughness: 0.1, metalness: 0.2, side: THREE.DoubleSide,
  emissive: 0xeeeeff, emissiveIntensity: 0.15
});
const ribMesh = new THREE.Mesh(new THREE.BoxGeometry(1, 0.05, 0.01), ribMat);
ribMesh.castShadow = true;
scene.add(ribMesh);

// Small ribbon loop at sneaker lace
const ribLoop = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.018, 0.008), ribMat);
ribLoop.position.set(0.04, 0.21, 0.085);
sk1.group.add(ribLoop);

// ─── State application ───────────────────────────────────
function applyState(t) {
  // Pedestal rotation: 0.55 rad/s base, 0.85 rad/s after t=3.0
  const pedAngle = t <= 3.0
    ? 0.55 * t
    : 0.55 * 3.0 + 0.85 * (t - 3.0);
  pedGroup.rotation.y = pedAngle;

  // Stylist right arm: reach (0.3–1.5s), pull (1.5–3.0s)
  const reachT = smoothstep(0.3, 1.5, t);
  const pullT  = smoothstep(1.5, 3.0, t);
  rArmGroup.rotation.z = lerp(0.35, -0.4, reachT);
  rArmGroup.rotation.x = lerp(0, -0.35, reachT) + lerp(0, 0.12, pullT);

  // Ribbon: hand → lace anchor
  const handW = new THREE.Vector3(0.20, 1.32, 0);
  handW.applyEuler(new THREE.Euler(0, -0.55, 0));
  handW.add(styGroup.position);
  handW.x -= 0.3 * reachT;
  handW.y -= 0.50 * reachT;

  const laceW = new THREE.Vector3(0.14, 0.21, 0.10);
  laceW.applyAxisAngle(new THREE.Vector3(0, 1, 0), pedAngle);
  laceW.add(pedGroup.position);
  laceW.y += 0.19;

  const mid = new THREE.Vector3().addVectors(handW, laceW).multiplyScalar(0.5);
  const dir = new THREE.Vector3().subVectors(laceW, handW);
  const fullLen = dir.length();
  const effLen = lerp(fullLen, fullLen * 0.65, pullT);

  ribMesh.position.copy(mid);
  ribMesh.lookAt(laceW);
  ribMesh.scale.x = effLen;
  ribMesh.rotation.z = lerp(0.15, 0, pullT);

  // Tongue settles flat (2.0 – 3.5s)
  const tongueT = smoothstep(2.0, 3.5, t);
  sk1.tongue.rotation.x = lerp(-0.55, 0, tongueT);
  sk2.tongue.rotation.x = lerp(-0.45, 0, tongueT);

  // Catchlight rings (3.0 – 4.5s)
  const catchT = smoothstep(3.0, 4.5, t);
  clMat1.opacity = catchT;
  clMat1.emissiveIntensity = 3.0 + 5.0 * catchT;
  clMat2.opacity = catchT;
  clMat2.emissiveIntensity = 3.0 + 5.0 * catchT;
  const clScale = 1.0 + 0.3 * catchT;
  cl1.scale.setScalar(clScale);
  cl2.scale.setScalar(clScale);

  // Softbox glow intensifies
  sbLight.intensity = lerp(1.2, 2.5, catchT);
  sbDisc.material.emissiveIntensity = lerp(2.0, 3.5, catchT);
  key.intensity = lerp(1.5, 1.9, catchT);

  // Stylist subtle sway + lean forward during pull
  styGroup.rotation.y = -0.55 + Math.sin(t * 0.7) * 0.012;
  styGroup.rotation.x = lerp(0, 0.06, pullT);
}

function applyCamera(t) {
  const d = 1 - 0.03 * clamp01(t / DURATION);
  camera.position.set(-0.15 * d, 1.05, 3.2 * d);
  camera.lookAt(0.1, 0.8, 0);
}

function renderAt(t) {
  const ct = Math.max(0, Math.min(DURATION, t));
  applyCamera(ct);
  applyState(ct);
  renderer.render(scene, camera);
}

window.reconstruction = {
  pause() {},
  seek(seconds) { renderAt(seconds); },
  getCameraState() {
    return {
      position: [camera.position.x, camera.position.y, camera.position.z],
      quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w],
      fov: camera.fov
    };
  }
};

renderAt(0);
