import * as T from "/vendor/three.module.js?e1_original=1";
export * from "/vendor/three.module.js?e1_original=1";

const vec=()=>new T.Vector3(), box=()=>new T.Box3();
const hashInit=2166136261;
function hashText(h,s){for(let i=0;i<s.length;i++){h=Math.imul(h^s.charCodeAt(i),16777619)>>>0;}return h}
function hashNum(h,v){if(!Number.isFinite(v))return hashText(h,String(v));const n=Math.round(v*1e6);h=Math.imul(h^(n|0),16777619)>>>0;return Math.imul(h^(Math.floor(n/4294967296)|0),16777619)>>>0}
function hashArray(h,a){for(let i=0;i<a.length;i++)h=hashNum(h,a[i]);return h}
function changed(a,b){if(a.length!==b.length)return true;for(let i=0;i<a.length;i++)if(Math.abs(a[i]-b[i])>1e-6)return true;return false}
function traverse(root,fn){function walk(o,path,parentVisible){const vis=parentVisible&&o.visible;fn(o,path,vis);for(let i=0;i<o.children.length;i++)walk(o.children[i],path+"."+i,vis)}walk(root,"r",true)}
function tris(g){if(!g||!g.attributes||!g.attributes.position)return 0;return Math.floor((g.index?g.index.count:g.attributes.position.count)/3)}
function geomBox(g){if(!g.boundingBox)g.computeBoundingBox();return g.boundingBox}
function objectBox(o){
 if(!o.geometry)return null;
 let bb;
 if(o.isInstancedMesh){if(!o.boundingBox)o.computeBoundingBox();bb=o.boundingBox}
 else bb=geomBox(o.geometry);
 if(!bb||bb.isEmpty())return null;
 return bb.clone().applyMatrix4(o.matrixWorld)
}
function colors(o){
 const ms=Array.isArray(o.material)?o.material:[o.material];
 return ms.map(m=>m&&m.color?m.color.toArray():[0,0,0]).flat()
}
function shadowDecal(o){
 if(!o.isMesh||!o.geometry)return false;
 const g=o.geometry,ms=Array.isArray(o.material)?o.material:[o.material];
 const plane=g.type==="PlaneGeometry"||(geomBox(g)&&Math.min(...geomBox(g).getSize(vec()).toArray())<1e-5);
 if(!plane)return false;
 return ms.some(m=>m&&((m.transparent&&!!m.map&&m.depthWrite===false)||(/shadow/i.test(o.name+" "+(m.name||""))&&m.transparent)))
}
const matCache=new WeakMap(),boxCache=new WeakMap();
function basic(m,path){
 if(!m)return new T.MeshBasicMaterial({color:0x808080,toneMapped:false,fog:false});
 let b=matCache.get(m);
 if(!b){b=new T.MeshBasicMaterial({color:0x808080,toneMapped:false,fog:false});matCache.set(m,b)}
 if(m.color&&m.color.isColor)b.color.copy(m.color);
 else if(m.emissive&&m.emissive.isColor)b.color.copy(m.emissive);
 else {const h=hashText(hashInit,path+(m.name||""));b.color.setHSL((h%360)/360,.45,.52)}
 b.opacity=m.opacity===undefined?1:m.opacity;b.transparent=!!m.transparent;b.side=m.side;
 b.depthTest=m.depthTest;b.depthWrite=m.depthWrite;b.visible=m.visible;b.alphaTest=0;b.wireframe=false;b.vertexColors=false;
 return b
}
function bboxGeometry(g){
 let b=boxCache.get(g);if(b)return b;
 const bb=geomBox(g);if(!bb||bb.isEmpty())return g;
 const size=bb.getSize(vec()),center=bb.getCenter(vec()),eps=Math.max(1e-5,size.length()*1e-4);
 b=new T.BoxGeometry(Math.max(eps,size.x),Math.max(eps,size.y),Math.max(eps,size.z));
 b.translate(center.x,center.y,center.z);boxCache.set(g,b);return b
}
function stats(scene){
 let meshes=0,instances=0,triangles=0,nonmesh=0,shadow_decals=0;
 traverse(scene,(o,p,v)=>{if(!v)return;if(o.isMesh){meshes++;const n=o.isInstancedMesh?o.count:1;instances+=n;triangles+=tris(o.geometry)*n;if(shadowDecal(o))shadow_decals++}else if(o.isLine||o.isPoints||o.isSprite)nonmesh++});
 return {mesh_objects:meshes,mesh_instances:instances,geometry_triangles:triangles,nonmesh_renderables:nonmesh,shadow_decals}
}
function state(scene,camera){
 let h=hashInit;traverse(scene,(o,p,v)=>{h=hashText(h,p+"|"+o.type+"|"+o.name+"|"+Number(v));h=hashArray(h,o.matrix.elements);h=hashArray(h,o.matrixWorld.elements);if(o.isInstancedMesh&&o.instanceMatrix)h=hashArray(h,o.instanceMatrix.array)});
 let c=hashArray(hashArray(hashInit,camera.matrixWorld.elements),camera.projectionMatrix.elements);
 return {pose_hash:h.toString(16).padStart(8,"0"),camera_hash:c.toString(16).padStart(8,"0")}
}
function projected(b,camera,w,h,frustum){
 if(!b||!frustum.intersectsBox(b))return 0;
 let mnX=Infinity,mnY=Infinity,mxX=-Infinity,mxY=-Infinity;
 const v=vec();
 for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){
  v.set(x,y,z).project(camera);
  if(!Number.isFinite(v.x)||!Number.isFinite(v.y))continue;
  mnX=Math.min(mnX,v.x);mxX=Math.max(mxX,v.x);mnY=Math.min(mnY,v.y);mxY=Math.max(mxY,v.y);
 }
 if(!Number.isFinite(mnX))return 0;
 const clip=x=>Math.max(-1,Math.min(1,x));
 return Math.max(Math.max(0,clip(mxX)-clip(mnX))*w/2,Math.max(0,clip(mxY)-clip(mnY))*h/2)
}
const E={
 mode:"idle",level:0,hide:new Set(),inventory:{},union:null,last:null,frameCount:0,
 beginInventory(){this.mode="inventory";this.inventory={};this.union=box().makeEmpty();this.frameCount=0},
 beginRender(level,hide){this.mode="render";this.level=level;this.hide=new Set(hide||[]);this.last=null;this.frameCount=0},
 end(){this.mode="idle"},
 auditInventory(scene,camera,renderer){
  const wh=renderer.getSize(new T.Vector2()),fr=new T.Frustum().setFromProjectionMatrix(new T.Matrix4().multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse));
  traverse(scene,(o,p,v)=>{
   const local=Array.from(o.matrix.elements),world=Array.from(o.matrixWorld.elements);
   let r=this.inventory[p];
   if(!r){r={path:p,name:o.name,type:o.type,parent:p.includes(".")?p.slice(0,p.lastIndexOf(".")):null,
      first_local:local,first_world:world,first_visible:v,local_dynamic:false,world_dynamic:false,visibility_dynamic:false,
      is_mesh:!!o.isMesh,visible_frames:0,world_diag_max:0,projected_px_max:0,instance_count:0,instance_geom_diag_max:0,
      instance_dynamic:false,first_instance_hash:null,first_colors:o.isMesh?colors(o):[],color_dynamic:false,
      shadow_decal:false,geometry_type:o.geometry?o.geometry.type:null};this.inventory[p]=r}
   r.local_dynamic||=changed(local,r.first_local);r.world_dynamic||=changed(world,r.first_world);r.visibility_dynamic||=v!==r.first_visible;
   if(!o.isMesh)return;
   r.color_dynamic||=changed(colors(o),r.first_colors);
   if(!v)return;
   r.visible_frames++;r.shadow_decal||=shadowDecal(o);
   const b=objectBox(o);
   if(b&&!b.isEmpty()){
    this.union.union(b);r.world_diag_max=Math.max(r.world_diag_max,b.getSize(vec()).length());
    r.projected_px_max=Math.max(r.projected_px_max,projected(b,camera,wh.x,wh.y,fr))
   }
   if(o.isInstancedMesh){
    r.instance_count=Math.max(r.instance_count,o.count);
    const ih=hashArray(hashInit,o.instanceMatrix.array);
    if(r.first_instance_hash===null){
     r.first_instance_hash=ih;let sc=0;const m=new T.Matrix4(),s=vec();
     for(let i=0;i<o.count;i++){o.getMatrixAt(i,m);s.setFromMatrixScale(m);sc=Math.max(sc,s.x,s.y,s.z)}
     r.instance_max_scale=sc
    }else r.instance_dynamic||=ih!==r.first_instance_hash;
    const ws=vec().setFromMatrixScale(o.matrixWorld),gbox=geomBox(o.geometry);
    if(gbox)r.instance_geom_diag_max=Math.max(r.instance_geom_diag_max,gbox.getSize(vec()).length()*r.instance_max_scale*Math.max(ws.x,ws.y,ws.z));
   }
  });
  this.frameCount++;
 },
 getInventory(){return {frames:this.frameCount,scene_bbox:{min:this.union.min.toArray(),max:this.union.max.toArray(),diagonal:this.union.getSize(vec()).length()},objects:Object.values(this.inventory)}},
 render(renderer,scene,camera,original){
  if(this.mode==="idle")return original(scene,camera);
  scene.updateMatrixWorld(true);camera.updateMatrixWorld(true);
  if(this.mode==="inventory"){this.auditInventory(scene,camera,renderer);return}
  const pre=stats(scene),state0=state(scene,camera),changes=[],shadow=renderer.shadowMap.enabled,bg=scene.background,env=scene.environment;
  let result,after,info,dt;let hiddenMicro=0,hiddenShadow=0,boxes=0;
  try{
   if(this.level>0){
    renderer.shadowMap.enabled=false;scene.environment=null;
    if(scene.background&&scene.background.isTexture)scene.background=new T.Color(0x777777);
    traverse(scene,(o,p,v)=>{
     if(!v)return;
     if(o.isLight){changes.push([o,"visible",o.visible]);o.visible=false;return}
     if(o.isMesh){
      if(shadowDecal(o)){changes.push([o,"visible",o.visible]);o.visible=false;hiddenShadow++;return}
      if(this.level>=2&&this.hide.has(p)){changes.push([o,"visible",o.visible]);o.visible=false;hiddenMicro++;return}
      const orig=o.material;changes.push([o,"material",orig]);
      if(this.level===3){
       o.material=basic(Array.isArray(orig)?orig[0]:orig,p);changes.push([o,"geometry",o.geometry]);o.geometry=bboxGeometry(o.geometry);boxes++
      }else o.material=Array.isArray(orig)?orig.map(m=>basic(m,p)):basic(orig,p);
      changes.push([o,"castShadow",o.castShadow],[o,"receiveShadow",o.receiveShadow]);o.castShadow=o.receiveShadow=false
     }else if(this.level===3&&(o.isLine||o.isPoints||o.isSprite)){changes.push([o,"visible",o.visible]);o.visible=false}
    })
   }
   after=stats(scene);const t=performance.now();result=original(scene,camera);dt=performance.now()-t;
   info={calls:renderer.info.render.calls,triangles:renderer.info.render.triangles,points:renderer.info.render.points,lines:renderer.info.render.lines};
  }finally{
   for(let i=changes.length-1;i>=0;i--){const [o,k,v]=changes[i];o[k]=v}
   renderer.shadowMap.enabled=shadow;scene.background=bg;scene.environment=env;
  }
  const state1=state(scene,camera);
  this.last={before:pre,after,draw:info,render_submit_ms:dt,hidden_micro:hiddenMicro,hidden_shadow_decals:hiddenShadow,box_meshes:boxes,...state0,restore_pose_ok:state0.pose_hash===state1.pose_hash&&state0.camera_hash===state1.camera_hash};
  this.frameCount++;
  return result
 }
}
globalThis.__E1=E;
export class WebGLRenderer extends T.WebGLRenderer{
 constructor(...args){super(...args);const original=this.render.bind(this);this.render=(scene,camera)=>E.render(this,scene,camera,original)}
}

