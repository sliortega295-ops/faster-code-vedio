// RGB-only BAM-4D view adapter. Frozen v3.1 IR, timeline, camera, geometry,
// material IDs and original validation renderer are not edited.
import * as THREE from "/three.module.js";
import {BAMScene,W,H,N,FPS} from "/frozen_bam4d.js";
let s,orig,clay,floorMat,floorOrig,lights,sky,sceneScale,sceneCenter;
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function signature(){
  return JSON.stringify([s.camera.matrixWorld.elements,s.camera.projectionMatrix.elements,
    [...s.nodes.values()].map(n=>[n.o.id,n.g.visible,n.g.matrixWorld.elements,n.state.color_id]),
    s.meshes.map(m=>[m.owner,m.mesh.visible,m.mesh.matrixWorld.elements])]);
}
function fnv(data){let h=2166136261;for(let i=0;i<data.length;i++)h=Math.imul(h^data[i],16777619);return (h>>>0).toString(16).padStart(8,"0")}
function restore(){
  for(let i=0;i<s.meshes.length;i++)s.meshes[i].mesh.material=orig[i];
  if(s.floor){s.floor.material=floorOrig;s.floor.visible=true;}
  s.scene.background=s.bg;for(const l of lights)l.visible=false;
  s.renderer.setRenderTarget(null);
}
function mask(){
  for(let i=0;i<s.meshes.length;i++)s.meshes[i].mesh.material=s.idMats.get(s.meshes[i].id);
  s.scene.background=new THREE.Color(0);
  if(s.floor){s.floor.material=s.idMats.get(0);s.floor.visible=true;}
  for(const l of lights)l.visible=false;
  s.maskRender();const a=s.pixels.slice();restore();return a;
}
function muted(src,out){
 // Preserve hue/relative luminance, reduce stylized saturation.
 const c={};src.getHSL(c);
 out.setHSL(c.h,c.s*.40,clamp(.08+.80*c.l,.065,.83));
}
function enableRGB(){
  for(let i=0;i<s.meshes.length;i++){
    muted(s.meshes[i].mat.color,clay[i].color);s.meshes[i].mesh.material=clay[i];
  }
  if(s.floor)s.floor.material=floorMat;
  s.scene.background=sky;for(const l of lights)l.visible=true;
}
function init(ir){
  s=new BAMScene(ir,document.querySelector("canvas"));s.initializeEvents();s.idSetup();
  const bbox=new THREE.Box3();
  for(let f=0;f<N;f+=4){s.pose(f/FPS);for(const m of s.meshes){if(s.visible(s.nodes.get(m.owner)))bbox.union(m.mesh.geometry.boundingBox.clone().applyMatrix4(m.mesh.matrixWorld));}}
  s.pose((N-1)/FPS);for(const m of s.meshes){if(s.visible(s.nodes.get(m.owner)))bbox.union(m.mesh.geometry.boundingBox.clone().applyMatrix4(m.mesh.matrixWorld));}
  if(bbox.isEmpty())bbox.set(new THREE.Vector3(-1,-1,-1),new THREE.Vector3(1,1,1));
  sceneScale=Math.max(.2,bbox.getSize(new THREE.Vector3()).length());sceneCenter=bbox.getCenter(new THREE.Vector3());
  orig=s.meshes.map(m=>m.mesh.material);clay=orig.map(()=>new THREE.MeshLambertMaterial({color:0xb8c0c4,side:THREE.DoubleSide,toneMapped:false}));
  floorOrig=s.floor?.material;
  // Preserve the actual world plane. Replace only its RGB appearance with a
  // non-cardboard neutral atmospheric illumination gradient; no fake object,
  // hard horizon line, geometry, camera, or floor support manipulation.
  floorMat=new THREE.ShaderMaterial({side:THREE.DoubleSide,toneMapped:false,
    uniforms:{low:{value:new THREE.Color(0xb5b8b7)},high:{value:new THREE.Color(0xc7d4df)},ctr:{value:sceneCenter.clone()},scale:{value:sceneScale}},
    vertexShader:"varying vec3 wp;void main(){wp=(modelMatrix*vec4(position,1.0)).xyz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}",
    fragmentShader:"uniform vec3 low;uniform vec3 high;uniform vec3 ctr;uniform float scale;varying vec3 wp;void main(){float v=clamp(gl_FragCoord.y/544.0,0.0,1.0);float d=length(wp.xz-ctr.xz)/max(scale,0.2);float farFade=smoothstep(0.6,3.0,d);float t=smoothstep(0.0,1.0,v);vec3 rgb=mix(low,high,0.78*t+0.16*farFade);gl_FragColor=vec4(rgb,1.0);\n#include <colorspace_fragment>\n}"});
  const cv=document.createElement("canvas");cv.width=2;cv.height=256;const ctx=cv.getContext("2d"),g=ctx.createLinearGradient(0,0,0,256);
  g.addColorStop(0,"#cbd9e3");g.addColorStop(.58,"#c6d2da");g.addColorStop(1,"#b5b8b7");ctx.fillStyle=g;ctx.fillRect(0,0,2,256);
  sky=new THREE.CanvasTexture(cv);sky.colorSpace=THREE.SRGBColorSpace;
  const hemi=new THREE.HemisphereLight(0xf1f5fb,0xc4c5c1,1.15),key=new THREE.DirectionalLight(0xffffff,1.15),fill=new THREE.DirectionalLight(0xe2ebf7,.40);
  key.position.set(4,7,5);fill.position.set(-5,3,-4);lights=[hemi,key,fill];s.scene.add(...lights);restore();
  return {meshes:s.meshes.length,entities:s.nodes.size,ground:s.hasGround,width:W,height:H,frames:N,fps:FPS,geometry:"frozen",camera:"frozen",rgb_mode:"muted Lambert + neutral ambient floor/sky gradient"};
}
function frame(f){
  s.pose(f/FPS);const before=signature(),a=mask();
  enableRGB();s.renderer.setRenderTarget(null);s.renderer.render(s.scene,s.camera);
  const png=s.canvas.toDataURL("image/png").split(",")[1];restore();
  const after=signature(),b=mask();let equal=a.length===b.length,foreground=0;
  for(let i=0;i<a.length;i+=4){foreground+=Number(a[i]||a[i+1]||a[i+2])>0?1:0;if(a[i]!==b[i]||a[i+1]!==b[i+1]||a[i+2]!==b[i+2]||a[i+3]!==b[i+3])equal=false;}
  if(before!==after||!equal)throw new Error("RGB view changed pose, camera or original ID raster at frame "+f);
  return {png,qa:{f,pose_equal:true,id_mask_equal:true,foreground_px_mask:foreground,mask_digest:fnv(a),pose_digest:fnv(new TextEncoder().encode(before))}};
}
window.V32={init,frames:inds=>inds.map(frame)};
