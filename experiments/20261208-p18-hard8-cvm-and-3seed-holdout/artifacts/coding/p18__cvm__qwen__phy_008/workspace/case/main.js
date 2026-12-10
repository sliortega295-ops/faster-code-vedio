import * as THREE from '../vendor/three.module.js';

// ---- deterministic canvas / video contract ----
const W = 960, H = 544, FPS = 24, FRAMES = 124;
const DURATION = (FRAMES - 1) / FPS; // 5.125 s max sample time

// ---- renderer ----
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(W, H);
renderer.setPixelRatio(1);
if (THREE.SRGBColorSpace !== undefined) renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);

// ---- scene ----
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x2b323b);

// ---- camera ----
const camera = new THREE.PerspectiveCamera(38, W / H, 0.1, 100);

// ---- lights (deterministic, no shadows for stability) ----
scene.add(new THREE.AmbientLight(0xffffff, 0.55));
const key = new THREE.DirectionalLight(0xffffff, 1.05);
key.position.set(4, 7, 5);
scene.add(key);
const fill = new THREE.DirectionalLight(0xbcd4ff, 0.35);
fill.position.set(-5, 3, -3);
scene.add(fill);
const rimLight = new THREE.PointLight(0xfff2d8, 0.7, 30);
rimLight.position.set(0, 4.5, -6);
scene.add(rimLight);

// ---- ground ----
const ground = new THREE.Mesh(
  new THREE.CircleGeometry(30, 64).rotateX(-Math.PI / 2),
  new THREE.MeshStandardMaterial({ color: 0x3c444e, roughness: 0.95, metalness: 0.0 })
);
scene.add(ground);

// ---- bucket ----
const RB = 1.2;         // outer radius (top)
const RB_BOT = 1.05;    // bottom radius (slight taper)
const HB = 2.0;         // height
const WATER_Y = 1.68;   // water surface height
const bucketMat = new THREE.MeshStandardMaterial({
  color: 0x3a78b5, roughness: 0.45, metalness: 0.0, side: THREE.DoubleSide
});
const wall = new THREE.Mesh(new THREE.CylinderGeometry(RB, RB_BOT, HB, 56, 1, true), bucketMat);
wall.position.y = HB / 2;
scene.add(wall);

const bottom = new THREE.Mesh(
  new THREE.CircleGeometry(RB_BOT, 56).rotateX(-Math.PI / 2),
  new THREE.MeshStandardMaterial({ color: 0x2c5d8f, roughness: 0.6, metalness: 0.0, side: THREE.DoubleSide })
);
bottom.position.y = 0.02;
scene.add(bottom);

const rimTorus = new THREE.Mesh(
  new THREE.TorusGeometry(RB, 0.06, 12, 64).rotateX(Math.PI / 2),
  new THREE.MeshStandardMaterial({ color: 0x2f6aa2, roughness: 0.4, metalness: 0.1 })
);
rimTorus.position.y = HB;
scene.add(rimTorus);

// bucket body contact shadow on the floor
const bucketShadow = new THREE.Mesh(
  new THREE.CircleGeometry(1.75, 48).rotateX(-Math.PI / 2),
  new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.28 })
);
bucketShadow.position.y = 0.006;
scene.add(bucketShadow);

// ---- water ----
const waterMat = new THREE.MeshPhysicalMaterial({
  color: 0x3f9ae6, roughness: 0.08, metalness: 0.0,
  transparent: true, opacity: 0.82, transmission: 0.0
});
const water = new THREE.Mesh(
  new THREE.CircleGeometry(RB * 0.9, 56).rotateX(-Math.PI / 2), waterMat
);
water.position.y = WATER_Y;
scene.add(water);

// gentle highlight sheen on water (a brighter inner disc)
const sheen = new THREE.Mesh(
  new THREE.CircleGeometry(RB * 0.55, 48).rotateX(-Math.PI / 2),
  new THREE.MeshBasicMaterial({ color: 0x6fb6ee, transparent: true, opacity: 0.25 })
);
sheen.position.y = WATER_Y + 0.004;
scene.add(sheen);

// contact ripple ring
const rippleMat = new THREE.MeshBasicMaterial({
  color: 0xbfe4ff, transparent: true, opacity: 0.0, side: THREE.DoubleSide
});
const ripple = new THREE.Mesh(new THREE.TorusGeometry(0.32, 0.018, 8, 64).rotateX(Math.PI / 2), rippleMat);
ripple.position.y = WATER_Y + 0.01;
ripple.visible = false;
scene.add(ripple);

// ---- tennis ball ----
const BR = 0.5;
const ballGroup = new THREE.Group();
const ball = new THREE.Mesh(
  new THREE.SphereGeometry(BR, 48, 32),
  new THREE.MeshStandardMaterial({ color: 0xd3e353, roughness: 0.6, metalness: 0.0 })
);
ballGroup.add(ball);

// stylised seams: two crossed thin rings on the surface
const seamMat = new THREE.MeshStandardMaterial({ color: 0xf5f6ea, roughness: 0.5, metalness: 0.0 });
const seam1 = new THREE.Mesh(new THREE.TorusGeometry(BR, 0.028, 8, 64), seamMat);
seam1.rotation.set(0.35, 0.4, 0);
const seam2 = new THREE.Mesh(new THREE.TorusGeometry(BR, 0.028, 8, 64), seamMat);
seam2.rotation.set(-0.5, -0.6, 0.4);
ballGroup.add(seam1, seam2);
scene.add(ballGroup);

// ball contact shadow projected on the water surface
const ballShadowMat = new THREE.MeshBasicMaterial({
  color: 0x001018, transparent: true, opacity: 0.0
});
const ballShadow = new THREE.Mesh(new THREE.CircleGeometry(0.55, 40).rotateX(-Math.PI / 2), ballShadowMat);
ballShadow.position.y = WATER_Y + 0.008;
scene.add(ballShadow);

// ---- motion constants ----
const TOP_Y = 3.4;
const REST_Y = WATER_Y + BR * 0.6;       // mostly above the surface, clearly floating
const PLACE_START = 0.3;
const PLACE_END = 2.25;
function easeOutCubic(x) { return 1 - Math.pow(1 - x, 3); }

// ---- pure state function of time t (seconds) ----
function update(t) {
  // ball placement
  let ballY;
  if (t < PLACE_START) ballY = TOP_Y;
  else if (t < PLACE_END) {
    const p = (t - PLACE_START) / (PLACE_END - PLACE_START);
    ballY = TOP_Y + (REST_Y - TOP_Y) * easeOutCubic(p);
  } else {
    ballY = REST_Y + 0.016 * Math.sin((t - PLACE_END) * 3.0);
  }
  ballGroup.position.set(0, ballY, 0);
  ballGroup.rotation.y = 0.15 + t * 0.12; // slow, subtle spin

  // ball contact shadow (stronger when closer to water)
  const h = Math.max(0, ballY - REST_Y);
  const span = TOP_Y - REST_Y;
  ballShadowMat.opacity = Math.max(0, 0.5 * (1 - h / span));
  ballShadow.scale.setScalar(1 + h * 0.05);
  ballShadow.position.y = WATER_Y + 0.006 * Math.sin(t * 2.0) + 0.008;

  // ripple on contact
  const rt = t - PLACE_END;
  if (rt > 0) {
    const rp = Math.min(1, rt / 1.4);
    ripple.visible = true;
    ripple.scale.setScalar(0.4 + rp * 1.8);
    rippleMat.opacity = 0.5 * (1 - rp);
  } else {
    ripple.visible = false;
  }

  // gentle water surface bob
  water.position.y = WATER_Y + 0.006 * Math.sin(t * 2.0);
  sheen.position.y = WATER_Y + 0.006 * Math.sin(t * 2.0) + 0.004;
  ripple.position.y = WATER_Y + 0.006 * Math.sin(t * 2.0) + 0.01;

  // camera gentle arc around the bucket
  const n = t / DURATION;
  const ang = 0.55 + 0.9 * n;
  const camR = 5.1, camH = 3.4;
  camera.position.set(Math.sin(ang) * camR, camH, Math.cos(ang) * camR);
  camera.lookAt(0, 1.28, 0);
}

function seek(t) {
  t = Math.max(0, Math.min(t, DURATION));
  update(t);
  camera.updateMatrixWorld();
  renderer.render(scene, camera);
}

window.reconstruction = {
  pause() { /* no auto-playback; fully seek-driven */ },
  seek,
  getCameraState() {
    return {
      position: [camera.position.x, camera.position.y, camera.position.z],
      quaternion: [camera.quaternion.x, camera.quaternion.y, camera.quaternion.z, camera.quaternion.w],
      fov: camera.fov
    };
  }
};

seek(0);
