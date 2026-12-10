from common import *
from qwen_api import *
import sys,argparse,math,concurrent.futures,fcntl,collections,io
import numpy as np
from PIL import Image
sys.path.insert(0,str(VG/"code/evaluation"))
import evaluate_video_qa_accuracy as vqa
import evaluate_video_autorubric_scores as vrub
import scoring as vscore
M=read(X/"configs/pilot_20_manifest.json");F=read(X/"configs/evaluation_adapter.json")
assert sha(X/"configs/pilot_20_manifest.json")==F["pilot_manifest_sha256"]
PILOTS={r["id"]:r for r in M["rows"]}
def summarize_media(value):
 if isinstance(value,dict):
  return {k:({"encoding":v.split(",",1)[0],"sha256":hashlib.sha256(__import__("base64").b64decode(v.split(",",1)[1])).hexdigest(),"bytes":len(__import__("base64").b64decode(v.split(",",1)[1]))} if k=="url" and isinstance(v,str) and v.startswith("data:") else summarize_media(v)) for k,v in value.items()}
 if isinstance(value,list):return [summarize_media(x) for x in value]
 return value
def request(root,name,p,validate):
 root.mkdir(parents=True,exist_ok=True);h=canonical(p);latest=root/(name+".json");attempt_payload=dict(p)
 def raise_cap(old):
  if "finish_reason=length" not in str(old.get("error",{}).get("message","")):return
  used=old.get("response",{}).get("body",{}).get("usage",{}).get("prompt_tokens",0)
  prev_cap=int(old.get("request",{}).get("max_tokens",p.get("max_tokens",8000)))
  cap=min(max(prev_cap*2,p.get("max_tokens",8000)),32000,65536-int(used)-128)
  if cap>attempt_payload.get("max_tokens",0):attempt_payload["max_tokens"]=cap
 if latest.exists():
  r=read(latest)
  if r.get("status")=="PASS" and h in (r["payload_sha256"],r.get("original_payload_sha256")):return r["parsed"]
  if h in (r.get("payload_sha256"),r.get("original_payload_sha256")):raise_cap(r)
 prev=len(list(root.glob(name+".attempt*.json")));last=None
 length_failures=[read(f) for f in root.glob(name+".attempt*.json") if "finish_reason=length" in str(read(f).get("error",{}).get("message",""))]
 if len(length_failures)>=3 and p.get("reasoning_effort")=="xhigh":
  attempt_payload["reasoning_effort"]="low";attempt_payload["max_tokens"]=min(p.get("max_tokens",8000),12000)
  if any(v.get("request",{}).get("reasoning_effort")=="low" for v in length_failures):
   attempt_payload.pop("reasoning_effort",None);attempt_payload["chat_template_kwargs"]={"enable_thinking":False};attempt_payload["max_tokens"]=min(p.get("max_tokens",8000),4096)
 for rep in range(3):
  at=prev+rep+1;t=time.perf_counter();r={"status":"FAIL","name":name,"attempt":at,"payload_sha256":canonical(attempt_payload),"original_payload_sha256":h,"started_at":now(),"request":summarize_media(attempt_payload)}
  if attempt_payload.get("reasoning_effort")!=p.get("reasoning_effort"):r["transport_effort_adjustment"]={"from":p.get("reasoning_effort"),"to":attempt_payload.get("reasoning_effort","nonthinking"),"reason":"same frozen visual question returned length-truncated response on at least three prior attempts; no valid score replaced"}
  if attempt_payload.get("max_tokens")!=p.get("max_tokens"):r["transport_cap_adjustment"]={"from":p.get("max_tokens"),"to":attempt_payload["max_tokens"],"reason":"prior length-truncated response; unchanged scoring prompt, judge, seed, temperature, media"}
  try:
   resp=api(attempt_payload);r["response"]=resp
   z=validate(resp);r["parsed"]=z;r["status"]="PASS";r["usage"]=usage(resp["body"])
  except Exception as e:r["error"]=err(e);last=e
  r["wall_seconds"]=time.perf_counter()-t;write(root/(name+f".attempt{at}.json"),r);write(latest,r)
  if r["status"]=="PASS":return r["parsed"]
  print(now(),root.parent.name,name,"retry",at,r["error"]["message"][:400],flush=True);raise_cap(r)
  if "finish_reason=length" in str(r.get("error",{}).get("message","")) and attempt_payload.get("reasoning_effort")=="low":
   attempt_payload.pop("reasoning_effort",None);attempt_payload["chat_template_kwargs"]={"enable_thinking":False};attempt_payload["max_tokens"]=min(p.get("max_tokens",8000),4096)
 raise last
def json_req(root,name,parts,validator,max_tokens=4000):
 p=payload(parts,max_tokens=max_tokens,reasoning_effort="xhigh",response_format={"type":"json_object"})
 return request(root,name,p,lambda r:validator(response_json(r)))
def video_req(root,name,video,text,validator):
 p=payload([{"type":"text","text":text},media_part(video,"video")],max_tokens=12000,reasoning_effort="xhigh",response_format={"type":"json_object"},
  media_io_kwargs={"video":{"fps":6,"num_frames":-1}},mm_processor_kwargs={"fps":6,"do_sample_frames":False})
 return request(root,name,p,lambda r:validator(response_json(r)))
def vgif(root,run,pilot,e):
 path=Path(run["worker"]["video"]["path"]);qs=e["original_qa_pairs"];rounds=vqa.build_dependency_rounds(qs);answers={}
 for k,qa in enumerate(rounds,1):
  text=vqa.build_dependency_round_prompt(round_index=k,total_rounds=len(rounds),current_round_qas=qa,locked_answers=answers)
  ids={q["id"] for q in qa}
  def validate(z):
   a=z.get("answers")
   assert isinstance(a,list) and len(a)==len(ids) and {p["id"] for p in a}==ids
   assert all(p["answer"] in ("Yes","No") and isinstance(p.get("reason"),str) for p in a)
   return {p["id"]:{"answer":p["answer"],"reason":p["reason"]} for p in a}
  answers.update(video_req(root,f"vgif_round{k:02d}",path,text,validate))
 rows,raw,correct,blocked=vqa.evaluate_predictions(qs,answers)
 obj=vscore.objective_score(correct,len(rows))
 def rubric(z):
  s=vrub.normalize_scores(z);assert set(s)=={"Cin","Pur","Mot","Phy"} and all(s[k]["reason"] for k in s)
  return {"scores":s,"summary":z.get("summary")}
 rub=video_req(root,"vgif_autorubric",path,vrub.build_autorubric_prompt(e),rubric)
 mean=vscore.mean_rubric_rating(rub["scores"]);sub=vscore.mean_rubric_score(rub["scores"]);vg=vscore.sample_vgif_score(obj,sub)
 caus=[q for q in rows if str(q.get("type")).lower()=="causal"]
 direct=[q for q in rows if not q["answer_match"] and q["dependency_passed"]];blockedrows=[q for q in rows if not q["dependency_passed"]]
 tags=pilot["question_diagnostic_tags"];types=collections.Counter(tags[q["id"]] for q in direct)
 return {"benchmark":"VGIF","objective":obj,"raw_correct":raw,"dependency_correct":correct,"question_count":len(rows),"dependency_blocked_official_count":blocked,"blocked_total":len(blockedrows),
    "nodes":rows,"qa_rounds":len(rounds),"rubric":rub,"mean_raw_rubric":mean,"subjective_code":sub,"subjective_paper":(mean-1)/4,"score":vg,"score_paper":vscore.sample_vgif_score(obj,(mean-1)/4),
    "causal_correct":sum(q["correct"] for q in caus),"causal_count":len(caus),"pass":obj>=.8 and all(q["correct"] for q in caus) and mean>=3,
    "failure_tags":dict(types),"blocked_ids":[q["id"] for q in blockedrows],"direct_failure_ids":[q["id"] for q in direct],"video_sample_fps":6}
class FrameFiles(dict):
 pass
def extract_frames(path,v,folder):
 folder.mkdir(parents=True,exist_ok=True);n=v["frames"];idx32=np.linspace(0,n-1,32,dtype=int).tolist();idx26=np.linspace(0,n-1,26,dtype=int).tolist()
 needed=sorted(set(idx32+idx26+[0,n//2,n-1]));files=FrameFiles({i:folder/f"frame-{i:03d}.jpg" for i in needed});files.fps=v["fps"]
 if not all(f.exists() for f in files.values()):
  select="select="+ "+".join(f"eq(n\\,{i})" for i in needed)
  w,h=v["width"],v["height"];raw=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-v","error","-threads","2","-i",str(path),"-an","-vf",select,"-vsync","0","-pix_fmt","rgb24","-f","rawvideo","pipe:1"])
  assert len(raw)==len(needed)*w*h*3,(path,len(raw))
  for i,fr in zip(needed,np.frombuffer(raw,dtype=np.uint8).reshape(len(needed),h,w,3)):
   im=Image.fromarray(fr);im.thumbnail((640,360));im.save(files[i],quality=92,subsampling=0)
 return idx32,idx26,files
def visual(files,indices,txt):
 q=[{"type":"text","text":txt}]
 for i in indices:
  q.extend([{"type":"text","text":f"Frame {i}, time {i/files.fps:.4f}s"},media_part(files[i])])
 return q
def binary(root,name,files,indices,question):
 p=payload(visual(files,indices,question+"\nAnswer only Yes or No; judge only visible evidence."),
  max_tokens=5,chat_template_kwargs={"enable_thinking":False},structured_outputs={"choice":["Yes","No"]},logprobs=True,top_logprobs=20,return_token_ids=True)
 def validate(r):
  assert r["http_status"]==200,(r["http_status"],str(r["body"])[:300])
  c=r["body"]["choices"][0];assert c["finish_reason"]=="stop"
  ans=c["message"]["content"].strip();assert ans in ("Yes","No")
  lp=c["logprobs"]["content"][0]["top_logprobs"];vals={v["token"].strip():v["logprob"] for v in lp if v["token"].strip() in ("Yes","No")}
  assert set(vals)=={"Yes","No"},("Both logprobs required",vals)
  a,b=vals["Yes"],vals["No"];p_yes=math.exp(a-max(a,b))/(math.exp(a-max(a,b))+math.exp(b-max(a,b)))
  return {"answer":ans,"p_yes":p_yes,"yes_logprob":a,"no_logprob":b}
 return request(root,name,p,validate)
def retrieval(root,name,files,frames,description):
 txt="Select the one frame that best matches the retrieval description. Inspect every supplied frame. If none perfectly matches, select the closest visible frame, do not invent an event. Return JSON {\"frame\":<one exact supplied integer frame index>,\"reason\":\"brief visible evidence\"}. Retrieval description: "+description
 def validate(z):
  assert type(z.get("frame"))==int and z["frame"] in frames and isinstance(z.get("reason"),str);return z
 return json_req(root,name,visual(files,frames,txt),validate,max_tokens=8000)
def discrete_single(n,raw):
 if n==1:return min(3,int(max(0,raw)*4))
 return 0 if raw<=1 else 1 if raw<=1.5 else 2 if raw<=2.25 else 3
def phyg(root,run,pilot,e):
 v=run["worker"]["video"];path=Path(v["path"]);n=v["frames"];idx32,idx26,files=extract_frames(path,v,root.parent/"frames")
 srows=[];scoreparts=[]
 for qi,q in enumerate(e["single"]["singleimage_question"]):
  ret=q["Retrieval Prompt"];st=q["Statement"];ant=q["Antonym"];prefix=f"phy_single{qi}"
  if ret=="Last Frame":
   a=binary(root,prefix+"_last_statement",files,[n-1],"Is the following statement true in this image? "+st)
   scoreparts.append(a["p_yes"]);srows.append({"question":q,"frame":n-1,"raw":a["p_yes"],"statement":a});continue
  found=retrieval(root,prefix+"_retrieve",files,idx32,ret);k=idx32.index(found["frame"]);neigh=idx32[max(0,k-2):min(len(idx32),k+3)];cands=[]
  for i in neigh:
   pr=binary(root,prefix+f"_{i}_ret",files,[i],"Does this frame visibly match the description? "+ret)
   ps=binary(root,prefix+f"_{i}_yes",files,[i],"Is the following statement true in this image? "+st)
   pn=binary(root,prefix+f"_{i}_no",files,[i],"Is the following statement true in this image? "+ant)
   den=ps["p_yes"]+pn["p_yes"];assert den>0
   qscore=ps["p_yes"]/den;cands.append({"frame":i,"retrieval":pr,"statement":ps,"antonym":pn,"qa_prob":qscore,"sum":pr["p_yes"]+qscore})
  best=max(cands,key=lambda a:(a["sum"],-abs(a["frame"]-found["frame"]),-a["frame"]))
  raw=best["qa_prob"] if len(e["single"]["singleimage_question"])==1 else best["sum"]
  scoreparts.append(raw);srows.append({"question":q,"retrieval":found,"candidate_frames":cands,"best":best,"raw":raw})
 single_raw=sum(scoreparts);single=discrete_single(len(scoreparts),single_raw)
 mq=e["multi"]["multiimage_question"];ret=mq["Retrieval Prompt"];desc=[mq["Description1"],mq["Description2"],F["phygen_explicit"][pilot["id"]]];mr=[];multi=0
 if ret=="Middle Frame":
  k=n//2;seqs=[[0,k],[k,n-1],[0,k,n-1]]
  for j,(seq,d) in enumerate(zip(seqs,desc),1):
   a=binary(root,f"phy_multi{j}",files,seq,"Do these images in this temporal order match this process description? "+d)
   credit=a["answer"]=="Yes";multi+=int(credit);mr.append({"frames":seq,"description":d,"qa":a,"credit":credit})
  mret={"frame":k,"fixed_middle":True}
 else:
  mret=retrieval(root,"phy_multi_retrieve",files,idx32,ret);k=idx32.index(mret["frame"]);near=idx32[max(0,k-2):min(len(idx32),k+3)]
  ret_scores={i:binary(root,f"phy_multi_ret_{i}",files,[i],"Does this frame match the retrieval description? "+ret) for i in near}
  for j,inds in enumerate((idx32[max(0,k-2):k+1],idx32[k:min(len(idx32),k+3)]),1):
   d=desc[j-1];rr=[]
   for i in inds:
    seq=[0,i] if j==1 else [i,n-1]
    a=binary(root,f"phy_multi{j}_{i}",files,seq,"Do these images in temporal order match this process description? "+d)
    val=ret_scores[i]["p_yes"]+int(a["answer"]=="Yes");rr.append({"frames":seq,"qa":a,"retrieval_p":ret_scores[i]["p_yes"],"sum":val})
   credit=max(v["sum"] for v in rr)>=1.5;multi+=int(credit);mr.append({"description":d,"candidates":rr,"credit":credit})
  seq=sorted(set([0,*near,n-1]));a=binary(root,"phy_multi3",files,seq,"Do these ordered images match the full physical process description? "+desc[2])
  val=max(x["p_yes"] for x in ret_scores.values())+int(a["answer"]=="Yes");credit=val>=1.5;multi+=int(credit);mr.append({"description":desc[2],"frames":seq,"qa":a,"sum":val,"credit":credit})
  mret["retrieval_probabilities"]={str(i):v for i,v in ret_scores.items()}
 vd=e["video"]["video_question"];assert set(vd)=={f"Description{i}" for i in range(1,5)}
 vt="Assess whether the entire ordered visual sequence follows the physical law. Use the original prompt, law and four official ordered descriptions. Choose the single best matching description, conservatively. Return JSON {\"choice\":1, \"reason\":\"brief visible evidence\"}.\nPrompt: "+pilot["prompt"]+"\nPhysical law: "+e["prompt_entry"]["physical_laws"]+"\n" + "\n".join(f"{i}: {vd[f'Description{i}']}" for i in range(1,5))
 def vv(z):
  assert type(z.get("choice"))==int and 1<=z["choice"]<=4 and isinstance(z.get("reason"),str);return z
 natural=json_req(root,"phy_video_naturalness",visual(files,idx26,vt),vv,max_tokens=8000);video=natural["choice"]-1;raw_mean=(single+multi+video)/3;discrete=round(raw_mean);passed=min(single,multi,video)>=2
 tags={}
 if single<2:tags["physical_key_phenomenon"]=1
 if multi<2:tags["physical_causal_order"]=1
 if video<2:tags["physical_naturalness"]=1
 return {"benchmark":"PhyGen","mode":"Qwen adapted three-stage; not original ensemble","single_raw":single_raw,"single":single,"single_details":srows,"multi":multi,"multi_details":mr,"multi_retrieval":mret,"video_naturalness":video,"video_choice":natural,"raw_mean_0_3":raw_mean,"discrete_0_3":discrete,"score":discrete/3,"pass":passed,"failure_tags":tags,"sample32":idx32,"sample26":idx26,"frames_sha256":{str(i):sha(f) for i,f in files.items()}}
def eval_run(job,run):
 out=X/"reports/evaluation"/(job["id"]+".json");folder=X/"artifacts/evaluation"/job["id"];folder.mkdir(parents=True,exist_ok=True)
 v=run["worker"]["video"];pilot=PILOTS[job["pilot"]];assert sha(v["path"])==v["sha256"] and sha(pilot["entry_path"])==pilot["entry_sha256"]
 r={"job":job["id"],"pilot":job["pilot"],"type":job["type"],"status":"FAIL","video":v["path"],"video_sha256":v["sha256"],"started_at":now(),"benchmark":job["benchmark"],"protocol_sha256":sha(X/"configs/evaluation_adapter.json")}
 try:
  e=read(pilot["entry_path"]);z=vgif(folder/"requests",run,pilot,e) if job["benchmark"]=="VGIF" else phyg(folder/"requests",run,pilot,e)
  r.update(status="PASS",result=z)
 except Exception as exc:r["error"]=err(exc);print(r["error"]["traceback"],flush=True)
 r["finished_at"]=now();write(out,r);print(now(),"evaluation",job["id"],r["status"],r.get("result",{}).get("score"),r.get("result",{}).get("pass"),flush=True)
 return r
def main():
 p=argparse.ArgumentParser();p.add_argument("--follow",action="store_true");p.add_argument("--workers",type=int,default=4);p.add_argument("--pure-only",action="store_true");a=p.parse_args()
 lock=(X/"logs/eval.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 jobs=[j for j in read(X/"configs/render_jobs.json") if not a.pure_only or j["type"]=="pure"];active={};attempted=set()
 def run_path(j):return X/"reports/runs"/(j["id"]+".json")
 def ev_path(j):return X/"reports/evaluation"/(j["id"]+".json")
 with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
  while True:
   for j in jobs:
    if len(active)>=a.workers:break
    jid=j["id"]
    if jid in attempted or not run_path(j).exists():continue
    run=read(run_path(j))
    if run["status"]!="PASS":continue
    if ev_path(j).exists() and read(ev_path(j)).get("status")=="PASS":attempted.add(jid);continue
    attempted.add(jid);active[pool.submit(eval_run,j,run)]=jid
   if active:
    done,_=concurrent.futures.wait(active,timeout=3,return_when=concurrent.futures.FIRST_COMPLETED)
    for f in done:f.result();active.pop(f)
   else:
    terminal=all(run_path(j).exists() and read(run_path(j))["status"] in ("PASS","FAIL","SKIP") for j in jobs)
    # A technical SKIP is provisional while the same coding history is being recovered.
    terminal=terminal and not any(j["type"]=="ref" and Path(j["coding_receipt"]).exists() and read(j["coding_receipt"]).get("status")=="RETRYING" for j in jobs)
    marker=X/"reports/generation_done.json"
    if not a.follow or (terminal and marker.exists() and read(marker).get("done")):break
    time.sleep(5)
 r={j["id"]:read(ev_path(j))["status"] if ev_path(j).exists() else "NOT_RUN" for j in jobs}
 write(X/"reports/evaluation_status.json",{"at":now(),"status":"PASS" if all(v=="PASS" for v in r.values()) else "PARTIAL","axes":r});print(now(),"evaluation follower done",collections.Counter(r.values()),flush=True)
if __name__=="__main__":main()
