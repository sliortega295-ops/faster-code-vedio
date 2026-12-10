"""Durable strictly-idle-only controller for the stage-frozen new-arm manifest.
No historical arm is runnable.
"""
from common import *
from gpu_helpers import snapshot,idle,admissible_while_running,readable,release_verified,ALLOWED
from owned_process import Owned,ident,table,conflict,classify_guard
from receipts import *
from freeze_inputs import verify_frozen
import sys,fcntl,signal,uuid,socket,secrets,urllib.request,math
R=X/"reports";MAX_ATTEMPTS=2;MAX_QWEN_FAILURES=3
def live_records():
    return [read(p) for p in sorted((R/"launches").glob("*.json"))]
def jobs_attempts(j,kind):
    return sum(j["id"] in r["jobs"] and r["kind"]==kind and r["status"] in ("PASS","FAIL") for r in live_records())
def memory_available_gib():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):return int(line.split()[1])/1024**2
    return 0
def qwen_args(port):
    # Exact serve options used by the P6.5 frozen Qwen service.
    return ["serve",str(D/"models/Qwen3.8-27B"),"--host","127.0.0.1","--port",str(port),"--served-model-name","qwen/qwen3.8-27b","--tensor-parallel-size","1","--gpu-memory-utilization","0.88",
      "--max-model-len","65536","--max-num-seqs","12","--max-num-batched-tokens","16384","--enforce-eager","--reasoning-parser","qwen3","--gdn-prefill-backend","triton","--skip-mm-profiling",
      "--limit-mm-per-prompt",json.dumps({"image":40,"video":2}),"--media-io-kwargs",json.dumps({"video":{"num_frames":-1}}),"--mm-processor-cache-gb","2","--enable-prompt-tokens-details","--enable-auto-tool-choice","--tool-call-parser","qwen3_xml"]
def qwen_rpc_path(name):
    rel=Path("artifacts/tmp")/("q_"+hashlib.sha256(name.encode()).hexdigest()[:12])
    assert len(str(rel).encode())+37<=107
    (X/rel).mkdir(parents=True,exist_ok=True)
    return str(rel)
def secret_file(p,x):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_suffix(".partial")
    fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    with os.fdopen(fd,"w") as f:json.dump(x,f)
    os.chmod(tmp,0o600);tmp.replace(p)
class Controller:
    def __init__(self,jobs):
        self.jobs=jobs;self.job_ids={j["id"] for j in jobs}
        assert len(jobs)==len(self.job_ids)==PLANNED and all(j["method"]==METHOD for j in jobs)
        self.runid=time.strftime("%Y%m%d_%H%M%S")+"_"+uuid.uuid4().hex[:6]
        self.n=0;self.active={};self.vlm=None;self.every_owned=[];self.last=0;self.last_state=None;self.last_sample=None
        self.pending_mem_reservation=0.;self.last_log=0;self.guard_cooldown={};self.unknown_yields=0
    def name(self,kind):
        self.n+=1;return f"{kind}_{self.runid}_{self.n:03d}"
    def event(self,event,**data):
        z={"at":now(),"event":event,**data}
        with (X/"logs/controller_events.jsonl").open("a") as f:f.write(json.dumps(z,ensure_ascii=False)+"\n")
        print(z,flush=True)
    def record(self,t):
        t["record"]["owned_identities"]=t["owner"].descriptions()
        write(t["path"],t["record"])
    def archive_h3(self,j,name):
        assert not generation_pass(j)
        p=Path(j["output"]);r=Path(j["receipt"]);assert p.is_relative_to(X/"artifacts/videos") and r.is_relative_to(R/"runs")
        for f in (p,p.with_suffix(".partial.mp4"),r):
            if f.exists():
                q=X/"artifacts/attempts"/j["id"]/name/f.name;q.parent.mkdir(parents=True,exist_ok=True);assert not q.exists();f.rename(q)
    def launch(self,kind,card=None,jobs=()):
        jobs=list(jobs);assert {j["id"] for j in jobs}<=self.job_ids
        assert all(j["method"]==METHOD for j in jobs)
        if card is not None:
            assert card in ALLOWED and card not in self.active
            try:
                def poll():
                    ss=self.sample()
                    if ss is not None:self.check_active(ss)
                pre=admissible_while_running(card,poll)
            except Exception as e:
                self.event("ADMISSION_QUERY_FAILED",card=card,error=str(e))
                for c in list(self.active):self.retire(c,"YIELDED","GPU inventory unreadable during admission")
                return False
            if pre is None:return False
        else:
            assert kind=="vlm" and self.vlm is None;pre=None
        name=self.name(kind);root=X/"configs/queues"/name;root.mkdir(parents=True,exist_ok=False)
        env={**os.environ,"CUDA_VISIBLE_DEVICES":str(card) if card is not None else "","CUDA_DEVICE_ORDER":"PCI_BUS_ID"}
        wrap=["bash",str(X/"scripts/p4_env.sh")]
        key=None;port=None
        if kind=="h3":
            assert jobs and card is not None
            for j in jobs:self.archive_h3(j,name)
            write(root/"batch_000.json",jobs);(root/"STOP").touch()
            cmd=wrap+["cvm","python",str(X/"scripts/resident_h3.py"),"--mode","ref","--card",str(card),"--queue",str(root),"--worker-id",name]
        elif kind=="objective":
            assert jobs and all(j["difficulty"]=="Medium" and generation_pass(j,True) for j in jobs)
            q=root/"jobs.json";write(q,jobs)
            cmd=wrap+["cvm","python",str(X/"scripts/eval_worker.py"),"--kind","objective","--card",str(card),"--queue",str(q)]
        elif kind=="vlm":
            assert jobs and all(generation_pass(j,True) for j in jobs)
            q=root/"jobs.json";write(q,jobs)
            cmd=wrap+["cvm","python",str(X/"scripts/eval_worker.py"),"--kind","vlm","--queue",str(q)]
        elif kind=="qwen":
            assert not jobs and card is not None
            with socket.socket() as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
            key=secrets.token_urlsafe(32)
            rpc=qwen_rpc_path(name)
            env.update(VLLM_API_KEY=key,VLLM_RPC_BASE_PATH=rpc,VLLM_USE_FLASHINFER_SAMPLER="0",VLLM_HOST_IP="127.0.0.1")
            cmd=wrap+["qwen","python",str(X/"scripts/qwen_entry.py"),str(card),*qwen_args(port)]
        else:raise ValueError(kind)
        log=X/"logs"/(name+".log");path=R/"launches"/(name+".json")
        record={"name":name,"kind":kind,"card":card,"jobs":[j["id"] for j in jobs],"status":"RUNNING","started_at":now(),"command":cmd,"log":str(log),"preflight":pre,"peak_mib":0,"foreign_conflicts":[]}
        with log.open("a") as f:p=subprocess.Popen(cmd,env=env,cwd=X,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        record["pid"]=p.pid
        owner=Owned(p)
        t={"proc":p,"owner":owner,"record":record,"path":path,"jobs":jobs,"started":time.monotonic(),"ready":False,"key":key,"port":port,"last_probe":0}
        self.every_owned.append(owner)
        if card is None:self.vlm=t
        else:self.active[card]=t
        self.record(t);self.event("launch",kind=kind,card=card,pid=p.pid,jobs=record["jobs"])
        return True
    def endpoint_remove(self,t=None):
        (X/"configs/qwen_endpoint.json").unlink(missing_ok=True)
        for f in (X/"configs/qwen_endpoints").glob("*.json"):f.unlink(missing_ok=True)
    def mark_finish(self,t,status,reason=None):
        p=t["proc"];r=t["record"]
        r.update(status=status,finished_at=now(),returncode=p.poll(),reason=reason)
        self.record(t);self.event("exit",kind=r["kind"],card=r["card"],name=r["name"],status=status,reason=reason)
    def retire_vlm(self,status="YIELDED",reason="service released"):
        t=self.vlm
        if not t:return
        if t["proc"].poll() is None or t["owner"].members():t["owner"].stop()
        self.mark_finish(t,status,reason);self.vlm=None
    def retire(self,card,status,reason=None):
        t=self.active[card];r=t["record"]
        if r["kind"]=="qwen":
            # Disconnect evaluator, signal the owned GPU server immediately.
            self.endpoint_remove(t);t["owner"].signal(signal.SIGTERM)
            if self.vlm:self.retire_vlm("YIELDED",reason or "Qwen no longer available")
        if t["proc"].poll() is None or t["owner"].members():t["owner"].stop()
        self.mark_finish(t,status,reason);self.active.pop(card)
    def ready_qwen(self,t):
        if t["ready"]:return True
        if time.monotonic()-t["last_probe"]<2:return False
        t["last_probe"]=time.monotonic()
        req=urllib.request.Request(f"http://127.0.0.1:{t['port']}/v1/models",headers={"Authorization":"Bearer "+t["key"]})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=.8) as resp:
                z=json.loads(resp.read())
            if not any(x.get("id")=="qwen/qwen3.8-27b" for x in z.get("data",[])):return False
            ep={"base_url":f"http://127.0.0.1:{t['port']}/v1","api_key":t["key"],"model":"qwen/qwen3.8-27b"}
            secret_file(X/"configs/qwen_endpoints"/(t["record"]["name"]+".json"),ep)
            secret_file(X/"configs/qwen_endpoint.json",ep);t["ready"]=True
            t["record"].update(ready_at=now(),startup_seconds=time.monotonic()-t["started"])
            self.record(t);self.event("QWEN_READY",card=t["record"]["card"],port=t["port"]);return True
        except (OSError,ValueError,KeyError):return False
    def check_active(self,s):
        ps=table()
        # Poll GPU ownership before scheduling or API work; foreign or unknown
        # occupancy gets an immediate stage-owned termination, never a foreign signal.
        for card,t in list(self.active.items()):
            r=t["record"];m=t["owner"].members(ps);p=t["proc"]
            if not readable(s,card):
                self.event("GPU_CARD_UNREADABLE_YIELD",card=card,details=s.get("read_errors",{}))
                self.retire(card,"YIELDED","assigned card lacks fresh full process inventory");continue
            g=next(x for x in s["gpus"] if x["index"]==card)
            r["peak_mib"]=max(r["peak_mib"],g["used_mib"])
            if p.poll() is not None:
                code=p.returncode
                text=Path(r["log"]).read_text(errors="replace")[-4000:]
                lost=code==75 or "GPU not idle before CUDA imports" in text or "foreign GPU context before initialization" in text or "YIELD_BEFORE_CUDA" in text
                if r["kind"]=="qwen":
                    st="YIELDED" if lost else "FAIL";why="admission lost" if lost else f"Qwen server exit {code}"
                else:st="YIELDED" if lost else "PASS" if code==0 else "FAIL";why="admission lost" if lost else f"worker exit {code}"
                self.retire(card,st,why);continue
            c=conflict(s,card,m)
            if g["uuid"]!=r["preflight"]["uuid"]:c={"device_identity_changed":True,"gpu":g}
            decision,streak=classify_guard(c,t.get("unattributed_streak",0));t["unattributed_streak"]=streak
            if decision=="DRIVER_INIT_JITTER":
                r["driver_jitter_observations"]=r.get("driver_jitter_observations",0)+1
                if r["driver_jitter_observations"]==1:self.event("DRIVER_INIT_JITTER_TOLERATED",card=card,kind=r["kind"],details=c)
            elif decision=="CONFIRM_UNATTRIBUTED":
                self.event("UNATTRIBUTED_MEMORY_CONFIRM",card=card,streak=streak,details=c)
            elif decision.startswith("YIELD_"):
                r["foreign_conflicts"].append({"at":s["at"],"decision":decision,**c});self.record(t)
                self.event("FOREIGN_OCCUPANCY_YIELD",card=card,kind=r["kind"],decision=decision,details=c)
                self.retire(card,"YIELDED","explicit foreign process or confirmed unaccounted occupancy; only owned processes signaled")
                if decision=="YIELD_UNATTRIBUTED":
                    self.unknown_yields+=1;self.guard_cooldown[card]=time.monotonic()+90
                    if self.unknown_yields>=5:raise RuntimeError("five confirmed unattributed-memory yields; circuit breaker, no restart storm")
                continue
            if r["kind"]=="qwen":
                self.ready_qwen(t)
                if not t["ready"] and time.monotonic()-t["started"]>900:self.retire(card,"FAIL","Qwen startup > 900s");continue
        if self.vlm:
            t=self.vlm
            cpu_members=t["owner"].members(ps)
            wrong=[a for a in s["compute_apps"] if a["pid"] in cpu_members]
            if wrong:
                self.event("CPU_EVALUATOR_GPU_GUARD",contexts=wrong)
                self.retire_vlm("FAIL","CPU-only evaluator opened unexpected CUDA context")
            elif t["proc"].poll() is not None:
                self.retire_vlm("PASS" if t["proc"].returncode==0 else "FAIL","evaluation worker exit")
        if time.monotonic()-self.last>5:
            for t in self.active.values():self.record(t)
            if self.vlm:self.record(self.vlm)
    def sample(self):
        try:s=snapshot();self.last_sample=s;return s
        except Exception as e:
            self.event("GPU_QUERY_FAILED_FAIL_CLOSED",error=str(e))
            # If we cannot verify ownership, relinquish all our GPU work.
            for card in list(self.active):self.retire(card,"YIELDED","GPU inventory unreadable")
            return None
    def h3_busy(self):return {j["id"] for t in self.active.values() if t["record"]["kind"]=="h3" for j in t["jobs"]}
    def h3_pending(self):
        busy=self.h3_busy()
        return [j for j in self.jobs if j["id"] not in busy and not generation_pass(j) and maybe(j["receipt"]).get("status")!="SKIP" and jobs_attempts(j,"h3")<MAX_ATTEMPTS]
    def generation_terminal(self):
        return not self.h3_busy() and not self.h3_pending()
    def eval_pending(self,kind):
        ks=("objective","objective_calibrated") if kind=="objective" else ("evaluation","style_eval")
        busy={j["id"] for t in self.active.values() if t["record"]["kind"]==kind for j in t["jobs"]}
        if kind=="vlm" and self.vlm:busy.update(j["id"] for j in self.vlm["jobs"])
        return [j for j in self.jobs if j["id"] not in busy and generation_pass(j) and (kind!="objective" or j["difficulty"]=="Medium") and any(not eval_pass(j,k) for k in ks) and jobs_attempts(j,kind)<MAX_ATTEMPTS]
    def cards(self,s):return [g["index"] for g in idle(s) if g["index"] not in self.active and time.monotonic()>=self.guard_cooldown.get(g["index"],0)]
    def qwen(self):return next(((c,t) for c,t in self.active.items() if t["record"]["kind"]=="qwen"),(None,None))
    def report(self,s,phase,force=False):
        if not force and time.monotonic()-self.last<5:return
        self.last=time.monotonic();done=sum(generation_pass(j) for j in self.jobs)
        st={"status":"RUNNING" if self.active or self.vlm else "WAITING_FOR_IDLE","phase":phase,"at":now(),"controller_pid":os.getpid(),"planned_new":PLANNED,"delivered":done,"old_arms_reused":SPEC["old_arms_reused"],"active":[t["record"] for t in self.active.values()],"vlm_active":self.vlm["record"] if self.vlm else None,
             "allowed_cards":list(ALLOWED),"excluded_cards":[6],"idle_cards":self.cards(s) if s else [],"gpu_snapshot":s,"host_available_gib":memory_available_gib(),"new_eval_pass":{k:sum(eval_pass(j,k) for j in self.jobs if generation_pass(j) and k in required(j)) for k in ("evaluation","style_eval","objective","objective_calibrated")}}
        write(R/"supervisor.json",st);self.last_state=st
        if time.monotonic()-self.last_log>60:self.last_log=time.monotonic();self.event("heartbeat",phase=phase,delivered=done,idle=st["idle_cards"],active=[x["card"] for x in st["active"]])
    def loop(self):
        while True:
            if (R/"STOP").exists():raise KeyboardInterrupt("STOP marker")
            s=self.sample()
            if s is None:self.report(None,"GPU_QUERY_RETRY");time.sleep(5);continue
            self.check_active(s);pend=self.h3_pending()
            # Generation phase first. One resident load per batch; balance at most
            # three jobs per card and leave headroom for shared host memory.
            if not self.generation_terminal():
                free=self.cards(s);reserve=0.
                for n,card in enumerate(free):
                    pend=self.h3_pending()
                    if not pend:break
                    # Admit new CPU model-loading workers conservatively.
                    loading=sum(t["record"]["kind"]=="h3" and not (R/"workers"/(t["record"]["name"]+".json")).exists() for t in self.active.values())
                    if memory_available_gib()-190*loading<220:break
                    batch=pend[:min(3,max(1,math.ceil(len(pend)/max(1,len(free)-n))))]
                    try:self.launch("h3",card,batch)
                    except (OSError,subprocess.SubprocessError,ValueError) as e:self.event("admission_retry",card=card,error=str(e))
                    # Recheck active ownership between consecutive admissions.
                    s=self.sample()
                    if s is None:break
                    self.check_active(s)
                self.report(s,"H3_GENERATION")
                time.sleep(1 if self.active else 5);continue
            if not (R/"generation_done.json").exists():
                write(R/"generation_done.json",{"status":"PASS" if all(generation_pass(j,True) for j in self.jobs) else "PARTIAL","delivered":sum(generation_pass(j) for j in self.jobs),"planned":PLANNED,"at":now()})
            op=self.eval_pending("objective");vp=self.eval_pending("vlm");free=self.cards(s)
            if op and free and not any(t["record"]["kind"]=="objective" for t in self.active.values()):
                self.launch("objective",free[0],op)
                s=self.sample()
                if s is None:continue
                self.check_active(s);free=self.cards(s)
            qc,qt=self.qwen()
            qfails=sum(r["kind"]=="qwen" and r["status"]=="FAIL" and r["name"].startswith("qwen_"+self.runid) for r in live_records())
            if vp and qt is None and free and qfails<MAX_QWEN_FAILURES:
                self.launch("qwen",free[0]);qc,qt=self.qwen()
            if qt and qt["ready"] and self.vlm is None and vp:self.launch("vlm",None,vp)
            # Keep Qwen only while it is doing our new evaluations.
            if not vp and self.vlm is None and qt is not None:self.retire(qc,"PASS","all available VLM/appearance evaluations terminal");qt=None
            eval_terminal=not self.eval_pending("objective") and (not self.eval_pending("vlm") or qfails>=MAX_QWEN_FAILURES) and self.vlm is None
            if eval_terminal and not any(t["record"]["kind"]=="objective" for t in self.active.values()):
                qc,qt=self.qwen()
                if qt:self.retire(qc,"PASS","evaluation terminal")
                if not self.active:break
            self.report(s,"EVALUATION")
            time.sleep(1 if self.active or self.vlm else 5)
    def cleanup(self):
        self.endpoint_remove()
        if self.vlm:self.retire_vlm("YIELDED","controller cleanup")
        for card in list(self.active):self.retire(card,"YIELDED","controller cleanup")
        # Confirm all owned contexts disappear; ignore other users' GPUs.
        remaining=[];s=None;unknown=False
        leased={r["card"] for r in live_records() if r.get("card") is not None and self.runid in r["name"]}
        for _ in range(15):
            for o in self.every_owned:
                if o.members():o.stop()
            try:
                s=snapshot();ps=table();owned={}
                for o in self.every_owned:owned.update(o.members(ps))
                # A just-exited PID can still appear in the driver table. A
                # different live birth identity is never treated as owned.
                recorded=set(owned)
                for o in self.every_owned:
                    for z in o.known.values():
                        current=ident(z.pid)
                        if current is None or current.key==z.key:recorded.add(z.pid)
                remaining=[a for a in s["compute_apps"] if a["pid"] in recorded]
                unknown=not release_verified(s,leased,recorded)
                if not remaining and not unknown:break
            except Exception as e:unknown=True;self.event("cleanup_inventory_retry",error=str(e))
            time.sleep(2)
        z={"status":"FAIL" if remaining else "UNKNOWN" if unknown or s is None else "PASS","at":now(),"remaining_own_compute":remaining,"permanent_excluded_gpu":6,"verified_leased_cards":sorted(leased),"snapshot":s,"launched_process_groups":len(self.every_owned)}
        write(R/"gpu_release.json",z);return z
def prior_check():
    for r in live_records():
        if r.get("status")!="RUNNING":continue
        for z in r.get("owned_identities",[]):
            q=ident(z["pid"])
            if q and q.key==(z["pid"],z["start"],z["uid"]):raise RuntimeError("previous stage-owned worker still live: "+r["name"])
        r.update(status="YIELDED",reason="prior controller exited with no recorded live identity",finished_at=now())
        write(R/"launches"/(r["name"]+".json"),r)
def sync_manifest():
    files=[p for p in R.glob("*.json") if p.name not in ("sync_manifest.json","controller_done.json","campaign_status.json")]+list(R.glob("*.md"))+list(R.glob("*.csv"))
    files += [p for p in (X/"configs").glob("*.json") if p.name in ("scene_manifest.json","old_main_rows.json","route_gate_manifest.json","style_selection_policy.json","style_decision.json","render_jobs.json","stage_spec.json","coding_jobs.json","style_ref_manifest.json","source_provenance.json")]
    files += sorted((X/"artifacts/figures").glob("*.png"))
    files += [p for k in ("launches","coding_launches","runs","evaluation","style_eval","objective","objective_calibrated","coding","proxy_receipts","cvm_delivery") for p in sorted((R/k).glob("*.json"))]
    files=sorted({p for p in files if p.is_file()})
    p=R/"sync_manifest.json";write(p,{"at":now(),"files":{str(f.relative_to(X)):sha(f) for f in files}})
    return sha(p)
def main():
    assert X.name==SPEC["directory"] and os.environ.get("CUDA_VISIBLE_DEVICES","")==""
    lock=(X/"logs/controller.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if (R/"controller_done.json").exists():
        d=read(R/"controller_done.json")
        if d.get("status")=="COMPLETE":print("already complete, no re-run",flush=True);return
    cpu=read(R/"cpu_preflight.json");assert cpu["status"]=="PASS"
    for name,h in cpu["validated_script_hashes"].items():assert sha(X/name)==h,"CPU-validated source changed: "+name
    verify_frozen()
    predecessor=SPEC.get("predecessor")
    if predecessor:
        prev=read(X.parent/predecessor/"reports/controller_done.json")
        assert prev["status"] in ("COMPLETE","PARTIAL") and prev["gpu_release"]=="PASS", "predecessor has not safely released cards"
    prior_check();jobs=read(X/"configs/render_jobs.json")
    C=Controller(jobs);C.endpoint_remove();(X/"logs/controller.pid").write_text(str(os.getpid())+"\n")
    def stop(sig,fr):raise KeyboardInterrupt("signal "+str(sig))
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    fatal=None
    try:
        s=C.sample();C.report(s,"H3_GENERATION",True)
        C.loop()
    except BaseException as e:fatal=err(e);C.event("controller_stopping",error=fatal)
    finally:
        cleanup=C.cleanup()
        try:v=verification(jobs)
        except Exception as e:v={"status":"PARTIAL","planned":PLANNED,"delivered":sum(maybe(j["receipt"]).get("status")=="PASS" for j in jobs),"error":err(e),"evaluation_missing":[]}
        write(R/"verification.json",v)
        status="COMPLETE" if not fatal and v["status"]=="PASS" and cleanup["status"]=="PASS" else "STOPPED" if fatal and fatal.get("type")=="KeyboardInterrupt" else "PARTIAL"
        no_old=all(set(r["jobs"])<=C.job_ids for r in live_records());assert no_old
        source_ok=True;report_error=None
        try:verify_frozen()
        except Exception as e:source_ok=False;status="PARTIAL";report_error=err(e)
        final_state={**(C.last_state or {}),"status":status,"phase":"FINISHED","at":now(),"active":[],"vlm_active":None,"delivered":v["delivered"],"gpu_release":cleanup["status"]}
        write(R/"supervisor.json",final_state)
        try:
            from build_report import build
            build(status,make_figures=source_ok,verify_sources=source_ok)
        except Exception as e:
            status="PARTIAL";report_error=err(e);print(report_error["traceback"],flush=True)
            final_state["status"]=status;write(R/"supervisor.json",final_state)
        sm=sync_manifest()
        result={"status":status,"at":now(),"planned_new":PLANNED,"delivered":v["delivered"],"old_arms_reused":SPEC["old_arms_reused"],"no_old_job_launch":no_old,"frozen_sources_unchanged":source_ok,"verification":v,"gpu_release":cleanup["status"],"error":fatal,"report_error":report_error,"sync_manifest_sha256":sm}
        write(R/"controller_done.json",result);C.event("controller_done",result=result)
if __name__=="__main__":main()
