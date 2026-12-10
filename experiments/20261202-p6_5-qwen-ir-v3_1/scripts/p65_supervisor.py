"""P6.5 isolated handoff. No writes/signals to predecessor. GPU 6 never admitted."""
from common import *
from p6_supervisor import Supervisor,maybe
from gpu_helpers import snapshot,idle
from freeze_p65 import inherit
import signal,fcntl
OLD=X.parent/"20261201-p6-qwen-ir-v3";R=X/"reports"
def predecessor_processes():
    rows=[]
    for raw in subprocess.check_output(["ps","-u",str(os.getuid()),"-o","pid="],text=True).split():
        pid=int(raw)
        try:
            st=(Path(f"/proc/{pid}/stat")).read_text()
            if st.split(") ",1)[1][0]=="Z":continue
            cwd=Path(os.readlink(f"/proc/{pid}/cwd"))
            cmd=Path(f"/proc/{pid}/cmdline").read_bytes().decode(errors="replace").split("\0")
            # The scheduler/driver/vLLM all run under the old stage cwd or invoke
            # one of its own scripts. Only inspect the current account's jobs.
            if cwd==OLD or OLD in cwd.parents or any(arg.startswith(str(OLD)+"/scripts/") for arg in cmd):
                rows.append({"pid":pid,"cwd":str(cwd),"program":Path(cmd[0]).name if cmd else ""})
        except (OSError,IndexError):continue
    return rows
def old_status():
    p=OLD/"reports";s=maybe(p/"supervisor.json");done=maybe(p/"phase1_done.json");clean=maybe(p/"cleanup.json")
    return {"state":s.get("status"),"at":s.get("at"),"logical_receipts":len(list((p/"coding").glob("p6__*.json"))),"phase1_done":done,"cleanup":clean}
def handoff_check(st,procs,own_gpu):
    done=st.get("phase1_done",{});clean=st.get("cleanup",{})
    return (st["logical_receipts"]==144 and done.get("status")=="PASS" and done.get("rows")==144
            and st["state"] in ("PHASE2_HELD","COMPLETE","PARTIAL") and clean.get("status")=="PASS"
            and bool(clean.get("at") and done.get("at") and clean["at"]>=done["at"])
            and not clean.get("remaining_own_gpu") and not procs and not own_gpu)
def gpu_owned_by_old(s):
    out=[]
    for a in s["compute_apps"]:
        try:
            cwd=Path(os.readlink(f"/proc/{a['pid']}/cwd"));cmd=Path(f"/proc/{a['pid']}/cmdline").read_bytes().decode(errors="replace")
            if cwd==OLD or OLD in cwd.parents or str(OLD)+"/scripts/" in cmd:out.append(a)
        except OSError:pass
    return out
class P65(Supervisor):
    def report(self,status,detail=None,force=False):
        self.state=status;s=snapshot()
        rec={"status":status,"at":now(),"detail":detail,"predecessor":old_status(),"idle_cards":[g["index"] for g in idle(s)],"excluded_cards":[6],"gpu_snapshot":s,
             "children":[{"name":k,"pid":v["p"].pid,"card":v.get("card"),"kind":v["kind"]} for k,v in self.children.items()]}
        write(R/"supervisor.json",rec)
        if force or time.monotonic()-self.last_report>120:
            self.last_report=time.monotonic()
            subprocess.run(["python3",str(X/"scripts/build_p6_report.py")],cwd=X,env={**os.environ,"CUDA_VISIBLE_DEVICES":""},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    def launch(self,name,cmd,kind="cpu",card=None,root=X):
        assert card!=6,"GPU6 permanently excluded"
        assert Path(root).resolve()==X,"no predecessor writes or processes"
        return super().launch(name,cmd,kind,card,root)
    def wait_predecessor(self):
        while True:
            self.check_stop()
            st=old_status()
            if st["logical_receipts"]==144 and st["phase1_done"].get("status")=="PASS":
                procs=predecessor_processes();s=snapshot();own=gpu_owned_by_old(s)
                if handoff_check(st,procs,own):
                    # Verify exact logical IDs and terminal status, not a count alone.
                    m=read(OLD/"configs/p6_manifest.json")
                    expected={f"p6__{a}__{r['id']}.json" for a in m["protocol"]["arms"] for r in m["rows"]}
                    files={p.name for p in (OLD/"reports/coding").glob("p6__*.json")}
                    assert files==expected and all(read(OLD/"reports/coding"/f)["status"] in ("PASS","FAIL","BLOCKED") for f in files)
                    receipt={"status":"PASS","at":now(),"predecessor":st,"remaining_predecessor_processes":procs,"remaining_predecessor_gpu":own,"eligible_idle_cards":[g["index"] for g in idle(s)],"excluded":[6]}
                    write(R/"handoff.json",receipt);self.event("predecessor_handoff",logical_receipts=144,idle_cards=receipt["eligible_idle_cards"])
                    inherit();return
                detail={"waiting_for":"natural exit and post-phase1 cleanup","predecessor_processes":procs,"predecessor_gpu":own}
            else:detail={"waiting_for":"144/144 plus phase1_done","logical_receipts":st["logical_receipts"]}
            if time.monotonic()-self.last_wait>15:
                self.report("WAIT_P6_HANDOFF",detail);self.last_wait=time.monotonic()
            time.sleep(2)
    def main(self):
        ready=read(R/"cpu_ready.json");assert ready["status"]=="PASS"
        for f,h in ready["source_hashes"].items():assert sha(X/f)==h,"frozen P6.5 source changed: "+f
        orig=read(R/"predecessor_frozen_protocol.json");assert all(sha(OLD/f)==h for f,h in orig["source_hashes"].items())
        self.wait_predecessor()
        self.phase1()
        rc=subprocess.run(["bash",str(X/"scripts/p4_env.sh"),"cvm","python",str(X/"scripts/prepare_phase2.py")],cwd=X,env={**os.environ,"CUDA_VISIBLE_DEVICES":""}).returncode
        if rc==2:self.report("PHASE2_HELD",maybe(R/"phase2_gate.json"),True);return
        if rc!=0:raise RuntimeError("Phase2 preparation failed")
        self.generation();self.evaluate()
        from verify_phase2 import verify
        z=verify()
        for attempt in range(2):
            if not(z["missing_vlm"] or z["missing_objective"] or z["missing_calibrated"]):break
            if z["missing_vlm"]:(R/"vlm_done.json").unlink(missing_ok=True)
            if z["missing_objective"] or z["missing_calibrated"]:(R/"objective_done.json").unlink(missing_ok=True)
            self.evaluate();z=verify()
        self.report("COMPLETE" if z["status"]=="PASS" else "PARTIAL",z,True)
def main():
    lock=(X/"logs/supervisor.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    (X/"logs/supervisor.pid").write_text(str(os.getpid()))
    s=P65()
    def stop(*args):raise KeyboardInterrupt("signal")
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGHUP,stop)
    try:s.main()
    except KeyboardInterrupt as e:s.report("STOPPED",str(e),True)
    except Exception as e:s.event("supervisor_error",error=err(e));s.report("ERROR",str(e),True)
    finally:
        s.cleanup()
        subprocess.run(["bash",str(X/"scripts/p4_env.sh"),"cvm","python",str(X/"scripts/build_p6_report.py"),"--figures"],cwd=X,env={**os.environ,"CUDA_VISIBLE_DEVICES":""},check=False)
if __name__=="__main__":main()
