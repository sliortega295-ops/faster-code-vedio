"""CPU-only sealed P13 analysis. No evaluator or renderer reruns."""
from common import *
import csv,statistics as st,math,collections,textwrap
import numpy as np
from scipy.stats import spearmanr
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image,ImageDraw,ImageFont
R=X/"reports";F=X/"artifacts/figures";F.mkdir(exist_ok=True)
M=read(X/"configs/p13_manifest.json");CASES=M["cases"];ARMS=M["arms"]
ROUTERS=["R1_prompt_blind","R2_direct8_gate","R3_x0k8_gate","R4_fjk8j2_gate","R5_adaptive_gate","Pure20_gate"]
RG={"R1_prompt_blind":"prompt_blind","R2_direct8_gate":"direct_8step_s12","R3_x0k8_gate":"x0_k8","R4_fjk8j2_gate":"fj_k8_j2","R5_adaptive_gate":"x0_k8","Pure20_gate":"pure20"}
SHORT={"R1_prompt_blind":"Prompt-only","R2_direct8_gate":"Direct8","R3_x0k8_gate":"x0@8","R4_fjk8j2_gate":"Fork@8+2","R5_adaptive_gate":"Adaptive","Pure20_gate":"Pure20 oracle"}
def num(x):return type(x) in (int,float) and math.isfinite(x)
def mean(xs):
 q=[float(x) for x in xs if num(x)];return st.mean(q) if q else None
def fmt(x,d=3):return f"{x:.{d}f}" if num(x) else "NA"
def rate(x):return fmt(100*x,1)+"%" if num(x) else "NA"
def flag(x):return "P" if x is True else "F" if x is False else "?"
def passval(z):return z.get("strict_pass",z.get("pass"))
def rho(x,y):
 a=[(u,v) for u,v in zip(x,y) if num(u) and num(v)]
 if len(a)<2 or len({u for u,v in a})<2 or len({v for u,v in a})<2:return None
 z=float(spearmanr([u for u,v in a],[v for u,v in a]).statistic);return z if math.isfinite(z) else None
def auc(y,s):
 pos=[float(v) for t,v in zip(y,s) if t is True and num(v)];neg=[float(v) for t,v in zip(y,s) if t is False and num(v)]
 if not pos or not neg:return None
 return sum(1 if a>b else .5 if a==b else 0 for a in pos for b in neg)/(len(pos)*len(neg))
def metrics(truth,pred,scores=None,true_scores=None):
 valid=[(a,b) for a,b in zip(truth,pred) if type(a) is bool and type(b) is bool]
 tp=sum(a and b for a,b in valid);tn=sum(not a and not b for a,b in valid);fp=sum(not a and b for a,b in valid);fn=sum(a and not b for a,b in valid);n=len(valid)
 out={"planned":len(truth),"valid":n,"TP":tp,"TN":tn,"FP":fp,"FN":fn,"accuracy":(tp+tn)/n if n else None,"f1":2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,"fpr":fp/(fp+tn) if fp+tn else None,"fnr":fn/(fn+tp) if fn+tp else None,"true_passes":sum(t is True for t in truth),"true_fails":sum(t is False for t in truth)}
 if scores is not None:out.update(auc=auc(truth,scores),spearman=rho(scores,true_scores) if true_scores is not None else None)
 return out
def result(p,video=None):
 q=load(p)
 if q.get("status")!="PASS":return None
 if video:assert q.get("video_sha256")==video["sha256"],p
 return q["result"]
def worker(j):
 q=load(j["receipt"])
 if q.get("status")!="PASS":return None
 v=q["worker"]["video"];assert sha(v["path"])==v["sha256"];return q["worker"]
def gate(c,m):
 q=load(R/"online_gate"/c["id"]/(m+".json"))
 if q.get("status")!="PASS":return {"status":q.get("status","MISSING"),"pass":None,"score":None,"confidence":None,"wall_seconds":q.get("wall_seconds")}
 z=q["result"];return {"status":"PASS","pass":z["route"]=="DIRECT_VIDEO" if m=="prompt_blind" else z["pass"],"score":float(z["route"]=="DIRECT_VIDEO") if m=="prompt_blind" else z["score"]/4,"raw_score":z.get("score"),"confidence":z.get("confidence"),"defect":z.get("defect",z.get("reason")),"wall_seconds":q["wall_seconds"],"api_seconds":q.get("api_seconds"),"video_sha256":q.get("video_sha256"),"receipt":str(R/"online_gate"/c["id"]/(m+".json"))}
def core(w):return w.get("core_seconds") if w else None
def dec(w):return w["decode_s"]+w["encode_validate_s"] if w else None
def routing():
 rows=[]
 for c in CASES:
  old=c.get("pure");pw=worker(c["pure_job"])
  if old:
   truth=old["strict_pass"];score=old["score"];full=old["core_seconds"];basis=old["core_basis"]
  else:
   q=result(R/"evaluation"/(c["pure_job"]["id"]+".json"),pw["video"] if pw else None);truth=passval(q) if q else None;score=q.get("score") if q else None;full=core(pw);basis=pw.get("core_basis") if pw else None
  ws={j["method"]:worker(j) for j in c["preview_jobs"]};g={k:gate(c,k) for k in set(RG.values())}
  # The gate sees only its prompt/current frames, never benchmark answers.
  for k in ARMS:
   if g[k]["status"]=="PASS" and ws[k]:assert g[k]["video_sha256"]==ws[k]["video"]["sha256"]
  if g["pure20"]["status"]=="PASS" and pw:assert g["pure20"]["video_sha256"]==pw["video"]["sha256"]
  a={"task":c["id"],"difficulty":c["difficulty"],"benchmark":c["benchmark"],"category":c.get("category"),"new_easy":c["new_easy"],"truth_pass":truth,"pure20_score":score,"pure20_core_s":full,"pure20_timing_basis":basis,"pure20_video":pw["video"] if pw else None,"gates":g,"preview":{k:{"core_s":core(w),"denoise_s":w.get("denoise_s") if w else None,"decode_encode_s":dec(w),"branch_s":w.get("branch_denoise_s") if w else None,"nfe":w.get("nfe") if w else None,"timing_basis":w.get("core_basis") if w else None,"reused_p11":bool(w and w.get("reused_p11")),"video":w.get("video") if w else None} for k,w in ws.items()},"router":{},"objective":{}}
  for arm,method in RG.items():
   z=g[method];b=z["pass"];# Technical missing is explicit; count as fail-closed policy, but omit from valid-verdict metric.
   route=b if type(b) is bool else False
   if arm==ROUTERS[0]:nf=20 if route else 0;sec=full if route else 0.
   elif arm==ROUTERS[1]:nf=28 if route else 8;sec=core(ws["direct_8step_s12"])+(full if route else 0) if ws["direct_8step_s12"] and full is not None else None
   elif arm==ROUTERS[2]:nf=20 if route else 8;sec=full+dec(ws["x0_k8"]) if route and ws["x0_k8"] and full is not None else core(ws["x0_k8"])
   elif arm==ROUTERS[3]:
    nf=22 if route else 10;w=ws["fj_k8_j2"];sec=full+w["branch_denoise_s"]+dec(w) if route and full is not None and w else core(w)
   elif arm==ROUTERS[4]:
    nf=20 if route else 10;sec=(full if route else core(ws["fj_k8_j2"]))+dec(ws["x0_k8"]) if full is not None and ws["fj_k8_j2"] and ws["x0_k8"] else None
   else:nf=20;sec=full
   a["router"][arm]={"pass":b,"fail_closed_pass":route,"score":z["score"],"confidence":z["confidence"],"first_round_nfe":nf,"first_round_resident_core_seconds":sec,"gate_wall_seconds":z["wall_seconds"],"first_round_plus_gate_seconds":sec+z["wall_seconds"] if num(sec) and num(z["wall_seconds"]) else None,"total_nfe_if_every_referral_gets_20step_ref":nf+(0 if route else 20)}
  if c["difficulty"]=="Medium":
   for j in c["preview_jobs"]:
    w=ws[j["method"]];q=result(R/"objective"/(j["id"]+".json"),w["video"] if w else None)
    a["objective"][j["method"]]={"score":q.get("score"),"strict_pass":q.get("strict_pass")} if q else {"score":None,"strict_pass":None}
  rows.append(a)
 groups={}
 for name in ("All28","Easy","Medium","Hard"):
  rr=[z for z in rows if name=="All28" or z["difficulty"]==name];groups[name]={}
  for k in ROUTERS:
   p=[z["router"][k] for z in rr];scores=[x["score"] for x in p];t=[z["truth_pass"] for z in rr]
   z=metrics(t,[x["pass"] for x in p],scores,[r["pure20_score"] for r in rr])
   z["fail_closed_all"]=metrics(t,[x["fail_closed_pass"] for x in p],scores,[r["pure20_score"] for r in rr])
   z.update(mean_first_nfe=mean([x["first_round_nfe"] for x in p]),mean_first_resident_core_s=mean([x["first_round_resident_core_seconds"] for x in p]),mean_gate_s=mean([x["gate_wall_seconds"] for x in p]),mean_first_plus_gate_s=mean([x["first_round_plus_gate_seconds"] for x in p]),mean_total_nfe_with_referrals=mean([x["total_nfe_if_every_referral_gets_20step_ref"] for x in p]),direct_routes=sum(x["fail_closed_pass"] for x in p))
   groups[name][k]=z
 objective={};med=[r for r in rows if r["difficulty"]=="Medium"]
 for k in ARMS:
  t=[r["truth_pass"] for r in med];p=[r["objective"][k]["strict_pass"] for r in med]
  z=metrics(t,p,[r["objective"][k]["score"] for r in med],[r["pure20_score"] for r in med])
  z["spearman"]=rho([r["objective"][k]["score"] for r in med],[r["pure20_score"] for r in med]);objective[k]=z
 decomp={}
 for name,k in [("Direct8",ROUTERS[1]),("x0@8",ROUTERS[2]),("Fork@8+2",ROUTERS[3])]:
  cnt=collections.Counter()
  for r in rows:
   t=r["truth_pass"];p=r["router"][k]["pass"];q=r["router"]["Pure20_gate"]["pass"]
   if any(type(x) is not bool for x in (t,p,q)):cnt["unavailable"]+=1;continue
   if p==q:cnt["same_verdict"]+=1
   if q==t and p==t:cnt["both_correct"]+=1
   elif q==t and p!=t:cnt["preview_error_when_full_gate_correct"]+=1
   elif q!=t and p==t:cnt["preview_rescue_full_gate_error"]+=1
   else:cnt["both_wrong"]+=1
  decomp[name]=dict(cnt)
 return rows,groups,objective,decomp
def iou(a,b):
 area=lambda q:max(0,q[2]-q[0])*max(0,q[3]-q[1])
 ov=area([max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])]);return ov/max(1e-18,area(a)+area(b)-ov)
def independent(z,e):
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
 return {"score":mean([v for _,v in fs]),"strict_pass":sum(x for x,_ in fs)>=12,"independent_frames":sum(x for x,_ in fs),"applicable":True,"threshold":"IoU<0.5; original relation/scoring formula; separate sensitivity"}
def paired(rows,key):
 a=[(r["full"].get(key),r["draft"].get(key)) for r in rows];a=[(x,y) for x,y in a if num(x) and num(y)]
 if not a:return {"n":0,"delta":None,"ci95":None}
 ds=np.asarray([y-x for x,y in a],float);rng=np.random.default_rng(42);bs=ds[rng.integers(0,len(ds),size=(10000,len(ds)))].mean(1)
 return {"n":len(a),"full_mean":mean([x for x,y in a]),"draft_mean":mean([y for x,y in a]),"delta":float(ds.mean()),"ci95":[float(x) for x in np.percentile(bs,[2.5,97.5])],"wins":int((ds>1e-10).sum()),"ties":int((abs(ds)<=1e-10).sum()),"losses":int((ds< -1e-10).sum())}
def downstream(route):
 rows=[];rmap={r["task"]:r for r in route};p5={r["id"]:r for r in read(X/"configs/p5_manifest.json")["rows"]};prep={r["case"]:r for r in read(X/"configs/part_b_jobs.json")}
 for c in CASES:
  j=c["downstream_job"]
  if not j:continue
  pid=c["id"];full=c["full_mosaic"];old=full["scores"];w=worker(j);v=w["video"] if w else None
  er=result(R/"evaluation"/(j["id"]+".json"),v) if v else None;sr=result(R/"style_eval"/(j["id"]+".json"),v) if v else None
  a={"original_score":old["original_score"],"strict_pass":old["strict_pass"],"calibrated_score":old.get("calibrated_score"),"calibrated_pass":old.get("calibrated_pass"),"vlm_score":old.get("vlm_score"),"vlm_pass":old.get("vlm_pass"),"appearance":old.get("style_score"),"naturalness":old.get("naturalness"),"video":full["video"],"mosaic":full["style_ref"],"h3_service_s":old.get("h3_service_seconds")}
  b={"original_score":None,"strict_pass":None,"calibrated_score":None,"calibrated_pass":None,"vlm_score":er.get("score") if er else None,"vlm_pass":passval(er) if er else None,"appearance":sr.get("score") if sr else None,"naturalness":sr.get("naturalness") if sr else None,"video":v,"mosaic":prep[pid]["draft_mosaic"],"h3_service_s":w.get("service_seconds") if w else None}
  if c["difficulty"]=="Medium":
   op=result(R/"objective"/(j["id"]+".json"),v) if v else None;cal=result(R/"objective_calibrated"/(j["id"]+".json"),v) if v else None
   b.update(original_score=op.get("score") if op else None,strict_pass=passval(op) if op else None,calibrated_score=cal.get("score") if cal else None,calibrated_pass=passval(cal) if cal else None)
   orig=result(full["evaluation_receipts"]["objective"]["path"],full["video"]);assert orig["score"]==old["original_score"] and passval(orig)==old["strict_pass"]
   e=read(p5[pid]["entry_path"]);aa=independent(orig,e);bb=independent(op,e)
   for z,x in ((a,aa),(b,bb)):z.update(independent_box_score=x["score"],independent_box_pass=x["strict_pass"],independent_box_details=x)
  else:
   b.update(original_score=er.get("score") if er else None,strict_pass=passval(er) if er else None)
  r=rmap[pid];f=r["pure20_core_s"];p=r["preview"]["fj_k8_j2"];x=r["preview"]["x0_k8"]
  saved=f-p["core_s"] if num(f) and num(p["core_s"]) else None;adaptive=f-p["core_s"]-x["decode_encode_s"] if num(saved) and num(x["decode_encode_s"]) else None
  rows.append({"task":pid,"difficulty":c["difficulty"],"benchmark":c["benchmark"],"category":c["category"],"full":a,"draft":b,"full20_core_s":f,"draft10_core_s":p["core_s"],"first_round_core_saved_s":saved,"first_round_core_saved_pct":saved/f if num(saved) and f else None,"adaptive_fail_core_saved_s":adaptive,"adaptive_fail_core_saved_pct":adaptive/f if num(adaptive) and f else None,"full20_timing_basis":r["pure20_timing_basis"],"draft_timing_basis":p["timing_basis"],"nfe_saved":10,"nfe_saving_fraction":.5,"draft_mosaic_cpu_s":prep[pid]["mosaic_seconds"],"same_proxy_sha256":full["proxy"]["sha256"],"same_render_prompt_sha256":full["render_prompt"]["sha256"]})
 stats={}
 for tier in ("Medium","VGIF","All16"):
  rr=[r for r in rows if tier=="All16" or r["difficulty"]==tier or r["benchmark"]==tier]
  q={"n":len(rr)}
  for k in ("original_score","calibrated_score","independent_box_score","vlm_score","appearance","naturalness"):
   if tier=="All16" and k not in ("appearance","naturalness"):continue
   q[k]=paired(rr,k)
  for k in ("strict_pass","calibrated_pass","independent_box_pass"):
   q[k]={arm:{"passes":sum(r[arm].get(k) is True for r in rr),"known":sum(type(r[arm].get(k)) is bool for r in rr)} for arm in ("full","draft")}
  q["first_round_core_saved_s"]=mean([r["first_round_core_saved_s"] for r in rr]);q["first_round_core_saved_pct"]=mean([r["first_round_core_saved_pct"] for r in rr]);q["adaptive_fail_core_saved_s"]=mean([r["adaptive_fail_core_saved_s"] for r in rr]);q["adaptive_fail_core_saved_pct"]=mean([r["adaptive_fail_core_saved_pct"] for r in rr]);stats[tier]=q
 return rows,stats
def integrity():
 frozen=read(X/"configs/read_only_sha256.json");extra=read(X/"configs/p8_ref_engine_sources.json")
 bad=[p for p,z in frozen.items() if not Path(p).is_file() or sha(p)!=z["sha256"]]
 bad += [p for p,s in extra.items() if not Path(p).is_file() or sha(p)!=s]
 cpu=read(R/"cpu_preflight.json");supp={**cpu["objective_weight_hashes"],**cpu["runtime_hashes"]}
 bad += [p for p,s in supp.items() if not Path(p).is_file() or sha(p)!=s]
 statbad=[]
 for z in M["model_file_stats"]:
  p=Path(z["path"])
  if not p.is_file() or p.stat().st_size!=z["size"] or p.stat().st_mtime_ns!=z["mtime_ns"]:statbad.append(str(p))
 out={"status":"PASS" if not bad and not statbad else "FAIL","files_verified":len(set(frozen)|set(extra)|set(supp)),"changed":bad,"model_stat_changed":statbad,"at":now()}
 write(R/"input_integrity_final.json",out);return out
def write_csv(name,rows):
 flat=[]
 for z in rows:
  a={}
  def walk(p,q):
   if isinstance(q,dict):
    for k,v in q.items():walk((p+"_" if p else "")+str(k),v)
   elif isinstance(q,list):a[p]=json.dumps(q,ensure_ascii=False)
   else:a[p]=q
  walk("",z);flat.append(a)
 fields=list(dict.fromkeys(k for z in flat for k in z))
 with (R/name).open("w",newline="") as f:
  w=csv.DictWriter(f,fields);w.writeheader();w.writerows(flat)
def plot(S):
 plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False})
 fig,ax=plt.subplots(1,2,figsize=(15.5,5.5),gridspec_kw={"width_ratios":[1,1.7],"wspace":.32})
 x=np.arange(3);a=ax[0];os_=S["objective_fidelity"]
 a.set_title("A  ·  Medium objective trajectory fidelity (n=12)",loc="left",fontweight="bold",fontsize=13)
 for k,off,color,label in [("spearman",-.18,"#4271a3","Spearman ρ"),("accuracy",.18,"#2e927a","Verdict agreement")]:
  v=[os_[arm].get(k) for arm in ARMS];a.bar(x+off,[y if num(y) else 0 for y in v],.34,color=color,label=label)
  for i,y in enumerate(v):a.text(i+off,(y if num(y) else 0)+.035,fmt(y,2),ha="center",fontsize=9)
 ymin=min(-.15,min([os_[k]["spearman"] for k in ARMS if num(os_[k]["spearman"])] or [0])-.12)
 a.set_xticks(x,["x0@8","Fork@8+2","Direct8"]);a.set_ylim(ymin,1.18);a.axhline(0,color="#aaa",lw=.7);a.grid(axis="y",alpha=.2);a.legend(loc="upper left",fontsize=9,frameon=False)
 for i,arm in enumerate(ARMS):
  z=os_[arm];a.text(i,ymin+.035,f"FP {z['FP']} / FN {z['FN']}",ha="center",fontsize=8,color="#48566b")
 b=ax[1];z=S["routing_metrics"]["All28"];xx=np.arange(len(ROUTERS));b.set_title("B  ·  Independent online routing (n=28)",loc="left",fontweight="bold",fontsize=13)
 for key,off,col,label in [("accuracy",-.25,"#338773","Accuracy"),("fpr",0,"#c34b52","False accept"),("fnr",.25,"#d5a042","False reject")]:
  vs=[z[r].get(key) for r in ROUTERS];b.bar(xx+off,[v if num(v) else 0 for v in vs],.23,label=label,color=col)
  for i,v in enumerate(vs):b.text(i+off,(v if num(v) else 0)+.027,fmt(v,2),fontsize=7,ha="center")
 b.set_ylim(0,1.18);b.set_ylabel("Rate");b.set_xticks(xx,[SHORT[k] for k in ROUTERS],rotation=18,ha="right");b.grid(axis="y",alpha=.2);b.legend(loc="upper left",ncol=3,frameon=False,fontsize=8)
 n=b.twinx();nv=[z[k]["mean_first_nfe"] for k in ROUTERS];n.plot(xx,nv,color="#40577d",marker="D",linestyle="--",lw=1.6,label="Mean first-round NFE");n.set_ylim(0,max(nv)*1.2+2);n.set_ylabel("Mean first-round DiT NFE",color="#40577d")
 for i,v in enumerate(nv):n.annotate(fmt(v,1),(i,v),xytext=(5,7),textcoords="offset points",color="#40577d",fontsize=8)
 fig.suptitle("P13 · Early-probing routing — frozen Pure20 truth, no benchmark-answer input",fontsize=15,fontweight="bold",y=.99)
 fig.subplots_adjust(top=.85,bottom=.22,left=.06,right=.94);fig.text(.06,.03,"Adaptive uses x0 gate verdict (identical accuracy); fork only supplies a failed case’s Draft-Mosaic. Prompt-only NEED_CODE does not create a first video. Pure20 is an oracle ceiling, not a perfect ground-truth judge.",fontsize=9,color="#465269")
 fig.savefig(F/"p13_routing_comparison.png",dpi=190,bbox_inches="tight");plt.close(fig)
def font(s,b=False):return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if b else "")+".ttf",s)
def visual(S):
 ids=["tc_spatial_0032","tc_motion_0113","tc_count_0109","tc_count_0170","vg_sample_0085","vg_sample_0167"];rows={r["task"]:r for r in S["draft_pairs"]};cs={c["id"]:c for c in CASES}
 LW=385;CW=466;RH=300;HEAD=120;W=LW+4*CW+50;H=HEAD+len(ids)*RH+55
 im=Image.new("RGB",(W,H),"#f1f4f8");d=ImageDraw.Draw(im)
 d.text((24,15),"P13 | Matched Full20-Mosaic vs Fork-and-Jump Draft-Mosaic",font=font(31,True),fill="#192e46")
 d.text((24,56),"Six preselected tasks • Same frozen P8 proxy/render text/seed/keep=5 • real source mosaics and final H3 frame 62",font=font(17),fill="#4b6077")
 for i,label in enumerate(("Full20 style mosaic","Draft10 style mosaic","P8 final H3 · frame 62","Draft final H3 · frame 62")):d.text((LW+12+i*CW,90),label,font=font(19,True),fill="#314f70")
 for i,pid in enumerate(ids):
  r=rows[pid];y=HEAD+i*RH
  d.rounded_rectangle((12,y,LW-5,y+RH-10),radius=12,fill="#fff",outline="#d1dbe8")
  d.text((23,y+12),pid,font=font(20,True),fill="#1d314a")
  for k,line in enumerate(textwrap.wrap(cs[pid]["prompt"].strip(),40)[:8]):d.text((23,y+47+k*23),line,font=font(16),fill="#4b6077")
  d.text((23,y+253),f"First-round core saved: {fmt(r['first_round_core_saved_s'],1)}s",font=font(16,True),fill="#18765c")
  data=[(r["full"]["mosaic"],False,r["full"]),(r["draft"]["mosaic"],False,r["draft"]),(r["full"]["video"],True,r["full"]),(r["draft"]["video"],True,r["draft"])]
  for j,(z,vid,score) in enumerate(data):
   x=LW+12+j*CW;d.rounded_rectangle((x,y,x+CW-10,y+RH-10),radius=10,fill="#fff",outline="#d1dbe8")
   if z:
    assert sha(z["path"])==z["sha256"]
    q=Image.fromarray(frames(z["path"],[62])[0]) if vid else Image.open(z["path"]).convert("RGB")
    q.thumbnail((CW-22,253));im.paste(q,(x+(CW-10-q.width)//2,y+10))
   else:d.text((x+30,y+110),"NO DELIVERED VIDEO",font=font(20,True),fill="#a84248")
   if vid:d.text((x+10,y+265),f"Task {fmt(score.get('original_score'))} · App {fmt(score.get('appearance'))} · Nat {fmt(score.get('naturalness'),1)}/4",font=font(15,True),fill="#314f70")
   else:d.text((x+12,y+265),"Exact 15×12 shuffle + Gaussian blur 2.5",font=font(14),fill="#55677a")
 d.text((24,H-39),"Source frame 62 is preserved as the only changed conditioning source; no external image model. Both downstream outputs are real rendered videos.",font=font(16),fill="#43536a")
 im.save(F/"p13_draft_mosaic_grid.png")
def report(S):
 lines=["# Stage P13 — Insight 3 medium-scale validation",f"Sealed {now()} UTC; **{S['status']}**.","## Frozen cohort and method","- 28 routing prompts (8 Easy, 12 Medium, 8 Hard), 16 strictly paired P8 downstream cases (12 Medium + 4 VGIF). Exact P5 Pure20 bytes and verdicts reused for 24; new Easy native20 generated once. New Easy IDs: "+", ".join(M["new_easy_selection"]["selected"])+". These are new-to-P5, not globally unseen. Two product prompts refer to supplied video timing; no reference media is supplied and only textual constraints are assessed. The chair variant shares a scene family with P5. Do not interpret the new Easy labels as an independent generalization benchmark.","- 18 P11 previews reused by verified prompt, noise, scheduler and video hashes; 66 new previews generated with shared native prefix and resident workers. Exact native t2va (not ref2va keep=0); one new Easy also proves exact k=8 resume at latent and pre-encode RGB. P11's historical H264 pixel equality remained unproven; accepted prior parity was raw RGB/latent plus same-raw codec null.","- Online Qwen Gate sees only original prompt and 8 candidate frames; no benchmark questions, rubric keys or final scores. Prompt-only router receives text only. Pure20 Gate is an oracle *input* ceiling, not ground truth. R5: decision is exactly R3, fork generated only on referral; no second gate or free accuracy improvement. All R2 PASS paths require fresh 20-step output (8+20 NFE).","- Part B: exact P8 proxy, render prompt, seed42, 20 steps, 5 proxy steps and style retained all 20; same 15×12 shuffle (seed42), Gaussian blur2.5, source frame62; only source video changed. Reproduced all original P8 mosaics byte-for-byte before generation.","## Part A — 28-task routing","P/F = direct accept / need code; independent true verdict = P5 original non-VLM for Medium, frozen official protocol for Hard, frozen P5 prompt-only final rubric for Easy. Technical missing is ?; fail-closed sensitivity separately in JSON.","| Task | Tier | Pure20 truth / score | Prompt-only | Direct8 | x0@8 | Fork@8+2 | Adaptive | Pure20 gate | Adaptive NFE |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for r in S["routing_rows"]:
  lines.append(f"| {r['task']} | {r['difficulty']} | {flag(r['truth_pass'])} / {fmt(r['pure20_score'])} | "+" | ".join(flag(r["router"][k]["pass"]) for k in ROUTERS)+f" | {r['router']['R5_adaptive_gate']['first_round_nfe']} |")
 lines+=["### Router aggregate (all and strata)","Accuracy/F1/FPR/FNR are on valid verdicts; denominators and TP/FP/TN/FN explicit. AUC uses gate structural score (text router binary rank); Spearman versus normalized frozen scores is descriptive across heterogeneous benchmarks. First-round core seconds are receipt-derived: old P5 native pipeline+encode, P11/new preview measured denoise+decode+encode/setup; not a simultaneous counterfactual timing. Gate overhead separate. Total NFE adds 20 only on NEED_CODE, conditional on running a downstream 20-step generator.", "| Tier | Router | n | TP/FP/TN/FN | Acc | F1 | FPR | FNR | AUC | ρ | Mean first NFE | Core s | Gate s | Total NFE incl. ref |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for tier,gr in S["routing_metrics"].items():
  for k,z in gr.items():lines.append(f"| {tier} | {SHORT[k]} | {z['valid']}/{z['planned']} | {z['TP']}/{z['FP']}/{z['TN']}/{z['FN']} | {fmt(z['accuracy'])} | {fmt(z['f1'])} | {rate(z['fpr'])} | {rate(z['fnr'])} | {fmt(z['auc'])} | {fmt(z['spearman'])} | {fmt(z['mean_first_nfe'],1)} | {fmt(z['mean_first_resident_core_s'],1)} | {fmt(z['mean_gate_s'],1)} | {fmt(z['mean_total_nfe_with_referrals'],1)} |")
 lines+=["### Measured standalone preview core timing", "| Preview | NFE | n / reused P11 | Mean denoise s | Mean decode+encode s | Mean core s | Fresh-only core s |","|---|---:|---:|---:|---:|---:|---:|"]
 for k,z in S["preview_timing"].items():lines.append(f"| {k} | {z['nfe']} | {z['n']}/{z['reused']} | {fmt(z['mean_denoise_s'],1)} | {fmt(z['mean_decode_encode_s'],1)} | {fmt(z['mean_core_s'],1)} | {fmt(z['fresh_mean_core_s'],1)} |")
 lines.append(f"- {S['objective_reused_receipts']} original non-VLM preview receipts reused by exact P11 video hash and frozen evaluator sources; remaining preview/draft detector receipts are fresh. Native/ref worker load, device movement, batch sizes and actual wall times recorded separately in resident_workers. Preview core excludes one-time transfer and load. Research generation shares the native prefix; policy NFEs are standalone conditional counts.")
 if S.get("engineering_recovery"):lines.append("- Engineering recovery: native token-tags device placement mismatch before the first DiT NFE was fixed to match P5/P11 CPU tags. All 42 historical committed receipts retained; 0 new scientific outputs existed before safe owned-worker cleanup/restart. Initial cleanup PASS. Driver-query timing amendment preserves strict zero admission and real foreign PID immediate yield.")
 lines+=["### Pure20 Gate decomposition","| Preview | Same verdict as Pure20 | Both correct | Preview wrong / Pure20 correct | Preview correct / Pure20 wrong | Both wrong |","|---|---:|---:|---:|---:|---:|"]
 for k,z in S["oracle_decomposition"].items():lines.append(f"| {k} | {z.get('same_verdict',0)} | {z.get('both_correct',0)} | {z.get('preview_error_when_full_gate_correct',0)} | {z.get('preview_rescue_full_gate_error',0)} | {z.get('both_wrong',0)} |")
 lines+=["### Non-VLM trajectory fidelity (Medium 12)","| Task | Pure20 score/verdict | x0@8 | Fork@8+2 | Direct8 |","|---|---:|---:|---:|---:|"]
 for r in S["routing_rows"]:
  if r["difficulty"]=="Medium":lines.append(f"| {r['task']} | {fmt(r['pure20_score'])}/{flag(r['truth_pass'])} | "+" | ".join(fmt(r["objective"][k]["score"])+"/"+flag(r["objective"][k]["strict_pass"]) for k in ARMS)+" |")
 lines+=["| Preview | Spearman ρ | Exact verdict agreement | FP | FN |","|---|---:|---:|---:|---:|"]
 for k,z in S["objective_fidelity"].items():lines.append(f"| {k} | {fmt(z['spearman'])} | {z['TP']+z['TN']}/{z['planned']} | {z['FP']} | {z['FN']} |")
 lines+=["## Part B — 16 paired Full20 vs Draft-Mosaic","Original/calibrated/independent spatial-box/independent blind VLM/appearance/naturalness shown Full→Draft. Calibrated invalid tracks remain NA. Spatial sensitivity requires distinct cross-label IoU<0.5; other categories unchanged (reported separately from frozen primary). VGIF uses original official adapted score, not the Medium detector.","| Case | Original task | Strict | Calibrated | Independent box | Blind VLM / VGIF | Appearance | Naturalness /4 | First-round core saved |","|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for r in S["draft_pairs"]:
  a,b=r["full"],r["draft"];pair=lambda k:fmt(a.get(k))+"→"+fmt(b.get(k))
  lines.append(f"| {r['task']} | {pair('original_score')} | {flag(a['strict_pass'])}→{flag(b['strict_pass'])} | {pair('calibrated_score')} | {pair('independent_box_score')} | {pair('vlm_score')} | {pair('appearance')} | {pair('naturalness')} | {fmt(r['first_round_core_saved_s'],1)}s ({rate(r['first_round_core_saved_pct'])}) |")
 lines+=["### Paired bootstrap 95% CI (task-level, 10,000 resamples, seed42)","| Cohort | Metric | n | Full | Draft | Δ (Draft−Full) | 95% CI | W/T/L |","|---|---|---:|---:|---:|---:|---:|---:|"]
 for tier,z in S["paired_stats"].items():
  for k,d in z.items():
   if not isinstance(d,dict) or "delta" not in d:continue
   ci=d.get("ci95");lines.append(f"| {tier} | {k} | {d['n']} | {fmt(d.get('full_mean'))} | {fmt(d.get('draft_mean'))} | {fmt(d['delta'])} | {('['+fmt(ci[0])+', '+fmt(ci[1])+']') if ci else 'NA'} | {d.get('wins',0)}/{d.get('ties',0)}/{d.get('losses',0)} |")
  for k in ("strict_pass","calibrated_pass","independent_box_pass"):
   q=z[k];lines.append(f"- {tier} {k}: {q['full']['passes']}/{q['full']['known']} known → {q['draft']['passes']}/{q['draft']['known']} known (planned n={z['n']}).")
  lines.append(f"- {tier}: Full20→Draft10 exact 50% NFE reduction; measured first-round core difference {fmt(z['first_round_core_saved_s'],1)}s ({rate(z['first_round_core_saved_pct'])}); adaptive failed route additionally decodes x0, remaining saving {fmt(z['adaptive_fail_core_saved_s'],1)}s ({rate(z['adaptive_fail_core_saved_pct'])}).")
 lines.append(f"- Actual committed research compute, distinct from policy expectations: native prefix {S['protocol_audit']['native_prefix_nfe']} NFE + fork/direct {S['protocol_audit']['native_fork_and_direct_nfe']} + k8 parity proof {S['protocol_audit']['native_parity_extra_nfe']} = {S['protocol_audit']['committed_native_research_nfe']} NFE; downstream {S['protocol_audit']['downstream_nfe']} NFE. Gate requests audited: {S['protocol_audit']['gate_request_and_frame_manifest_verified']}/140 valid.")
 lines+=["## Decision for the paper",*S["paper_claim_disposition"]["findings"],"## Interpretation / limitations","- Routing accuracy must be interpreted with false accepts, not class imbalance. Hard may have no true passes, so FNR/F1/AUC may be undefined. Pure20 Gate is imperfect. Cross-tier Spearman is descriptive, not a common dimension across benchmarks.","- NFE is exact for the defined policies; resident compute uses measured component receipts from different runs, not a paired same-run 20-step rerender of old baselines. Model movement/initialization and evaluation are separate; expected first round is not total end-to-end latency. The adaptive branch retains gate decode overhead; downstream policy on 16 forced pairs is distinct from actual gate decisions.","- Only 16 paired downstream tasks, 4 VGIF; CI is descriptive. No threshold tuning, no benchmark answers fed to Gate, no post-hoc case selection. Pure20 Easy truth and independent Gate share Qwen family and visual evidence; not a second human evaluator. All failures and missing/abstaining calibrated values preserved.","## Reproducibility",f"- Input hash integrity: {S['input_integrity']['status']} ({S['input_integrity']['files_verified']} historical files). k8 parity: {S['k8_parity']['status']}. Cleanup: {S['cleanup']['status']}; all own gone={S['cleanup']['all_own_processes_gone']}; foreign PIDs never signaled={S['cleanup']['foreign_processes_never_signaled']}.","- All new generation receipts: reports/runs; resident queue timing: reports/workers. Raw evaluator receipts: reports/objective, objective_calibrated, evaluation, style_eval, online_gate. Full CSVs and figures accompany JSON."]
 (R/"p13_insight3_report.md").write_text("\n".join(lines)+"\n")
def paper_disposition(S):
 g=S["routing_metrics"]["All28"];blind=g[ROUTERS[0]];direct=g[ROUTERS[1]];x0=g[ROUTERS[2]];fork=g[ROUTERS[3]];adapt=g[ROUTERS[4]];full=g[ROUTERS[5]];z=S["paired_stats"]
 def relative(a,b):return (b-a)/b if num(a) and num(b) and b else None
 out={"fork_first_nfe_saving_vs_pure20":relative(fork["mean_first_nfe"],full["mean_first_nfe"]),"fork_first_core_saving_vs_pure20":relative(fork["mean_first_resident_core_s"],full["mean_first_resident_core_s"]),"adaptive_first_nfe_saving_vs_pure20":relative(adapt["mean_first_nfe"],full["mean_first_nfe"]),"adaptive_first_core_saving_vs_pure20":relative(adapt["mean_first_resident_core_s"],full["mean_first_resident_core_s"])}
 if not all(q["valid"]==28 for q in g.values()):
  out.update(findings=["- Routing results incomplete; no deployment recommendation from incomplete rows."],recommended_router=None);return out
 better=fork["accuracy"]>=full["accuracy"] and fork["fpr"]<=full["fpr"] and fork["fnr"]<=full["fnr"]
 findings=[f"- Prompt-only prediction: {blind['TP']+blind['TN']}/28 correct; {blind['FP']} false accepts among {blind['true_fails']} failing Pure20 cases. Text difficulty alone is not a reliable substitute for observing a video draft.",
  f"- Fork@8+2 gate: {fork['TP']+fork['TN']}/28 correct, {fork['FP']} false accepts and {fork['FN']} false rejects; Pure20 Gate: {full['TP']+full['TN']}/28, {full['FP']} FP and {full['FN']} FN. Fork first-round mean NFE={fmt(fork['mean_first_nfe'],2)} ({rate(out['fork_first_nfe_saving_vs_pure20'])} fewer than full20), measured resident core saving={rate(out['fork_first_core_saving_vs_pure20'])}. "+("Prefer Fork@8+2 as the balanced operating point for this cohort; matching aggregate accuracy does not establish per-case equivalence." if better else "Do not claim full-gate parity; retain the observed tradeoff."),
  f"- x0-first adaptive uses R3 decisions, not R4 decisions: its FP={adapt['FP']}, FN={adapt['FN']}. It spends {fmt(adapt['mean_first_nfe'],2)} first-round NFE on average ({rate(out['adaptive_first_nfe_saving_vs_pure20'])} savings) but its extra code referrals matter. With 20-step downstream rendering on each referral, adaptive mean total H3 NFE={fmt(adapt['mean_total_nfe_with_referrals'],2)} vs fork={fmt(fork['mean_total_nfe_with_referrals'],2)}. This is a conditional accounting, not measured end-to-end latency.",
  f"- All16 forced draft pairs: first-round Draft10 reduces NFE by exactly 50%; receipt-derived core time saved={fmt(z['All16']['first_round_core_saved_s'],2)}s ({rate(z['All16']['first_round_core_saved_pct'])}). With the extra x0 decode in adaptive failure paths, measured-component saving={fmt(z['All16']['adaptive_fail_core_saved_s'],2)}s ({rate(z['All16']['adaptive_fail_core_saved_pct'])}), before Gate latency."]
 for cohort,keys in (("Medium",("original_score","calibrated_score")),("VGIF",("original_score",)),("All16",("appearance","naturalness"))):
  for key in keys:
   t=z[cohort][key];ci=t.get("ci95")
   if ci:findings.append(f"- {cohort} {key} (n={t['n']}): {fmt(t['full_mean'],4)} → {fmt(t['draft_mean'],4)}, paired Δ={fmt(t['delta'],4)}, 95% bootstrap CI [{fmt(ci[0],4)}, {fmt(ci[1],4)}].")
 strict=z["Medium"]["strict_pass"];findings.append(f"- Medium strict passes: {strict['full']['passes']}/12 → {strict['draft']['passes']}/12. Draft-Mosaic is a lower-compute style source with measured quality changes, not a proof of lossless quality; no predeclared noninferiority margin, one seed, and only four VGIF pairs.")
 out.update(recommended_router="R4_fjk8j2_gate" if better else None,adaptive_decision="same_as_R3_not_R4",findings=findings)
 return out
def protocol_audit():
 tasks=read(X/"configs/gate_inputs.json");assert len(tasks)==140
 counts=collections.Counter();bad=[];cost={"calls":0,"input_tokens":0,"output_tokens":0,"total_tokens":0,"unknown":0}
 for q in tasks:
  assert set(q)=={"case","prompt_path","prompt_sha256","method","receipt"}
  p=R/"online_gate"/q["case"]/(q["method"]+".json");z=load(p);counts[z.get("status","MISSING")]+=1
  if z.get("status")!="PASS":continue
  x=read(X/"artifacts/gate"/q["case"]/q["method"]/"request_manifest.json")
  assert x["no_benchmark_answers"] and x["prompt_sha256"]==q["prompt_sha256"] and x["request_sha256"]==z["request_sha256"]
  assert x["frame_indices"]==([] if q["method"]=="prompt_blind" else M["gate_protocol"]["online_gate"]["frames"])
  assert len(x["frame_sha256"])==len(x["frame_indices"])
  assert canonical(x["schema"]) and x["temperature"]==0 and x["enable_thinking"] is False
  for a in z["attempts"]:
   cost["calls"]+=1;u=a.get("usage",{})
   if all(num(u.get(k)) for k in ("input_tokens","output_tokens","total_tokens")):
    for k in ("input_tokens","output_tokens","total_tokens"):cost[k]+=u[k]
   else:cost["unknown"]+=1
 native=[read(p) for p in (R/"native_cases").glob("*.json")];prefix=sum(len(x["prefix_trace"]) for x in native);proof=read(R/"k8_parity.json")["extra_proof_nfe"]
 new_nfe=prefix+len(native)*(2+8)+proof
 z={"status":"PASS" if counts.get("PASS")==140 and len(native)==22 else "PARTIAL","gate_status_counts":dict(counts),"gate_request_and_frame_manifest_verified":counts.get("PASS",0),"gate_current_attempt_usage":cost,"native_cases_delivered":len(native),"native_prefix_nfe":prefix,"native_fork_and_direct_nfe":len(native)*10,"native_parity_extra_nfe":proof,"committed_native_research_nfe":new_nfe,"downstream_nfe":20*sum(load(j["downstream_job"]["receipt"]).get("status")=="PASS" for j in CASES if j["downstream_job"]),"note":"Research generation shares prefix. Standalone/conditional policy NFE uses exact different path lengths; actual research counts exclude any aborted attempt without committed receipt."}
 write(R/"protocol_audit.json",z);return z
def main():
 rr,g,o,dec_=routing();dd,ds=downstream(rr);integ=integrity();cl=read(R/"cleanup.json");par=read(R/"k8_parity.json");audit=protocol_audit()
 complete=all(type(r["truth_pass"]) is bool and all(r["router"][k]["pass"] is not None for k in ROUTERS) for r in rr) and all(z["valid"]==12 for z in o.values()) and all(num(r["full"]["original_score"]) and num(r["draft"]["original_score"]) and num(r["draft"]["appearance"]) and num(r["draft"]["naturalness"]) for r in dd)
 phase={k:load(R/(k+"_done.json")) for k in ("part_a","part_b","eval")}
 status="PASS" if complete and cl["status"]=="PASS" and integ["status"]=="PASS" and par["status"]=="PASS" and all(v.get("status")=="PASS" for v in phase.values()) else "PARTIAL"
 timing={}
 for arm in ARMS:
  q=[r["preview"][arm] for r in rr];fresh=[x for x in q if not x["reused_p11"]]
  timing[arm]={"n":sum(x["video"] is not None for x in q),"reused":sum(x["reused_p11"] for x in q),"nfe":q[0]["nfe"],"mean_core_s":mean([x["core_s"] for x in q]),"mean_denoise_s":mean([x["denoise_s"] for x in q]),"mean_decode_encode_s":mean([x["decode_encode_s"] for x in q]),"fresh_mean_core_s":mean([x["core_s"] for x in fresh])}
 modelworkers=[]
 for p in (R/"workers").glob("*.json"):
  w=read(p)
  if w.get("status")=="PASS":
   modelworkers.append({"worker":p.stem,"mode":w.get("mode","native"),"model_load_seconds":w.get("model_load_seconds"),"text_move_s":w.get("text_move_s"),"generation_move_s":w.get("generation_move_s"),"task_receipts":w.get("task_receipts"),"batches":w.get("batches")})
 recovery=load(R/"recovery_native_tags/recovery_note.json")
 S={"stage":"P13","status":status,"created_at":now(),"manifest_sha256":sha(X/"configs/p13_manifest.json"),"routing_rows":rr,"routing_metrics":g,"objective_fidelity":o,"oracle_decomposition":dec_,"draft_pairs":dd,"paired_stats":ds,"k8_parity":par,"p11_parity":M["p11_parity"],"input_integrity":integ,"cleanup":cl,"phases":phase,"protocol_audit":audit,"preview_timing":timing,"resident_workers":modelworkers,"engineering_recovery":recovery,"objective_reused_receipts":sum(bool(load(p).get("reused_source")) for p in (R/"objective").glob("*.json")),"counts":{"routing":len(rr),"draft_pairs":len(dd),"previews":sum(bool(r["preview"][k]["video"]) for r in rr for k in ARMS),"reused_p11_previews":sum(r["preview"][k]["reused_p11"] for r in rr for k in ARMS),"new_pure20":sum(c["new_easy"] for c in CASES)}}
 S["paper_claim_disposition"]=paper_disposition(S)
 write(R/"p13_summary.json",S);write_csv("p13_routing_28.csv",rr);write_csv("p13_draft_mosaic_16.csv",dd)
 plot(S);visual(S);report(S)
 write(R/"stage_done.json",{"status":status,"at":now(),"scientific_complete":complete,"counts":S["counts"],"cleanup":cl["status"],"input_integrity":integ["status"],"manifest_sha256":S["manifest_sha256"],"k8_parity":par["status"]})
 print("P13 SEALED",status,S["counts"],flush=True)
if __name__=="__main__":main()
