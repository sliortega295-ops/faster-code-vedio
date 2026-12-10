import * as THREE from '../vendor/three.module.js';

const W = 960, H = 544, FPS = 24, FRAMES = 124;
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x070b16);

const camera = new THREE.PerspectiveCamera(42, W / H, 0.1, 100);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(W, H);
renderer.setPixelRatio(1);
document.body.appendChild(renderer.domElement);

// === Materials ===
const groundMat  = new THREE.MeshLambertMaterial({ color: 0x2a2218 });
const glowMat    = new THREE.MeshBasicMaterial({ color: 0x5a3015, transparent: true, opacity: 0.55 });
const logMat     = new THREE.MeshLambertMaterial({ color: 0x5a4025, emissive: 0x221100, emissiveIntensity: 0.3 });
const fireMat    = new THREE.MeshBasicMaterial({ color: 0xff6600 });
const fireMat2   = new THREE.MeshBasicMaterial({ color: 0xffaa33 });
const fireMat3   = new THREE.MeshBasicMaterial({ color: 0xffff66 });
const chairMat   = new THREE.MeshLambertMaterial({ color: 0x8a5530 });
const bodyMat1   = new THREE.MeshLambertMaterial({ color: 0x4488cc });
const bodyMat2   = new THREE.MeshLambertMaterial({ color: 0xcc4444 });
const bodyMat3   = new THREE.MeshLambertMaterial({ color: 0x44bb77 });
const headMat    = new THREE.MeshLambertMaterial({ color: 0xd4a878 });
const stickMat   = new THREE.MeshLambertMaterial({ color: 0x9a7540 });
const marshMat   = new THREE.MeshLambertMaterial({ color: 0xfff8ee, emissive: 0x663300, emissiveIntensity: 0.8 });
const rockMat    = new THREE.MeshLambertMaterial({ color: 0x686868 });
const treeMat    = new THREE.MeshLambertMaterial({ color: 0x0c1a0c });
const trunkMat   = new THREE.MeshLambertMaterial({ color: 0x1a1208 });
const hatMat     = new THREE.MeshLambertMaterial({ color: 0x2a2a2a });

// === Ground ===
const ground = new THREE.Mesh(new THREE.CircleGeometry(5, 48), groundMat);
ground.rotation.x = -Math.PI / 2;
ground.position.y = -0.01;
scene.add(ground);

// Warm glow ring on ground near fire
const glowRing = new THREE.Mesh(new THREE.RingGeometry(0.5, 1.8, 32), glowMat);
glowRing.rotation.x = -Math.PI / 2;
glowRing.position.y = 0.01;
scene.add(glowRing);

// === Campfire ===
const fireGrp = new THREE.Group();
for (let i = 0; i < 6; i++) {
  const a = (i / 6) * Math.PI;
  const log = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.09, 1.1, 8), logMat);
  log.rotation.z = Math.PI / 2;
  log.rotation.y = a;
  log.position.y = 0.12;
  fireGrp.add(log);
}
// Inner cross logs
for (let i = 0; i < 2; i++) {
  const a = (i / 2) * Math.PI;
  const log = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.07, 0.7, 8), logMat);
  log.rotation.z = Math.PI / 2;
  log.rotation.y = a + 0.3;
  log.position.y = 0.2;
  fireGrp.add(log);
}
// Rock ring
for (let i = 0; i < 14; i++) {
  const a = (i / 14) * Math.PI * 2;
  const r = 0.08 + (i % 3) * 0.03;
  const rock = new THREE.Mesh(new THREE.DodecahedronGeometry(r, 0), rockMat);
  rock.position.set(Math.cos(a) * 0.6, r * 0.5, Math.sin(a) * 0.6);
  rock.rotation.set(a * 1.2, a * 0.8, i * 0.5);
  fireGrp.add(rock);
}
scene.add(fireGrp);

// === Flames ===
const flames = [];
const fCfg = [
  { x:0.00, z:0.00, s:1.05, mat:fireMat,  sp:3.0, ph:0.0 },
  { x:0.20, z:0.12, s:0.75, mat:fireMat2, sp:4.0, ph:1.2 },
  { x:-0.16, z:-0.10, s:0.70, mat:fireMat2, sp:3.5, ph:2.5 },
  { x:0.08, z:-0.18, s:0.55, mat:fireMat3, sp:5.0, ph:0.7 },
  { x:-0.12, z:0.15, s:0.58, mat:fireMat3, sp:4.5, ph:3.2 },
  { x:0.00, z:0.05, s:0.85, mat:fireMat,  sp:3.7, ph:1.8 },
  { x:0.14, z:-0.06, s:0.48, mat:fireMat3, sp:5.5, ph:4.0 },
  { x:-0.06, z:0.14, s:0.44, mat:fireMat2, sp:4.8, ph:5.0 },
  { x:0.04, z:0.10, s:0.60, mat:fireMat3, sp:5.2, ph:2.8 },
];
for (const c of fCfg) {
  const m = new THREE.Mesh(new THREE.ConeGeometry(0.26*c.s, 1.1*c.s, 6), c.mat);
  m.position.set(c.x, 0.5*c.s, c.z);
  m.userData = c;
  scene.add(m);
  flames.push(m);
}

// Fire lights
const fl1 = new THREE.PointLight(0xff6622, 4.5, 16, 1.2); fl1.position.set(0,1.0,0); scene.add(fl1);
const fl2 = new THREE.PointLight(0xffaa44, 2.0, 10, 1.5); fl2.position.set(0,0.4,0); scene.add(fl2);
const fl3 = new THREE.PointLight(0xff3300, 1.0, 8, 2);    fl3.position.set(0,1.4,0); scene.add(fl3);

// === Chairs ===
function mkChair(x, z, ry) {
  const g = new THREE.Group();
  const seat = new THREE.Mesh(new THREE.BoxGeometry(1.0, 0.09, 1.0), chairMat);
  seat.position.y = 0.55; g.add(seat);
  const back = new THREE.Mesh(new THREE.BoxGeometry(1.0, 0.8, 0.09), chairMat);
  back.position.set(0, 0.95, -0.46); g.add(back);
  for (const sy of [0.72, 0.95, 1.18]) {
    const sl = new THREE.Mesh(new THREE.BoxGeometry(0.8, 0.07, 0.03), chairMat);
    sl.position.set(0, sy, -0.46); g.add(sl);
  }
  for (const [lx,lz] of [[-0.42,-0.42],[0.42,-0.42],[-0.42,0.42],[0.42,0.42]]) {
    const lg = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.55, 0.08), chairMat);
    lg.position.set(lx, 0.275, lz); g.add(lg);
  }
  for (const ax of [-0.46, 0.46]) {
    const arm = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.07, 0.65), chairMat);
    arm.position.set(ax, 0.8, -0.05); g.add(arm);
    const ap = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.25, 0.06), chairMat);
    ap.position.set(ax, 0.67, 0.22); g.add(ap);
  }
  g.position.set(x, 0, z); g.rotation.y = ry;
  scene.add(g); return g;
}
mkChair(-2.4, 0, Math.PI/2);
mkChair(2.4, 0, -Math.PI/2);

// === People ===
function mkPerson(x, z, ry, bMat, seated) {
  const g = new THREE.Group();
  const by = seated ? 0.55 : 0.2;
  const sc = 1.15; // scale up for visibility

  // Torso
  const torso = new THREE.Mesh(new THREE.BoxGeometry(0.55*sc, 0.6*sc, 0.32*sc), bMat);
  torso.position.y = by + 0.3*sc; g.add(torso);

  // Head
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.2*sc, 14, 12), headMat);
  head.position.y = by + 0.78*sc; g.add(head);

  // Hat
  const hat = new THREE.Mesh(new THREE.CylinderGeometry(0.22*sc, 0.24*sc, 0.09*sc, 12), hatMat);
  hat.position.y = by + 0.9*sc; g.add(hat);

  // Seated legs
  for (const lx of [-0.16*sc, 0.16*sc]) {
    const th = new THREE.Mesh(new THREE.BoxGeometry(0.15*sc, 0.15*sc, 0.38*sc), bMat);
    th.position.set(lx, by - 0.05, 0.2*sc); g.add(th);
    const sh = new THREE.Mesh(new THREE.BoxGeometry(0.13*sc, 0.32*sc, 0.13*sc), bMat);
    sh.position.set(lx, by - 0.28, 0.34*sc); g.add(sh);
  }

  // Arms reaching forward
  const aGeo = new THREE.CylinderGeometry(0.05*sc, 0.05*sc, 0.55*sc, 6);
  const aL = new THREE.Mesh(aGeo, bMat);
  aL.position.set(-0.35*sc, by + 0.38*sc, 0.22*sc);
  aL.rotation.x = -0.65; aL.rotation.z = 0.45;
  g.add(aL);
  const aR = new THREE.Mesh(aGeo, bMat);
  aR.position.set(0.35*sc, by + 0.38*sc, 0.22*sc);
  aR.rotation.x = -0.65; aR.rotation.z = -0.45;
  g.add(aR);

  // Hands
  const hGeo = new THREE.SphereGeometry(0.055*sc, 8, 6);
  const hL = new THREE.Mesh(hGeo, headMat); hL.position.set(-0.35*sc, by + 0.55*sc, 0.48*sc); g.add(hL);
  const hR = new THREE.Mesh(hGeo, headMat); hR.position.set(0.35*sc, by + 0.55*sc, 0.48*sc); g.add(hR);

  // Stick (longer, thicker, more visible)
  const st = new THREE.Mesh(new THREE.CylinderGeometry(0.035*sc, 0.035*sc, 1.0*sc, 6), stickMat);
  st.position.set(0.35*sc, by + 0.48*sc, 0.72*sc);
  st.rotation.x = -1.2;
  g.add(st);

  // Marshmallow (bigger, glowing slightly)
  const mm = new THREE.Mesh(new THREE.BoxGeometry(0.18*sc, 0.28*sc, 0.18*sc), marshMat);
  mm.position.set(0.35*sc, by + 0.82*sc, 1.15*sc);
  g.add(mm);
  g.userData.marsh = mm;
  g.userData.stick = st;

  g.position.set(x, 0, z); g.rotation.y = ry;
  scene.add(g); return g;
}

const p1 = mkPerson(-2.4, 0, Math.PI/2, bodyMat1, true);
const p2 = mkPerson(2.4, 0, -Math.PI/2, bodyMat2, true);

// Log for p3
const lSeat = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 1.6, 10), logMat);
lSeat.rotation.z = Math.PI/2; lSeat.position.set(0.3, 0.22, -2.2); scene.add(lSeat);
const p3 = mkPerson(0.3, -2.2, 0, bodyMat3, false);

// === Ambient + Moon ===
scene.add(new THREE.AmbientLight(0x1a1a30, 1.8));
const moonL = new THREE.DirectionalLight(0x445577, 0.5);
moonL.position.set(5, 10, -3); scene.add(moonL);

// === Stars ===
const sG = new THREE.BufferGeometry();
const sP = [];
for (let i = 0; i < 350; i++) {
  const th = (i * 2.399963) % (Math.PI*2);
  const ph = Math.acos(1 - (i+0.5)/350 * 2.0);
  const r = 28 + (i%10)*1.2;
  sP.push(r*Math.sin(ph)*Math.cos(th), Math.abs(r*Math.cos(ph))+4, r*Math.sin(ph)*Math.sin(th));
}
sG.setAttribute('position', new THREE.Float32BufferAttribute(sP,3));
scene.add(new THREE.Points(sG, new THREE.PointsMaterial({color:0xbbbbdd, size:0.07, sizeAttenuation:true})));

// === Trees (background silhouettes) ===
function mkTree(x, z, h) {
  const g = new THREE.Group();
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.18,0.25,h*0.35,6), trunkMat);
  trunk.position.y = h*0.175; g.add(trunk);
  for (let i = 0; i < 3; i++) {
    const r = h*0.32*(1-i*0.22);
    const cone = new THREE.Mesh(new THREE.ConeGeometry(r, h*0.32, 7), treeMat);
    cone.position.y = h*0.32 + i*h*0.18; g.add(cone);
  }
  g.position.set(x,0,z); scene.add(g);
}
mkTree(-5.5,-5.5,5.5);
mkTree(5,-6.5,6.5);
mkTree(-4.5,5.5,5);
mkTree(6,4.5,6);
mkTree(-0.5,-8,7.5);
mkTree(7,-2,4.5);
mkTree(-7,-1,5);

// === Camera ===
function getCamPos(t) {
  const ang = 0.18 + t*(-0.10);
  const rad = 6.2 - t*0.5;
  const hgt = 2.4 + Math.sin(t*0.5)*0.1;
  return new THREE.Vector3(Math.sin(ang)*rad, hgt, Math.cos(ang)*rad);
}

// === Pure update(t) ===
function update(t) {
  camera.position.copy(getCamPos(t));
  camera.lookAt(0, 0.6, 0);

  // Flames
  for (const f of flames) {
    const c = f.userData;
    const fl = Math.sin(t*c.sp+c.ph)*0.2 + Math.sin(t*c.sp*2.5+c.ph*1.6)*0.1;
    const sy = (0.92+fl)*c.s;
    const sxz = (1.0+fl*0.2)*c.s;
    f.scale.set(sxz, sy/1.0, sxz);
    f.position.y = 0.35+(sy-1.0)*0.3;
    f.rotation.y = t*c.sp*0.35+c.ph;
  }

  // Fire light flicker
  fl1.intensity = 3.5+Math.sin(t*7.1)*0.6+Math.sin(t*11.3+1.2)*0.3;
  fl2.intensity = 1.5+Math.sin(t*9.0+0.5)*0.2;
  fl3.intensity = 0.8+Math.sin(t*12.5+2.1)*0.2;

  // Glow ring pulse
  glowMat.opacity = 0.5+Math.sin(t*5.0)*0.15;

  // People subtle sway
  p1.rotation.y = Math.PI/2 + Math.sin(t*1.3)*0.05;
  p2.rotation.y = -Math.PI/2 + Math.sin(t*1.3+2.0)*0.05;
  p3.rotation.y = Math.sin(t*1.3+4.0)*0.05;

  // Head tilt toward fire
  p1.children[1].position.y = 0.55+0.78*1.15 + Math.sin(t*0.8)*0.01;
  p2.children[1].position.y = 0.55+0.78*1.15 + Math.sin(t*0.8+1)*0.01;
  p3.children[1].position.y = 0.2+0.78*1.15 + Math.sin(t*0.8+2)*0.01;

  // Marshmallow spin
  p1.userData.marsh.rotation.y = t*2.5;
  p2.userData.marsh.rotation.y = t*2.5+1.2;
  p3.userData.marsh.rotation.y = t*2.5+2.4;

  // Stick bob
  p1.userData.stick.rotation.x = -1.25+Math.sin(t*1.6)*0.07;
  p2.userData.stick.rotation.x = -1.25+Math.sin(t*1.6+1.0)*0.07;
  p3.userData.stick.rotation.x = -1.25+Math.sin(t*1.6+2.0)*0.07;
}

// === API ===
window.reconstruction = {
  pause(){},
  seek(t){ update(t); renderer.render(scene,camera); },
  getCameraState(){
    return {
      position:[camera.position.x,camera.position.y,camera.position.z],
      quaternion:[camera.quaternion.x,camera.quaternion.y,camera.quaternion.z,camera.quaternion.w],
      fov:camera.fov
    };
  }
};

update(0);
renderer.render(scene,camera);
