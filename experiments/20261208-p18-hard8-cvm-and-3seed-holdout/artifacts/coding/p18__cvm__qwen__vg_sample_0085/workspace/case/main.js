import * as THREE from '../vendor/three.module.js';

const W = 960, H = 544, FPS = 24, FRAMES = 124, DUR = (FRAMES - 1) / FPS;

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H);
renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.6;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x181a24);

const camera = new THREE.PerspectiveCamera(48, W / H, 0.05, 60);

// ── Materials ──
const floorMat = new THREE.MeshStandardMaterial({ color: 0x353840, roughness: 0.25, metalness: 0.08 });
const wallMat = new THREE.MeshStandardMaterial({ color: 0x484c58, roughness: 0.8 });
const ceilMat = new THREE.MeshStandardMaterial({ color: 0x30333c, roughness: 0.9 });
const mirrorMat = new THREE.MeshStandardMaterial({ color: 0x8899bb, metalness: 0.97, roughness: 0.03 });
const rampMat = new THREE.MeshStandardMaterial({ color: 0x7a5533, roughness: 0.95 });
const ballMat = new THREE.MeshStandardMaterial({ color: 0x0d0d0d, roughness: 0.01, metalness: 0.55 });
const dumbMat = new THREE.MeshStandardMaterial({ color: 0xbcbccd, metalness: 0.95, roughness: 0.1 });
const bottleMat = new THREE.MeshPhysicalMaterial({ color: 0x33aaff, roughness: 0.12, metalness: 0, transparent: true, opacity: 0.82 });
const capMat = new THREE.MeshStandardMaterial({ color: 0xeeeeff, roughness: 0.3 });
const benchMat = new THREE.MeshStandardMaterial({ color: 0x555568, roughness: 0.6, metalness: 0.3 });
const benchLegMat = new THREE.MeshStandardMaterial({ color: 0x444455, roughness: 0.4, metalness: 0.7 });
const phoneMat = new THREE.MeshStandardMaterial({ color: 0x1e1e2a, roughness: 0.05, metalness: 0.85 });
const screenMat = new THREE.MeshStandardMaterial({ color: 0x111120, emissive: 0x3366ff, emissiveIntensity: 0, roughness: 0.02 });
const stripeMat = new THREE.MeshStandardMaterial({ color: 0x556688, roughness: 0.6 });
const padMat = new THREE.MeshStandardMaterial({ color: 0x282830, roughness: 0.95 });

// ── Hallway ──
const hall = new THREE.Group();
const floor = new THREE.Mesh(new THREE.BoxGeometry(16, 0.1, 6), floorMat);
floor.position.set(0, -0.05, 0);
floor.receiveShadow = true;
hall.add(floor);
for (let i = 0; i < 4; i++) {
  const s = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.01, 5), stripeMat);
  s.position.set(-4.5 + i * 3, 0.003, 0);
  hall.add(s);
}
const lw = new THREE.Mesh(new THREE.BoxGeometry(16, 4, 0.15), wallMat);
lw.position.set(0, 2, -3);
lw.receiveShadow = true;
hall.add(lw);
const rw = new THREE.Mesh(new THREE.BoxGeometry(16, 4, 0.08), mirrorMat);
rw.position.set(0, 2, 3);
rw.receiveShadow = true;
hall.add(rw);
const mfT = new THREE.Mesh(new THREE.BoxGeometry(16, 0.04, 0.04), new THREE.MeshStandardMaterial({ color: 0x777788, metalness: 0.8, roughness: 0.2 }));
mfT.position.set(0, 3.5, 2.96); hall.add(mfT);
const mfB = mfT.clone(); mfB.position.y = 0.5; hall.add(mfB);
const ceil = new THREE.Mesh(new THREE.BoxGeometry(16, 0.1, 6), ceilMat);
ceil.position.set(0, 4, 0); hall.add(ceil);
for (let i = 0; i < 4; i++) {
  const ls = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.03, 0.2),
    new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xffffff, emissiveIntensity: 3.5 }));
  ls.position.set(-4 + i * 3, 3.95, 0); hall.add(ls);
}
for (let i = 0; i < 5; i++) {
  const pad = new THREE.Mesh(new THREE.BoxGeometry(2.2, 1.2, 0.08), padMat);
  pad.position.set(-5.5 + i * 3, 1.0, -2.9); hall.add(pad);
}
scene.add(hall);

// ── Ramp (high end at x=-3.5, low end at x=-1.5) ──
const rampHi = { x: -3.5, y: 0.9 };
const rampLo = { x: -1.5, y: 0.15 };
const rampSlope = (rampHi.y - rampLo.y) / (rampHi.x - rampLo.x); // negative: -0.375
const rampAngle = Math.atan(Math.abs(rampSlope)); // ~0.359
const rampCX = (rampHi.x + rampLo.x) / 2; // -2.5
const rampCY = (rampHi.y + rampLo.y) / 2 - 0.05; // surface center minus half-thickness = 0.475
const rampGroup = new THREE.Group();
const rampMesh = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.1, 0.7), rampMat);
rampMesh.rotation.z = rampAngle; // positive z-rotation tilts left side up
rampMesh.position.set(rampCX, rampCY, 0);
rampMesh.castShadow = true; rampMesh.receiveShadow = true;
rampGroup.add(rampMesh);
const supMat = new THREE.MeshStandardMaterial({ color: 0x505060, metalness: 0.6, roughness: 0.4 });
// Support at high end
const supHi = new THREE.Mesh(new THREE.BoxGeometry(0.08, rampHi.y, 0.7), supMat);
supHi.position.set(rampHi.x, rampHi.y / 2 - 0.05, 0);
supHi.castShadow = true; rampGroup.add(supHi);
// Support at low end (shorter)
const supLo = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.4, 0.7), supMat);
supLo.position.set(rampLo.x, 0.15, 0);
supLo.castShadow = true; rampGroup.add(supLo);
// Rubber grip strips
for (let i = 0; i < 4; i++) {
  const strip = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.012, 0.06),
    new THREE.MeshStandardMaterial({ color: 0x3a2a1a, roughness: 1.0 }));
  strip.rotation.z = rampAngle;
  strip.position.set(rampCX, rampCY + 0.055, -0.2 + i * 0.14);
  rampGroup.add(strip);
}
scene.add(rampGroup);

// Ramp surface height at any x
function rampSurfaceY(x) {
  return rampHi.y + (x - rampHi.x) * rampSlope;
}

// ── Bowling Ball ──
const BR = 0.24;
const ball = new THREE.Mesh(new THREE.SphereGeometry(BR, 32, 32), ballMat);
ball.castShadow = true; ball.receiveShadow = true;
scene.add(ball);
const holeMat = new THREE.MeshStandardMaterial({ color: 0x3a3a3a, roughness: 0.5 });
for (let i = 0; i < 3; i++) {
  const hole = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.035, 8), holeMat);
  hole.position.set(0.05 * (i - 1), BR + 0.005, 0);
  ball.add(hole);
}

// ── Dumbbell ──
const dumbbellGroup = new THREE.Group();
const dbBar = new THREE.Mesh(new THREE.CylinderGeometry(0.032, 0.032, 0.6, 12), dumbMat);
dbBar.rotation.z = Math.PI / 2; dbBar.castShadow = true;
dumbbellGroup.add(dbBar);
for (let side = -1; side <= 1; side += 2) {
  const w1 = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 0.15, 16), dumbMat);
  w1.rotation.z = Math.PI / 2; w1.position.x = side * 0.28; w1.castShadow = true;
  dumbbellGroup.add(w1);
  const w2 = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, 0.11, 16), dumbMat);
  w2.rotation.z = Math.PI / 2; w2.position.x = side * 0.17; w2.castShadow = true;
  dumbbellGroup.add(w2);
}
dumbbellGroup.position.set(0, 0.12, 0.15);
scene.add(dumbbellGroup);

// ── Water Bottles ──
const bottles = [];
const bottleXs = [2.0, 2.4, 2.8, 3.2];
const bottleZ = 2.5;
const bH = 0.42, bR = 0.085;
for (let i = 0; i < 4; i++) {
  const pivot = new THREE.Group();
  pivot.position.set(bottleXs[i], 0, bottleZ);
  const body = new THREE.Mesh(new THREE.CylinderGeometry(bR, bR * 0.78, bH, 16), bottleMat);
  body.position.y = bH / 2; body.castShadow = true;
  pivot.add(body);
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.045, 0.05, 8), capMat);
  cap.position.y = bH + 0.025; pivot.add(cap);
  const label = new THREE.Mesh(new THREE.CylinderGeometry(bR + 0.003, bR + 0.003, 0.11, 16),
    new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.4 }));
  label.position.y = bH * 0.48; pivot.add(label);
  scene.add(pivot);
  bottles.push(pivot);
}

// ── Bench ──
const benchGroup = new THREE.Group();
const benchTop = new THREE.Mesh(new THREE.BoxGeometry(1.8, 0.07, 0.6), benchMat);
benchTop.position.y = 0.45; benchTop.castShadow = true; benchTop.receiveShadow = true;
benchGroup.add(benchTop);
for (let i = 0; i < 2; i++) {
  const leg = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.45, 0.5), benchLegMat);
  leg.position.set(-0.7 + i * 1.4, 0.225, 0); leg.castShadow = true;
  benchGroup.add(leg);
}
benchGroup.position.set(4.8, 0, 2.0);
scene.add(benchGroup);

// ── Phone ──
const phoneGroup = new THREE.Group();
const phoneBody = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.022, 0.11), phoneMat);
phoneBody.castShadow = true;
phoneGroup.add(phoneBody);
const phoneScreen = new THREE.Mesh(new THREE.BoxGeometry(0.19, 0.004, 0.09), screenMat);
phoneScreen.position.y = 0.014;
phoneGroup.add(phoneScreen);
phoneGroup.position.set(5.1, 0.49, 2.0);
scene.add(phoneGroup);

// ── Lighting ──
scene.add(new THREE.AmbientLight(0x556688, 1.4));
const keyLight = new THREE.DirectionalLight(0xffeedd, 2.8);
keyLight.position.set(2, 4.5, 2);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(2048, 2048);
keyLight.shadow.camera.left = -8;
keyLight.shadow.camera.right = 8;
keyLight.shadow.camera.top = 5;
keyLight.shadow.camera.bottom = -5;
keyLight.shadow.camera.near = 0.5;
keyLight.shadow.camera.far = 15;
keyLight.shadow.bias = -0.002;
scene.add(keyLight);
const fillLight = new THREE.DirectionalLight(0x7799cc, 0.7);
fillLight.position.set(-3, 3, -2);
scene.add(fillLight);
const rimLight = new THREE.PointLight(0x5588ff, 1.8, 10);
rimLight.position.set(0, 3, 2.5);
scene.add(rimLight);
const rampLight = new THREE.PointLight(0xffaa44, 1.5, 5);
rampLight.position.set(-2.8, 2.5, 0);
scene.add(rampLight);
const phoneLight = new THREE.PointLight(0x4488ff, 0, 4);
phoneLight.position.set(5.0, 0.9, 2.0);
scene.add(phoneLight);

// ── Timing ──
const T_RAMP_END = 0.9;
const T_HIT_DB = 1.2;
const T_DB_START = 1.3;
const T_DB_REACH = 2.2;
const T_B1 = 2.3;
const T_B2 = 2.7;
const T_B3 = 3.1;
const T_B4 = 3.5;
const T_PHONE = 3.8;
const T_PHONE_END = 4.5;
const T_SCREEN = 4.3;

function easeOutCubic(t) { return 1 - Math.pow(1 - t, 3); }
function easeInQuad(t) { return t * t; }
function easeInOutQuad(t) { return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; }
function lerp(a, b, t) { return a + (b - a) * t; }
function clamp01(t) { return Math.max(0, Math.min(1, t)); }

// Ball: on ramp surface, then floor roll to dumbbell, then past
function ballState(t) {
  const rampEndX = rampLo.x; // -1.5
  const dbX = 0.0;
  let x, y, z, rz;
  if (t <= T_RAMP_END) {
    const p = easeInQuad(clamp01(t / T_RAMP_END));
    x = lerp(rampHi.x, rampEndX, p);
    y = rampSurfaceY(x) + BR;
    z = 0;
    rz = p * Math.PI * 3;
  } else if (t < T_HIT_DB) {
    const p = easeInOutQuad(clamp01((t - T_RAMP_END) / (T_HIT_DB - T_RAMP_END)));
    x = lerp(rampEndX, dbX, p);
    y = BR;
    z = lerp(0, 0.1, p);
    rz = Math.PI * 3 + p * Math.PI * 2;
  } else {
    const p = clamp01((t - T_HIT_DB) / 1.0);
    x = lerp(dbX, 0.8, easeOutCubic(p));
    y = BR;
    z = 0.15;
    rz = Math.PI * 5 + p * Math.PI * 0.5;
  }
  return { pos: new THREE.Vector3(x, y, z), rz };
}

function dbState(t) {
  const s = new THREE.Vector3(0, 0.12, 0.15);
  const e = new THREE.Vector3(2.25, 0.12, 2.4);
  let p, ry, tx;
  if (t < T_DB_START) { p = 0; ry = 0; tx = 0; }
  else if (t < T_DB_REACH) {
    p = easeOutCubic((t - T_DB_START) / (T_DB_REACH - T_DB_START));
    ry = p * 0.7;
    tx = Math.sin(p * Math.PI) * 0.1;
  } else { p = 1; ry = 0.7; tx = 0; }
  const pos = new THREE.Vector3().lerpVectors(s, e, p);
  return { pos, ry, tx };
}

function bottleState(i, t) {
  const t0 = T_B1 + i * 0.4;
  let ang = 0;
  if (t >= t0) ang = clamp01((t - t0) / 0.4) * (Math.PI / 2);
  return ang;
}

function phoneState(t) {
  let x = 5.1, rz = 0, glow = 0;
  if (t >= T_PHONE && t < T_PHONE_END) {
    const p = easeOutCubic((t - T_PHONE) / (T_PHONE_END - T_PHONE));
    x = lerp(5.1, 4.4, p);
    rz = p * 0.08;
  } else if (t >= T_PHONE_END) { x = 4.4; rz = 0.08; }
  if (t >= T_SCREEN) glow = clamp01((t - T_SCREEN) / 0.5) * 5.0;
  return { pos: new THREE.Vector3(x, 0.49, 2.0), rz, glow };
}

// Camera: low, tracking, ad-style
function camState(t) {
  let pos, la;
  if (t < T_RAMP_END) {
    // Track ball on ramp - low, close
    const p = t / T_RAMP_END;
    pos = new THREE.Vector3(lerp(-4.2, -2.2, p), lerp(0.8, 0.55, p), lerp(1.8, 1.5, p));
    la = new THREE.Vector3(lerp(-3.0, -1.5, p), 0.5, 0);
  } else if (t < T_HIT_DB) {
    // Ball approaching dumbbell - low tracking
    const p = (t - T_RAMP_END) / (T_HIT_DB - T_RAMP_END);
    pos = new THREE.Vector3(lerp(-2.2, -0.8, p), 0.5, lerp(1.5, 1.2, p));
    la = new THREE.Vector3(lerp(-1.0, 0.0, p), 0.25, 0.05);
  } else if (t < T_DB_REACH) {
    // Track dumbbell skidding - low side angle
    const p = (t - T_HIT_DB) / (T_DB_REACH - T_HIT_DB);
    pos = new THREE.Vector3(lerp(-0.8, 0.8, p), 0.55, lerp(1.2, 1.0, p));
    la = new THREE.Vector3(lerp(0.0, 2.3, p), 0.3, lerp(0.1, 2.3, p));
  } else {
    // Track bottles toppling then phone - tighter, lower
    const p = clamp01((t - T_DB_REACH) / (DUR - T_DB_REACH));
    pos = new THREE.Vector3(lerp(0.8, 2.8, p), lerp(0.55, 0.7, p), lerp(1.0, 0.4, p));
    la = new THREE.Vector3(lerp(2.5, 4.8, p), 0.35, lerp(2.3, 2.0, p));
  }
  return { pos, la };
}

function doSeek(t) {
  t = Math.max(0, Math.min(DUR, t));

  const bs = ballState(t);
  ball.position.copy(bs.pos);
  ball.rotation.set(0, 0, bs.rz);

  const ds = dbState(t);
  dumbbellGroup.position.copy(ds.pos);
  dumbbellGroup.rotation.set(ds.tx, ds.ry, 0);

  for (let i = 0; i < 4; i++) {
    bottles[i].rotation.z = -bottleState(i, t);
  }

  const ps = phoneState(t);
  phoneGroup.position.copy(ps.pos);
  phoneGroup.rotation.z = ps.rz;
  screenMat.emissiveIntensity = ps.glow;
  phoneLight.intensity = ps.glow * 1.5;

  const cs = camState(t);
  camera.position.copy(cs.pos);
  camera.lookAt(cs.la);

  renderer.render(scene, camera);
}

window.reconstruction = {
  pause() {},
  seek(seconds) { doSeek(seconds); },
  getCameraState() {
    return {
      position: [camera.position.x, camera.position.y, camera.position.z],
      quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w],
      fov: camera.fov
    };
  }
};

doSeek(0);
