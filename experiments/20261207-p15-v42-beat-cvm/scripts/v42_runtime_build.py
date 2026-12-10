"""Source-level v4.2 changes on the isolated P14 CPU-tested runtime copy."""
from pathlib import Path
p=Path(__file__).parent/'bam4d_v42_runtime.js'
s=p.read_text()
old='black:0x272a34,gray:0x828991,brown:0x975735,tan:0xd5b481,silver:0xb4c2d0,cream:0xffe8ba,'
assert s.count(old)==1;s=s.replace(old,old+'\n  neutral_sky:0xd4d8dc,neutral_ground:0xc2c6ca,')
s=s.replace('visible allow_overlap");','visible allow_overlap ambient_kind ambient_rgb_hidden");')
s=s.replace('ir.environment?.background??"gray"','ir.environment?.background??"neutral_sky"').replace('ir.environment?.ground_color??"tan"','ir.environment?.ground_color??"neutral_ground"')
# Framing occupancy appears exactly three times in the camera fit denominator.
assert s.count('.91*tanY')==2 and s.count('/.91')==1 and s.count('aspect*.91')==1
s=s.replace('.91*tanY','.76*tanY').replace('/.91','/.76').replace('aspect*.91','aspect*.76')
# Insert actual world-box projection margin checker, using the recorded
# time-specific camera matrices rather than declaring a fixed fit as a pass.
needle='''  // Check the actual rendered material identifiers at every visible state; roots'''
assert s.count(needle)==1
s=s.replace(needle,'''  const borderWorst={};
  const allowedExits=meta.permitted_frame_exits||[];
  for(const fr of trace){
    const m=new THREE.Matrix4().fromArray(fr.camera);
    for(const [id,n] of Object.entries(fr.nodes)){
      if(!hardRole(s.nodes.get(id).o)||!n.visible||!n.bounds)continue;
      const p=row(id,fr.f);if(!p||!p.expected||p.declared_absent)continue;
      if(allowedExits.some(e=>e.subjects.includes(id)&&fr.t>=e.start-1/FPS&&fr.t<=e.end+1/FPS))continue;
      const box=new THREE.Box3(vec(n.bounds[0]),vec(n.bounds[1]));
      const pp=v3corners(box).map(v=>v3point(v.toArray(),m));
      const x0=Math.min(...pp.map(v=>v[0])),x1=Math.max(...pp.map(v=>v[0]));
      const y0=Math.min(...pp.map(v=>v[1])),y1=Math.max(...pp.map(v=>v[1]));
      const margin=Math.min(x0/W,(W-x1)/W,y0/H,(H-y1)/H);
      if(!borderWorst[id]||margin<borderWorst[id].border_margin)
        borderWorst[id]={id,f:fr.f,border_margin:margin,bbox_px:[x0,y0,x1,y1],want:.08};
    }
  }
  for(const q of Object.values(borderWorst))if(q.border_margin<.08)out("border8:"+q.id,{...q,reason:"keep visible foreground inside an 8% safe screen border unless an explicit frame exit is requested"});
  // Check the actual rendered material identifiers at every visible state; roots''')
needle='''      if(dist<65&&(!adj[k]||dist<adj[k].distance))adj[k]={ids:[a.id,b.id],f:frame.f,distance:dist,colors:[ca,cb]};'''
assert s.count(needle)==1
s=s.replace(needle,'''      const ea=meta.semantic_colors?.[a.roots[0].o.id],eb=meta.semantic_colors?.[b.roots[0].o.id];
      // Same explicitly requested colors are acceptable when silhouettes are
      // independently separated and visible. Do not force rainbow repainting.
      const separable=ea&&eb&&v3dist(p.centroid_px,q.centroid_px)>=.58*(p.diam_px+q.diam_px)&&p.occlusion<.2&&q.occlusion<.2;
      if(dist<65&&!separable&&(!adj[k]||dist<adj[k].distance))adj[k]={ids:[a.id,b.id],f:frame.f,distance:dist,colors:[ca,cb]};''')
needle='contrast:Object.values(contrastWorst),requirement_coverage:coverage'
assert s.count(needle)==1;s=s.replace(needle,'contrast:Object.values(contrastWorst),border_margins:Object.values(borderWorst),requirement_coverage:coverage')
# Replace RGB setup/render only; ID-mask geometry remains unchanged.
a=s.index('function v4RGBSetup(s){');b=s.index('function v4Mask(f){',a)
s=s[:a]+'''// Finite world-tied floor reference. No high-frequency or repeated
// floor texture, no screen-space fiducials, shadow maps or PBR.
// The infinite mathematical support plane remains exclusively in the ID/physics
// pass. A finite RGB surface supplies lower-ground cues while leaving sky clean.
function v42FloorReference(s,env){
  if(!s.hasGround)return null;
  s.pose(0);s.bounds();
  let target=vec(s.cameraTarget),axis=s.camera.position.clone().sub(target);axis.y=0;
  if(axis.lengthSq()<1e-6)axis.set(0,0,1);axis.normalize();
  const right=new THREE.Vector3(axis.z,0,-axis.x);
  let r0=Infinity,r1=-Infinity,d0=Infinity,d1=-Infinity,world=new THREE.Box3();
  for(let f of [...Array(Math.ceil(N/4))].map((_,i)=>i*4).concat([N-1])){
    s.pose(f/FPS);s.bounds();
    for(const n of s.nodes.values())if(hardRole(n.o)&&s.visible(n)&&!n.box.isEmpty()){
      world.union(n.box);
      for(const q of v3corners(n.box)){
        const r=q.dot(right),d=q.dot(axis);r0=Math.min(r0,r);r1=Math.max(r1,r);d0=Math.min(d0,d);d1=Math.max(d1,d);
      }
    }
  }
  if(world.isEmpty())return null;
  const scale=Math.max(.5,world.getSize(new THREE.Vector3()).length());
  const sy=s.groundY;
  r0-=.55*scale;r1+=.55*scale;d0-=.22*scale;d1+=.75*scale;
  // Extend toward the viewer, never far into the upper sky. In orthographic
  // views solve the ground projection for a near edge below the viewport.
  s.pose(0);const mat=v3matrix(s.camera),rm=(r0+r1)/2;
  const point=(r,d)=>right.clone().multiplyScalar(r).addScaledVector(axis,d).setY(sy);
  if(s.camera.isOrthographicCamera){
    const y=v3point(point(rm,d1).toArray(),mat)[1], dy=v3point(point(rm,d1+1).toArray(),mat)[1]-y;
    if(dy>.001)d1=Math.max(d1,Math.min(d1+6*scale,d1+(H*1.08-y)/dy));
  }
  const w=r1-r0,d=d1-d0,g=new THREE.BufferGeometry();
  const pts=[point(r0,d0),point(r1,d0),point(r1,d1),point(r0,d1)];
  g.setAttribute("position",new THREE.Float32BufferAttribute(pts.flatMap(q=>q.toArray()),3));
  g.setAttribute("uv",new THREE.Float32BufferAttribute([0,0,1,0,1,1,0,1],2));
  g.setIndex([0,2,1,0,3,2]);g.computeVertexNormals();g.computeBoundingBox();
  const c=document.createElement("canvas");c.width=c.height=512;const ctx=c.getContext("2d");
  const rgb=v3rgb(env.ground_color??"neutral_ground");
  const color=delta=>"rgb("+rgb.map(v=>Math.round(clamp(v+delta,0,255))).join(",")+")";
  const nx=clamp(Math.ceil(w/Math.max(.2,scale*.19)),3,10),nz=clamp(Math.ceil(d/Math.max(.2,scale*.22)),3,12);
  // Broad, very mild panel tones and thin neutral seams. Static junctions
  // offer natural camera-reference features instead of woven aliasing.
  ctx.fillStyle=color(0);ctx.fillRect(0,0,512,512);
  for(let yy=0;yy<nz;yy++)for(let xx=0;xx<nx;xx++){
    ctx.fillStyle=color(((xx*17+yy*23+7)%5)-2);
    ctx.fillRect(xx*512/nx,yy*512/nz,512/nx+.5,512/nz+.5);
  }
  ctx.strokeStyle=color(-15);ctx.lineWidth=2.0;ctx.beginPath();
  for(let i=1;i<nx;i++){let k=i*512/nx;ctx.moveTo(k,0);ctx.lineTo(k,512);}
  for(let i=1;i<nz;i++){let k=i*512/nz;ctx.moveTo(0,k);ctx.lineTo(512,k);}
  ctx.stroke();
  const tex=new THREE.CanvasTexture(c);tex.colorSpace=THREE.SRGBColorSpace;
  const f=new THREE.Mesh(g,new THREE.MeshBasicMaterial({map:tex,color:0xffffff,toneMapped:false,side:THREE.DoubleSide}));
  f.visible=false;f.userData={nx,nz,world_extent:[r0,r1,d0,d1],reference:"finite neutral panel seams"};s.scene.add(f);return f;
}
function v4RGBSetup(s){
  if(s.v4RGB)return;
  const tex=v4Texture(),env=s.ir.environment;
  const hemi=new THREE.HemisphereLight(0xf5f7ff,0xd0d2ca,1.02),key=new THREE.DirectionalLight(0xffffff,1.05),fill=new THREE.DirectionalLight(0xe2ebf7,.42);
  key.position.set(4,7,5);fill.position.set(-5,3,-4);
  const lights=[hemi,key,fill];lights.forEach(x=>{x.visible=false;s.scene.add(x);});
  const sky=new THREE.Color(PALETTE[env.background??"neutral_sky"]);
  for(const m of s.meshes){
    const foreground=hardRole(s.nodes.get(m.owner).o);
    m.rgbMat=new THREE.MeshLambertMaterial({color:m.mat.color.clone(),map:foreground?tex:null,side:THREE.DoubleSide,toneMapped:false});
  }
  const floor=v42FloorReference(s,env);
  s.v4RGB={lights,sky,floor};
}
function v4Render(f,read=false){
  const s=instance;v4RGBSetup(s);s.pose(clamp(f,0,N-1)/FPS);
  const oldBg=s.scene.background,oldFloorVisible=s.floor?.visible,oldVis=s.meshes.map(m=>m.mesh.visible);
  for(const m of s.meshes){
    m.rgbMat.color.copy(m.mat.color);m.mesh.material=m.rgbMat;
    if(s.nodes.get(m.owner).o.ambient_rgb_hidden)m.mesh.visible=false;
  }
  s.scene.background=s.v4RGB.sky;if(s.floor)s.floor.visible=false;if(s.v4RGB.floor)s.v4RGB.floor.visible=true;
  for(const l of s.v4RGB.lights)l.visible=true;
  try{
    s.renderer.setRenderTarget(null);s.renderer.render(s.scene,s.camera);
    const png=s.canvas.toDataURL("image/png").split(",")[1];
    let rgb=null;if(read){rgb=new Uint8Array(W*H*4);const gl=s.renderer.getContext();gl.readPixels(0,0,W,H,gl.RGBA,gl.UNSIGNED_BYTE,rgb);}
    return {png,rgb};
  }finally{
    for(const [i,m] of s.meshes.entries()){m.mesh.material=m.mat;m.mesh.visible=oldVis[i];}
    if(s.floor)s.floor.visible=oldFloorVisible;if(s.v4RGB.floor)s.v4RGB.floor.visible=false;s.scene.background=oldBg;
    for(const l of s.v4RGB.lights)l.visible=false;
  }
}
'''+s[b:]
# CPU evidence accessors. Only read current in-memory state and geometry.
s+='''\nwindow.BAM42Probe={
 bounds:size=>geometry("plane",size).boundingBox.getSize(new THREE.Vector3()).toArray(),
 scene:()=>{let s=instance;v4RGBSetup(s);return {hasGround:s.hasGround,hasRGBFloor:!!s.v4RGB.floor,floor:s.v4RGB.floor?.userData??null,bg:s.v4RGB.sky.getHexString(),materials:s.meshes.map(m=>({id:m.owner,texture:!!m.rgbMat.map,role:s.nodes.get(m.owner).o.role}))};},
 mask:()=>Array.from(v4Mask(0))
};\n'''
p.write_text(s)
