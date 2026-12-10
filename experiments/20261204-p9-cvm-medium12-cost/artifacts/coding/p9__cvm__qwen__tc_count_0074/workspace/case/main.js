import * as THREE from '../vendor/three.module.js';

const FPS = 24;
const DURATION = 124 / FPS;
const WIDTH = 960;
const HEIGHT = 544;

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
renderer.setSize(WIDTH, HEIGHT);
renderer.setPixelRatio(1);
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();

// Sky dome
const skyGeo = new THREE.SphereGeometry(500, 32, 32);
const skyMat = new THREE.ShaderMaterial({
  side: THREE.BackSide,
  uniforms: {
    topColor: { value: new THREE.Color(0x0d47a1) },
    midColor: { value: new THREE.Color(0x42a5f5) },
    botColor: { value: new THREE.Color(0xb3e5fc) }
  },
  vertexShader: `
    varying vec3 vWorldPos;
    void main() {
      vWorldPos = (modelMatrix * vec4(position, 1.0)).xyz;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: `
    uniform vec3 topColor;
    uniform vec3 midColor;
    uniform vec3 botColor;
    varying vec3 vWorldPos;
    void main() {
      float h = normalize(vWorldPos).y;
      vec3 col = h > 0.0 ? mix(midColor, topColor, h) : mix(midColor, botColor, -h);
      gl_FragColor = vec4(col, 1.0);
    }
  `
});
scene.add(new THREE.Mesh(skyGeo, skyMat));

// Lights - slightly brighter ambient for better legibility
scene.add(new THREE.AmbientLight(0xffffff, 0.6));
const sun = new THREE.DirectionalLight(0xfff8e1, 1.3);
sun.position.set(20, 50, 30);
scene.add(sun);
const fill = new THREE.DirectionalLight(0xb3e5fc, 0.35);
fill.position.set(0, -20, 10);
scene.add(fill);

// Clouds
function createCloud(x, y, z, s) {
  const g = new THREE.Group();
  const m = new THREE.MeshLambertMaterial({ color: 0xffffff, transparent: true, opacity: 0.8 });
  const puffs = [[0,0,0,1],[1.1,0.25,0,0.7],[-1.1,0.15,0.2,0.8],[0.4,0.5,-0.2,0.65],[-0.4,0.4,0.15,0.7],[0.8,-0.1,0.35,0.55]];
  for (const [px,py,pz,ps] of puffs) {
    const geo = new THREE.SphereGeometry(ps*s, 12, 10);
    const mesh = new THREE.Mesh(geo, m);
    mesh.position.set(px*s, py*s, pz*s);
    g.add(mesh);
  }
  g.position.set(x,y,z);
  return g;
}

// Clouds in the background, avoiding the main flight corridor (y=5 to y=18, x=-25 to x=28)
const cloudPos = [
  [-35, 1, -45, 3.0], [25, 5, -60, 3.5], [-18, 22, -65, 3.5],
  [35, 2, -40, 2.8], [-40, 12, -55, 3.2], [15, 25, -75, 4.0],
  [38, 19, -60, 3.0], [-28, 26, -65, 3.5], [20, 23, -55, 2.8],
  [-38, 21, -50, 3.0], [10, 29, -70, 3.2], [-12, 3, -35, 2.5],
  [30, 26, -58, 3.0], [-22, 8, -42, 2.5], [4, 23, -62, 3.0],
  [-38, 6, -40, 2.8], [38, 13, -48, 2.8], [-8, 27, -55, 2.8],
  [18, 28, -50, 2.5], [-30, 24, -55, 2.8]
];
for (const [x,y,z,s] of cloudPos) scene.add(createCloud(x,y,z,s));

// Airplane builder
function createAirplane(bodyColor, wingColor, scale) {
  const g = new THREE.Group();
  const bm = new THREE.MeshLambertMaterial({ color: bodyColor });
  const wm = new THREE.MeshLambertMaterial({ color: wingColor });
  const dm = new THREE.MeshLambertMaterial({ color: 0x1a1a1a });
  const winm = new THREE.MeshLambertMaterial({ color: 0x81d4fa });

  // Fuselage
  const fg = new THREE.CylinderGeometry(0.35*scale, 0.4*scale, 3.5*scale, 14);
  fg.rotateZ(Math.PI/2);
  g.add(new THREE.Mesh(fg, bm));

  // Nose
  const ng = new THREE.ConeGeometry(0.4*scale, 1.0*scale, 14);
  ng.rotateZ(-Math.PI/2);
  const n = new THREE.Mesh(ng, bm); n.position.x = 2.25*scale; g.add(n);

  // Tail cone
  const tg = new THREE.ConeGeometry(0.35*scale, 0.8*scale, 14);
  tg.rotateZ(Math.PI/2);
  const tc = new THREE.Mesh(tg, bm); tc.position.x = -2.15*scale; g.add(tc);

  // Main wings
  const wg = new THREE.BoxGeometry(1.4*scale, 0.08*scale, 5.5*scale);
  const w = new THREE.Mesh(wg, wm); w.position.set(0.4*scale, 0, 0); g.add(w);

  // Horizontal stabilizer
  const hsg = new THREE.BoxGeometry(0.8*scale, 0.06*scale, 2.5*scale);
  const hs = new THREE.Mesh(hsg, wm); hs.position.set(-1.8*scale, 0, 0); g.add(hs);

  // Vertical stabilizer
  const vsg = new THREE.BoxGeometry(0.8*scale, 1.4*scale, 0.08*scale);
  const vs = new THREE.Mesh(vsg, wm); vs.position.set(-1.8*scale, 0.7*scale, 0); g.add(vs);

  // Windows
  const wng = new THREE.BoxGeometry(2.0*scale, 0.12*scale, 0.38*scale);
  const wn = new THREE.Mesh(wng, winm); wn.position.set(0.3*scale, 0.2*scale, 0); g.add(wn);

  // Nacelles
  const ngg = new THREE.CylinderGeometry(0.15*scale, 0.15*scale, 0.8*scale, 8);
  ngg.rotateZ(Math.PI/2);
  const n1 = new THREE.Mesh(ngg, dm); n1.position.set(0.5*scale, -0.2*scale, 1.5*scale); g.add(n1);
  const n2 = new THREE.Mesh(ngg, dm); n2.position.set(0.5*scale, -0.2*scale, -1.5*scale); g.add(n2);

  // Propeller
  const pg = new THREE.Group();
  const bg = new THREE.BoxGeometry(0.06*scale, 1.8*scale, 0.2*scale);
  pg.add(new THREE.Mesh(bg, dm));
  const b2 = new THREE.Mesh(bg, dm); b2.rotation.x = Math.PI/2; pg.add(b2);
  pg.position.x = 2.9*scale;
  g.add(pg);
  g.userData.propeller = pg;

  return g;
}

// Three planes
const p1 = createAirplane(0xd32f2f, 0xffffff, 3.0);
const p2 = createAirplane(0x1565c0, 0xeceff1, 3.0);
const p3 = createAirplane(0x2e7d32, 0xe8f5e9, 3.0);
scene.add(p1, p2, p3);

const camera = new THREE.PerspectiveCamera(55, WIDTH/HEIGHT, 0.1, 1000);

// Flight paths: raised red plane, staggered timing
const configs = [
  { plane: p1, sx: -24, ex: 26, sy: 6, ey: 7, sz: 0, ez: 0, tOff: 0.0 },
  { plane: p2, sx: -26, ex: 30, sy: 11, ey: 12, sz: -12, ez: -10, tOff: 0.12 },
  { plane: p3, sx: -22, ex: 26, sy: 17, ey: 18, sz: -22, ez: -20, tOff: 0.22 }
];

function easeInOut(t) { return t*t*(3-2*t); }

function updateScene(t) {
  const rawProg = t / DURATION;

  for (const c of configs) {
    const shifted = (rawProg - c.tOff) / (1.0 - c.tOff);
    const ep = easeInOut(Math.min(1, Math.max(0, shifted)));
    c.plane.position.set(
      c.sx + (c.ex - c.sx) * ep,
      c.sy + (c.ey - c.sy) * ep,
      c.sz + (c.ez - c.sz) * ep
    );
    c.plane.rotation.z = Math.sin(ep * Math.PI) * 0.06;
    c.plane.rotation.x = Math.cos(ep * Math.PI * 2) * 0.02;
    const prop = c.plane.userData.propeller;
    if (prop) prop.rotation.x = t * 50;
  }

  // Camera centered on the sky (midpoint of y=6 and y=18 is y=12)
  camera.position.set(
    Math.sin(rawProg * Math.PI) * 1.0,
    12,
    30
  );
  camera.lookAt(0, 12, 0);
}

updateScene(0);
renderer.render(scene, camera);

window.reconstruction = {
  paused: false,
  pause() { this.paused = true; },
  seek(seconds) {
    const t = Math.max(0, Math.min(DURATION, seconds));
    updateScene(t);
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
