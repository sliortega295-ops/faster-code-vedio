import * as THREE from '../vendor/three.module.js';

const W = 960, H = 544, FPS = 24, FRAMES = 124;
const DURATION = (FRAMES - 1) / FPS; // 5.125s

// === Scene setup ===
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x12121f);
scene.fog = new THREE.Fog(0x12121f, 18, 35);

const camera = new THREE.PerspectiveCamera(42, W / H, 0.1, 100);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(W, H);
renderer.setPixelRatio(1);
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);

// === Lighting ===
const ambient = new THREE.AmbientLight(0x404068, 1.0);
scene.add(ambient);

const keyLight = new THREE.DirectionalLight(0xfff0e0, 2.2);
keyLight.position.set(4, 12, 8);
scene.add(keyLight);

const fillLight = new THREE.DirectionalLight(0x6688cc, 0.7);
fillLight.position.set(-6, 4, -4);
scene.add(fillLight);

const ballLight = new THREE.PointLight(0xff4466, 1.2, 10);
scene.add(ballLight);

const groundLight = new THREE.PointLight(0x334466, 0.5, 8);
groundLight.position.set(0, 0.5, 0);
scene.add(groundLight);

// === Ground ===
const groundGeo = new THREE.PlaneGeometry(30, 30, 1, 1);
const groundMat = new THREE.MeshStandardMaterial({
  color: 0x1e1e30,
  roughness: 0.7,
  metalness: 0.15
});
const ground = new THREE.Mesh(groundGeo, groundMat);
ground.rotation.x = -Math.PI / 2;
scene.add(ground);

// Grid
const grid = new THREE.GridHelper(30, 30, 0x2e2e48, 0x222238);
grid.position.y = 0.005;
scene.add(grid);

// Subtle ground accent lines
const lineMat = new THREE.LineBasicMaterial({ color: 0x444466, transparent: true, opacity: 0.3 });
const centerLineGeo = new THREE.BufferGeometry().setFromPoints([
  new THREE.Vector3(-10, 0.01, 0), new THREE.Vector3(10, 0.01, 0)
]);
scene.add(new THREE.Line(centerLineGeo, lineMat));

// === Ball ===
const R = 1.15;
const ballGeo = new THREE.SphereGeometry(R, 64, 64);
const ballMat = new THREE.MeshStandardMaterial({
  color: 0xff2d55,
  roughness: 0.22,
  metalness: 0.05,
  emissive: 0x550015,
  emissiveIntensity: 0.5
});
const ball = new THREE.Mesh(ballGeo, ballMat);
scene.add(ball);

// Specular highlight sphere (slightly smaller, lighter color, positioned offset)
const specGeo = new THREE.SphereGeometry(R * 0.35, 16, 16);
const specMat = new THREE.MeshBasicMaterial({ color: 0xff8899, transparent: true, opacity: 0.3 });
const spec = new THREE.Mesh(specGeo, specMat);
ball.add(spec);
spec.position.set(0.25, 0.3, 0.4);

// === Shadow blob ===
const shadowGeo = new THREE.CircleGeometry(R * 1.4, 48);
const shadowMat = new THREE.MeshBasicMaterial({
  color: 0x000000,
  transparent: true,
  opacity: 0.5,
  depthWrite: false
});
const shadow = new THREE.Mesh(shadowGeo, shadowMat);
shadow.rotation.x = -Math.PI / 2;
shadow.position.y = 0.01;
scene.add(shadow);

// === Impact ring ===
const ringGeo = new THREE.RingGeometry(0.9, 1.5, 48);
const ringMat = new THREE.MeshBasicMaterial({
  color: 0xffcc44,
  transparent: true,
  opacity: 0,
  side: THREE.DoubleSide,
  depthWrite: false
});
const ring = new THREE.Mesh(ringGeo, ringMat);
ring.rotation.x = -Math.PI / 2;
ring.position.y = 0.02;
scene.add(ring);

// Second ring (inner, white-hot)
const ring2Geo = new THREE.RingGeometry(0.5, 0.8, 48);
const ring2Mat = new THREE.MeshBasicMaterial({
  color: 0xffffff,
  transparent: true,
  opacity: 0,
  side: THREE.DoubleSide,
  depthWrite: false
});
const ring2 = new THREE.Mesh(ring2Geo, ring2Mat);
ring2.rotation.x = -Math.PI / 2;
ring2.position.y = 0.02;
scene.add(ring2);

// === Impact particles (procedural) ===
const PCOUNT = 30;
const pPos = new Float32Array(PCOUNT * 3);
const pCol = new Float32Array(PCOUNT * 3);
const pGeo = new THREE.BufferGeometry();
pGeo.setAttribute('position', new THREE.BufferAttribute(pPos, 3));
pGeo.setAttribute('color', new THREE.BufferAttribute(pCol, 3));
const pMat = new THREE.PointsMaterial({
  size: 0.12,
  vertexColors: true,
  transparent: true,
  opacity: 0,
  depthWrite: false
});
const particles = new THREE.Points(pGeo, pMat);
scene.add(particles);

// Deterministic particle data
function sRand(seed) {
  const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
}
const pData = [];
for (let i = 0; i < PCOUNT; i++) {
  pData.push({
    angle: (i / PCOUNT) * Math.PI * 2 + sRand(i) * 0.3,
    speed: 1.5 + sRand(i + 50) * 2.5,
    up: 1.0 + sRand(i + 100) * 2.0,
    hue: sRand(i + 200) // 0=red, 1=orange
  });
}

// === Motion trail (fading ghost spheres) ===
const TRAIL_N = 8;
const trailGeo = new THREE.SphereGeometry(R * 0.9, 16, 16);
const trails = [];
for (let i = 0; i < TRAIL_N; i++) {
  const m = new THREE.MeshBasicMaterial({
    color: 0xff3355,
    transparent: true,
    opacity: 0,
    depthWrite: false
  });
  const mesh = new THREE.Mesh(trailGeo, m);
  scene.add(mesh);
  trails.push(mesh);
}

// === Trajectory (parametric, no accumulated state) ===

const I1 = 1.0;   // first impact
const I2 = 2.6;   // second impact
const I3 = 3.8;   // third impact

function easeInQ(t) { return t * t; }
function easeOutQ(t) { return t * (2 - t); }
function easeIO(t) {
  return t < 0.5 ? 4*t*t*t : 1 - Math.pow(-2*t+2, 3)/2;
}
function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
function smoothstep(a, b, t) {
  const x = clamp((t - a) / (b - a), 0, 1);
  return x * x * (3 - 2 * x);
}

function getBall(t) {
  t = clamp(t, 0, DURATION);
  let x, y, z, sx, sy, sz;

  if (t < I1) {
    // Phase 1: Forceful throw from upper-left to center (0 → 1.0s)
    const p = t / I1;
    x = -3.8 + 3.8 * easeIO(p);
    z = 1.2 - 1.2 * easeIO(p);
    y = R + 6.5 * (1.0 - easeInQ(p));
    // Stretch during fast fall (more stretch near ground)
    const sf = easeInQ(p) * 0.35;
    sy = 1.0 + sf;
    sx = 1.0 - sf * 0.35;
    sz = 1.0 - sf * 0.35;

  } else if (t < I1 + 0.12) {
    // Squash 1 (big)
    const p = (t - I1) / 0.12;
    const s = Math.sin(p * Math.PI);
    x = 0; z = 0;
    y = R * (1 - s * 0.55);
    sy = 1 - s * 0.55;
    sx = 1 + s * 0.5;
    sz = 1 + s * 0.5;

  } else if (t < I2) {
    // Bounce 2 (high)
    const p = (t - I1 - 0.12) / (I2 - I1 - 0.12);
    x = 0.4 * Math.sin(p * Math.PI);
    z = 0;
    y = R + 5.0 * Math.sin(p * Math.PI);
    // Stretch at apex
    const st = Math.abs(Math.cos(p * Math.PI)) * 0.15;
    sy = 1 + st;
    sx = 1 - st * 0.4;
    sz = 1 - st * 0.4;

  } else if (t < I2 + 0.1) {
    // Squash 2
    const p = (t - I2) / 0.1;
    const s = Math.sin(p * Math.PI);
    x = 0.4; z = 0;
    y = R * (1 - s * 0.4);
    sy = 1 - s * 0.4;
    sx = 1 + s * 0.36;
    sz = 1 + s * 0.36;

  } else if (t < I3) {
    // Bounce 3 (medium)
    const p = (t - I2 - 0.1) / (I3 - I2 - 0.1);
    x = 0.25 * Math.sin(p * Math.PI);
    z = 0;
    y = R + 2.5 * Math.sin(p * Math.PI);
    const st = Math.abs(Math.cos(p * Math.PI)) * 0.08;
    sy = 1 + st;
    sx = 1 - st * 0.4;
    sz = 1 - st * 0.4;

  } else if (t < I3 + 0.08) {
    // Squash 3
    const p = (t - I3) / 0.08;
    const s = Math.sin(p * Math.PI);
    x = 0.25; z = 0;
    y = R * (1 - s * 0.25);
    sy = 1 - s * 0.25;
    sx = 1 + s * 0.22;
    sz = 1 + s * 0.22;

  } else {
    // Settling / final small bounce
    const p = clamp((t - I3 - 0.08) / (DURATION - I3 - 0.08), 0, 1);
    x = 0.15 * (1 - p);
    z = 0;
    y = R + 0.8 * Math.sin(p * Math.PI) * (1 - p * 0.6);
    sx = sy = sz = 1;
  }

  return { x, y, z, sx, sy, sz };
}

// === Camera (parametric) ===
const baseCamPos = new THREE.Vector3();
const camLook = new THREE.Vector3();

function getCam(t) {
  t = clamp(t, 0, DURATION);
  const p = t / DURATION;

  // Base: slow dolly from left to right, slight descent
  let cx = -1.4 + 1.4 * easeIO(p);
  let cy = 5.2 - 2.2 * easeIO(p);
  let cz = 11.0 - 2.0 * easeIO(p);

  // Look target follows ball roughly
  const bs = getBall(t);
  let lx = bs.x * 0.55;
  let ly = bs.y * 0.45 + 0.8;
  let lz = 0;

  // Impact camera shake (deterministic, tiny)
  const shakes = [[I1, 0.3], [I2, 0.15], [I3, 0.08]];
  for (const [imp, amp] of shakes) {
    const dt = t - imp;
    if (dt >= 0 && dt < 0.25) {
      const decay = Math.exp(-dt * 12);
      const freq = 35;
      cx += amp * decay * Math.sin(dt * freq * Math.PI * 2) * 0.15;
      cy += amp * decay * Math.cos(dt * freq * Math.PI * 2 + 1) * 0.1;
    }
  }

  return { position: [cx, cy, cz], lookAt: [lx, ly, lz] };
}

// === Impact ring update ===
function updateRings(t) {
  const impacts = [
    { t: I1, strength: 1.0 },
    { t: I2, strength: 0.6 },
    { t: I3, strength: 0.35 }
  ];
  let o1 = 0, o2 = 0, s1 = 1, s2 = 1;
  let rx = 0, rz = 0;

  for (const imp of impacts) {
    const dt = t - imp.t;
    if (dt >= 0 && dt < 0.6) {
      const p = dt / 0.6;
      const s = imp.strength;
      o1 = Math.max(o1, (1 - p) * 0.7 * s);
      o2 = Math.max(o2, (1 - p * 1.5) * 0.5 * s);
      s1 = Math.max(s1, 1 + p * 4 * s);
      s2 = Math.max(s2, 1 + p * 2.5 * s);
      // Track which impact is most recent for position
      if (dt < 0.6) {
        const bs = getBall(imp.t);
        rx = bs.x;
        rz = bs.z;
      }
    }
  }

  ring.scale.set(s1, s1, 1);
  ringMat.opacity = o1;
  ring.position.set(rx, 0.02, rz);

  ring2.scale.set(s2, s2, 1);
  ring2Mat.opacity = Math.max(0, o2);
  ring2.position.set(rx, 0.02, rz);
}

// === Particles ===
function updateParticles(t) {
  let opacity = 0;
  for (const imp of [I1, I2, I3]) {
    const dt = t - imp;
    const dur = 0.7;
    if (dt >= 0 && dt < dur) {
      const p = dt / dur;
      const strength = imp === I1 ? 1.0 : imp === I2 ? 0.6 : 0.3;
      opacity = Math.max(opacity, (1 - p) * 0.9 * strength);
      const bs = getBall(imp);
      for (let i = 0; i < PCOUNT; i++) {
        const d = pData[i];
        const dist = d.speed * dt;
        pPos[i*3]   = Math.cos(d.angle) * dist + bs.x;
        pPos[i*3+1] = R * 0.5 + d.up * dt - 4.0 * dt * dt;
        pPos[i*3+2] = Math.sin(d.angle) * dist;
        const r = 1.0;
        const g = 0.7 * (1 - p) * (0.5 + d.hue * 0.5);
        const b = 0.1;
        pCol[i*3] = r;
        pCol[i*3+1] = g;
        pCol[i*3+2] = b;
      }
      pGeo.attributes.position.needsUpdate = true;
      pGeo.attributes.color.needsUpdate = true;
    }
  }
  pMat.opacity = opacity;
}

// === Trail ===
function updateTrail(t) {
  for (let i = 0; i < TRAIL_N; i++) {
    const offset = (i + 1) * 0.035;
    const tt = t - offset;
    if (tt < 0) {
      trails[i].material.opacity = 0;
      continue;
    }
    const bs = getBall(tt);
    trails[i].position.set(bs.x, bs.y, bs.z);
    trails[i].scale.set(bs.sx, bs.sy, bs.sz);
    // Only show trail when ball is moving fast (not during squash or settling)
    const speed = tt < I1 ? tt / I1 : tt < I2 ? 0.5 : 0.25;
    trails[i].material.opacity = (1 - i / TRAIL_N) * 0.05 * speed;
  }
}

// === Shadow ===
function updateShadow(t) {
  const bs = getBall(t);
  shadow.position.set(bs.x, 0.01, bs.z);
  const hF = clamp(1.0 - bs.y / 10.0, 0.2, 1.0);
  const sqF = 1.0 / bs.sy; // wider shadow when squashed
  shadow.scale.set(hF * sqF * 1.2, hF * sqF * 1.2, 1);
  shadowMat.opacity = 0.5 * hF;
}

// === Main render ===
function renderAt(t) {
  t = clamp(t, 0, DURATION);

  // Ball
  const bs = getBall(t);
  ball.position.set(bs.x, bs.y, bs.z);
  ball.scale.set(bs.sx, bs.sy, bs.sz);

  // Ball light follows
  ballLight.position.set(bs.x, bs.y + 1, bs.z + 0.5);
  const isSquashed = bs.sy < 0.7;
  ballLight.intensity = isSquashed ? 2.0 : 1.2;
  ballLight.color.set(isSquashed ? 0xff6644 : 0xff4466);

  // Emissive boost on impact
  ballMat.emissiveIntensity = isSquashed ? 0.8 : 0.4;
  ballMat.emissive.set(isSquashed ? 0x661111 : 0x440011);

  // Effects
  updateShadow(t);
  updateRings(t);
  updateParticles(t);
  updateTrail(t);

  // Camera
  const cam = getCam(t);
  camera.position.set(cam.position[0], cam.position[1], cam.position[2]);
  camLook.set(cam.lookAt[0], cam.lookAt[1], cam.lookAt[2]);
  camera.lookAt(camLook);

  renderer.render(scene, camera);
}

// === Public API ===
window.reconstruction = {
  pause() {},
  seek(seconds) {
    renderAt(seconds);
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
renderAt(0);
