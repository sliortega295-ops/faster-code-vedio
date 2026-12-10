"""P10 Part 1 append-only evidence aggregation. Cluster unit=scene family/block."""
from common import *
import numpy as np,math,csv,argparse,collections,statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
B=10000
def finite(x):return bool(x is not None and isinstance(x,(int,float,np.number)) and np.isfinite(x))
def avg(x):
 z=[float(x) for x in x if finite(x)];return float(np.mean(z)) if z else None
def ci(rows,metric):
 # Keep both seeds and all matched observations in each selected independent
 # block, average block-level estimates, bootstrap blocks, not frames/seeds.
 groups=collections.defaultdict(list)
 for r in rows:
  x=r.get(metric)
  if finite(x):groups[r["block"]].append(float(x))
 vals={k:float(np.mean(v)) for k,v in groups.items()};v=np.array(list(vals.values()))
 if len(v):
  rng=np.random.default_rng(20261206);z=v[rng.integers(0,len(v),(B,len(v)))].mean(axis=1);low,high=np.quantile(z,[.025,.975])
  est=float(v.mean());interval=[float(low),float(high)] if len(v)>=2 else None
 else:est=None;interval=None
 return dict(mean=est,ci95=interval,valid_blocks=len(vals),planned_blocks=len({r["block"] for r in rows}),block_means=vals,valid_rows=sum(finite(r.get(metric)) for r in rows),total_rows=len(rows))
def paired_delta(a,b,metric,keys=("block","seed")):
 aa={tuple(x[k] for k in keys):x for x in a};bb={tuple(x[k] for k in keys):x for x in b}
 rows=[]
 for key in sorted(set(aa)|set(bb)):
  x=aa.get(key,{}).get(metric);y=bb.get(key,{}).get(metric)
  rows.append(dict(block=key[0],delta=x-y if finite(x) and finite(y) else None))
 z=ci(rows,"delta");z["positive_blocks"]=sum(v>0 for v in z["block_means"].values());return z
def afc_bounds(rr):
 n=len(rr);correct=sum(r["afc"] for r in rr if finite(r.get("afc")));valid=sum(finite(r.get("afc")) for r in rr)
 return dict(valid_pair_count=valid,attempted_pair_count=n,lower_bound=correct/n if n else None,upper_bound=(correct+n-valid)/n if n else None)
def fmt(z,d=3):return "NA" if not finite(z) else f"{z:.{d}f}"
def stat(z,d=3):
 if z["mean"] is None:return f"NA (0/{z['planned_blocks']} blocks)"
 q=z["ci95"];s=fmt(z["mean"],d)+(" ["+fmt(q[0],d)+", "+fmt(q[1],d)+"]" if q else "")
 return s+f" ({z['valid_blocks']}/{z['planned_blocks']} blocks)"
def csvfile(path,rows):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 keys=list(dict.fromkeys(k for r in rows for k in r))
 with path.open("w",newline="") as f:
  w=csv.DictWriter(f,fieldnames=keys);w.writeheader()
  for r in rows:w.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in r.items()})
def unit_levels(rows,levels,metric,fn):
 return [{"level":str(lev),**ci([r for r in rows if fn(r,lev)],metric)} for lev in levels]
def mstat(rows,metrics):return {k:ci(rows,k) for k in metrics}
def plot_series(ax,x,stats,label,**kw):
 y=np.array([z["mean"] if finite(z["mean"]) else np.nan for z in stats])
 ax.plot(x,y,"o-",label=label,**kw)
 lo=np.array([z["ci95"][0] if z["ci95"] else np.nan for z in stats]);hi=np.array([z["ci95"][1] if z["ci95"] else np.nan for z in stats])
 ax.fill_between(x,lo,hi,alpha=.12,color=kw.get("color"))
def setup(ax,xlabel,ylabel,ylim=None):
 ax.set_xlabel(xlabel);ax.set_ylabel(ylabel);ax.grid(alpha=.25);ax.spines["top"].set_visible(False);ax.spines["right"].set_visible(False)
 if ylim:ax.set_ylim(*ylim)
def save(fig,name):
 p=X/"artifacts/figures"/name;p.parent.mkdir(parents=True,exist_ok=True);fig.savefig(p,dpi=170,bbox_inches="tight");plt.close(fig);return dict(path=str(p),sha256=sha(p))
def figures(e1,e2,e3,e4,app,idrows):
 plt.rcParams.update({"font.size":10,"figure.facecolor":"white","axes.facecolor":"#ffffff"})
 refs=[]
 d=[16,32,48,96];t=[2,4,8,16]
 fig,ax=plt.subplots(2,2,figsize=(10,7))
 for k,col,lab in [(5,"#147d73","keep=5"),(0,"#777777","matched empty ref2va")]:
  r=[z for z in e1 if z["keep"]==k]
  for j,(task,levels,metric,title) in enumerate([("spatial",d,"position_match_rate","position match"),("spatial",d,"median_size_ratio","size ratio"),("temporal",t,"event_iou","event IoU"),("temporal",t,"event_recall","event recall")]):
   a=ax.flat[j];z=[ci([q for q in r if q["task"]==task and q["level"]==s],metric) for s in levels]
   plot_series(a,levels,z,lab,color=col);setup(a,"Target diameter (px)" if task=="spatial" else "Event duration (frames)",title,(0,1.05) if metric!="median_size_ratio" else None)
   if metric=="median_size_ratio":a.axhline(1,ls=":",color="#999999")
   a.set_xticks(levels)
 ax[0,0].legend(fontsize=8);fig.suptitle("E1 | matched scale interventions; scene-cluster 95% CI");fig.tight_layout();refs.append(save(fig,"e1_scale_curves.png"))
 w=[8,16,32,64];fig,axs=plt.subplots(1,3,figsize=(12,3.6))
 z=[ci([r for r in e2 if r["wavelength"]==i],"signed_gain") for i in w]
 plot_series(axs[0],w,z,"registered semantic ROI",color="#147d73")
 z=[ci([r for r in e2 if r["wavelength"]==i],"afc") for i in w];plot_series(axs[1],w,z,"2AFC (valid)",color="#256eb3");axs[1].axhline(.5,ls="--",color="#888")
 z=[ci([{**r,"resolved":int(finite(r.get("signed_gain")))} for r in e2 if r["wavelength"]==i],"resolved") for i in w]
 plot_series(axs[2],w,z,"valid pair coverage",color="#bc6929")
 for a,name in zip(axs,["signed template gain","A/B recovery","resolved fraction"]):setup(a,"Projected wavelength (px)",name,(0,1.05) if name!="signed template gain" else None);a.set_xticks(w)
 fig.suptitle("E2 | same-mask surface-normal relief (coverage explicitly separated)");fig.tight_layout();refs.append(save(fig,"e2_microgeo_transfer.png"))
 ks=[0,5,10,20];fig,axs=plt.subplots(1,3,figsize=(12,3.6))
 for l,col in [(8,"#bc6929"),(64,"#256eb3")]:
  rs=[q for q in e3 if q["wavelength"]==l]
  for i,metric in enumerate(("signed_gain","afc")):
   z=[ci([q for q in rs if q["keep"]==k],metric) for k in ks];plot_series(axs[i],ks,z,str(l)+" px",color=col)
 for metric,col in [("appearance","#147d73"),("naturalness","#256eb3"),("artifact_freedom","#bc6929")]:
  rr=[x for x in app if x["experiment"]=="E3_subset"]
  z=[ci([x for x in rr if x["keep"]==k],metric) for k in ks];plot_series(axs[2],ks,z,metric,color=col)
 for a,n in zip(axs,["signed gain","A/B recovery","blind score /4"]):setup(a,"Proxy-active steps (20-step ref2va)",n);a.set_xticks(ks);a.legend(fontsize=8)
 axs[1].axhline(.5,ls="--",color="#999");axs[1].set_ylim(0,1.05);axs[2].set_ylim(0,4.1)
 fig.suptitle("E3 | fixed solver, different early proxy windows (3 independent blocks)");fig.tight_layout();refs.append(save(fig,"e3_keep_tradeoff.png"))
 factors=["F_pbr","F_tex","F_light_flip","F_shadow256","F_shadow2048"];x=np.arange(len(factors))
 fig,axs=plt.subplots(1,3,figsize=(12,3.8))
 for ref,c,off in [(False,"#75879b",-.16),(True,"#147d73",.16)]:
  rr=[q for q in e4 if q["reference"]==ref]
  z=[ci([r for r in rr if r["factor"]==f],"condition_amplitude_ratio") for f in factors]
  plot_series(axs[0],x+off,z,"with ref" if ref else "no ref",color=c)
  light=ci([r for r in rr if r["factor"]=="F_light_flip"],"light_afc")
  if finite(light["mean"]):axs[1].bar([int(ref)],light["mean"],color=c,width=.55)
  ar=[q for q in app if q["experiment"]=="E4" and bool(q["reference"])==ref]
  z=[ci([r for r in ar if r["factor"]==f],"appearance") for f in ["B0",*factors]]
  plot_series(axs[2],np.arange(6)+off,z,"with ref" if ref else "no ref",color=c)
 setup(axs[0],"Single factor","registered response RMS / source RMS");axs[0].set_xticks(x,["PBR","Texture","Flip","S256","S2048"],rotation=25)
 setup(axs[1],"Light direction","2AFC", (0,1.05));axs[1].set_xticks([0,1],["no ref","with ref"]);axs[1].axhline(.5,ls="--",color="#999")
 setup(axs[2],"Single factor","blind appearance /4",(0,4.1));axs[2].set_xticks(range(6),["B0","PBR","Tex","Flip","S256","S2048"],rotation=25)
 axs[0].legend(fontsize=8);axs[2].legend(fontsize=8);fig.suptitle("E4 | factor-isolated source interventions, same official CVB geometry");fig.tight_layout();refs.append(save(fig,"e4_factorized_material_light.png"))
 return refs
def main():
 a=argparse.ArgumentParser();a.add_argument("--manifest",default=str(X/"configs/p10_manifest.json"));arg=a.parse_args();m=read(arg.manifest)
 jobs=read(X/"configs/part1_jobs.json");assert all(j["part"]==1 for j in jobs)
 audit=read(X/"reports/cpu_manipulation_audit.json");terminal=read(X/"reports/phase_b_terminal.json");cleanup=read(X/"reports/cleanup.json")
 jobrows=[];app=[];bmap={b["id"]:b for b in m["blocks"]};e3_blocks={j["block"] for j in jobs if j["probe"]=="E3"};jmap={j["id"]:j for j in jobs}
 for j in jobs:
  g=load(j["receipt"]);v=load(j["blind_receipt"]);det=load(j["detect_receipt"]);video=g.get("video",{});r=dict(job=j["id"],probe=j["probe"],block=j["block"],scene=j["block_spec"]["scene"],seed=j["seed"],keep=j["keep"],task=j["task"],variant=j["variant"],source_id=j["source_id"],reference=bool(j["reference"]),generation_status=g.get("status","MISSING"),detection_status=det.get("status","NOT_APPLICABLE" if j["probe"]=="E4" else "MISSING"),blind_status=v.get("status","NOT_APPLICABLE" if j["probe"]=="E1" else "MISSING"),service_s=g.get("service_seconds"),denoise_s=g.get("phase_seconds",{}).get("denoise"),model_load_s=g.get("model_load_seconds"),peak_mib=g.get("peak_allocated_mib"),card=g.get("physical_card"),video_path=video.get("path"),video_sha256=video.get("sha256"),width=video.get("width"),height=video.get("height"),frames=video.get("frames"),fps=video.get("fps"),target_noise=g.get("target_noise"),sigma=g.get("scheduler"))
  jobrows.append(r)
  if j["probe"]!="E1":
   z=v.get("result",{}) if v.get("status")=="PASS" else {}
   jv=dict(block=j["block"],seed=j["seed"],keep=j["keep"],wavelength=j.get("wavelength"),variant=j["variant"],factor=j.get("factor"),reference=bool(j["reference"]),id=j["id"],probe=j["probe"],judge_status=v.get("status","MISSING"),
     appearance=z.get("appearance"),naturalness=z.get("naturalness"),artifact_freedom=z.get("artifact_freedom"),structure=z.get("structure"),identity=z.get("identity"),
     identity_present=1 if z.get("identity")=="present" else 0 if z.get("identity") in ("replacement","unresolved") else None,replacement=1 if z.get("identity")=="replacement" else 0 if z.get("identity")=="present" else None,identity_unresolved=1 if z.get("identity")=="unresolved" else 0 if z.get("identity") else None)
   app.append({**jv,"experiment":j["probe"]})
   if j["block"] in e3_blocks and (j["keep"]==0 or j.get("wavelength") in (8,64)):
    app.append({**jv,"experiment":"E3_subset"})
 allobj=[];blocks_expected={j["block"] for j in jobs};objstatus={}
 for bid in sorted(blocks_expected):
  z=load(X/"reports/objective"/(bid+".json"));objstatus[bid]=z.get("status","MISSING");allobj.extend(z.get("results",z.get("partial_results",[])))
 # Keep planned IDs explicit: if an objective block failed, add unavailable
 # pair rows rather than allowing it to silently disappear from denominator.
 e1=[];frows=[];e4=[];ir=[];e1obj={x["job"]:x for x in allobj if x["probe"]=="E1"}
 for j in jobs:
  if j["probe"]!="E1":continue
  z=e1obj.get(j["id"],{});match={x["source_id"]:x for x in z.get("matches",[])};seed=j["seed"];task=j["task"]
  levels=(16,32,48,96) if task=="spatial" else (2,4,8,16)
  if j["keep"]:levels=(j["diameter"] if task=="spatial" else j["duration"],)
  for l in levels:
   sid=j["block"]+("__d%03d"%l if task=="spatial" else "__t%02d"%l)
   r=dict(block=j["block"],seed=seed,job=j["id"],task=task,keep=j["keep"],level=l,source=sid,status=z.get("status","MISSING"),**match.get(sid,{}))
   ident=z.get("identity",{})
   r.update(target_detection_fraction=ident.get("target_detection_fraction"),track_semantic_support_fraction=ident.get("track_semantic_support_fraction"),identity_missing=ident.get("identity_unresolved"))
   e1.append(r)
 ff={(r["block"],r["seed"],r["keep"],r["wavelength"]):r for r in allobj if r["probe"]=="frequency"}
 for bid in sorted({j["block"] for j in jobs if j["probe"]=="E2"}):
  for seed in (42,2027):
   for lam in (8,16,32,64):
    for k in (0,5,10,20):
     if k>5 and (bid not in e3_blocks or lam not in (8,64)):continue
     r=ff.get((bid,seed,k,lam),{});p=r.get("primary",{});geo=r.get("geometric_only",{});ia=r.get("identity_A",{});ib=r.get("identity_B",{})
     frows.append(dict(block=bid,seed=seed,keep=k,wavelength=lam,status=r.get("status","MISSING"),signed_gain=p.get("signed_gain"),afc=p.get("afc"),valid_frames=p.get("valid_frames",0),geometric_only_gain=geo.get("signed_gain"),geometric_only_afc=geo.get("afc"),source_rms=p.get("source_rms"),output_rms=p.get("output_rms"),identity_A=ia.get("blind_identity"),identity_B=ib.get("blind_identity"),reason=r.get("reason")))
 q4={(r["block"],r["seed"],r["reference"],r["factor"]):r for r in allobj if r["probe"]=="E4_factor"}
 for j in jobs:
  if j["probe"]!="E4" or j["factor"]=="B0":continue
  r=q4.get((j["block"],j["seed"],bool(j["reference"]),j["factor"]),{})
  e4.append(dict(block=j["block"],seed=j["seed"],reference=bool(j["reference"]),factor=j["factor"],status=r.get("status","MISSING"),**{k:r.get(k) for k in ("valid_frames","light_afc","source_centroid_delta_px","output_centroid_delta_px","centroid_pearson","condition_amplitude_ratio","source_rms","output_rms","signed_gain")}))
 iq={r["job"]:r for r in allobj if r["probe"]=="ID"}
 for j in jobs:
  if j["probe"]!="ID":continue
  r=iq.get(j["id"],{});v=r.get("identity",{});bl=next(x for x in app if x["id"]==j["id"] and x["experiment"]=="ID")
  ir.append(dict(block=j["block"],seed=j["seed"],variant=j["variant"],status=r.get("status","MISSING"),target_detection_fraction=v.get("target_detection_fraction"),alternative_only_frames=v.get("alternative_only_frames"),target_detection_frames=v.get("target_detected_frames"),**{k:bl.get(k) for k in ("identity","identity_present","replacement","identity_unresolved","appearance","naturalness","structure")}))
 ea=[r for r in frows if r["keep"]==5];ec=[r for r in frows if r["block"] in e3_blocks and r["wavelength"] in (8,64)]
 # Registered-only estimates plus all-attempt forced-choice bounds. Bootstrap
 # population=observed independent block means, not videos/frames.
 e1_stats=[]
 for task,levels,metrics in [("spatial",(16,32,48,96),("position_match_rate","median_size_ratio","track_visible_fraction","target_detection_fraction")),("temporal",(2,4,8,16),("event_iou","event_recall","event_precision","onset_offset_frames","track_visible_fraction"))]:
  for k in (0,5):
   for lev in levels:
    rr=[r for r in e1 if r["task"]==task and r["keep"]==k and r["level"]==lev];e1_stats.append(dict(task=task,keep=k,level=lev,metrics=mstat(rr,metrics)))
 e2_stats=[dict(wavelength=w,metrics=mstat([r for r in ea if r["wavelength"]==w],["signed_gain","afc","valid_frames","geometric_only_gain"]),coverage=afc_bounds([r for r in ea if r["wavelength"]==w])) for w in (8,16,32,64)]
 e3_stats=[]
 for k in (0,5,10,20):
  for w in (8,64):
   rr=[r for r in ec if r["keep"]==k and r["wavelength"]==w];e3_stats.append(dict(keep=k,wavelength=w,metrics=mstat(rr,["signed_gain","afc","valid_frames"]),coverage=afc_bounds(rr)))
 q3=[]
 for k in (0,5,10,20):q3.append(dict(keep=k,metrics=mstat([r for r in app if r["experiment"]=="E3_subset" and r["keep"]==k],["appearance","naturalness","artifact_freedom","structure"])))
 e4_stats=[]
 for ref in (False,True):
  for f in ("B0","F_pbr","F_tex","F_light_flip","F_shadow256","F_shadow2048"):
   rr=[r for r in e4 if r["reference"]==ref and r["factor"]==f];vv=[r for r in app if r["experiment"]=="E4" and r["reference"]==ref and r["factor"]==f]
   cpu=[dict(block=z["block"],seconds=z["cpu_seconds"][f],ratio=z["cpu_seconds"][f]/z["cpu_seconds"]["B0"]) for z in audit["rows"] if z["probe"]=="E4"]
   e4_stats.append(dict(reference=ref,factor=f,metrics=mstat(rr,["condition_amplitude_ratio","signed_gain","light_afc","source_centroid_delta_px","output_centroid_delta_px","centroid_pearson","valid_frames"]),blind=mstat(vv,["appearance","naturalness","artifact_freedom","structure"]),cpu=mstat(cpu,["seconds","ratio"]),light_bounds=afc_bounds([{**r,"afc":r["light_afc"]} for r in rr]) if f=="F_light_flip" else None))
 idstats=[dict(variant=v,metrics=mstat([r for r in ir if r["variant"]==v],["identity_present","replacement","identity_unresolved","target_detection_fraction","appearance","naturalness","structure"])) for v in ("detailed","simplified")]
 contrasts={}
 for task,high,low,metric in [("spatial",48,16,"position_match_rate"),("spatial",96,16,"position_match_rate"),("temporal",8,4,"event_iou"),("temporal",16,4,"event_iou")]:
  rs=[r for r in e1 if r["task"]==task and r["keep"]==5];contrasts[f"E1_{task}_{high}_minus_{low}"]=paired_delta([r for r in rs if r["level"]==high],[r for r in rs if r["level"]==low],metric)
 for met in ("signed_gain","afc"):contrasts["E2_64_minus_8_"+met]=paired_delta([r for r in ea if r["wavelength"]==64],[r for r in ea if r["wavelength"]==8],met)
 for w in (8,64):
  rr=[r for r in ec if r["wavelength"]==w];contrasts[f"E3_k20_minus_k5_lambda{w}_gain"]=paired_delta([r for r in rr if r["keep"]==20],[r for r in rr if r["keep"]==5],"signed_gain")
 for met in ("identity_present","replacement"):contrasts["ID_detailed_minus_simplified_"+met]=paired_delta([r for r in ir if r["variant"]=="detailed"],[r for r in ir if r["variant"]=="simplified"],met)
 for met in ("appearance","structure","naturalness"):
  rr=[r for r in app if r["experiment"]=="E4"]
  contrasts["E4_with_ref_minus_no_ref_"+met]=paired_delta([r for r in rr if r["reference"]],[r for r in rr if not r["reference"]],met,("block","seed","factor"))
 # Protocol integrity: check target noise bytes identical by seed across all
 # arms and the actual scheduler grids same. Never infer from seed arg alone.
 valid=[r for r in jobrows if r["generation_status"]=="PASS"];noise={}
 for seed in (42,2027):
  ns={tuple(sorted((r["target_noise"] or {}).items())) for r in valid if r["seed"]==seed};noise[str(seed)]=dict(unique_count=len(ns),hash_agreement=len(ns)==1,values=[dict(x) for x in ns])
 sigma={json.dumps(r["sigma"],sort_keys=True) for r in valid};one=next(iter(sigma)) if len(sigma)==1 else None
 protocol=dict(target_initial_noise=noise,one_scheduler_grid=len(sigma)==1,actual_scheduler=json.loads(one) if one else None,
 source_hashes_unchanged=all(sha(p)==h for p,h in m["official_source_hashes"].items()),part2_runs=sum(Path(X/"reports/generation"/(j["id"]+".json")).exists() for j in m["jobs"] if j["part"]==2),manifest_sha256=sha(arg.manifest))
 sp=contrasts["E1_spatial_96_minus_16"];tm=contrasts["E1_temporal_16_minus_4"];fr=contrasts["E2_64_minus_8_signed_gain"]
 cov8=e2_stats[0]["coverage"];cov64=e2_stats[-1]["coverage"]
 # Preregistered continuation recommendation, not a significance test.
 e1go=all(z["valid_blocks"]>=6 and z["mean"] is not None and z["mean"]>=.10 and z["positive_blocks"]>=6 for z in (sp,tm))
 e2go=fr["valid_blocks"]>=4 and fr["mean"] is not None and fr["mean"]>0 and fr["positive_blocks"]>=max(3,math.ceil(.7*fr["valid_blocks"])) and cov8["valid_pair_count"]>=8 and cov64["valid_pair_count"]>=8
 if e2go:e2go=e2_stats[-1]["metrics"]["afc"]["mean"] is not None and e2_stats[-1]["metrics"]["afc"]["mean"]>=.65
 ok_integrity=protocol["one_scheduler_grid"] and all(z["hash_agreement"] for z in noise.values()) and protocol["source_hashes_unchanged"] and not protocol["part2_runs"]
 completeness=len(valid)==len(jobs) and all(x=="PASS" for x in objstatus.values()) and terminal["detector_passed"]==368 and terminal["blind_passed"]==352 and cleanup["status"]=="PASS"
 gate=dict(status="RECOMMEND_REVIEW_FOR_PART2" if e1go and e2go and ok_integrity and completeness else "HOLD_PART2",E1_directional=e1go,E2_directional_and_coverage=e2go,protocol_integrity=ok_integrity,complete=completeness,part2_queued=False,
 interpretation="Part1 is a futility/measurement-validity screen. Direction and coverage thresholds do not prove a universal law or confirmatory significance. Any later Part2 requires explicit approval.")
 write(X/"reports/part1_gate.json",gate)
 fs=figures(e1,ea,ec,e4,app,ir)
 allcpu=[z for z in audit["rows"] if z["probe"]=="E4"]
 for n,rs in [("p10_generation_ledger.csv",jobrows),("p10_e1_objective.csv",e1),("p10_frequency_pairs.csv",frows),("p10_e4_factor_pairs.csv",e4),("p10_blind_scores.csv",app),("p10_identity_pairs.csv",ir)]:csvfile(X/"reports"/n,rs)
 summary=dict(stage="P10",part=1,status="SEALED" if completeness and ok_integrity else "SEALED_PARTIAL",at=now(),planned=512,generated=len(valid),detector_passed=terminal["detector_passed"],blind_passed=terminal["blind_passed"],cpu_audit=dict(status=audit["status"],sources=audit["validated_source_count"],units=len(audit["rows"]),sha256=sha(X/"reports/cpu_manipulation_audit.json")),protocol=protocol,cleanup=cleanup,
   objective_block_status=objstatus,bootstrap=dict(unit="independent scene family/block, both seeds retained",resamples=B,seed=20261206,ci="percentile",small_n_note="Part1 and E3 small cluster counts; intervals exploratory; no p-values"),E1=e1_stats,E2=e2_stats,E3=e3_stats,E3_blind=q3,E4=e4_stats,identity=idstats,contrasts=contrasts,gate=gate,figures=fs,
   generation_service_mean_s=avg([r["service_s"] for r in valid]),generation_GPU_hours=sum(r["service_s"] for r in valid if finite(r["service_s"]))/3600,failed_generation=[r["job"] for r in jobrows if r["generation_status"]!="PASS"])
 write(X/"reports/p10_part1_summary.json",summary)
 md=["# Stage P10 · Part 1 受控科学机制验证",f"\n**{summary['status']}** · {summary['at']} · Part 2 未入队。\n",
 f"- CPU QA：{audit['validated_source_count']}/172 新鲜源视频、{len(audit['rows'])}/82 操纵单元，{audit['status']}。",
 f"- H3 {len(valid)}/512 成片（基础 496 + 16 独立身份反例）；检测 {terminal['detector_passed']}/368；盲评 {terminal['blind_passed']}/352；GPU 清理 {cleanup['status']}。",
 f"- 同一 ref2va transformer_ref、20 步、960×544、124f@24；实际 noise/schedule/source 哈希复核 {'PASS' if ok_integrity else 'FAIL'}。keep=0 空 reference rows，非 t2va。",
 f"- H3 平均暖服务耗时 {fmt(summary['generation_service_mean_s'],1)}s；已交付视频 GPU 服务当量 {fmt(summary['generation_GPU_hours'],2)} 小时（不是整个任务的墙钟；共享让卡及服务冷启动分开记）。",
 "\n置信区间为独立场景 block cluster bootstrap 95%，同 block 的两个 seeds 和配对保持在组内。未配准、身份不确定、缺失成片均单列；NA 不是 0。Part 1 为方向性/测量可用性闸门，不做确认性显著性或普适 VAE 物理定律结论。",
 "\n## E1：时空尺度", "\n|任务|keep|档位|主要分数 [95%CI]（独立 block 覆盖）|辅助结果|","|---|---:|---:|---|---|"]
 for z in e1_stats:
  x=z["metrics"];p="position_match_rate" if z["task"]=="spatial" else "event_iou";aux="尺寸比 "+stat(x["median_size_ratio"]) if z["task"]=="spatial" else "recall "+stat(x["event_recall"])+" / precision "+stat(x["event_precision"])+" / onset偏移 "+stat(x["onset_offset_frames"],1)
  md.append(f"|{z['task']}|{z['keep']}|{z['level']}|{stat(x[p])}|{aux}|")
 md.extend(["\n- 逐帧颜色/形状跟踪，位置匹配固定 ≤16 px；语义检测独立记录。可见及目标缺失保留，不能把跟踪漏检单独解释为 H3 无控制。keep=0 同一视频与四个匹配真值比较，不重复计为独立成片。",
 "\n## E2：内部表面频率反事实","此处操纵为固定外轮廓、固定几何/位姿/相机的真实 Three.js 表面法线场凹凸明暗信号。不是增加网格面数或真实顶点位移。故只能测内部表面信号的条件可恢复性。\n",
 "|波长 px|signed gain（注册且语义支持）|A/B 恢复率（有效）|有效/计划配对|全尝试 A/B 下界–上界|","|---:|---|---|---:|---|"])
 for z in e2_stats:
  b=z["coverage"];md.append(f"|{z['wavelength']}|{stat(z['metrics']['signed_gain'])}|{stat(z['metrics']['afc'])}|{b['valid_pair_count']}/{b['attempted_pair_count']}|{fmt(b['lower_bound'])}–{fmt(b['upper_bound'])}|")
 md.extend(["\n配准使用 A/B 均值源图、独立轮廓和边缘/背景匹配，不按频率模板寻找最高 gain。主估计要求语义支持、注册残差 ≤min(4, λ/4) px、至少 3 个可用样帧。几何-only 敏感性表见 CSV。未配准时不能把结果归为零传递，更不能据此证明低通。keep=0 复用同一空 reference 输出，A/B 对比是定义上的零增益/0.5 无信息基线。",
 "\n### 身份关键轮廓（分离的反例）","|档位|盲评身份存在|明确替换（排除不确定）|不确定|独立检测存在率|","|---|---|---|---|---|"])
 for r in idstats:md.append("|"+r["variant"]+"|"+"|".join(stat(r["metrics"][k]) for k in ("identity_present","replacement","identity_unresolved","target_detection_fraction"))+"|")
 md.extend(["\n身份替换风险说明的是类别/形态可辨识性，不是表面频率的同轮廓实验。大于 32px 也不等于语义充分。",
 "\n## E3：keep_steps 注入窗口（3 个预选 block）","|keep|波长|signed gain|A/B accuracy|有效配对|","|---:|---:|---|---|---:|"])
 for z in e3_stats:md.append(f"|{z['keep']}|{z['wavelength']}|{stat(z['metrics']['signed_gain'])}|{stat(z['metrics']['afc'])}|{z['coverage']['valid_pair_count']}/{z['coverage']['attempted_pair_count']}|")
 md.extend(["\n|keep|外观 /4|自然度 /4|无严重伪影 /4|","|---:|---|---|---|"])
 for z in q3:md.append(f"|{z['keep']}|"+ "|".join(stat(z["metrics"][k]) for k in ("appearance","naturalness","artifact_freedom"))+"|")
 if protocol["actual_scheduler"]:
  sc=protocol["actual_scheduler"];md.append("\n实际 video sigma（去噪起点序列及终点）： "+json.dumps(sc["video_sigmas"])+"；audio sigma："+json.dumps(sc["audio_sigmas"])+ "。")
 md.extend(["\nE3 的 keep=0/5 复用 E2，不增新样本；不同 keep 不是步数或模型切换。小样本只做机制趋势与反例。",
 "\n## E4：真实 CVB 单因素", "|ref|因素|条件响应 RMS 比（注册）|光向恢复|亮度质心相关|盲评外观 /4|结构 /4|CPU RGB渲染+捕获+编码秒|","|---|---|---|---|---|---|---|---|"])
 for z in e4_stats:
  x=z["metrics"];v=z["blind"];cpu=z["cpu"]
  md.append(f"|{'with' if z['reference'] else 'no'}|{z['factor']}|{stat(x['condition_amplitude_ratio'])}|{stat(x['light_afc'])}|{stat(x['centroid_pearson'])}|{stat(v['appearance'])}|{stat(v['structure'])}|{stat(cpu['seconds'],1)}|")
 md.extend(["\nRMS 响应是条件变化幅度，混入渲染器的非目标变化，不等于高保真传递。光照方向使用同源前景亮度质心的符号恢复。未配准与正常重构不混为失败。with-ref 为同一无目标布局抽象风格参考，不使用目标原图。",
 "\n## 预注册主要配对差", "|对比|均值 [95% CI]|正方向 block|","|---|---|---:|"])
 for n,z in contrasts.items():md.append(f"|{n}|{stat(z)}|{z['positive_blocks']}/{z['valid_blocks']}|")
 md.extend(["\n## Part 1 闸门（仅建议，不执行 Part 2）",
 f"**{gate['status']}**：E1 方向性={e1go}，E2 方向及测量覆盖={e2go}，合同校验={ok_integrity}，完整执行={completeness}。",
 "若主效应无方向、配准不足或身份严重替换，应优先停住并修正科学表述/测量；绝不能按输出分数更换场景族。低通只是条件响应假说，不是线性系统或所有真实物体的固定界。所有负例、非单调、未交付条目保留。",
 "\n## 产物","- 完整 JSON：p10_part1_summary.json；各逐视频/配对 CSV 见 reports；客观注册帧和检测/盲评原始回执分别在 reports/objective, detection, blind。",
 *["- "+Path(x["path"]).name for x in fs],f"- cleanup.json: {cleanup['status']}，本阶段释放卡 {cleanup['leased']}；当前外部占用独立记录，不计作本阶段显存。"])
 (X/"reports/p10_part1_report.md").write_text("\n".join(md)+"\n")
 print("P10 REPORT",summary["status"],gate["status"],flush=True)
if __name__=="__main__":main()
