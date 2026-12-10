import * as THREE from '../vendor/three.module.js';

// === Scene Setup ===
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(55, 960 / 544, 0.1, 500);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(960, 544);
renderer.setPixelRatio(1);
document.body.appendChild(renderer.domElement);

// === Sky Gradient (procedural sphere) ===
const skyGeo = new THREE.SphereGeometry(250, 32, 32);
const skyMat = new THREE.ShaderMaterial({
  side: THREE.BackSide,
  depthWrite: false,
  uniforms: {
    topColor: { value: new THREE.Color(0x1565c8) },
    midColor: { value: new THREE.Color(0x55aaee) },
    botColor: { value: new THREE.Color(0xbbddee) }
  },
  vertexShader: `
    varying vec3 vPos;
    void main() {
      vPos = (modelMatrix * vec4(position, 1.0)).xyz;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: `
    uniform vec3 topColor;
    uniform vec3 midColor;
    uniform vec3 botColor;
    varying vec3 vPos;
    void main() {
      float h = normalize(vPos).y;
      vec3 col = h > 0.2 ? mix(midColor, topColor, (h - 0.2) / 0.8) : mix(botColor, midColor, (h + 0.2) / 0.4);
      gl_FragColor = vec4(col, 1.0);
    }
  `
});
const sky = new THREE.Mesh(skyGeo, skyMat);
scene.add(sky);

// === Lighting ===
const ambient = new THREE.AmbientLight(0xffffff, 0.5);
scene.add(ambient);
const sun = new THREE.DirectionalLight(0xfff8e8, 1.15);
sun.position.set(10, 20, 8);
scene.add(sun);
const fill = new THREE.DirectionalLight(0xaaccff, 0.35);
fill.position.set(-5, 3, -8);
scene.add(fill);

// === Procedural Clouds ===
function makeCloud(x, y, z, scale) {
  const g = new THREE.Group();
  const mat = new THREE.MeshLambertMaterial({ color: 0xffffff, transparent: true, opacity: 0.6 });
  const puffs = [
    [0, 0, 0, 1.0], [1.1, 0.15, 0.1, 0.85], [-1.0, 0.1, -0.1, 0.9],
    [0.5, 0.35, 0.2, 0.7], [-0.5, 0.3, 0.15, 0.65], [0.1, -0.1, -0.2, 0.75],
    [1.6, -0.05, 0, 0.55], [-1.5, 0, 0.1, 0.6]
  ];
  for (const [px, py, pz, s] of puffs) {
    const geo = new THREE.SphereGeometry(0.6 * s, 10, 8);
    const m = new THREE.Mesh(geo, mat);
    m.position.set(px, py, pz);
    m.scale.set(1.8, 0.6, 1.0);
    g.add(m);
  }
  g.position.set(x, y, z);
  g.scale.setScalar(scale);
  return g;
}

const cloudConfigs = [
  { x: -20, y: 18, z: -45, s: 2.8 },
  { x: 25, y: 22, z: -60, s: 3.2 },
  { x: 5, y: 14, z: -40, s: 2.2 },
  { x: -30, y: 12, z: -50, s: 2.4 },
  { x: 35, y: 16, z: -65, s: 2.8 },
  { x: -10, y: 24, z: -55, s: 2.5 },
  { x: 12, y: 9, z: -38, s: 1.8 }
];
const clouds = cloudConfigs.map(c => makeCloud(c.x, c.y, c.z, c.s));
clouds.forEach(c => scene.add(c));

// === Kite: 3D Diamond Shape ===
function makeKite3D(bodyColor, accentColor, tailColor, scale) {
  const g = new THREE.Group();

  // 3D diamond body (double-sided shape geometry)
  const shape = new THREE.Shape();
  shape.moveTo(0, 2.0);
  shape.lineTo(1.3, 0);
  shape.lineTo(0, -2.2);
  shape.lineTo(-1.3, 0);
  shape.closePath();
  const geo = new THREE.ShapeGeometry(shape);
  const mat = new THREE.MeshLambertMaterial({ color: bodyColor, side: THREE.DoubleSide });
  const body = new THREE.Mesh(geo, mat);
  g.add(body);

  // Second layer slightly behind for 3D thickness
  const backMat = new THREE.MeshLambertMaterial({ color: accentColor, side: THREE.DoubleSide });
  const back = new THREE.Mesh(geo, backMat);
  back.position.z = -0.15;
  back.scale.set(0.9, 0.9, 1);
  g.add(back);

  // Cross spars
  const sparMat = new THREE.MeshBasicMaterial({ color: 0x111111 });
  const vSpar = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 4.2, 4), sparMat);
  g.add(vSpar);
  const hSpar = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.025, 2.6, 4), sparMat);
  hSpar.rotation.z = Math.PI / 2;
  g.add(hSpar);

  // Tail with bows (larger, more visible)
  const tailMat = new THREE.MeshLambertMaterial({ color: tailColor, side: THREE.DoubleSide });
  for (let i = 0; i < 11; i++) {
    const ts = new THREE.Shape();
    ts.moveTo(0, 0);
    ts.lineTo(0.22, 0.14);
    ts.lineTo(0, 0.28);
    ts.lineTo(-0.22, 0.14);
    ts.closePath();
    const tg = new THREE.ShapeGeometry(ts);
    const tm = new THREE.Mesh(tg, tailMat);
    tm.position.set(0, -2.3 - i * 0.42, 0);
    g.add(tm);
  }

  // String (curved line going down)
  const pts = [];
  for (let i = 0; i <= 16; i++) {
    const p = i / 16;
    pts.push(new THREE.Vector3(
      Math.sin(p * 4 + 1) * 0.08 * p,
      -2.3 - p * 2.5,
      0
    ));
  }
  const lineGeo = new THREE.BufferGeometry().setFromPoints(pts);
  const lineMat = new THREE.LineBasicMaterial({ color: 0x666666 });
  const line = new THREE.Line(lineGeo, lineMat);
  g.add(line);

  g.scale.setScalar(scale);
  return g;
}

// Red kite with yellow accents and orange tail
const kite1 = makeKite3D(0xdd1111, 0xff4400, 0xffcc00, 1.7);
// Blue kite with cyan accents and green tail
const kite2 = makeKite3D(0x1133cc, 0x0066ff, 0x22cc44, 1.5);
scene.add(kite1, kite2);

// === Hot Air Balloon ===
function makeBalloon(scale) {
  const g = new THREE.Group();

  // Envelope: 8 colored panels forming a sphere
  const panelColors = [0xe03800, 0xffaa00, 0xe03800, 0xffaa00, 0xe03800, 0xffaa00, 0xe03800, 0xffaa00];
  for (let i = 0; i < 8; i++) {
    const segGeo = new THREE.SphereGeometry(1.5, 8, 20, i * (Math.PI / 4) + 0.02, Math.PI / 4 - 0.04, 0.1, Math.PI - 0.2);
    segGeo.scale(1, 1.35, 1);
    const segMat = new THREE.MeshLambertMaterial({ color: panelColors[i] });
    const seg = new THREE.Mesh(segGeo, segMat);
    seg.position.y = 1.3;
    g.add(seg);
  }

  // Top cap (narrow peak)
  const capGeo = new THREE.ConeGeometry(0.35, 0.6, 8);
  const capMat = new THREE.MeshLambertMaterial({ color: 0xb02800 });
  const cap = new THREE.Mesh(capGeo, capMat);
  cap.position.y = 3.5;
  g.add(cap);

  // Bottom taper (skirt narrowing to opening)
  const skirtGeo = new THREE.CylinderGeometry(0.8, 0.55, 0.6, 16, 1, true);
  const skirtMat = new THREE.MeshLambertMaterial({ color: 0xb02800, side: THREE.DoubleSide });
  const skirt = new THREE.Mesh(skirtGeo, skirtMat);
  skirt.position.y = -0.35;
  g.add(skirt);

  // Opening ring
  const ringGeo = new THREE.TorusGeometry(0.5, 0.035, 6, 16);
  const ringMat = new THREE.MeshBasicMaterial({ color: 0x222222 });
  const ring = new THREE.Mesh(ringGeo, ringMat);
  ring.rotation.x = Math.PI / 2;
  ring.position.y = -0.65;
  g.add(ring);

  // Suspension ropes (6 ropes)
  const ropeMat = new THREE.MeshBasicMaterial({ color: 0x333333 });
  for (let i = 0; i < 6; i++) {
    const a = (i / 6) * Math.PI * 2;
    const ropeGeo = new THREE.CylinderGeometry(0.015, 0.015, 1.6, 3);
    const rope = new THREE.Mesh(ropeGeo, ropeMat);
    rope.position.set(Math.cos(a) * 0.4, -1.45, Math.sin(a) * 0.4);
    rope.rotation.z = Math.sin(a) * 0.06;
    rope.rotation.x = Math.cos(a) * 0.06;
    g.add(rope);
  }

  // Basket
  const basketGeo = new THREE.BoxGeometry(0.65, 0.5, 0.65);
  const basketMat = new THREE.MeshLambertMaterial({ color: 0x8B5E3C });
  const basket = new THREE.Mesh(basketGeo, basketMat);
  basket.position.y = -2.3;
  g.add(basket);

  // Basket rims
  const rimMat = new THREE.MeshLambertMaterial({ color: 0x5C3A1E });
  const rimTop = new THREE.Mesh(new THREE.BoxGeometry(0.72, 0.06, 0.72), rimMat);
  rimTop.position.y = -2.03;
  g.add(rimTop);
  const rimBot = new THREE.Mesh(new THREE.BoxGeometry(0.72, 0.06, 0.72), rimMat);
  rimBot.position.y = -2.57;
  g.add(rimBot);

  // Weave lines
  for (let i = 0; i < 3; i++) {
    const weave = new THREE.Mesh(new THREE.BoxGeometry(0.67, 0.02, 0.67), rimMat);
    weave.position.y = -2.15 - i * 0.12;
    g.add(weave);
  }

  g.scale.setScalar(scale);
  return g;
}

const balloon = makeBalloon(1.5);
scene.add(balloon);

// === Ground (distant, low in frame) ===
const groundGeo = new THREE.PlaneGeometry(600, 400);
const groundMat = new THREE.MeshLambertMaterial({ color: 0x3a8a42 });
const ground = new THREE.Mesh(groundGeo, groundMat);
ground.rotation.x = -Math.PI / 2;
ground.position.set(0, -15, -130);
scene.add(ground);

// Distant tree line (two rows for depth)
const treeMat1 = new THREE.MeshLambertMaterial({ color: 0x1a6628 });
const treeMat2 = new THREE.MeshLambertMaterial({ color: 0x145520 });
const trunkMat = new THREE.MeshLambertMaterial({ color: 0x3d2200 });

// Far trees
for (let i = 0; i < 30; i++) {
  const tx = -120 + i * 8.0 + (i % 3) * 1.0;
  const tz = -125 - (i % 5) * 10;
  const ts = 0.6 + (i % 4) * 0.2;
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.12 * ts, 0.16 * ts, 1.0 * ts, 4), trunkMat);
  trunk.position.set(tx, -15 + 0.5 * ts, tz);
  scene.add(trunk);
  const cone = new THREE.Mesh(new THREE.ConeGeometry(0.8 * ts, 2.5 * ts, 5), treeMat2);
  cone.position.set(tx, -15 + 2.0 * ts, tz);
  scene.add(cone);
}

// Near trees
for (let i = 0; i < 18; i++) {
  const tx = -90 + i * 10.5 + (i % 3) * 1.5;
  const tz = -100 - (i % 4) * 8;
  const ts = 0.8 + (i % 3) * 0.3;
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.15 * ts, 0.2 * ts, 1.2 * ts, 5), trunkMat);
  trunk.position.set(tx, -15 + 0.6 * ts, tz);
  scene.add(trunk);
  const cone = new THREE.Mesh(new THREE.ConeGeometry(1.0 * ts, 3.0 * ts, 6), treeMat1);
  cone.position.set(tx, -15 + 2.4 * ts, tz);
  scene.add(cone);
}

// === Deterministic Animation ===
function seek(t) {
  // Kite 1: soar high upper-left, gentle figure-8 with vertical bob
  kite1.position.set(
    -5.5 + Math.sin(t * 0.7) * 2.5 + Math.cos(t * 0.35) * 0.8,
    12.0 + Math.sin(t * 1.1) * 1.0 + Math.cos(t * 0.5) * 0.3,
    -12 + Math.sin(t * 0.4) * 0.5
  );
  kite1.rotation.set(
    Math.sin(t * 0.8) * 0.12,
    Math.sin(t * 0.7) * 0.15,
    Math.sin(t * 1.1) * 0.18
  );

  // Kite 2: soar high upper-right, different phase and speed
  kite2.position.set(
    6.0 + Math.sin(t * 0.55 + 2.0) * 2.2 + Math.cos(t * 0.3 + 1) * 0.6,
    14.0 + Math.sin(t * 0.9 + 1.0) * 0.8 + Math.cos(t * 0.45 + 0.5) * 0.3,
    -16 + Math.sin(t * 0.35 + 1) * 0.4
  );
  kite2.rotation.set(
    Math.sin(t * 0.6 + 1) * 0.1,
    Math.sin(t * 0.55 + 2) * 0.12,
    Math.sin(t * 0.9 + 1) * 0.15
  );

  // Balloon: drift rightward (breeze) with gentle bob (mid-height, closer to camera)
  balloon.position.set(
    -4.5 + t * 2.4,
    3.0 + Math.sin(t * 0.45) * 0.7 + Math.cos(t * 0.2) * 0.2,
    -5
  );
  balloon.rotation.set(
    Math.sin(t * 0.3) * 0.04,
    Math.sin(t * 0.15) * 0.08,
    Math.sin(t * 0.4 + 0.5) * 0.05
  );

  // Clouds drift slowly rightward (breeze effect)
  clouds.forEach((c, i) => {
    c.position.x = cloudConfigs[i].x + t * (0.15 + i * 0.03);
    c.position.y = cloudConfigs[i].y + Math.sin(t * 0.2 + i) * 0.2;
  });

  // Camera: slow gentle pan to the right, slight rise
  camera.position.set(
    0.0 + t * 0.25,
    5.2 + t * 0.12 + Math.sin(t * 0.08) * 0.1,
    13.5
  );
  camera.lookAt(
    1.2 + t * 0.15,
    9.0 + t * 0.04,
    -12
  );

  renderer.render(scene, camera);
}

// === API ===
window.reconstruction = {
  pause() {},
  seek(t) { seek(t); },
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
