from common import *
import argparse,sys
def main():
    p=argparse.ArgumentParser();p.add_argument("--follow",action="store_true");a=p.parse_args()
    out=X/"reports/finalization.json";record={"status":"WAITING","started_at":now(),"steps":[]};write(out,record)
    def run(name,cmd):
        t=time.perf_counter();print(now(),"finalize",name,flush=True)
        f=X/"logs"/f"final_{name}.log"
        with f.open("w") as log:
            r=subprocess.run(cmd,cwd=X,stdout=log,stderr=subprocess.STDOUT,env={**os.environ,"CUDA_VISIBLE_DEVICES":"","PYTHONDONTWRITEBYTECODE":"1","MPLCONFIGDIR":str(X/"artifacts/cache/matplotlib")})
        v={"step":name,"returncode":r.returncode,"seconds":time.perf_counter()-t,"log":str(f)}
        record["steps"].append(v);write(out,record)
        print(now(),v,flush=True)
        if r.returncode:raise RuntimeError(f"{name} failed; see {f}")
    try:
        while True:
            f=X/"reports/gpu_controller.json";c=read(f)
            if c["status"]!="RUNNING":break
            if not a.follow:raise RuntimeError("GPU controller not yet terminal")
            time.sleep(20)
        if c["status"]!="PASS":raise RuntimeError("GPU controller ended "+c["status"])
        record["status"]="RUNNING";write(out,record)
        # Existing independently persisted CPU followers should normally have finished.
        for _ in range(30):
            ev=read(X/"reports/evaluation_audit.json") if (X/"reports/evaluation_audit.json").exists() else {}
            ob=read(X/"reports/objective_progress.json") if (X/"reports/objective_progress.json").exists() else {}
            if ev.get("status")!="RUNNING" and ob.get("candidate_count")==18:break
            time.sleep(10)
        if ob.get("source_count")!=9 or ob.get("candidate_count")!=18:
            run("objective",[sys.executable,str(X/"scripts/pixel_objective.py")])
        if ev.get("status")!="PASS":
            run("eval_replay",["bash",str(X/"scripts/p2_env.sh"),"cvm","python",str(X/"scripts/verify_evaluation.py")])
        run("artifacts",["bash",str(X/"scripts/p2_env.sh"),"cvm","python",str(X/"scripts/audit_artifacts.py"),"--release"])
        run("report",[sys.executable,str(X/"scripts/build_report.py")])
        z=read(X/"reports/p2_e1_summary.json")
        assert z["status"]=="PASS",z["completion"]
        run("figures",[sys.executable,str(X/"scripts/plot_curves.py")])
        paths=[X/"reports"/a for a in ("p2_e1_summary.json","p2_e1_report.md","a_render_stats.csv","a_quality_curves.csv","a_mean_quality_curves.csv","a_style_only_comparison.csv","b_spatial_curve.csv","b_temporal_curve.csv","all_candidates.csv","artifact_audit.json","evaluation_audit.json","a_quality_curves.png","a_render_tradeoff.png","b_bandwidth_curves.png","a_quality_curves.pdf","a_render_tradeoff.pdf","b_bandwidth_curves.pdf")]
        assert all(p.is_file() and p.stat().st_size>0 for p in paths)
        record.update(status="PASS",completion=z["completion"],deliverables=[{"path":str(f),"bytes":f.stat().st_size,"sha256":sha(f)} for f in paths])
    except BaseException as e:
        record["status"]="FAIL";record["error"]=record_error(e);print(record["error"]["traceback"],flush=True)
    finally:
        record["finished_at"]=now();write(out,record)
    return int(record["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
