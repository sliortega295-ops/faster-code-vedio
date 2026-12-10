import * as THREE from '../vendor/three.module.js';

// === CONFIG ===
const W = 960, H = 544, FPS = 24, FRAMES = 124;
const DURATION = (FRAMES - 1) / FPS;

// === RENDERER ===
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
renderer.setSize(W, H);
renderer.setPixelRatio(1);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.8;
document.body.appendChild(renderer.domElement);

// === SCENE ===
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x1a1530);
scene.fog = new THREE.FogExp2(0x1a1530, 0.01);

// === CAMERA ===
const camera = new THREE.PerspectiveCamera(50, W / H, 0.05, 200);

// === SEEDED RANDOM ===
function seededRandom(seed) {
  let s = seed;
  return function() {
    s = (s * 16807 + 0) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

// === CAMERA PATH ===
function getCameraPose(t) {
  let pos, lookAt, fov;

  if (t <= 1.5) {
    // Outside, peering through driver side window at raindrops
    const p = t / 1.5;
    const sway = Math.sin(t * 1.3) * 0.02;
    pos = new THREE.Vector3(
      -1.78 + p * 0.12 + sway,
      1.13 + Math.sin(t * 0.9) * 0.015,
      0.15 + p * 0.1
    );
    lookAt = new THREE.Vector3(0.35, 0.95, 0.1);
    fov = 44;
  } else if (t <= 2.5) {
    // Pass through open door, arc up and settle to rear vantage
    const p = (t - 1.5) / 1.0;
    const e = p * p * (3 - 2 * p);
    const startP = new THREE.Vector3(-1.7, 1.1, 0.3);
    const endP = new THREE.Vector3(0.35, 1.16, 1.1);
    pos = startP.clone().lerp(endP, e);
    pos.y += Math.sin(p * Math.PI) * 0.12;
    lookAt = new THREE.Vector3(-0.05 + p * 0.1, 0.88, -0.7);
    fov = 46 + p * 7;
  } else {
    // Interior: balanced rear 3/4, layered depth, gentle drift
    const p = (t - 2.5) / (DURATION - 2.5);
    const drift = p * 0.05;
    pos = new THREE.Vector3(
      0.35 - drift * 0.04,
      1.16 + Math.sin(t * 0.5) * 0.008,
      1.05 - drift
    );
    lookAt = new THREE.Vector3(-0.12 - p * 0.05, 0.83, -0.95 - p * 0.2);
    fov = 53 + p * 3;
  }

  camera.position.copy(pos);
  camera.lookAt(lookAt);
  camera.fov = fov;
  camera.updateProjectionMatrix();
}

// === LIGHTS ===
const ambientLight = new THREE.AmbientLight(0x333355, 1.8);
scene.add(ambientLight);

const duskLight = new THREE.DirectionalLight(0x7a50a0, 2.2);
duskLight.position.set(-5, 3, 2);
scene.add(duskLight);

const duskFill = new THREE.DirectionalLight(0x443366, 1.2);
duskFill.position.set(3, 2, -3);
scene.add(duskFill);

// Interior overhead light (key cabin illumination)
const interiorLight = new THREE.PointLight(0x556688, 2.2, 8);
interiorLight.position.set(0, 1.6, 0.5);
scene.add(interiorLight);

// Dashboard glow (dim -> cyan)
const dashLight = new THREE.PointLight(0x334455, 2.0, 5);
dashLight.position.set(0.2, 0.9, -0.2);
scene.add(dashLight);

const navLight = new THREE.PointLight(0x00e5ff, 0, 4);
navLight.position.set(0.0, 1.0, 0.0);
scene.add(navLight);

const cabinFill = new THREE.PointLight(0x3a3560, 1.6, 7);
cabinFill.position.set(0, 1.7, 1.5);
scene.add(cabinFill);

// Rim light from outside (city)
const cityRim = new THREE.PointLight(0xffaa44, 1.2, 12);
cityRim.position.set(0, 1.5, -5);
scene.add(cityRim);

// Key light on occupants so dark suits read
const occupantKey = new THREE.PointLight(0x8899cc, 1.4, 5);
occupantKey.position.set(0.1, 1.5, 0.8);
scene.add(occupantKey);

// === MATERIALS ===
const darkLeather = new THREE.MeshStandardMaterial({ color: 0x2a2a2a, roughness: 0.8, metalness: 0.1 });
const dashMaterial = new THREE.MeshStandardMaterial({ color: 0x333340, roughness: 0.5, metalness: 0.3 });
const dashGlowMat = new THREE.MeshStandardMaterial({ color: 0x222233, emissive: 0x223344, emissiveIntensity: 0.5, roughness: 0.4, metalness: 0.3 });
const wheelMaterial = new THREE.MeshStandardMaterial({ color: 0x222222, roughness: 0.6, metalness: 0.4 });
const screenMat = new THREE.MeshStandardMaterial({ color: 0x111111, emissive: 0x002233, emissiveIntensity: 0.8, roughness: 0.2, metalness: 0.1 });
const suitMaterial = new THREE.MeshStandardMaterial({ color: 0x35354a, roughness: 0.85, metalness: 0.05 });
const skinMaterial = new THREE.MeshStandardMaterial({ color: 0xc4956a, roughness: 0.7, metalness: 0.0 });
const glassMat = new THREE.MeshPhysicalMaterial({
  color: 0x99bbee, transparent: true, opacity: 0.12, roughness: 0.05,
  metalness: 0.1, side: THREE.DoubleSide
});
const mapMaterial = new THREE.MeshStandardMaterial({ color: 0xd4c8a0, roughness: 0.9, metalness: 0.0, side: THREE.DoubleSide });
const gloveBoxMat = new THREE.MeshStandardMaterial({ color: 0x2e2e38, roughness: 0.5, metalness: 0.3 });
const cityLightMat = new THREE.MeshBasicMaterial({ color: 0xffaa44 });
const cityLightMat2 = new THREE.MeshBasicMaterial({ color: 0x44aaff });
const cityLightMat3 = new THREE.MeshBasicMaterial({ color: 0xff4466 });
const cityLightMat4 = new THREE.MeshBasicMaterial({ color: 0x44ffaa });

const raindropMat = new THREE.MeshPhysicalMaterial({
  color: 0x99ccee, transparent: true, opacity: 0.5,
  roughness: 0.05, metalness: 0.3, clearcoat: 1.0
});

// === BUILD CAR INTERIOR ===
const carGroup = new THREE.Group();
scene.add(carGroup);

// Dashboard (wide curved)
const dashShape = new THREE.Shape();
dashShape.moveTo(-1.3, 0);
dashShape.lineTo(1.3, 0);
dashShape.lineTo(1.2, 0.3);
dashShape.lineTo(-1.2, 0.3);
dashShape.closePath();
const dashGeo = new THREE.ExtrudeGeometry(dashShape, { depth: 0.15, bevelEnabled: true, bevelSize: 0.02, bevelThickness: 0.02 });
const dashboard = new THREE.Mesh(dashGeo, dashMaterial);
dashboard.position.set(0, 0.58, -0.45);
dashboard.rotation.x = -0.12;
carGroup.add(dashboard);

// Dashboard glowing strip
const dashStrip = new THREE.Mesh(
  new THREE.BoxGeometry(2.2, 0.04, 0.03),
  dashGlowMat
);
dashStrip.position.set(0, 0.95, -0.1);
carGroup.add(dashStrip);

// Instrument cluster glow (small)
const clusterGlow = new THREE.Mesh(
  new THREE.BoxGeometry(0.4, 0.06, 0.02),
  dashGlowMat.clone()
);
clusterGlow.position.set(-0.15, 0.9, 0.0);
carGroup.add(clusterGlow);

// Steering wheel (torus) - in driver position
const wheelGroup = new THREE.Group();
const wheelTorus = new THREE.Mesh(
  new THREE.TorusGeometry(0.2, 0.03, 12, 32),
  wheelMaterial
);
wheelGroup.add(wheelTorus);
const hub = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.03, 16), wheelMaterial);
hub.rotation.x = Math.PI / 2;
wheelGroup.add(hub);
for (let i = 0; i < 3; i++) {
  const spoke = new THREE.Mesh(new THREE.BoxGeometry(0.025, 0.18, 0.02), wheelMaterial);
  const angle = (i / 3) * Math.PI * 2 + Math.PI / 6;
  spoke.position.x = Math.cos(angle) * 0.09;
  spoke.position.y = Math.sin(angle) * 0.09;
  spoke.rotation.z = angle;
  wheelGroup.add(spoke);
}
wheelGroup.position.set(-0.45, 0.88, 0.1);
wheelGroup.rotation.x = -0.25;
wheelGroup.rotation.z = 0.1;
carGroup.add(wheelGroup);

// Steering column
const column = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.045, 0.35, 8), wheelMaterial);
column.position.set(-0.45, 0.82, -0.02);
column.rotation.x = -0.5;
carGroup.add(column);

// Center console / touchscreen
const consoleBox = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.3, 0.1), dashMaterial);
consoleBox.position.set(0.05, 0.82, -0.05);
consoleBox.rotation.x = -0.15;
carGroup.add(consoleBox);

const screen = new THREE.Mesh(new THREE.PlaneGeometry(0.32, 0.22), screenMat);
screen.position.set(0.05, 0.84, 0.005);
screen.rotation.x = -0.15;
carGroup.add(screen);

// === WINDSHIELD ===
const windshieldGeo = new THREE.PlaneGeometry(2.4, 1.1, 8, 8);
const wsPos = windshieldGeo.attributes.position;
for (let i = 0; i < wsPos.count; i++) {
  const x = wsPos.getX(i);
  wsPos.setZ(i, Math.abs(x) * 0.12);
}
windshieldGeo.computeVertexNormals();
const windshield = new THREE.Mesh(windshieldGeo, glassMat);
windshield.position.set(0, 1.25, -0.9);
windshield.rotation.x = -0.3;
carGroup.add(windshield);

// === SIDE WINDOWS ===
const sideWindowL = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 0.65), glassMat);
sideWindowL.position.set(-1.1, 1.15, 0.15);
sideWindowL.rotation.y = Math.PI / 2;
carGroup.add(sideWindowL);

const sideWindowR = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 0.65), glassMat);
sideWindowR.position.set(1.1, 1.15, 0.15);
sideWindowR.rotation.y = -Math.PI / 2;
carGroup.add(sideWindowR);

// === OPEN DRIVER DOOR (swung out) ===
const doorGroup = new THREE.Group();
const doorPanel = new THREE.Mesh(new THREE.BoxGeometry(0.06, 1.0, 0.85), darkLeather);
doorGroup.add(doorPanel);
const doorHandle = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.04, 0.14), new THREE.MeshStandardMaterial({ color: 0x999999, metalness: 0.8, roughness: 0.3 }));
doorHandle.position.set(0.05, 0.15, 0.2);
doorGroup.add(doorHandle);
// Door window frame
const doorWinFrame = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.4, 0.7), new THREE.MeshStandardMaterial({ color: 0x444450, roughness: 0.5, metalness: 0.3 }));
doorWinFrame.position.set(0, 0.35, 0);
doorGroup.add(doorWinFrame);
doorGroup.position.set(-1.1, 0.85, 0.15);
doorGroup.rotation.y = -Math.PI / 2.2; // swung open
carGroup.add(doorGroup);

// B-pillar and A-pillar (door frame)
const bPillar = new THREE.Mesh(new THREE.BoxGeometry(0.07, 1.1, 0.07), dashMaterial);
bPillar.position.set(-1.1, 0.9, 0.6);
carGroup.add(bPillar);
const aPillar = new THREE.Mesh(new THREE.BoxGeometry(0.07, 1.1, 0.07), dashMaterial);
aPillar.position.set(-1.1, 0.9, -0.35);
aPillar.rotation.x = -0.15;
carGroup.add(aPillar);
const roofRim = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.07, 1.0), dashMaterial);
roofRim.position.set(-1.1, 1.45, 0.1);
carGroup.add(roofRim);

// === SEATS ===
const driverSeat = new THREE.Group();
const seatBaseD = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.15, 0.5), darkLeather);
seatBaseD.position.y = 0.35;
driverSeat.add(seatBaseD);
const seatBackD = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.65, 0.12), darkLeather);
seatBackD.position.set(0, 0.7, 0.2);
seatBackD.rotation.x = 0.12;
driverSeat.add(seatBackD);
const seatHeadD = new THREE.Mesh(new THREE.BoxGeometry(0.25, 0.15, 0.1), darkLeather);
seatHeadD.position.set(0, 1.1, 0.22);
driverSeat.add(seatHeadD);
driverSeat.position.set(-0.45, 0.32, 0.35);
carGroup.add(driverSeat);

const paxSeat = new THREE.Group();
const seatBaseP = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.15, 0.5), darkLeather);
seatBaseP.position.y = 0.35;
paxSeat.add(seatBaseP);
const seatBackP = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.65, 0.12), darkLeather);
seatBackP.position.set(0, 0.7, 0.2);
seatBackP.rotation.x = 0.12;
paxSeat.add(seatBackP);
const seatHeadP = new THREE.Mesh(new THREE.BoxGeometry(0.25, 0.15, 0.1), darkLeather);
seatHeadP.position.set(0, 1.1, 0.22);
paxSeat.add(seatHeadP);
paxSeat.position.set(0.55, 0.32, 0.35);
carGroup.add(paxSeat);

// === GLOVE BOX ===
const gloveBox = new THREE.Mesh(new THREE.BoxGeometry(0.35, 0.2, 0.14), gloveBoxMat);
gloveBox.position.set(0.55, 0.72, -0.18);
carGroup.add(gloveBox);
const gloveLid = new THREE.Mesh(new THREE.BoxGeometry(0.35, 0.015, 0.14), gloveBoxMat);
gloveLid.position.set(0.55, 0.82, -0.14);
gloveLid.rotation.x = -0.5;
carGroup.add(gloveLid);

// === DRIVER CHARACTER (in dark suit) ===
const driverGroup = new THREE.Group();
const dTorso = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.14, 0.45, 8), suitMaterial);
dTorso.position.y = 0.75;
driverGroup.add(dTorso);
const dHead = new THREE.Mesh(new THREE.SphereGeometry(0.09, 12, 12), skinMaterial);
dHead.position.y = 1.08;
driverGroup.add(dHead);

// Driver left arm (reaching toward touchscreen)
const dArmL = new THREE.Group();
const dUpperArmL = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.04, 0.28, 6), suitMaterial);
dUpperArmL.position.y = -0.14;
dArmL.add(dUpperArmL);
const dForearmL = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.035, 0.24, 6), suitMaterial);
dForearmL.position.y = -0.32;
dArmL.add(dForearmL);
const dHandL = new THREE.Mesh(new THREE.SphereGeometry(0.035, 8, 8), skinMaterial);
dHandL.position.y = -0.45;
dArmL.add(dHandL);
dArmL.position.set(0.1, 0.95, 0.0);
dArmL.rotation.z = 0.6;
dArmL.rotation.x = -0.4;
driverGroup.add(dArmL);

// Driver right arm (on steering wheel)
const dArmR = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.04, 0.38, 6), suitMaterial);
dArmR.position.set(-0.15, 0.92, 0.05);
dArmR.rotation.z = -0.7;
driverGroup.add(dArmR);

driverGroup.position.set(-0.45, 0.35, 0.35);
carGroup.add(driverGroup);

// === PASSENGER CHARACTER ===
const paxGroup = new THREE.Group();
const pTorso = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.14, 0.45, 8), suitMaterial);
pTorso.position.y = 0.75;
paxGroup.add(pTorso);
const pHead = new THREE.Mesh(new THREE.SphereGeometry(0.09, 12, 12), skinMaterial);
pHead.position.y = 1.08;
paxGroup.add(pHead);

// Passenger right arm (holding map)
const pArmR = new THREE.Group();
const pUpperArmR = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.04, 0.28, 6), suitMaterial);
pUpperArmR.position.y = -0.14;
pArmR.add(pUpperArmR);
const pForearmR = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.035, 0.22, 6), suitMaterial);
pForearmR.position.y = -0.3;
pArmR.add(pForearmR);
const pHandR = new THREE.Mesh(new THREE.SphereGeometry(0.035, 8, 8), skinMaterial);
pHandR.position.y = -0.42;
pArmR.add(pHandR);
pArmR.position.set(-0.1, 0.95, 0.0);
pArmR.rotation.z = -0.5;
paxGroup.add(pArmR);

// Passenger left arm
const pArmL = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.04, 0.38, 6), suitMaterial);
pArmL.position.set(0.15, 0.9, 0.05);
pArmL.rotation.z = 0.5;
paxGroup.add(pArmL);

paxGroup.position.set(0.55, 0.35, 0.35);
carGroup.add(paxGroup);

// === PAPER MAP ===
const paperMap = new THREE.Mesh(new THREE.PlaneGeometry(0.18, 0.25), mapMaterial);
paperMap.position.set(0.48, 0.85, 0.2);
paperMap.rotation.x = -0.4;
paperMap.rotation.z = 0.1;
carGroup.add(paperMap);

// === CITY LIGHTS BOKEH ===
const cityGroup = new THREE.Group();
const rng = seededRandom(42);
const bokehSpheres = [];
const cityColors = [0xffaa44, 0x44aaff, 0xff4466, 0x44ffaa, 0xff88cc, 0xaaccff];
for (let i = 0; i < 70; i++) {
  const size = 0.02 + rng() * 0.06;
  const col = cityColors[Math.floor(rng() * cityColors.length)];
  const mat = new THREE.MeshBasicMaterial({ color: col });
  const sphere = new THREE.Mesh(new THREE.SphereGeometry(size, 8, 8), mat);
  sphere.position.set(
    (rng() - 0.5) * 10,
    0.5 + rng() * 3.5,
    -2.5 - rng() * 10
  );
  sphere.userData.baseY = sphere.position.y;
  sphere.userData.phase = rng() * Math.PI * 2;
  sphere.userData.speed = 0.3 + rng() * 1.0;
  cityGroup.add(sphere);
  bokehSpheres.push(sphere);
}
// Larger soft bokeh
for (let i = 0; i < 20; i++) {
  const size = 0.08 + rng() * 0.18;
  const col = cityColors[Math.floor(rng() * cityColors.length)];
  const mat = new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0.35 });
  const sphere = new THREE.Mesh(new THREE.SphereGeometry(size, 8, 8), mat);
  sphere.position.set(
    (rng() - 0.5) * 7,
    0.3 + rng() * 2.8,
    -2.0 - rng() * 5
  );
  sphere.userData.baseY = sphere.position.y;
  sphere.userData.phase = rng() * Math.PI * 2;
  sphere.userData.speed = 0.2 + rng() * 0.6;
  cityGroup.add(sphere);
  bokehSpheres.push(sphere);
}
scene.add(cityGroup);

// === RAIN STREAKS (outside) ===
const rainGroup = new THREE.Group();
const rainMat = new THREE.MeshBasicMaterial({ color: 0x99bbee, transparent: true, opacity: 0.35 });
const rainDrops = [];
for (let i = 0; i < 100; i++) {
  const drop = new THREE.Mesh(new THREE.CylinderGeometry(0.004, 0.004, 0.18, 4), rainMat);
  const r = seededRandom(100 + i);
  const px = (r() - 0.5) * 10;
  const pz = -2.0 + r() * 8;
  drop.position.set(px, r() * 5, pz);
  drop.userData.initialY = drop.position.y;
  drop.userData.speed = 2.5 + r() * 3.5;
  drop.userData.offset = r() * 12;
  rainGroup.add(drop);
  rainDrops.push(drop);
}
scene.add(rainGroup);

// === RAINDROPS ON SIDE WINDOW ===
const raindropGroup = new THREE.Group();
const raindropMeshes = [];
const rng2 = seededRandom(777);
for (let i = 0; i < 50; i++) {
  const size = 0.012 + rng2() * 0.025;
  const drop = new THREE.Mesh(new THREE.SphereGeometry(size, 8, 8), raindropMat.clone());
  drop.position.set(
    -1.09,
    0.9 + rng2() * 0.5,
    -0.15 + rng2() * 0.5
  );
  drop.scale.set(1, 1.4, 0.5);
  drop.userData.sparklePhase = rng2() * Math.PI * 2;
  drop.userData.sparkleSpeed = 3 + rng2() * 6;
  raindropGroup.add(drop);
  raindropMeshes.push(drop);
}
scene.add(raindropGroup);

// === CAR BODY (partial, for outside view) ===
const carBodyMat = new THREE.MeshStandardMaterial({ color: 0x2a2a35, roughness: 0.35, metalness: 0.6 });
const roof = new THREE.Mesh(new THREE.BoxGeometry(2.4, 0.05, 1.7), carBodyMat);
roof.position.set(0, 1.48, 0.1);
carGroup.add(roof);
const hood = new THREE.Mesh(new THREE.BoxGeometry(2.3, 0.06, 0.7), carBodyMat);
hood.position.set(0, 0.92, -0.6);
hood.rotation.x = -0.08;
carGroup.add(hood);
const floorMesh = new THREE.Mesh(new THREE.BoxGeometry(2.1, 0.05, 1.6), darkLeather);
floorMesh.position.set(0, 0.3, 0.2);
carGroup.add(floorMesh);
// Side body panels (thin sill edges at frame edges)
const sidePanelL = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.45, 1.7), carBodyMat);
sidePanelL.position.set(-1.32, 0.52, 0.1);
carGroup.add(sidePanelL);
const sidePanelR = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.45, 1.7), carBodyMat);
sidePanelR.position.set(1.32, 0.52, 0.1);
carGroup.add(sidePanelR);

// === GROUND (wet road reflection hint) ===
const ground = new THREE.Mesh(
  new THREE.PlaneGeometry(20, 20),
  new THREE.MeshStandardMaterial({ color: 0x1a1a22, roughness: 0.3, metalness: 0.5 })
);
ground.rotation.x = -Math.PI / 2;
ground.position.y = 0.25;
scene.add(ground);

// === DETERMINISTIC STATE ===
function computeState(t) {
  // Navigation activation at t=3.2s
  const navStart = 3.2;
  const navTransition = 0.8;
  let navProgress = 0;
  if (t >= navStart) {
    navProgress = Math.min(1.0, (t - navStart) / navTransition);
    navProgress = navProgress * navProgress * (3 - 2 * navProgress);
  }

  // Camera
  getCameraPose(t);

  // Light transitions
  dashLight.intensity = 2.0 * (1 - navProgress * 0.3);
  dashLight.color.setHex(navProgress > 0.3 ? 0x00ccdd : 0x334455);
  navLight.intensity = navProgress * 6.5;
  ambientLight.intensity = 1.8 + navProgress * 1.8;
  cabinFill.intensity = 1.6 + navProgress * 3.0;
  interiorLight.intensity = 2.2 + navProgress * 2.5;
  interiorLight.color.setHex(navProgress > 0.4 ? 0x55ddff : 0x556688);
  cityRim.intensity = 1.2 + navProgress * 0.8;

  // Dashboard glow (dim warm -> crisp bright cyan)
  clusterGlow.material.emissive.setHex(navProgress > 0 ? 0x00e5ff : 0x223344);
  clusterGlow.material.emissiveIntensity = 0.5 + navProgress * 4.0;
  dashGlowMat.emissive.setHex(navProgress > 0 ? 0x00e5ff : 0x223344);
  dashGlowMat.emissiveIntensity = 0.5 + navProgress * 4.5;

  // Screen
  screenMat.emissive.setHex(navProgress > 0 ? 0x00e5ff : 0x002233);
  screenMat.emissiveIntensity = 0.8 + navProgress * 5.0;
  screenMat.color.setHex(navProgress > 0 ? 0x001018 : 0x111111);

  // Driver arm tap (t=2.5 to 3.2)
  const tapStart = 2.5, tapEnd = 3.2;
  if (t >= tapStart && t <= tapEnd) {
    const tp = (t - tapStart) / (tapEnd - tapStart);
    const tapBounce = Math.sin(tp * Math.PI * 5) * 0.06;
    dArmL.rotation.x = -0.4 + tapBounce;
    dArmL.rotation.z = 0.6 + Math.sin(tp * Math.PI * 3) * 0.12;
  } else if (t > tapEnd) {
    dArmL.rotation.x = -0.3;
    dArmL.rotation.z = 0.45;
  } else {
    dArmL.rotation.x = -0.4;
    dArmL.rotation.z = 0.6;
  }

  // Passenger places map (t=2.5 to 3.8)
  const placeStart = 2.5, placeEnd = 3.8;
  if (t >= placeStart && t <= placeEnd) {
    const pp = Math.min(1.0, (t - placeStart) / (placeEnd - placeStart));
    const pe = pp * pp * (3 - 2 * pp);
    pArmR.rotation.z = -0.5 - pe * 0.55;
    pArmR.rotation.x = pe * 0.7;
    paperMap.position.x = 0.48 - pe * 0.12;
    paperMap.position.y = 0.85 - pe * 0.2;
    paperMap.position.z = 0.2 - pe * 0.35;
    paperMap.rotation.x = -0.4 - pe * 0.5;
    paperMap.rotation.z = 0.1 + pe * 0.2;
  } else if (t > placeEnd) {
    pArmR.rotation.z = -1.0;
    pArmR.rotation.x = 0.7;
    paperMap.position.set(0.42, 0.65, -0.18);
    paperMap.rotation.set(-0.9, 0, 0.3);
  } else {
    pArmR.rotation.z = -0.5;
    pArmR.rotation.x = 0;
    paperMap.position.set(0.48, 0.85, 0.2);
    paperMap.rotation.set(-0.4, 0, 0.1);
  }

  // City lights drift
  for (const s of bokehSpheres) {
    s.position.y = s.userData.baseY + Math.sin(t * s.userData.speed + s.userData.phase) * 0.04;
    if (s.material.transparent) {
      s.material.opacity = 0.3 + navProgress * 0.3;
    }
  }

  // Rain
  for (const drop of rainDrops) {
    const fall = ((drop.userData.initialY - t * drop.userData.speed + drop.userData.offset) % 5 + 5) % 5;
    drop.position.y = 0.3 + fall;
  }

  // Raindrop sparkle
  for (const drop of raindropMeshes) {
    const sparkle = Math.sin(t * drop.userData.sparkleSpeed + drop.userData.sparklePhase);
    const baseOp = 0.4 + navProgress * 0.4;
    const spark = navProgress * Math.max(0, sparkle) * 0.5;
    drop.material.opacity = baseOp + spark;
    drop.material.color.setHex(navProgress > 0.3 ? 0xaaddff : 0x99ccee);
  }

  // Atmosphere
  scene.fog.density = 0.01 - navProgress * 0.005;
  scene.background.setHex(navProgress > 0.5 ? 0x152040 : 0x1a1530);
}

// === EXPORT API ===
let paused = true;

window.reconstruction = {
  pause() { paused = true; },
  seek(seconds) {
    const t = Math.max(0, Math.min(DURATION, seconds));
    computeState(t);
    renderer.render(scene, camera);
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
computeState(0);
renderer.render(scene, camera);
