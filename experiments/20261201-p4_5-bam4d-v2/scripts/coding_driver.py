"""BAM-4D v2: typed stable-ID patches, bounded thinking, finite stateless repair."""
from coding_model import *
import argparse,copy,concurrent.futures,fcntl,shlex,re,math
from bam_schema import scene_schema,patch_schema,visual_schema,validate_shape,apply_typed_patch
SCHEMA=(ROOT/"configs/bam_schema_prompt.txt").read_text()
VISUAL=(ROOT/"configs/bam_visual_prompt.txt").read_text()
MAX_REPAIRS=3
def compact(x):return json.dumps(x,ensure_ascii=False,separators=(",",":"),allow_nan=False)
def remote(rel):return REMOTE+"/"+str(rel)
def ssh_args():
 d=ROOT/"ssh_control";d.mkdir(exist_ok=True,mode=0o700)
 return ["ssh","-o","BatchMode=yes","-o","ConnectTimeout=12","-o","ControlMaster=auto","-o","ControlPersist=300","-o",f"ControlPath={d}/master","h200"]
def ssh(cmd,**kw):return subprocess.run([*ssh_args(),cmd],check=True,**kw)
def q(s):return shlex.quote(str(s))
def publish(rel,data):
 path=ROOT/rel
 if isinstance(data,(dict,list)):save(path,data);raw=path.read_bytes()
 elif isinstance(data,str):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(data);raw=data.encode()
 else:path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data);raw=data
 if LOCAL:
  r=remote(rel);tmp=r+"."+uuid.uuid4().hex+".tmp"
  ssh(f"mkdir -p -- {q(Path(r).parent)} && cat > {q(tmp)} && mv -f -- {q(tmp)} {q(r)}",input=raw,stdout=subprocess.DEVNULL)
 return path
def fetch(rel):
 path=ROOT/rel
 if LOCAL:
  result=ssh("cat -- "+q(remote(rel)),stdout=subprocess.PIPE)
  path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(result.stdout)
 return path
def sync_turn(folder):
 if not LOCAL:return
 # Transfer only exact finite call artifacts; never any runtime/authentication state.
 rel=folder.relative_to(ROOT);tar=subprocess.Popen(["tar","-C",str(ROOT),"-cf","-",str(rel)],stdout=subprocess.PIPE)
 try:
  ssh(f"tar -xf - -C {q(REMOTE)}",stdin=tar.stdout,stdout=subprocess.DEVNULL)
 finally:
  tar.stdout.close()
 assert tar.wait()==0
def parse_json(text):
 s=text.rsplit("</think>",1)[-1].strip()
 if s.startswith("```"):s=s.split("\n",1)[1].rsplit("```",1)[0].strip()
 def pairs(xs):
  d={}
  for k,v in xs:
   if k in d:raise ValueError("duplicate JSON key: "+k)
   d[k]=v
  return d
 z=json.loads(s,object_pairs_hook=pairs,parse_constant=lambda k:(_ for _ in ()).throw(ValueError("nonfinite "+k)))
 if not isinstance(z,dict):raise ValueError("expected JSON object")
 return z
def bounded_failure(kind,message,prior=None):
 # At most 260 UTF-8 bytes here, <300 tokens even without a local Qwen tokenizer.
 diag={"errors":[{"code":kind,"message":str(message)[:95]}],"omitted":0}
 rows=(prior or {}).get("errors",[])
 for e in rows:
  candidate={**diag,"errors":diag["errors"]+[e],"omitted":max(0,len(rows)-len(diag["errors"]))}
  if len(compact(candidate).encode())<=260:diag=candidate
 while len(compact(diag).encode())>260:
  diag["errors"][0]["message"]=diag["errors"][0]["message"][:-1]
 return diag
def qwen_turn(messages,folder,phase="initial",cur=None):
 from qwen_api import api
 schema=visual_schema() if phase=="visual" else scene_schema() if phase=="initial" else patch_schema(cur)
 p={"model":MODEL_QWEN,"stream":False,"messages":messages,"seed":42,"return_token_ids":True,
    "structured_outputs":{"json":schema,"disable_any_whitespace":True}}
 if phase=="visual":
  p.update(temperature=0,max_tokens=768,chat_template_kwargs={"enable_thinking":False})
 else:
  initial=phase=="initial"
  p.update(temperature=1.0,top_p=.95,top_k=20,min_p=0.0,presence_penalty=0.0,repetition_penalty=1.0,
           reasoning_effort="medium" if initial else "low",thinking_token_budget=2048 if initial else 512,
           max_tokens=12288 if initial else 8192)
 last=None
 for i in range(1,4):
  f=folder/("attempt"+str(i));f.mkdir(parents=True,exist_ok=True);save(f/"request.json",p)
  r={"status":"FAIL","model":MODEL_QWEN,"started_at":now(),"request_sha256":h(compact(p).encode()),
     "phase":phase,"effort":p.get("reasoning_effort","nonthinking"),"thinking_token_budget":p.get("thinking_token_budget"),
     "max_tokens":p["max_tokens"],"structured_schema_sha256":h(compact(schema).encode()),"structured_schema":True}
  t=time.monotonic();retry=False
  try:
   resp=api(p,timeout=1900);save(f/"response.json",resp)
   if resp["http_status"]!=200:
    retry=resp["http_status"] in (429,500,502,503,504)
    raise RuntimeError(f"HTTP {resp['http_status']}: {str(resp['body'])[:300]}")
   b=resp["body"];ch=b["choices"][0];r["usage"]=qwen_usage(b)
   if p.get("chat_template_kwargs",{}).get("enable_thinking") is False and not ch["message"].get("reasoning_content"):
    r["usage"]["reasoning_tokens"]=0;r["usage"]["reasoning_count_basis"]="explicit nonthinking; no reasoning content"
   r["finish_reason"]=ch.get("finish_reason");text=ch["message"].get("content") or ""
   if r["finish_reason"]!="stop" or not text:
    # Only incomplete transport may retry. No sampling retry of a completed response.
    if r["finish_reason"]=="length" and phase!="visual" and p.get("thinking_token_budget") is not None:
     retry=True;p={k:v for k,v in p.items() if k not in ("reasoning_effort","thinking_token_budget")}
     p.update(chat_template_kwargs={"enable_thinking":False},max_tokens=16384)
     r["next_transport_effort"]="explicit nonthinking, 16384 total output, identical messages and grammar after actual truncation"
    raise RuntimeError("Incomplete response: "+str(r["finish_reason"]))
   # Log grammar compliance independently of the completed transport receipt.
   try:
    val=parse_json(text);validate_shape(val,schema);r["structured_shape_ok"]=True
   except Exception as e:
    r["structured_shape_ok"]=False;r["structured_shape_error"]=str(e)[:260]
   r["status"]="PASS";(f/"content.txt").write_text(text);return text
  except Exception as e:
   r["error"]=f"{type(e).__name__}: {e}";last=e
   if isinstance(e,(TimeoutError,OSError)):retry=True
  finally:
   r["wall_seconds"]=time.monotonic()-t;r["finished_at"]=now();save(f/"model_receipt.json",r)
  if not retry or i==3:break
  time.sleep(4)
 raise last
def model_turn(messages,job,folder,phase="initial",cur=None):
 folder.mkdir(parents=True,exist_ok=True)
 save(folder/"messages.json",messages)
 if job["backbone"]=="qwen":return qwen_turn(messages,folder,phase,cur)
 last=None
 for i in range(1,3):
  f=folder/("attempt"+str(i));f.mkdir(exist_ok=True)
  try:
   text,r=closed_call(messages,f);(f/"content.txt").write_text(text);return text
  except Exception as e:
   last=e;time.sleep(3)
  finally:sync_turn(folder)
 raise last
def validate(job,ir,base,step,ruler2,preview=True):
 rel=base.relative_to(ROOT)/("validation_"+str(step))
 p=publish(rel/"ir.json",ir)
 args=["bash","scripts/p4_env.sh","cvm","python","scripts/bam_runner.py","--ir",str(rel/"ir.json"),"--out",str(rel),"--ruler2",str(int(ruler2))]
 if preview:args+=["--preview"]
 if LOCAL:
  try:ssh("cd "+q(REMOTE)+" && "+" ".join(q(v) for v in args)+" > "+q(str(rel/"runner.log"))+" 2>&1",stdout=subprocess.DEVNULL)
  except subprocess.CalledProcessError:pass # fetch actual runner evidence, not just SSH exit
 else:
  with (ROOT/rel/"runner.log").open("w") as f:
   # The runner returns its own precise terminal receipt.
   subprocess.run(args,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=False)
 r=load(fetch(rel/"validation.json"))
 if r["status"]=="FAIL":raise RuntimeError("validator runtime: "+str(r.get("error")))
 if r.get("preview") and LOCAL:fetch(rel/"preview.png")
 return r,rel
def render_final(base,ir):
 rel=base.relative_to(ROOT)/"final"
 publish(rel/"ir.json",ir)
 args=["bash","scripts/p4_env.sh","cvm","python","scripts/bam_runner.py","--ir",str(rel/"ir.json"),"--out",str(rel),"--mode","render"]
 if LOCAL:
  try:ssh("cd "+q(REMOTE)+" && "+" ".join(q(v) for v in args)+" > "+q(str(rel/"runner.log"))+" 2>&1",stdout=subprocess.DEVNULL)
  except subprocess.CalledProcessError:pass # fetch actual runner evidence, not just SSH exit
 else:
  with (ROOT/rel/"runner.log").open("w") as f:subprocess.run(args,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=False)
 r=load(fetch(rel/"render.json"));assert r["status"]=="PASS",r.get("error")
 return r,rel
def initial_msgs(prompt):return [{"role":"system","content":SCHEMA},{"role":"user","content":compact({"task":"INITIAL","prompt":prompt})}]
def repair_msg(prompt,cur,diag):return {"role":"user","content":compact({"task":"REPAIR","prompt":prompt,"current_ir":cur,"diagnostics":diag})}
def visual_msgs(prompt,img):return [{"role":"system","content":VISUAL},{"role":"user","content":[{"type":"text","text":prompt},content_image(img)]}]
def vision_diag(z):
 if not isinstance(z.get("ok"),bool):raise ValueError("visual check missing bool")
 issues=z.get("issues",[]);assert isinstance(issues,list)
 out=[]
 for a in issues[:3]:
  if isinstance(a,dict):out.append({"code":str(a.get("code","visual_issue"))[:40],"message":str(a.get("message",""))[:100]})
 if not z["ok"] and not out:out=[{"code":"visual_issue","message":"Visual check marked proxy unsuitable."}]
 result={"errors":out,"omitted":max(0,len(issues)-3)}
 while len(compact(result).encode())>260 and len(out)>1:out.pop();result["omitted"]+=1
 if len(compact(result).encode())>260 and out:out[0]["message"]=out[0]["message"][:40]
 return result
def color_suffix(ir):
 # No model call here. Enumerate actual declared color/label mapping, including transitions.
 groups={}
 def add(c,label):
  if c and label and label not in groups.setdefault(c,[]):groups[c].append(label)
 objs={o["id"]:o for o in ir["objects"]}
 relevant=set(o["id"] for o in ir["objects"] if o.get("role") in ("hero","group_part"))
 for e in ir["events"]:relevant.update(e["subjects"]);relevant.update(e.get("evidence",[]));relevant.update(a["target"] for a in e.get("effects",[]))
 for o in ir["objects"]:
  if o["id"] not in relevant:continue
  label=" ".join(o["label"].split());add(o["color_id"],label)
  for k in o.get("keyframes",[]):add(k.get("color_id"),label)
  # Part colors are mapped to the parent entity, not a hand-coded asset description.
  for p in o.get("parts",[]):add(p.get("color_id"),label+" (part)")
 for e in ir["events"]:
  for a in e.get("effects",[]):add(a.get("color_id"),objs[a["target"]]["label"])
 return "\n\nProxy color legend (semantic guide; preserve the original prompt's desired appearance): "+ "; ".join(c+": "+", ".join(vs) for c,vs in groups.items())+". Use the proxy for spatial layout and temporal motion, not as the required flat visual style."
def get_initial(job,base):
 source=job.get("initial_source")
 if source:
  assert not LOCAL
  p=ROOT/"artifacts/coding"/source/"initial.json";t=time.monotonic()
  while not p.exists():
   r=ROOT/"reports/coding"/(source+".json")
   if r.exists() and load(r)["status"] in ("FAIL","BLOCKED"):raise RuntimeError("Shared initial IR source failed")
   time.sleep(1)
  data=load(p);wait=time.monotonic()-t
  src=ROOT/"artifacts/coding"/source/"turns/initial"
  dst=base/"turns/initial_reused";dst.mkdir(parents=True,exist_ok=True)
  # Count exact original call cost in standalone counterfactual; no extra actual API call.
  for f in src.rglob("model_receipt.json"):
   d=dst/f.relative_to(src);z=load(f);z["reused_from"]=str(f);save(d,z)
  data["reused_from"]=source;save(base/"initial.json",data)
  return data["text"],wait,sum(load(f).get("wall_seconds",0) for f in dst.rglob("model_receipt.json"))
 try:text=model_turn(initial_msgs(job["prompt"]),job,base/"turns/initial")
 except Exception as e:
  # A terminal initial transport failure is still observable and can take one of the <=3 repairs.
  text="";print(job["id"],"initial transport failure",str(e)[:200],flush=True)
 publish(base.relative_to(ROOT)/"initial.json",{"text":text,"at":now()})
 return text,0,0
def coding(job):
 jid=job["id"];base=ROOT/"artifacts/coding"/jid;base.mkdir(parents=True,exist_ok=True);rel=base.relative_to(ROOT)
 out=Path("reports/coding")/(jid+".json");lock=(base/"driver.lock").open("a")
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 if (ROOT/out).exists() and load(ROOT/out)["status"]=="PASS":return load(ROOT/out)
 r={k:v for k,v in job.items() if k!="prompt"};r.update(status="RUNNING",started_at=now(),attempts=[],visual_checks=0,repair_rounds=0)
 publish(out,r);t=time.monotonic();wait_init=shared_sec=posthoc_sec=0
 cur=None;last_valid=None;visual_used=False;visual_round=None;visual_ok=None
 history=initial_msgs(job["prompt"]);ruler2=job["variant"]!="no_ruler2"
 try:
  text,wait_init,shared_sec=get_initial(job,base);history.append({"role":"assistant","content":text})
  raw=text;parse_note="initial";pending_error=None;prior_diag=None
  for step in range(MAX_REPAIRS+1):
   info={"round":step,"parse_mode":parse_note,"at":now()}
   if pending_error:
    info["parse_error_kind"],info["parse_error"]=pending_error;pending_error=None
   if step==0:
    try:cur=parse_json(raw)
    except Exception as e:
     cur=None;info["parse_error"]=str(e)[:130];info["parse_error_kind"]="initial_transport_or_empty" if not raw else "invalid_json"
   if cur is None or info.get("parse_error"):
    diag=bounded_failure(info.get("parse_error_kind","invalid_json"),info.get("parse_error","No complete scene object; return ir."),prior_diag)
    info.update(gate_pass=False,compile_ok=False,diagnostics=diag)
   else:
    v,vrel=validate(job,cur,base,step,ruler2)
    info.update(compile_ok=v["compile"]["ok"],gate_pass=v.get("gate_pass",False),validation=str(Path(remote(vrel) if LOCAL else ROOT/vrel)/"validation.json"),diagnostics=v["diagnostics"],diagnostic_tokens=v.get("diagnostic_tokens"),ir_tokens=v.get("ir_tokens"),world_pass=v.get("world",{}).get("pass"),projection_pass=v.get("projection",{}).get("pass"))
    diag=v["diagnostics"]
    if v["compile"]["ok"]:last_valid=(copy.deepcopy(cur),v,vrel,step)
    if info["gate_pass"]:
     if not visual_used and step<MAX_REPAIRS and v.get("preview"):
      visual_used=True;visual_round=step;r["visual_checks"]=1
      try:
       vz=parse_json(model_turn(visual_msgs(job["prompt"],ROOT/vrel/"preview.png"),job,base/"turns/visual","visual"))
       vd=vision_diag(vz);visual_ok=vz["ok"];r["visual_check"]={"status":"PASS","ok":visual_ok,"diagnostics":vd,"round":step}
       if not visual_ok:diag=vd
      except Exception as e:
       r["visual_check"]={"status":"FAIL","error":str(e)[:250],"round":step};visual_ok=None
     # A previously negative visual check may cause ONE patch; never ask for a second check.
     if visual_ok is not False or visual_round!=step:
      r["attempts"].append(info);break
   r["attempts"].append(info)
   print(jid,"round",step,"compile",info.get("compile_ok"),"gate",info.get("gate_pass"),"diag",diag,flush=True)
   if step==MAX_REPAIRS:break
   r["repair_rounds"]+=1
   prior_diag=diag
   u=repair_msg(job["prompt"],cur if cur is not None else {},diag)
   if job["variant"]=="history":
    history.append(u);msgs=copy.deepcopy(history)
   else:msgs=[{"role":"system","content":SCHEMA},u]
   kind="repair_transport"
   try:
    raw=model_turn(msgs,job,base/"turns"/f"repair{step+1:02d}","repair",cur)
    if job["variant"]=="history":history.append({"role":"assistant","content":raw})
    kind="invalid_json";response=parse_json(raw)
    kind="patch_schema_or_semantics";cur,parse_note=apply_typed_patch(cur,response)
   except Exception as e:
    # Atomic stable-ID edits: on failure preserve the existing IR and useful prior diagnosis.
    r["attempts"][-1]["repair_error"]=str(e)[:250];r["attempts"][-1]["repair_error_kind"]=kind
    pending_error=(kind,str(e)[:130]);parse_note="invalid_repair"
   publish(out,r)
  if last_valid is None:raise RuntimeError("No executable IR after initial plus three bounded repairs")
  final,v,vrel,step=last_valid
  r["selected_round"]=step;r["gate_pass"]=v["gate_pass"];r["selected_ir_tokens"]=v["ir_tokens"]
  r["accepted"]=bool(v["gate_pass"] and not (visual_ok is False and visual_round==step))
  r["delivery_status"]="GATE_ACCEPTED" if r["accepted"] else "BUDGET_EXHAUSTED_EXECUTABLE_PROXY"
  r["visual_repaired_not_rechecked"]=visual_ok is False and step>visual_round
  rr,rrrel=render_final(base,final);r["proxy"]=rr["proxy"];r["cover"]=rr["cover"];r["preview"]=rr["preview"];r["proxy_render_seconds"]=rr["render_seconds"];r["render_receipt"]=str(Path(remote(rrrel) if LOCAL else ROOT/rrrel)/"render.json")
  ap=publish(rel/"augmented_prompt.txt",job["prompt"].strip()+color_suffix(final));r["augmented_prompt"]={"path":remote(rel/"augmented_prompt.txt") if LOCAL else str(ap),"sha256":h(ap.read_bytes())}
  r["final_ir"]={"path":remote(rrrel/"ir.json") if LOCAL else str(ROOT/rrrel/"ir.json"),"sha256":h((ROOT/rrrel/"ir.json").read_bytes()) if (ROOT/rrrel/"ir.json").exists() else None}
  if not ruler2:
   ts=time.monotonic();v2,_=validate(job,final,base,"posthoc",True,False);posthoc_sec=time.monotonic()-ts
  else:v2=v
  w=v2["world"];b=v2["projection"]
  r["dual_ruler"]={"both_pass":w["pass"] and b["pass"],"world_pass":w["pass"],"projection_pass":b["pass"],"world_score":w["score"],"projection_safe_margin":b["safe_margin_score"],"joint_margin":(w["score"]+b["safe_margin_score"])/2,
    "world_seconds":w["wall_seconds"],"projection_seconds":b["wall_seconds"],"spatial":b["spatial"],"events":b["events"],"world_failed_groups":w["failed_groups"],"projection_failed_groups":b["failed_groups"],"posthoc_only":not ruler2}
  r["status"]="PASS"
 except Exception as e:
  r.update(status="FAIL",error=f"{type(e).__name__}: {e}");print(jid,"FAIL",str(e)[:300],flush=True)
 finally:
  r["actual_wall_seconds"]=time.monotonic()-t;r["initial_wait_seconds"]=wait_init;r["initial_reused_wall_seconds"]=shared_sec;r["posthoc_seconds"]=posthoc_sec
  r["coding_wall_seconds"]=r["actual_wall_seconds"]-wait_init+shared_sec-posthoc_sec
  r["model_cost"]=aggregate(base/"turns");r["finished_at"]=now();publish(out,r)
  print(now(),jid,r["status"],r.get("delivery_status"),r.get("selected_ir_tokens"),r["coding_wall_seconds"],flush=True)
 return r
def main():
 p=argparse.ArgumentParser();p.add_argument("--backbone",choices=("qwen","closed"),required=True);p.add_argument("--workers",type=int,default=8);p.add_argument("--id");a=p.parse_args()
 assert LOCAL==(a.backbone=="closed")
 jobs=[j for j in load(ROOT/"configs/coding_jobs.json") if j["backbone"]==a.backbone and (not a.id or j["id"]==a.id)]
 assert jobs
 with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
  fs={pool.submit(coding,j):j["id"] for j in jobs}
  for f in concurrent.futures.as_completed(fs):
   try:f.result()
   except Exception as e:
    print("driver failure",fs[f],str(e)[:250],flush=True)
    z={"id":fs[f],"status":"FAIL","error":str(e),"finished_at":now()};publish(Path("reports/coding")/(fs[f]+".json"),z)
 print("coding batch done",a.backbone,flush=True)
if __name__=="__main__":main()
