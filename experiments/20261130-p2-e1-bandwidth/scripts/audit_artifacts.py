from common import *
from p2_jobs import specs,current
from gpu_helpers import snapshot,idle,ours
from cvm import check_video
import argparse,math,socket
P1=D/"experiments/20261130-p1-baseline"
def safe_read(p):return read(p) if p.exists() else None
def check_src():
    cfg=read(X/"configs/case_inputs.json");pr=read(X/"configs/protocol.json")
    assert sha(P1/"reports/p1_summary.json")==pr["p1_summary_sha256"]
    assert sha(P1/"reports/p1_5_8step_vs_20step.json")==pr["p15_summary_sha256"]
    assert sha(P1/"scripts/eval_local.py")==pr["p1_eval_script_sha256"]
    repos={}
    for r,h in pr["source_repos"].items():
        path=D/"repos"/r
        env={**os.environ,"GIT_OPTIONAL_LOCKS":"0"}
        commit=subprocess.check_output(["git","-C",str(path),"rev-parse","HEAD"],text=True,env=env).strip()
        status=subprocess.check_output(["git","-C",str(path),"status","--porcelain","--untracked-files=normal"],text=True,env=env).strip()
        assert commit==h and not status,(r,commit,status)
        repos[r]={"commit":commit,"git_status":status,"status":"PASS"}
    cases=[]
    stats={r["case"]:r for r in read(P1/"reports/cvb_code_stats.json")["cases"]}
    for case,c in cfg.items():
        for k in ("official_proxy","h3_proxy","reference","prompt","style_only"):
            if k=="style_only" and k not in c:continue
            f=c[k];assert sha(f["path"])==f["sha256"],(case,k)
        source=DATA/"Programs"/case;scene=X/"artifacts/scenes/A"/case
        files={z["path"]:z["sha256"] for z in stats[case]["files"]}
        # The original source manifest includes all case source files. Staged copy is byte-identical.
        for filename,h in files.items():
            assert sha(source/filename)==h==sha(scene/"case"/filename),(case,filename)
        assert {str(p.relative_to(source)) for p in source.rglob("*") if p.is_file()}=={str(p.relative_to(scene/"case")) for p in (scene/"case").rglob("*") if p.is_file()}
        for p in source.rglob("*"):
            if p.is_file():assert sha(p)==sha(scene/"case"/p.relative_to(source)),p
        for p in (DATA/"Programs/shared").rglob("*"):
            if p.is_file():assert sha(p)==sha(scene/"vendor"/p.relative_to(DATA/"Programs/shared")),p
        cases.append({"case":case,"verified_source_files":len(files),"verified_canonical_proxy_sha256":c["official_proxy"]["sha256"],"reference_sha256":c["reference"]["sha256"],"prompt_sha256":c["prompt"]["sha256"],"style_only_sha256":c.get("style_only",{}).get("sha256")})
    return {"status":"PASS","repos":repos,"cases":cases,"p1_p15_frozen_receipts":"PASS"}
def video_match(path,v):
    assert Path(path).is_file(),path
    z=probe(path)
    assert all(z[k]==v[k] for k in z if k!="path"),(path,z,v)
    return z
def check_render(p,kind,case,level=None):
    r=read(p);assert r["status"]=="PASS" and r["check_video"]=="PASS"
    v=video_match(r["video"]["path"],r["video"])
    check_video(Path(v["path"]))
    assert r["restore_pose_pass_frames"]==124
    folder=p.parent
    poses=read(folder/"pose_camera.json");stats=read(folder/"frame_stats.json")
    assert len(poses)==len(stats)==124 and [s["frame"] for s in stats]==list(range(124))
    assert all(s["restore_pose_ok"] for s in stats)
    if kind=="A":
        l0=folder.parent/"L0/pose_camera.json"
        assert poses==read(l0)
        if level:
            assert all(s["after"]["geometry_triangles"]<=s["before"]["geometry_triangles"] for s in stats) or level==3
        if level==3:
            assert all(s["box_meshes"]==s["after"]["mesh_objects"] for s in stats)
            assert all(s["after"]["geometry_triangles"]==12*s["after"]["mesh_instances"] for s in stats)
    else:
        targets=read(folder/"target_trajectory.json")
        c=read(X/"artifacts/scenes/B"/case/"case/config.json")
        assert len(targets)==124 and all(z["diameter_px"]==c["diameter_px"] for z in targets)
        event=[z["frame"] for z in targets if z["event"]]
        assert event==list(range(c["event_start_frame"],c["event_start_frame"]+c["event_frames"]))
        assert not targets[0]["partially_or_fully_visible"] and not targets[-1]["partially_or_fully_visible"]
        assert sha(X/"artifacts/scenes/B"/case/"case/scene.js")==sha(X/"scripts/synthetic_scene.js")
        assert all(z["camera_hash"]==poses[0]["camera_hash"] for z in poses)
    return {"case":case,"kind":kind,"level":level,"status":"PASS","video":v,"pose_camera_sha256":sha(folder/"pose_camera.json"),"frame_stats_sha256":sha(folder/"frame_stats.json"),"receipt":str(p)}
def check_run(j,r,reused):
    w=r["worker"];video=video_match(w["video"]["path"],w["video"])
    assert w["status"]=="PASS"
    assert sha(j["eval_inputs"]["prompt"])==sha(j["prompt"])
    if j["experiment"] in ("A","A_style"):
        c=read(X/"configs/case_inputs.json")[j["case"]]
        assert sha(j["eval_inputs"]["proxy"])==c["official_proxy"]["sha256"]
        assert sha(j["eval_inputs"]["reference"])==c["reference"]["sha256"]
        assert sha(j["generation_reference"])==c["style_only" if j["style_shuffle"] else "reference"]["sha256"]
    else:
        assert sha(j["eval_inputs"]["proxy"])==sha(j["proxy"])
        assert Path(j["generation_reference"])==X/"artifacts/proxies/B/reference.png"
    if not reused:
        assert r["status"]=="PASS" and r["returncode"]==0 and r["gpu_count"]==w["gpu_count"]==1
        assert w["seed"]==j["seed"]==42
        assert r["gpu_ids"][0] in [g["index"] for g in idle(r["preflight"])]
        assert not r["foreign_process_conflicts"] and not r["own_gpu_processes_remaining"]
        assert w["input_hashes"]=={k:sha(j[v]) for k,v in (("proxy","proxy"),("reference","generation_reference"),("prompt","prompt"))}
    else:
        assert r["status"]=="REUSED_PASS" and sha(j["output"])==video["sha256"]
        old=read(r["source_p1_receipt"])
        assert old["status"]=="PASS" and old["worker"]["video"]["sha256"]==video["sha256"]
    if j["type"]=="h3":
        check_video(Path(video["path"]),audio=True)
        assert (video["width"],video["height"],video["fps"],video["frames"])==(960,544,24,124)
        if not reused:
            tr=w["step_trace"];assert len(tr)==20 and [t["step"] for t in tr]==list(range(1,21))
            assert all(t["condition"]==("full" if i<j["keep"] else "base") for i,t in enumerate(tr))
            assert w["text_device"]==w["generation_device"]=="cuda:0"
            assert len(w["scheduler"]["video_sigmas"])==21
    else:
        i=w["input_metadata"]["input"]
        assert (video["width"],video["height"],video["fps"],video["frames"],video["audio_streams"])==(1280,704,24,121,0)
        assert (i["width"],i["height"],i["fps"],i["num_frames"])==(1280,704,24,121)
        assert len(i["source_frame_indices"])==121
        if not reused:
            assert w["steps"]==4 and w["upstream_config_sha256"]==sha(D/"repos/EdenLive/edenlive/configs/wan22_5b_720p_few_step.yaml")
            import yaml
            y=yaml.safe_load(Path(w["config"]).read_text());assert y["inference"]["num_inference_steps"]==4 and y["inference"]["seed"]==42
            assert y["inference"]["use_image_condition"]
    return {"id":j["id"],"status":"PASS","reused":reused,"video":video,"gpu_count":r["gpu_count"],"generation_proxy_sha256":sha(j["proxy"]),"generation_reference_sha256":sha(j["generation_reference"]),"evaluation_proxy_sha256":sha(j["eval_inputs"]["proxy"]),"evaluation_reference_sha256":sha(j["eval_inputs"]["reference"]),"prompt_sha256":sha(j["prompt"])}
def release_audit():
    c=read(X/"reports/gpu_controller.json");qrows=[read(p) for p in sorted((X/"reports").glob("qwen_server_attempt*.json"))]
    s=snapshot();groups=set();born=set()
    for e in c["events"]:
        if e["event"] in ("generation_launch","qwen_launch"):groups.add(e["pid"]);born.add(e["pid"])
    for q in qrows:
        if q.get("server_pid"):groups.add(q["server_pid"]);born.add(q["server_pid"])
    known_gpu_procs=[p for p in s["compute_apps"] if p["pid"] in born or any(ours(p["pid"],g) for g in groups)]
    # Catch post-reparented experiment-owned children as well using an exact P2-path match.
    experiment_gpu_procs=[]
    for a in s["compute_apps"]:
        pid=a["pid"]
        try:
            proc=Path(f"/proc/{pid}");cmd=(proc/"cmdline").read_bytes().replace(b"\0",b" ").decode(errors="replace");cwd=Path(os.readlink(proc/"cwd"))
            if str(X) in cmd or cwd==X or X in cwd.parents:experiment_gpu_procs.append(a)
        except (FileNotFoundError,ProcessLookupError,PermissionError):pass
    ports=[]
    for q in qrows:
        with socket.socket() as sock:
            sock.settimeout(1);active=sock.connect_ex(("127.0.0.1",q["port"]))==0
        ports.append({"port":q["port"],"listening":active,"attempt":q["attempt"]})
    still_live=[]
    for pid in born:
        p=Path(f"/proc/{pid}/cmdline")
        try:
            cmd=p.read_bytes().replace(b"\0",b" ").decode(errors="replace")
            if str(X) in cmd or "p2_env.sh" in cmd or "p2_qwen_worker" in cmd:still_live.append(pid)
        except (FileNotFoundError,PermissionError,ProcessLookupError):pass
    status="PASS" if c["status"]=="PASS" and all(q.get("status") in ("PASS","PARTIAL","FAIL") and q.get("finished_at") and not q.get("own_gpu_processes_remaining") for q in qrows) and qrows and qrows[-1]["status"]=="PASS" and not ports==[] and not any(x["listening"] for x in ports) and not known_gpu_procs and not experiment_gpu_procs and not still_live else "PENDING" if c["status"]=="RUNNING" else "FAIL"
    return {"status":status,"controller_status":c["status"],"gpu_snapshot":s,"known_own_compute_apps":known_gpu_procs,"experiment_path_compute_apps":experiment_gpu_procs,"live_experiment_pids":still_live,"qwen_ports":ports,"qwen_attempts":[{k:q.get(k) for k in ("attempt","status","gpu_ids","worker_concurrency","finished_at","peak_vram_mib_sampled","foreign_process_conflicts","own_gpu_processes_remaining")} for q in qrows]}
def main():
    p=argparse.ArgumentParser();p.add_argument("--release",action="store_true");a=p.parse_args()
    out={"at":now(),"status":"RUNNING","source":None,"renders":[],"runs":[],"errors":[],"pending":[]}
    try:out["source"]=check_src()
    except Exception as e:out["errors"].append({"scope":"source integrity","error":record_error(e)})
    for c in CASES:
        for level in range(4):
            f=X/"artifacts/proxies/A"/c/f"L{level}/render.json"
            if not f.exists() or read(f).get("status")!="PASS":out["pending"].append(str(f));continue
            try:out["renders"].append(check_render(f,"A",c,level))
            except Exception as e:out["errors"].append({"scope":str(f),"error":record_error(e)})
    for v in read(X/"configs/synthetic_cases.json"):
        c=v["case"];f=X/"artifacts/proxies/B"/c/"render.json"
        if not f.exists() or read(f).get("status")!="PASS":out["pending"].append(str(f));continue
        try:out["renders"].append(check_render(f,"B",c))
        except Exception as e:out["errors"].append({"scope":str(f),"error":record_error(e)})
    if sum(r["kind"]=="B" for r in out["renders"])==9:
        try:
            all_targets=[read(X/"artifacts/proxies/B"/v["case"]/"target_trajectory.json") for v in read(X/"configs/synthetic_cases.json")]
            for trajectory in all_targets:
                assert all(abs(a["center_x"]-b["center_x"])<1e-8 and abs(a["center_y"]-b["center_y"])<1e-8 for a,b in zip(trajectory,all_targets[0])),"B projected path drift across parameter bins"
            out["synthetic_projected_path_match"]="PASS"
        except Exception as e:out["errors"].append({"scope":"B shared projected trajectory","error":record_error(e)})
    for j,r,re in [(j,j,True) for j in read(X/"reports/reused.json")]+[(j,current(j),False) for j in specs()]:
        if r["status"] not in {"PASS","REUSED_PASS"}:out["pending"].append(j["id"]+":"+r["status"]);continue
        try:out["runs"].append(check_run(j,r,re))
        except Exception as e:out["errors"].append({"scope":j["id"],"error":record_error(e)})
        print(now(),j["id"],out["runs"][-1]["status"] if out["runs"] and out["runs"][-1]["id"]==j["id"] else "FAIL",flush=True)
    if a.release:
        try:out["gpu_release"]=release_audit()
        except Exception as e:out["errors"].append({"scope":"release","error":record_error(e)})
    out["status"]="PASS" if len(out["renders"])==25 and len(out["runs"])==60 and not out["errors"] and (not a.release or out.get("gpu_release",{}).get("status")=="PASS") else "PARTIAL"
    write(X/"reports/artifact_audit.json",out)
    print("artifact audit",out["status"],"renders",len(out["renders"]),"candidates",len(out["runs"]),"errors",[(z["scope"],z["error"]["message"]) for z in out["errors"]],flush=True)
    return int(out["status"]!="PASS")
if __name__=="__main__":raise SystemExit(main())
