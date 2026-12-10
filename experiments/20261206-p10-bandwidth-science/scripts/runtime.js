import * as T from "/shared/three.module.js?p10_original=1";
export * from "/shared/three.module.js?p10_original=1";
const W=960,H=544, V=()=>new T.Vector3(), gray=new T.Color(0xa0a0a0);
function walk(root,fn){function w(o,p,vis){vis=vis&&o.visible;fn(o,p,vis);for(let i=0;i<o.children.length;i++)w(o.children[i],p+"."+i,vis)}w(root,"r",true)}
let f64=new Float64Array(1),bytes=new Uint8Array(f64.buffer);
function hashByte(h,b){return Math.imul(h^b,16777619)>>>0}
function hashText(h,s){for(let i=0;i<s.length;i++)h=hashByte(h,s.charCodeAt(i)&255),h=hashByte(h,s.charCodeAt(i)>>8);return h}
function hashNum(h,n){f64[0]=n;for(let k=0;k<8;k++)h=hashByte(h,bytes[k]);return h}
function hashNums(h,a){for(let k=0;k<a.length;k++)h=hashNum(h,a[k]);return h}
function hashTyped(h,a){if(!a)return h;const q=new Uint8Array(a.buffer,a.byteOffset,a.byteLength);for(let k=0;k<q.length;k++)h=hashByte(h,q[k]);return h}
const geoCache=new WeakMap();
function geoDigest(g){
 if(!g)return "";
 const at=[["index",g.index],...Object.entries(g.attributes||{}).sort((a,b)=>a[0].localeCompare(b[0]))];
 const key=at.map(([n,a])=>n+":"+((a?.data||a)?.version||0)+":"+((a?.data||a)?.array?.length||0)).join("|");
 const c=geoCache.get(g);if(c?.key===key)return c.hash;
 let h=2166136261;
 for(const [n,a] of at){h=hashText(h,n);if(a)h=hashTyped(h,(a.data||a).array)}
 const result=h.toString(16);geoCache.set(g,{key,hash:result});return result
}
function digest(scene,camera){
 let h=2166136261,g=2166136261;
 walk(scene,(o,p,vis)=>{h=hashText(h,p+"|"+o.type+"|"+o.name+"|"+vis);h=hashNums(h,o.matrix.elements);h=hashNums(h,o.matrixWorld.elements);
  if(o.isInstancedMesh){h=hashTyped(h,o.instanceMatrix.array);h=hashNum(h,o.count)}
  if(o.geometry)g=hashText(g,p+":"+geoDigest(o.geometry));
 });
 return {pose:h.toString(16),geometry:g.toString(16),camera:[...camera.matrixWorld.elements,...camera.projectionMatrix.elements]};
}
function worldCenter(o){if(!o.geometry)return o.getWorldPosition(V());
 if(!o.geometry.boundingBox)o.geometry.computeBoundingBox();
 return o.geometry.boundingBox.getCenter(V()).applyMatrix4(o.matrixWorld)}
function projected(o,c){const a=worldCenter(o).project(c);return [(a.x+1)*W/2,(1-a.y)*H/2,a.z]}
function matArray(m){return Array.isArray(m)?m:[m]}
function isDecal(o,m){
 if(!o.isMesh||!m)return false;
 const geom=o.geometry;if(!geom.boundingBox)geom.computeBoundingBox();
 const sz=geom.boundingBox.getSize(V());
 return Math.min(sz.x,sz.y,sz.z)<1e-5&&m.transparent&&m.depthWrite===false&&!!m.map;
}
let tex=null;
function controlledTex(){if(tex)return tex;const c=document.createElement("canvas");c.width=c.height=128;const g=c.getContext("2d");
 const im=g.createImageData(128,128);
 for(let y=0;y<128;y++)for(let x=0;x<128;x++){const i=4*(y*128+x);const v=230+23*Math.sin(2*Math.PI*x/18)*Math.sin(2*Math.PI*y/14);im.data[i]=im.data[i+1]=im.data[i+2]=v;im.data[i+3]=255}
 g.putImageData(im,0,0);tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.repeat.set(3,3);return tex
}
const P={
 cfg:null,last:null,scene:null,camera:null,renderer:null,raw:null,materials:new WeakMap(),ids:new Map(),rt:null,rigCache:null,
 uniforms:{p10Anchor:{value:0},p10Period:{value:32},p10Sign:{value:1},p10Amplitude:{value:.65}},
 begin(c){this.cfg=c;this.last=null;this.materials=new WeakMap();this.ids=new Map();this.rigCache=null;this.uniforms.p10Period.value=c.params.wavelength||32;this.uniforms.p10Sign.value=c.params.sign||1;this.uniforms.p10Amplitude.value=c.block.relief_amp||.65;},
 target(o,path){return o.userData.p10Target===true||(this.cfg.block.target_path&&path===this.cfg.block.target_path)},
 material(o,m,path,target){
  if(!m)return m;
  let cache=this.materials.get(m);if(!cache){cache={};this.materials.set(m,cache)}
  const fac=this.cfg.params.factor||"B0",key=fac+(target?":relief":"")+(isDecal(o,m)?":decal":"");
  let z=cache[key];
  if(!z){
   z=new T.MeshPhysicalMaterial({color:0xa0a0a0,metalness:0,roughness:1,specularIntensity:0,side:m.side,transparent:!!m.transparent,opacity:m.opacity??1,depthWrite:m.depthWrite,depthTest:m.depthTest,toneMapped:false,vertexColors:!!m.vertexColors});
   if(fac==="F_pbr"){z.metalness=typeof m.metalness==="number"?Math.max(.26,m.metalness):.36;z.roughness=typeof m.roughness==="number"?Math.min(.3,m.roughness):.24;z.specularIntensity=1;}
   if(fac==="F_tex"&&o.geometry?.attributes?.uv)z.map=controlledTex();
   if(isDecal(o,m)){z.transparent=true;z.opacity=0;z.depthWrite=false;z.map=null}
   if(target&&this.cfg.block.probe==="E2"&&this.cfg.params.wavelength){
    const us=this.uniforms;
    z.onBeforeCompile=shader=>{
     Object.assign(shader.uniforms,us);
     shader.fragmentShader="uniform float p10Anchor; uniform float p10Period; uniform float p10Sign; uniform float p10Amplitude;\n"+shader.fragmentShader;
     if(!shader.fragmentShader.includes("#include <normal_fragment_maps>"))throw new Error("missing micro-normal insertion point");
     shader.fragmentShader=shader.fragmentShader.replace("#include <normal_fragment_maps>",`#include <normal_fragment_maps>
       vec3 p10t = vec3(1.0,0.0,0.0)-normal*normal.x;
       if(length(p10t)<0.15) p10t=vec3(0.0,1.0,0.0)-normal*normal.y;
       float p10s = p10Sign*sin(6.28318530718*(gl_FragCoord.x-p10Anchor)/p10Period);
       normal = normalize(normal+p10Amplitude*p10s*normalize(p10t));`);
    };
    z.customProgramCacheKey=()=> "p10_neutral_diffuse_signed_normal_field_v1";
   }
   cache[key]=z;
  }
  z.color.copy(m.color&&m.color.isColor?m.color:gray).lerp(gray,.42); // common albedo, preserves recognizable hue
  return z;
 },
 lightRig(scene,camera,meshes){
  const factor=this.cfg.params.factor||"B0",probe=this.cfg.block.probe,lights=[];
  const pos=camera.getWorldPosition(V()),rot=camera.getWorldQuaternion(new T.Quaternion()),right=new T.Vector3(1,0,0).applyQuaternion(rot),up=new T.Vector3(0,1,0).applyQuaternion(rot),forward=new T.Vector3(0,0,-1).applyQuaternion(rot);
  const ambient=this.rigCache?.ambient||new T.AmbientLight(0xffffff,probe==="E2"?.5:.22);lights.push(ambient);
  if(factor==="B0Ambient")return lights;
  if(probe==="E2"){
   const l=this.rigCache?.key||new T.DirectionalLight(0xffffff,2.2);this.rigCache={ambient,key:l};l.position.copy(pos).addScaledVector(right,6).addScaledVector(up,3);l.target.position.copy(pos).addScaledVector(forward,8);lights.push(l,l.target);return lights;
  }
  // Camera-relative, reproducible neutral key rig; mirror key position AND aim
  // about the optical vertical plane. The camera binding is identical in every arm.
  const centers=meshes.filter(x=>x.vis&&!x.o.isInstancedMesh).map(x=>{let q=worldCenter(x.o),c=q.clone().project(camera);return {z:q.clone().sub(pos).dot(forward),p:c}}).filter(q=>q.z>.1&&Math.abs(q.p.x)<1.05&&Math.abs(q.p.y)<1.05).map(q=>q.z).sort((a,b)=>a-b);
  let d=centers.length?centers[Math.floor(centers.length*.5)]:10;d=Math.max(.7,Math.min(100,d));
  const sign=factor==="F_light_flip"?1:-1;
  const fovy=camera.isPerspectiveCamera?camera.fov*Math.PI/180/2:Math.atan(((camera.top-camera.bottom)/2)/d),aspect=W/H,half=Math.tan(fovy)*d*aspect;
  const l=this.rigCache?.key||new T.SpotLight(0xffffff,4.8,0,.4,.48,0);this.rigCache={ambient,key:l};l.angle=Math.min(1.15,Math.max(.13,Math.atan(Math.tan(fovy)*aspect*.64)));
  l.position.copy(pos).addScaledVector(right,sign*.55*half).addScaledVector(up,.45*half);
  l.target.position.copy(pos).addScaledVector(forward,d).addScaledVector(right,sign*.57*half);
  l.castShadow=factor==="F_shadow256"||factor==="F_shadow2048";
  if(l.castShadow){
   const size=factor==="F_shadow256"?256:2048;l.shadow.mapSize.set(size,size);l.shadow.camera.near=Math.max(.01,d*.012);l.shadow.camera.far=Math.max(2,d*8);l.shadow.bias=-.0001;l.shadow.normalBias=.002*d;l.shadow.radius=1;
  }
  lights.push(l,l.target);return lights;
 },
 render(renderer,scene,camera,original){
  if(!this.cfg)return original(scene,camera);
  scene.updateMatrixWorld(true);camera.updateMatrixWorld(true);this.scene=scene;this.camera=camera;this.renderer=renderer;this.raw=original;
  const state=digest(scene,camera),t=performance.now(),changes=[],meshes=[],rig=this.cfg.block.probe==="E2"||this.cfg.block.probe==="E4";
  let lights=[],shadow=renderer.shadowMap.enabled,oldShadowType=renderer.shadowMap.type,tm=renderer.toneMapping,bg=scene.background,env=scene.environment,fog=scene.fog,exposure=renderer.toneMappingExposure;
  try{
   if(rig){
    walk(scene,(o,p,vis)=>{if(o.isMesh)meshes.push({o,p,vis});if(o.isLight){changes.push([o,"visible",o.visible]);o.visible=false}});
    scene.environment=null;scene.fog=null;if(scene.background?.isTexture)scene.background=new T.Color(0x999d9e);
    renderer.toneMapping=T.NoToneMapping;renderer.toneMappingExposure=1;renderer.shadowMap.enabled=(this.cfg.params.factor||"").startsWith("F_shadow");
    renderer.shadowMap.type=T.PCFSoftShadowMap;
    lights=this.lightRig(scene,camera,meshes);for(const l of lights)scene.add(l);
    for(const {o,p,vis} of meshes){if(!vis)continue;
     const target=this.target(o,p);if(target){const q=projected(o,camera);this.uniforms.p10Anchor.value=q[0];}
     changes.push([o,"material",o.material],[o,"castShadow",o.castShadow],[o,"receiveShadow",o.receiveShadow]);
     const orig=o.material;o.material=Array.isArray(orig)?orig.map(m=>this.material(o,m,p,target)):this.material(o,orig,p,target);
     o.castShadow=o.receiveShadow=renderer.shadowMap.enabled&&!matArray(orig).some(m=>m?.transparent||isDecal(o,m));
    }
   }
   renderer.setRenderTarget(null);original(scene,camera);renderer.getContext().finish();
   const rgb=renderer.domElement.toDataURL("image/png").split(",")[1];
   this.last={rgb,state,anchor:this.uniforms.p10Anchor.value,render_ms:performance.now()-t,info:{calls:renderer.info.render.calls,triangles:renderer.info.render.triangles}};
  }finally{
   for(let i=changes.length-1;i>=0;i--){let [o,k,v]=changes[i];o[k]=v}for(const l of lights)scene.remove(l);
   scene.background=bg;scene.environment=env;scene.fog=fog;renderer.shadowMap.enabled=shadow;renderer.shadowMap.type=oldShadowType;renderer.toneMapping=tm;renderer.toneMappingExposure=exposure;
   scene.updateMatrixWorld(true);camera.updateMatrixWorld(true);
  }
  const end=digest(scene,camera);this.last.restore_ok=JSON.stringify(state)===JSON.stringify(end);
 },
 idmat(id,side){
  const key=id+":"+side;if(this.ids.has(key))return this.ids.get(key);
  const c=new T.Color().setRGB((id&255)/255,((id>>8)&255)/255,((id>>16)&255)/255,T.LinearSRGBColorSpace);
  const m=new T.MeshBasicMaterial({color:c,toneMapped:false,fog:false,side:side??T.DoubleSide,depthTest:true,depthWrite:true,transparent:false,blending:T.NoBlending});
  this.ids.set(key,m);return m;
 },
 mask(includeMeta=false){
  const r=this.renderer,s=this.scene,c=this.camera,original=this.raw;
  if(!r||!this.last)throw new Error("no RGB render before mask");
  const start=performance.now(),changes=[],meta=[],st=digest(s,c),old=r.getRenderTarget(),tm=r.toneMapping,shadow=r.shadowMap.enabled,bg=s.background,fog=s.fog;
  if(!this.rt||this.rt.width!==W||this.rt.height!==H)this.rt=new T.WebGLRenderTarget(W,H,{minFilter:T.NearestFilter,magFilter:T.NearestFilter,depthBuffer:true,stencilBuffer:false,samples:0});
  this.rt.texture.colorSpace=T.NoColorSpace;let idx=2;
  try{
   walk(s,(o,p,vis)=>{
    if(o.isMesh){
     const orig=o.material,id=this.target(o,p)?1:idx++;if(!vis)return;
     changes.push([o,"material",orig]);
     if(o.isInstancedMesh&&o.instanceColor){changes.push([o,"instanceColor",o.instanceColor]);o.instanceColor=null}
     if(Array.isArray(orig))o.material=orig.map(m=>this.idmat(id,m?.side));
     else o.material=this.idmat(id,orig?.side);
     if(includeMeta){const q=projected(o,c);meta.push({id,path:p,name:o.name,type:o.geometry?.type,instanced:!!o.isInstancedMesh,transparent:matArray(orig).some(m=>m?.transparent),center:q});}
    }else if(vis&&(o.isLine||o.isPoints||o.isSprite)){changes.push([o,"visible",o.visible]);o.visible=false}
   });
   r.shadowMap.enabled=false;r.toneMapping=T.NoToneMapping;s.background=new T.Color(0);s.fog=null;r.setRenderTarget(this.rt);r.clear();original(s,c);
   const rgba=new Uint8Array(W*H*4);r.readRenderTargetPixels(this.rt,0,0,W,H,rgba);
   const out=document.createElement("canvas");out.width=W;out.height=H;const g=out.getContext("2d"),im=g.createImageData(W,H);
   for(let y=0;y<H;y++){im.data.set(rgba.subarray((H-y-1)*W*4,(H-y)*W*4),y*W*4)}
   g.putImageData(im,0,0);const mask=out.toDataURL("image/png").split(",")[1];
   return {mask,meta,mask_ms:performance.now()-start};
  }finally{
   for(let i=changes.length-1;i>=0;i--){let [o,k,v]=changes[i];o[k]=v}
   r.setRenderTarget(old);r.toneMapping=tm;r.shadowMap.enabled=shadow;s.background=bg;s.fog=fog;s.updateMatrixWorld(true);c.updateMatrixWorld(true);
   if(JSON.stringify(st)!==JSON.stringify(digest(s,c)))throw new Error("mask pass changed scene/camera")
  }
 }
};
globalThis.__P10=P;
export class WebGLRenderer extends T.WebGLRenderer {
 constructor(...args){const p=args[0]||{};super({...p,preserveDrawingBuffer:true});const base=this.render.bind(this);this.render=(s,c)=>P.render(this,s,c,base);}
}
