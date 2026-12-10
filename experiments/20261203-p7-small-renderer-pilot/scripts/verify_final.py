"""Final fail-closed receipt audit. Read-only on all historical inputs."""
from common import *
from gpu_helpers import snapshot,idle
import collections
def main():
    jobs=read(X/"configs/render_jobs.json");issues=[];coverage=collections.Counter();snap=snapshot()
    def check(ok,msg):
        if not ok:issues.append(msg)
    for j in jobs:
        p=Path(j["receipt"])
        if not p.exists():issues.append("missing generation "+j["id"]);continue
        r=read(p)
        if r.get("status")!="PASS":issues.append("generation "+j["id"]+" "+str(r.get("status")));continue
        w=r["worker"];v=w["video"];check(sha(v["path"])==v["sha256"],j["id"]+" video hash");coverage["videos"]+=1
        if j["method"]!="edenlive":
            check((v["width"],v["height"],v["frames"],v["fps"])==(832,480,81,16),j["id"]+" native metadata")
            check(w["actual_steps"]==(35 if j["method"]=="sdedit" else 50),j["id"]+" denoise steps")
        else:
            check(w["request"]["num_inference_steps"]==4,j["id"]+" Eden steps")
            check(v["sha256"]!=w["condition_proxy_video"]["sha256"],j["id"]+" not condition video")
        if j["method"].startswith("vace_"):
            check(w.get("inputs",{}).get("adapter_amendment")=="P7-VACE-01",j["id"]+" effective mask")
            check(w["inputs"]["depth"]["sha256"]==j["depth"]["sha256"],j["id"]+" depth hash")
            check(w["inputs"].get("reference_image")==j["style"],j["id"]+" reference hash")
        if j["method"]=="fun_depth":check(w["inputs"]["depth"]["sha256"]==j["depth"]["sha256"],j["id"]+" true depth hash")
        keys=("evaluation","style_eval","objective","objective_calibrated") if j["difficulty"]=="Medium" else ("evaluation","style_eval")
        for k in keys:
            p=X/"reports"/k/(j["id"]+".json")
            if not p.exists():issues.append("missing "+k+" "+j["id"]);continue
            q=read(p);ok=q.get("status")=="PASS" and q.get("video_sha256")==v["sha256"]
            check(ok,k+" "+j["id"]+" "+str(q.get("status"))+" hash match="+str(q.get("video_sha256")==v["sha256"]));coverage[k]+=int(ok)
    launches=[read(p) for p in (X/"reports/launches").glob("*.json")]
    owned_cards=set();checks=0
    for r in launches:
        card=r.get("card")
        if card is None:continue
        owned_cards.add(card);check(card!=6,"GPU 6 was admitted")
        check(card in [g["index"] for g in idle(r["preflight"])],r["name"]+" strict 0 occupancy preflight");checks+=1
    own=[]
    for p in snap["compute_apps"]:
        try:
            if Path(f"/proc/{p['pid']}/cwd").resolve()==X or str(X).encode() in Path(f"/proc/{p['pid']}/cmdline").read_bytes():own.append(p)
        except OSError:pass
    check(not own,"stage GPU leak")
    qwen=[read(p) for p in (X/"reports/qwen_services").glob("*.json")]
    for r in qwen:
        check(not r.get("remaining_own_compute") and not r.get("port_listening",True),"Qwen service cleanup "+str(r["gpu_id"]))
    m=read(X/"configs/p7_manifest.json");p65=D/"experiments/20261202-p6_5-qwen-ir-v3_1"
    check(sha(p65/"reports/p6_5_summary.json")==m["p65_summary_sha256"],"frozen P6.5 summary changed")
    check(sha(p65/"configs/p6_manifest.json")==m["p65_manifest_sha256"],"frozen P6.5 manifest changed")
    repos={}
    for name in ("CodeVideoModel","EdenLive","MiniMax-H3"):
        p=D/"repos"/name
        if p.exists():
            try:repos[name]={"head":subprocess.check_output(["git","-C",str(p),"rev-parse","HEAD"],text=True).strip(),"status":subprocess.check_output(["git","-C",str(p),"status","--porcelain"],text=True).splitlines()}
            except Exception as e:repos[name]={"error":str(e)}
    r={"status":"PASS" if not issues else "PARTIAL","at":now(),"issues":issues,"coverage":dict(coverage),"expected":{"videos":40,"evaluation":40,"style_eval":40,"objective":20,"objective_calibrated":20},"strict_preflight_checks":checks,"used_physical_cards":sorted(owned_cards),"permanent_excluded_gpu":6,"remaining_own_compute":own,"qwen_services":[{"gpu":r["gpu_id"],"status":r["status"],"port_listening":r.get("port_listening"),"remaining_own_compute":r.get("remaining_own_compute")} for r in qwen],"live_gpu_snapshot":snap,"upstream_git_status":repos}
    write(X/"reports/p7_final_verification.json",r);print(r)
    return int(bool(issues))
if __name__=="__main__":raise SystemExit(main())
