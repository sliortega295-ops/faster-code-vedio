"""CPU-only *post-hoc* diagnosis of Part 1 measurement failures.
Does not modify primary report/summary/gate, does not change preregistered
registration or generate any video. Exploratory screen observables are NOT
foreground light recovery, frequency transfer, or input-output registration.
"""
from common import *
import numpy as np,collections,math
from report import ci,paired_delta,stat
from source_figures import font,tile
from PIL import Image,ImageDraw
SAMPLE=[0,15,31,46,62,77,93,108,123]
def ylum(a):return .2126*a[...,0].astype(np.float32)+.7152*a[...,1].astype(np.float32)+.0722*a[...,2].astype(np.float32)
def cent(a):
 l=ylum(a);w=l.sum(axis=1,dtype=np.float64);x=np.arange(W,dtype=np.float64)
 return (w@x)/np.maximum(w.sum(axis=1),1e-8)
def hist(a):
 l=ylum(a).astype(np.int32);return np.stack([np.bincount(q.ravel()//16,minlength=16)/q.size for q in l])
def packed(p):return frames(p,SAMPLE)
def main():
 assert os.environ.get("CUDA_VISIBLE_DEVICES","")==""
 base=X/"reports/p10_part1_report.md";h=sha(base);primary=read(X/"reports/p10_part1_summary.json");assert primary["status"]=="SEALED" and primary["gate"]["status"]=="HOLD_PART2" and primary["generated"]==512 and read(X/"reports/cleanup.json")["status"]=="PASS"
 jobs=read(X/"configs/part1_jobs.json");jmap={j["id"]:j for j in jobs}
 o=[r for p in sorted((X/"reports/objective").glob("*.json")) for r in read(p)["results"]]
 frows=[]
 for k in (5,10,20):
  for w in (8,16,32,64):
   rr=[r for r in o if r["probe"]=="frequency" and r["keep"]==k and r["wavelength"]==w]
   if not rr:continue
   ff=[z for x in rr for z in x.get("frames",[])]
   frows.append(dict(keep=k,wavelength=w,pairs=len(rr),pair_primary=sum(x["status"]=="PASS" for x in rr),pair_geometry_only=sum(x["geometric_only"].get("signed_gain") is not None for x in rr),sample_pairs=len(ff),both_geometry_transform=sum("matrix" in z["A"] and "matrix" in z["B"] for z in ff),geometry_valid=sum(z["geometry_valid"] for z in ff),semantic_valid=sum(z["geometry_valid"] and z["semantic_valid"] for z in ff),phase_precision_valid=sum(z["geometry_valid"] and z["semantic_valid"] and z["phase_precision_valid"] for z in ff)))
 blind=[read(p) for p in sorted((X/"reports/blind").glob("*.json"))];bi={}
 for probe in ("E2","E3","ID"):
  for k in (0,5,10,20):
   q=[x for x in blind if jmap[x["job_id"]]["probe"]==probe and jmap[x["job_id"]]["keep"]==k]
   if q:bi[f"{probe}_k{k}"]=dict(n=len(q),**collections.Counter(x["result"]["identity"] for x in q))
 e1=[]
 for task,levels in [("spatial",(16,32,48,96)),("temporal",(2,4,8,16))]:
  for v in levels:
   tag="d%03d"%v if task=="spatial" else "t%02d"%v
   rr=[r for r in o if r["probe"]=="E1" and r["keep"]==5 and r["task"]==task and "__"+tag+"__" in r["job"]]
   data=[dict(block=r["block"],seed=r["seed"],**r["matches"][0],target_detection_fraction=r["identity"]["target_detection_fraction"],track_semantic_support=r["identity"]["track_semantic_support_fraction"]) for r in rr]
   e1.append(dict(task=task,level=v,metrics={x:ci(data,x) for x in ("target_detection_fraction","track_semantic_support","track_visible_fraction","position_match_rate","median_size_ratio","event_iou")},mean_detected_diameter_px=(v*ci(data,"median_size_ratio")["mean"] if task=="spatial" else None)))
 e4reg=[]
 for ref in (False,True):
  rr=[r for r in o if r["probe"]=="E4_factor" and r["reference"]==ref];ff=[z for x in rr for z in x.get("frames",[])]
  e4reg.append(dict(reference=ref,pairs=len(rr),primary_pairs=sum(x["status"]=="PASS" for x in rr),sample_pairs=len(ff),B0_geometry_transform=sum("matrix" in z["A"] for z in ff),factor_geometry_transform=sum("matrix" in z["B"] for z in ff),valid_frames=sum(z["valid"] for z in ff)))
 # Extra whole-canvas distribution response; no new object identity claims.
 # Use the same fixed source/output statistic in original screen coordinates.
 pairs=[];e4jobs=[j for j in jobs if j["probe"]=="E4"]
 for b in sorted({j["block"] for j in e4jobs}):
  jj=[j for j in e4jobs if j["block"]==b];src={}
  for factor in sorted({j["factor"] for j in jj}):
   a=next(j for j in jj if j["factor"]==factor);v=packed(a["proxy_path"]);src[factor]=(cent(v),hist(v))
  for seed in (42,2027):
   for ref in (False,True):
    rr=[j for j in jj if j["seed"]==seed and bool(j["reference"])==ref]
    obs={}
    for j in rr:
     v=packed(j["output"]);obs[j["factor"]]=(cent(v),hist(v))
    for fac in sorted(set(obs)-{"B0"}):
     sa,sh=src["B0"];sb,th=src[fac];oa,oh=obs["B0"];ob,ph=obs[fac]
     sd=float(np.mean(sb-sa));od=float(np.mean(ob-oa));corr=None
     if np.std(sb-sa)>1e-8 and np.std(ob-oa)>1e-8:corr=float(np.corrcoef(sb-sa,ob-oa)[0,1])
     pairs.append(dict(block=b,seed=seed,reference=ref,factor=fac,source_delta_px=sd,output_delta_px=od,source_hist_TV=float(np.mean(np.abs(th-sh).sum(axis=1))*.5),output_hist_TV=float(np.mean(np.abs(ph-oh).sum(axis=1))*.5),screen_centroid_sign_match=(1. if sd*od>0 else 0. if sd*od<0 else .5) if fac=="F_light_flip" else None,frame_delta_pearson=corr))
 stats=[]
 for ref in (False,True):
  for fac in ("F_pbr","F_tex","F_light_flip","F_shadow256","F_shadow2048"):
   rr=[x for x in pairs if x["reference"]==ref and x["factor"]==fac]
   stats.append(dict(reference=ref,factor=fac,metrics={m:ci(rr,m) for m in ("source_delta_px","output_delta_px","screen_centroid_sign_match","frame_delta_pearson","source_hist_TV","output_hist_TV")}))
 # Paired VLM appearance differences relative to B0 for each isolated factor.
 vrows=[]
 for x in blind:
  j=jmap[x["job_id"]]
  if j["probe"]=="E4":
   vrows.append(dict(block=j["block"],seed=j["seed"],reference=bool(j["reference"]),factor=j["factor"],appearance=x["result"]["appearance"],structure=x["result"]["structure"]))
 qual=[]
 for ref in (False,True):
  rr=[x for x in vrows if x["reference"]==ref];base0=[x for x in rr if x["factor"]=="B0"]
  for fac in ("F_pbr","F_tex","F_light_flip","F_shadow256","F_shadow2048"):
   a=[x for x in rr if x["factor"]==fac];qual.append(dict(reference=ref,factor=fac,appearance_delta=paired_delta(a,base0,"appearance"),structure_delta=paired_delta(a,base0,"structure")))
 d=dict(status="POST_HOC_DIAGNOSTIC",at=now(),primary_report_sha256=h,primary_gate=primary["gate"],frequency_registration_funnel=frows,identity_counts=bi,e1_diagnostics=e1,e4_primary_registration=e4reg,e4_screen_pairs=pairs,e4_screen_stats=stats,e4_blind_factor_deltas=qual,meaning="All-source exact masks and all video outputs remain unchanged. The additional screen centroid and luminance histogram response are full-canvas, not aligned foreground/lighting recovery, and not used in the preregistered gate.")
 write(X/"reports/p10_part1_diagnostic.json",d)
 md=["# P10 Part1：封盘后的纯 CPU 测量失效诊断（探索性）","",
 "原报告、主指标、门槛及 512 条冻结成片不变。此补件只解释为什么不可据注册失败论证低通；不用于放行 Part2。","",
 "## 注册覆盖漏斗","|keep|波长|双路几何注册帧/总样帧|主精度合格帧|主有效配对/计划|仅几何有效配对|","|---:|---:|---:|---:|---:|---:|"]
 for z in frows:md.append(f"|{z['keep']}|{z['wavelength']}|{z['both_geometry_transform']}/{z['sample_pairs']}|{z['phase_precision_valid']}|{z['pair_primary']}/{z['pairs']}|{z['pair_geometry_only']}|")
 md+=["","主结果的缺失主要发生在几何对应阶段，不是统计时把零响应剔除。keep=20 的 8/64 px 正反相配对均完整恢复，说明在该注入窗口下细纹理可传，不能把低于32px解释成固定不可逾越的 VAE 上限。",
 "E4 每参考模式 60 个 B0→单因素配对、540 帧配对，两模式无任何双路几何注册成功；故主光向恢复率/前景质心相关和注册幅度确实 NA。",
 "",
 "## E1：目标身份与独立颜色轨迹覆盖","|任务|档位|检测存在比例|轨迹与检测框相符|颜色轨迹可见比|平均视频内中位直径 px|","|---|---:|---|---|---|---|"]
 for z in e1:
  m=z["metrics"];md.append(f"|{z['task']}|{z['level']}|{stat(m['target_detection_fraction'])}|{stat(m['track_semantic_support'])}|{stat(m['track_visible_fraction'])}|{z['mean_detected_diameter_px'] if z['mean_detected_diameter_px'] is not None else 'NA'}|")
 md+=["","这表明原位置匹配低分并非普遍检测不到目标；对小尺寸的放大和输出取景/轨迹偏移是竞争性解释。检测本身仍非真值。",
 "",
 "## E4：额外探索性全画面响应（非注册、非光源恢复）","全画面亮度质心的左右偏移可以计算，但它混合取景、背景、结构及光照变化；绝不可用此数替代缺失的主前景配准指标。对照各自的同源全画面亮度质心变化，描述条件总响应。",
 "|参考|光向翻转全画面质心符号一致（探索）|源质心偏移 px|输出质心偏移 px|帧序列相关|","|---|---|---|---|---|"]
 for z in stats:
  if z["factor"]=="F_light_flip":
   m=z["metrics"];md.append(f"|{z['reference']}|{stat(m['screen_centroid_sign_match'])}|{stat(m['source_delta_px'],1)}|{stat(m['output_delta_px'],1)}|{stat(m['frame_delta_pearson'])}|")
 md+=["","## E4：盲评单因素相对B0（探索性配对差，/4）","|参考|因素|外观差|结构差|","|---|---|---|---|"]
 for z in qual:md.append(f"|{z['reference']}|{z['factor']}|{stat(z['appearance_delta'])}|{stat(z['structure_delta'])}|")
 md+=["","原冻结主结论：HOLD_PART2，且 GPU 已释放。该补件不改变任何主结果；全画面响应没有消除语义重绘的混杂。"]
 (X/"reports/p10_part1_diagnostic.md").write_text("\n".join(md)+"\n")
 # Deterministic visual diagnoses for all preselected blocks (seed42, f62).
 def get(path):
  return Image.fromarray(frames(path,[62])[0])
 def sheet(name,title,heads,rows,cw=235,ch=133):
  lm=166;gap=7;top=62;t=Image.new("RGB",(lm+len(heads)*(cw+gap)+10,top+len(rows)*(ch+30)+12),"#eef3f7");dd=ImageDraw.Draw(t)
  dd.text((8,8),title,font=font(19),fill="#172c3f")
  for i,x in enumerate(heads):dd.text((lm+i*(cw+gap),39),x,font=font(14),fill="#31485a")
  for q,(label,images) in enumerate(rows):
   y=top+q*(ch+30);dd.multiline_text((8,y+6),label,font=font(14),fill="#233850")
   for i,path in enumerate(images):
    im=get(path);t.paste(tile(im,(cw,ch)),(lm+i*(cw+gap),y))
    dd.text((lm+i*(cw+gap)+4,y+ch+3),"actual frame 62",font=font(12),fill="#435767")
  p=X/"artifacts/figures"/name;t.save(p);return dict(path=str(p),sha256=sha(p))
 visuals=[]
 rr=[]
 for b in sorted({j["block"] for j in jobs if j["probe"]=="E3"}):
  for w in (8,64):
   z=[next(j for j in jobs if j["block"]==b and j["seed"]==42 and j["keep"]==k and j.get("wavelength")==w and j.get("sign")==s) for k in (5,20) for s in (1,-1)]
   rr.append((b+"\n"+str(w)+" px",[z[0]["proxy_path"],z[1]["proxy_path"],*[j["output"] for j in z]]))
 visuals.append(sheet("p10_diagnostic_e3_registration.png","E3 registered-source vs H3 outputs | all 3 preregistered blocks, seed 42",["source A","source B","keep5 A","keep5 B","keep20 A","keep20 B"],rr,258,146))
 rr=[]
 for b in sorted({j["block"] for j in e4jobs}):
  z=[next(j for j in e4jobs if j["block"]==b and j["seed"]==42 and bool(j["reference"])==ref and j["factor"]==fac) for ref in (False,True) for fac in ("B0","F_light_flip")]
  rr.append((b+"\n"+z[0]["block_spec"]["scene"].replace("_","\n",1),[z[0]["proxy_path"],z[1]["proxy_path"],*[j["output"] for j in z]]))
 visuals.append(sheet("p10_diagnostic_e4_light.png","E4 light flip | source and real H3 at matching time (not registration)",["source B0","source flip","no-ref B0","no-ref flip","with-ref B0","with-ref flip"],rr,250,142))
 rr=[]
 for b in sorted({j["block"] for j in jobs if j["probe"]=="ID"}):
  z=[next(j for j in jobs if j["block"]==b and j["seed"]==42 and j["variant"]==v) for v in ("detailed","simplified")]
  rr.append((b+"\n"+z[0]["block_spec"]["target_label"],[z[0]["proxy_path"],z[1]["proxy_path"],z[0]["output"],z[1]["output"]]))
 visuals.append(sheet("p10_diagnostic_identity.png","Identity-critical silhouette probes | same prompt and seed 42",["detailed source","simplified source","H3 detailed","H3 simplified"],rr,335,190))
 d["diagnostic_figures"]=visuals;write(X/"reports/p10_part1_diagnostic.json",d)
 assert sha(base)==h
 print("CPU POSTHOC DIAGNOSTICS COMPLETE; primary report unmodified",flush=True)
if __name__=="__main__":main()
