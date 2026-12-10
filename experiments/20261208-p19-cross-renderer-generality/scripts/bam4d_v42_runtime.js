// BAM-4D v2: role-aware generic union masks, deterministic support snap, bounded margins. No assets, executable IR, or task templates.
import * as THREE from "/three.module.js";
export const W=960,H=544,FPS=24,N=124,T=N/FPS,GRID=16,TGRID=4;
export const PALETTE={
  red:0xe52b39,orange:0xf47e24,yellow:0xffd53d,lime:0x9acb32,green:0x27b34d,teal:0x139c97,
  cyan:0x16cfe5,blue:0x3263df,navy:0x223d7e,purple:0x8048c9,pink:0xf04fa9,white:0xf1f3f3,
  black:0x272a34,gray:0x828991,brown:0x975735,tan:0xd5b481,silver:0xb4c2d0,cream:0xffe8ba,
  neutral_sky:0xd4d8dc,neutral_ground:0xc2c6ca,
};
const TYPES=new Set(["box","sphere","cylinder","capsule","cone","plane","composite"]);
const ROLES=new Set(["hero","group_part","prop_or_portal"]);
const HARD_DIA=32,HARD_FRAMES=8,OCC_MAX=.90,DECLARED_OCC=.85,SAT_DIA=64,SAT_FRAMES=16;
const supportOf=o=>o.rest_on??(o.grounded===true?"ground":o.support);
const liquid=o=>o.non_solid==="liquid";
const hardRole=o=>o.role==="hero"||o.role==="group_part";
const ETYPES=new Set(["contact","motion","state","appear","disappear","occlusion","deform","split","camera","bounce","flight","hold"]);
const isnum=x=>typeof x==="number"&&Number.isFinite(x);
const isv=x=>Array.isArray(x)&&x.length===3&&x.every(isnum);
const posv=x=>isv(x)&&x.every(v=>v>0&&v<=1000);
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const lerp=(a,b,u)=>a+(b-a)*u;
const vec=(a=[0,0,0])=>new THREE.Vector3(...a);
const idpat=/^[A-Za-z][A-Za-z0-9_-]{0,31}$/;
const iscolor=c=>Object.hasOwn(PALETTE,c);
const inwin=(t,w)=>t>=w[0]-1e-8&&t<w[1]-1e-8;
const windows=(v)=>Array.isArray(v)&&v.every(w=>Array.isArray(w)&&w.length===2&&isnum(w[0])&&isnum(w[1])&&w[0]>=0&&w[1]<=5.168&&w[1]>w[0]);
const timeok=x=>isnum(x)&&x>=0&&x<=5.168;
const round=x=>Number(x.toFixed(4));
// Smoothstep is exactly flat above saturation, with zero slope at both endpoints.
const cap=(x,limit)=>{let u=clamp(x/limit,0,1);return u*u*(3-2*u);};
function requireKeys(o,allowed,path,errors){
  if(!o||typeof o!=="object"||Array.isArray(o)){errors.push({code:"object",path});return false;}
  for(const k of Object.keys(o))if(!allowed.has(k))errors.push({code:"unknown_field",path:path+"/"+k});
  return true;
}
const keySet=s=>new Set(s.split(" "));
const nodeKeys=keySet("id label type size pos rot scale color_id role group_id grounded rest_on parent parts keyframes motion support windows airborne inside collision non_solid visible allow_overlap ambient_kind ambient_rgb_hidden");
const partKeys=keySet("id type size pos rot scale color_id spin keyframes");
const frameKeys=keySet("t_sec pos rot scale visible color_id ease");
const eventKeys=keySet("id type subjects start_sec end_sec at_sec evidence effects");
const effectKeys=keySet("target visible color_id scale offset ramp_sec");
const camKeys=keySet("mode pos target fov span keyframes track");
const camFrameKeys=keySet("t_sec pos target fov span ease");
function validateIR(ir){
  let e=[];
  const ck=(b,code,path,extra={})=>{if(!b)e.push({code,path,...extra});};
  if(!requireKeys(ir,keySet("version duration_sec environment objects camera events"),"",e))return e;
  ck(ir.version==="bam4d-2","version","/version");
  ck(isnum(ir.duration_sec)&&Math.abs(ir.duration_sec-T)<.002,"duration","/duration_sec",{want:5.167});
  if(requireKeys(ir.environment,keySet("ground ground_y ground_color background"),"/environment",e)){
    let x=ir.environment;
    if(x.ground!==undefined)ck(typeof x.ground==="boolean","bool","/environment/ground");
    if(x.ground_y!==undefined)ck(isnum(x.ground_y),"number","/environment/ground_y");
    for(let k of ["ground_color","background"])if(x[k]!==undefined)ck(iscolor(x[k]),"color","/environment/"+k);
  }
  let ids=new Set(),objs=ir.objects;
  ck(Array.isArray(objs)&&objs.length>0&&objs.length<=64,"objects_1_to_64","/objects");
  if(!Array.isArray(objs))return e;
  let parts=0;
  objs.forEach((o,i)=>{
    let p="/objects/"+i;
    if(!requireKeys(o,nodeKeys,p,e))return;
    ck(typeof o.id==="string"&&idpat.test(o.id)&&!ids.has(o.id),"unique_id",p+"/id");
    ids.add(o.id);
    ck(typeof o.label==="string"&&o.label.length>0&&o.label.length<=72&&!/[\r\n<>]/.test(o.label),"short_label",p+"/label");
    ck(TYPES.has(o.type),"geometry",p+"/type");
    ck(o.type==="composite"||posv(o.size),"positive_size",p+"/size");
    ck(isv(o.pos),"vec3",p+"/pos"); if(isv(o.pos))ck(o.pos.every(v=>Math.abs(v)<=1000),"position_range",p+"/pos");
    ck(iscolor(o.color_id),"color",p+"/color_id");
    ck(ROLES.has(o.role),"role",p+"/role");
    if(o.role==="group_part")ck(typeof o.group_id==="string"&&idpat.test(o.group_id),"group_id",p+"/group_id");
    else if(o.group_id!==undefined)ck(false,"group_id_only_for_group_part",p+"/group_id");
    if(o.grounded!==undefined)ck(typeof o.grounded==="boolean","bool",p+"/grounded");
    if(o.grounded&&o.rest_on!==undefined)ck(false,"mutually_exclusive_snap",p+"/rest_on");
    if(o.grounded&&ir.environment?.ground===false)ck(false,"snap_no_ground",p+"/grounded");
    if((o.grounded||o.rest_on)&&o.support!==undefined)ck(supportOf(o)===o.support,"snap_support_conflict",p+"/support");
    if(o.rot!==undefined)ck(isv(o.rot),"vec3",p+"/rot");
    if(o.scale!==undefined)ck(posv(o.scale),"positive_scale",p+"/scale");
    if(o.visible!==undefined)ck(typeof o.visible==="boolean","bool",p+"/visible");
    if(o.windows!==undefined)ck(windows(o.windows)&&o.windows.length>0,"windows",p+"/windows");
    if(o.airborne!==undefined)ck(windows(o.airborne),"windows",p+"/airborne");
    if(o.collision!==undefined)ck(["solid","none"].includes(o.collision),"collision",p+"/collision");
    if(o.non_solid!==undefined)ck(["liquid","reflection","flexible","effect","field"].includes(o.non_solid),"non_solid_reason",p+"/non_solid");
    if(o.collision==="none"&&hardRole(o))ck(["liquid","reflection","flexible","effect","field"].includes(o.non_solid),"non_solid_reason",p+"/non_solid");
    if(o.parts!==undefined){
      ck(o.type==="composite"&&Array.isArray(o.parts)&&o.parts.length<=48,"parts",p+"/parts");
      if(Array.isArray(o.parts))o.parts.forEach((q,j)=>{
        parts++;let u=p+"/parts/"+j;
        if(!requireKeys(q,partKeys,u,e))return;
        ck(TYPES.has(q.type)&&q.type!=="composite","primitive",u+"/type");
        ck(posv(q.size),"positive_size",u+"/size");ck(isv(q.pos),"vec3",u+"/pos");
        if(q.rot!==undefined)ck(isv(q.rot),"vec3",u+"/rot");
        if(q.scale!==undefined)ck(posv(q.scale),"positive_scale",u+"/scale");
        if(q.color_id!==undefined)ck(iscolor(q.color_id),"color",u+"/color_id");
        if(q.id!==undefined)ck(typeof q.id==="string"&&idpat.test(q.id),"part_id",u+"/id");
        if(q.spin!==undefined&&requireKeys(q.spin,keySet("axis deg_per_sec"),u+"/spin",e)){
          ck(["x","y","z"].includes(q.spin.axis)&&isnum(q.spin.deg_per_sec)&&Math.abs(q.spin.deg_per_sec)<=1440,"spin",u+"/spin");
        }
        if(q.keyframes!==undefined){
          ck(Array.isArray(q.keyframes)&&q.keyframes.length<=24,"part_keyframes",u+"/keyframes");
          let last=-1;if(Array.isArray(q.keyframes))q.keyframes.forEach((v,j)=>{
            let a=u+"/keyframes/"+j;if(!requireKeys(v,keySet("t_sec pos rot scale ease"),a,e))return;
            ck(timeok(v.t_sec)&&v.t_sec>last,"ordered_time",a+"/t_sec");last=v.t_sec;
            for(let k of ["pos","rot"])if(v[k]!==undefined)ck(isv(v[k]),"vec3",a+"/"+k);
            if(v.scale!==undefined)ck(posv(v.scale),"positive_scale",a+"/scale");
            if(v.ease!==undefined)ck(["linear","smooth","step"].includes(v.ease),"ease",a+"/ease");
          });
        }
      });
    }
    if(o.type!=="composite")parts++;
    if(o.keyframes!==undefined){
      ck(Array.isArray(o.keyframes)&&o.keyframes.length<=80,"keyframes",p+"/keyframes");
      let last=-1;
      if(Array.isArray(o.keyframes))o.keyframes.forEach((k,j)=>{
        let u=p+"/keyframes/"+j;
        if(!requireKeys(k,frameKeys,u,e))return;
        ck(timeok(k.t_sec)&&k.t_sec>last,"ordered_time",u+"/t_sec");last=k.t_sec;
        for(let v of ["pos","rot"])if(k[v]!==undefined)ck(isv(k[v]),"vec3",u+"/"+v);
        if(k.scale!==undefined)ck(posv(k.scale),"positive_scale",u+"/scale");
        if(k.color_id!==undefined)ck(iscolor(k.color_id),"color",u+"/color_id");
        if(k.visible!==undefined)ck(typeof k.visible==="boolean","bool",u+"/visible");
        if(k.ease!==undefined)ck(["linear","smooth","step"].includes(k.ease),"ease",u+"/ease");
      });
    }
    if(o.motion!==undefined&&requireKeys(o.motion,keySet("type path orient start_sec end_sec velocity gravity restitution floor_y"),p+"/motion",e)){
      let m=o.motion;
      ck(["follow_path","projectile","bounce"].includes(m.type),"motion_type",p+"/motion/type");
      if(m.type==="follow_path"){
        ck(Array.isArray(m.path)&&m.path.length>=2&&m.path.length<=80,"path",p+"/motion/path");
        let last=-1;
        if(Array.isArray(m.path))m.path.forEach((v,j)=>{ck(v&&timeok(v.t_sec)&&v.t_sec>last&&isv(v.pos),"path_point",p+"/motion/path/"+j);last=v?.t_sec;});
      }else{
        ck(timeok(m.start_sec)&&timeok(m.end_sec)&&m.end_sec>m.start_sec,"motion_window",p+"/motion");
        ck(isv(m.velocity),"vec3",p+"/motion/velocity");
        if(m.gravity!==undefined)ck(isnum(m.gravity)&&m.gravity>=0&&m.gravity<=100,"gravity",p+"/motion/gravity");
        if(m.restitution!==undefined)ck(isnum(m.restitution)&&m.restitution>=0&&m.restitution<=1,"restitution",p+"/motion/restitution");
        if(m.floor_y!==undefined)ck(isnum(m.floor_y),"number",p+"/motion/floor_y");
      }
    }
  });
  ck(parts<=320,"primitive_budget","/objects",{max:320});
  for(let [i,o] of objs.entries()){
    if(!o||typeof o!=="object")continue;
    for(let k of ["parent","inside","rest_on"])if(o[k]!==undefined)ck(ids.has(o[k])&&o[k]!==o.id,"reference","/objects/"+i+"/"+k);
    if(o.support!==undefined)ck(["ground","free"].includes(o.support)||ids.has(o.support)&&o.support!==o.id,"support_reference","/objects/"+i+"/support");
    if(o.allow_overlap!==undefined)ck(Array.isArray(o.allow_overlap)&&o.allow_overlap.every(v=>ids.has(v)&&v!==o.id),"overlap_reference","/objects/"+i+"/allow_overlap");
    if(o.type==="composite")ck((o.parts?.length||0)>0||objs.some(q=>q?.parent===o.id),"empty_composite","/objects/"+i);
    let seen=new Set([o.id]),parent=o.parent;
    while(parent&&ids.has(parent)){
      if(seen.has(parent)){e.push({code:"parent_cycle",path:"/objects/"+i+"/parent"});break;}
      seen.add(parent);parent=objs.find(q=>q?.id===parent)?.parent;
    }
    if(hardRole(o)&&!o.parent&&!liquid(o)&&o.non_solid===undefined&&supportOf(o)===undefined&&!o.inside)
      ck(false,"declare_support","/objects/"+i+"/grounded",{want:"grounded:true, rest_on ID, inside ID, or support:free"});
  }
  ck(objs.some(o=>o&&hardRole(o)),"at_least_one_hero_or_group","/objects");
  // Dependencies include the hierarchy and moving support surfaces; forbid self/descendant/cyclic snap.
  let byId=new Map(objs.filter(o=>o&&typeof o==="object").map(o=>[o.id,o])), visiting=new Set(),done=new Set();
  const visit=id=>{
    if(done.has(id)||!byId.has(id))return;
    if(visiting.has(id)){e.push({code:"support_dependency_cycle",path:"/objects",id});return;}
    visiting.add(id);let o=byId.get(id);
    for(let x of [o.parent,o.rest_on])if(x)visit(x);
    visiting.delete(id);done.add(id);
  };
  for(let id of byId.keys())visit(id);
  let c=ir.camera;
  if(requireKeys(c,camKeys,"/camera",e)){
    ck(isv(c.pos)&&isv(c.target),"camera_pose","/camera");
    if(c.mode!==undefined)ck(["perspective","orthographic"].includes(c.mode),"camera_mode","/camera/mode");
    if(c.fov!==undefined)ck(isnum(c.fov)&&c.fov>=15&&c.fov<=90,"fov","/camera/fov");
    if(c.span!==undefined)ck(isnum(c.span)&&c.span>0&&c.span<=1000,"span","/camera/span");
    if(c.track!==undefined)ck(ids.has(c.track),"reference","/camera/track");
    let last=-1;
    if(c.keyframes!==undefined){
      ck(Array.isArray(c.keyframes)&&c.keyframes.length<=80,"camera_keys","/camera/keyframes");
      if(Array.isArray(c.keyframes))c.keyframes.forEach((k,j)=>{
        let p="/camera/keyframes/"+j;if(!requireKeys(k,camFrameKeys,p,e))return;
        ck(timeok(k.t_sec)&&k.t_sec>last,"ordered_time",p+"/t_sec");last=k.t_sec;
        for(let v of ["pos","target"])if(k[v]!==undefined)ck(isv(k[v]),"vec3",p+"/"+v);
        if(k.fov!==undefined)ck(isnum(k.fov)&&k.fov>=15&&k.fov<=90,"fov",p+"/fov");
        if(k.span!==undefined)ck(isnum(k.span)&&k.span>0,"span",p+"/span");
        if(k.ease!==undefined)ck(["linear","smooth","step"].includes(k.ease),"ease",p+"/ease");
      });
    }
  }
  let events=ir.events,eids=new Set();
  ck(Array.isArray(events)&&events.length>=1&&events.length<=64,"events_1_to_64","/events");
  if(Array.isArray(events))events.forEach((q,i)=>{
    let p="/events/"+i;if(!requireKeys(q,eventKeys,p,e))return;
    ck(typeof q.id==="string"&&idpat.test(q.id)&&!eids.has(q.id),"event_id",p+"/id");eids.add(q.id);
    ck(ETYPES.has(q.type),"event_type",p+"/type");
    ck(Array.isArray(q.subjects)&&q.subjects.length>0&&q.subjects.every(v=>ids.has(v))&&new Set(q.subjects).size===q.subjects.length,"event_subjects",p+"/subjects");
    if(q.type==="contact")ck(q.subjects?.length===2,"contact_pair",p+"/subjects");
    ck(timeok(q.start_sec)&&timeok(q.end_sec)&&q.end_sec>q.start_sec,"event_window",p);
    if(q.at_sec!==undefined)ck(timeok(q.at_sec)&&q.at_sec>=q.start_sec&&q.at_sec<q.end_sec,"event_at",p+"/at_sec");
    if(q.evidence!==undefined)ck(Array.isArray(q.evidence)&&q.evidence.length>0&&q.evidence.every(v=>ids.has(v)),"event_evidence",p+"/evidence");
    if(q.effects!==undefined){
      ck(Array.isArray(q.effects)&&q.effects.length<=64,"effects",p+"/effects");
      if(Array.isArray(q.effects))q.effects.forEach((v,j)=>{
        let u=p+"/effects/"+j;if(!requireKeys(v,effectKeys,u,e))return;
        ck(ids.has(v.target),"reference",u+"/target");
        if(v.visible!==undefined)ck(typeof v.visible==="boolean","bool",u+"/visible");
        if(v.color_id!==undefined)ck(iscolor(v.color_id),"color",u+"/color_id");
        if(v.scale!==undefined)ck(posv(v.scale),"positive_scale",u+"/scale");
        if(v.offset!==undefined)ck(isv(v.offset),"vec3",u+"/offset");
        if(v.ramp_sec!==undefined)ck(isnum(v.ramp_sec)&&v.ramp_sec>=0&&v.ramp_sec<=T,"ramp",u+"/ramp_sec");
      });
    }
  });
  return e.slice(0,100);
}
function track(initial,keys,prop,t){
  let a={t_sec:0,value:initial,ease:"linear"},b=null;
  for(let k of keys||[]){
    if(k[prop]===undefined)continue;
    if(k.t_sec<=t+1e-9)a={t_sec:k.t_sec,value:k[prop],ease:k.ease};
    else{b={t_sec:k.t_sec,value:k[prop],ease:k.ease};break;}
  }
  if(!b||b.ease==="step"||typeof a.value==="string"||typeof a.value==="boolean")return Array.isArray(a.value)?a.value.slice():a.value;
  let u=clamp((t-a.t_sec)/Math.max(b.t_sec-a.t_sec,1e-9),0,1);
  if(b.ease==="smooth")u=u*u*(3-2*u);
  return Array.isArray(a.value)?a.value.map((v,i)=>lerp(v,b.value[i],u)):lerp(a.value,b.value,u);
}
function geometry(type,size){
  let [x,y,z]=size,g;
  if(type==="box")g=new THREE.BoxGeometry(1,1,1);
  if(type==="sphere")g=new THREE.SphereGeometry(.5,16,12);
  if(type==="cylinder")g=new THREE.CylinderGeometry(.5,.5,1,16);
  if(type==="cone")g=new THREE.ConeGeometry(.5,1,16);
  if(type==="capsule")g=new THREE.CapsuleGeometry(.5,1,6,12);
  if(type==="plane"){
    // Size is always [width,height,depth]. The narrow unique axis is normal.
    const d=[x,y,z],a=[0,1,2].sort((i,j)=>d[i]-d[j]);
    if(d[a[0]]>0.2*d[a[1]])throw Error("ambiguous_planarity: declare a unique thin normal axis");
    if(a[0]===2)g=new THREE.PlaneGeometry(x,y);
    else if(a[0]===1){g=new THREE.PlaneGeometry(x,z);g.rotateX(-Math.PI/2);}
    else {g=new THREE.PlaneGeometry(z,y);g.rotateY(Math.PI/2);}
    g.computeBoundingBox();return g;
  }
  if(!g)throw Error("unsupported primitive "+type);
  g.computeBoundingBox();let s=g.boundingBox.getSize(new THREE.Vector3());
  g.scale(x/Math.max(s.x,1e-9),type==="plane"?1:y/Math.max(s.y,1e-9),z/Math.max(s.z,1e-9));g.computeBoundingBox();
  return g;
}
function applyPose(obj,p,r,s){
  obj.position.fromArray(p);obj.rotation.set(...r.map(x=>x*Math.PI/180));obj.scale.fromArray(s);
}
function v4PartPose(m,t){
  const q=m.spec;if(!q)return;
  const k=q.keyframes||[],pos=track([0,0,0],k,"pos",t),rot=track([0,0,0],k,"rot",t),sc=track([1,1,1],k,"scale",t);
  const angle=q.spin?q.spin.deg_per_sec*t:0,base=q.pos||[0,0,0],baseScale=q.scale||[1,1,1];
  applyPose(m.mesh,base.map((v,i)=>v+pos[i]),q.rot||[0,0,0],baseScale.map((v,i)=>v*sc[i]));
  if(rot.some(x=>x!==0))m.mesh.quaternion.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(...rot.map(x=>x*Math.PI/180))));
  if(q.spin){const a=new THREE.Vector3(q.spin.axis==="x"?1:0,q.spin.axis==="y"?1:0,q.spin.axis==="z"?1:0);m.mesh.quaternion.multiply(new THREE.Quaternion().setFromAxisAngle(a,angle*Math.PI/180));}
  m.partPose=[...pos,...rot,...sc,angle];
}
function v4PartDelta(a,b){
  if(!a||!b)return 0;
  let turn=0;for(let i=0;i<Math.min(a.length,b.length);i++)turn=Math.max(turn,Math.abs(a[i]-b[i])*(i%10<3?50:i%10>=6&&i%10<9?30:1));return turn;
}
function ballistic(p,m,t,bottomOffset,groundY){
  let dt=clamp(t-m.start_sec,0,m.end_sec-m.start_sec),[vx,vy,vz]=m.velocity,g=m.gravity??9.8;
  let x=p[0]+vx*dt,z=p[2]+vz*dt,y=p[1]+vy*dt-.5*g*dt*dt;
  if(m.type==="projectile")return [x,y,z];
  let floor=(m.floor_y??groundY)-bottomOffset,elapsed=dt,cur=Math.max(p[1],floor),v=vy,rest=m.restitution??.65;
  if(g===0)return [x,Math.max(floor,cur+v*elapsed),z];
  for(let i=0;i<40;i++){
    let h=Math.max(0,cur-floor),hit=(v+Math.sqrt(v*v+2*g*h))/g;
    if(hit>elapsed||hit<0){y=cur+v*elapsed-.5*g*elapsed*elapsed;break;}
    elapsed-=hit;v=-(v-g*hit)*rest;cur=floor;
    if(v<.015||elapsed<1e-8){y=floor;break;}
    if(i===39)y=floor;
  }
  return [x,Math.max(floor,y),z];
}
function boxGap(a,b){
  if(!a||!b||a.isEmpty()||b.isEmpty())return Infinity;
  return Math.hypot(...["x","y","z"].map(k=>Math.max(a.min[k]-b.max[k],b.min[k]-a.max[k],0)));
}
function overlapDepth(a,b){
  if(!a||!b||a.isEmpty()||b.isEmpty())return {depth:0,ratio:0,edge:0};
  let va=a.getSize(new THREE.Vector3()),vb=b.getSize(new THREE.Vector3());
  let edge=Math.min(va.x,va.y,va.z,vb.x,vb.y,vb.z);
  let depth=Math.max(0,Math.min(...["x","y","z"].map(k=>Math.min(a.max[k],b.max[k])-Math.max(a.min[k],b.min[k]))));
  return {depth,edge,ratio:edge>1e-8?depth/edge:0};
}
class Checks{
  constructor(){this.data=new Map();}
  add(key,margin,detail={}){
    if(!Number.isFinite(margin))margin=-10;
    let q=this.data.get(key)||{key,n:0,failed:0,min_margin:Infinity,example:null};
    q.n++;if(margin<-1e-6)q.failed++;
    if(margin<q.min_margin){q.min_margin=margin;q.example=detail;}
    this.data.set(key,q);
  }
  finish(){
    let q=[...this.data.values()].map(x=>({...x,min_margin:round(x.min_margin)}));
    let errors=q.filter(v=>v.failed>0).sort((a,b)=>a.min_margin-b.min_margin||a.key.localeCompare(b.key));
    let score=q.length?q.reduce((s,v)=>s+clamp((v.min_margin+1)/2,0,1),0)/q.length:0;
    return {pass:errors.length===0,groups:q.length,failed_groups:errors.length,score:round(score),
      min_margin:q.length?Math.min(...q.map(x=>x.min_margin)):null,assertions:q,errors:errors.map(v=>({code:v.key,margin:v.min_margin,...v.example}))};
  }
}
export class BAMScene{
  constructor(ir,canvas){
    this.ir=ir;this.canvas=canvas;this.nodes=new Map();this.meshes=[];this.groundY=ir.environment?.ground_y??0;
    this.hasGround=ir.environment?.ground!==false;this.scene=new THREE.Scene();
    this.bg=new THREE.Color(PALETTE[ir.environment?.background??"neutral_sky"]);this.scene.background=this.bg;
    this.triggers=new Map();this.ids=new Map();this.role=new Map();
    for(let [i,o] of ir.objects.entries()){
      let g=new THREE.Group(),role=o.role;
      let n={o,g,role,index:i+1,ownMeshes:[],ancestors:[],desc:[o.id],box:new THREE.Box3(),state:null};
      this.nodes.set(o.id,n);this.ids.set(i+1,o.id);this.role.set(o.id,role);
    }
    for(let n of this.nodes.values()){
      let p=n.o.parent;
      while(p){n.ancestors.push(p);this.nodes.get(p).desc.push(n.o.id);p=this.nodes.get(p).o.parent;}
      (n.o.parent?this.nodes.get(n.o.parent).g:this.scene).add(n.g);
      let specs=n.o.type==="composite"?(n.o.parts||[]):[{type:n.o.type,size:n.o.size,pos:[0,0,0],color_id:n.o.color_id}];
      for(let spec of specs){
        let color=spec.color_id??n.o.color_id;
        let mat=new THREE.MeshBasicMaterial({color:PALETTE[color],toneMapped:false,side:THREE.DoubleSide});
        let mesh=new THREE.Mesh(geometry(spec.type,spec.size),mat);
        applyPose(mesh,spec.pos,spec.rot||[0,0,0],spec.scale||[1,1,1]);
        n.g.add(mesh);
        const entry={mesh,mat,owner:n.o.id,id:n.index,baseColor:color,spec};
        n.ownMeshes.push(entry);this.meshes.push(entry);
      }
    }
    this.keyIds=[...this.nodes.values()].filter(n=>hardRole(n.o)).map(n=>n.o.id).sort();
    this.units=new Map();this.unitByEntity=new Map();
    const eventIds=new Set(ir.events.flatMap(e=>[...e.subjects,...(e.evidence||[]),...(e.effects||[]).map(a=>a.target)]));
    for(let n of this.nodes.values()){
      let isGroup=n.role==="group_part",hard=hardRole(n.o);
      if(!hard&&!eventIds.has(n.o.id))continue;
      let key=isGroup?"group:"+n.o.group_id:n.o.id;
      if(!this.units.has(key))this.units.set(key,{id:key,role:n.role,group_id:isGroup?n.o.group_id:null,roots:[],members:new Set(),hard});
      let u=this.units.get(key);u.roots.push(n);for(let id of n.desc)u.members.add(id);
      this.unitByEntity.set(n.o.id,key);
    }
    for(let u of this.units.values())u.meshes=this.meshes.filter(m=>u.members.has(m.owner));
    this.declaredOccUnits=new Set(ir.events.filter(e=>e.type==="occlusion").map(e=>this.unitByEntity.get(e.subjects[0])));
    this.snapOrder=[];let seenSnap=new Set();
    const order=n=>{if(seenSnap.has(n.o.id))return;seenSnap.add(n.o.id);
      for(let id of [n.o.parent,n.o.rest_on])if(id)order(this.nodes.get(id));
      if(n.o.grounded===true||n.o.rest_on)this.snapOrder.push(n);
    };
    for(let n of this.nodes.values()){n.descMeshes=this.meshes.filter(m=>n.desc.includes(m.owner));order(n);}
    this.contactPairs=new Map();
    for(let e of ir.events)if(e.type==="contact"){let k=e.subjects.slice().sort().join(":");if(!this.contactPairs.has(k))this.contactPairs.set(k,[]);this.contactPairs.get(k).push(e.id);}
    if(this.hasGround){
      let floor=new THREE.Mesh(new THREE.PlaneGeometry(2000,2000),new THREE.MeshBasicMaterial({color:PALETTE[ir.environment?.ground_color??"neutral_ground"],toneMapped:false,side:THREE.DoubleSide}));
      floor.rotation.x=-Math.PI/2;floor.position.y=this.groundY;this.scene.add(floor);this.floor=floor;
    }
    this.camera=ir.camera.mode==="orthographic"?new THREE.OrthographicCamera(-1,1,1,-1,.01,4000):new THREE.PerspectiveCamera(ir.camera.fov??43,W/H,.01,4000);
    this.renderer=new THREE.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true,alpha:false});
    this.renderer.setPixelRatio(1);this.renderer.setSize(W,H,false);
    this.renderer.outputColorSpace=THREE.SRGBColorSpace;this.renderer.toneMapping=THREE.NoToneMapping;
    this.renderer.shadowMap.enabled=false;
    this.renderer.setClearColor(this.bg,1);
    this.boxTmp=new THREE.Box3();
    // Geometry extents in primitive/local space determine the analytic bounce ground offset.
    for(let n of this.nodes.values()){
      let b=new THREE.Box3();
      for(let m of n.ownMeshes){m.mesh.updateMatrix();b.union(m.mesh.geometry.boundingBox.clone().applyMatrix4(m.mesh.matrix));}
      n.bottomOffset=b.isEmpty()?0:b.min.y*(n.o.scale?.[1]??1);
    }
  }
  base(n,t){
    let o=n.o,k=o.keyframes||[],s={pos:track(o.pos,k,"pos",t),rot:track(o.rot||[0,0,0],k,"rot",t),
      scale:track(o.scale||[1,1,1],k,"scale",t),color_id:track(o.color_id,k,"color_id",t),visible:track(o.visible??true,k,"visible",t)};
    let m=o.motion;
    if(m?.type==="follow_path"){
      s.pos=track(m.path[0].pos,m.path,"pos",t);
      if(m.orient){let a=track(m.path[0].pos,m.path,"pos",Math.max(0,t-1/FPS)),b=track(m.path[0].pos,m.path,"pos",Math.min(T,t+1/FPS));
        if(Math.hypot(b[0]-a[0],b[2]-a[2])>.0001)s.rot[1]=Math.atan2(b[0]-a[0],b[2]-a[2])*180/Math.PI;}
    }else if(m&&t>=m.start_sec){
      let base=track(o.pos,k,"pos",m.start_sec),end=ballistic(base,m,m.end_sec,n.bottomOffset,this.groundY);
      if(t<=m.end_sec)s.pos=ballistic(base,m,t,n.bottomOffset,this.groundY);
      else s.pos=track(end,[{t_sec:m.end_sec,pos:end},...k.filter(v=>v.t_sec>m.end_sec&&v.pos)],"pos",t);
    }
    return s;
  }
  pose(t,apply=true){
    for(let n of this.nodes.values())n.state=this.base(n,t);
    if(apply)for(let e of this.ir.events){
      let when=this.triggers.get(e.id);if(when===undefined||t<when-1e-8)continue;
      for(let a of e.effects||[]){
        let s=this.nodes.get(a.target).state,u=a.ramp_sec?clamp((t-when)/a.ramp_sec,0,1):1;
        if(a.visible!==undefined)s.visible=a.visible;
        if(a.color_id!==undefined)s.color_id=a.color_id;
        if(a.scale)s.scale=s.scale.map((v,i)=>lerp(v,a.scale[i],u));
        if(a.offset)s.pos=s.pos.map((v,i)=>v+a.offset[i]*u);
      }
    }
    for(let n of this.nodes.values()){
      let s=n.state;applyPose(n.g,s.pos,s.rot,s.scale);n.g.visible=s.visible;
      for(let m of n.ownMeshes){let col=s.color_id!==n.o.color_id?s.color_id:m.baseColor;m.mat.color.setHex(PALETTE[col]);v4PartPose(m,t);}
    }
    this.scene.updateMatrixWorld(true);
    this.groundSnap(t);
    let c=this.ir.camera,k=c.keyframes||[],pos=track(c.pos,k,"pos",t),target=track(c.target,k,"target",t);
    if(c.track)target=this.nodes.get(c.track).g.getWorldPosition(new THREE.Vector3()).toArray();
    this.camera.position.fromArray(pos);this.camera.lookAt(vec(target));
    if(this.camera.isPerspectiveCamera){this.camera.fov=track(c.fov??43,k,"fov",t);}
    else{let span=track(c.span??5,k,"span",t);Object.assign(this.camera,{left:-span*W/H/2,right:span*W/H/2,top:span/2,bottom:-span/2});}
    this.camera.updateProjectionMatrix();this.camera.updateMatrixWorld(true);
    this.cameraTarget=target;
  }
  visible(n){return n.state.visible&&n.ancestors.every(a=>this.nodes.get(a).state.visible);}
  airborne(n,t){
    let o=n.o;return !!(o.airborne?.some(w=>inwin(t,w))||
      o.motion&&["projectile","bounce"].includes(o.motion.type)&&t>=o.motion.start_sec&&t<=o.motion.end_sec||
      this.ir.events.some(e=>["flight","bounce"].includes(e.type)&&e.subjects.includes(o.id)&&inwin(t,[e.start_sec,e.end_sec])));
  }
  nodeBox(n){
    let b=new THREE.Box3(),tmp=new THREE.Box3();
    for(let m of n.descMeshes)if(this.visible(this.nodes.get(m.owner)))b.union(tmp.copy(m.mesh.geometry.boundingBox).applyMatrix4(m.mesh.matrixWorld));
    return b;
  }
  groundSnap(t){
    this.lastSnap=[];
    for(let n of this.snapOrder){
      let s=supportOf(n.o);
      if(!this.visible(n)||this.airborne(n,t)){this.lastSnap.push({id:n.o.id,support:s,skipped:"invisible_or_airborne"});continue;}
      let b=this.nodeBox(n),sup=s==="ground"?null:this.nodeBox(this.nodes.get(s));
      if(b.isEmpty()||sup?.isEmpty()||s==="ground"&&!this.hasGround){this.lastSnap.push({id:n.o.id,support:s,skipped:"empty_support_or_geometry"});continue;}
      let top=sup?sup.max.y:this.groundY,dy=top-b.min.y;
      if(Math.abs(dy)>1e-9){
        let absolute=n.g.getWorldPosition(new THREE.Vector3());absolute.y+=dy;
        n.g.parent.worldToLocal(absolute);n.g.position.copy(absolute);n.state.pos=n.g.position.toArray();n.g.updateMatrixWorld(true);
      }
      this.lastSnap.push({id:n.o.id,support:s,delta:round(dy),surface_top:round(top),bottom_after:round(b.min.y+dy)});
    }
  }
  bounds(){
    for(let n of this.nodes.values())n.box.makeEmpty();
    for(let m of this.meshes){
      let n=this.nodes.get(m.owner);if(!this.visible(n))continue;
      this.boxTmp.copy(m.mesh.geometry.boundingBox).applyMatrix4(m.mesh.matrixWorld);
      n.box.union(this.boxTmp);for(let a of n.ancestors)this.nodes.get(a).box.union(this.boxTmp);
    }
  }
  expected(n,t){
    let win=n.o.windows||[[0,T]];
    return win.some(w=>inwin(t,w));
  }
  occluded(id,t){return this.ir.events.some(e=>e.type==="occlusion"&&e.subjects[0]===id&&inwin(t,[e.start_sec,e.end_sec]));}
  absent(id,t){
    // Only a declared disappearance/split effect can waive an intentionally absent subject.
    let last=-1,flag=false;
    for(let e of this.ir.events){let when=this.triggers.get(e.id),a=e.effects?.find(v=>v.target===id&&v.visible!==undefined);
      if(a&&when!==undefined&&when<=t&&when>=last){last=when;flag=!a.visible;}}
    return flag;
  }
  tol(a,b){
    let da=a.getSize(new THREE.Vector3()).length(),db=b.getSize(new THREE.Vector3()).length();
    return Math.max(.025,.025*Math.min(da,db));
  }
  initializeEvents(){
    this.triggers.clear();
    let contact=this.ir.events.filter(e=>e.type==="contact");
    for(let e of this.ir.events)if(e.type!=="contact")this.triggers.set(e.id,e.at_sec??e.start_sec);
    for(let f=0;f<N&&contact.some(e=>!this.triggers.has(e.id));f++){
      let t=f/FPS;this.pose(t);this.bounds();
      for(let e of contact){
        if(this.triggers.has(e.id)||!inwin(t,[e.start_sec,e.end_sec]))continue;
        if(e.at_sec!==undefined&&Math.abs(t-e.at_sec)>2/FPS+1e-8)continue;
        let [a,b]=e.subjects.map(id=>this.nodes.get(id).box);
        if(boxGap(a,b)<=this.tol(a,b))this.triggers.set(e.id,t);
      }
    }
  }
  collisionSolid(n){
    if(n.role==="prop_or_portal"||liquid(n.o)||n.o.collision==="none"||n.o.non_solid)return false;
    return hardRole(n.o);
  }
  exempt(a,b,t){
    let A=a.o,B=b.o;
    if(a.ancestors.includes(B.id)||b.ancestors.includes(A.id))return true;
    if(A.inside===B.id||B.inside===A.id||A.allow_overlap?.includes(B.id)||B.allow_overlap?.includes(A.id))return true;
    // A declared contact pair is allowed to remain touching/overlapping after its onset.
    // Its geometrically realized contact is checked independently in world().
    let contacts=this.contactPairs.get([A.id,B.id].sort().join(":"));
    if(contacts?.some(id=>this.triggers.has(id)))return true;
    return this.ir.events.some(e=>["deform","split"].includes(e.type)&&e.subjects.includes(A.id)&&e.subjects.includes(B.id)&&inwin(t,[e.start_sec,e.end_sec]));
  }
  world(){
    let start=performance.now(),q=new Checks(),v3=new THREE.Vector3();
    this.initializeEvents();
    let solids=[...this.nodes.values()].filter(n=>this.collisionSolid(n)&&!n.o.parent);
    let physical=[...this.nodes.values()].filter(n=>!n.o.parent&&n.role!=="prop_or_portal"&&!liquid(n.o)&&
      (this.collisionSolid(n)||supportOf(n.o)&&supportOf(n.o)!=="free"));
    let snapStats={};
    for(let e of this.ir.events){
      q.add("event_window:"+e.id,e.end_sec>e.start_sec?1:-1,{event:e.id,frames:round((e.end_sec-e.start_sec)*FPS)});
      if(e.type==="contact")q.add("contact:"+e.id,this.triggers.has(e.id)?1:-1,{event:e.id,subjects:e.subjects,t:e.at_sec??e.start_sec});
    }
    const evData=new Map(this.ir.events.map(e=>[e.id,{before:null,last:null,changed:false,appear:false,disappear:false,bounced:false,prevY:null,prevDy:null}]));
    for(let f=0;f<N;f++){
      let t=f/FPS;this.pose(t);this.bounds();
      for(let a of this.lastSnap){let z=snapStats[a.id]??={support:a.support,count:0,skipped:0,max_abs_correction:0};
        if(a.skipped)z.skipped++;else{z.count++;z.max_abs_correction=Math.max(z.max_abs_correction,Math.abs(a.delta));}}
      q.add("camera_pose",this.camera.position.distanceTo(vec(this.cameraTarget))>.02?1:-1,{f});
      if(this.hasGround)q.add("camera_ground",this.camera.position.y>=this.groundY+.01?1:-1,{f});
      for(let e of this.ir.events){
        let d=evData.get(e.id),states=e.subjects.map(id=>{let n=this.nodes.get(id);return {p:n.g.getWorldPosition(new THREE.Vector3()).toArray(),r:n.state.rot,s:n.state.scale,c:n.state.color_id,v:this.visible(n),parts:n.ownMeshes.flatMap(m=>m.partPose||[])};});
        if(e.type==="camera")states.push({p:this.camera.position.toArray(),r:this.cameraTarget,s:[1,1,1],c:"",v:true});
        if(t<e.start_sec){d.before=states;continue;}
        if(!inwin(t,[e.start_sec,e.end_sec]))continue;
        if(!d.before)d.before=states;
        let diff=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]));
        for(let i=0;i<states.length;i++){
          let a=d.before[i],b=states[i];
          if(e.type==="state")d.changed ||= a.c!==b.c||a.v!==b.v||diff(a.s,b.s)>.03;
          else if(e.type==="deform")d.changed ||= diff(a.s,b.s)>.03;
          else if(["motion","flight"].includes(e.type)||e.type==="camera"&&i===states.length-1)d.changed ||= diff(a.p,b.p)>.03||diff(a.r,b.r)>2||v4PartDelta(a.parts,b.parts)>2;
          if(!a.v&&b.v)d.appear=true;if(a.v&&!b.v)d.disappear=true;
        }
        if(e.type==="bounce"){
          let y=states[0].p[1],dy=d.prevY===null?null:y-d.prevY;
          if(dy!==null&&d.prevDy!==null&&d.prevDy<-.001&&dy>.001)d.bounced=true;
          if(dy!==null&&Math.abs(dy)>.001)d.prevDy=dy;d.prevY=y;
        }
        d.last=states;
      }
      for(let [id,n] of this.nodes){
        let b=n.box,o=n.o;
        q.add("finite:"+id,n.g.matrixWorld.elements.every(Number.isFinite)?1:-1,{id,f});
        // A particle or optional portal can leave the frame; only actual hero visibility
        // is constrained individually. Group visibility is determined by union raster.
        if(n.role!=="hero"||!this.expected(n,t)||this.occluded(id,t)||this.absent(id,t))continue;
        if(!this.visible(n)||b.isEmpty()){q.add("visible_state:"+id,-1,{id,f});continue;}
        b.getCenter(v3).project(this.camera);
        q.add("frustum:"+id,Math.min(1-Math.abs(v3.x),1-Math.abs(v3.y),1-Math.abs(v3.z)),{id,f,ndc:v3.toArray().map(round)});
      }
      for(let a of physical){
        let b=a.box,o=a.o;if(b.isEmpty())continue;
        let sz=b.getSize(new THREE.Vector3()),tol=Math.max(.035,.035*sz.length());
        if(this.hasGround)q.add("ground:"+o.id,(b.min.y-this.groundY+tol)/tol,{id:o.id,f,bottom:round(b.min.y),ground:this.groundY});
        let air=this.airborne(a,t),support=supportOf(o);
        // Explicit nesting describes containment rather than a demand to rest on the rim.
        if(!air&&support&&support!=="free"&&!(o.inside===support&&!o.rest_on)){
          let sup=support==="ground"?null:this.nodes.get(support).box;
          if(support==="ground"&&!this.hasGround)q.add("support:"+o.id,-1,{id:o.id,f,reason:"no_ground"});
          else if(sup?.isEmpty())q.add("support:"+o.id,-1,{id:o.id,f,reason:"hidden_support"});
          else{
            let top=sup?sup.max.y:this.groundY,dist=Math.abs(b.min.y-top),m=1-dist/tol;
            if(sup){let dx=Math.min(b.max.x,sup.max.x)-Math.max(b.min.x,sup.min.x),dz=Math.min(b.max.z,sup.max.z)-Math.max(b.min.z,sup.min.z);m=Math.min(m,dx/tol,dz/tol);}
            q.add("support:"+o.id,m,{id:o.id,support,f,bottom:round(b.min.y),top:round(top)});
          }
        }
        if(this.collisionSolid(a)){
          let p=this.camera.position,inside=b.containsPoint(p);
          q.add("camera_collision:"+o.id,inside?-1:1,{id:o.id,f});
        }
      }
      for(let i=0;i<solids.length;i++)for(let j=i+1;j<solids.length;j++){
        let a=solids[i],b=solids[j];if(a.box.isEmpty()||b.box.isEmpty()||this.exempt(a,b,t))continue;
        let v=overlapDepth(a.box,b.box);
        q.add("penetration:"+a.o.id+":"+b.o.id,1-v.ratio/.25,{ids:[a.o.id,b.o.id],f,ratio:round(v.ratio),depth:round(v.depth),min_edge:round(v.edge),want:"overlap depth <= 25% minimum edge"});
      }
    }
    for(let e of this.ir.events){
      let d=evData.get(e.id),pass=null;
      if(["state","deform","motion","flight","camera"].includes(e.type))pass=d.changed;
      if(e.type==="appear")pass=d.appear;if(e.type==="disappear")pass=d.disappear;
      if(e.type==="split")pass=d.appear&&d.disappear;
      if(e.type==="bounce")pass=d.bounced;
      if(pass!==null)q.add("event_effect:"+e.id,pass?1:-1,{event:e.id,type:e.type,subjects:e.subjects});
    }
    let z=q.finish();z.wall_seconds=(performance.now()-start)/1000;
    z.key_subjects=this.keyIds;z.contact_triggers=Object.fromEntries(this.triggers);
    z.collision_exempt_subjects=[...this.nodes.values()].filter(n=>!this.collisionSolid(n)).map(n=>n.o.id);
    z.declared_realized_contact_pairs=[...this.contactPairs].filter(([k,v])=>v.some(id=>this.triggers.has(id))).map(([k])=>k);
    z.snap_stats=snapStats;z.penetration_metric="minimum positive AABB intersection depth / minimum edge length; >.25 only; approximate, not exact mesh collision";
    return z;
  }
  idSetup(){
    if(this.rt)return;
    this.iw=W/2;this.ih=H/2;this.rt=new THREE.WebGLRenderTarget(this.iw,this.ih,{depthBuffer:true,stencilBuffer:false,format:THREE.RGBAFormat,type:THREE.UnsignedByteType,samples:0});
    this.pixels=new Uint8Array(this.iw*this.ih*4);
    this.idMats=new Map();
    for(let i=0;i<=this.nodes.size;i++){
      this.idMats.set(i,new THREE.ShaderMaterial({uniforms:{cid:{value:new THREE.Vector3((i&255)/255,((i>>8)&255)/255,((i>>16)&255)/255)}},
        vertexShader:"void main(){gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}",
        fragmentShader:"uniform vec3 cid; void main(){gl_FragColor=vec4(cid,1.0);}",side:THREE.DoubleSide,toneMapped:false}));
    }
  }
  maskRender(){
    this.renderer.setRenderTarget(this.rt);this.renderer.render(this.scene,this.camera);
    this.renderer.readRenderTargetPixels(this.rt,0,0,this.iw,this.ih,this.pixels);
  }
  projection(){
    let start=performance.now(),q=new Checks();this.idSetup();
    let units=[...this.units.values()],data=[],series=new Map(units.map(u=>[u.id,[]])),soloCache=new Map(),cellW=W/GRID,cellH=H/GRID,cellN=cellW*cellH;
    let membership=new Map();
    for(let n of this.nodes.values())membership.set(n.index,units.filter(u=>u.members.has(n.o.id)).map(u=>u.id));
    let oldGround=this.floor?.material;
    try{
      for(let f=0;f<N;f++){
        let t=f/FPS;this.pose(t);
        let visibleMeshes=this.meshes.map(m=>m.mesh.visible);
        for(let m of this.meshes)m.mesh.material=this.idMats.get(m.id);
        this.scene.background=new THREE.Color(0);if(this.floor){this.floor.visible=true;this.floor.material=this.idMats.get(0);}
        this.maskRender();
        let count=new Map(),cells=new Map(),centers=new Map();
        for(let u of units){count.set(u.id,0);cells.set(u.id,new Uint16Array(cellN));centers.set(u.id,[0,0]);}
        for(let y=0;y<this.ih;y++)for(let x=0;x<this.iw;x++){
          let p=(y*this.iw+x)*4,idx=this.pixels[p]+(this.pixels[p+1]<<8)+(this.pixels[p+2]<<16),own=membership.get(idx);
          if(!own?.length)continue;
          let c=(Math.floor((this.ih-1-y)*2/GRID))*cellW+Math.floor(x*2/GRID);
          // A pixel is counted once per unit, even for overlapping group members.
          for(let id of own){count.set(id,count.get(id)+1);cells.get(id)[c]++;let cp=centers.get(id);cp[0]+=x*2+1;cp[1]+=(this.ih-1-y)*2+1;}
        }
        let camSig=this.camera.matrixWorld.elements.join(",")+"|"+this.camera.projectionMatrix.elements.join(",");
        for(let u of units){
          let id=u.id,actual=count.get(id),solo=0,ce=cells.get(id),any=0,major=0,needsSolo=u.hard||this.declaredOccUnits.has(id);
          for(let a of ce){if(a>0)any++;if(a>=16)major++;}
          if(needsSolo){
            // The solo raster draws ALL members together; this is a mask union,
            // not the sum of individual silhouettes or a bounding rectangle.
            let subset=u.meshes.filter(m=>this.visible(this.nodes.get(m.owner)));
            let sig=camSig+"|"+subset.map(m=>m.id+":"+m.mesh.matrixWorld.elements.join(",")).join("|");
            let cached=soloCache.get(id);
            if(cached?.sig===sig)solo=cached.area;
            else if(subset.length){
              for(let m of this.meshes)m.mesh.visible=u.members.has(m.owner);
              if(this.floor)this.floor.visible=false;
              this.maskRender();for(let p=0;p<this.pixels.length;p+=4)if(this.pixels[p]||this.pixels[p+1]||this.pixels[p+2])solo++;
              soloCache.set(id,{sig,area:solo});
            }
          }
          for(let [i,m] of this.meshes.entries())m.mesh.visible=visibleMeshes[i];
          if(this.floor)this.floor.visible=true;
          let area=actual*4,diam=2*Math.sqrt(area/Math.PI),occ=needsSolo?(solo?clamp(1-actual/solo,0,1):1):null;
          let expectedRoots=u.roots.filter(n=>this.expected(n,t)),expected=expectedRoots.length>0;
          let absent=expected&&expectedRoots.every(n=>this.absent(n.o.id,t));
          let declaredOccluded=this.ir.events.some(e=>e.type==="occlusion"&&this.unitByEntity.get(e.subjects[0])===id&&inwin(t,[e.start_sec,e.end_sec]));
          let row={f,t:round(t),id,role:u.role,group_id:u.group_id,visible_px:area,solo_px:needsSolo?solo*4:null,diam_px:round(diam),occlusion:occ===null?null:round(occ),
            centroid_px:actual?centers.get(id).map(v=>round(v/actual)):null,cells_any:any,cells_25pct:major,expected,declared_occluded:declaredOccluded,declared_absent:absent};
          series.get(id).push(row);data.push(row);
          let meta={id,role:u.role,group_id:u.group_id,member_count:u.roots.length,f};
          if(u.hard&&expected&&!declaredOccluded&&!absent){
            q.add("diameter:"+id,diam/HARD_DIA-1,{...meta,d:round(diam),want:HARD_DIA});
            q.add("occlusion:"+id,(OCC_MAX-occ)/OCC_MAX,{...meta,occ:round(occ),want:"<=.90"});
          }
          if(declaredOccluded)q.add("declared_occlusion:"+id,(occ-DECLARED_OCC)/DECLARED_OCC,{...meta,occ:round(occ)});
        }
      }
    }finally{
      for(let m of this.meshes)m.mesh.material=m.mat;
      if(this.floor){this.floor.material=oldGround;this.floor.visible=true;}
      this.scene.background=this.bg;this.renderer.setRenderTarget(null);
    }
    let eventRows=[];
    const clear=(u,a)=>a&&(u.hard?a.diam_px>=HARD_DIA&&a.occlusion<=OCC_MAX:a.visible_px>0);
    for(let e of this.ir.events){
      let targets=e.evidence||e.subjects,unitKeys=[...new Set(targets.map(id=>this.unitByEntity.get(id)).filter(Boolean))];
      let firstUnit=this.unitByEntity.get(e.subjects[0]),run=0,longest=0,valid=0,frames=0,cellCount=new Set(),completeCells=0,counts=new Map();
      for(let f=0;f<N;f++){
        if(!inwin(f/FPS,[e.start_sec,e.end_sec])){run=0;continue;}
        frames++;
        let trigger=this.triggers.get(e.id),after=["appear","disappear","state","deform","split"].includes(e.type)||e.type==="contact"&&e.effects?.length;
        let ok=unitKeys.length>0&&!(after&&trigger!==undefined&&f/FPS<trigger-1e-8)&&unitKeys.every(id=>{
          let u=this.units.get(id),a=series.get(id)?.[f];if(!a)return false;
          if(e.type==="occlusion"&&id===firstUnit)return a.solo_px>0&&a.occlusion>=DECLARED_OCC;
          if(e.type==="disappear"&&id===firstUnit)return a.visible_px===0;
          return clear(u,a);
        });
        if(ok){run++;valid++;longest=Math.max(longest,run);let c=Math.floor(f/TGRID);cellCount.add(c);counts.set(c,(counts.get(c)||0)+1);}
        else run=0;
      }
      for(let n of counts.values())if(n===TGRID)completeCells++;
      q.add("event_bandwidth:"+e.id,longest/HARD_FRAMES-1,{event:e.id,targets:unitKeys,frames,valid,longest,want:HARD_FRAMES});
      eventRows.push({id:e.id,type:e.type,targets,unit_targets:unitKeys,declared_frames:frames,valid_frames:valid,longest_valid_frames:longest,latent_cells_any:cellCount.size,latent_cells_full:completeCells,safe_margin:round(cap(longest,SAT_FRAMES))});
    }
    let spatial=[],exemptSpatial=[];
    for(let u of units){
      let id=u.id,arr=series.get(id),exp=arr.filter(v=>v.expected&&!v.declared_occluded&&!v.declared_absent);
      let chosen=exp.filter(v=>clear(u,v)),run=0,longest=0;
      for(let a of arr){if(a.expected&&!a.declared_occluded&&!a.declared_absent&&clear(u,a)){run++;longest=Math.max(run,longest);}else run=0;}
      let meta={id,role:u.role,group_id:u.group_id,members:u.roots.map(n=>n.o.id),member_count:u.roots.length,expected_frames:exp.length,clear_frames:chosen.length,longest_clear_frames:longest};
      if(!u.hard){exemptSpatial.push({...meta,size_occlusion_exempt:true});continue;}
      q.add("subject_presence:"+id,longest/HARD_FRAMES-1,{id,role:u.role,group_id:u.group_id,member_count:u.roots.length,visible_frames:chosen.length,longest,want:HARD_FRAMES});
      if(exp.length){
        let d=Math.min(...exp.map(v=>v.diam_px)),occ=Math.max(...exp.map(v=>v.occlusion));
        spatial.push({...meta,min_diam_px:d,max_occlusion:occ,safe_fraction:round(exp.filter(v=>v.diam_px>=48&&v.occlusion<=OCC_MAX).length/exp.length),
          min_grid_cells_25pct:Math.min(...exp.map(v=>v.cells_25pct)),
          safe_margin:round(Math.min(cap(d,SAT_DIA),cap(longest,SAT_FRAMES))*cap(1-occ,1-OCC_MAX))});
      }else spatial.push({...meta,min_diam_px:null,max_occlusion:null,safe_fraction:null,safe_margin:0});
    }
    let scores=[...spatial.map(x=>x.safe_margin),...eventRows.map(x=>x.safe_margin)];
    let z=q.finish();z.wall_seconds=(performance.now()-start)/1000;z.safe_margin_score=scores.length?round(scores.reduce((a,b)=>a+b,0)/scores.length):0;
    z.measurement={source:[W,H],id_raster:[this.iw,this.ih],source_px_per_mask_pixel:4,spatial_grid:[GRID,GRID],latent_grid:[cellW,cellH],temporal_grid_frames:TGRID,
      diameter:"equal-area visible silhouette; one union raster per group including depth and shared pixel deduplication; half-resolution masks scaled to source pixels",
      threshold_px:HARD_DIA,recommended_px:48,threshold_frames:HARD_FRAMES,recommended_frames:12,occlusion_limit:OCC_MAX,declared_occlusion_threshold:DECLARED_OCC,
      saturation_px:SAT_DIA,saturation_frames:SAT_FRAMES,saturation:"smoothstep clamped to 1, no additional margin above cap; repair only hard errors"};
    z.spatial=spatial;z.exempt_spatial=exemptSpatial;z.events=eventRows;z.frames=data;
    z.role_counts={hero:spatial.filter(x=>x.role==="hero").length,groups:spatial.filter(x=>x.role==="group_part").length,
      group_parts:[...this.nodes.values()].filter(n=>n.role==="group_part").length,props:[...this.nodes.values()].filter(n=>n.role==="prop_or_portal").length};
    return z;
  }
  renderFrame(f){
    this.pose(clamp(f,0,N-1)/FPS);this.renderer.setRenderTarget(null);this.renderer.render(this.scene,this.camera);
    return this.canvas.toDataURL("image/png").split(",")[1];
  }
}
let instance=null;
window.BAM={
  compile(ir){
    let start=performance.now(),errors=validateIR(ir);if(errors.length)return {ok:false,errors,seconds:(performance.now()-start)/1000};
    try{instance=new BAMScene(ir,document.querySelector("canvas"));return {ok:true,seconds:(performance.now()-start)/1000,meshes:instance.meshes.length,subjects:instance.keyIds.length,bandwidth_units:[...instance.units.values()].filter(u=>u.hard).length};}
    catch(e){return {ok:false,errors:[{code:"compile",message:String(e).slice(0,160)}],seconds:(performance.now()-start)/1000};}
  },
  world(){return instance.world();},
  projection(){return instance.projection();},
  frames(indices){return indices.map(f=>instance.renderFrame(f));}
};

// Appended to a byte-verified copy of the frozen v2 execution backend. Only the v3
// extension fits the camera and measures event evidence. No benchmark assets.
const v3point=(p,m)=>{let q=vec(p).applyMatrix4(m);return [(q.x+1)*W/2,(1-q.y)*H/2,q.z];};
const v3corners=b=>[...Array(8)].map((_,i)=>new THREE.Vector3(i&1?b.max.x:b.min.x,i&2?b.max.y:b.min.y,i&4?b.max.z:b.min.z));
const v3length=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]));
const v3dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const v3matrix=c=>new THREE.Matrix4().multiplyMatrices(c.projectionMatrix,c.matrixWorldInverse);
function v3rgb(c){let x=PALETTE[c];return [(x>>16)&255,(x>>8)&255,x&255];}
function v3contrast(a,b){return v3length(v3rgb(a),v3rgb(b));}
function v3run(values){let n=0,k=0;for(let a of values){k=a?k+1:0;n=Math.max(n,k);}return n;}
function v3criticalBoxes(s,f){
  let t=f/FPS,boxes=[];
  s.pose(t);s.bounds();
  // v4: camera bounds are exclusively visible foreground actors/group geometry.
  const primary=[...s.nodes.values()].filter(n=>hardRole(n.o)&&s.expected(n,t)&&s.visible(n)&&!n.box.isEmpty());
  for(let n of primary)boxes.push({id:n.o.id,box:n.box.clone()});
  return boxes;
}
function v3fit(intent){
  const s=instance;s.initializeEvents();
  let all=[],hull=new THREE.Box3(),per=[];
  for(let f=0;f<N;f++){
    let bs=v3criticalBoxes(s,f);per.push(bs);
    for(let {box} of bs){hull.union(box);all.push(...v3corners(box));}
  }
  if(hull.isEmpty())throw Error("no visible primary geometry to frame");
  let center=hull.getCenter(new THREE.Vector3()),env=s.ir.environment;
  const yaw0=intent.yaw??({front:0,back:180,left:-75,right:75,three_quarter:30,top:0}[intent.view]??0);
  const elev=intent.elevation??(intent.view==="top"?80:12);
  const type=intent.intent||"fixed";
  // Uniform camera angles are expressed in world coordinates, with +X screen-right
  // for the default +Z front view. Fitting never rescales semantic geometry.
  const yaw1=intent.end_yaw??(type==="orbit"?yaw0+45:type==="pan"?yaw0+20:yaw0);
  let frames=type==="fixed"?[0]:[...Array(Math.ceil((N-1)/4))].map((_,i)=>i*4).concat([N-1]);
  frames=[...new Set(frames)].filter(f=>f<N);
  let fov=clamp(intent.fov??43,25,70),tanY=Math.tan(fov*Math.PI/360),aspect=W/H,fit=[];
  const mode=s.ir.camera.mode;
  for(let f of frames){
    const u=f/(N-1),yaw=(yaw0+(yaw1-yaw0)*u)*Math.PI/180,el=elev*Math.PI/180;
    const axis=new THREE.Vector3(Math.sin(yaw)*Math.cos(el),Math.sin(el),Math.cos(yaw)*Math.cos(el)).normalize();
    const right=new THREE.Vector3().crossVectors(new THREE.Vector3(0,1,0),axis).normalize();
    const up=new THREE.Vector3().crossVectors(axis,right).normalize();
    let points=all,target=center.clone();
    if(type==="track"&&intent.track){
      // Track the requested entity without discarding other important actors.
      let track=per[f].find(n=>n.id===intent.track);
      if(track){
        if(intent.motion_preserving){target=center.clone().lerp(track.box.getCenter(new THREE.Vector3()),intent.track_fraction??.20);points=all;}
        else{target=track.box.getCenter(new THREE.Vector3());points=[];for(let j=Math.max(0,f-4);j<=Math.min(N-1,f+4);j++){for(let q of per[j])points.push(...v3corners(q.box));}}
      }
    }
    if(type==="pan"){
      target.addScaledVector(right,(u-.5)*hull.getSize(new THREE.Vector3()).x*.20);
    }
    // Fit with the tightest admissible span/distance. Nearby points also respect
    // perspective foreshortening. Padding is fixed before seeing any test prompt.
    let ymax=0,xmax=0,dist=.15;
    for(let p of points){let d=p.clone().sub(target),x=Math.abs(d.dot(right)),y=Math.abs(d.dot(up)),z=d.dot(axis);
      xmax=Math.max(xmax,x);ymax=Math.max(ymax,y);
      dist=Math.max(dist,z+.10,z+x/(.76*tanY*aspect),z+y/(.76*tanY));
    }
    let span=Math.max(.05,2*ymax/.76,2*xmax/(aspect*.76));
    let mul=type==="dolly_in"?(1.24-.24*u):type==="dolly_out"?(1+.24*u):1;
    if(mode==="orthographic")dist=Math.max(dist,Math.max(span,hull.getSize(new THREE.Vector3()).length())*1.5);
    else dist*=mul;
    let pos=target.clone().addScaledVector(axis,dist);
    if(env.ground!==false&&pos.y<.04){
      // Raise the viewing elevation, not the scene or requested layout.
      pos.y=.04;
    }
    fit.push({t_sec:f/FPS,pos:pos.toArray(),target:target.toArray(),...(mode==="perspective"?{fov}:{span:span*mul}),ease:"linear"});
  }
  let camera={mode,pos:fit[0].pos,target:fit[0].target,...(mode==="perspective"?{fov:fit[0].fov}:{span:fit[0].span})};
  if(fit.length>1)camera.keyframes=fit;
  s.ir.camera=camera;
  return {camera,fit_frames:frames.length,world_bounds:{min:hull.min.toArray(),max:hull.max.toArray()},intent:type,requested_view:intent.view,geometry_rescaled:false,foreground_only:true,framed_ids:[...new Set(per.flatMap(a=>a.map(x=>x.id)))],motion_preserving:!!intent.motion_preserving};
}
function v3trace(){
  const s=instance,frames=[];
  for(let f=0;f<N;f++){
    s.pose(f/FPS);s.bounds();
    let nodes={},units={};
    for(let [id,n] of s.nodes){
      const bb=n.box,visible=s.visible(n)&&!bb.isEmpty(),pos=n.g.getWorldPosition(new THREE.Vector3()).toArray();
      nodes[id]={pos,visible,rot:n.state.rot.slice(),scale:n.state.scale.slice(),color:n.state.color_id,parts:n.ownMeshes.flatMap(m=>m.partPose||[]),
        bounds:visible?[bb.min.toArray(),bb.max.toArray()]:null};
    }
    for(let [id,u] of s.units){
      let b=new THREE.Box3();
      for(let n of u.roots)b.union(n.box);
      if(!b.isEmpty()){
        let c=b.getCenter(new THREE.Vector3()),pix=v3point(c.toArray(),v3matrix(s.camera));
        let pts=v3corners(b).map(v=>v3point(v.toArray(),v3matrix(s.camera)));
        let screen_size=[0,1].map(k=>Math.max(...pts.map(q=>q[k]))-Math.min(...pts.map(q=>q[k])));
        units[id]={center:c.toArray(),pix,bounds:[b.min.toArray(),b.max.toArray()],screen_size};
      }
    }
    frames.push({f,t:f/FPS,nodes,units,camera:v3matrix(s.camera).toArray(),camera_pos:s.camera.position.toArray(),camera_target:s.cameraTarget});
  }
  return frames;
}
function v3extended(meta,world,proj){
  let start=performance.now(),s=instance,trace=v3trace(),errors=[],measures=[];
  // Inventory requirement IDs are self-authored bookkeeping, not external
  // ground truth. Preserve every mismatch separately from physical evidence.
  const contractAudit=[...(meta.contract_issues||[])],observed=new Map();
  let by=new Map(proj.frames.map(p=>[p.id+":"+p.f,p]));
  const unit=id=>s.unitByEntity.get(id)||id;
  const row=(id,f)=>by.get(unit(id)+":"+f);
  const hard=id=>s.units.get(id)?.hard;
  const clear=(id,f)=>{let p=by.get(id+":"+f);return !!p&&(hard(id)?p.diam_px>=48&&p.occlusion<=.90:p.visible_px>0);};
  const out=(code,v)=>errors.push({code,...v});
  const env=s.ir.environment,blocked=[env.background,...(env.ground!==false?[env.ground_color]:[])];
  // Actual group-union and hero masks, not the bounding-rectangle diameter.
  for(let u of proj.spatial){
    if(u.expected_frames&&u.min_diam_px<48)out("framing48:"+u.id,{id:u.id,diameter:u.min_diam_px,want:48,reason:"fitted camera cannot resolve every expected subject at this scale"});
  }
  const borderWorst={};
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
  // Check the actual rendered material identifiers at every visible state; roots
  // and their pieces share the assigned contrast palette. Distinct colors below
  // the threshold are not treated as a semantic visibility proof.
  let contrastWorst={};
  for(let frame of trace){
    for(let [id,n] of Object.entries(frame.nodes)){
      let u=unit(id);if(!hard(u)||!n.visible)continue;
      const p=row(id,frame.f);if(!p||!p.expected||p.declared_absent||p.declared_occluded)continue;
      let d=Math.min(...blocked.map(c=>v3contrast(n.color,c)));
      if(!(id in contrastWorst)||contrastWorst[id].distance>d)contrastWorst[id]={id,f:frame.f,distance:d,color:n.color};
    }
  }
  for(let x of Object.values(contrastWorst))if(x.distance<65)out("contrast:"+x.id,x);
  const adj={};
  for(let frame of trace){
    const us=[...s.units.values()].filter(u=>u.hard);
    for(let i=0;i<us.length;i++)for(let j=i+1;j<us.length;j++){
      let a=us[i],b=us[j],p=by.get(a.id+":"+frame.f),q=by.get(b.id+":"+frame.f);
      if(!p?.centroid_px||!q?.centroid_px||!p.expected||!q.expected||p.declared_occluded||q.declared_occluded)continue;
      if(v3dist(p.centroid_px,q.centroid_px)>Math.max(80,(p.diam_px+q.diam_px)*1.1))continue;
      let ca=frame.nodes[a.roots[0].o.id].color,cb=frame.nodes[b.roots[0].o.id].color,dist=v3contrast(ca,cb);
      const k=a.id+":"+b.id;
      const ea=meta.semantic_colors?.[a.roots[0].o.id],eb=meta.semantic_colors?.[b.roots[0].o.id];
      // Same explicitly requested colors are acceptable when silhouettes are
      // independently separated and visible. Do not force rainbow repainting.
      const separable=ea&&eb&&v3dist(p.centroid_px,q.centroid_px)>=.58*(p.diam_px+q.diam_px)&&p.occlusion<.2&&q.occlusion<.2;
      if(dist<65&&!separable&&(!adj[k]||dist<adj[k].distance))adj[k]={ids:[a.id,b.id],f:frame.f,distance:dist,colors:[ca,cb]};
    }
  }
  for(let [k,v] of Object.entries(adj))out("adjacent_contrast:"+k,v);
  // Relative directions are tested in screen space against actual ID masks.
  for(let q of meta.relations||[]){
    let a=[],ids=q.subjects,from=Math.max(0,Math.floor((q.start??0)*FPS)),to=Math.min(N-1,Math.ceil((q.end??T)*FPS)-1);
    for(let f=from;f<=to;f++){
      let v=ids.map(id=>row(id,f));if(v.some(x=>!x||!x.centroid_px||!x.visible_px))continue;
      let good=true;
      for(let i=0;i<v.length-1;i++){
        let p=v[i],r=v[i+1],dx=r.centroid_px[0]-p.centroid_px[0],dy=r.centroid_px[1]-p.centroid_px[1];
        if(q.relation==="left_of"||q.relation==="row")good&&=dx>=8;
        else if(q.relation==="right_of")good&&=dx<=-8;
        else if(q.relation==="above")good&&=dy>=8;
        else if(q.relation==="below")good&&=dy<=-8;
        else if(q.relation==="separated")good&&=Math.hypot(dx,dy)>=Math.max(12,.55*(p.diam_px+r.diam_px));
        else if(q.relation==="front_of"||q.relation==="behind")good&&=(q.relation==="front_of"?trace[f].nodes[ids[i]].pos[2]>trace[f].nodes[ids[i+1]].pos[2]:trace[f].nodes[ids[i]].pos[2]<trace[f].nodes[ids[i+1]].pos[2]);
        else if(q.relation==="inside"){
          let A=trace[f].nodes[ids[i]].bounds,B=trace[f].nodes[ids[i+1]].bounds;
          good&&=!!A&&!!B&&[0,1,2].every(k=>A[0][k]>=B[0][k]-.06&&A[1][k]<=B[1][k]+.06);
        }
      }
      a.push(good);
    }
    let frac=a.length?a.filter(Boolean).length/a.length:0;measures.push({kind:"relation",relation:q.relation,subjects:ids,valid_frames:a.length,match_fraction:round(frac)});
    if(a.length<8||frac<.75)out("layout:"+q.relation,{subjects:ids,match_fraction:round(frac),valid_frames:a.length});
  }
  const anchorProjection=(p,f)=>v3point(p,new THREE.Matrix4().fromArray(trace[f].camera));
  // Screen motion attributable to a changing scene state, after subtracting the
  // projection of the same fixed world anchor under the changing camera.
  function displacement(id,f0,f){
    let a=row(id,f0),b=row(id,f),u=unit(id),A=trace[f0].units[u];
    if(!a?.centroid_px||!b?.centroid_px||!A)return null;
    let p=anchorProjection(A.center,f0),q=anchorProjection(A.center,f);
    return [b.centroid_px[0]-a.centroid_px[0]-(q[0]-p[0]),b.centroid_px[1]-a.centroid_px[1]-(q[1]-p[1])];
  }
  function stateChange(id,a,b){
    let u=trace[a].nodes[id],v=trace[b].nodes[id],ra=row(id,a),rb=row(id,b);
    if(!u||!v)return false;
    let scale=v3length(u.scale,v.scale)/Math.max(.1,Math.hypot(...u.scale));
    let area=ra?.visible_px&&rb?.visible_px?Math.abs(rb.visible_px-ra.visible_px)/Math.max(ra.visible_px,rb.visible_px):0;
    let aa=trace[a].units[unit(id)]?.screen_size,bb=trace[b].units[unit(id)]?.screen_size;
    let shape=aa&&bb?Math.max(...aa.map((x,k)=>Math.abs(Math.log(Math.max(1,bb[k])/Math.max(1,x))))):0;
    return u.visible!==v.visible||u.color!==v.color&&v3contrast(u.color,v.color)>=65||scale>=.13&&(area>=.10||shape>=.12);
  }
  function gap(ids,f){let a=trace[f].nodes[ids[0]]?.bounds,b=trace[f].nodes[ids[1]]?.bounds;if(!a||!b)return Infinity;return Math.hypot(...[0,1,2].map(k=>Math.max(a[0][k]-b[1][k],b[0][k]-a[1][k],0)));}
  for(let e of meta.events||[]){
    let id=e.id,ids=e.subjects,typ=e.kind,from=Math.max(0,Math.ceil(e.start*FPS-1e-7)),to=Math.min(N-1,Math.ceil(e.end*FPS-1e-7)-1),
      targets=[...new Set((e.evidence||ids).map(unit))],ev=proj.events.find(x=>x.id===id),m={id,kind:typ,targets,declared_frames:Math.max(0,to-from+1),old_visible_evidence:ev?.longest_valid_frames??0};
    let signal=e.signal||"auto",pass=true,onset=null,onsetBasis=null;
    const mark=(f,basis)=>{if(Number.isInteger(f)&&(onset===null||f<onset)){onset=f;onsetBasis=basis;}};
    let pre=Math.max(0,from-1);
    if(["motion","flight","bounce"].includes(typ)){
      const movers=e.actors?.length?e.actors:ids;
      let f0=from;
      while(f0<=to&&!movers.some(k=>row(k,f0)?.centroid_px))f0++;
      let best=0,net=null,worldmove=0,turn=0;
      for(let k of movers){
        if(f0>to)continue;
        let a=trace[f0].nodes[k];
        for(let f=f0;f<=to;f++){
          let b=trace[f].nodes[k],v=displacement(k,f0,f);if(!a||!b||!v)continue;
          let w=v3length(a.pos,b.pos),r=Math.max(v3length(a.rot,b.rot),v4PartDelta(a.parts,b.parts));worldmove=Math.max(worldmove,w);turn=Math.max(turn,r);
          let mval=Math.hypot(...v);
          if(mval>best){best=mval;net=v;}
        }
      }
      let dir=e.direction||"any",axis=dir==="left"||dir==="right"?0:1,sign=dir==="left"||dir==="up"?-1:1;
      // Determine the first observed movement within the declared interval,
      // not its declared start/trigger. Epsilons resolve numeric noise only;
      // the original readable-motion thresholds below are unchanged.
      for(let k of movers){
        if(f0>to)continue;
        let fbase=f0>0&&row(k,f0-1)?.centroid_px?f0-1:f0;
        let a=trace[fbase].nodes[k];
        for(let f=f0;f<=to;f++){
          let b=trace[f].nodes[k],v=displacement(k,fbase,f);if(!a||!b||!v)continue;
          let directed=["left","right","up","down"].includes(dir);
          let moved=v3length(a.pos,b.pos)>1e-5&&(directed?sign*v[axis]>1e-3:Math.hypot(...v)>1e-3);
          let rotated=(v3length(a.rot,b.rot)>1e-4&&s.nodes.get(k).o.type!=="sphere")||v4PartDelta(a.parts,b.parts)>1e-4;
          if(signal==="rotate"&&!directed?rotated:moved||!directed&&signal==="auto"&&rotated){mark(f,"observed pose and screen motion");break;}
        }
      }
      if(["left","right","up","down"].includes(dir)){
        // Both raw screen displacement and fixed-world-anchor corrected
        // displacement must meet the same bound. A follow-cam cannot pass
        // by mathematically subtracting its own cancelled screen motion.
        let vv=[],raw=[],by_actor=[];const minpx=(axis===0?W:H)*.15;
        for(let k of movers){
          let a=row(k,f0);let netv=null,screenv=null,last=null;
          if(a?.centroid_px){for(let f=to;f>=f0;f--){
            let v=displacement(k,f0,f),b=row(k,f);if(!v||!b?.centroid_px)continue;
            const r=sign*(b.centroid_px[axis]-a.centroid_px[axis]),c=sign*v[axis];
            if(typ==="bounce"||typ==="flight"){
              if(netv===null||Math.min(r,c)>Math.min(netv,screenv)){netv=c;screenv=r;last=f;}
            }else{netv=c;screenv=r;last=f;break;}
          }}
          vv.push(netv??0);raw.push(screenv??0);by_actor.push({id:k,end_frame:last,net_px:round(netv??0),raw_px:round(screenv??0)});
        }
        let signed=vv.length?Math.min(...vv):0,screen=raw.length?Math.min(...raw):0;
        Object.assign(m,{signed_px:round(signed),raw_signed_px:round(screen),direction:dir,direction_min_px:round(minpx),by_actor});
        pass=signed>=minpx&&screen>=minpx&&movers.length>0;
        if(!pass)out("directional_screen:"+id,{event:id,subjects:movers,direction:dir,signed_px:round(signed),raw_signed_px:round(screen),want:round(minpx),reason:"raw and background-relative directional displacement must each be >=15% of frame"});
      }else if(signal==="rotate"){
        pass=turn>=15&&ids.some(k=>s.nodes.get(k).o.type!=="sphere");
      }else{
        pass=worldmove>=.02&&best>=Math.max(12,.03*Math.min(W,H));
        if(!pass&&turn>=20&&signal==="auto"&&ids.some(k=>s.nodes.get(k).o.type!=="sphere"))pass=true;
      }
      Object.assign(m,{net_peak_px:round(best),net_vector:net,world_move:round(worldmove),rotation_deg:round(turn)});
      // A camera-only apparent motion cannot pass translation.
      if(signal==="translate"||["left","right","up","down"].includes(dir))pass&&=worldmove>=.02;
    }else if(typ==="contact"){
      let t=world.contact_triggers[id];if(t===undefined){pass=false;}
      else{
        let f=Math.max(from,Math.min(to,Math.round(t*FPS))),near=gap(ids,f),prev=0;
        mark(f,"realized contact trigger");
        for(let k=Math.max(0,f-16);k<f;k++){let x=gap(ids,k);if(Number.isFinite(x))prev=Math.max(prev,x);}
        let close=[],response=[],maxNet=0;
        for(let k=f;k<=Math.min(N-1,Math.max(to,f+12));k++){
          let g=gap(ids,k),vis=targets.every(u=>clear(u,k));
          close.push(Number.isFinite(g)&&g<=Math.max(.035,near+.02)&&vis);
          let changed=false;
          for(let j of (e.evidence||ids)){
            let z=displacement(j,f,k);if(z){maxNet=Math.max(maxNet,Math.hypot(...z));changed||=Math.hypot(...z)>=10;}
            changed||=stateChange(j,Math.max(0,f-1),k);
          }
          response.push(vis&&changed);
        }
        let approach=Number.isFinite(near)&&(prev-near>=.025);
        // An instantaneous impact is not required to last 8 frames. Contact needs
        // an observable approach and either sustained contact or readable response.
        let contactRun=v3run(close),responseRun=v3run(response);
        pass=approach&&(contactRun>=8||responseRun>=8);
        Object.assign(m,{trigger_frame:f,approach_gap:round(prev),near_gap:Number.isFinite(near)?round(near):null,contact_frames:contactRun,response_frames:responseRun,post_motion_px:round(maxNet)});
      }
    }else if(["state","deform","appear","disappear","split"].includes(typ)){
      let good=[];
      for(let f=from;f<=to;f++){
        let changed=ids.some(k=>stateChange(k,pre,f));
        let relevant=typ==="disappear"||typ==="split"?true:targets.some(u=>clear(u,f));
        good.push(changed&&relevant);
        if(changed&&relevant)mark(f,"observed readable state change");
      }
      m.readable_change_frames=v3run(good);pass=m.readable_change_frames>=8;
    }else if(typ==="camera"){
      let a=trace[from],b=trace[to];pass=!!a&&!!b&&(v3length(a.camera_pos,b.camera_pos)>=.04||v3length(a.camera_target,b.camera_target)>=.04);
      const anchor=trace[Math.max(0,from-1)];
      for(let f=from;f<=to;f++)if(v3length(anchor.camera_pos,trace[f].camera_pos)>1e-5||v3length(anchor.camera_target,trace[f].camera_target)>1e-5){mark(f,"observed camera motion");break;}
    }else if(typ==="occlusion"||typ==="hold"){
      pass=(ev?.longest_valid_frames??0)>=8;
      // Use the same actual projection evidence as the original bandwidth
      // ruler. A static visibility interval is not a collision event.
      for(let f=from;f<=to;f++){
        let visible=targets.length>0&&targets.every(u=>{
          let a=by.get(u+":"+f);if(!a)return false;
          if(typ==="occlusion"&&u===unit(ids[0]))return a.solo_px>0&&a.occlusion>=DECLARED_OCC;
          return hard(u)?a.diam_px>=HARD_DIA&&a.occlusion<=OCC_MAX:a.visible_px>0;
        });
        if(visible){mark(f,typ==="hold"?"observed valid hold interval":"observed occlusion");break;}
      }
    }
    if(typ!=="contact"&&typ!=="disappear"&&typ!=="split")pass&&=(ev?.longest_valid_frames??0)>=8;
    m.signal_pass=!!pass;m.pass=!!pass;m.observed_onset_frame=onset;m.onset_basis=onsetBasis;
    observed.set(id,m);measures.push(m);if(!pass)out("event_signal:"+id,m);
  }
  // Resolve temporal dependencies only after all events have been observed.
  // Static spatial requirements are not temporal predecessors. Explicit event
  // IDs take precedence. A known requirement alias may map to an event; an
  // unbound/ambiguous self-authored requirement is reported as audit-only.
  const staticKinds=new Set(["left_of","right_of","above","below","front_of","behind","row","separated","inside"]);
  const reqs=new Map((meta.requirements||[]).map(r=>[r.id,r]));
  for(let e of meta.events||[]){
    if(!e.after)continue;
    let m=observed.get(e.id),ref=e.after,prev=observed.get(ref),basis="event_id";
    if(!prev){
      let rq=reqs.get(ref);
      if((rq&&staticKinds.has(rq.kind))||(staticKinds.has(ref)&&(meta.relations||[]).some(q=>q.relation===ref))){
        m.order_check={status:"STATIC_NOT_TEMPORAL",after:ref};
        contractAudit.push({code:"static_after_ignored",event:e.id,after:ref});continue;
      }
      if(rq){
        let aliases=(meta.events||[]).filter(a=>a.requirement===ref);
        if(aliases.length!==1){
          m.order_check={status:"AUDIT_UNBOUND_REQUIREMENT",after:ref,candidate_events:aliases.map(a=>a.id)};
          contractAudit.push({code:"after_requirement_unbound",event:e.id,after:ref,candidate_events:aliases.map(a=>a.id)});continue;
        }
        prev=observed.get(aliases[0].id);basis="requirement_alias";
      }
    }
    let a=prev?.observed_onset_frame,b=m.observed_onset_frame;
    let reason=!prev?"unknown temporal event ID":prev.id===e.id?"self dependency":a==null||b==null?"unobserved event onset":b<a?"observed successor begins before predecessor":null;
    m.order_check={status:reason?"FAIL":"PASS",after:ref,resolved_event:prev?.id??null,resolution:basis,predecessor_onset_frame:a??null,successor_onset_frame:b};
    if(reason){m.pass=false;out("event_order:"+e.id,{id:e.id,event:e.id,reason,...m.order_check});}
  }
  const passed=errors.length===0,coverage=(meta.requirements||[]).length?meta.covered_requirements.length/meta.requirements.length:0;
  return {pass:passed,failed_groups:errors.length,errors,measures,contract_audit:contractAudit,observed_event_onsets:Object.fromEntries([...observed].map(([id,m])=>[id,{frame:m.observed_onset_frame,basis:m.onset_basis,signal_pass:m.signal_pass,order_check:m.order_check??null}])),contrast:Object.values(contrastWorst),border_margins:Object.values(borderWorst),requirement_coverage:coverage,wall_seconds:(performance.now()-start)/1000,
    measurement:"actual Color-ID centroids and silhouettes; fixed-world-anchor camera correction; contact AABB + visible pre/post response; not a full physical or semantic simulator"};
}
window.BAM3={fit:v3fit,extended:v3extended};

// v4 RGB-only pass inspired by the registered P10 F_tex intervention.
// The bounded ID raster, scene geometry, support and camera remain unchanged.
// No external assets, learned textures, PBR or shadow maps.
function v4Texture(){
  const c=document.createElement("canvas");c.width=c.height=128;const ctx=c.getContext("2d"),im=ctx.createImageData(128,128);
  for(let y=0;y<128;y++)for(let x=0;x<128;x++){
    const i=4*(y*128+x),v=230+23*Math.sin(2*Math.PI*x/18)*Math.sin(2*Math.PI*y/14);
    im.data[i]=im.data[i+1]=im.data[i+2]=v;im.data[i+3]=255;
  }
  ctx.putImageData(im,0,0);
  const tex=new THREE.CanvasTexture(c);tex.colorSpace=THREE.SRGBColorSpace;tex.wrapS=tex.wrapT=THREE.RepeatWrapping;tex.repeat.set(3,3);
  return tex;
}
// Finite world-tied floor reference. No high-frequency or repeated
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
function v4Mask(f){
  const s=instance;s.pose(f/FPS);s.idSetup();const before=s.scene.background,g=s.floor?.material;
  try{
    for(const m of s.meshes)m.mesh.material=s.idMats.get(m.id);
    s.scene.background=new THREE.Color(0);if(s.floor)s.floor.material=s.idMats.get(0);
    s.maskRender();return new Uint8Array(s.pixels);
  }finally{for(const m of s.meshes)m.mesh.material=m.mat;if(s.floor)s.floor.material=g;s.scene.background=before;s.renderer.setRenderTarget(null);}
}
function v4PoseSig(f){
  const s=instance;s.pose(f/FPS);s.scene.updateMatrixWorld(true);
  return JSON.stringify({camera:s.camera.matrixWorld.elements,proj:s.camera.projectionMatrix.elements,meshes:s.meshes.map(m=>[m.owner,m.mesh.matrixWorld.elements,m.mesh.visible,s.visible(s.nodes.get(m.owner))])});
}
function v4Median(a){if(!a.length)return null;a.sort((x,y)=>x-y);return a[Math.floor(a.length/2)];}
function v4QA(indices){
  const s=instance;const out=[];
  for(const f of indices){
    const pose=v4PoseSig(f),mask=v4Mask(f),z=v4Render(f,true),after=v4Mask(f);
    const poseSame=pose===v4PoseSig(f),maskSame=mask.length===after.length&&mask.every((v,i)=>v===after[i]);
    if(!poseSame||!maskSame)throw Error("RGB-only pass changed geometry/camera/ID mask");
    const iw=s.iw,ih=s.ih,by=new Map();
    const id=(x,y)=>{let k=4*(y*iw+x);return mask[k]+256*mask[k+1]+65536*mask[k+2];};
    const pixel=(x,y)=>4*((2*y+1)*W+2*x+1);
    // Compare pixels separated across an actual ID edge, not nominal palette
    // entries. World-tied texture and lighting are included in the measurement.
    for(let y=3;y<ih-3;y+=2)for(let x=3;x<iw-3;x+=2){
      const i=id(x,y);if(!i)continue;
      const n=s.nodes.get(s.ids.get(i));if(!n||!hardRole(n.o))continue;
      for(const [dx,dy] of [[2,0],[-2,0],[0,2],[0,-2]]){
        if(id(x+dx,y+dy)!==0)continue;
        let a=pixel(x,y),b=pixel(x+dx,y+dy);
        let v=Math.hypot(z.rgb[a]-z.rgb[b],z.rgb[a+1]-z.rgb[b+1],z.rgb[a+2]-z.rgb[b+2]);
        if(!by.has(n.o.id))by.set(n.o.id,[]);by.get(n.o.id).push(v);
      }
    }
    const contrasts=[...by].map(([id,a])=>({id,samples:a.length,median_rgb_l2:round(v4Median(a))})).filter(a=>a.samples>=5);
    out.push({f,png:z.png,qa:{f,pose_equal:poseSame,id_mask_equal:maskSame,contrast:contrasts}});
  }
  return out;
}
window.BAM4={initEvents:()=>instance.initializeEvents(),fit:v3fit,extended:v3extended,trace:v3trace,frames:inds=>inds.map(f=>v4Render(f).png),qa:v4QA,
  signature:f=>v4PoseSig(f),
  partSignature:(id,f)=>{instance.pose(f/FPS);const n=instance.nodes.get(id);return {root:n.g.matrixWorld.elements.slice(),parts:n.ownMeshes.map(m=>({id:m.spec.id,pose:m.partPose,local:m.mesh.matrix.elements.slice(),quat:m.mesh.quaternion.toArray()}))};}
};

window.BAM42Probe={
 bounds:size=>geometry("plane",size).boundingBox.getSize(new THREE.Vector3()).toArray(),
 scene:()=>{let s=instance;v4RGBSetup(s);return {hasGround:s.hasGround,hasRGBFloor:!!s.v4RGB.floor,floor:s.v4RGB.floor?.userData??null,bg:s.v4RGB.sky.getHexString(),materials:s.meshes.map(m=>({id:m.owner,texture:!!m.rgbMat.map,role:s.nodes.get(m.owner).o.role}))};},
 mask:f=>Array.from(v4Mask(f??0))
};
