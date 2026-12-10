import * as THREE from "../vendor/three.module.js";

// ---- deterministic pseudo-random (no wall clock / unseeded Math.random) ----
function rnd(i, salt) {
  const x = Math.sin((i + 1) * 127.1 + (salt + 1) * 311.7) * 43758.5453123;
  return x - Math.floor(x);
}
function clamp01(x) { return Math.max(0, Math.min(1, x)); }
function smoothstep(x) { x = clamp01(x); return x * x * (3 - 2 * x); }

// ---- contract constants ----
const FPS = 24;
const T_IMPACT = 3.0;            // seconds where the bottle meets the rock
const FOV = 50;
const BG = 0x0a0d13;
const IMPACT = new THREE.Vector3(4.3, 2.2, 0);

// ---- renderer / scene ----
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
renderer.setPixelRatio(1);
renderer.setSize(960, 544);
renderer.setClearColor(BG, 1);
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(BG);
scene.fog = new THREE.Fog(BG, 16, 42);

const camera = new THREE.PerspectiveCamera(FOV, 960 / 544, 0.1, 200);
scene.add(camera);

// ---- lights ----
const amb = new THREE.AmbientLight(0x394152, 1.25);
scene.add(amb);
const key = new THREE.DirectionalLight(0xffffff, 1.5);
key.position.set(-6, 10, 8);
scene.add(key);
const fill = new THREE.DirectionalLight(0x6f86c0, 0.55);
fill.position.set(8, 3, -6);
scene.add(fill);
const rim = new THREE.DirectionalLight(0xbfe9ff, 0.5);
rim.position.set(2, 4, -10);
scene.add(rim);
const impactLight = new THREE.PointLight(0xd8f4ff, 0, 22, 2);
impactLight.position.copy(IMPACT);
scene.add(impactLight);

// ---- ground ----
const ground = new THREE.Mesh(
  new THREE.PlaneGeometry(120, 120),
  new THREE.MeshStandardMaterial({ color: 0x151a22, roughness: 1.0, metalness: 0.0 })
);
ground.rotation.x = -Math.PI / 2;
ground.position.y = -0.02;
scene.add(ground);

// ---- rugged solid rock ----
function buildRock() {
  const geo = new THREE.IcosahedronGeometry(2.5, 4);
  const pos = geo.attributes.position;
  const v = new THREE.Vector3();
  const seen = new Map();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    const key2 = v.x.toFixed(3) + "," + v.y.toFixed(3) + "," + v.z.toFixed(3);
    let disp;
    if (seen.has(key2)) { disp = seen.get(key2); }
    else {
      const h = Math.sin(v.x * 12.9898 + v.y * 78.233 + v.z * 37.719) * 43758.5453;
      const f = h - Math.floor(h);
      disp = (f - 0.5) * 0.85;
      seen.set(key2, disp);
    }
    const len = 2.5 + disp;
    v.normalize().multiplyScalar(len);
    v.y *= 0.82;                 // flatten into a solid outcrop
    pos.setXYZ(i, v.x, v.y, v.z);
  }
  geo.computeVertexNormals();
  const mat = new THREE.MeshStandardMaterial({
    color: 0x6f757e, roughness: 0.94, metalness: 0.0, flatShading: true
  });
  const rock = new THREE.Mesh(geo, mat);
  rock.position.set(6.3, 1.35, 0);
  rock.rotation.y = 0.6;
  return rock;
}
scene.add(buildRock());

// a couple of small rubble rocks for rugged context
for (let i = 0; i < 4; i++) {
  const g = new THREE.IcosahedronGeometry(0.5 + rnd(i, 3) * 0.5, 1);
  const p = g.attributes.position;
  const vv = new THREE.Vector3();
  for (let j = 0; j < p.count; j++) {
    vv.fromBufferAttribute(p, j);
    const h = Math.sin(vv.x * 9.1 + vv.y * 5.2 + vv.z * 7.3) * 43758.5453;
    const f = h - Math.floor(h);
    vv.multiplyScalar(1 + (f - 0.5) * 0.6);
    p.setXYZ(j, vv.x, vv.y, vv.z);
  }
  g.computeVertexNormals();
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({
    color: 0x525860, roughness: 1, flatShading: true
  }));
  m.position.set(3.0 + i * 1.7 + rnd(i, 7) * 0.6, 0.3 + rnd(i, 8) * 0.3, -2.2 + rnd(i, 9) * 3.5);
  scene.add(m);
}

// ---- glass bottle (procedural lathe) ----
function bottleProfile() {
  const pts = [];
  const R = [
    [0.0, 0.0], [0.24, 0.02], [0.36, 0.10], [0.40, 0.35], [0.40, 1.0],
    [0.37, 1.18], [0.16, 1.48], [0.15, 1.95], [0.17, 2.05], [0.11, 2.09]
  ];
  for (const [x, y] of R) pts.push(new THREE.Vector2(x, y));
  return pts;
}
const glassMat = new THREE.MeshPhysicalMaterial({
  color: 0xd8f6ff, metalness: 0.0, roughness: 0.05, transparent: true,
  opacity: 0.62, clearcoat: 1.0, clearcoatRoughness: 0.03, side: THREE.DoubleSide,
  depthWrite: false, emissive: 0x10222a, emissiveIntensity: 0.5
});
const outlineMat = new THREE.MeshBasicMaterial({
  color: 0x9fe9ff, side: THREE.BackSide, transparent: true, opacity: 0.4
});
const bottleGeo = new THREE.LatheGeometry(bottleProfile(), 48);
const bottle = new THREE.Mesh(bottleGeo, glassMat);
const bottleOutline = new THREE.Mesh(bottleGeo, outlineMat);
bottleOutline.scale.setScalar(1.05);
const bottleGroup = new THREE.Group();
bottleGroup.add(bottle, bottleOutline);
bottleGroup.scale.setScalar(1.5);
scene.add(bottleGroup);

// ---- motion streaks (force cue) ----
const streakMat = new THREE.LineBasicMaterial({ color: 0x9fe9ff, transparent: true, opacity: 0.4 });
const streaks = [];
for (let i = 0; i < 3; i++) {
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(6), 3));
  const line = new THREE.Line(g, streakMat);
  line.frustumCulled = false;
  scene.add(line);
  streaks.push(line);
}

// ---- glass shards ----
const SHARDS = 30;
const shardSpecs = [];
for (let i = 0; i < SHARDS; i++) {
  const a = rnd(i, 11);
  const b = rnd(i, 12);
  const c = rnd(i, 13);
  const d = rnd(i, 14);
  shardSpecs.push({
    p0: new THREE.Vector3(
      IMPACT.x + (a - 0.5) * 0.7,
      IMPACT.y + (b - 0.5) * 0.7,
      IMPACT.z + (c - 0.5) * 0.7
    ),
    v0: new THREE.Vector3(
      -(2.5 + 6.0 * a),          // knock back left, away from rock
      (2.0 + 7.5 * b),           // up
      (c - 0.5) * 5.0            // spread in depth
    ),
    spinAxis: new THREE.Vector3(a - 0.5, b - 0.5, c - 0.5).normalize(),
    spinRate: (d - 0.5) * 24,
    size: 0.12 + 0.26 * rnd(i, 15)
  });
}
const shardGeo = new THREE.TetrahedronGeometry(1);
const shardMat = new THREE.MeshPhysicalMaterial({
  color: 0xcfeef4, metalness: 0.0, roughness: 0.05, transparent: true,
  opacity: 0.7, clearcoat: 1.0, clearcoatRoughness: 0.03, side: THREE.DoubleSide
});
const shardGroup = new THREE.Group();
for (let i = 0; i < SHARDS; i++) {
  const m = new THREE.Mesh(shardGeo, shardMat);
  m.scale.setScalar(shardSpecs[i].size);
  shardGroup.add(m);
}
shardGroup.visible = false;
scene.add(shardGroup);

// ---- impact shock ring ----
const ringMat = new THREE.MeshBasicMaterial({
  color: 0xd8f4ff, transparent: true, opacity: 0.0, side: THREE.DoubleSide, depthWrite: false
});
const ring = new THREE.Mesh(new THREE.TorusGeometry(1, 0.05, 8, 40), ringMat);
ring.position.copy(IMPACT);
ring.visible = false;
scene.add(ring);

// ---- bottle flight path (pure function of s in [0,1]) ----
function pathAt(s) {
  const x = -11 + (IMPACT.x - (-11)) * s;
  const yBase = 3.6 + (IMPACT.y - 3.6) * s;
  const arc = 2.6 * s * (1 - s);
  return new THREE.Vector3(x, yBase + arc, 0);
}
function tangentAt(s) {
  const e = 0.001;
  const a = pathAt(Math.max(0, s - e));
  const b = pathAt(Math.min(1, s + e));
  return b.sub(a).normalize();
}
const UP = new THREE.Vector3(0, 1, 0);

// camera states
const FLIGHT_END_POS = new THREE.Vector3(pathAt(1).x * 0.5 - 1.2, pathAt(1).y * 0.5 + 1.6, 13.5);
const AFTER_POS = new THREE.Vector3(2.4, 2.5, 12.0);
const CAMERA_TARGET = new THREE.Vector3(IMPACT.x, IMPACT.y, 0);
const _q = new THREE.Quaternion();
const _spin = new THREE.Quaternion();
const _spinY = new THREE.Vector3(0, 1, 0);

function setCamera(t) {
  let pos;
  if (t < T_IMPACT) {
    const s = t / T_IMPACT;
    const b = pathAt(s);
    pos = new THREE.Vector3(b.x * 0.5 - 1.2, b.y * 0.5 + 1.6, 13.5);
    const ahead = pathAt(Math.min(1, s + 0.06));
    camera.position.copy(pos);
    camera.lookAt(ahead);
    return;
  }
  const dt = t - T_IMPACT;
  const mix = smoothstep(dt / 0.3);
  pos = FLIGHT_END_POS.clone().lerp(AFTER_POS, mix);
  const amp = 0.16 * Math.exp(-dt / 0.45);
  pos.x += Math.sin(t * 55.0) * amp;
  pos.y += Math.cos(t * 47.0) * amp * 0.6;
  camera.position.copy(pos);
  camera.lookAt(CAMERA_TARGET);
}

function updateScene(t) {
  const beforeImpact = t < T_IMPACT;
  // bottle
  bottleGroup.visible = beforeImpact;
  if (beforeImpact) {
    const s = t / T_IMPACT;
    const p = pathAt(s);
    const dir = tangentAt(s);
    bottleGroup.position.copy(p);
    _q.setFromUnitVectors(UP, dir);
    _spin.setFromAxisAngle(_spinY, s * Math.PI * 5);
    bottleGroup.quaternion.copy(_q.multiply(_spin));
  }

  // streaks (force cue) only in flight
  for (let k = 0; k < streaks.length; k++) {
    const line = streaks[k];
    if (!beforeImpact) { line.visible = false; continue; }
    const sNow = t / T_IMPACT;
    const back = sNow - (k + 1) * 0.05;
    line.visible = back > 0;
    if (!line.visible) continue;
    const p0 = pathAt(sNow);
    const p1 = pathAt(back);
    const off = (k - 1) * 0.12;
    const arr = line.geometry.attributes.position.array;
    arr[0] = p0.x; arr[1] = p0.y + off; arr[2] = p0.z;
    arr[3] = p1.x; arr[4] = p1.y + off; arr[5] = p1.z;
    line.geometry.attributes.position.needsUpdate = true;
    line.material.opacity = 0.4 * (1 - k * 0.25);
  }

  // shards + ring after impact
  shardGroup.visible = !beforeImpact;
  ring.visible = !beforeImpact;
  if (!beforeImpact) {
    const dt = t - T_IMPACT;
    shardMat.opacity = 0.7 * (1 - smoothstep((dt - 3.4) / 1.4));
    for (let i = 0; i < SHARDS; i++) {
      const spec = shardSpecs[i];
      const m = shardGroup.children[i];
      const px = spec.p0.x + spec.v0.x * dt;
      const py = spec.p0.y + spec.v0.y * dt - 0.5 * 13 * dt * dt;
      const pz = spec.p0.z + spec.v0.z * dt;
      m.position.set(px, Math.max(-0.05, py), pz);
      m.quaternion.setFromAxisAngle(spec.spinAxis, spec.spinRate * dt);
    }
    // shock ring
    const rd = clamp01(dt / 0.5);
    ring.scale.setScalar(0.4 + rd * 3.6);
    ringMat.opacity = 0.85 * (1 - rd);
  }

  // impact flash light
  impactLight.intensity = beforeImpact ? 0 : 46 * Math.exp(-(t - T_IMPACT) / 0.28);

  setCamera(t);
  renderer.render(scene, camera);
}

// ---- required time control ----
window.reconstruction = {
  pause() { /* no wall-clock animation; seek drives everything */ },
  seek(seconds) {
    updateScene(seconds);
  },
  getCameraState() {
    return {
      position: [camera.position.x, camera.position.y, camera.position.z],
      quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w],
      fov: camera.fov
    };
  }
};

// initial render at t=0
updateScene(0);
