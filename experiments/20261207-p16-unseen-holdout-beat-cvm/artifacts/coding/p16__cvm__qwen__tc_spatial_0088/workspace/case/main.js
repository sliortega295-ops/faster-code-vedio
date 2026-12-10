import * as THREE from "../vendor/three.module.js";

// Deterministic procedural scene: "A girl walking on the left of an elephant."
// Camera pans along +X tracking the pair; ground/trees/hills are fixed in the
// world so they scroll past (parallax). All state is a pure function of t.

const W = 960, H = 544, FPS = 24, FRAMES = 124;

// ---- palette --------------------------------------------------------------
const COL = {
  sky: 0xbcd9ea,
  ground: 0x5f9a44,
  gridA: 0x4f8a39,
  gridB: 0x6fae52,
  hillFar: 0x9fbf7e,
  hillNear: 0x7fae5f,
  trunk: 0x6b4a2b,
  leaf: 0x3f7d3a,
  leafB: 0x4c8a3f,
  cloud: 0xffffff,
  ele: 0xa6a6a6,
  eleFar: 0x8a8a8a,
  ear: 0x7c7c7c,
  tusk: 0xf1e9d6,
  eye: 0x222222,
  skin: 0xe6b48c,
  skinFar: 0xd6a27c,
  hair: 0x5a3a22,
  dress: 0xd1483f,
  shoe: 0x3a3a3a,
};

// ---- renderer / scene / camera -------------------------------------------
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
renderer.setPixelRatio(1);
renderer.setSize(W, H);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
if ("outputColorSpace" in renderer) renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(COL.sky);
scene.fog = new THREE.Fog(COL.sky, 18, 52);

const camera = new THREE.PerspectiveCamera(41, W / H, 0.1, 140);

// ---- lights (rig follows the pair so shadows stay put) --------------------
const rig = new THREE.Group();
scene.add(rig);
const hemi = new THREE.HemisphereLight(0xe2f1ff, 0x77775a, 1.05);
scene.add(hemi);
const fill = new THREE.DirectionalLight(0xcfe0ff, 0.45);
fill.position.set(-3, 4, 6);
scene.add(fill);
const sun = new THREE.DirectionalLight(0xfff1d4, 1.25);
sun.position.set(4, 7.5, 5);
sun.castShadow = true;
sun.shadow.mapSize.set(1024, 1024);
sun.shadow.camera.near = 1;
sun.shadow.camera.far = 32;
sun.shadow.camera.left = -8;
sun.shadow.camera.right = 8;
sun.shadow.camera.top = 7;
sun.shadow.camera.bottom = -5;
sun.shadow.bias = -0.0006;
const sunTarget = new THREE.Object3D();
sunTarget.position.set(0, 0.4, 0);
sun.target = sunTarget;
rig.add(sun);
rig.add(sunTarget);


// ---- ground ----------------------------------------------------------------
const ground = new THREE.Mesh(
  new THREE.PlaneGeometry(400, 400),
  new THREE.MeshStandardMaterial({ color: COL.ground, roughness: 1, metalness: 0 })
);
ground.rotation.x = -Math.PI / 2;
ground.position.y = 0;
ground.receiveShadow = true;
scene.add(ground);

const grid = new THREE.GridHelper(400, 400, COL.gridA, COL.gridB);
grid.position.y = 0.02;
grid.material.transparent = true;
grid.material.opacity = 0.22;
scene.add(grid);

// ---- background (fixed world positions -> scroll with parallax) ------------
function hill(x, z, sx, sy, sz, color) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 18),
    new THREE.MeshStandardMaterial({ color, roughness: 1 }));
  m.scale.set(sx, sy, sz);
  m.position.set(x, 0, z);
  scene.add(m);
}
// far hills
hill(-30, -34, 22, 7, 10, COL.hillFar);
hill(0, -40, 30, 9, 12, COL.hillFar);
hill(34, -34, 20, 6, 10, COL.hillFar);
// nearer rolling hills
hill(-14, -22, 14, 5, 8, COL.hillNear);
hill(16, -24, 16, 6, 8, COL.hillNear);

function tree(x, z, s, leafColor) {
  const g = new THREE.Group();
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.22 * s, 0.3 * s, 1.4 * s, 10),
    new THREE.MeshStandardMaterial({ color: COL.trunk, roughness: 1 }));
  trunk.position.y = 0.7 * s;
  trunk.castShadow = true;
  g.add(trunk);
  const f1 = new THREE.Mesh(new THREE.SphereGeometry(1.0 * s, 20, 16),
    new THREE.MeshStandardMaterial({ color: leafColor, roughness: 1 }));
  f1.position.y = 1.9 * s;
  f1.scale.set(1, 1.15, 1);
  f1.castShadow = true;
  g.add(f1);
  const f2 = new THREE.Mesh(new THREE.SphereGeometry(0.7 * s, 18, 14),
    new THREE.MeshStandardMaterial({ color: leafColor, roughness: 1 }));
  f2.position.set(0.55 * s, 1.4 * s, 0.2 * s);
  f2.castShadow = true;
  g.add(f2);
  g.position.set(x, 0, z);
  scene.add(g);
}
// two parallax layers of trees
tree(-14, -7, 1.5, COL.leaf);
tree(-8, -9, 1.15, COL.leafB);
tree(-1, -7, 1.4, COL.leaf);
tree(6, -8, 1.2, COL.leafB);
tree(12, -7, 1.5, COL.leaf);
tree(19, -9, 1.1, COL.leafB);
tree(25, -7, 1.3, COL.leaf);
tree(-22, -16, 1.0, COL.leafB);
tree(-10, -17, 1.2, COL.leaf);
tree(2, -18, 0.9, COL.leafB);
tree(14, -17, 1.1, COL.leaf);
tree(26, -16, 1.0, COL.leafB);

function cloud(x, y, z, s) {
  const g = new THREE.Group();
  const cm = new THREE.MeshStandardMaterial({ color: COL.cloud, roughness: 1, transparent: true, opacity: 0.82 });
  const c1 = new THREE.Mesh(new THREE.SphereGeometry(1, 18, 14), cm);
  const c2 = new THREE.Mesh(new THREE.SphereGeometry(0.7, 16, 12), cm); c2.position.set(1.0, -0.1, 0);
  const c3 = new THREE.Mesh(new THREE.SphereGeometry(0.6, 16, 12), cm); c3.position.set(-0.9, -0.15, 0);
  g.add(c1, c2, c3);
  g.scale.setScalar(s);
  g.position.set(x, y, z);
  scene.add(g);
}
cloud(-16, 10, -20, 2.2);
cloud(8, 12, -24, 2.8);
cloud(24, 9, -20, 1.8);

// ---- limb builder (pivot at top, swings about Z in the walk plane) --------
function limb(pivot, length, radius, capRadius, color, capColor, segs = 12) {
  const g = new THREE.Group();
  g.position.copy(pivot);
  const m = new THREE.Mesh(new THREE.CylinderGeometry(radius * 0.92, radius, length, segs),
    new THREE.MeshStandardMaterial({ color, roughness: 0.95, metalness: 0 }));
  m.position.y = -length / 2;
  m.castShadow = true;
  g.add(m);
  const cap = new THREE.Mesh(new THREE.SphereGeometry(capRadius, 12, 10),
    new THREE.MeshStandardMaterial({ color: capColor, roughness: 0.9 }));
  cap.position.y = -length;
  cap.castShadow = true;
  g.add(cap);
  return { group: g, mesh: m };
}
const V = (x, y, z) => new THREE.Vector3(x, y, z);

// ---- ELEPHANT (faces +X) --------------------------------------------------
const eGroup = new THREE.Group();
scene.add(eGroup);

const eBody = new THREE.Mesh(new THREE.SphereGeometry(1, 26, 20),
  new THREE.MeshStandardMaterial({ color: COL.ele, roughness: 0.9 }));
eBody.scale.set(1.45, 0.9, 0.7);
eBody.position.set(0, 2.1, 0);
eBody.castShadow = true;
eGroup.add(eBody);

// tail
const tail = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.08, 0.9, 8),
  new THREE.MeshStandardMaterial({ color: COL.ele, roughness: 0.9 }));
tail.position.set(-1.55, 2.0, 0);
tail.rotation.z = 0.6;
eGroup.add(tail);

const eHead = new THREE.Group();
eHead.position.set(1.55, 2.5, 0);
eGroup.add(eHead);
const headMesh = new THREE.Mesh(new THREE.SphereGeometry(0.74, 24, 18),
  new THREE.MeshStandardMaterial({ color: COL.ele, roughness: 0.9 }));
headMesh.castShadow = true;
eHead.add(headMesh);
const eye = new THREE.Mesh(new THREE.SphereGeometry(0.09, 12, 10),
  new THREE.MeshStandardMaterial({ color: COL.eye, roughness: 0.6 }));
eye.position.set(0.35, 0.08, 0.56);
eHead.add(eye);
const ear = new THREE.Mesh(new THREE.SphereGeometry(0.62, 20, 16),
  new THREE.MeshStandardMaterial({ color: COL.ear, roughness: 0.95 }));
ear.scale.set(0.3, 1.0, 0.72);
ear.position.set(-0.22, 0.05, 0.5);
ear.castShadow = true;
eHead.add(ear);
const earFar = new THREE.Mesh(new THREE.SphereGeometry(0.58, 20, 16),
  new THREE.MeshStandardMaterial({ color: COL.eleFar, roughness: 0.95 }));
earFar.scale.set(0.3, 0.95, 0.7);
earFar.position.set(-0.2, 0.02, -0.48);
earFar.castShadow = true;
eHead.add(earFar);
const brow = new THREE.Mesh(new THREE.SphereGeometry(0.14, 14, 12),
  new THREE.MeshStandardMaterial({ color: COL.ele, roughness: 0.9 }));
brow.scale.set(1.3, 0.6, 0.9);
brow.position.set(0.42, 0.18, 0.5);
brow.castShadow = true;
eHead.add(brow);
// tusks
const tuskGeo = new THREE.ConeGeometry(0.09, 0.55, 10);
const tuskMat = new THREE.MeshStandardMaterial({ color: COL.tusk, roughness: 0.5 });
const tuskN = new THREE.Mesh(tuskGeo, tuskMat); tuskN.position.set(0.5, -0.45, 0.35); tuskN.rotation.z = 1.9; tuskN.castShadow = true;
const tuskF = new THREE.Mesh(tuskGeo, tuskMat); tuskF.position.set(0.5, -0.45, -0.35); tuskF.rotation.z = 1.9; tuskF.castShadow = true;
eHead.add(tuskN, tuskF);
// trunk (smooth tapered tube, pivot at head, swings slightly)
const eTrunk = new THREE.Group();
eTrunk.position.set(0.6, -0.2, 0);
eHead.add(eTrunk);
const trunkCurve = new THREE.CatmullRomCurve3([
  V(0, 0, 0), V(0.12, -0.4, 0.02), V(0.2, -0.85, 0.1),
  V(0.12, -1.25, 0.22), V(0.03, -1.5, 0.36),
]);
const trunkMesh = new THREE.Mesh(
  new THREE.TubeGeometry(trunkCurve, 28, 0.2, 12, false),
  new THREE.MeshStandardMaterial({ color: COL.ele, roughness: 0.9 }));
trunkMesh.castShadow = true;
eTrunk.add(trunkMesh);
const trunkTip = new THREE.Mesh(new THREE.SphereGeometry(0.17, 14, 12),
  new THREE.MeshStandardMaterial({ color: COL.ele, roughness: 0.9 }));
trunkTip.position.set(0.03, -1.5, 0.36);
trunkTip.castShadow = true;
eTrunk.add(trunkTip);
// elephant legs (front pair in phase, back pair opposite)
const eLegs = [];
function eLeg(x, z, phase, color) {
  const l = limb(V(x, 1.15, z), 1.18, 0.33, 0.34, color, COL.eleFar);
  eGroup.add(l.group);
  eLegs.push({ group: l.group, amp: 0.4, offset: phase });
}
eLeg(0.78, 0.55, 0, COL.ele);
eLeg(0.78, -0.55, 0, COL.eleFar);
eLeg(-1.05, 0.55, Math.PI, COL.ele);
eLeg(-1.05, -0.55, Math.PI, COL.eleFar);

// ---- GIRL (faces +X, to the left) -----------------------------------------
const gGroup = new THREE.Group();
scene.add(gGroup);

// legs (skin, dark shoes)
const gLegs = [];
function gLeg(z, phase, color) {
  const l = limb(V(0, 0.85, z), 0.85, 0.11, 0.12, color, COL.shoe);
  gGroup.add(l.group);
  gLegs.push({ group: l.group, amp: 0.55, offset: phase });
}
gLeg(0.17, 0, COL.skin);
gLeg(-0.17, Math.PI, COL.skinFar);

// skirt (cone, hem flares down) + torso
const gBody = new THREE.Group();
gGroup.add(gBody);
const skirt = new THREE.Mesh(new THREE.ConeGeometry(0.55, 0.55, 22),
  new THREE.MeshStandardMaterial({ color: COL.dress, roughness: 0.85 }));
skirt.position.set(0, 1.02, 0);
skirt.castShadow = true;
gBody.add(skirt);
const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.2, 0.27, 0.3, 18),
  new THREE.MeshStandardMaterial({ color: COL.dress, roughness: 0.85 }));
torso.position.set(0, 1.42, 0);
torso.castShadow = true;
gBody.add(torso);
const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.08, 0.12, 10),
  new THREE.MeshStandardMaterial({ color: COL.skin, roughness: 0.9 }));
neck.position.set(0, 1.58, 0);
gBody.add(neck);

// head + hair + ponytail
const gHead = new THREE.Group();
gHead.position.set(0, 1.78, 0);
gBody.add(gHead);
const headM = new THREE.Mesh(new THREE.SphereGeometry(0.27, 22, 18),
  new THREE.MeshStandardMaterial({ color: COL.skin, roughness: 0.85 }));
headM.castShadow = true;
gHead.add(headM);
const hair = new THREE.Mesh(new THREE.SphereGeometry(0.3, 22, 18, 0, Math.PI * 2, 0, Math.PI * 0.62),
  new THREE.MeshStandardMaterial({ color: COL.hair, roughness: 0.95 }));
hair.scale.set(1, 1.05, 1);
hair.position.set(0, 0.03, -0.03);
hair.castShadow = true;
gHead.add(hair);
const pony = new THREE.Mesh(new THREE.SphereGeometry(0.12, 14, 12),
  new THREE.MeshStandardMaterial({ color: COL.hair, roughness: 0.95 }));
pony.scale.set(0.7, 1.4, 0.7);
pony.position.set(0, -0.05, -0.28);
pony.castShadow = true;
gHead.add(pony);

// arms (skin, opposite swing to same-side leg)
const gArms = [];
function gArm(z, phase, color) {
  const l = limb(V(0.02, 1.5, z), 0.46, 0.07, 0.08, color, color);
  gGroup.add(l.group);
  gArms.push({ group: l.group, amp: 0.5, offset: phase });
}
gArm(0.28, Math.PI, COL.skin); // near arm opposite near leg
gArm(-0.28, 0, COL.skinFar); // far arm, darker for depth

// ---- motion parameters -----------------------------------------------------
const speed = 1.2;     // world units/second the pair advances (+X)
const camY = 2.9, camZ = 6.5, lookY = 1.5;
const ELE_X = 1.35, GIRL_X = -1.45;
const ELE_Z = -0.12, GIRL_Z = 0.14;  // slight depth separation (girl a bit forward)
const walkFreq = 6.6;  // rad/s gait

function apply(t) {
  const camX = t * speed;
  const phase = t * walkFreq;

  rig.position.x = camX;
  camera.position.set(camX, camY, camZ);
  camera.lookAt(camX, lookY, 0);

  // elephant
  eGroup.position.set(camX + ELE_X, 0.05 * Math.abs(Math.sin(phase * 0.5)), ELE_Z);
  eGroup.rotation.z = 0.02 * Math.sin(phase * 0.5);
  eHead.position.y = 2.5 + 0.04 * Math.sin(phase);
  eHead.rotation.z = 0.05 * Math.sin(phase * 0.5 + 1.0);
  eTrunk.rotation.z = 0.13 * Math.sin(phase * 0.5 + 1.0);
  for (const l of eLegs) l.group.rotation.z = l.amp * Math.sin(phase + l.offset);
  eBody.scale.y = 0.9 * (1 + 0.015 * Math.sin(phase));

  // girl
  gGroup.position.set(camX + GIRL_X, 0.035 * Math.abs(Math.sin(phase)), GIRL_Z);
  gGroup.rotation.z = -0.05; // slight forward lean
  gHead.rotation.z = 0.05 * Math.sin(phase * 0.5);
  pony.rotation.x = 0.18 * Math.sin(phase * 0.9 + 0.5);
  for (const l of gLegs) l.group.rotation.z = 0.6 * Math.sin(phase + l.offset);
  for (const a of gArms) a.group.rotation.z = 0.55 * Math.sin(phase + a.offset);
  gHead.rotation.x = 0.06 * Math.sin(phase * 0.5 + 0.3);

  renderer.render(scene, camera);
}

// ---- deterministic control API --------------------------------------------
window.reconstruction = {
  paused: true,
  pause() { this.paused = true; },
  seek(seconds) { apply(seconds); },
  getCameraState() {
    return {
      position: [camera.position.x, camera.position.y, camera.position.z],
      quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w],
      fov: camera.fov,
    };
  },
};

apply(0);
