import * as THREE from '../vendor/three.module.js';

const W = 960, H = 544, FPS = 24, FRAMES = 124;
const DURATION = (FRAMES - 1) / FPS; // 5.0

// ---------- Renderer ----------
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(1);
renderer.setSize(W, H);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);

// ---------- Scene ----------
const scene = new THREE.Scene();
scene.background = new THREE.Color(0xbcd8ee);
scene.fog = new THREE.Fog(0xbcd8ee, 42, 110);

const camera = new THREE.PerspectiveCamera(42, W / H, 0.1, 300);

// ---------- Lights ----------
const hemi = new THREE.HemisphereLight(0xdff0ff, 0x6a7a4a, 1.05);
scene.add(hemi);
const sun = new THREE.DirectionalLight(0xfff2d8, 1.7);
const fill = new THREE.DirectionalLight(0xcfe0ff, 0.5);
fill.position.set(12, 10, -8);
scene.add(fill);
sun.position.set(-14, 22, 12);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.camera.near = 1;
sun.shadow.camera.far = 90;
sun.shadow.camera.left = -30;
sun.shadow.camera.right = 30;
sun.shadow.camera.top = 30;
sun.shadow.camera.bottom = -30;
sun.shadow.bias = -0.0004;
scene.add(sun);

// ---------- Ground ----------
const ground = new THREE.Mesh(
  new THREE.PlaneGeometry(140, 140),
  new THREE.MeshStandardMaterial({ color: 0x4f8f3a, roughness: 1 })
);
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(ground);

// ---------- Plowed field ----------
const furrowZs = [1.8, 2.4, 3.0, 3.6, 4.2];
const furrowStartX = 0.5;
const furrowDepth = 3.0; // 1.5 .. 4.5
const plowBase = new THREE.Mesh(
  new THREE.BoxGeometry(1, 0.09, furrowDepth),
  new THREE.MeshStandardMaterial({ color: 0x5a3e20, roughness: 1 })
);
plowBase.position.z = 3.0;
plowBase.receiveShadow = true;
scene.add(plowBase);
const furrows = furrowZs.map(z => {
  const f = new THREE.Mesh(
    new THREE.BoxGeometry(1, 0.12, 0.24),
    new THREE.MeshStandardMaterial({ color: 0x3a2814, roughness: 1 })
  );
  f.position.z = z;
  f.receiveShadow = true;
  scene.add(f);
  return f;
});
function setPlowed(plowX) {
  const len = Math.max(0.001, plowX - furrowStartX);
  const cx = furrowStartX + len / 2;
  plowBase.scale.x = len;
  plowBase.position.x = cx;
  for (const f of furrows) { f.scale.x = len; f.position.x = cx; }
}

// ---------- Farmhouse ----------
const house = new THREE.Group();
const wallMat = new THREE.MeshStandardMaterial({ color: 0xefe6d2, roughness: 0.9 });
const body = new THREE.Mesh(new THREE.BoxGeometry(5, 3.2, 4), wallMat);
body.position.y = 1.6; body.castShadow = true; body.receiveShadow = true;
house.add(body);

const roofShape = new THREE.Shape();
roofShape.moveTo(-2.7, 0);
roofShape.lineTo(2.7, 0);
roofShape.lineTo(0, 1.7);
roofShape.closePath();
const roof = new THREE.Mesh(
  new THREE.ExtrudeGeometry(roofShape, { depth: 5.8, bevelEnabled: false }),
  new THREE.MeshStandardMaterial({ color: 0x9e3327, roughness: 0.8 })
);
roof.rotation.y = Math.PI / 2;
roof.position.set(-2.9, 3.2, 0);
roof.castShadow = true;
house.add(roof);

const door = new THREE.Mesh(new THREE.BoxGeometry(1.0, 2.0, 0.12),
  new THREE.MeshStandardMaterial({ color: 0x6b4a2a, roughness: 0.8 }));
door.position.set(-1.0, 1.0, 2.03);
house.add(door);
const winMat = new THREE.MeshStandardMaterial({ color: 0x3a6ea5, roughness: 0.4, metalness: 0.1 });
const winA = new THREE.Mesh(new THREE.BoxGeometry(1.1, 1.1, 0.12), winMat);
winA.position.set(0.9, 2.0, 2.03);
house.add(winA);
const winB = new THREE.Mesh(new THREE.BoxGeometry(1.1, 1.1, 0.12), winMat);
winB.position.set(0.9, 0.9, 2.03);
house.add(winB);
// side window
const winC = new THREE.Mesh(new THREE.BoxGeometry(0.12, 1.0, 1.0), winMat);
winC.position.set(2.53, 1.9, 0.4);
house.add(winC);
const chimney = new THREE.Mesh(new THREE.BoxGeometry(0.7, 1.6, 0.7),
  new THREE.MeshStandardMaterial({ color: 0x8a8a8a, roughness: 1 }));
chimney.position.set(1.6, 4.5, 0);
chimney.castShadow = true;
house.add(chimney);
house.position.set(-7, 0, -1);
scene.add(house);

// fence line between house and field (depth/occlusion layer)
const fenceMat = new THREE.MeshStandardMaterial({ color: 0x9c8460, roughness: 1 });
for (let i = 0; i < 5; i++) {
  const post = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.9, 0.14), fenceMat);
  post.position.set(-4.6 + i * 0.85, 0.45, 0.6);
  post.castShadow = true;
  scene.add(post);
}
const railA = new THREE.Mesh(new THREE.BoxGeometry(3.6, 0.09, 0.06), fenceMat);
railA.position.set(-2.8, 0.55, 0.6); railA.castShadow = true; scene.add(railA);
const railB = new THREE.Mesh(new THREE.BoxGeometry(3.6, 0.09, 0.06), fenceMat);
railB.position.set(-2.8, 0.3, 0.6); railB.castShadow = true; scene.add(railB);

// ---------- Tree (depth anchor) ----------
const tree = new THREE.Group();
const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.45, 2.6, 8),
  new THREE.MeshStandardMaterial({ color: 0x6b4a2a, roughness: 1 }));
trunk.position.y = 1.3; trunk.castShadow = true;
tree.add(trunk);
const leafMat = new THREE.MeshStandardMaterial({ color: 0x3f7d2e, roughness: 1 });
const c1 = new THREE.Mesh(new THREE.SphereGeometry(1.6, 12, 10), leafMat);
c1.position.y = 3.3; c1.castShadow = true; tree.add(c1);
const c2 = new THREE.Mesh(new THREE.SphereGeometry(1.15, 12, 10), leafMat);
c2.position.set(0.9, 2.7, 0.3); c2.castShadow = true; tree.add(c2);
const c3 = new THREE.Mesh(new THREE.SphereGeometry(1.0, 12, 10), leafMat);
c3.position.set(-0.8, 2.8, -0.2); c3.castShadow = true; tree.add(c3);
tree.position.set(-11, 0, -4.5);
scene.add(tree);

// ---------- Tractor ----------
const tractor = new THREE.Group();
const bodyMat = new THREE.MeshStandardMaterial({ color: 0xc8102e, roughness: 0.5, metalness: 0.1 });
const darkMat = new THREE.MeshStandardMaterial({ color: 0x262626, roughness: 0.7 });
const metalMat = new THREE.MeshStandardMaterial({ color: 0xb8b8b8, roughness: 0.4, metalness: 0.5 });
const hubMat = new THREE.MeshStandardMaterial({ color: 0xe8b923, roughness: 0.5, metalness: 0.2 });
const glassMat = new THREE.MeshStandardMaterial({ color: 0x3a6ea5, roughness: 0.3 });

const hood = new THREE.Mesh(new THREE.BoxGeometry(1.7, 0.9, 1.5), bodyMat);
hood.position.set(0.75, 1.0, 0); hood.castShadow = true;
tractor.add(hood);
const cab = new THREE.Mesh(new THREE.BoxGeometry(1.4, 1.5, 1.6), bodyMat);
cab.position.set(-0.9, 1.7, 0); cab.castShadow = true;
tractor.add(cab);
const cabRoof = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.18, 1.7), darkMat);
cabRoof.position.set(-0.9, 2.5, 0); cabRoof.castShadow = true;
tractor.add(cabRoof);
const cabWin = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.95, 1.2), glassMat);
cabWin.position.set(-0.22, 1.95, 0);
tractor.add(cabWin);
const exhaust = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 1.1, 10), darkMat);
exhaust.position.set(0.45, 2.0, 0.5); exhaust.castShadow = true;
tractor.add(exhaust);

const wheels = [];
function addWheel(r, w, x, y, z) {
  const g = new THREE.Group();
  const tire = new THREE.Mesh(new THREE.CylinderGeometry(r, r, w, 22), darkMat);
  tire.rotation.x = Math.PI / 2; tire.castShadow = true;
  g.add(tire);
  const hub = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.45, r * 0.45, w + 0.05, 18), hubMat);
  hub.rotation.x = Math.PI / 2;
  g.add(hub);
  for (let i = 0; i < 5; i++) {
    const sp = new THREE.Mesh(new THREE.BoxGeometry(0.1, r * 1.7, w + 0.06), metalMat);
    sp.rotation.z = (i / 5) * Math.PI * 2;
    g.add(sp);
  }
  g.position.set(x, y, z);
  tractor.add(g);
  wheels.push({ g, r });
}
addWheel(0.9, 0.5, -0.8, 0.9, 0.85);
addWheel(0.9, 0.5, -0.8, 0.9, -0.85);
addWheel(0.5, 0.4, 1.3, 0.5, 0.7);
addWheel(0.5, 0.4, 1.3, 0.5, -0.7);

// plow attachment at the rear
const hitch = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.22, 0.45), darkMat);
hitch.position.set(-1.7, 0.6, 0); hitch.castShadow = true;
tractor.add(hitch);
const beam = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.12, 0.12), metalMat);
beam.position.set(-2.3, 0.5, 0); beam.rotation.z = -0.15; beam.castShadow = true;
tractor.add(beam);
const bladeMat = new THREE.MeshStandardMaterial({ color: 0x9a9a9a, roughness: 0.4, metalness: 0.6 });
for (let i = -1; i <= 1; i++) {
  const blade = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.08, 0.4), bladeMat);
  blade.position.set(-2.6, 0.07, i * 0.5);
  blade.rotation.y = 0.2 * i;
  blade.castShadow = true;
  tractor.add(blade);
}
scene.add(tractor);

// ---------- Smoke puffs ----------
const smokeGeo = new THREE.SphereGeometry(0.25, 8, 8);
const puffs = [];
for (let i = 0; i < 10; i++) {
  const p = new THREE.Mesh(smokeGeo, new THREE.MeshStandardMaterial({
    color: 0xd8d8d8, roughness: 1, transparent: true, opacity: 0.7
  }));
  p.visible = false;
  scene.add(p);
  puffs.push(p);
}

// ---------- Kinematics ----------
const SPEED = 1.2;
function tractorX(t) { return 3 + SPEED * t; }

function updateSmoke(t) {
  const period = 0.5, life = 1.6;
  const startTe = Math.floor((t - life) / period) * period;
  const used = new Array(puffs.length).fill(false);
  let te = startTe, guard = 0;
  while (te <= t && guard < 48) {
    const age = t - te;
    if (age >= 0 && age <= life) {
      const k = Math.round(te / period);
      const slot = ((k % puffs.length) + puffs.length) % puffs.length;
      if (!used[slot]) {
        used[slot] = true;
        const ex = tractorX(te);
        const p = puffs[slot];
        p.visible = true;
        const prog = age / life;
        p.position.set(ex + 0.45 - age * 0.45, 2.0 + age * 1.15, 3.5);
        p.scale.setScalar(0.6 + age * 0.9);
        p.material.opacity = 0.75 * (1 - prog);
      }
    }
    te += period;
    guard++;
  }
  puffs.forEach((p, i) => { if (!used[i]) p.visible = false; });
}

function animate(t) {
  t = Math.max(0, Math.min(DURATION, t));
  const tx = tractorX(t);
  tractor.position.set(tx, 0, 3);
  const dist = SPEED * t;
  for (const w of wheels) w.g.rotation.z = -dist / w.r;
  setPlowed(tx - 2.4);
  updateSmoke(t);

  const camX = -1.3 + 0.55 * t;
  camera.position.set(camX, 5.5, 16.8);
  camera.lookAt(0.6 + 0.55 * t, 2.4, -0.5);
  camera.updateMatrixWorld();
  renderer.render(scene, camera);
}

window.reconstruction = {
  pause() {},
  seek(seconds) {
    animate(Math.max(0, Math.min(DURATION, seconds)));
  },
  getCameraState() {
    return {
      position: [camera.position.x, camera.position.y, camera.position.z],
      quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w],
      fov: camera.fov
    };
  }
};
animate(0);
