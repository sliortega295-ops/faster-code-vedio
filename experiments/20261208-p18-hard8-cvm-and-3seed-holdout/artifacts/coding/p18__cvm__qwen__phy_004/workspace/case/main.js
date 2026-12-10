import * as THREE from "../vendor/three.module.js";

const FPS = 24;
const DURATION = 5.0;

// ---- deterministic helpers ----
function clamp01(x){ return x < 0 ? 0 : (x > 1 ? 1 : x); }
function smoothstep(a, b, x){ const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); }
function lerp(a, b, t){ return a + (b - a) * t; }

// even spherical directions (fibonacci), deterministic per index
function fibDir(i, n){
  const golden = Math.PI * (3 - Math.sqrt(5));
  const y = 1 - (i / (n - 1)) * 2;
  const r = Math.sqrt(Math.max(0, 1 - y * y));
  const th = golden * i;
  return new THREE.Vector3(Math.cos(th) * r, y, Math.sin(th) * r);
}

// ---- renderer / scene / camera ----
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(1);
renderer.setSize(960, 544, false);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.35;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x10161f);
scene.fog = new THREE.Fog(0x10161f, 10, 26);

const camera = new THREE.PerspectiveCamera(50, 960 / 544, 0.05, 100);
scene.add(camera);

// ---- lights ----
const ambient = new THREE.AmbientLight(0x5a6472, 1.5);
scene.add(ambient);
const key = new THREE.DirectionalLight(0xdceaff, 1.4);
key.position.set(-3, 4, -4);
scene.add(key);
const fill = new THREE.DirectionalLight(0x8595b0, 0.9);
fill.position.set(3, 2, 3);
scene.add(fill);
const top = new THREE.DirectionalLight(0xaebbd0, 0.8);
top.position.set(0, 6, 2);
scene.add(top);
const honeyLight = new THREE.PointLight(0xffa020, 2.2, 8, 2.0);
scene.add(honeyLight);

// ---- materials ----
const honeyMat = new THREE.MeshStandardMaterial({
  color: 0xffb833,
  emissive: 0x8a4a00,
  emissiveIntensity: 0.75,
  roughness: 0.25,
  metalness: 0.0,
  transparent: true,
  opacity: 0.95,
  depthWrite: true,
});
const wallMat = new THREE.MeshStandardMaterial({ color: 0x465264, roughness: 0.7, metalness: 0.4 });
const panelMat = new THREE.MeshStandardMaterial({ color: 0x5a6a82, roughness: 0.55, metalness: 0.5 });
const trimMat = new THREE.MeshStandardMaterial({ color: 0x14181f, roughness: 0.5, metalness: 0.4 });
const glowMat = new THREE.MeshStandardMaterial({ color: 0x0e2438, emissive: 0x2f63a8, emissiveIntensity: 0.9, roughness: 0.4, metalness: 0.2 });

// ---- space station interior ----
function addBox(w, h, d, x, y, z, mat){
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
  m.position.set(x, y, z);
  scene.add(m);
  return m;
}
// floor and ceiling
addBox(12, 0.2, 12, 0, -3.1, 0, wallMat);
addBox(12, 0.2, 12, 0, 3.1, 0, wallMat);
// side and back walls
addBox(0.2, 6.4, 12, -6.1, 0, 0, wallMat);
addBox(0.2, 6.4, 12, 6.1, 0, 0, wallMat);
addBox(12.4, 6.4, 0.2, 0, 0, -6.1, wallMat);

// panel grids on walls (structural detail)
function panelRow(n, x, y, z, w, h, d, horizontal){
  for (let i = 0; i < n; i++) {
    const f = (i + 0.5) / n;
    const off = (f - 0.5);
    if (horizontal) addBox(w, 0.18, d, x + off * (w - 0.4), y, z, panelMat);
    else addBox(0.18, h, d, x, y + off * (h - 0.4), z, panelMat);
  }
}
panelRow(5, 0, 0, -5.98, 11.5, 5.8, 0.06, true);
panelRow(4, 0, 0, -5.98, 11.5, 5.8, 0.06, false);
panelRow(5, -5.98, 0, 0, 0.06, 5.8, 11.5, true);
panelRow(4, 5.98, 0, 0, 0.06, 5.8, 11.5, true);

// window with stars on back wall
const windowFrame = addBox(4.4, 2.6, 0.25, 0, 0.4, -5.95, trimMat);
const windowPane = new THREE.Mesh(new THREE.PlaneGeometry(4.0, 2.2), glowMat);
windowPane.position.set(0, 0.4, -5.82);
windowPane.rotation.y = Math.PI;
scene.add(windowPane);

// deterministic star field just in front of the pane
const STAR_N = 90;
const starPos = new Float32Array(STAR_N * 3);
for (let i = 0; i < STAR_N; i++) {
  const a = (i * 127.3) % 360;
  const b = (i * 41.7) % 360;
  const sx = Math.cos(a * Math.PI / 180) * 1.9;
  const sy = 0.4 + Math.sin(b * Math.PI / 180) * 1.0;
  starPos[i * 3] = sx;
  starPos[i * 3 + 1] = sy;
  starPos[i * 3 + 2] = -5.6;
}
const starGeo = new THREE.BufferGeometry();
starGeo.setAttribute("position", new THREE.BufferAttribute(starPos, 3));
const starMat = new THREE.PointsMaterial({ color: 0xffffff, size: 0.035, sizeAttenuation: true, transparent: true, opacity: 0.9 });
scene.add(new THREE.Points(starGeo, starMat));

// equipment: tank + console + railing
const tank = new THREE.Mesh(new THREE.CylinderGeometry(0.7, 0.7, 2.4, 24), panelMat);
tank.position.set(-4.2, -1.7, -3.6);
scene.add(tank);
addBox(1.6, 1.0, 0.6, 4.3, -2.0, -3.4, trimMat);
addBox(1.7, 0.15, 0.7, 4.3, -1.45, -3.4, glowMat);
const rail = addBox(11.5, 0.12, 0.12, 0, -0.6, -5.8, trimMat);

// ---- honey squeeze nozzle (top center) ----
const honeyGroup = new THREE.Group();
scene.add(honeyGroup);
const nozzleMat = new THREE.MeshStandardMaterial({ color: 0xd8dde6, roughness: 0.3, metalness: 0.8 });
const bottle = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.34, 0.9, 20), nozzleMat);
bottle.position.set(0, 2.0, 0);
honeyGroup.add(bottle);
const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.2, 0.35, 16), trimMat);
collar.position.set(0, 1.45, 0);
honeyGroup.add(collar);
const spout = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.07, 0.3, 12), nozzleMat);
spout.position.set(0, 1.2, 0);
honeyGroup.add(spout);

// ---- honey blob, string, droplets (deterministic pools) ----
const NOZZLE_TIP = new THREE.Vector3(0, 1.05, 0);
const SPREAD_ORIGIN = new THREE.Vector3(0, 0.3, 0);

const blobMesh = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), honeyMat);
scene.add(blobMesh);

// string spheres
const STRING_N = 26;
const stringSpheres = [];
for (let i = 0; i < STRING_N; i++) {
  const s = new THREE.Mesh(new THREE.SphereGeometry(1, 14, 10), honeyMat);
  s.renderOrder = 2;
  scene.add(s);
  stringSpheres.push(s);
}

// droplets
const DROP_N = 60;
const droplets = [];
for (let i = 0; i < DROP_N; i++) {
  const dir = fibDir(i, DROP_N);
  const speed = 0.16 + 0.22 * (i / (DROP_N - 1));
  const bt = 0.9 + 2.2 * ((i * 13) % DROP_N) / DROP_N; // staggered 0.9..3.1
  const baseR = 0.08 + 0.07 * (((i * 7) % 11) / 11);
  const m = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), honeyMat);
  m.renderOrder = 3;
  m.visible = false;
  scene.add(m);
  droplets.push({ dir, speed, bt, baseR, mesh: m });
}

const _v = new THREE.Vector3();
const _v2 = new THREE.Vector3();

function updateScene(t){
  // blob
  const blobY = lerp(1.05, 0.3, clamp01(t / 2.0));
  const growR = 0.05 + 0.30 * smoothstep(0.25, 2.1, t);
  const shrink = 1 - 0.68 * smoothstep(2.4, 4.6, t);
  const blobR = growR * shrink;
  blobMesh.visible = blobR > 0.02;
  blobMesh.position.set(0, blobY, 0);
  blobMesh.scale.setScalar(blobR);

  // honey glow follows the blob
  honeyLight.position.set(0, blobY, 0);
  honeyLight.intensity = 1.6 + 1.6 * smoothstep(0, 1.5, t);

  // string from nozzle tip to top of blob
  const strFade = 1 - smoothstep(2.4, 3.5, t);
  _v.copy(NOZZLE_TIP);
  _v2.set(0, blobY + blobR * 0.6, 0);
  for (let i = 0; i < STRING_N; i++) {
    const f = i / (STRING_N - 1);
    const sp = stringSpheres[i];
    sp.position.lerpVectors(_v, _v2, f);
    const rad = lerp(0.04, Math.max(0.02, blobR * 0.55), f) * strFade;
    sp.visible = strFade > 0.05 && rad > 0.004;
    sp.scale.setScalar(rad);
  }

  // droplets spreading into the surrounding area
  for (let i = 0; i < DROP_N; i++) {
    const d = droplets[i];
    if (t < d.bt) { d.mesh.visible = false; continue; }
    const age = t - d.bt;
    const spread = d.speed * age;
    d.mesh.position.copy(SPREAD_ORIGIN).addScaledVector(d.dir, spread);
    const size = d.baseR * (1 - 0.30 * clamp01(age / 3.0));
    d.mesh.visible = size > 0.012;
    d.mesh.scale.setScalar(size);
  }
}

// ---- deterministic camera trajectory ----
const CENTER = new THREE.Vector3(0, 0.35, 0);
function updateCamera(t){
  const angle = -0.30 + 0.30 * t;
  const r = 3.2 + 1.8 * smoothstep(0.0, 4.5, t);
  const camY = 1.6 - 0.6 * smoothstep(0.0, 5.0, t);
  camera.position.set(
    CENTER.x + Math.sin(angle) * r,
    camY,
    CENTER.z + Math.cos(angle) * r
  );
  camera.lookAt(CENTER);
}

function applySeek(t){
  const tc = clamp01(t / DURATION) * DURATION;
  updateCamera(tc);
  updateScene(tc);
  renderer.render(scene, camera);
}

applySeek(0);

// ---- public time control ----
window.reconstruction = {
  paused: true,
  pause(){ this.paused = true; },
  seek(t){ applySeek(typeof t === "number" ? t : 0); },
  getCameraState(){
    const p = camera.position;
    const q = camera.quaternion;
    return {
      position: [p.x, p.y, p.z],
      quaternion: [q.x, q.y, q.z, q.w],
      fov: camera.fov,
    };
  },
};
