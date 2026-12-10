import * as T from "../shared/three.module.js";
const cfg=await (await fetch("./config.json")).json(), b=cfg.block, p=cfg.params;
const W=960,H=544,FPS=24,N=124,ppu=80;
const canvas=document.querySelector("canvas");
const r=new T.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true,alpha:false});
r.setPixelRatio(1);r.setSize(W,H,false);r.outputColorSpace=T.SRGBColorSpace;r.toneMapping=T.NoToneMapping;
const scene=new T.Scene();scene.background=new T.Color(0x9bacb5);
const camera=new T.OrthographicCamera(-W/(2*ppu),W/(2*ppu),H/(2*ppu),-H/(2*ppu),.1,80);
camera.position.set(0,4.1,11);camera.lookAt(0,1,0);camera.updateMatrixWorld(true);camera.updateProjectionMatrix();
const amb=new T.AmbientLight(0xffffff,1.1),key=new T.DirectionalLight(0xffffff,1.8);key.position.set(-4,7,8);scene.add(amb,key);
const mat=(c)=>new T.MeshLambertMaterial({color:c});
function mesh(g,c,x,y,z,parent=scene,n=""){const m=new T.Mesh(g,typeof c==="number"?mat(c):c);m.position.set(x,y,z);m.name=n;parent.add(m);return m}
function box(w,h,d,x,y,z,c,parent=scene,n=""){return mesh(new T.BoxGeometry(w,h,d),c,x,y,z,parent,n)}
function sph(rad,x,y,z,c,parent=scene,n=""){return mesh(new T.SphereGeometry(rad,48,32),c,x,y,z,parent,n)}
function cyl(rt,rb,h,x,y,z,c,parent=scene,n=""){return mesh(new T.CylinderGeometry(rt,rb,h,32),c,x,y,z,parent,n)}
function group(parent=scene){const g=new T.Group();parent.add(g);return g}
function targetGroup(g){g.traverse(o=>{if(o.isMesh)o.userData.p10Target=true});return g}
function atPixel(x,y,worldY){
 const q=new T.Vector3(x/W*2-1,1-y/H*2,-.9).unproject(camera),t=new T.Vector3(x/W*2-1,1-y/H*2,.9).unproject(camera);
 const d=t.sub(q);return q.addScaledVector(d,(worldY-q.y)/d.y);
}
function atDepth(x,y,z){return new T.Vector3(x/W*2-1,1-y/H*2,z).unproject(camera)}
function pattern(c1,c2,kind="tiles"){
 const cv=document.createElement("canvas");cv.width=cv.height=128;const ctx=cv.getContext("2d");ctx.fillStyle=c1;ctx.fillRect(0,0,128,128);ctx.fillStyle=c2;
 if(kind==="stripes"){for(let x=0;x<128;x+=16)ctx.fillRect(x,0,5,128)}
 else{for(let y=0;y<128;y+=16)for(let x=0;x<128;x+=16)if((x/16+y/16)%2===0)ctx.fillRect(x,y,16,16)}
 const tx=new T.CanvasTexture(cv);tx.colorSpace=T.SRGBColorSpace;return tx;
}
const env=b.environment||b.scene;
const tableTop=.65;
const stageColor=b.stratum==="contrast"?(b.base_color===0xd8d1b4?0xc5c1a9:0x865b55):0xb6a88c;
const table=box(11,.18,7.2,0,tableTop-.09,1.0,stageColor,scene,"tabletop");
for(const x of [-4.5,4.5])for(const z of [-1.4,3.7])box(.19,.65,.19,x,.31,z,0x67584c);
box(24,.2,22,0,-.12,0,0x9ca6a0,scene,"floor");
box(22,8,.22,0,3.6,-4.4,0xc7d0cb,scene,"back wall");
const deco=group();
function plant(x,z,v){cyl(.34,.25,.55,x,tableTop+.27,z,0xae7961,deco);for(let i=0;i<5;i++){let l=sph(.34,x+.23*Math.cos(i*1.25),tableTop+.83+.08*(i%2),z+.23*Math.sin(i*1.25),v,deco);l.scale.set(.6,1.6,.55)}}
function shelf(x,z){box(2.1,.15,.7,x,1.36,z,0x686f70,deco);box(2.1,.15,.7,x,2.5,z,0x686f70,deco);for(let i=0;i<4;i++)box(.34,.55+(i%2)*.2,.44,x-.73+i*.49,1.7+(i%2)*.1,z, [0xaf6d53,0x4e7995,0xc9bb96,0x71907b][i],deco);}
function bowl(x,z,col){cyl(.65,.38,.30,x,tableTop+.14,z,col,deco);const rim=new T.TorusGeometry(.6,.045,12,48);let m=mesh(rim,0xd4c7b8,x,tableTop+.30,z,deco);m.rotation.x=-Math.PI/2}
function frame(x,y,z,col){box(1.25,.83,.06,x,y,z,0x79604e,deco);box(1.08,.66,.07,x,y,z+.05,col,deco)}
function rackets(x,z){for(let i=0;i<2;i++){let q=mesh(new T.TorusGeometry(.46,.045,12,40),i?0x455c88:0x68584a,x+i*.75,1.47,z,deco);q.rotation.z=(i?.20:-.20);let h=box(.095,.85,.055,x+i*.75, .83,z,0x9b816e,deco);h.rotation.z=i?.20:-.20}}
if(["kitchen","market","pantry"].includes(env)){for(let i=0;i<3;i++){box(2.2,.85,.7,-3.2+i*3.1,1.08,-3.55,0x8f877a,deco);box(2.3,.10,.77,-3.2+i*3.1,1.54,-3.55,0xe0d7bf,deco)}bowl(-3.1,-1.2,0xc5bea6);bowl(3.35,-1.4,0x567b91);for(let i=0;i<3;i++)sph(.24,-3.45+i*.3,1.02,-1.2,0x70a745,deco);plant(3.5,-3,0x6c9b65)}
else if(["bowling","sports","gym"].includes(env)){box(5.4,.18,.65,0,1,-3.0,0x687b8e,deco);for(let i=0;i<5;i++){let q=cyl(.13,.23,.82,-1.5+i*.75,1.50,-3.0,0xe6d9c3,deco);q.rotation.z=.1*(i%2)}rackets(-3.8,-1.9);for(let i=0;i<3;i++)sph(.28,2.5+i*.6,.95,-1.6, [0x607693,0xcec17f,0x6a896b][i],deco)}
else if(["workshop","laboratory","conveyor","pottery"].includes(env)){shelf(-3.2,-3.1);shelf(3.0,-3.15);for(let i=0;i<3;i++)cyl(.24,.27,.51,-2.7+i*.62,.92,-1.5,0xb7a99c,deco);for(let i=0;i<3;i++)box(.61,.50,.60,2.4+i*.67,.9,-1.4,0x677f8d,deco);bowl(0,-2.4,0x8e7461)}
else if(["gallery","studio"].includes(env)){for(let i=0;i<3;i++){box(.87,1.3,.87,-3+i*3,1.3,-2.6,0xd2c6b3,deco);let q=sph(.42,-3+i*3,2.38,-2.6,[0xb8a79b,0x697a84,0x8f8b7f][i],deco);q.scale.set(.7,1.1,.7);frame(-3+i*3,3.1,-4.1,0xb9a991)}}
else if(["garden"].includes(env)){for(let i=0;i<5;i++)plant(-3.6+i*1.8,-2.0,0x65965f);box(9,.11,.22,0,1.5,-3.3,0xb28c60,deco)}
else{for(let i=0;i<3;i++)frame(-3+i*3,2.86,-4.1,[0x809da7,0xb5aa9b,0xa4b09f][i]);for(let i=0;i<4;i++)box(.7,.55,.6,-3.2+i*.74,.92,-1.5,[0xa68367,0x7199a1,0xcbbd82,0x8d9e89][i],deco);plant(3.4,-2,0x6c9163)}
const movingBg=[];
if(b.stratum==="moving_texture"){const tx=pattern("#b3babc","#879d9f","stripes");let q=box(10.6,1.2,.08,0,2.2,-3.25,new T.MeshLambertMaterial({map:tx}),deco);movingBg.push(q);for(let i=0;i<7;i++){let q=box(.28,.92,.15,-4.2+i*1.4,1.9,-2.9,0x809397,deco);q.userData.initialX=q.position.x;movingBg.push(q)}}
let hero=null,occluder=null,state=null,basePos=null;
if(b.probe==="E1"){
 const radius=p.diameter/(2*ppu);const material=new T.MeshBasicMaterial({color:b.base_color,toneMapped:false});
 hero=sph(radius,0,0,0,material,scene,"p10_target");hero.userData.p10Target=true;
 // The exact circular target silhouette is common. Semantic context and identity
 // vary by block, and distractor geometry is genuine fixed 3D.
 if(b.event_type==="occlude"){occluder=box(1.42,1.42,.05,0,0,0,0x9da3a3,scene,"moving occlusion panel");occluder.quaternion.copy(camera.quaternion);occluder.visible=false;}
} else if(b.probe==="E2"){
 hero=group();hero.name="p10_semantic_assembly";
 const col=b.color||0x9f927c;
 // Large opaque front surface; its face occupies an internal, well-conditioned ROI.
 const panel=box(3.85,2.45,.12,0,1.95,1.35,col,hero,"p10_target_surface");panel.userData.p10Target=true;
 if(b.scene==="suitcase"){box(4.0,2.57,.72,0,1.95,.95,0x364c65,hero);for(const x of [-1.51,1.51]){let wh=cyl(.26,.26,.23,x,.60,1.18,0x33393a,hero);wh.rotation.z=Math.PI/2}box(.16,.7,.16,-.55,3.44,.95,0x666e72,hero);box(.16,.7,.16,.55,3.44,.95,0x666e72,hero);box(1.24,.14,.18,0,3.79,.95,0x555c63,hero)}
 else if(b.scene==="cabinet"||b.scene==="appliance"){box(4.02,2.6,.9,0,1.96,.9,0x756c5b,hero);box(.13,.78,.15,1.65,2.05,1.51,0xa9a8a0,hero);for(const x of [-1.65,1.65])box(.18,.27,.55,x,.58,1,0x605b50,hero)}
 else if(b.scene==="chest"||b.scene==="crate"){box(4.03,2.54,.86,0,1.96,.91,0x755946,hero);box(4.15,.18,1.0,0,3.28,.90,0x8f6d4e,hero);for(const x of [-1.76,1.76])box(.18,2.45,.14,x,1.96,1.50,0x645444,hero)}
 else {box(4.00,2.59,.45,0,1.95,1.04,0x776f60,hero);box(.12,.16,.5,-1.5,.64,1.1,0x555855,hero);box(.12,.16,.5,1.5,.64,1.1,0x555855,hero)}
} else {
 hero=group();const detailed=p.identity==="detailed",s=b.scene,white=0xe5ded0,wood=0xad8057,blue=0x587d9c;
 if(s==="sheep"){
  let body=sph(1,0,1.7,1.0,white,hero);body.scale.set(1.8,1.02,.90);
  if(detailed){let head=sph(.55,1.50,1.99,1.08,0x55504b,hero);head.scale.set(.95,1.1,.8);for(const z of [.78,1.36]){let ear=sph(.23,1.63,2.45,z,0x615953,hero);ear.scale.set(.75,.6,1.55)}for(const x of [-1.0,1.0])for(const z of [.52,1.48]){cyl(.14,.16,.80,x,.88,z,0x79706a,hero);cyl(.15,.16,.14,x,.45,z,0x484643,hero)}}
 }else if(s==="chair"){
  if(detailed){box(2.4,.22,2.2,0,1.34,1,wood,hero);box(2.4,1.64,.20,0,2.23,.03,wood,hero);for(const x of [-.98,.98])for(const z of [.19,1.81])box(.19,1.12,.19,x,.71,z,wood,hero)}
  else box(2.4,2.70,2.2,0,1.58,1,wood,hero)
 }else if(s==="suitcase"){
  box(2.85,2.14,1.0,0,1.77,1,blue,hero);
  if(detailed){for(const x of [-1.1,1.1]){let q=cyl(.27,.27,.26,x,.55,1,0x33393a,hero);q.rotation.z=Math.PI/2}box(.16,.82,.16,-.48,3.20,1,0x626a71,hero);box(.16,.82,.16,.48,3.20,1,0x626a71,hero);box(1.13,.16,.18,0,3.63,1,0x4a5359,hero);box(.07,2.1,.035,.0,1.77,1.52,0x8499aa,hero)}
 }else{
  let q=sph(1.15,0,1.68,1,0x9babaa,hero);q.scale.set(1.36,.95,1.0);
  if(detailed){cyl(.57,.76,.18,0,2.76,1,0x869b9a,hero);sph(.18,0,2.94,1,0x7e9695,hero);let sp=cyl(.25,.43,1.27,1.47,2.03,1,0x9babaa,hero);sp.rotation.z=-.75;let h=mesh(new T.TorusGeometry(.68,.13,16,48),0x9babaa,-1.41,1.78,1,hero);h.scale.set(.86,1.05,1)}
 }
 targetGroup(hero)
}
function seek(t){
 let i=Math.max(0,Math.min(N-1,Math.round(t*FPS)));
 for(const q of movingBg)if(q.userData.initialX!==undefined)q.position.x=q.userData.initialX+.36*Math.sin(i/20+q.userData.initialX);
 if(b.probe==="E1"){
   let cx=Math.round(230+500*i/(N-1)),cy=340;
   let event=p.duration>0&&i>=b.event_start&&i<b.event_start+p.duration;
   const rr=p.diameter/(2*ppu);basePos=atPixel(cx,cy,tableTop+rr);
   hero.position.copy(basePos);hero.material.color.setHex(b.base_color);
   if(event&&b.event_type==="lift")hero.position.add(new T.Vector3(0,48/ppu/Math.abs(camera.matrixWorld.elements[5]),0));
   if(event&&b.event_type==="shift")hero.position.x+=48/ppu;
   if(event&&b.event_type==="color")hero.material.color.setHex(b.alt_color);
   if(occluder){occluder.visible=event;let q=hero.position.clone().project(camera);q.z-=.045;occluder.position.copy(q.unproject(camera));}
   let q=hero.position.clone().project(camera);
   state={frame:i,event,base_center:[cx,cy],expected_center:[(q.x+1)*W/2,(1-q.y)*H/2],diameter:p.diameter,event_type:b.event_type,color:event&&b.event_type==="color"?b.alt_color:b.base_color}
 }else{
   hero.position.x=b.probe==="ID"&&b.scene==="suitcase"?-.5+i/(N-1):.15*Math.sin(i/42);
   state={frame:i}
 }
 r.render(scene,camera)
}
window.reconstruction={pause(){},seek,getTargetState(){return state}};
seek(0);
