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
  // Fit all declared visible primary/group geometry, plus reasonable-sized event props.
  const primary=[...s.nodes.values()].filter(n=>hardRole(n.o)&&s.expected(n,t)&&s.visible(n)&&!n.box.isEmpty());
  let hull=new THREE.Box3();primary.forEach(n=>hull.union(n.box));
  const span=hull.isEmpty()?1:Math.max(.1,hull.getSize(new THREE.Vector3()).length());
  const eventIds=new Set(s.ir.events.flatMap(e=>e.subjects.concat(e.evidence||[])));
  for(let n of s.nodes.values()){
    if(n.box.isEmpty()||!s.visible(n))continue;
    if(primary.includes(n)||eventIds.has(n.o.id)&&n.box.getSize(new THREE.Vector3()).length()<3*span&&n.o.type!=="plane")boxes.push({id:n.o.id,box:n.box.clone()});
  }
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
      if(track){target=track.box.getCenter(new THREE.Vector3());points=[];for(let j=Math.max(0,f-4);j<=Math.min(N-1,f+4);j++){for(let q of per[j])points.push(...v3corners(q.box));}}
    }
    if(type==="pan"){
      target.addScaledVector(right,(u-.5)*hull.getSize(new THREE.Vector3()).x*.20);
    }
    // Fit with the tightest admissible span/distance. Nearby points also respect
    // perspective foreshortening. Padding is fixed before seeing any test prompt.
    let ymax=0,xmax=0,dist=.15;
    for(let p of points){let d=p.clone().sub(target),x=Math.abs(d.dot(right)),y=Math.abs(d.dot(up)),z=d.dot(axis);
      xmax=Math.max(xmax,x);ymax=Math.max(ymax,y);
      dist=Math.max(dist,z+.10,z+x/(.91*tanY*aspect),z+y/(.91*tanY));
    }
    let span=Math.max(.05,2*ymax/.91,2*xmax/(aspect*.91));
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
  return {camera,fit_frames:frames.length,world_bounds:{min:hull.min.toArray(),max:hull.max.toArray()},intent:type,requested_view:intent.view,geometry_rescaled:false};
}
function v3trace(){
  const s=instance,frames=[];
  for(let f=0;f<N;f++){
    s.pose(f/FPS);s.bounds();
    let nodes={},units={};
    for(let [id,n] of s.nodes){
      const bb=n.box,visible=s.visible(n)&&!bb.isEmpty(),pos=n.g.getWorldPosition(new THREE.Vector3()).toArray();
      nodes[id]={pos,visible,rot:n.state.rot.slice(),scale:n.state.scale.slice(),color:n.state.color_id,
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
      if(dist<65&&(!adj[k]||dist<adj[k].distance))adj[k]={ids:[a.id,b.id],f:frame.f,distance:dist,colors:[ca,cb]};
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
      let f0=from;
      while(f0<=to&&!ids.some(k=>row(k,f0)?.centroid_px))f0++;
      let best=0,net=null,worldmove=0,turn=0;
      for(let k of ids){
        if(f0>to)continue;
        let a=trace[f0].nodes[k];
        for(let f=f0;f<=to;f++){
          let b=trace[f].nodes[k],v=displacement(k,f0,f);if(!a||!b||!v)continue;
          let w=v3length(a.pos,b.pos),r=v3length(a.rot,b.rot);worldmove=Math.max(worldmove,w);turn=Math.max(turn,r);
          let mval=Math.hypot(...v);
          if(mval>best){best=mval;net=v;}
        }
      }
      let dir=e.direction||"any",axis=dir==="left"||dir==="right"?0:1,sign=dir==="left"||dir==="up"?-1:1;
      // Determine the first observed movement within the declared interval,
      // not its declared start/trigger. Epsilons resolve numeric noise only;
      // the original readable-motion thresholds below are unchanged.
      for(let k of ids){
        if(f0>to)continue;
        let fbase=f0>0&&row(k,f0-1)?.centroid_px?f0-1:f0;
        let a=trace[fbase].nodes[k];
        for(let f=f0;f<=to;f++){
          let b=trace[f].nodes[k],v=displacement(k,fbase,f);if(!a||!b||!v)continue;
          let directed=["left","right","up","down"].includes(dir);
          let moved=v3length(a.pos,b.pos)>1e-5&&(directed?sign*v[axis]>1e-3:Math.hypot(...v)>1e-3);
          let rotated=v3length(a.rot,b.rot)>1e-4&&s.nodes.get(k).o.type!=="sphere";
          if(signal==="rotate"&&!directed?rotated:moved||!directed&&signal==="auto"&&rotated){mark(f,"observed pose and screen motion");break;}
        }
      }
      if(["left","right","up","down"].includes(dir)){
        // Correct signed displacement from the start to the last visible frame.
        let vv=[];for(let k of ids){for(let f=to;f>=f0;f--){let v=displacement(k,f0,f);if(v){vv.push(sign*v[axis]);break;}}}
        let signed=vv.length?Math.min(...vv):0;m.signed_px=round(signed);pass=signed>=(axis===0?W:H)*.03;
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
  return {pass:passed,failed_groups:errors.length,errors,measures,contract_audit:contractAudit,observed_event_onsets:Object.fromEntries([...observed].map(([id,m])=>[id,{frame:m.observed_onset_frame,basis:m.onset_basis,signal_pass:m.signal_pass,order_check:m.order_check??null}])),contrast:Object.values(contrastWorst),requirement_coverage:coverage,wall_seconds:(performance.now()-start)/1000,
    measurement:"actual Color-ID centroids and silhouettes; fixed-world-anchor camera correction; contact AABB + visible pre/post response; not a full physical or semantic simulator"};
}
window.BAM3={fit:v3fit,extended:v3extended};
