// Appended to the UNMODIFIED frozen v4.2 runtime, served as a new P17 module.
// Same compiled IR, object/part meshes, event triggers, poses and fitted camera.
// Only materials, lights and background change. No assets or scene-specific edits.
const P17SKY=0xd4d8dc,P17GROUND=0xc2c6ca,P17MID=0xcbd0d4;
const p17arr=a=>Array.from(a);
const p17enc=new TextEncoder();
async function p17sha(a){
 const b=typeof a==="string"?p17enc.encode(a):a;
 return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",b)),v=>v.toString(16).padStart(2,"0")).join("");
}
function p17bgTexture(){
 const c=document.createElement("canvas");c.width=480;c.height=272;const ctx=c.getContext("2d"),im=ctx.createImageData(c.width,c.height);
 const base=[0xd4,0xd8,0xdc];
 for(let y=0;y<c.height;y++)for(let x=0;x<c.width;x++){
  const v=19*Math.sin(2*Math.PI*x/18)*Math.sin(2*Math.PI*y/14),i=4*(y*c.width+x);
  for(let k=0;k<3;k++)im.data[i+k]=Math.round(clamp(base[k]+v,0,255));im.data[i+3]=255;
 }
 ctx.putImageData(im,0,0);
 const z=new THREE.CanvasTexture(c);z.colorSpace=THREE.SRGBColorSpace;return z;
}
function p17Env(s){
 // Fixed synthetic neutral studio reflection environment (no external asset).
 // Smooth bright panels in a deterministic equirectangular radiance map.
 const c=document.createElement("canvas");c.width=512;c.height=256;const ctx=c.getContext("2d"),im=ctx.createImageData(c.width,c.height);
 for(let y=0;y<c.height;y++)for(let x=0;x<c.width;x++){
  let u=x/c.width,v=y/c.height;
  const p=(a,b,sx,sy)=>Math.exp(-((u-a)**2/sx**2+(v-b)**2/sy**2));
  const l=Math.min(255,70+35*Math.sin(Math.PI*v)+154*p(.21,.30,.09,.17)+145*p(.72,.40,.10,.11)+90*p(.48,.13,.14,.08));
  const i=4*(y*c.width+x);im.data[i]=l;im.data[i+1]=l;im.data[i+2]=l;im.data[i+3]=255;
 }
 ctx.putImageData(im,0,0);
 const t=new THREE.CanvasTexture(c);t.mapping=THREE.EquirectangularReflectionMapping;t.colorSpace=THREE.SRGBColorSpace;
 const gen=new THREE.PMREMGenerator(s.renderer);gen.compileEquirectangularShader();
 const rt=gen.fromEquirectangular(t);t.dispose();gen.dispose();return rt;
}
function p17Rig(s){
 // One scene-general fixed world light rig, derived only from geometry and
 // initial camera orientation. Identical for every arm, including shadow off.
 const union=new THREE.Box3();
 for(let f=0;f<N;f++){
  s.pose(f/FPS);s.bounds();
  for(let n of s.nodes.values())if(!n.o.ambient_rgb_hidden && s.visible(n) && !n.box.isEmpty())union.union(n.box);
 }
 if(union.isEmpty())throw Error("empty frozen visible geometry");
 s.pose(0);const center=union.getCenter(new THREE.Vector3()),scale=Math.max(.5,union.getSize(new THREE.Vector3()).length());
 const toward=s.camera.position.clone().sub(vec(s.cameraTarget));toward.y=0;if(toward.lengthSq()<1e-8)toward.set(0,0,1);toward.normalize();
 const right=new THREE.Vector3(toward.z,0,-toward.x);
 const direction=right.clone().multiplyScalar(.85).add(new THREE.Vector3(0,1.32,0)).addScaledVector(toward,.72).normalize();
 const hemi=new THREE.HemisphereLight(0xf5f7ff,0xd0d2ca,.87);
 const key=new THREE.DirectionalLight(0xffffff,1.35);
 key.position.copy(center).addScaledVector(direction,4*scale+1);key.target.position.copy(center);
 const fill=new THREE.DirectionalLight(0xe2ebf7,.35);
 fill.position.copy(center).addScaledVector(right,-2*scale).addScaledVector(toward,-.7*scale).add(new THREE.Vector3(0,1.7*scale,0));fill.target.position.copy(center);
 const sc=key.shadow.camera,extent=1.40*scale;
 Object.assign(sc,{left:-extent,right:extent,top:extent,bottom:-extent,near:.01,far:10*scale+5});sc.updateProjectionMatrix();
 key.shadow.mapSize.set(2048,2048);key.shadow.bias=-.00005;key.shadow.normalBias=.0008*scale;key.shadow.radius=1;
 let lights=[hemi,key,fill];s.scene.add(...lights,key.target,fill.target);
 return {lights,key,center:center.toArray(),scale,shadowExtent:extent,direction:direction.toArray()};
}
function p17mat(cfg,tex,isFloor=false,fg=true){
 const opt={color:0xffffff,map:((isFloor?cfg.tex_bg:cfg.tex_fg&&fg)?tex:null),side:THREE.DoubleSide,toneMapped:false};
 const m=cfg.pbr?new THREE.MeshStandardMaterial({...opt,roughness:isFloor?.82:.35,metalness:isFloor?0:.38,envMapIntensity:.7}):new THREE.MeshLambertMaterial(opt);
 if(cfg.low_contrast&&!isFloor){
  // Same Lambert geometry and light rig, monochrome albedo plus a fixed
  // final-linear-light contrast compression toward the common backdrop.
  // Explicitly a contrast intervention, not a lighting or topology change.
  const mid=new THREE.Color(P17MID);
  m.onBeforeCompile=shader=>{
   if(!shader.fragmentShader.includes("#include <opaque_fragment>"))throw Error("missing Lambert output hook");
   shader.uniforms.p17Neutral={value:mid};
   shader.fragmentShader="uniform vec3 p17Neutral;\n"+shader.fragmentShader.replace("#include <opaque_fragment>","outgoingLight=mix(p17Neutral,outgoingLight,0.075);\n#include <opaque_fragment>");
  };m.customProgramCacheKey=()=>"p17contrast_v1";
 }
 return m;
}
function p17state(s){
 s.scene.updateMatrixWorld(true);s.camera.updateMatrixWorld(true);
 return JSON.stringify({camera:p17arr(s.camera.matrixWorld.elements),projection:p17arr(s.camera.projectionMatrix.elements),meshes:s.meshes.map(m=>[m.owner,p17arr(m.mesh.matrixWorld.elements),m.mesh.visible,s.visible(s.nodes.get(m.owner))]),floor:s.p17.floor?[p17arr(s.p17.floor.matrixWorld.elements),s.p17.floor.visible]:null,mathGround:s.floor?.visible??null,triggers:[...s.triggers.entries()]});
}
async function p17geometry(s){
 const ms=s.meshes.map(m=>({id:m.owner,mesh:m.mesh}));if(s.p17.floor)ms.push({id:"__frozen_rgb_floor__",mesh:s.p17.floor});
 const rows=[];
 for(let {id,mesh} of ms){
  const g=mesh.geometry,attr=[];
  for(const k of Object.keys(g.attributes).sort()){
   const a=g.attributes[k];attr.push([k,a.itemSize,a.count,await p17sha(new Uint8Array(a.array.buffer,a.array.byteOffset,a.array.byteLength))]);
  }
  const ix=g.index?await p17sha(new Uint8Array(g.index.array.buffer,g.index.array.byteOffset,g.index.array.byteLength)):null;
  rows.push({id,type:g.type,attributes:attr,index:ix,groups:g.groups});
 }
 return await p17sha(JSON.stringify(rows));
}
function p17pose(s,f){
 s.pose(f/FPS);
 if(s.floor)s.floor.visible=false;if(s.p17.floor)s.p17.floor.visible=true;
 for(const m of s.meshes){
  m.mesh.visible=!s.nodes.get(m.owner).o.ambient_rgb_hidden;
  // Animation color state is inherited exactly from the frozen runtime.
  m.mesh.material=m.p17mat;m.p17mat.color.copy(m.mat.color);
  if(s.p17.cfg.low_contrast)m.p17mat.color.setHex(P17MID);
 }
}
function p17maskMaterial(id){return new THREE.ShaderMaterial({uniforms:{cid:{value:new THREE.Vector3((id&255)/255,((id>>8)&255)/255,((id>>16)&255)/255)}},vertexShader:"void main(){gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}",fragmentShader:"uniform vec3 cid;void main(){gl_FragColor=vec4(cid,1.0);}",side:THREE.DoubleSide,toneMapped:false});}
async function p17mask(s,f,sample){
 p17pose(s,f);
 const st=p17state(s),bg=s.scene.background,env=s.scene.environment,ss=s.renderer.shadowMap.enabled,g=s.p17.floor;
 const gm=g?.material;
 let poseHash=await p17sha(st);
 try{
  for(const m of s.meshes)m.mesh.material=s.p17.idm.get(m.id);
  if(g)g.material=s.p17.idm.get(65534);
  s.scene.background=new THREE.Color(0);s.scene.environment=null;s.renderer.shadowMap.enabled=false;
  s.renderer.setRenderTarget(s.p17.rt);s.renderer.clear();s.renderer.render(s.scene,s.camera);
  s.renderer.readRenderTargetPixels(s.p17.rt,0,0,W/2,H/2,s.p17.pixels);
  const hash=await p17sha(s.p17.pixels);let png=null;
  if(sample){
   const c=document.createElement("canvas");c.width=W/2;c.height=H/2;const ctx=c.getContext("2d"),im=ctx.createImageData(c.width,c.height),stride=4*c.width;
   for(let y=0;y<c.height;y++)im.data.set(s.p17.pixels.subarray((c.height-y-1)*stride,(c.height-y)*stride),y*stride);
   ctx.putImageData(im,0,0);png=c.toDataURL("image/png").split(",")[1];
  }
  return {f,hash,pose:poseHash,png};
 }finally{
  for(const m of s.meshes)m.mesh.material=m.p17mat;
  if(g)g.material=gm;s.scene.background=bg;s.scene.environment=env;s.renderer.shadowMap.enabled=ss;
  s.renderer.setRenderTarget(null);
  if(st!==p17state(s))throw Error("mask modified actual pose or camera");
 }
}
window.P17={
 async init(){
  const s=instance;s.initializeEvents();
  const geomBefore=await p17sha(JSON.stringify(s.ir));
  // Exactly reuse the frozen finite RGB support geometry, remove its
  // original panel texture in every arm except the controlled new A4.
  const floor=v42FloorReference(s,s.ir.environment);
  if(floor){floor.material.map?.dispose();floor.material.dispose();floor.visible=true;floor.renderOrder=-10000;}
  // Stable depth tie policy across all RGB and ID shaders, including
  // coincident explicit support planes and the frozen neutral RGB floor.
  s.meshes.forEach((m,i)=>{m.mesh.renderOrder=i+1;});
  if(s.floor)s.floor.visible=false;
  const rig=p17Rig(s),tex=v4Texture(),bgTex=p17bgTexture();
  s.p17={floor,rig,tex,bgTex,env:null,cfg:null,idm:new Map(),rt:new THREE.WebGLRenderTarget(W/2,H/2,{format:THREE.RGBAFormat,type:THREE.UnsignedByteType,depthBuffer:true,stencilBuffer:false,samples:0}),pixels:new Uint8Array(W*H)};
  for(let n of s.nodes.values())s.p17.idm.set(n.index,p17maskMaterial(n.index));s.p17.idm.set(65534,p17maskMaterial(65534));
  const fid=s.p17.idm.get(65534);fid.polygonOffset=true;fid.polygonOffsetFactor=1;fid.polygonOffsetUnits=4;
  const gl=s.renderer.getContext(),ext=gl.getExtension("WEBGL_debug_renderer_info");
  return {ir:geomBefore,geometry:await p17geometry(s),floor:!!floor,mesh_count:s.meshes.length,ids:[...s.nodes.values()].map(n=>({id:n.index,name:n.o.id,role:n.o.role})),renderer:ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER),light:{center:rig.center,scale:rig.scale,direction:rig.direction,shadowExtent:rig.shadowExtent}};
 },
 async configure(cfg){
  const s=instance,p=s.p17; p.cfg=cfg;
  if(cfg.pbr&&!p.env)p.env=p17Env(s);
  s.scene.background=cfg.tex_bg?p.bgTex:new THREE.Color(P17SKY);
  s.scene.environment=cfg.pbr?p.env.texture:null;
  p.rig.key.castShadow=cfg.shadow2048;s.renderer.shadowMap.enabled=cfg.shadow2048;s.renderer.shadowMap.type=THREE.PCFSoftShadowMap;s.renderer.shadowMap.autoUpdate=true;
  if(s.floor)s.floor.visible=false;
  for(const m of s.meshes){
   m.p17mat?.dispose();
   m.p17mat=p17mat(cfg,p.tex,false,hardRole(s.nodes.get(m.owner).o));
   m.mesh.material=m.p17mat;m.mesh.castShadow=cfg.shadow2048;m.mesh.receiveShadow=cfg.shadow2048;
  }
  if(p.floor){
   p.floor.material?.dispose();p.floor.material=p17mat(cfg,p.tex,true,false);p.floor.material.color.setHex(P17GROUND);p.floor.material.polygonOffset=true;p.floor.material.polygonOffsetFactor=1;p.floor.material.polygonOffsetUnits=4;p.floor.castShadow=cfg.shadow2048;p.floor.receiveShadow=cfg.shadow2048;p.floor.visible=true;
  }
  return {geometry:await p17geometry(s),ir:await p17sha(JSON.stringify(s.ir)),flags:{material:s.meshes[0].p17mat.type,roughness:s.meshes[0].p17mat.roughness??null,metalness:s.meshes[0].p17mat.metalness??null,shadow:s.renderer.shadowMap.enabled,shadow_map_size:cfg.shadow2048?[p.rig.key.shadow.mapSize.x,p.rig.key.shadow.mapSize.y]:null,shadow_type:s.renderer.shadowMap.type,env:!!s.scene.environment,foreground_texture_count:s.meshes.filter(m=>!!m.p17mat.map).length,ground_texture:!!p.floor?.material.map,background_texture:!!s.scene.background?.isTexture,low_contrast:cfg.low_contrast}};
 },
 async rgb(indices){
  const s=instance,out=[];
  for(const f of indices){
   const t=performance.now();p17pose(s,f);
   const state=p17state(s);s.renderer.setRenderTarget(null);s.renderer.render(s.scene,s.camera);s.renderer.getContext().finish();
   const png=s.canvas.toDataURL("image/png").split(",")[1];
   if(state!==p17state(s))throw Error("RGB render changed pose or camera");
   out.push({f,png,pose:await p17sha(state),rgb_ms:performance.now()-t});
  }return out;
 },
 async masks(indices,samples){
  const s=instance,out=[];for(const f of indices)out.push(await p17mask(s,f,samples.includes(f)));return out;
 },
 async geometry(){return await p17geometry(instance);}
};
