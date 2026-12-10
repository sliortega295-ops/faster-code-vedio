from common import *
from receipts import *
import statistics,math,csv
from PIL import Image,ImageDraw,ImageFont
METRICS=("original_score","calibrated_score","vlm_score","style_score","naturalness")
def num(x):return type(x) in (int,float) and math.isfinite(x)
def mean(v):return statistics.mean(v) if v else None
def fmt(x,n=3):return f"{x:.{n}f}" if num(x) else "NA"
def new_row(j):
    r=maybe(j["receipt"]);z={"id":j["id"],"pilot":j["pilot"],"difficulty":j["difficulty"],"method":j["method"],"generation_status":r.get("status","PENDING"),**{k:None for k in (*METRICS,"strict_pass","calibrated_pass","vlm_pass","appearance","video","h3_service_seconds","h3_seconds")}}
    if not generation_pass(j):return z
    w=r["worker"];z["video"]=w["video"];z["h3_service_seconds"]=w.get("service_seconds");z["h3_generation_seconds"]=w.get("generation_seconds");z["torch_peak"]=w.get("torch_peak");z["worker_id"]=w.get("worker_id");z["worker_model_load_seconds"]=w.get("worker_model_load_seconds");z["reference_policy"]=w["reference_policy"]
    def fetch(k):return read(result_path(j,k))["result"] if eval_pass(j,k) else {}
    ev=fetch("evaluation");od=fetch("objective") if j["difficulty"]=="Medium" else ev;cal=fetch("objective_calibrated") if j["difficulty"]=="Medium" else {};st=fetch("style_eval")
    p=lambda r:r.get("strict_pass",r.get("pass"))
    z.update(original_score=od.get("score"),strict_pass=p(od),calibrated_score=cal.get("score"),calibrated_pass=p(cal),vlm_score=ev.get("score"),vlm_pass=p(ev),style_score=st.get("score"),naturalness=st.get("naturalness"),appearance=st or None)
    return z
def new_rows(jobs):
    rs=[new_row(j) for j in jobs]
    for r in rs:
        if r["generation_status"]!="PASS":continue
        n=sum(x.get("worker_id")==r["worker_id"] for x in rs if x["generation_status"]=="PASS")
        if num(r.get("h3_service_seconds")) and num(r.get("worker_model_load_seconds")) and n:
            r["h3_load_amortized_seconds"]=r["worker_model_load_seconds"]/n;r["h3_seconds"]=r["h3_service_seconds"]+r["h3_load_amortized_seconds"]
    return rs
def group(rows,method,subset,planned):
    rs=[r for r in rows if r["method"]==method and (subset=="All" or r["difficulty"]==subset)]
    g={"method":method,"subset":subset,"planned":planned,"delivered":sum(r.get("generation_status")=="PASS" for r in rs),"strict":sum(r.get("strict_pass") is True for r in rs),"cal_strict":sum(r.get("calibrated_pass") is True for r in rs),"vlm_strict":sum(r.get("vlm_pass") is True for r in rs)}
    for k in METRICS:
        v=[r[k] for r in rs if num(r.get(k))];g[k+"_mean"]=mean(v);g[k+"_n"]=len(v)
    return g
def pair(rows,a,b,subset,metric):
    ia={(r["pilot"],r["method"]):r for r in rows};ps=[]
    for pid,m in ia:
        if m!=a:continue
        x,y=ia[(pid,a)],ia.get((pid,b),{})
        if subset!="All" and x["difficulty"]!=subset:continue
        u,v=x.get(metric),y.get(metric)
        if num(u) and num(v):ps.append({"pilot":pid,"old":u,"new":v,"delta":v-u})
    return {"base":a,"new":b,"subset":subset,"metric":metric,"n":len(ps),"base_mean":mean([r["old"] for r in ps]),"new_mean":mean([r["new"] for r in ps]),"delta":mean([r["delta"] for r in ps]),"rows":ps}
def write_csv(p,rows):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with p.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader()
        for r in rows:w.writerow({k:(json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v) for k,v in r.items()})
def groups_md(gs):
    out=["| Subset | Method | Delivered | Task (n) | Strict | Cal (n) | Cal strict | VLM (n) | VLM strict | Appearance (n) | Naturalness /4 (n) |","|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for g in gs:
        def a(k,n=3):return fmt(g[k+"_mean"],n)+f" ({g[k+'_n']})"
        out.append(f"| {g['subset']} | {g['method']} | {g['delivered']}/{g['planned']} | {a('original_score')} | {g['strict']}/{g['planned']} | {a('calibrated_score')} | {str(g['cal_strict'])+'/'+str(g['planned']) if g['calibrated_score_n'] else 'NA'} | {a('vlm_score')} | {str(g['vlm_strict'])+'/'+str(g['planned']) if g['vlm_score_n'] else 'NA'} | {a('style_score')} | {a('naturalness',1)} |")
    return out
def video_frames(v,idx=(0,62,123),wh=(400,227)):
    assert sha(v["path"])==v["sha256"]
    w,h=wh;vf="select="+ "+".join(f"eq(n\\,{i})" for i in idx)+f",scale={w}:{h}:flags=lanczos"
    raw=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-nostdin","-v","error","-threads","1","-filter_threads","1","-i",v["path"],"-an","-vf",vf,"-vsync","0","-pix_fmt","rgb24","-f","rawvideo","pipe:1"],timeout=90);assert len(raw)==len(idx)*w*h*3
    return [Image.frombytes("RGB",wh,raw[i*w*h*3:(i+1)*w*h*3]) for i in range(len(idx))]
def font(n,b=False):
    p=Path("/usr/share/fonts/truetype/dejavu")/("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf")
    return ImageFont.truetype(str(p),n) if p.exists() else ImageFont.load_default()
def comparison_figures(rows,pilots,methods,labels,prefix,proxy_rows=None):
    out=X/"artifacts/figures";out.mkdir(parents=True,exist_ok=True);by={(r["pilot"],r["method"]):r for r in rows}
    # Full overview with one actual same-time frame; no fabricated frame for missing outputs.
    nw,nh=300,170;cw=315;left=200;overview=Image.new("RGB",(left+cw*len(methods)+15,90+len(pilots)*218),"#f4f7fb");dr=ImageDraw.Draw(overview)
    dr.text((15,10),prefix+" — same prompt, frozen seed, actual frame 62",font=font(22,True),fill="#20314a")
    for mi,m in enumerate(methods):dr.text((left+mi*cw,50),labels.get(m,m),font=font(16,True),fill="#20314a")
    files=[]
    for i,pid in enumerate(pilots):
        y=85+i*218;dr.text((12,y+12),pid,font=font(15,True),fill="#20314a")
        per=Image.new("RGB",(1548,100+len(methods)*284),"#f4f7fb");pd=ImageDraw.Draw(per);pd.text((15,10),pid+" | "+prefix,font=font(24,True),fill="#20314a")
        for ii,n in enumerate((0,62,123)):pd.text((300+ii*412,65),f"frame {n}  {n/24:.2f}s",font=font(16),fill="#20314a")
        for mi,m in enumerate(methods):
            r=by.get((pid,m),{});xx=left+mi*cw;yy=95+mi*284
            line="Task "+fmt(r.get("original_score"))+" | App "+fmt(r.get("style_score"))
            dr.text((xx,y+3),line,font=font(14),fill="#20314a")
            pd.text((15,yy+7),labels.get(m,m),font=font(20,True),fill="#20314a")
            for k,(name,field) in enumerate((("Task","original_score"),("Cal","calibrated_score"),("VLM","vlm_score"),("Appearance","style_score"),("Natural /4","naturalness"))):pd.text((15,yy+42+k*24),name+": "+fmt(r.get(field),1 if field=="naturalness" else 3),font=font(15),fill="#344763")
            if r.get("video"):
                imgs=video_frames(r["video"]);overview.paste(imgs[1].resize((nw,nh),Image.Resampling.LANCZOS),(xx,y+25))
                for k,im in enumerate(imgs):per.paste(im,(300+k*412,yy))
            else:
                dr.text((xx,y+55),"NOT DELIVERED",font=font(16),fill="#aa3344");pd.text((300,yy+55),"NOT DELIVERED",font=font(18),fill="#aa3344")
        f=out/(prefix+"_"+pid+"_comparison.png");per.save(f,optimize=True);files.append(str(f))
    f=out/(prefix+"_overview.png");overview.save(f,optimize=True);files.append(str(f));return files
