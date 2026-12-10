"""Persistent, fail-closed GPU scheduler for the eight paired renderer trials.
No GPU6, no action on foreign processes. Render arms expand only after smoke.
All CPU/data artifacts, launches, receipts and logs are stage-local."""
from common import *
from gpu_helpers import snapshot,idle,ours,stop_child
import sys,fcntl,signal,collections,uuid
JOBS=read(X/"configs/render_jobs.json")
FAMILY={"fun_depth":"fun","vace_depth":"vace","vace_style":"vace","sdedit":"sdedit","edenlive":"edenlive"}
ARMS=list(dict.fromkeys(j["method"] for j in JOBS))
MAX=2
def status(p):
    try:return read(p).get("status")
    except (OSError,ValueError):return None
def done(j):return status(j["receipt"]) in ("PASS","FAIL","SKIP")
def success(j):return status(j["receipt"])=="PASS"
def belongs(pid,root):
    if ours(pid,root):return True
    for i in range(50):
        if pid==root:return True
        try:pid=int(next(s.split()[1] for s in Path(f"/proc/{pid}/status").read_text().splitlines() if s.startswith("PPid:")))
        except (OSError,StopIteration,ValueError):return False
        if pid<=1:return False
    return False
def safe_idle(card):
    s=snapshot();a={v["index"]:v for v in idle(s)}
    if card not in a:return None
    s2=snapshot();a2={v["index"]:v for v in idle(s2)}
    return s2 if card in a2 and a2[card]["uuid"]==a[card]["uuid"] else None
def qpath(name):return X/"reports/qwen_services"/(name+".json")
def eval_path(j,k):return X/"reports"/k/(j["id"]+".json")
def get_count(jid,kind):
    return sum(jid in r.get("jobs",[]) and r.get("kind")==kind and r.get("status")!="YIELDED" for r in launch_records())
def launch_records():
    return [read(p) for p in sorted((X/"reports/launches").glob("*.json"))]
class Supervisor:
    def __init__(self):
        self.runid=time.strftime("%m%d%H%M%S")+"_"+uuid.uuid4().hex[:5];self.n=0
        self.active={};self.router=None;self.vlm=None;self.seen=set();self.qnames=[];self.last=0
    def name(self,prefix):
        self.n+=1;return f"{prefix}_{self.runid}_{self.n:03d}"
    def launch(self,kind,card,jobs=()):
        pre=safe_idle(card) if card is not None else None
        if card is not None and pre is None:return False
        name=self.name(kind);folder=X/"configs/queues";folder.mkdir(parents=True,exist_ok=True)
        q=folder/(name+".json");write(q,list(jobs))
        env={**os.environ,"CUDA_VISIBLE_DEVICES":str(card) if card is not None else "","CUDA_DEVICE_ORDER":"PCI_BUS_ID"}
        wrapper=["bash",str(X/"scripts/p4_env.sh")]
        if kind=="render":
            cmd=wrapper+["cvm","python",str(X/"scripts/p7_worker.py"),"--card",str(card),"--queue",str(q),"--batch-id",name]
        elif kind=="eden":
            assert len(jobs)==1;j=jobs[0];p=Path(j["output"])
            # Prior failed attempts are retained; never replace a successful video.
            if p.exists() or p.is_symlink():
                if success(j):return False
                p.rename(p.with_name(p.stem+"."+name+".previous.mp4"))
            single=folder/(name+"_job.json");write(single,j)
            erec=X/"reports/attempts"/j["id"]/(name+".worker.json");erec.parent.mkdir(parents=True,exist_ok=True)
            cmd=wrapper+["edenlive","python",str(X/"scripts/p7_eden_worker.py"),"--job",str(single),"--output",j["output"],"--receipt",str(erec)]
        elif kind=="qwen":
            assert card!=6
            cmd=wrapper+["qwen","python",str(X/"scripts/qwen_service.py"),"--gpu",str(card),"--name",name];self.qnames.append(name)
        elif kind=="objective":
            cmd=wrapper+["cvm","python",str(X/"scripts/p7_eval_worker.py"),"--kind","objective","--card",str(card),"--queue",str(q)]
        elif kind=="vlm":
            cmd=wrapper+["cvm","python",str(X/"scripts/p7_eval_worker.py"),"--kind","vlm","--queue",str(q)]
        elif kind=="router":
            cmd=[sys.executable,str(X/"scripts/qwen_router.py")]
        else:raise ValueError(kind)
        log=X/"logs"/(name+".log");path=X/"reports/launches"/(name+".json")
        record={"name":name,"kind":kind,"card":card,"jobs":[j["id"] for j in jobs],"started_at":now(),"status":"RUNNING","preflight":pre,"command":cmd,"log":str(log),"peak_mib":0,"foreign_conflicts":[]}
        with log.open("a") as f:proc=subprocess.Popen(cmd,env=env,cwd=X,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        record["pid"]=proc.pid;write(path,record)
        item={"proc":proc,"record":record,"path":path,"jobs":list(jobs),"seen":set(),"eden_receipt":str(erec) if kind=="eden" else None}
        if card is not None:self.active[card]=item
        elif kind=="vlm":self.vlm=item
        elif kind=="router":self.router=item
        print(now(),"launch",name,"GPU",card,record["jobs"],flush=True)
        return True
    def finish(self,x,code=None,yielded=False):
        proc=x["proc"];r=x["record"];k=r["kind"];yielded=yielded or proc.returncode==75;r.update(returncode=proc.returncode if code is None else code,finished_at=now(),status="YIELDED" if yielded else "PASS" if (proc.returncode if code is None else code)==0 else "FAIL")
        if k=="eden":
            j=x["jobs"][0];p=Path(x["eden_receipt"])
            if p.exists():
                z=read(p);v=z.get("video")
                w={**z,"inference_seconds":z.get("engine_generate_seconds"),"service_seconds":z.get("generate_wall_seconds"),"max_vram_mib":r["peak_mib"],"technical":z.get("technical")}
                out={"job":j["id"],"pilot":j["pilot"],"method":j["method"],"status":z["status"],"worker":w,"finished_at":now()}
                if z["status"]!="PASS":out["error"]=z.get("error")
                write(j["receipt"],out)
        write(x["path"],r);print(now(),"exit",r["name"],r["status"],r["returncode"],flush=True)
    def poll(self,s):
        for card,x in list(self.active.items()):
            p=x["proc"];r=x["record"];g=next(g for g in s["gpus"] if g["index"]==card)
            r["peak_mib"]=max(r["peak_mib"],g["used_mib"]);apps=[a for a in s["compute_apps"] if a["uuid"]==g["uuid"]]
            for a in apps:
                if belongs(a["pid"],p.pid):x["seen"].add(a["pid"]);self.seen.add(a["pid"])
            other=[a for a in apps if a["pid"] not in x["seen"]]
            if other and p.poll() is None:
                r["foreign_conflicts"].extend(other)
                if r["kind"]=="qwen":
                    # Its own wrapper stops the vLLM child safely.
                    p.send_signal(signal.SIGTERM)
                    try:p.wait(timeout=40)
                    except subprocess.TimeoutExpired:print(now(),"Qwen cleanup still pending",r["name"],flush=True);continue
                else:stop_child(p)
                self.finish(x,yielded=True);self.active.pop(card);continue
            if p.poll() is not None:
                self.finish(x);self.active.pop(card)
            else:write(x["path"],r)
        if self.vlm and self.vlm["proc"].poll() is not None:self.finish(self.vlm);self.vlm=None
        if self.router and self.router["proc"].poll() is not None:self.finish(self.router);self.router=None
    def capacity(self,s):return [g["index"] for g in idle(s) if g["index"] not in self.active]
    def in_flight(self):
        return {j["id"] for x in self.active.values() if x["record"]["kind"] in ("render","eden") for j in x["jobs"]}
    def ready_family(self,arm):
        f=FAMILY[arm]
        if f=="edenlive":return True
        return status(X/"reports"/f"assets_{f}.json")=="PASS" and status(X/"reports"/f"preflight_{f}.json")=="PASS"
    def failed_family(self,arm):
        f=FAMILY[arm]
        return f!="edenlive" and (status(X/"reports"/f"assets_{f}.json")=="FAIL" or status(X/"reports"/f"preflight_{f}.json")=="FAIL")
    def render_pending(self):
        busy=self.in_flight();ret=[]
        for arm in ARMS:
            group=[j for j in JOBS if j["method"]==arm];sm=next(j for j in group if j["smoke"]);kind="eden" if arm=="edenlive" else "render"
            if self.failed_family(arm):
                for j in group:
                    if not success(j) and j["id"] not in busy and not done(j):write(j["receipt"],{"status":"SKIP","job":j["id"],"reason":"asset/environment preflight failed","finished_at":now()})
                continue
            if not self.ready_family(arm):continue
            for j in group:
                if j["id"] in busy or success(j) or status(j["receipt"])=="SKIP":continue
                n=get_count(j["id"],kind)
                if n>=MAX:
                    if not done(j):write(j["receipt"],{"status":"FAIL","job":j["id"],"reason":"two technical worker launches failed; see launch logs","finished_at":now()})
                    continue
                if j["smoke"] or success(sm):ret.append(j)
            if not success(sm) and get_count(sm["id"],kind)>=MAX and sm["id"] not in busy:
                for j in group:
                    if not j["smoke"] and not done(j):write(j["receipt"],{"status":"SKIP","job":j["id"],"reason":"fixed smoke case did not pass technical checks; not expanded","finished_at":now()})
        return ret
    def epending(self,kind):
        ks=("objective","objective_calibrated") if kind=="objective" else ("evaluation","style_eval")
        running={j["id"] for x in self.active.values() if x["record"]["kind"]==kind for j in x["jobs"]}
        if kind=="vlm" and self.vlm:running.update(j["id"] for j in self.vlm["jobs"])
        return [j for j in JOBS if success(j) and (kind!="objective" or j["difficulty"]=="Medium") and j["id"] not in running and any(status(eval_path(j,k)) not in ("PASS","BLOCKED") for k in ks) and get_count(j["id"],kind)<MAX]
    def release_qwen(self):
        for x in self.active.values():
            r=x["record"]
            if r["kind"]=="qwen":
                p=X/"reports/qwen_shutdown"/(r["name"]+".json")
                if not p.exists():write(p,{"shutdown":True,"at":now()})
    def gen_terminal(self):
        # Failed first attempt is not terminal until retry budget used; skipped is terminal.
        if self.in_flight():return False
        return all(success(j) or status(j["receipt"])=="SKIP" or get_count(j["id"],"eden" if j["method"]=="edenlive" else "render")>=MAX for j in JOBS)
    def run(self):
        while True:
            if (X/"reports/STOP").exists():raise KeyboardInterrupt("stage STOP marker")
            try:s=snapshot()
            except Exception as e:print(now(),"GPU query temporarily failed",str(e),flush=True);time.sleep(10);continue
            self.poll(s);pend=self.render_pending();gen_done=self.gen_terminal()
            if gen_done and not (X/"reports/generation_done.json").exists():write(X/"reports/generation_done.json",{"status":"PASS" if all(success(j) for j in JOBS) else "PARTIAL","at":now(),"delivered":sum(success(j) for j in JOBS),"total":len(JOBS)})
            free=self.capacity(s)
            # Start the highest-priority available smoke or remaining render batch.
            # If a model is still downloading, lower-priority ready work can run.
            while free and pend:
                j=pend[0];arm=j["method"];fam=FAMILY[arm];kind="eden" if fam=="edenlive" else "render"
                if j["smoke"] and fam=="vace":
                    batch=[k for k in pend if k["smoke"] and FAMILY[k["method"]]==fam]
                elif j["smoke"] or kind=="eden":batch=[j]
                else:batch=[k for k in pend if not k["smoke"] and FAMILY[k["method"]]==fam][:3]
                if self.launch(kind,free.pop(0),batch):
                    ids={j["id"] for j in batch};pend=[j for j in pend if j["id"] not in ids]
                else:continue
                # Reserve capacity for one evaluator if there is already real evidence.
                if len(free)<=1 and (len(self.epending("vlm"))>=4 or len(self.epending("objective"))>=3):break
            op=self.epending("objective");vp=self.epending("vlm")
            if free and op and (len(op)>=2 or gen_done) and not any(x["record"]["kind"]=="objective" for x in self.active.values()):
                self.launch("objective",free.pop(0),op)
            qactive=[x for x in self.active.values() if x["record"]["kind"]=="qwen"]
            qready=[x for x in qactive if status(qpath(x["record"]["name"]))=="READY"]
            qfail=sum(r["kind"]=="qwen" and r["status"]=="FAIL" for r in launch_records())
            if vp and qfail>=3 and not qactive and not self.vlm:
                for j in vp:
                    for k in ("evaluation","style_eval"):
                        if status(eval_path(j,k))!="PASS":write(eval_path(j,k),{"status":"BLOCKED","job":j["id"],"reason":"three actual local Qwen service failures; inspect launch logs"})
                vp=[]
            if vp and (len(vp)>=3 or gen_done or qactive):
                if not self.router:
                    (X/"reports/qwen_router_shutdown.json").unlink(missing_ok=True);self.launch("router",None)
                target=2 if len(vp)>=12 else 1
                # Only use free cards; additional replica when no render is waiting.
                while free and len(qactive)<target:
                    card=free.pop(0)
                    if self.launch("qwen",card):qactive.append(self.active[card])
                if qready and not self.vlm and (X/"configs/qwen_endpoint.json").exists():self.launch("vlm",None,vp)
            elif not self.vlm:self.release_qwen()
            if gen_done and not self.epending("objective") and not self.epending("vlm") and not self.vlm and not any(x["record"]["kind"]=="objective" for x in self.active.values()):
                self.release_qwen()
                if not self.active:break
            if time.monotonic()-self.last>=10:
                state={"status":"RUNNING" if self.active or self.vlm else "WAITING","at":now(),"delivered":sum(success(j) for j in JOBS),"expected":len(JOBS),"generation_terminal":gen_done,"arms":{a:{"delivered":sum(success(j) for j in JOBS if j["method"]==a),"asset_ready":self.ready_family(a),"smoke":status(next(j["receipt"] for j in JOBS if j["method"]==a and j["smoke"]))} for a in ARMS},"active":[x["record"] for x in self.active.values()],"vlm_active":self.vlm["record"] if self.vlm else None,"idle_cards":free,"gpu_snapshot":s,"objective_pass":sum(status(eval_path(j,"objective"))=="PASS" for j in JOBS),"calibrated_pass":sum(status(eval_path(j,"objective_calibrated"))=="PASS" for j in JOBS),"vlm_pass":sum(status(eval_path(j,"evaluation"))=="PASS" for j in JOBS),"appearance_pass":sum(status(eval_path(j,"style_eval"))=="PASS" for j in JOBS)}
                write(X/"reports/supervisor.json",state);self.last=time.monotonic()
            time.sleep(3)
    def cleanup(self):
        self.release_qwen()
        if self.vlm:stop_child(self.vlm["proc"]);self.finish(self.vlm);self.vlm=None
        for c,x in list(self.active.items()):
            p=x["proc"]
            if x["record"]["kind"]=="qwen":
                try:p.wait(timeout=45)
                except subprocess.TimeoutExpired:
                    p.send_signal(signal.SIGTERM);p.wait(timeout=45)
            else:stop_child(p)
            self.finish(x);self.active.pop(c)
        if self.router:
            write(X/"reports/qwen_router_shutdown.json",{"shutdown":True,"at":now()})
            try:self.router["proc"].wait(timeout=8)
            except subprocess.TimeoutExpired:stop_child(self.router["proc"])
            self.finish(self.router);self.router=None
        s=snapshot()
        remaining=[a for a in s["compute_apps"] if a["pid"] in self.seen]
        write(X/"reports/gpu_release.json",{"status":"PASS" if not remaining else "FAIL","remaining_own_compute":remaining,"permanent_excluded_gpu":6,"snapshot":s,"at":now()})
        return remaining
def main():
    lock=(X/"logs/p7_supervisor.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    # Refuse duplicate execution if an older controller left a live owned launch.
    for r in launch_records():
        if r.get("status")=="RUNNING" and Path(f"/proc/{r['pid']}").exists():
            try:cwd=Path(f"/proc/{r['pid']}/cwd").resolve()
            except OSError:continue
            if cwd==X:raise RuntimeError("previous stage-owned process still live: "+r["name"])
    A=Supervisor();fatal=None
    def sig(s,f):raise KeyboardInterrupt(s)
    signal.signal(signal.SIGTERM,sig);signal.signal(signal.SIGHUP,sig)
    try:A.run()
    except BaseException as e:fatal=err(e);print(fatal["traceback"],flush=True)
    finally:
        remaining=A.cleanup()
        evfails=[(j["id"],k) for j in JOBS if success(j) for k in (("evaluation","style_eval","objective","objective_calibrated") if j["difficulty"]=="Medium" else ("evaluation","style_eval")) if status(eval_path(j,k))!="PASS"]
        result={"status":"STOPPED" if fatal else "COMPLETE" if all(success(j) for j in JOBS) and not evfails and not remaining else "PARTIAL","at":now(),"delivered":sum(success(j) for j in JOBS),"expected":len(JOBS),"error":fatal,"remaining_own_compute":remaining,"evaluation_missing":evfails}
        write(X/"reports/controller_done.json",result);print(result,flush=True)
        try:subprocess.run([sys.executable,str(X/"scripts/build_report.py"),"--final"],check=True,cwd=X)
        except Exception as e:print("report build",err(e),flush=True)
if __name__=="__main__":main()
