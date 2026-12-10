"""User-authorized P6.5 Phase2 continuation, without rewriting Phase1 gate.
This entry point waits for the existing supervisor to finish naturally.
"""
from common import *
from p65_supervisor import P65
from gpu_helpers import idle,snapshot
from p6_supervisor import maybe
import fcntl,signal,shutil,collections
R=X/"reports"
REQ=R/"phase2_override_request.json"
ADMIT=R/"phase2_admission.json"
def project_gpu(s):
    owned=[]
    for a in s["compute_apps"]:
        try:
            c=Path(os.readlink(f"/proc/{a['pid']}/cwd"));cmd=Path(f"/proc/{a['pid']}/cmdline").read_bytes().decode(errors="replace")
            if c==X or X in c.parents or str(X)+"/scripts/" in cmd:owned.append(a)
        except OSError:pass
    return owned
def phase1_status():
    return {k:maybe(R/(k+".json")) for k in ("supervisor","phase1_done","proxy_review_done","phase2_gate","cleanup")}
def gate_admission_ready(q):
    done=q["phase1_done"];rev=q["proxy_review_done"];g=q["phase2_gate"];c=q["cleanup"];s=q["supervisor"]
    return (done.get("status")=="PASS" and done.get("rows")==168 and done.get("proxy_review_done") is True
        and rev.get("status")=="PASS" and g.get("status")=="HELD" and s.get("status")=="PHASE2_HELD"
        and c.get("status")=="PASS" and c.get("at","")>=done.get("at","~") and not c.get("remaining_own_gpu"))
def verify_original(a):
    for f,h in a["phase1_receipt_hashes"].items():
        assert sha(X/f)==h,"sealed Phase1 receipt changed: "+f
    assert sha(R/"phase2_gate.json")==a["original_gate_sha256"]
    assert read(R/"phase2_gate.json")==a["original_gate"]
    freeze=read(R/"frozen_protocol.json")
    for f,h in freeze["source_hashes"].items():assert sha(X/f)==h,"frozen source changed: "+f
def seal_admission(q):
    req=read(REQ);assert req["authorized"] and req["admission"]=="explicit_override_without_gate_mutation"
    m=read(X/"configs/p6_manifest.json");g=q["phase2_gate"]
    expect={f"p6__{arm}__{r['id']}.json" for arm in m["protocol"]["arms"]+m["protocol"].get("supplemental_arms",[]) for r in m["rows"]}
    files={f.name for f in (R/"coding").glob("p6__*.json")}
    assert len(expect)==192 and files==expect
    assert all(read(R/"coding"/f)["status"] in ("PASS","FAIL","BLOCKED") for f in files)
    b4=[read(R/"coding"/f"p6__v3_best4__{r['id']}.json") for r in m["rows"]]
    if ADMIT.exists():
        a=read(ADMIT);verify_original(a);return a
    dst=R/"phase1_sealed";dst.mkdir(exist_ok=True)
    for name in ("phase2_gate.json","phase1_done.json","proxy_review_done.json","supervisor.json","cleanup.json","p6_5_report.md","p6_5_summary.json"):
        src=R/name;assert src.exists(),name
        dest=dst/name
        if dest.exists():assert sha(dest)==sha(src)
        else:shutil.copy2(src,dest)
    immutable=[*sorted((R/"coding").glob("p6__*.json")),*sorted((R/"proxy_review").glob("*.json")),R/"phase1_done.json",R/"proxy_review_done.json",R/"phase2_gate.json",R/"frozen_protocol.json",R/"cpu_ready.json",X/"configs/p6_manifest.json",X/"configs/route_gate_manifest.json"]
    a={"status":"AUTHORIZED_OVERRIDE","admitted":True,"at":now(),"request_sha256":sha(REQ),"original_gate":g,"original_gate_sha256":sha(R/"phase2_gate.json"),"original_gate_status":"HELD","scientific_gate_passed":False,
       "interpretation":"Exploratory user-authorized end-to-end validation; original thresholds and Phase1 results unchanged.",
       "phase1_logical_rows":168,"supplemental_rows":24,"phase1_b4_delivered":sum(r["status"]=="PASS" for r in b4),"phase1_b4_dual_pass":sum(r.get("dual_ruler",{}).get("both_pass") is True for r in b4),"phase1_b4_extended_accepted":sum(r.get("accepted") is True and r["status"]=="PASS" for r in b4),
       "main_jobs":20,"style_jobs":8,"excluded_physical_cards":[6],"phase1_receipt_hashes":{str(f.relative_to(X)):sha(f) for f in immutable},
       "sealed_snapshots":{f.name:sha(f) for f in dst.iterdir() if f.is_file()}}
    verify_original(a);write(ADMIT,a);return a
class Continuation(P65):
    def report(self,status,detail=None,force=False):
        self.state=status;s=snapshot();a=maybe(ADMIT)
        rec={"status":status,"at":now(),"detail":detail,"phase2_override_pid":os.getpid(),"admission":a.get("status"),"scientific_gate_passed":False,"original_gate_status":a.get("original_gate_status"),"original_gate_sha256":a.get("original_gate_sha256"),
             "idle_cards":[g["index"] for g in idle(s)],"excluded_cards":[6],"gpu_snapshot":s,
             "children":[{"name":k,"pid":v["p"].pid,"card":v.get("card"),"kind":v["kind"]} for k,v in self.children.items()]}
        write(R/"supervisor.json",rec)
        if force or time.monotonic()-self.last_report>120:
            self.last_report=time.monotonic()
            # Interim report must not hide original HELD decision.
            self.build_report(figures=False)
    def build_report(self,figures=False):
        script="p65_phase2_report.py" if (X/"scripts/p65_phase2_report.py").exists() else "build_p6_report.py"
        cmd=["bash",str(X/"scripts/p4_env.sh"),"cvm","python",str(X/"scripts"/script)]+(["--figures"] if figures else [])
        with (X/"logs/phase2_report_build.log").open("a") as f:
            return subprocess.run(cmd,cwd=X,env={**os.environ,"CUDA_VISIBLE_DEVICES":""},stdout=f,stderr=subprocess.STDOUT,check=False).returncode
    def run_phase2(self):
        a=read(ADMIT);verify_original(a)
        subprocess.run(["bash",str(X/"scripts/p4_env.sh"),"cvm","python",str(X/"scripts/prepare_phase2_override.py")],cwd=X,env={**os.environ,"CUDA_VISIBLE_DEVICES":""},check=True)
        verify_original(a);self.report("PHASE2_OVERRIDE_ADMITTED",{"planned":28})
        self.generation();self.evaluate()
        from verify_phase2 import verify
        z=verify()
        for _ in range(2):
            if not (z["missing_vlm"] or z["missing_objective"] or z["missing_calibrated"]):break
            if z["missing_vlm"]:(R/"vlm_done.json").unlink(missing_ok=True)
            if z["missing_objective"] or z["missing_calibrated"]:(R/"objective_done.json").unlink(missing_ok=True)
            self.evaluate();z=verify()
        verify_original(a)
        return z
def wait_lock(lock):
    while True:
        if (R/"STOP").exists():raise KeyboardInterrupt("STOP marker")
        q=phase1_status()
        # Don't acquire the shared lock until the old controller naturally
        # seals the original HELD result and cleans up its GPU processes.
        ready=gate_admission_ready(q)
        if ADMIT.exists():ready=True # restart of this same admitted continuation
        if ready:
            try:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:pass
            else:
                if ADMIT.exists():return read(ADMIT)
                q=phase1_status()
                if gate_admission_ready(q) and not project_gpu(snapshot()):
                    return seal_admission(q)
                fcntl.flock(lock,fcntl.LOCK_UN)
        # If the original gate unexpectedly passed, do not duplicate its run.
        if q["phase2_gate"].get("status")=="PASS":
            write(R/"phase2_override_queue.json",{"status":"NOT_NEEDED_GATE_PASSED","at":now()})
            return None
        write(R/"phase2_override_queue.json",{"status":"WAIT_PHASE1_NATURAL_EXIT","at":now(),"phase1_logical_receipt_files":len(list((R/"coding").glob("p6__*.json"))),"phase1_done":q["phase1_done"].get("status"),"review_done":q["proxy_review_done"].get("status"),"original_gate":q["phase2_gate"].get("status"),"old_supervisor":q["supervisor"].get("status")})
        time.sleep(2)
def main():
    # Separate queue lock, then share the original supervisor lock only at handoff.
    queue=(X/"logs/phase2_override.lock").open("a");fcntl.flock(queue,fcntl.LOCK_EX|fcntl.LOCK_NB)
    (X/"logs/phase2_override.pid").write_text(str(os.getpid()))
    lock=(X/"logs/supervisor.lock").open("a");s=None;z=None;status="ERROR"
    def stop(*args):raise KeyboardInterrupt("signal")
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGHUP,stop)
    try:
        a=wait_lock(lock)
        if a is None:return
        (X/"logs/phase2_override.pid").write_text(str(os.getpid()))
        write(R/"phase2_override_queue.json",{"status":"ADMITTED","at":now(),"pid":os.getpid(),"original_gate":"HELD"})
        s=Continuation();s.event("phase2_override_admitted",original_gate="HELD",gate_sha256=a["original_gate_sha256"])
        z=s.run_phase2();status="COMPLETE" if z["status"]=="PASS" and z["planned"]==z["delivered"]==28 else "PARTIAL"
    except KeyboardInterrupt as e:
        status="STOPPED";z={"error":str(e)}
    except Exception as e:
        z={"error":err(e)}
        print(json.dumps(z,ensure_ascii=False),flush=True)
        if s:s.event("phase2_override_error",error=z["error"])
        else:write(R/"phase2_override_queue.json",{"status":"ERROR","at":now(),**z})
    finally:
        # Never run cleanup while the original Phase1 supervisor owns GPUs.
        if s:
            s.cleanup();verify_original(read(ADMIT))
            cleanup=read(R/"cleanup.json")
            if cleanup["status"]!="PASS":status="PARTIAL"
            s.report(status,{"verification":z,"cleanup":cleanup["status"]},True)
            rc=s.build_report(figures=True)
            if rc!=0:status="PARTIAL";s.report(status,{"verification":z,"report_exit":rc,"cleanup":cleanup["status"]})
            receipt={"status":status,"at":now(),"verification":z,"cleanup":cleanup["status"],"phase1_preserved":True,"original_gate_sha256":sha(R/"phase2_gate.json"),"report_exit":rc}
            write(R/"phase2_override_finished.json",receipt)
if __name__=="__main__":main()
