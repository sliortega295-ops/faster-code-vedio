"""Sealed unseen-only evidence, paired bootstrap, Dev+Holdout pooled table.
This CPU report never generates or selects a video, route or candidate."""
from common import *
from p16_contract import verify,P15
import math,statistics as st,collections,copy,csv,textwrap
import numpy as np
from PIL import Image,ImageDraw,ImageFont
R=X/"reports";F=X/"artifacts/figures"
KEYS=("pure","cvm","bam","route_full","route_draft")
NAMES={"pure":"Pure H3","cvm":"CVM-Qwen + Full20","bam":"Frozen v4.2 + Full20","route_full":"4A Fork + Full20","route_draft":"4B Fork + Draft"}
FIELDS=("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")
def num(x):return type(x) in (int,float) and math.isfinite(x)
def mean(xs):
 z=[x for x in xs if num(x)];return st.mean(z) if z else None
def fmt(x,d=3):return f"{x:.{d}f}" if num(x) else "NA"
def value(q):return q.get("strict_pass",q.get("pass"))
def addall(xs):return sum(xs) if all(num(x) for x in xs) else None
def rr(p,v):
 z=load(p)
 if z.get("status")!="PASS":return None
 assert z.get("video_sha256")==v["sha256"],p
 return z["result"]
def category(c):return {"spatial_relationships":"Spatial","motion_binding":"Motion","generative_numeracy":"Count"}[c["category"]]

def iou(a,b):
    area=lambda q:max(0,q[2]-q[0])*max(0,q[3]-q[1])
    ov=area([max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])]);return ov/max(1e-18,area(a)+area(b)-ov)

def independent(z,e):
    """Exactly P13's frozen spatial independent-box sensitivity, not primary score."""
    if not z:return {"score":None,"strict_pass":None}
    if e.get("spatial") is None:return {"score":z["score"],"strict_pass":z["strict_pass"],"applicable":False}
    a,b=e["object_1"],e["object_2"];h,w=z["shape"][1:3];fs=[]
    for x in z["frames"]:
        aa,bb=x["boxes"][a],x["boxes"][b];cand=[]
        for u in aa:
            au=u["box"]
            for v in bb:
                bv=v["box"];ov=iou(au,bv);dx=((au[0]+au[2])-(bv[0]+bv[2]))/(2*w);dy=((au[1]+au[3])-(bv[1]+bv[3]))/(2*h)
                rel=("left" if dx<0 else "right") if abs(dx)>abs(dy) else ("above" if dy<0 else "below")
                if rel==e["spatial"] and ov<.5:cand.append((.5*(1-ov)+.25*(u["confidence"]+v["confidence"]),ov))
        best=max(cand) if cand else None;fs.append((bool(best),.4+.6*(1-best[1]) if best else .4 if aa and bb else .2 if aa or bb else 0.))
    return {"score":mean([v for _,v in fs]),"strict_pass":sum(x for x,_ in fs)>=12,"independent_frames":sum(x for x,_ in fs),"applicable":True,"threshold":"IoU<0.5; frozen original relation formula"}
def nms_count(boxes,across=True):
 # Separate posthoc sensitivity, never replace original or calibrated.
 a=sorted([(l,b) for l,bs in boxes.items() for b in bs],key=lambda q:(-float(q[1]["confidence"]),q[0],tuple(q[1]["box"])))
 keep=[];removed=[]
 for l,b in a:
  ov=[(x,c,iou(b["box"],c["box"])) for x,c in keep if (across or x==l) and iou(b["box"],c["box"])>=.5]
  if ov:
   x,c,v=max(ov,key=lambda q:q[2]);removed.append({"suppressed":l,"retained":x,"iou":v})
  else:keep.append((l,b))
 return collections.Counter(l for l,b in keep),removed
def count_sensitivity(o,e):
 if not o:return {}
 labs=[x.strip() for x in e["objects"].split(",")];nums=[int(x.strip()) for x in e["numbers"].split(",")];out=[]
 for f in o["frames"]:
  counts,removed=nms_count(f["boxes"]);n=sum(counts.get(k,0)==g for k,g in zip(labs,nums))/len(nums)
  out.append({"frame":f["frame"],"exclusive_count":dict(counts),"score":n,"cross_removed":[v for v in removed if v["suppressed"]!=v["retained"]]})
 return {"score":mean([q["score"] for q in out]),"strict":sum(q["score"]==1 for q in out)>=12,"cross_conflict_frames":sum(bool(q["cross_removed"]) for q in out),"frames":out,"basis":"posthoc class-agnostic confidence-greedy IoU>=.5 sensitivity; not ground truth"}
def interval_union(xs):
 q=[]
 for a,b in sorted(xs):
  if b<a:continue
  if q and a<=q[-1][1]:q[-1][1]=max(q[-1][1],b)
  else:q.append([a,b])
 return sum(b-a for a,b in q)
def interval(a,b):
 if not a or not b:return None
 try:return (datetime.datetime.fromisoformat(a).timestamp(),datetime.datetime.fromisoformat(b).timestamp())
 except ValueError:return None
def cvm_cost(j):
 p=Path(j["coding_receipt"]);c=read(p);raw=Path(c["original_coding_receipt"]);assert sha(raw)==c["original_coding_receipt_sha256"]
 root=X/"artifacts/coding"/j["id"]/"turns";calls=[];llm=[];cpu=[]
 for f in sorted(root.rglob("model_receipt.json")):
  q=read(f);u=q.get("usage") or {};iv=interval(q.get("started_at"),q.get("finished_at"))
  if iv:llm.append(iv)
  calls.append({"path":str(f),"sha256":sha(f),"status":q.get("status"),"finish_reason":q.get("finish_reason"),"wall_seconds":q.get("wall_seconds"),"usage":{k:u.get(k) for k in FIELDS},"reasoning_count_basis":u.get("reasoning_count_basis"),"logical_turn":next((x for x in f.parts if x.startswith("turn_")),None)})
 cov={k:sum(type(q["usage"].get(k)) is int for q in calls) for k in FIELDS}
 totals={k:sum(q["usage"][k] for q in calls if type(q["usage"].get(k)) is int) for k in FIELDS}
 expected=c.get("model_cost",{});old=expected.get("tokens",{})
 for k in FIELDS:
  if old.get(k+"_known_sum") is not None:assert old[k+"_known_sum"]==totals[k],(j["id"],k)
 if expected.get("attempted_model_calls") is not None:assert len(calls)==expected["attempted_model_calls"]
 unreceipted=[str(p) for p in root.glob("turn_*/attempt_*") if p.is_dir() and not (p/"model_receipt.json").exists()]
 unknown=sum(not(type(q["usage"].get("input_tokens")) is int and type(q["usage"].get("output_tokens")) is int) for q in calls)+len(unreceipted)
 for q in c.get("render_records",[]):
  iv=interval(q.get("started_at"),q.get("finished_at"))
  if iv:cpu.append(iv)
 L=interval_union(llm);C=interval_union(cpu);both=interval_union(llm+cpu);recorded=c.get("wall_seconds");wall=max(recorded,both) if num(recorded) else both
 tools=c.get("tool_records",[]);edits={q["turn"] for q in tools if q.get("status")=="PASS" and q.get("name") in ("write_file","replace_text") and str(q.get("result",{}).get("path","")).startswith("case/")}
 turns=c.get("interaction_rounds",len(list(root.glob("turn_*"))))
 failed_edits=sum(q.get("status")!="PASS" and q.get("name") in ("write_file","replace_text") for q in tools)
 z={"coding_status":c["status"],"coding_tokens":totals["input_tokens"]+totals["output_tokens"],"token_input":totals["input_tokens"],"token_cached":totals["cached_input_tokens"],"token_output":totals["output_tokens"],"token_reasoning":totals["reasoning_tokens"],"token_coverage":cov,"token_calls":len(calls),"unknown_core_usage_calls":unknown,"complete_usage":unknown==0,"coding_wall_s":wall,"coding_recorded_active_wall_s":recorded,"coding_llm_s":L,"coding_cpu_union_s":C,"coding_llm_cpu_overlap_s":max(0,L+C-both),"coding_other_s":max(0,wall-both),"proxy_cpu_wall_s":C,"coding_receipt":str(raw),"proxy":c.get("proxy"),"interaction_rounds":turns,"code_edit_turns":len(edits),"non_edit_turns":max(0,turns-len(edits)),"failed_edit_tools":failed_edits,"tool_errors":c.get("tool_errors",sum(q.get("status")!="PASS" for q in tools)),"render_calls":len(c.get("render_records",[])),"render_errors":sum(q.get("status")!="PASS" for q in c.get("render_records",[])),"coding_error":c.get("error"),"token_ledger":calls,"unreceipted_attempts":unreceipted,"cost_basis":"P9 actual provider receipt sums; union of stamped calls/renders, conservative max of active case wall and union; no negative residual"}
 return z
def bam_cost(c):
 p=X/"reports/coding/v4.2"/(c["id"]+".json");z=read(p);co=z["coding_cost"];t=z["timing"];wall=max(z["coding_wall_seconds"],t["llm_cpu_union_s"])
 return {"coding_status":z["status"],"coding_tokens":co["total_tokens"],"token_input":co["input_tokens"],"token_cached":co["cached_input_tokens"],"token_output":co["output_tokens"],"token_reasoning":co["reasoning_tokens"],"token_coverage":co["coverage"],"token_calls":co["calls"],"unknown_core_usage_calls":co["unknown_core_usage_calls"],"complete_usage":co["complete_usage"],"coding_wall_s":wall,"coding_recorded_active_wall_s":z["coding_wall_seconds"],"coding_llm_s":t["llm_union_s"],"coding_cpu_union_s":t["cpu_union_s"],"coding_llm_cpu_overlap_s":t["overlap_s"],"coding_other_s":max(0,wall-t["llm_cpu_union_s"]),"proxy_cpu_wall_s":z.get("proxy_cpu_wall_s"),"coding_receipt":str(p),"proxy":z.get("proxy"),"fitted_ir":z.get("final_ir"),"dual_pass":z["selected_validation"].get("dual_pass"),"gate_pass":z["gate_pass"],"diagnostics":z["selected_validation"].get("diagnostics"),"blind_proxy":z["blind"].get("result"),"delivery":z.get("delivery"),"interaction_rounds":None,"code_edit_turns":None,"cost_basis":z["coding_wall_basis"],"initial_candidates":len(z["candidates"])}
def zero_cost():return {**{k:0 for k in ("coding_tokens","token_input","token_cached","token_output","token_reasoning","token_calls","unknown_core_usage_calls","coding_wall_s","coding_llm_s","coding_cpu_union_s","coding_other_s","proxy_cpu_wall_s")},"coding_status":"NOT_REQUIRED","complete_usage":True}
def score_job(c,j):
 r=load(j["receipt"]);w=r.get("worker",{});v=w.get("video") if r.get("status")=="PASS" else None
 if v:assert sha(v["path"])==v["sha256"]
 o=rr(R/"objective"/(j["id"]+".json"),v) if v else None
 ca=rr(R/"objective_calibrated"/(j["id"]+".json"),v) if v else None
 ev=rr(R/"evaluation"/(j["id"]+".json"),v) if v else None
 ap=rr(R/"style_eval"/(j["id"]+".json"),v) if v else None
 e=read(c["entry_path"]);ind=independent(o,e) if o else {}
 sens=count_sensitivity(o,e) if o and c["category"]=="generative_numeracy" else {}
 return {"job_id":j["id"],"generation_status":r.get("status","MISSING"),"video":v,"original_score":o.get("score") if o else None,"strict_pass":value(o) if o else None,"calibrated_score":ca.get("score") if ca else None,"calibrated_pass":value(ca) if ca else None,"independent_box_score":ind.get("score"),"independent_box_pass":ind.get("strict_pass"),"count_cross_label_sensitivity":sens,"vlm_score":ev.get("score") if ev else None,"vlm_pass":value(ev) if ev else None,"appearance":ap.get("score") if ap else None,"naturalness":ap.get("naturalness") if ap else None,"final_review_reason":ev.get("reason") if ev else None,"appearance_reason":ap.get("reason") if ap else None,"h3_service_s":w.get("service_seconds"),"h3_denoise_s":w.get("generation_seconds",w.get("denoise_s")),"h3_peak_vram_mib":w.get("peak_allocated_mib",w.get("torch_peak",{}).get("allocated_mib")),"evaluation_evidence":{k:o[k] for k in ("failure_diff","detected_frames","strict_frame_fraction","background_tracks","objects","direction_correct_fraction") if o and k in o},"calibrated_tracking_valid":ca.get("tracking_valid") if ca else None,"reference_sha256":j.get("style_ref",{}).get("sha256") if j.get("style_ref") else None,"receipt":j["receipt"]}
def all_rows():
 m=verify(gpu=True)["rows"];log={r["id"]:r for r in read(X/"configs/logical_arms.json")};rt={r["id"]:r for r in read(X/"configs/p16_route_manifest.json")["rows"]};ns={r["id"]:r for r in read(X/"configs/p16_native_manifest.json")["cases"]}
 rows=[]
 for c in m:
  pid=c["id"];l=log[pid];g=rt[pid];p=score_job(c,l["pure"]);p.update(zero_cost(),route="NATIVE",total_dit_nfe=20,nominal_total_dit_nfe=20,service_sum_s=p["h3_service_s"],incurred_service_s=p["h3_service_s"],source_pure_h3_s=0,gate_wall_s=0.)
  pw=read(l["pure"]["receipt"])["worker"];fw=read(ns[pid]["preview_jobs"][0]["receipt"])["worker"]
  assert pw["actual_snapshot_resume"] and pw["nfe"]==20 and fw["nfe"]==10
  full_probe=addall([pw["service_seconds"],fw["branch_denoise_s"],fw["decode_s"],fw["encode_validate_s"],g["gate_wall_s"]])
  draft_probe=addall([fw["service_seconds"],g["gate_wall_s"]])
  def coded(j,co,first,style_cpu,nfe,nominal,route):
   z=score_job(c,j);delivered=z["generation_status"]=="PASS"
   total=addall([first,style_cpu,co["coding_wall_s"],z["h3_service_s"]]) if delivered else None
   incurred=addall([first,style_cpu,co["coding_wall_s"],z["h3_service_s"] if delivered else 0.])
   z.update(co,route=route,service_sum_s=total,incurred_service_s=incurred,total_dit_nfe=nfe+(20 if delivered else 0),nominal_total_dit_nfe=nominal+(20 if delivered else 0),first_round_s=first,style_preprocess_s=style_cpu)
   return z
  cc=cvm_cost(l["cvm"]);bc=bam_cost(c);fc=l["pure_reference"]["cpu_seconds"];dc=l["draft_reference"]["cpu_seconds"]
  cv=coded(l["cvm"],cc,pw["service_seconds"],fc,20,20,"UNCONDITIONAL_CODE");b=coded(l["bam"],bc,pw["service_seconds"],fc,20,20,"UNCONDITIONAL_CODE")
  if g["pass"]:
   a=copy.deepcopy(p);d=copy.deepcopy(p)
   for z in (a,d):z.update(route="PASS_REUSE_RESUMED_PURE",total_dit_nfe=22,nominal_total_dit_nfe=22,service_sum_s=full_probe,incurred_service_s=full_probe,first_round_s=full_probe,gate_wall_s=g["gate_wall_s"],reused_video=True)
  else:
   a=coded(l["route_full"],bc,full_probe,fc,22,20,"FAIL_CODE_FULL20");d=coded(l["route_draft"],bc,draft_probe,dc,10,10,"FAIL_CODE_DRAFT")
   a["reused_video"]=True;d["reused_video"]=False
   for z in (a,d):z["gate_wall_s"]=g["gate_wall_s"]
  # All gate provider usage is separately disclosed; PASS still has zero
  # Coding tokens, not zero VLM gate tokens. Never bill gate as free compute.
  gre=read(g["receipt"]["path"]);calls=gre.get("attempts",[]);u=[x.get("usage") or {} for x in calls]
  gate_tokens=sum(x["total_tokens"] for x in u if type(x.get("total_tokens")) is int);g=copy.deepcopy(g);g.update(gate_tokens_known=gate_tokens,gate_attempts=len(calls),gate_usage_known=sum(type(q.get("total_tokens")) is int for q in u))
  for z in (a,d):z["gate_tokens_known"]=gate_tokens
  rows.append({"task":pid,"group":category(c),"prompt":c["prompt"],"source_line":c["line_index"],"route":g,"fork_preview":{"video":fw["video"],"nfe":10,"service_seconds":fw["service_seconds"],"branch_s":fw["branch_denoise_s"],"decode_s":fw["decode_s"]},"methods":{"pure":p,"cvm":cv,"bam":b,"route_full":a,"route_draft":d}})
 return rows
def agg(rows,k):
 q=[r["methods"][k] for r in rows if r["methods"].get(k) is not None]
 if not q:return None
 s=[v["original_score"] for v in q if num(v.get("original_score"))]
 out={"n":len(q),"delivered":sum(v.get("generation_status")=="PASS" for v in q),"valid_score_n":len(s),"valid_score_mean":mean(s),"delivery_adjusted_score":sum(s)/len(q),"strict_pass":sum(v.get("strict_pass") is True for v in q),"unknown_core_usage_calls":sum(v.get("unknown_core_usage_calls",0) or 0 for v in q)}
 for f in ("calibrated_score","independent_box_score","vlm_score","appearance","naturalness","coding_tokens","token_input","token_cached","token_output","token_reasoning","coding_wall_s","coding_llm_s","proxy_cpu_wall_s","coding_other_s","service_sum_s","incurred_service_s","total_dit_nfe","nominal_total_dit_nfe","interaction_rounds","code_edit_turns","non_edit_turns","gate_tokens_known"):
  vals=[v.get(f) for v in q if num(v.get(f))];out[f+"_mean"]=mean(vals);out[f+"_n"]=len(vals)
 cs=[(v.get("count_cross_label_sensitivity") or {}).get("score",v.get("original_score")) for v in q]
 out["cross_label_sensitivity_delivery_score"]=sum(x for x in cs if num(x))/len(q)
 return out
def paired(rows,a,b,f):
 def get(q):
  if f=="delivery_adjusted_score":return q["original_score"] if num(q.get("original_score")) else 0.
  if f=="strict_delivery":return float(q.get("strict_pass") is True)
  if f=="cross_label_sensitivity":return (q.get("count_cross_label_sensitivity") or {}).get("score",q.get("original_score"))
  return q.get(f)
 q=[(get(r["methods"][a]),get(r["methods"][b])) for r in rows if r["methods"].get(a) is not None and r["methods"].get(b) is not None];q=[(x,y) for x,y in q if num(x) and num(y)]
 if not q:return {"n":0,"base":None,"new":None,"delta":None,"ci95":None}
 ds=np.array([y-x for x,y in q]);rng=np.random.default_rng(42);bs=ds[rng.integers(len(ds),size=(10000,len(ds)))].mean(1)
 return {"n":len(q),"base":mean([x for x,y in q]),"new":mean([y for x,y in q]),"delta":float(ds.mean()),"ci95":[float(x) for x in np.percentile(bs,[2.5,97.5])],"wins":int((ds>1e-9).sum()),"ties":int((abs(ds)<=1e-9).sum()),"losses":int((ds<-1e-9).sum())}
def rank(v):
 a=np.asarray(v,float);out=np.empty(len(a));order=np.argsort(a,kind="stable");i=0
 while i<len(a):
  j=i+1
  while j<len(a) and a[order[j]]==a[order[i]]:j+=1
  out[order[i:j]]=(i+j-1)/2;i=j
 return out
def spearman(x,y):
 if len(x)<2:return None
 a,b=rank(x),rank(y)
 return float(np.corrcoef(a,b)[0,1]) if np.std(a)>0 and np.std(b)>0 else None
def gate_metrics(rows):
 q=[(r["methods"]["pure"].get("strict_pass"),r["route"]["pass"]) for r in rows if type(r["methods"]["pure"].get("strict_pass")) is bool];tp=sum(x and y for x,y in q);tn=sum(not x and not y for x,y in q);fp=sum(not x and y for x,y in q);fn=sum(x and not y for x,y in q)
 s=[(r["route"]["score"]/4,r["methods"]["pure"]["original_score"]) for r in rows if num(r["route"].get("score")) and num(r["methods"]["pure"].get("original_score"))]
 return {"planned":len(rows),"truth_valid":len(q),"gate_valid":sum(r["route"]["status"]=="PASS" for r in rows),"direct":sum(r["route"]["pass"] for r in rows),"escalated":sum(not r["route"]["pass"] for r in rows),"TP":tp,"TN":tn,"FP":fp,"FN":fn,"accuracy":(tp+tn)/len(q) if q else None,"f1":2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,"fpr":fp/(fp+tn) if fp+tn else None,"fnr":fn/(fn+tp) if tp+fn else None,"spearman_score_vs_pure_objective":spearman([x for x,y in s],[y for x,y in s]),"spearman_n":len(s),"failed_gate_policy":"fail closed; technical gate failures not called valid scores"}
def combined(rows):
 p=P15/"reports/p15_summary.json";d=read(P15/"reports/stage_done.json");assert sha(p)==d["summary_sha256"]
 old=read(p);q=[]
 for r in old["rows"]:
  if r["difficulty"]!="Medium":continue
  q.append({"task":r["task"],"group":r["group"],"cohort":"Dev","methods":{"pure":r["methods"]["pure"],"cvm":r["methods"]["cvm"],"bam":r["methods"]["full"]}})
 assert len(q)==12 and not ({r["task"] for r in q}&{r["task"] for r in rows})
 all_=q+[{**r,"cohort":"Holdout"} for r in rows]
 a={k:agg(all_,k) for k in ("pure","cvm","bam")}
 return {"dev_summary_sha256":sha(p),"n":24,"groups":a,"common_valid_pair":paired(all_,"cvm","bam","original_score"),"delivery_pair":paired(all_,"cvm","bam","delivery_adjusted_score"),"known_token_compression":a["cvm"]["coding_tokens_mean"]/a["bam"]["coding_tokens_mean"] if a["bam"]["coding_tokens_mean"] else None,"not_independent_generalization_test":True}
def font(n,b=False):return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if b else "")+".ttf",n)
def fr(v,indices):
 if not v:return [None]*len(indices)
 assert sha(v["path"])==v["sha256"];return [Image.fromarray(a) for a in frames(v["path"],indices)]
def grid(rows,proxy=False):
 heads=("CVM f0","CVM f62","CVM f123","v4.2 f0","v4.2 f62","v4.2 f123") if proxy else tuple(NAMES[k] for k in KEYS)
 LW=330;CW=290 if proxy else 350;RH=202 if proxy else 247;HH=100;W=LW+len(heads)*CW+18;H=HH+RH*len(rows)+35
 im=Image.new("RGB",(W,H),"#edf3f7");d=ImageDraw.Draw(im)
 d.text((14,8),"P16 | Untouched Holdout-12 — "+("actual CPU proxies" if proxy else "actual encoded outputs, frame 62"),font=font(27,True),fill="#173853")
 d.text((14,48),"Frozen v4.2 and P9 CVM, no sample swap. Missing delivery remains explicit. Routed arms reuse identical Pure or Full20 outputs.",font=font(15),fill="#46657e")
 for j,k in enumerate(heads):d.text((LW+j*CW+7,72),k,font=font(16,True),fill="#284965")
 for i,r in enumerate(rows):
  y=HH+i*RH;m=r["methods"];d.rounded_rectangle((6,y,LW-4,y+RH-6),8,fill="white",outline="#d2dce7")
  d.text((14,y+7),r["task"]+" · "+r["group"],font=font(16,True),fill="#203a53")
  for k,line in enumerate(textwrap.wrap(r["prompt"],38)[:7]):d.text((14,y+34+17*k),line,font=font(13),fill="#4a6276")
  d.text((14,y+RH-51),"Fork "+("PASS" if r["route"]["pass"] else "FAIL"),font=font(14,True),fill="#147a63")
  if proxy:
   qs=fr(m["cvm"].get("proxy"),[0,62,123])+fr(m["bam"].get("proxy"),[0,62,123])
   for j,q in enumerate(qs):
    x=LW+j*CW+3;d.rounded_rectangle((x,y,x+CW-5,y+RH-5),5,fill="white")
    if q:q.thumbnail((CW-12,170));im.paste(q,(x+3,y+4))
    else:d.text((x+14,y+72),"NO PROXY",font=font(16,True),fill="#a94449")
    z=m["cvm" if j<3 else "bam"];d.text((x+5,y+173),f"{z['coding_status']} | {fmt(z.get('coding_tokens',0)/1000,1)}K tokens",font=font(13),fill="#264c68")
  else:
   for j,k in enumerate(KEYS):
    z=m[k];x=LW+j*CW+3;d.rounded_rectangle((x,y,x+CW-5,y+RH-5),5,fill="white")
    q=fr(z.get("video"),[62])[0]
    if q:q.thumbnail((CW-13,197));im.paste(q,(x+3,y+4))
    else:d.text((x+12,y+81),"NO DELIVERED VIDEO",font=font(16,True),fill="#a94449")
    d.text((x+5,y+203),f"Task {fmt(z.get('original_score'))} | App {fmt(z.get('appearance'))} | Nat {fmt(z.get('naturalness'),1)}/4",font=font(12,True),fill="#31536e")
    d.text((x+5,y+225),f"{'PASS' if z.get('strict_pass') else 'NO PASS'} | {z.get('total_dit_nfe','NA')} NFE"+(" · reuse" if z.get("reused_video") else ""),font=font(12),fill="#26705c")
 d.text((14,H-24),"Real frames; scores from the fixed evaluator receipts. The two routing arms are separate deployment cost models, not extra duplicate renders.",font=font(13),fill="#4c6580")
 p=F/("p16_holdout_proxy_grid.png" if proxy else "p16_holdout_final_grid.png");F.mkdir(parents=True,exist_ok=True);im.save(p)
def csv_rows(rows):
 a=[]
 for r in rows:
  for k,z in r["methods"].items():
   q={"task":r["task"],"group":r["group"],"method":k,"prompt":r["prompt"],"route":"PASS" if r["route"]["pass"] else "FAIL"}
   q.update({f:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for f,v in z.items() if f!="token_ledger"});a.append(q)
 fs=list(dict.fromkeys(k for r in a for k in r))
 with (R/"p16_per_task.csv").open("w",newline="") as f:
  w=csv.DictWriter(f,fieldnames=fs);w.writeheader();w.writerows(a)
def report(s):
 a=s["groups"];p=s["paired"];g=s["routing"];c=s["combined24"];t=s["targets"];rows=s["rows"]
 q=["# P16 — Unseen Holdout-12: frozen BAM-4D v4.2 vs frozen CVM-Qwen",
 f"Stage {s['status']}. Scientific execution status is separate from the objective/appearance/cost claims. All samples are the pre-registered untouched holdout, not P15 Dev prompts.",
 "## 1. Frozen admission",
 f"- P15 v4.2 18 exact source files + vendor and P9 36 exact source files verified before any pool read. All 12 selected line IDs, exact texts and P5-normalized texts have zero historical overlap. Historical selected/input records checked: {s['integrity']['historical_input_files']}. No code, prompt, IR or route tuning on this holdout.",
 "- The original P5 objective strata predicates were extracted from the frozen source; 4/4/4 sampling uses the stated deterministic seed, not scores. One nonmatching official motion text/meta row was excluded by parseability; punctuation-only differences preserve the original line text.",
 "- Pure20 uses the actual step-8 snapshot continuation of the native 20-step schedule. The fixed first holdout case has numeric video/audio latent and raw RGB parity with continuous20. Fork@8+2 uses byte-equivalent P13 branch arithmetic and exact gate prompt/schema. Gate was sealed before any objective score.",
 "- Both coded standalone arms use the identical Full20-Mosaic PNG byte per task. Draft uses precisely the same mosaic transform on the Fork preview; no extra 4A render. On 4A FAIL the requested nominal 40 NFE omits the 2 actual fork evaluations, so fully billed total is 42; both are reported.",
 "## 2. Primary out-of-sample results only",
 "| Cohort | Arm | Delivered | Valid objective (n) | All-delivery objective | Strict | Calibrated (n) | Independent box | Blind VLM | App (n) | Nat /4 |",
 "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for name in ("Holdout12","Spatial","Motion","Count"):
  for k in KEYS:
   z=a[name][k];m=lambda f:fmt(z[f+"_mean"])
   q.append(f"| {name} | {NAMES[k]} | {z['delivered']}/{z['n']} | {fmt(z['valid_score_mean'])} ({z['valid_score_n']}) | {fmt(z['delivery_adjusted_score'])} | {z['strict_pass']}/{z['n']} | {m('calibrated_score')} ({z['calibrated_score_n']}) | {m('independent_box_score')} | {m('vlm_score')} | {m('appearance')} ({z['appearance_n']}) | {m('naturalness')} |")
 q += ["","## 3. Holdout paired bootstrap (10,000 draws; tasks as paired samples)",
 "Valid pair metrics exclude missing deliveries; separately reported delivery-adjusted comparisons score missing delivery zero. Neither uses hidden task selection.",
 "| Cohort | Base | New | Metric | n | Base | New | Delta | 95% CI | W/T/L |","|---|---|---|---|---:|---:|---:|---:|---:|---:|"]
 for k,z in p.items():
  if not z["n"]:continue
  ss,aa,bb,f=k.split("|");ci=z["ci95"];q.append(f"| {ss} | {NAMES[aa]} | {NAMES[bb]} | {f} | {z['n']} | {fmt(z['base'])} | {fmt(z['new'])} | {fmt(z['delta'])} | [{fmt(ci[0])},{fmt(ci[1])}] | {z['wins']}/{z['ties']}/{z['losses']} |")
 q += ["","## 4. Explicit claim check",
 f"- Delivery-adjusted CVM {fmt(t['cvm_all12'])}, v4.2 {fmt(t['bam_all12'])}; common valid-{t['common_n']} CVM {fmt(t['cvm_common'])}, v4.2 {fmt(t['bam_common'])}. Point-score beat both: {t['objective_point_beat']}. Paired CI positive: {t['common_ci_positive']}.",
 f"- Common appearance CVM {fmt(t['cvm_app'])}, v4.2 {fmt(t['bam_app'])}; known token ratio {fmt(t['token_compression'],2)}x; unknown core usage calls CVM/v4.2 {t['cvm_unknown']}/{t['bam_unknown']}. Missing usage never imputed.",
 "## 5. Coding, service and total DiT NFE",
 "| Arm | Coding tokens | Input | Cache | Output | Reasoning | Coding wall s | CPU proxy s | Delivered service s | Incurred service s | Total NFE | Nominal NFE |",
 "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for k in KEYS:
  z=a["Holdout12"][k];m=lambda f:fmt(z[f+"_mean"],1);q.append(f"| {NAMES[k]} | {m('coding_tokens')} | {m('token_input')} | {m('token_cached')} | {m('token_output')} | {m('token_reasoning')} | {m('coding_wall_s')} | {m('proxy_cpu_wall_s')} | {m('service_sum_s')} | {m('incurred_service_s')} | {m('total_dit_nfe')} | {m('nominal_total_dit_nfe')} |")
 cv=a["Holdout12"]["cvm"];q.append(f"- CVM turns mean {fmt(cv['interaction_rounds_mean'],1)}, code-edit {fmt(cv['code_edit_turns_mean'],1)}, non-edit {fmt(cv['non_edit_turns_mean'],1)}. Source edit is successful write/replace of case source, not result.json. Provider receipts include failed calls; cached/reasoning are subsets. Wall decomposition is per-case union / conservative active wall, not double-summed parallel waits. These are recorded resident service sums, not same-time latency experiments.")
 q += ["","## 6. Combined 24-task descriptive summary: Dev-12 + Holdout-12",
 "This pooled table is not an independent test; the Holdout table above is the generalization evidence.",
 "| Arm | Delivered | All-24 score | Valid mean (n) | Strict | Appearance | Naturalness | Coding tokens |","|---|---:|---:|---:|---:|---:|---:|---:|"]
 for k,z in c["groups"].items():q.append(f"| {NAMES[k]} | {z['delivered']}/24 | {fmt(z['delivery_adjusted_score'])} | {fmt(z['valid_score_mean'])} ({z['valid_score_n']}) | {z['strict_pass']}/24 | {fmt(z['appearance_mean'])} | {fmt(z['naturalness_mean'])} | {fmt(z['coding_tokens_mean'],0)} |")
 q.append(f"- Pooled known token compression {fmt(c['known_token_compression'],2)}x. Frozen Dev P15 summary SHA256 {c['dev_summary_sha256']}.")
 q += ["","## 7. Out-of-sample online routing audit / Pareto",
 "| Group | Gate valid | Direct / escalate | TP/TN/FP/FN | Acc | F1 | FPR | FNR | Spearman |","|---|---:|---:|---|---:|---:|---:|---:|---:|"]
 for k,z in g.items():q.append(f"| {k} | {z['gate_valid']}/{z['planned']} | {z['direct']}/{z['escalated']} | {z['TP']}/{z['TN']}/{z['FP']}/{z['FN']} | {fmt(z['accuracy'])} | {fmt(z['f1'])} | {fmt(z['fpr'])} | {fmt(z['fnr'])} | {fmt(z['spearman_score_vs_pure_objective'])} |")
 d=s["escalated_draft_pair"];q.append(f"- On actual escalations with both outputs (n={d['n']}), Draft minus Full20 objective delta {fmt(d['delta'])}, CI {d['ci95']}. All logical arms reuse existing video and evaluator receipts exactly; gate costs are billed separately. No reference or route choice changed after ground truth.")
 q += ["","## 8. Additional detector-identity sensitivity (not the primary metric)",
 "| Arm | All12 after cross-label count suppression, as sensitivity |","|---|---:|"]
 for k,z in a["Holdout12"].items():q.append(f"| {NAMES[k]} | {fmt(z['cross_label_sensitivity_delivery_score'])} |")
 q.append("All four count tasks and every arm: CPU-only confidence greedy suppression across labels at IoU>=0.5 on the same archived boxes. This is diagnostic, not calibrated ground truth; frozen objective is untouched.")
 q += ["","## 9. Per-task actual evidence"]
 for r in rows:
  q += [f"### {r['task']} ({r['group']})",f"- Original prompt: {r['prompt']}",f"- Gate: {r['route']['status']}; fail-closed PASS={r['route']['pass']}; visible defect={r['route'].get('defect')}; gate score={r['route'].get('score')}."]
  for k,z in r["methods"].items():
   q.append(f"- {NAMES[k]}: delivery={z['generation_status']}; task={fmt(z.get('original_score'))}, strict={z.get('strict_pass')}, app={fmt(z.get('appearance'))}, nat={fmt(z.get('naturalness'))}. Objective evidence: {json.dumps(z.get('evaluation_evidence'),ensure_ascii=False)}; blind: {z.get('final_review_reason')}; coding failure={z.get('coding_error')}.")
 q += ["","## 10. Integrity, failures and cleanup",f"- Input integrity: {s['integrity']['status']}; all owned processes gone: {s['cleanup']['all_own_processes_gone']}; foreign never signaled: {s['cleanup']['foreign_processes_never_signaled']}. Permanent exclusions GPU 0/6."]
 if s.get("visual_audit"):q+=["","## 11. Actual visual failure diagnosis",Path(s["visual_audit"]["path"]).read_text()]
 (R/"p16_holdout_report.md").write_text("\n".join(q)+"\n")
def main():
 rows=all_rows();groups={};pairs={};route={}
 for name in ("Holdout12","Spatial","Motion","Count"):
  v=rows if name=="Holdout12" else [r for r in rows if r["group"]==name]
  groups[name]={k:agg(v,k) for k in KEYS};route[name]=gate_metrics(v)
  for a in ("pure","cvm","bam","route_full"):
   for b in ("cvm","bam","route_full","route_draft"):
    if KEYS.index(a)>=KEYS.index(b):continue
    for f in ("original_score","delivery_adjusted_score","strict_delivery","calibrated_score","independent_box_score","vlm_score","appearance","naturalness","cross_label_sensitivity"):
     pairs["|".join((name,a,b,f))]=paired(v,a,b,f)
 a=groups["Holdout12"];p=pairs["Holdout12|cvm|bam|original_score"];ap=pairs["Holdout12|cvm|bam|appearance"]
 T={"cvm_all12":a["cvm"]["delivery_adjusted_score"],"bam_all12":a["bam"]["delivery_adjusted_score"],"common_n":p["n"],"cvm_common":p["base"],"bam_common":p["new"],"cvm_app":ap["base"],"bam_app":ap["new"],"token_compression":a["cvm"]["coding_tokens_mean"]/a["bam"]["coding_tokens_mean"] if a["bam"]["coding_tokens_mean"] else None,"cvm_unknown":a["cvm"]["unknown_core_usage_calls"],"bam_unknown":a["bam"]["unknown_core_usage_calls"]}
 T["objective_point_beat"]=bool(T["bam_all12"]>T["cvm_all12"] and p["n"] and p["new"]>p["base"]);T["common_ci_positive"]=bool(p["n"] and p["ci95"][0]>0)
 T["appearance_point_beat"]=bool(ap["n"] and ap["new"]>ap["base"])
 T["token_10x_confirmed"]=bool(T["token_compression"] and T["token_compression"]>10 and T["cvm_unknown"]==T["bam_unknown"]==0)
 I=verify(gpu=True,history=True);write(R/"input_integrity_final.json",I);C=read(R/"cleanup.json")
 comp=all(load(x["result"]).get("status")=="PASS" for x in read(X/"configs/eval_queue.json"))
 comp &= all(load(j["receipt"]).get("status") in ("PASS","SKIP","FAIL_FINAL") for j in read(X/"configs/render_jobs.json"))
 s={"stage":"P16","status":"PASS" if comp and C["status"]==I["status"]=="PASS" else "PARTIAL","at":now(),"scientific_complete":comp,"rows":rows,"groups":groups,"paired":pairs,"targets":T,"routing":route,"combined24":combined(rows),"escalated_draft_pair":paired([r for r in rows if not r["route"]["pass"]],"route_full","route_draft","original_score"),"render_matrix":read(R/"render_matrix.json"),"evaluation_matrix":read(R/"eval_matrix.json"),"freeze_verification_sha256":sha(R/"v42_freeze_verification.json"),"holdout_manifest_sha256":sha(X/"configs/holdout12_manifest.json"),"parity":read(R/"k8_parity.json"),"integrity":I,"cleanup":C,"physical_native_research_nfe":sum(read(R/"native_cases"/(r["task"]+".json"))["actual_research_nfe"] for r in rows)}
 va=R/"posthoc_visual_diagnosis.md"
 if va.exists():s["visual_audit"]={"path":str(va),"sha256":sha(va)}
 write(R/"p16_summary.json",s);csv_rows(rows);grid(rows,True);grid(rows,False);report(s)
 write(R/"stage_done.json",{"status":s["status"],"at":now(),"scientific_complete":comp,"targets":T,"cleanup":C["status"],"input_integrity":I["status"],"summary_sha256":sha(R/"p16_summary.json"),"report_sha256":sha(R/"p16_holdout_report.md")})
 print("P16 SEALED",s["status"],T,flush=True)
if __name__=="__main__":main()
