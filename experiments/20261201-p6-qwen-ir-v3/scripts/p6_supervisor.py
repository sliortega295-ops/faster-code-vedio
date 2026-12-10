"""Durable P5-priority/P6 scheduler. Only launches on two fresh strictly-idle snapshots.
Never signals an unrelated PID or modifies frozen generations. Interrupt => owned cleanup.
"""
from common import *
from gpu_helpers import snapshot,idle,stop_child,ours
from sensitivity import p5_tail
import signal,fcntl,collections,sys
P5=X.parent/"20261201-p5-video-first-holdout";R=X/"reports"
def maybe(p):
    try:return read(p)
    except (OSError,ValueError):return {}
def live_scripts(root,script):
    out=[]
    # Only inspect the current account's processes and matching working directory.
    for raw in subprocess.check_output(["ps","-u",str(os.getuid()),"-o","pid="],text=True).split():
        p=int(raw)
        try:
            if Path(f"/proc/{p}/stat").read_text().split(") ",1)[1][0]=="Z":continue
            cwd=Path(os.readlink(f"/proc/{p}/cwd"));cmd=Path(f"/proc/{p}/cmdline").read_bytes().decode(errors="replace")
            if cwd==root and any(q==script or q.endswith("/"+script) or q=="scripts/"+script for q in cmd.split("\0")):out.append(p)
        except (OSError,IndexError):continue
    return out
def owns(pid,rootpid):
    try:
        if os.getpgid(pid)==rootpid:return True
    except OSError:return False
    for _ in range(32):
        if pid==rootpid:return True
        try:pid=int(next(l.split()[1] for l in Path(f"/proc/{pid}/status").read_text().splitlines() if l.startswith("PPid:")))
        except (OSError,StopIteration,ValueError):return False
        if pid<=1:return False
    return False
class Supervisor:
    def __init__(self):
        self.children={};self.log=X/"logs/supervisor_events.jsonl";self.state="WAIT_P5";self.last_report=0.;self.last_wait=0.;self.seq=0
    def event(self,kind,**kw):
        z={"at":now(),"event":kind,**kw}
        with self.log.open("a") as f:f.write(json.dumps(z,ensure_ascii=False)+"\n")
        print(z,flush=True)
    def report(self,status,detail=None,force=False):
        self.state=status
        s=snapshot();p5=maybe(P5/"reports/controller.json")
        rec={"status":status,"at":now(),"detail":detail,"p5_counts":p5.get("counts"),"p5_controller_at":p5.get("at"),"idle_cards":[x["index"] for x in idle(s)],"gpu_snapshot":s,
             "children":[{"name":k,"pid":v["p"].pid,"card":v.get("card"),"kind":v["kind"]} for k,v in self.children.items()]}
        write(R/"supervisor.json",rec)
        if force or time.monotonic()-self.last_report>120:
            self.last_report=time.monotonic()
            subprocess.run(["python3",str(X/"scripts/build_p6_report.py")],cwd=X,env={**os.environ,"CUDA_VISIBLE_DEVICES":""},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    def available(self):
        a=snapshot();time.sleep(.6);b=snapshot()
        keep={r["uuid"] for r in idle(a)}
        active={v.get("card") for v in self.children.values() if v["p"].poll() is None}
        return [r for r in idle(b) if r["uuid"] in keep and r["index"] not in active]
    def launch(self,name,cmd,kind="cpu",card=None,root=X):
        assert name not in self.children
        env={**os.environ,"CUDA_VISIBLE_DEVICES":"","CUDA_DEVICE_ORDER":"PCI_BUS_ID","PYTHONUNBUFFERED":"1"}
        if card is not None:
            avail=self.available();g=next((v for v in avail if v["index"]==card),None)
            if g is None:return False
            env["CUDA_VISIBLE_DEVICES"]=str(card)
        pth=X/"logs"/(name+".log");pth.parent.mkdir(exist_ok=True,parents=True)
        with pth.open("a") as f:p=subprocess.Popen(cmd,cwd=root,env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        self.children[name]={"p":p,"kind":kind,"card":card,"root":str(root),"uuid":g["uuid"] if card is not None else None,"command":cmd}
        self.event("launch",name=name,pid=p.pid,card=card,worker_kind=kind)
        return True
    def tick(self):
        snap=snapshot()
        for name,c in list(self.children.items()):
            p=c["p"]
            if p.poll() is None and c.get("card") is not None and c["kind"]!="qwen":
                apps=[a for a in snap["compute_apps"] if a["uuid"]==c["uuid"]]
                foreign=[a for a in apps if not owns(a["pid"],p.pid)]
                if foreign:
                    self.event("foreign_collision_yield",name=name,card=c["card"],foreign=foreign);stop_child(p)
            if p.poll() is not None:
                self.event("exit",name=name,code=p.returncode);del self.children[name]
    def has(self,kind):return any(v["kind"]==kind for v in self.children.values())
    def run_cpu(self,name,script,env=None,args=(),root=X):
        if name in self.children:return
        cmd=["python3",str(root/"scripts"/script),*args] if env is None else ["bash",str(root/"scripts/p4_env.sh"),env,"python",str(root/"scripts"/script),*args]
        self.launch(name,cmd,kind="cpu",root=root)
    def ensure_p5(self):
        """Leave the user's active controllers alone. Restart only absent own CPU coordinators."""
        if not (P5/"reports/generation_done.json").exists():
            if not live_scripts(P5,"p5_controller.py") and "p5_controller_recovery" not in self.children:
                self.run_cpu("p5_controller_recovery","p5_controller.py","cvm",root=P5)
            if not live_scripts(P5,"vlm_follow.py") and not (P5/"reports/vlm_done.json").exists() and "p5_vlm_recovery" not in self.children:
                self.run_cpu("p5_vlm_recovery","vlm_follow.py","cvm",["--gate-workers","6","--final-workers","12"],root=P5)
            if not live_scripts(P5,"objective_resource_watch.py") and not (P5/"reports/objective_watch_done.json").exists() and "p5_objective_watch_recovery" not in self.children:
                self.run_cpu("p5_objective_watch_recovery","objective_resource_watch.py",root=P5)
        if not (P5/"reports/finish_supervisor.json").exists() and not (P5/"reports/qwen_router_shutdown.json").exists() and not live_scripts(P5,"qwen_router.py") and "p5_router_recovery" not in self.children:
            self.run_cpu("p5_router_recovery","qwen_router.py",root=P5)
        if not (P5/"reports/finish_supervisor.json").exists() and not live_scripts(P5,"finish_p5.py") and "p5_finish_recovery" not in self.children:
            self.run_cpu("p5_finish_recovery","finish_p5.py",root=P5)
    def router(self):
        if "qwen_router" in self.children:return
        (R/"qwen_router_shutdown.json").unlink(missing_ok=True)
        self.launch("qwen_router",["python3",str(X/"scripts/qwen_router.py")],kind="router")
    def qwen_fill(self,cap=8):
        self.router();self.tick();cs=[v for v in self.children.values() if v["kind"]=="qwen"]
        for g in self.available()[:max(0,cap-len(cs))]:
            n=f"qwen_p6_{g['index']}_{time.time_ns()}";self.launch(n,["bash",str(X/"scripts/p4_env.sh"),"cvm","python",str(X/"scripts/qwen_service.py"),"--gpu",str(g["index"]),"--name",n],kind="qwen",card=g["index"])
    def qwen_stop(self):
        for n,c in list(self.children.items()):
            if c["kind"]=="qwen":write(R/"qwen_shutdown"/(n+".json"),{"shutdown":True,"at":now()})
        for _ in range(120):
            self.tick()
            if not self.has("qwen"):break
            time.sleep(2)
        for n,c in list(self.children.items()):
            if c["kind"]=="qwen":stop_child(c["p"])
        write(R/"qwen_router_shutdown.json",{"shutdown":True,"at":now()})
        for _ in range(30):
            self.tick()
            if not self.has("router"):break
            time.sleep(2)
        for n,c in list(self.children.items()):
            if c["kind"]=="router":stop_child(c["p"])
        self.tick()
    def p5_pending(self):
        jobs=read(P5/"configs/render_jobs.json");v=[];o=[]
        for j in jobs:
            r=maybe(j["receipt"])
            if r.get("status")!="PASS" or r.get("reused_pure"):continue
            if maybe(P5/"reports/evaluation"/(j["id"]+".json")).get("status")!="PASS":v.append(j["id"])
            if j["difficulty"]=="Medium" and maybe(P5/"reports/objective"/(j["id"]+".json")).get("status")!="PASS":o.append(j["id"])
        return v,o
    def p5_phase(self):
        while True:
            self.tick();self.ensure_p5()
            finish=maybe(P5/"reports/finish_supervisor.json")
            if finish and (P5/"reports/generation_done.json").exists() and not live_scripts(P5,"finish_p5.py"):
                v,o=self.p5_pending()
                if not v and not o:
                    if self.has("qwen"):self.qwen_stop()
                    active_p5=[]
                    for a in snapshot()["compute_apps"]:
                        try:
                            cwd=os.readlink(f"/proc/{a['pid']}/cwd");cmd=Path(f"/proc/{a['pid']}/cmdline").read_bytes().decode(errors="replace")
                            if cwd.startswith(str(P5)) or str(P5) in cmd:active_p5.append(a)
                        except OSError:pass
                    if active_p5:
                        for f in (P5/"configs").glob("gpu_reservation_qwen_*.json"):
                            if maybe(f).get("active"):write(P5/"reports/qwen_shutdown"/(f.stem.removeprefix("gpu_reservation_")+".json"),{"shutdown":True,"at":now()})
                        self.report("WAIT_P5_RELEASE",active_p5);time.sleep(10);continue
                    # The old finalizer may legitimately report PARTIAL because of prior
                    # coding SKIPs or historical foreign-yield receipts. Do not invent scores.
                    if not (R/"p5_tail_done.json").exists():
                        # Rebuild old report only if the original report is stale; all success receipts are reused.
                        s=maybe(P5/"reports/p5_summary.json")
                        if any(q.get("generation_status")=="PENDING" or q.get("generation_status")=="PASS" and q.get("vlm_status")!="PASS" for q in s.get("rows",[])):
                            subprocess.run(["python3",str(P5/"scripts/finalize_p5.py")],cwd=P5,check=True)
                            subprocess.run(["python3",str(P5/"scripts/build_p5_report.py"),"--final","--figures"],cwd=P5,check=True)
                        p5_tail()
                    self.event("p5_sealed",counts=maybe(P5/"reports/controller.json").get("counts"))
                    return
                # Recovery is for missing receipts only, after the existing P5 finish
                # process has stopped. Use idle cards under this supervisor's ownership.
                if o and not self.has("p5_objective"):
                    avail=self.available()
                    if avail:
                        g=avail[0];n=f"p5_objective_recovery_{time.time_ns()}"
                        self.launch(n,["bash",str(P5/"scripts/p4_env.sh"),"cvm","python",str(P5/"scripts/objective_worker.py"),"--card",str(g["index"])],kind="p5_objective",card=g["index"],root=P5)
                if v:
                    self.qwen_fill(cap=2)
                    if any((X/"configs/qwen_endpoints").glob("*.json")) and "p5_vlm_terminal_recovery" not in self.children:
                        self.run_cpu("p5_vlm_terminal_recovery","p5_recover_missing.py","cvm")
                elif self.has("qwen"):self.qwen_stop()
                self.report("WAIT_P5_EVAL",{"missing_vlm":v,"missing_objective":o})
            else:self.report("WAIT_P5_GPU","P5 controller has exclusive priority. P6 no GPU acquired.")
            self.check_stop();time.sleep(20)
    def check_stop(self):
        if (R/"STOP").exists():raise KeyboardInterrupt("STOP marker")
    def phase1(self):
        if (R/"phase1_done.json").exists():return
        self.router()
        while not (R/"phase1_done.json").exists():
            self.check_stop();self.tick();self.qwen_fill()
            if any((X/"configs/qwen_endpoints").glob("*.json")) and "phase1_driver" not in self.children:
                self.run_cpu("phase1_driver","p6_phase1.py")
            self.report("PHASE1_WAIT_MODEL" if not self.has("qwen") else "PHASE1_WHITE_MODELS",{"receipts":len(list((R/"coding").glob("p6__*.json")))})
            time.sleep(10)
        self.tick();self.qwen_stop()
    def generation(self):
        jobs=read(X/"configs/render_jobs.json");pending=lambda j:not Path(j["receipt"]).exists() or maybe(j["receipt"]).get("status") not in ("PASS","FAIL","SKIP")
        active={}
        while True:
            self.check_stop();self.tick()
            for n,v in list(active.items()):
                if n not in self.children:active.pop(n)
                elif not any(v["queue"].glob("batch_*.json")) and not any(v["queue"].glob("batch_*.running")):v["ids"]=set()
            p=[j for j in jobs if pending(j) and not any(j["id"] in v["ids"] for v in active.values())]
            # Refill the already resident model before paying for another load.
            for n,v in list(active.items()):
                if v["ids"] or (v["queue"]/"STOP").exists():continue
                if p:
                    batch=p[:4];p=p[4:];v["batch"]+=1
                    write(v["queue"]/f"batch_{v['batch']:03d}.json",batch);v["ids"]={j["id"] for j in batch}
                    self.event("resident_refill",name=n,jobs=sorted(v["ids"]))
                else:
                    # Nothing unassigned: don't hoard this card while other workers finish.
                    (v["queue"]/"STOP").write_text("drain")
            if not any(pending(j) for j in jobs) and not active:break
            for g in self.available():
                if not p:break
                batch=p[:4];p=p[4:];n=f"h3_p6_gpu{g['index']}_{time.time_ns()}";q=X/"artifacts/resident_queues"/n;q.mkdir(parents=True,exist_ok=True)
                write(q/"batch_001.json",batch)
                if self.launch(n,["bash",str(X/"scripts/p4_env.sh"),"cvm","python",str(X/"scripts/resident_h3.py"),"--mode","ref","--card",str(g["index"]),"--queue",str(q),"--worker-id",n],kind="h3",card=g["index"]):
                    active[n]={"ids":{j["id"] for j in batch},"queue":q,"batch":1}
            self.report("PHASE2_H3",{"done":sum(not pending(j) for j in jobs),"planned":len(jobs)})
            time.sleep(8)
        write(R/"generation_done.json",{"done":True,"at":now(),"counts":dict(collections.Counter(maybe(j["receipt"]).get("status") for j in jobs))})
    def evaluate(self):
        while not ((R/"vlm_done.json").exists() and (R/"objective_done.json").exists()):
            self.check_stop();self.tick()
            if not (R/"objective_done.json").exists() and not self.has("objective"):
                a=self.available()
                if a:
                    g=a[0];n=f"objective_p6_{time.time_ns()}"
                    self.launch(n,["bash",str(X/"scripts/p4_env.sh"),"cvm","python",str(X/"scripts/p6_objective_eval.py"),"--card",str(g["index"])],kind="objective",card=g["index"])
            if not (R/"vlm_done.json").exists():
                self.qwen_fill(cap=4)
                if any((X/"configs/qwen_endpoints").glob("*.json")) and "phase2_vlm" not in self.children:self.run_cpu("phase2_vlm","p6_vlm_eval.py","cvm")
            elif self.has("qwen"):self.qwen_stop()
            self.report("PHASE2_EVALUATION");time.sleep(10)
        self.qwen_stop()
        while self.has("objective"):self.tick();time.sleep(2)
    def cleanup(self):
        self.qwen_stop()
        for n,c in list(self.children.items()):
            # Do not kill an existing P5 process that was not started by this supervisor.
            # P5 coordinator resumptions were intentionally delegated as durable tasks.
            if c["p"].poll() is None and not (c["root"]==str(P5) and c["kind"]=="cpu"):stop_child(c["p"])
        self.tick()
        sn=snapshot();owned=[]
        for a in sn["compute_apps"]:
            try:
                cwd=os.readlink(f"/proc/{a['pid']}/cwd");cmd=Path(f"/proc/{a['pid']}/cmdline").read_bytes().decode(errors="replace")
                if cwd.startswith(str(X)) or str(X) in cmd:owned.append(a)
            except OSError:pass
        write(R/"cleanup.json",{"status":"PASS" if not owned else "FAIL","remaining_own_gpu":owned,"snapshot":sn,"at":now()})
    def main(self):
        ready=read(R/"cpu_ready.json");assert ready["status"]=="PASS"
        for file,h in ready["source_hashes"].items():assert sha(X/file)==h,"frozen CPU source changed: "+file
        self.p5_phase()
        self.phase1()
        # All tasks completed with honest terminal receipts. A failed scientific gate
        # is different from a missing GPU; do not burn H3 on a non-passing Phase 1.
        rc=subprocess.run(["bash",str(X/"scripts/p4_env.sh"),"cvm","python",str(X/"scripts/prepare_phase2.py")],cwd=X,env={**os.environ,"CUDA_VISIBLE_DEVICES":""}).returncode
        if rc==2:
            self.report("PHASE2_HELD",maybe(R/"phase2_gate.json"),True);return
        if rc!=0:raise RuntimeError("Phase2 preparation failed")
        self.generation();self.evaluate()
        from verify_phase2 import verify
        z=verify()
        # At most two same-protocol technical completion sweeps. Existing successful
        # results are never overwritten; diagnostic abstention is already valid.
        for attempt in range(2):
            if not(z["missing_vlm"] or z["missing_objective"] or z["missing_calibrated"]):break
            if z["missing_vlm"]:(R/"vlm_done.json").unlink(missing_ok=True)
            if z["missing_objective"] or z["missing_calibrated"]:(R/"objective_done.json").unlink(missing_ok=True)
            self.evaluate();z=verify()
        self.report("COMPLETE" if z["status"]=="PASS" else "PARTIAL",z,True)

def main():
    lock=(X/"logs/supervisor.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    (X/"logs/supervisor.pid").write_text(str(os.getpid()))
    s=Supervisor()
    def stop(*args):raise KeyboardInterrupt("signal")
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGHUP,stop)
    try:s.main()
    except KeyboardInterrupt as e:s.report("STOPPED",str(e),True)
    except Exception as e:s.event("supervisor_error",error=err(e));s.report("ERROR",str(e),True)
    finally:
        s.cleanup();subprocess.run(["bash",str(X/"scripts/p4_env.sh"),"cvm","python",str(X/"scripts/build_p6_report.py"),"--figures"],cwd=X,env={**os.environ,"CUDA_VISIBLE_DEVICES":""},check=False)
if __name__=="__main__":main()
