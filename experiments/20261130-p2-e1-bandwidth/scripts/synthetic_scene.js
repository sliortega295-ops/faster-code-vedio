import * as THREE from "../shared/three.module.js";
const cfg=await (await fetch("./config.json")).json();
const W=960,H=544,FPS=24,N=124,PPU=80;
const radius=cfg.diameter_px/(2*PPU);
const canvas=document.querySelector("canvas");
const renderer=new THREE.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true,alpha:false});
renderer.setPixelRatio(1);renderer.setSize(W,H,false);
renderer.outputColorSpace=THREE.SRGBColorSpace;
renderer.toneMapping=THREE.NoToneMapping;
const scene=new THREE.Scene();scene.background=new THREE.Color(0xc1c1c1);
const camera=new THREE.OrthographicCamera(-W/(2*PPU),W/(2*PPU),H/(2*PPU),-H/(2*PPU),.1,200);
camera.position.set(0,4,8);camera.lookAt(0,0,0);camera.updateMatrixWorld(true);camera.updateProjectionMatrix();
const floor=new THREE.Mesh(new THREE.PlaneGeometry(100,100),new THREE.MeshBasicMaterial({color:0xc1c1c1,toneMapped:false}));
floor.rotation.x=-Math.PI/2;floor.name="neutral-ground";scene.add(floor);
const magenta=0xf600db,cyan=0x00e5ff;
const ball=new THREE.Mesh(new THREE.SphereGeometry(radius,32,24),new THREE.MeshBasicMaterial({color:magenta,toneMapped:false}));
ball.name="single-moving-target";scene.add(ball);
let state=null;
function seek(t){
 const i=Math.max(0,Math.min(N-1,Math.round(t*FPS)));
 const pathHalf=W/(2*PPU)+1+.3;
 const x=-pathHalf+2*pathHalf*i/(N-1);
 const event=cfg.event_frames>0&&i>=cfg.event_start_frame&&i<cfg.event_start_frame+cfg.event_frames;
 // All sizes share a projected center trajectory; z offsets compensate y=radius.
 const zWorld=2*(radius-1);
 ball.position.set(x,radius,zWorld);ball.material.color.setHex(event?cyan:magenta);
 const p=ball.position.clone().project(camera),cx=(p.x+1)*W/2,cy=(1-p.y)*H/2,d=cfg.diameter_px;
 const full=cx>=d/2&&cx<=W-d/2&&cy>=d/2&&cy<=H-d/2;
 const intersects=cx>-d/2&&cx<W+d/2&&cy>-d/2&&cy<H+d/2;
 state={frame:i,timestamp_s:i/FPS,diameter_px:d,center_x:cx,center_y:cy,x_world:x,event,expected_color:event?"cyan":"magenta",full_visible:full,partially_or_fully_visible:intersects};
 renderer.render(scene,camera);
}
window.reconstruction={pause(){},seek,getCameraState(){return {position:camera.position.toArray(),quaternion:camera.quaternion.toArray(),projection:camera.projectionMatrix.elements.slice()}},getTargetState(){return state}};
seek(0);
