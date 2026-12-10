import * as THREE from '../vendor/three.module.js';

// === Scene Setup ===
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x7ec8e3); // Sky blue

const camera = new THREE.PerspectiveCamera(55, 960 / 544, 0.1, 100);
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(960, 544);
renderer.setPixelRatio(1);
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);

// === Lighting ===
const ambientLight = new THREE.AmbientLight(0xffffff, 0.55);
scene.add(ambientLight);

const sunLight = new THREE.DirectionalLight(0xfff4e0, 1.1);
sunLight.position.set(5, 10, 5);
scene.add(sunLight);

const fillLight = new THREE.DirectionalLight(0x9db8ff, 0.3);
fillLight.position.set(-3, 5, -2);
scene.add(fillLight);

// === Ground (Garden) ===
const groundGeo = new THREE.PlaneGeometry(30, 30);
const groundMat = new THREE.MeshLambertMaterial({ color: 0x4a8c3f });
const ground = new THREE.Mesh(groundGeo, groundMat);
ground.rotation.x = -Math.PI / 2;
scene.add(ground);

// === Garden Elements ===
function createBush(x, z, scale, color) {
  const group = new THREE.Group();
  const bushMat = new THREE.MeshLambertMaterial({ color });
  const puffs = [[0, 0.35, 0, 0.4], [0.2, 0.25, 0.1, 0.3], [-0.15, 0.2, -0.1, 0.28], [0.1, 0.3, -0.15, 0.25]];
  puffs.forEach(p => {
    const geo = new THREE.SphereGeometry(p[3] * scale, 8, 6);
    const mesh = new THREE.Mesh(geo, bushMat);
    mesh.position.set(p[0] * scale, p[1] * scale, p[2] * scale);
    group.add(mesh);
  });
  group.position.set(x, 0, z);
  return group;
}

scene.add(createBush(-4, -3, 1.3, 0x2d6b2d));
scene.add(createBush(4, -4, 1.1, 0x3a7a3a));
scene.add(createBush(-5, 2, 0.9, 0x2d6b2d));
scene.add(createBush(5, 1, 1.2, 0x356e35));
scene.add(createBush(0, -5, 1.6, 0x2a6028));
scene.add(createBush(-3, -4.5, 1.0, 0x337a33));
scene.add(createBush(3, -3.5, 0.9, 0x2d7030));

// Flowers
function createFlower(x, z, petalColor) {
  const group = new THREE.Group();
  const stemMat = new THREE.MeshLambertMaterial({ color: 0x2d5a2d });
  const stemGeo = new THREE.CylinderGeometry(0.015, 0.02, 0.3, 5);
  const stem = new THREE.Mesh(stemGeo, stemMat);
  stem.position.y = 0.15;
  group.add(stem);

  const petalMat = new THREE.MeshLambertMaterial({ color: petalColor });
  for (let i = 0; i < 5; i++) {
    const petalGeo = new THREE.SphereGeometry(0.05, 6, 4);
    const petal = new THREE.Mesh(petalGeo, petalMat);
    const angle = (i / 5) * Math.PI * 2;
    petal.position.set(Math.cos(angle) * 0.06, 0.3, Math.sin(angle) * 0.06);
    petal.scale.set(1, 0.6, 1);
    group.add(petal);
  }
  const centerGeo = new THREE.SphereGeometry(0.03, 6, 4);
  const center = new THREE.Mesh(centerGeo, new THREE.MeshLambertMaterial({ color: 0xffdd44 }));
  center.position.y = 0.3;
  group.add(center);

  group.position.set(x, 0, z);
  return group;
}

const flowerColors = [0xff6b9d, 0xffa726, 0xba68c8, 0xff7043, 0x42a5f5, 0xec407a, 0xffb74d, 0x81c784];
const flowerPositions = [[-2, -1.5], [1.5, -2], [-3, 0.5], [2.5, -0.5], [-1, 1.5], [3, 0], [0.5, 2], [-2.5, -0.5], [-1.5, 0.8], [2, 1.2], [-3.5, 1.5], [1, -1]];
flowerPositions.forEach((pos, i) => {
  scene.add(createFlower(pos[0], pos[1], flowerColors[i % flowerColors.length]));
});

// Small tree in background
function createTree(x, z) {
  const group = new THREE.Group();
  const trunkMat = new THREE.MeshLambertMaterial({ color: 0x5d4037 });
  const trunkGeo = new THREE.CylinderGeometry(0.12, 0.18, 1.5, 7);
  const trunk = new THREE.Mesh(trunkGeo, trunkMat);
  trunk.position.y = 0.75;
  group.add(trunk);

  const leafMat = new THREE.MeshLambertMaterial({ color: 0x388e3c });
  const leafPositions = [[0, 1.6, 0, 0.45], [0.3, 1.4, 0.1, 0.35], [-0.25, 1.5, -0.1, 0.35], [0.1, 1.8, -0.15, 0.3], [0, 1.3, 0.2, 0.3]];
  leafPositions.forEach(p => {
    const leafGeo = new THREE.SphereGeometry(p[3], 8, 6);
    const leaf = new THREE.Mesh(leafGeo, leafMat);
    leaf.position.set(p[0], p[1], p[2]);
    group.add(leaf);
  });

  group.position.set(x, 0, z);
  return group;
}

scene.add(createTree(-6, -5));
scene.add(createTree(6, -4));

// === Cat (Lounging) ===
function createCat() {
  const cat = new THREE.Group();
  const bodyMat = new THREE.MeshLambertMaterial({ color: 0xd4854a }); // Orange cat
  const bellyMat = new THREE.MeshLambertMaterial({ color: 0xf5deb3 });
  const earMat = new THREE.MeshLambertMaterial({ color: 0xc0703a });
  const darkStripeMat = new THREE.MeshLambertMaterial({ color: 0xb06830 });

  // Body (stretched out, lounging)
  const bodyGeo = new THREE.SphereGeometry(0.55, 12, 10);
  const body = new THREE.Mesh(bodyGeo, bodyMat);
  body.scale.set(1.55, 0.55, 0.78);
  body.position.set(0, 0.3, 0);
  body.name = 'catBody';
  cat.add(body);

  // Belly (lighter patch)
  const bellyGeo = new THREE.SphereGeometry(0.45, 10, 8);
  const belly = new THREE.Mesh(bellyGeo, bellyMat);
  belly.scale.set(1.1, 0.35, 0.55);
  belly.position.set(0, 0.2, 0.08);
  cat.add(belly);

  // Head
  const headGeo = new THREE.SphereGeometry(0.3, 12, 10);
  const head = new THREE.Mesh(headGeo, bodyMat);
  head.position.set(0.6, 0.5, 0);
  head.scale.set(1, 0.85, 0.9);
  head.name = 'catHead';
  cat.add(head);

  // Cheeks
  const cheekMat = new THREE.MeshLambertMaterial({ color: 0xe8975a });
  const cheekGeo = new THREE.SphereGeometry(0.15, 8, 6);
  const cheekL = new THREE.Mesh(cheekGeo, cheekMat);
  cheekL.position.set(0.55, 0.42, -0.12);
  cheekL.scale.set(1, 0.7, 0.6);
  cat.add(cheekL);
  const cheekR = new THREE.Mesh(cheekGeo, cheekMat);
  cheekR.position.set(0.55, 0.42, 0.12);
  cheekR.scale.set(1, 0.7, 0.6);
  cat.add(cheekR);

  // Ears
  const earGeo = new THREE.ConeGeometry(0.09, 0.18, 5);
  const ear1 = new THREE.Mesh(earGeo, earMat);
  ear1.position.set(0.65, 0.78, -0.14);
  ear1.rotation.z = -0.25;
  cat.add(ear1);

  const ear2 = new THREE.Mesh(earGeo, earMat);
  ear2.position.set(0.65, 0.78, 0.14);
  ear2.rotation.z = 0.25;
  cat.add(ear2);

  // Inner ears
  const innerEarMat = new THREE.MeshLambertMaterial({ color: 0xffaaaa });
  const innerGeo = new THREE.ConeGeometry(0.045, 0.12, 5);
  const inner1 = new THREE.Mesh(innerGeo, innerEarMat);
  inner1.position.set(0.65, 0.76, -0.14);
  inner1.rotation.z = -0.25;
  cat.add(inner1);
  const inner2 = new THREE.Mesh(innerGeo, innerEarMat);
  inner2.position.set(0.65, 0.76, 0.14);
  inner2.rotation.z = 0.25;
  cat.add(inner2);

  // Eyes (closed, content - curved arcs)
  const eyeMat = new THREE.MeshLambertMaterial({ color: 0x222222 });
  const eyeCurveL = new THREE.CatmullRomCurve3([
    new THREE.Vector3(-0.05, 0, 0),
    new THREE.Vector3(-0.02, 0.02, 0),
    new THREE.Vector3(0.02, 0.02, 0),
    new THREE.Vector3(0.05, 0, 0),
  ]);
  const eyeGeoL = new THREE.TubeGeometry(eyeCurveL, 8, 0.008, 4, false);
  const eye1 = new THREE.Mesh(eyeGeoL, eyeMat);
  eye1.position.set(0.85, 0.52, -0.1);
  eye1.rotation.y = Math.PI / 2;
  cat.add(eye1);

  const eye2 = new THREE.Mesh(eyeGeoL, eyeMat);
  eye2.position.set(0.85, 0.52, 0.1);
  eye2.rotation.y = Math.PI / 2;
  cat.add(eye2);

  // Nose
  const noseGeo = new THREE.SphereGeometry(0.028, 6, 4);
  const nose = new THREE.Mesh(noseGeo, new THREE.MeshLambertMaterial({ color: 0xff6b8a }));
  nose.position.set(0.88, 0.45, 0);
  nose.scale.set(1, 0.7, 1.2);
  cat.add(nose);

  // Mouth (small curve)
  const mouthCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(0, 0, -0.03),
    new THREE.Vector3(0, -0.015, 0),
    new THREE.Vector3(0, 0, 0.03),
  ]);
  const mouthGeo = new THREE.TubeGeometry(mouthCurve, 6, 0.005, 4, false);
  const mouth = new THREE.Mesh(mouthGeo, eyeMat);
  mouth.position.set(0.88, 0.4, 0);
  cat.add(mouth);

  // Front paws (stretched forward)
  const pawGeo = new THREE.SphereGeometry(0.11, 8, 6);
  const paw1 = new THREE.Mesh(pawGeo, bodyMat);
  paw1.scale.set(1.3, 0.45, 0.8);
  paw1.position.set(0.8, 0.1, -0.13);
  cat.add(paw1);

  const paw2 = new THREE.Mesh(pawGeo, bodyMat);
  paw2.scale.set(1.3, 0.45, 0.8);
  paw2.position.set(0.8, 0.1, 0.13);
  cat.add(paw2);

  // Toe lines on front paws
  for (let p = 0; p < 2; p++) {
    for (let i = 0; i < 3; i++) {
      const toeGeo = new THREE.CylinderGeometry(0.005, 0.005, 0.04, 4);
      const toe = new THREE.Mesh(toeGeo, darkStripeMat);
      const pz = p === 0 ? -0.13 : 0.13;
      toe.position.set(0.88, 0.1, pz + (i - 1) * 0.04);
      toe.rotation.x = Math.PI / 2;
      cat.add(toe);
    }
  }

  // Back paws (curled under)
  const backPawGeo = new THREE.SphereGeometry(0.13, 8, 6);
  const backPaw1 = new THREE.Mesh(backPawGeo, bodyMat);
  backPaw1.scale.set(1.1, 0.45, 0.7);
  backPaw1.position.set(-0.5, 0.1, -0.16);
  cat.add(backPaw1);

  const backPaw2 = new THREE.Mesh(backPawGeo, bodyMat);
  backPaw2.scale.set(1.1, 0.45, 0.7);
  backPaw2.position.set(-0.5, 0.1, 0.16);
  cat.add(backPaw2);

  // Tail (curled around the body)
  const tailCurve = new THREE.CatmullRomCurve3([
    new THREE.Vector3(-0.6, 0.2, 0),
    new THREE.Vector3(-0.75, 0.15, 0.2),
    new THREE.Vector3(-0.55, 0.1, 0.4),
    new THREE.Vector3(-0.2, 0.08, 0.35),
    new THREE.Vector3(0.1, 0.1, 0.25),
    new THREE.Vector3(0.25, 0.12, 0.15),
  ]);
  const tailGeo = new THREE.TubeGeometry(tailCurve, 24, 0.055, 6, false);
  const tail = new THREE.Mesh(tailGeo, bodyMat);
  tail.name = 'catTail';
  cat.add(tail);

  // Tail tip (darker)
  const tipGeo = new THREE.SphereGeometry(0.055, 6, 4);
  const tip = new THREE.Mesh(tipGeo, darkStripeMat);
  tip.position.set(0.25, 0.12, 0.15);
  cat.add(tip);

  // Body stripes (subtle darker bands)
  for (let i = 0; i < 5; i++) {
    const stripeGeo = new THREE.TorusGeometry(0.38, 0.025, 4, 8, Math.PI * 0.5);
    const stripe = new THREE.Mesh(stripeGeo, darkStripeMat);
    stripe.position.set(-0.3 + i * 0.22, 0.5, 0);
    stripe.rotation.x = Math.PI / 2;
    stripe.rotation.z = Math.PI * 0.25;
    stripe.scale.set(1, 0.55, 0.7);
    cat.add(stripe);
  }

  // Whiskers
  const whiskerMat = new THREE.MeshLambertMaterial({ color: 0xffffff });
  for (let side = -1; side <= 1; side += 2) {
    for (let w = 0; w < 3; w++) {
      const wCurve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(0, 0, 0),
        new THREE.Vector3(0.08, 0.01 * (w - 1), side * 0.06),
        new THREE.Vector3(0.15, 0.02 * (w - 1), side * 0.1),
      ]);
      const wGeo = new THREE.TubeGeometry(wCurve, 6, 0.003, 3, false);
      const whisker = new THREE.Mesh(wGeo, whiskerMat);
      whisker.position.set(0.85, 0.44, side * 0.05);
      cat.add(whisker);
    }
  }

  return cat;
}

const cat = createCat();
cat.position.set(-0.3, 0, 0.3);
cat.rotation.y = 0.2;
scene.add(cat);

// Contact shadow under cat (grounding / occlusion cue)
const catShadowGeo = new THREE.CircleGeometry(1.0, 28);
const catShadowMat = new THREE.MeshBasicMaterial({ color: 0x0a1a0a, transparent: true, opacity: 0.22 });
const catShadow = new THREE.Mesh(catShadowGeo, catShadowMat);
catShadow.rotation.x = -Math.PI / 2;
catShadow.position.set(cat.position.x, 0.012, cat.position.z);
catShadow.scale.set(1.9, 1.1, 1);
catShadow.rotation.z = 0.2;
scene.add(catShadow);

// === Birds ===
function createBird(bodyColor, wingColor, accentColor) {
  const bird = new THREE.Group();
  const bodyMat = new THREE.MeshLambertMaterial({ color: bodyColor });
  const wingMat = new THREE.MeshLambertMaterial({ color: wingColor, side: THREE.DoubleSide });
  const beakMat = new THREE.MeshLambertMaterial({ color: 0xffa726 });

  // Body (elongated)
  const bodyGeo = new THREE.SphereGeometry(0.25, 10, 8);
  const body = new THREE.Mesh(bodyGeo, bodyMat);
  body.scale.set(1.5, 0.65, 0.65);
  bird.add(body);

  // Belly (lighter)
  const bellyGeo = new THREE.SphereGeometry(0.2, 8, 6);
  const belly = new THREE.Mesh(bellyGeo, new THREE.MeshLambertMaterial({ color: accentColor }));
  belly.scale.set(1.2, 0.4, 0.5);
  belly.position.set(0, -0.05, 0);
  bird.add(belly);

  // Head
  const headGeo = new THREE.SphereGeometry(0.14, 8, 6);
  const headMesh = new THREE.Mesh(headGeo, bodyMat);
  headMesh.position.set(0.35, 0.06, 0);
  bird.add(headMesh);

  // Beak
  const beakGeo = new THREE.ConeGeometry(0.04, 0.12, 5);
  const beak = new THREE.Mesh(beakGeo, beakMat);
  beak.position.set(0.52, 0.06, 0);
  beak.rotation.z = -Math.PI / 2;
  bird.add(beak);

  // Eye
  const eyeGeo = new THREE.SphereGeometry(0.028, 6, 4);
  const eye = new THREE.Mesh(eyeGeo, new THREE.MeshLambertMaterial({ color: 0x111111 }));
  eye.position.set(0.4, 0.12, 0.08);
  bird.add(eye);
  const eyeGeo2 = new THREE.SphereGeometry(0.028, 6, 4);
  const eye2 = new THREE.Mesh(eyeGeo2, new THREE.MeshLambertMaterial({ color: 0x111111 }));
  eye2.position.set(0.4, 0.12, -0.08);
  bird.add(eye2);

  // Wings (using shape geometry for flat wing)
  const wingShape = new THREE.Shape();
  wingShape.moveTo(0, 0);
  wingShape.quadraticCurveTo(0.15, 0.25, 0.55, 0.15);
  wingShape.quadraticCurveTo(0.35, 0.02, 0.1, -0.08);
  wingShape.lineTo(0, 0);
  const wingGeo = new THREE.ShapeGeometry(wingShape);

  // Left wing (upper)
  const wingL = new THREE.Mesh(wingGeo, wingMat);
  wingL.position.set(-0.05, 0.12, 0);
  wingL.name = 'wingL';
  bird.add(wingL);

  // Right wing (lower, mirror)
  const wingR = new THREE.Mesh(wingGeo, wingMat);
  wingR.position.set(-0.05, 0.12, 0);
  wingR.rotation.y = Math.PI;
  wingR.name = 'wingR';
  bird.add(wingR);

  // Tail (fan)
  const tailGeo = new THREE.ConeGeometry(0.08, 0.25, 5);
  const tail = new THREE.Mesh(tailGeo, bodyMat);
  tail.position.set(-0.4, 0, 0);
  tail.rotation.z = Math.PI / 2;
  tail.scale.set(1, 0.5, 2);
  bird.add(tail);

  return bird;
}

const bird1 = createBird(0x4a7ab5, 0x3a6095, 0x8cb8e0); // Blue bird
const bird2 = createBird(0x8b5e3c, 0x6d4528, 0xc49a6c); // Brown bird
scene.add(bird1);
scene.add(bird2);

// === Sun ===
const sunGeo = new THREE.SphereGeometry(0.6, 16, 12);
const sunMat = new THREE.MeshBasicMaterial({ color: 0xffee88 });
const sun = new THREE.Mesh(sunGeo, sunMat);
sun.position.set(6, 5.5, -12);
scene.add(sun);

// Sun glow
const glowGeo = new THREE.SphereGeometry(1.0, 16, 12);
const glowMat = new THREE.MeshBasicMaterial({ color: 0xfff5cc, transparent: true, opacity: 0.3 });
const glow = new THREE.Mesh(glowGeo, glowMat);
glow.position.copy(sun.position);
scene.add(glow);

// === Clouds (simple procedural) ===
function createCloud(x, y, z, scale) {
  const group = new THREE.Group();
  const cloudMat = new THREE.MeshLambertMaterial({ color: 0xf5f5f5 });
  const puffs = [[0, 0, 0, 0.5], [0.4, 0.1, 0, 0.4], [-0.35, 0.05, 0.1, 0.35], [0.15, -0.1, -0.1, 0.3], [-0.1, 0.15, -0.15, 0.3]];
  puffs.forEach(p => {
    const geo = new THREE.SphereGeometry(p[3] * scale, 8, 6);
    const mesh = new THREE.Mesh(geo, cloudMat);
    mesh.position.set(p[0] * scale, p[1] * scale, p[2] * scale);
    group.add(mesh);
  });
  group.position.set(x, y, z);
  return group;
}

scene.add(createCloud(-3, 4.2, -8, 1.0));
scene.add(createCloud(2, 4.6, -10, 0.9));
scene.add(createCloud(6, 4.0, -7, 0.7));
scene.add(createCloud(-6, 3.8, -9, 0.6));

// === Animation ===
const DURATION = 5.0;
const FPS = 24;

function easeInOutCubic(t) {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}

function easeOutQuad(t) {
  return 1 - (1 - t) * (1 - t);
}

function updateBird(bird, t, offsetX, offsetY, phaseShift) {
  // Birds swoop across the sky from left to right
  // Swoop timing: bird enters at t=0.2, exits at t=4.5
  const startT = 0.2 + phaseShift;
  const endT = 4.5 + phaseShift;
  const progress = Math.max(0, Math.min(1, (t - startT) / (endT - startT)));

  if (progress <= 0 || progress >= 1) {
    bird.visible = false;
    return;
  }
  bird.visible = true;

  const eased = easeInOutCubic(progress);

  // Swoop path: enter from left, dip in middle, exit right (kept in frame)
  const x = -3.5 + eased * 7.0 + offsetX;
  // Swoop: start high, dip down in middle, rise again (kept within frame)
  const swoopDip = Math.sin(eased * Math.PI) * 1.1;
  const y = 3.0 - swoopDip + offsetY;
  const z = -1.5 + Math.sin(eased * Math.PI * 0.8) * 0.3 + offsetX * 0.2;

  bird.position.set(x, y, z);

  // Orientation: face direction of travel with banking
  bird.rotation.y = -0.2 + eased * 0.15;
  bird.rotation.z = Math.sin(eased * Math.PI) * -0.2;
  bird.rotation.x = 0.05;

  // Wing flapping - faster during swoop
  const wingSpeed = 10 + Math.sin(eased * Math.PI) * 4;
  const flapAngle = Math.sin(t * wingSpeed) * 0.7;

  const wingL = bird.getObjectByName('wingL');
  const wingR = bird.getObjectByName('wingR');
  if (wingL) wingL.rotation.x = flapAngle;
  if (wingR) wingR.rotation.x = -flapAngle;

  // Scale: slightly larger when closer (swoop dip)
  const scale = 0.9 + Math.sin(eased * Math.PI) * 0.2;
  bird.scale.setScalar(scale);
}

function updateCat(t) {
  // Subtle breathing - body scales slightly
  const breathe = Math.sin(t * 1.8) * 0.015;
  const body = cat.getObjectByName('catBody');
  if (body) {
    body.scale.y = 0.55 + breathe;
  }

  // Head gentle tilt (content, watching birds)
  const head = cat.getObjectByName('catHead');
  if (head) {
    head.rotation.z = Math.sin(t * 0.6) * 0.03;
    head.rotation.y = Math.sin(t * 0.4) * 0.05;
  }

  // Tail slow swish
  const tail = cat.getObjectByName('catTail');
  if (tail) {
    tail.rotation.y = Math.sin(t * 0.7) * 0.08;
    tail.rotation.x = Math.sin(t * 0.5) * 0.03;
  }

  // Ears perk slightly when birds are overhead
  const birdActive = t > 0.3 && t < 4.5;
  if (birdActive) {
    const ear1 = cat.children[13]; // First ear
    const ear2 = cat.children[14]; // Second ear
    if (ear1 && ear1.geometry && ear1.geometry.type === 'ConeGeometry') {
      ear1.rotation.z = -0.25 + Math.sin(t * 3) * 0.03;
    }
    if (ear2 && ear2.geometry && ear2.geometry.type === 'ConeGeometry') {
      ear2.rotation.z = 0.25 + Math.sin(t * 3 + 1) * 0.03;
    }
  }
}

function updateCamera(t) {
  // Camera: gentle slow pan/arc, looking at the cat with garden and sky
  const camX = 0.2 + Math.sin(t * 0.2) * 0.1;
  const camY = 1.5 + Math.sin(t * 0.12) * 0.05;
  const camZ = 4.8;
  camera.position.set(camX, camY, camZ);
  
  // Look at cat area but angled up to include sky for birds
  const lookX = 0 + Math.sin(t * 0.25) * 0.2;
  const lookY = 1.6 + Math.sin(t * 0.15) * 0.08;
  const lookZ = -1.5;
  camera.lookAt(lookX, lookY, lookZ);
}

function updateScene(t) {
  t = Math.max(0, Math.min(t, (124 - 1) / FPS));

  updateCamera(t);
  updateBird(bird1, t, -0.3, 0, 0);
  updateBird(bird2, t, 0.9, 1.0, 0.35);
  updateCat(t);
}

// === Time Control API ===
let paused = true;

function seek(t) {
  updateScene(t);
  renderer.render(scene, camera);
}

function pause() {
  paused = true;
}

function getCameraState() {
  return {
    position: [camera.position.x, camera.position.y, camera.position.z],
    quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w],
    fov: camera.fov
  };
}

window.reconstruction = {
  pause,
  seek,
  getCameraState
};

// Initial render
seek(0);
