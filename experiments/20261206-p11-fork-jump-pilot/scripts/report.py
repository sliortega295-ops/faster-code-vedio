from common import *
import numpy as np,math,statistics,csv
from PIL import Image,ImageDraw,ImageFont
from scipy.stats import pearsonr,spearmanr
def val(x):return bool(isinstance(x,(int,float,np.number)) and np.isfinite(x))
def mean(x):
 xx=[float(a) for a in x if val(a)]
 return float(np.mean(xx)) if xx else None
def fmt(x,d=3):return f"{x:.{d}f}" if val(x) else "NA"
def score(z,field="score"):return z.get("result",{}).get(field) if z.get("status")=="PASS" else None
def bscore(z):return z.get("result",{}).get("strict_pass") if z.get("status")=="PASS" else None
def eved(q):return read(q["path"]) if q and sha(q["path"])==q["sha256"] else {}
def table_csv(p,rs):
 keys=list(dict.fromkeys(k for r in rs for k in r))
 with Path(p).open("w",newline="") as f:
  w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows([{k:(json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v) for k,v in r.items()} for r in rs])
def font(sz):
 f=Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf");return ImageFont.truetype(str(f),sz) if f.is_file() else ImageFont.load_default()
def thumb(p,wh,mosaic=False):
 if p is None:return Image.new("RGB",wh,"#dadfe6")
 im=Image.open(p).convert("RGB") if mosaic else Image.fromarray(frames(p,[FRAMES//2])[0]);im.thumbnail(wh,Image.Resampling.LANCZOS)
 out=Image.new("RGB",wh,"#dce3eb");out.paste(im,((wh[0]-im.width)//2,(wh[1]-im.height)//2));return out
def sheet(name,title,cols,rows,w=225,h=128,line_h=19):
 left=200;top=63;gap=8;rowh=h+4*line_h+8
 panel=Image.new("RGB",(left+(w+gap)*len(cols)+10,top+len(rows)*rowh+12),"#f2f6fa");d=ImageDraw.Draw(panel)
 d.text((9,7),title,font=font(22),fill="#162c45")
 for i,k in enumerate(cols):d.text((left+i*(w+gap),40),k,font=font(15),fill="#1e344e")
 for n,(case,items) in enumerate(rows):
  y=top+n*rowh;d.multiline_text((8,y+8),case,font=font(15),spacing=4,fill="#213951")
  for i,item in enumerate(items):
   x=left+i*(w+gap);pic,txt,is_mosaic=item;panel.paste(thumb(pic,(w,h),is_mosaic),(x,y))
   d.multiline_text((x+2,y+h+3),txt,font=font(14),spacing=2,fill="#263a4f")
 p=X/"artifacts/figures"/name;p.parent.mkdir(parents=True,exist_ok=True);panel.save(p);return dict(path=str(p),sha256=sha(p))
def main():
 m=read(X/"configs/p11_manifest.json");pix=load(X/"reports/pixel_metrics.json");pm={(r["case"],r["arm"]):r for r in pix.get("rows",[])}
 parity=load(X/"reports/parity.json");acceptance=load(X/"reports/parity_acceptance.json");sel=load(X/"reports/direct_selection.json");cl=load(X/"reports/cleanup.json");pA=load(X/"reports/part_a_done.json");pB=load(X/"reports/part_b_eval_done.json")
 ap=[];bp=[];case_base={};rA=[];rB=[]
 def get(j,k):return load(X/"reports"/k/(j["id"]+".json"))
 def read_base(c):
  pu=c["pure"];ob=eved(pu["objective"]);ca=eved(pu["calibrated"]);ve=eved(pu["evaluation"]);style=eved(pu["style"])
  if not style:style=load(X/"reports/style_eval"/f"p11__frozen20_style_only__{c['id']}.json")
  original=score(ob) if c["difficulty"]=="Medium" else score(ve)
  strict=bscore(ob) if c["difficulty"]=="Medium" else score(ve,"pass")
  return dict(case=c["id"],difficulty=c["difficulty"],arm="full20",expected_pass=c["expected_pure_pass"],original=original,calibrated=score(ca),strict_pass=strict,calibrated_pass=bscore(ca),vlm=score(ve),appearance=score(style),naturalness=score(style,"naturalness"),nfe=20,service_s=pu["service_seconds"],native_compute_s=pu["phase_seconds"].get("native_generation_pipeline",0)+pu["phase_seconds"].get("encode",0),video=pu["video"],**{k:pm.get((c["id"],"full20"),{}).get(k) for k in ("laplacian","palette_tv")})
 for c in m["cases"]:
  base=read_base(c);case_base[c["id"]]=base;ap.append(base);items=[]
  for j in c["preview_jobs"]:
   arm=j["method"];g=load(j["receipt"]);w=g.get("worker",{});v=w.get("video",{});obj=get(j,"objective");cal=get(j,"objective_calibrated");ve=get(j,"evaluation");st=get(j,"style_eval");px=pm.get((c["id"],arm),{})
   original=score(obj) if c["difficulty"]=="Medium" else score(ve);strict=bscore(obj) if c["difficulty"]=="Medium" else score(ve,"pass")
   s=w.get("service_seconds");compute=w.get("decode_inclusive_s");r=dict(case=c["id"],difficulty=c["difficulty"],arm=arm,status=g.get("status","MISSING"),expected_pass=c["expected_pure_pass"],original=original,calibrated=score(cal),strict_pass=strict,calibrated_pass=bscore(cal),vlm=score(ve),appearance=score(st),naturalness=score(st,"naturalness"),nfe=w.get("nfe"),denoise_s=w.get("denoise_s"),decode_s=w.get("decode_s"),encode_s=w.get("encode_validate_s"),compute_s=compute,service_s=s,condition_move_s=w.get("warm_condition_and_move_s"),
     saved_compute_s=base["native_compute_s"]-compute if val(compute) else None,saved_compute_fraction=1-compute/base["native_compute_s"] if val(compute) and base["native_compute_s"] else None,saved_standalone_service_s=base["service_s"]-s if val(s) else None,frozen20_service_s=base["service_s"],frozen20_native_compute_s=base["native_compute_s"],objective_seconds=obj.get("wall_seconds"),calibrated_seconds=cal.get("wall_seconds"),laplacian=px.get("laplacian"),palette_tv=px.get("palette_tv"),video=v or None)
   ap.append(r);items.append((v.get("path"),f"NFE {r['nfe'] or 'NA'} | G {fmt(compute,1)}s\nTask {fmt(original)} | {'PASS' if strict is True else 'FAIL' if strict is False else 'NA'}\nAppearance {fmt(r['appearance'],2)} /1",False))
  items.append((base["video"]["path"],f"20 NFE | G {fmt(base['native_compute_s'],1)}s\nTask {fmt(base['original'])} | {'PASS' if base['strict_pass'] else 'FAIL'}\nAppearance {fmt(base['appearance'],2)} /1",False))
  rA.append((c["id"]+"\n"+("Pure PASS" if c["expected_pure_pass"] else "Pure FAIL"),items))
 data=load(X/"configs/part_b_jobs.json");data=data if isinstance(data,list) else []
 byjob={q["job"]["id"]:q for q in data}
 for c in [c for c in m["cases"] if not c["expected_pure_pass"]]:
  old=c["full_mosaic"];z=old["scores"];base=case_base[c["id"]];o=dict(case=c["id"],arm="full20_mosaic",original=z.get("original_score"),calibrated=z.get("calibrated_score"),strict_pass=z.get("strict_pass"),vlm=z.get("vlm_score"),appearance=z.get("style_score"),naturalness=z.get("naturalness"),first_round_service_s=base["service_s"],downstream_service_s=old["service_seconds"],first_round_compute_s=base["native_compute_s"],mosaic=old["image"],video=old["video"])
  bp.append(o);items=[(old["image"]["path"],"Frozen full20 mosaic",True),(old["video"]["path"],f"Task {fmt(o['original'])} | cal {fmt(o['calibrated'])}\nVLM {fmt(o['vlm'])}\nApp {fmt(o['appearance'])}, nat {fmt(o['naturalness'],0)}/4",False)]
  for j in c["downstream_jobs"]:
   q=byjob.get(j["id"],{});arm=q.get("preview_arm");g=load(j["receipt"]);w=g.get("worker",{});v=w.get("video",{});obj=get(j,"objective");cal=get(j,"objective_calibrated");ve=get(j,"evaluation");sty=get(j,"style_eval");pr=next((x for x in ap if x["case"]==c["id"] and x["arm"]==arm),{})
   x=dict(case=c["id"],arm=j["method"],preview_arm=arm,status=g.get("status","MISSING"),original=score(obj) if c["difficulty"]=="Medium" else score(ve),calibrated=score(cal),strict_pass=bscore(obj) if c["difficulty"]=="Medium" else score(ve,"pass"),vlm=score(ve),appearance=score(sty),naturalness=score(sty,"naturalness"),first_round_service_s=pr.get("service_s"),first_round_compute_s=pr.get("compute_s"),first_round_compute_saved_s=pr.get("saved_compute_s"),first_round_standalone_saved_s=pr.get("saved_standalone_service_s"),mosaic_seconds=q.get("mosaic_seconds"),downstream_service_s=w.get("service_seconds"),mosaic=q.get("draft_mosaic"),video=v or None)
   x["delta_original"]=x["original"]-o["original"] if val(x["original"]) and val(o["original"]) else None;x["delta_appearance"]=x["appearance"]-o["appearance"] if val(x["appearance"]) and val(o["appearance"]) else None
   bp.append(x);items.extend([((q.get("draft_mosaic") or {}).get("path"),f"{arm or 'NOT RUN'}\nSave {fmt(x['first_round_compute_saved_s'],1)}s G",True),(v.get("path"),f"Task {fmt(x['original'])} | cal {fmt(x['calibrated'])}\nVLM {fmt(x['vlm'])}\nApp {fmt(x['appearance'])}, nat {fmt(x['naturalness'],0)}/4",False)])
  rB.append((c["id"],items))
 a_stats=[]
 for arm in m["arms"]:
  rr=[r for r in ap if r["arm"]==arm];med=[r for r in rr if r["difficulty"]=="Medium"];bs=[r for r in med if isinstance(r["strict_pass"],bool)];pairs=[(r["original"],case_base[r["case"]]["original"]) for r in med if val(r["original"]) and val(case_base[r["case"]]["original"])]
  corr={"pearson":None,"spearman":None}
  if len(pairs)>=3:
   x,y=zip(*pairs)
   if np.std(x)>0 and np.std(y)>0:corr={"pearson":float(pearsonr(x,y).statistic),"spearman":float(spearmanr(x,y).statistic)}
  all_bs=[r for r in rr if isinstance(r["strict_pass"],bool)]
  a_stats.append(dict(arm=arm,all6_agreement=sum(r["strict_pass"]==r["expected_pass"] for r in all_bs),all6_covered=len(all_bs),delivered=sum(r["status"]=="PASS" for r in rr),nfe=mean(r["nfe"] for r in rr),denoise_s=mean(r["denoise_s"] for r in rr),generation_s=mean(r["compute_s"] for r in rr),service_s=mean(r["service_s"] for r in rr),saved_compute_s=mean(r["saved_compute_s"] for r in rr),saved_fraction=mean(r["saved_compute_fraction"] for r in rr),saved_standalone_service_s=mean(r["saved_standalone_service_s"] for r in rr),agreement=sum(r["strict_pass"]==r["expected_pass"] for r in bs),covered=len(bs),false_accept=sum(r["strict_pass"] and not r["expected_pass"] for r in bs),false_reject=sum(not r["strict_pass"] and r["expected_pass"] for r in bs),correlation_n=len(pairs),**corr,laplacian=mean(r["laplacian"] for r in rr),palette_tv=mean(r["palette_tv"] for r in rr),appearance=mean(r["appearance"] for r in rr),naturalness=mean(r["naturalness"] for r in rr)))
 b_stats=[]
 for arm in ("full20_mosaic","draft_fj_k6_j3","draft_direct8_selected"):
  rr=[r for r in bp if r["arm"]==arm];mm=[r for r in rr if r["case"].startswith("tc_")]
  b_stats.append(dict(arm=arm,first_plus_second_H3_service_s=mean((r["first_round_service_s"]+r["downstream_service_s"] if val(r.get("first_round_service_s")) and val(r.get("downstream_service_s")) else None) for r in rr),delivered=sum(bool(r.get("video")) for r in rr),medium_original=mean(r["original"] for r in mm),medium_calibrated=mean(r["calibrated"] for r in mm),medium_calibrated_n=sum(val(r["calibrated"]) for r in mm),hard_original=mean(r["original"] for r in rr if not r["case"].startswith("tc_")),vlm=mean(r["vlm"] for r in rr),appearance=mean(r["appearance"] for r in rr),naturalness=mean(r["naturalness"] for r in rr),first_round_compute_saved_s=mean(r.get("first_round_compute_saved_s") for r in rr),first_round_standalone_saved_s=mean(r.get("first_round_standalone_saved_s") for r in rr),downstream_service_s=mean(r["downstream_service_s"] for r in rr)))
 figA=sheet("p11_preview_grid.png","P11 Native H3 fast previews | true frame 62, generation time G, same frozen 20-step baseline",[a.replace("direct_8step","direct8") for a in m["arms"]]+["Frozen20"],rA,220,125)
 figB=sheet("p11_draft_mosaic_vs_full.png","P11 Draft-Mosaic vs frozen Full20-Mosaic | exactly the same proxy and renderer",["Full20 mosaic","Full20 final","Fork9 mosaic","Fork9 final","Direct8 mosaic","Direct8 final"],rB,278,158)
 integrity=all(sha(p)==h for p,h in m["history_input_hashes"].items()) and all(sha(c["pure"]["video"]["path"])==c["pure"]["video"]["sha256"] and (c["expected_pure_pass"] or all(sha(c["full_mosaic"][k]["path"])==c["full_mosaic"][k]["sha256"] for k in ("proxy","render_prompt","image","video"))) for c in m["cases"])
 deliveredA=sum(r.get("status")=="PASS" for r in ap if r["arm"]!="full20");deliveredB=sum(r.get("status")=="PASS" for r in bp if r["arm"]!="full20_mosaic")
 task_receipts={q["id"]:load(q["result"]).get("status") for q in read(X/"configs/part_b_eval_tasks.json")} if (X/"configs/part_b_eval_tasks.json").exists() else {}
 completed_data=bool(task_receipts) and all(v=="PASS" for v in task_receipts.values())
 complete=deliveredA==48 and deliveredB==8 and acceptance.get("status")=="PASS" and cl.get("status")=="PASS" and completed_data and integrity
 s=dict(status="SEALED" if complete else "SEALED_PARTIAL",at=now(),manifest_sha256=sha(X/"configs/p11_manifest.json"),parity=parity,parity_acceptance=acceptance,selection=sel,all_frozen_history_unchanged=integrity,preview_delivered=deliveredA,downstream_delivered=deliveredB,part_a_batch=pA,part_b_eval_batch=pB,part_b_eval_data_receipts=task_receipts,cleanup=cl,preview_rows=ap,preview_aggregate=a_stats,downstream_rows=bp,downstream_aggregate=b_stats,figures=[figA,figB],notes="5 Medium/1 Hard convenience pilot, not a deployable Gate evaluation. Frozen final evaluators cannot be used as independent deployment oracle. Compute-only actual service vs historical comparable generation field; standalone includes measured per-case text/device movement, versus historically amortized batching.")
 write(X/"reports/p11_summary.json",s);table_csv(X/"reports/p11_preview.csv",ap);table_csv(X/"reports/p11_downstream.csv",bp)
 md=["# P11-Pilot · Fork-and-Jump 与 Draft-Mosaic 快速验证",f"\n**{s['status']}** · {s['at']}",
 f"- 实际交付 Part A {deliveredA}/48 previews；Part B {deliveredB}/8；只对 tc_spatial_0006 生成一次 continuous20 与一次恢复的14步验证；其余冻结 Pure20 与 Full20-Mosaic 只读复用。",
 f"- 原生连续→冻结 RGB 等价：{parity.get('frozen',{}).get('pixel_equal')}；连续→恢复 latent video/audio 等价：{parity.get('latent_video_equal')}/{parity.get('latent_audio_equal')}；恢复 RGB 等价：{parity.get('resume',{}).get('pixel_equal')}；PSNR {parity.get('frozen',{}).get('psnr_db','NA')} / {parity.get('resume',{}).get('psnr_db','NA')}。",
 f"- 编码前完整 RGB 哈希等价：{acceptance.get('raw_rgb_exact')}；同一原始帧重复 x264 编码 PSNR={acceptance.get('same_raw_repeat_psnr_db')} dB；与历史冻结视频 PSNR={acceptance.get('frozen_vs_continuous_psnr_db')} dB。历史 raw RGB 未保存；严格有损 MP4 字节/像素不等（原门槛 HELD），不宣称其逐像素相同。数学续跑门槛依据精确 latent 与原始 RGB，原始检查回执不改。",
 f"- 同一冻结 seed42 t2va 原生权重/文本编码/初始随机生成器，20 NFE 对应21个 sigma。x0_k4/6/8 使用第k次已有前向在更新前 sigma[k−1] 的 clean estimate；快照则实际保存第k次更新后的 sigma[k]。Fork 用单独视频/音频递减 sigma 序列，无额外基线冷重跑。",
 f"- Draft direct arm: {sel.get('selected','NOT RUN')}; 4个 FAIL 相同的P6.5 v3.1 B4代理和render prompt，原Full20 mosaic复现哈希4/4；唯一改变的是mosaic输入帧。\n",
 "## Part A：NFE、速度、早停正确性和风格", "|预览|NFE|去噪 s|生成含解码/编码 s|相对旧20计算节省|含当前设备搬运服务 s|5题判定一致|误接收/误拒绝|Spearman|Laplacian var|Palette TV|外观 /1|自然度 /4|","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for a in a_stats:md.append(f"|{a['arm']}|{fmt(a['nfe'],0)}|{fmt(a['denoise_s'],1)}|{fmt(a['generation_s'],1)}|{fmt((a['saved_fraction']*100) if val(a['saved_fraction']) else None,1)}%|{fmt(a['service_s'],1)}|{a['agreement']}/{a['covered']}|{a['false_accept']}/{a['false_reject']}|{fmt(a['spearman'])}|{fmt(a['laplacian'],1)}|{fmt(a['palette_tv'])}|{fmt(a['appearance'])}|{fmt(a['naturalness'],2)}|")
 md+=["\n这里的判定一致是**离线**复用旧非VLM任务评测，并非独立可部署 Gate；5题不能估计普适误接受风险。Laplacian 方差原始值与全部单题分数在 CSV/JSON；噪声也会增大方差，不能直接当清晰度语义真值。",
 "生成耗时 G=本档实际去噪+解码+编码验证；旧20为冻结 native_generation_pipeline+encode。含搬运的当前独卡单题 service 与旧批量摊销不是完全同口径，分别列账(详见 CSV)。PASS 若使用 fork 探测，会在原20步以外额外支付跳步、解码和Gate；恢复不重算前缀，并非PASS路径免费加速。",
 "\n## Part B：同白模同 seed 的配对对比","|臂|Medium原客观均分|Medium校准均分(有效数)|Hard VGIF|VLM|外观 /1|自然度 /4|节省首轮G秒|实际独卡服务节省秒|下游服务秒|首轮+下游H3服务秒|","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for b in b_stats:md.append(f"|{b['arm']}|{fmt(b['medium_original'])}|{fmt(b['medium_calibrated'])} ({b['medium_calibrated_n']}/3)|{fmt(b['hard_original'])}|{fmt(b['vlm'])}|{fmt(b['appearance'])}|{fmt(b['naturalness'],2)}|{fmt(b['first_round_compute_saved_s'],1)}|{fmt(b['first_round_standalone_saved_s'],1)}|{fmt(b['downstream_service_s'],1)}|{fmt(b['first_plus_second_H3_service_s'],1)}|")
 md+=["\n|case|臂|原客观/任务分|校准|VLM|外观|自然度|首轮G节省s|","|---|---|---:|---:|---:|---:|---:|---:|"]
 for b in bp:md.append(f"|{b['case']}|{b['arm']}|{fmt(b['original'])}|{fmt(b['calibrated'])}|{fmt(b['vlm'])}|{fmt(b['appearance'])}|{fmt(b['naturalness'],2)}|{fmt(b.get('first_round_compute_saved_s'),1)}|")
 md+=["\n## 工程封账",f"- GPU 清理：{cl.get('status')}，卡 {cl.get('leased')}；历史输入哈希一致：{integrity}。",f"- 任务数据回执：{task_receipts}。已完成全部 Qwen 轴后，关闭服务时保守的 PID 竞态触发多余重启；立即取消该重启并清理。批控制器行政状态与科学交付回执分别留存。","- p11_preview_grid.png 与 p11_draft_mosaic_vs_full.png 均使用真实编码视频第62帧；无示意图替代。","- 实验6题仅用于机制可行性，不以小样本直接决定大规模路由；应另冻独立Gate与失败补偿成本。"]
 (X/"reports/p11_fork_jump_report.md").write_text("\n".join(md)+"\n")
 write(X/"reports/stage_done.json",dict(status=s["status"],at=now(),preview_delivered=deliveredA,downstream_delivered=deliveredB,cleanup=cl.get("status"),report_sha256=sha(X/"reports/p11_fork_jump_report.md")))
 print("P11 REPORT",s["status"],flush=True)
if __name__=="__main__":main()
