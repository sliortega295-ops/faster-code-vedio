import * as THREE from '../vendor/three.module.js';

const W = 960, H = 544, FPS = 24, FRAMES = 124;
const DURATION = (FRAMES - 1) / FPS;

// Physics: ball drops from START_Y, bounces with restitution
const G = 5.0;
const R = 0.35;
const START_Y = 2.4;
const RESTITUTION = 0.48;

function computePhases() {
  const phases = [];
  const dropH = START_Y - R;
  const v0 = Math.sqrt(2 * G * dropH);
  const t0 = v0 / G;
  phases.push({ type: 'drop', start: 0, end: t0, vImpact: v0, startHeight: START_Y });
  let tAccum = t0;
  let vi = v0;
  for (let i = 1; i <= 20; i++) {
    const vb = RESTITUTION * vi;
    const tPhase = 2 * vb / G;
    if (tPhase < 0.004) break;
    const hMax = vb * vb / (2 * G);
    phases.push({ type: 'bounce', start: tAccum, end: tAccum + tPhase, vBounce: vb, hMax });
    vi = vb;
    tAccum += tPhase;
    if (tAccum > DURATION + 0.5) break;
  }
  return phases;
}

const PHASES = computePhases();

function ballY(t) {
  if (t < 0) t = 0;
  for (let i = 0; i < PHASES.length; i++) {
    const p = PHASES[i];
    if (t >= p.start && t < p.end) {
      if (p.type === 'drop') {
        return p.startHeight - 0.5 * G * t * t;
      } else {
        const dt = t - p.start;
        const tUp = p.vBounce / G;
        if (dt <= tUp) return R + p.vBounce * dt - 0.5 * G * dt * dt;
        const dtD = dt - tUp;
        return R + p.hMax - 0.5 * G * dtD * dtD;
      }
    }
  }
  return R;
}

function ballVelY(t) {
  if (t < 0) t = 0;
  for (let i = 0; i < PHASES.length; i++) {
    const p = PHASES[i];
    if (t >= p.start && t < p.end) {
      if (p.type === 'drop') return -G * t;
      const dt = t - p.start;
      const tUp = p.vBounce / G;
      if (dt <= tUp) return p.vBounce - G * dt;
      const dtD = dt - tUp;
      return -G * dtD;
    }
  }
  return 0;
}

const firstImpactT = PHASES[0].end;

// --- Scene ---
const scene = new THREE.Scene();

// Sky gradient
const skyGeo = new THREE.SphereGeometry(50, 32, 16);
const skyMat = new THREE.ShaderMaterial({
  side: THREE.BackSide,
  vertexShader: `
    varying vec3 vWorldPos;
    void main() {
      vWorldPos = (modelMatrix * vec4(position, 1.0)).xyz;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: `
    varying vec3 vWorldPos;
    void main() {
      float h = normalize(vWorldPos).y;
      vec3 top = vec3(0.30, 0.55, 0.85);
      vec3 mid = vec3(0.50, 0.72, 0.92);
      vec3 bot = vec3(0.82, 0.86, 0.90);
      vec3 col = h > 0.0 ? mix(mid, top, min(h * 2.0, 1.0)) : mix(mid, bot, min(-h * 4.0, 1.0));
      gl_FragColor = vec4(col, 1.0);
    }
  `
});
scene.add(new THREE.Mesh(skyGeo, skyMat));

const camera = new THREE.PerspectiveCamera(45, W / H, 0.1, 100);

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H);
renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.1;
document.body.appendChild(renderer.domElement);

// --- Lights ---
scene.add(new THREE.AmbientLight(0xffffff, 0.35));

const sun = new THREE.DirectionalLight(0xfff4dd, 1.5);
sun.position.set(4, 8, 3);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.left = -5;
sun.shadow.camera.right = 5;
sun.shadow.camera.top = 5;
sun.shadow.camera.bottom = -5;
sun.shadow.camera.near = 1;
sun.shadow.camera.far = 25;
sun.shadow.bias = -0.002;
scene.add(sun);

const fill = new THREE.DirectionalLight(0x8899cc, 0.35);
fill.position.set(-3, 4, -2);
scene.add(fill);

const rim = new THREE.DirectionalLight(0xffe0b0, 0.25);
rim.position.set(0, 2, -5);
scene.add(rim);

// --- Clay Court ---
const courtGrp = new THREE.Group();

const outerMesh = new THREE.Mesh(
  new THREE.PlaneGeometry(18, 24),
  new THREE.MeshStandardMaterial({ color: 0x8B3A1A, roughness: 0.95 })
);
outerMesh.rotation.x = -Math.PI / 2;
outerMesh.position.y = -0.01;
outerMesh.receiveShadow = true;
courtGrp.add(outerMesh);

const courtMesh = new THREE.Mesh(
  new THREE.PlaneGeometry(8.2, 15.5),
  new THREE.MeshStandardMaterial({ color: 0xC45028, roughness: 0.85 })
);
courtMesh.rotation.x = -Math.PI / 2;
courtMesh.receiveShadow = true;
courtGrp.add(courtMesh);

function line(x, z, w, d) {
  const m = new THREE.Mesh(
    new THREE.PlaneGeometry(w, d),
    new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.55, emissive: 0x333333, emissiveIntensity: 0.25 })
  );
  m.rotation.x = -Math.PI / 2;
  m.position.set(x, 0.005, z);
  m.receiveShadow = true;
  return m;
}
courtGrp.add(line(0, -7.75, 8.2, 0.1));
courtGrp.add(line(0, 7.75, 8.2, 0.1));
courtGrp.add(line(-4.1, 0, 0.1, 15.5));
courtGrp.add(line(4.1, 0, 0.1, 15.5));
courtGrp.add(line(0, -3.6, 8.2, 0.1));
courtGrp.add(line(0, 3.6, 8.2, 0.1));
courtGrp.add(line(0, 0, 0.1, 7.2));
courtGrp.add(line(0, -7.71, 0.1, 0.1));
courtGrp.add(line(0, 7.71, 0.1, 0.1));

scene.add(courtGrp);

// --- Tennis Ball ---
const ballX = 0.2, ballZ = 0.4;
const ballGrp = new THREE.Group();

const ballMat = new THREE.MeshStandardMaterial({
  color: 0xCCDD00,
  roughness: 0.5,
  metalness: 0.05,
  emissive: 0x222200,
  emissiveIntensity: 0.2
});
const ballMesh = new THREE.Mesh(new THREE.SphereGeometry(R, 48, 32), ballMat);
ballMesh.castShadow = true;
ballMesh.receiveShadow = true;
ballGrp.add(ballMesh);

function makeSeam(rotY) {
  const pts = [];
  for (let i = 0; i <= 64; i++) {
    const a = (i / 64) * Math.PI * 2;
    const y = Math.cos(a) * R * 1.008;
    const x = Math.sin(a) * R * 1.008;
    const z = Math.sin(a * 2) * R * 0.3;
    pts.push(new THREE.Vector3(x, y, z));
  }
  const curve = new THREE.CatmullRomCurve3(pts, true);
  const tube = new THREE.Mesh(
    new THREE.TubeGeometry(curve, 64, 0.02, 5, true),
    new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.3, emissive: 0x222222, emissiveIntensity: 0.15 })
  );
  tube.rotation.y = rotY;
  return tube;
}
ballGrp.add(makeSeam(0));
ballGrp.add(makeSeam(Math.PI / 2));

ballGrp.position.set(ballX, START_Y, ballZ);
scene.add(ballGrp);

// Ground shadow blob
const shBlob = new THREE.Mesh(
  new THREE.CircleGeometry(0.4, 32),
  new THREE.MeshBasicMaterial({ color: 0x2D1005, transparent: true, opacity: 0.35, depthWrite: false })
);
shBlob.rotation.x = -Math.PI / 2;
shBlob.position.set(ballX, 0.007, ballZ);
scene.add(shBlob);

// Clay scuff mark
const scuffMesh = new THREE.Mesh(
  new THREE.CircleGeometry(0.55, 24),
  new THREE.MeshStandardMaterial({ color: 0x9A3018, roughness: 0.95, transparent: true, opacity: 0 })
);
scuffMesh.rotation.x = -Math.PI / 2;
scuffMesh.position.set(ballX, 0.006, ballZ);
scene.add(scuffMesh);

// Dust particles
const dustGrp = new THREE.Group();
const dustMat = new THREE.MeshStandardMaterial({ color: 0xC45028, roughness: 0.95 });
for (let i = 0; i < 8; i++) {
  const angle = (i / 8) * Math.PI * 2;
  const dist = 0.3 + (i % 3) * 0.15;
  const dMesh = new THREE.Mesh(new THREE.SphereGeometry(0.035, 8, 6), dustMat);
  dMesh.userData = { angle, dist };
  dustGrp.add(dMesh);
}
dustGrp.visible = false;
scene.add(dustGrp);

// --- Camera ---
function getCameraState(t) {
  const p = Math.max(0, Math.min(t / DURATION, 1));
  const by = ballY(t);
  
  const cx = ballX + 0.4;
  const cy = 2.0 + (1 - p) * 0.8;
  const cz = ballZ + 4.2 - p * 0.5;
  
  const ty = Math.min(by, 2.0) * 0.4 + 0.4;
  const tx = ballX;
  const tz = ballZ;
  
  const pos = new THREE.Vector3(cx, cy, cz);
  const tgt = new THREE.Vector3(tx, ty, tz);
  const m = new THREE.Matrix4().lookAt(pos, tgt, new THREE.Vector3(0, 1, 0));
  const q = new THREE.Quaternion().setFromRotationMatrix(m);
  return {
    position: [pos.x, pos.y, pos.z],
    quaternion: [q.x, q.y, q.z, q.w],
    fov: 45
  };
}

// --- Seek ---
let currentTime = 0;
let paused = true;

function seek(t) {
  currentTime = Math.max(0, Math.min(t, DURATION));
  const y = ballY(currentTime);
  const vy = ballVelY(currentTime);
  const hAbove = y - R;
  const speed = Math.abs(vy);
  
  ballGrp.position.set(ballX, y, ballZ);
  ballGrp.rotation.y = currentTime * 10;
  ballGrp.rotation.x = currentTime * 4;
  
  // Squash on impact
  let sx = 1, sy = 1, sz = 1;
  if (hAbove < 0.02 && speed > 1.5) {
    sx = sz = 1.45;
    sy = 0.5;
  } else if (hAbove < 0.08 && speed > 0.8) {
    sx = sz = 1.25;
    sy = 0.75;
  } else if (hAbove < 0.04) {
    sx = sz = 1.12;
    sy = 0.88;
  }
  ballGrp.scale.set(sx, sy, sz);
  
  // Shadow blob
  const sh = Math.max(0.4, 1 + hAbove * 0.15);
  shBlob.scale.set(sh, sh, 1);
  shBlob.material.opacity = Math.max(0.08, 0.4 - hAbove * 0.05);
  
  // Scuff mark
  const scuffT = Math.max(0, (currentTime - firstImpactT) / 0.6);
  scuffMesh.material.opacity = Math.min(0.45, scuffT * 0.45);
  const sc = 1 + scuffT * 0.4;
  scuffMesh.scale.set(sc, sc, 1);
  
  // Dust particles
  const dustT = currentTime - firstImpactT;
  if (dustT > 0 && dustT < 0.8) {
    dustGrp.visible = true;
    for (const child of dustGrp.children) {
      const { angle, dist } = child.userData;
      const spread = 1 + dustT * 2;
      child.position.set(
        ballX + Math.cos(angle) * dist * spread,
        0.03 + Math.sin(dustT * 8 + angle) * 0.08 * (1 - dustT / 0.8),
        ballZ + Math.sin(angle) * dist * spread
      );
      const fade = Math.max(0, 1 - dustT / 0.8);
      child.scale.setScalar(fade);
    }
  } else {
    dustGrp.visible = false;
  }
  
  // Camera
  const cs = getCameraState(currentTime);
  camera.position.set(cs.position[0], cs.position[1], cs.position[2]);
  camera.quaternion.set(cs.quaternion[0], cs.quaternion[1], cs.quaternion[2], cs.quaternion[3]);
  camera.fov = cs.fov;
  camera.updateProjectionMatrix();
  
  renderer.render(scene, camera);
}

window.reconstruction = {
  pause() { paused = true; },
  seek(seconds) { seek(seconds); },
  getCameraState() { return getCameraState(currentTime); }
};

seek(0);
