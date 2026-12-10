import * as THREE from '../vendor/three.module.js';

// ── Canvas & Renderer ─────────────────────────────────────────────────────────
const canvas = document.createElement('canvas');
canvas.width = 960; canvas.height = 544;
document.body.appendChild(canvas);
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(1);
renderer.setSize(960, 544);

// ── Scene ─────────────────────────────────────────────────────────────────────
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x8cc8f0);

// ── Camera ────────────────────────────────────────────────────────────────────
const camera = new THREE.PerspectiveCamera(35, 960 / 544, 0.1, 100);

// ── Lights ────────────────────────────────────────────────────────────────────
scene.add(new THREE.AmbientLight(0xffffff, 0.6));
const sun = new THREE.DirectionalLight(0xfff4dc, 0.9);
sun.position.set(5, 14, 10);
scene.add(sun);
const fill = new THREE.DirectionalLight(0xc0d8ff, 0.3);
fill.position.set(-6, 8, -4);
scene.add(fill);

// ── Ground ────────────────────────────────────────────────────────────────────
const ground = new THREE.Mesh(
    new THREE.BoxGeometry(30, 0.5, 22),
    new THREE.MeshLambertMaterial({ color: 0x5a9e38 })
);
ground.position.set(0, -0.25, 0);
scene.add(ground);

// ── Sidewalks ─────────────────────────────────────────────────────────────────
const sideMat = new THREE.MeshLambertMaterial({ color: 0xc0bcb0 });
const sideFront = new THREE.Mesh(new THREE.BoxGeometry(30, 0.08, 2.2), sideMat);
sideFront.position.set(0, 0.04, 3.2);
scene.add(sideFront);
const sideBack = new THREE.Mesh(new THREE.BoxGeometry(30, 0.08, 2.2), sideMat);
sideBack.position.set(0, 0.04, -3.2);
scene.add(sideBack);

// ── Road ──────────────────────────────────────────────────────────────────────
const road = new THREE.Mesh(
    new THREE.BoxGeometry(30, 0.1, 3.6),
    new THREE.MeshLambertMaterial({ color: 0x303030 })
);
road.position.set(0, 0.05, 0);
scene.add(road);

// Dashed centre line
const dashMat = new THREE.MeshBasicMaterial({ color: 0xeeeeee });
for (let x = -13; x <= 13; x += 2.2) {
    const dash = new THREE.Mesh(new THREE.BoxGeometry(1.0, 0.012, 0.16), dashMat);
    dash.position.set(x, 0.11, 0);
    scene.add(dash);
}

// ── Building helper ───────────────────────────────────────────────────────────
function makeBuilding(x, z, w, h, d, color, roofColor) {
    const g = new THREE.Group();
    const body = new THREE.Mesh(
        new THREE.BoxGeometry(w, h, d),
        new THREE.MeshLambertMaterial({ color })
    );
    body.position.y = h / 2;
    g.add(body);
    const roof = new THREE.Mesh(
        new THREE.BoxGeometry(w + 0.2, 0.25, d + 0.2),
        new THREE.MeshLambertMaterial({ color: roofColor })
    );
    roof.position.y = h + 0.125;
    g.add(roof);
    const winMat = new THREE.MeshBasicMaterial({ color: 0x66bbee });
    const rows = Math.max(1, Math.floor((h - 0.6) / 0.85));
    const cols = Math.max(1, Math.floor((w - 0.6) / 0.65));
    for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
            const win = new THREE.Mesh(new THREE.PlaneGeometry(0.34, 0.4), winMat);
            const wx = cols > 1 ? -w / 2 + 0.45 + c * (w - 0.9) / (cols - 1) : 0;
            const wy = 0.5 + r * 0.82;
            win.position.set(wx, wy, d / 2 + 0.015);
            g.add(win);
        }
    }
    const door = new THREE.Mesh(
        new THREE.PlaneGeometry(0.52, 0.78),
        new THREE.MeshBasicMaterial({ color: 0x3d2e1e })
    );
    door.position.set(0, 0.39, d / 2 + 0.015);
    g.add(door);
    g.position.set(x, 0, z);
    return g;
}

// Buildings behind the road
scene.add(makeBuilding(-11,  -4.2, 1.5, 1.8, 1.5, 0xaabbcc, 0x5a6b7c));
scene.add(makeBuilding(-8,   -4.5, 2.8, 2.8, 2.2, 0xd4724e, 0x7a3020));
scene.add(makeBuilding(-4.5, -4.0, 1.8, 4.2, 1.6, 0x6b8c9e, 0x2e4a5a));
scene.add(makeBuilding(-1,   -4.5, 3.2, 2.2, 2.4, 0xc9a84c, 0x6a5520));
scene.add(makeBuilding(  2.5, -4.0, 2.0, 5.0, 1.8, 0x8b6b9f, 0x4a3060));
scene.add(makeBuilding(  6,   -4.5, 2.4, 3.2, 2.0, 0x4a9e6a, 0x2a5e3a));
scene.add(makeBuilding(  9.5, -4.0, 2.8, 2.4, 2.2, 0xb07858, 0x6a3828));
scene.add(makeBuilding( 12,   -4.5, 1.4, 2.0, 1.4, 0xcc9977, 0x7a5533));

// ── Tree helper ───────────────────────────────────────────────────────────────
function makeTree(x, z, s = 1) {
    const g = new THREE.Group();
    const trunk = new THREE.Mesh(
        new THREE.CylinderGeometry(0.1 * s, 0.15 * s, 0.6 * s, 8),
        new THREE.MeshLambertMaterial({ color: 0x5c3a1e })
    );
    trunk.position.y = 0.3 * s;
    g.add(trunk);
    const c1 = new THREE.Mesh(
        new THREE.ConeGeometry(0.6 * s, 0.9 * s, 8),
        new THREE.MeshLambertMaterial({ color: 0x2a7035 })
    );
    c1.position.y = 1.05 * s;
    g.add(c1);
    const c2 = new THREE.Mesh(
        new THREE.ConeGeometry(0.42 * s, 0.7 * s, 8),
        new THREE.MeshLambertMaterial({ color: 0x3a9045 })
    );
    c2.position.y = 1.5 * s;
    g.add(c2);
    g.position.set(x, 0, z);
    return g;
}

// Trees between buildings (behind road)
scene.add(makeTree(-9.8, -1.8, 1.2));
scene.add(makeTree(-6.5, -2.2, 1.0));
scene.add(makeTree(-3,  -1.5, 1.1));
scene.add(makeTree( 0.5, -2.5, 0.95));
scene.add(makeTree( 4.5, -1.8, 1.2));
scene.add(makeTree( 8,  -2.2, 1.05));
// Front trees (positive z) – closer to road for visible depth
scene.add(makeTree(-9,   4.2, 0.95));
scene.add(makeTree(  0,   4.8, 1.1));
scene.add(makeTree(  9,   4.2, 1.0));

// ── Sidewalk bushes (small rounded hedges) ──────────────────────────────────
const bushMat = new THREE.MeshLambertMaterial({ color: 0x3d7a2a });
for (const bx of [-6, -2, 3, 7]) {
    const bush = new THREE.Mesh(
        new THREE.SphereGeometry(0.32, 10, 8),
        bushMat
    );
    bush.scale.y = 0.7;
    bush.position.set(bx, 0.2, 3.9);
    scene.add(bush);
}

// ── Building antenna (tall purple building) ─────────────────────────────────
{
    const ant = new THREE.Mesh(
        new THREE.CylinderGeometry(0.02, 0.03, 1.2, 6),
        new THREE.MeshLambertMaterial({ color: 0x444444 })
    );
    ant.position.set(2.5, 5.6, -4.0);
    scene.add(ant);
}

// ── Street lamps (fewer, smaller) ────────────────────────────────────────────
function makeLamp(x) {
    const g = new THREE.Group();
    const pole = new THREE.Mesh(
        new THREE.CylinderGeometry(0.035, 0.045, 2.0, 6),
        new THREE.MeshLambertMaterial({ color: 0x3a3a3a })
    );
    pole.position.y = 1.0;
    g.add(pole);
    const head = new THREE.Mesh(
        new THREE.SphereGeometry(0.1, 8, 8),
        new THREE.MeshBasicMaterial({ color: 0xffeebb })
    );
    head.position.y = 2.05;
    g.add(head);
    g.position.set(x, 0, 4.4);
    return g;
}
for (let lx = -9; lx <= 9; lx += 9) scene.add(makeLamp(lx));

// ── Car (significantly larger, toy proportion) ───────────────────────────────
function makeCar() {
    const g = new THREE.Group();
    // Main body
    const body = new THREE.Mesh(
        new THREE.BoxGeometry(2.8, 0.65, 1.3),
        new THREE.MeshLambertMaterial({ color: 0xdd2020 })
    );
    body.position.y = 0.58;
    g.add(body);
    // Hood (front bump)
    const hood = new THREE.Mesh(
        new THREE.BoxGeometry(0.75, 0.22, 1.15),
        new THREE.MeshLambertMaterial({ color: 0xbb1818 })
    );
    hood.position.set(0.95, 1.0, 0);
    g.add(hood);
    // Cabin
    const cabin = new THREE.Mesh(
        new THREE.BoxGeometry(1.5, 0.55, 1.1),
        new THREE.MeshLambertMaterial({ color: 0xaa1515 })
    );
    cabin.position.set(-0.2, 1.18, 0);
    g.add(cabin);
    // Windshield (front)
    const ws = new THREE.Mesh(
        new THREE.PlaneGeometry(0.9, 0.42),
        new THREE.MeshLambertMaterial({ color: 0x99ddff })
    );
    ws.position.set(0.58, 1.18, 0.56);
    g.add(ws);
    // Rear window
    const rw = new THREE.Mesh(
        new THREE.PlaneGeometry(0.8, 0.38),
        new THREE.MeshLambertMaterial({ color: 0x88ccee })
    );
    rw.position.set(-0.98, 1.18, 0.56);
    rw.rotation.y = Math.PI;
    g.add(rw);
    // Side windows
    const swMat = new THREE.MeshLambertMaterial({ color: 0x88ccee });
    const sw1 = new THREE.Mesh(new THREE.PlaneGeometry(0.65, 0.35), swMat);
    sw1.position.set(-0.2, 1.18, 0.56);
    g.add(sw1);
    const sw2 = new THREE.Mesh(new THREE.PlaneGeometry(0.65, 0.35), swMat);
    sw2.position.set(-0.2, 1.18, -0.56);
    sw2.rotation.y = Math.PI;
    g.add(sw2);
    // Wheels
    const wGeo = new THREE.CylinderGeometry(0.28, 0.28, 0.14, 14);
    const wMat = new THREE.MeshLambertMaterial({ color: 0x181818 });
    const hubMat = new THREE.MeshBasicMaterial({ color: 0x999999 });
    const hubGeo = new THREE.CylinderGeometry(0.1, 0.1, 0.15, 8);
    const wheelData = [
        [-0.88, 0.28,  0.62],
        [-0.88, 0.28, -0.62],
        [ 0.88, 0.28,  0.62],
        [ 0.88, 0.28, -0.62],
    ];
    const wheels = [];
    for (const [wx, wy, wz] of wheelData) {
        const wg = new THREE.Group();
        const tire = new THREE.Mesh(wGeo, wMat);
        tire.rotation.x = Math.PI / 2;
        wg.add(tire);
        const hub = new THREE.Mesh(hubGeo, hubMat);
        hub.rotation.x = Math.PI / 2;
        wg.add(hub);
        wg.position.set(wx, wy, wz);
        g.add(wg);
        wheels.push(wg);
    }
    // Headlights
    const hlGeo = new THREE.SphereGeometry(0.09, 8, 8);
    const hlMat = new THREE.MeshBasicMaterial({ color: 0xffffaa });
    const hl1 = new THREE.Mesh(hlGeo, hlMat); hl1.position.set(1.42, 0.6, 0.32); g.add(hl1);
    const hl2 = new THREE.Mesh(hlGeo, hlMat); hl2.position.set(1.42, 0.6, -0.32); g.add(hl2);
    // Taillights
    const tlMat = new THREE.MeshBasicMaterial({ color: 0xff2222 });
    const tl1 = new THREE.Mesh(hlGeo, tlMat); tl1.position.set(-1.42, 0.6, 0.32); g.add(tl1);
    const tl2 = new THREE.Mesh(hlGeo, tlMat); tl2.position.set(-1.42, 0.6, -0.32); g.add(tl2);
    g.userData.wheels = wheels;
    return g;
}

const car = makeCar();
scene.add(car);

// ── Deterministic seek ────────────────────────────────────────────────────────
const DURATION = 5.0;
const X_START = -12;
const X_END   =  12;
const CAR_Z   =  0.6;

function applyState(t) {
    t = Math.max(0, Math.min(DURATION, t));
    const p = t / DURATION;

    // Car position
    const carX = X_START + p * (X_END - X_START);
    const bounce = Math.sin(p * Math.PI * 12) * 0.02;
    car.position.set(carX, bounce, CAR_Z);

    // Wheel spin
    const travelled = p * (X_END - X_START);
    const spinAngle = travelled / 0.28;
    for (const wg of car.userData.wheels) {
        wg.rotation.y = spinAngle;
    }

    // Camera: gentle pan following car, closer and lower for diorama feel
    const camX = carX * 0.18;
    camera.position.set(camX, 6.5, 12.5);
    camera.lookAt(camX * 0.5, 1.0, 0);
}

function doRender() {
    renderer.render(scene, camera);
}

window.reconstruction = {
    pause() {},
    seek(t) {
        applyState(t);
        doRender();
    },
    getCameraState() {
        return {
            position:   [camera.position.x, camera.position.y, camera.position.z],
            quaternion: [camera.quaternion.x, camera.quaternion.y,
                         camera.quaternion.z, camera.quaternion.w],
            fov: camera.fov,
        };
    },
};

// Initial render
applyState(0);
doRender();
