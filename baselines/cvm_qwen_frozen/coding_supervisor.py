"""Multi-replica local Qwen CVM coding. No GPU in any scene renderer/workspace.
Explicit foreign GPU occupancy immediately yields only the affected owned service.
"""
from common import *
from gpu_helpers import snapshot,idle,admissible_while_running,readable,release_verified,ALLOWED
from owned_process import Owned,ident,table,conflict,classify_guard
from controller import qwen_args,qwen_rpc_path,secret_file,memory_available_gib
import sys,socket,secrets,signal,fcntl,uuid,math,urllib.request
R=X/"reports"
def read_maybe(p):
    try:return read(p)
    except (FileNotFoundError,ValueError):return {}
def coding_path(j):return R/"coding"/(j["id"]+".json")
def terminal(j):
    p=coding_path(j);q=read_maybe(p)
    if q.get("status") in ("PASS","FAIL"):
        if q["status"]=="PASS":assert sha(q["proxy"]["path"])==q["proxy"]["sha256"]
        return True
    f=X/"artifacts/coding"/j["id"]/"finished.json"
    if f.exists():
        q=read(f);assert q["status"] in ("PASS","FAIL")
        if q["status"]=="PASS":assert sha(q["proxy"]["path"])==q["proxy"]["sha256"]
        write(p,q);return True
    return False
class Coding:
    def __init__(self,jobs):
        self.wall_start=time.monotonic();self.started_at=now();self.peak_replicas=0;self.peak_cases=0
        self.jobs=jobs;self.id=time.strftime("%m%d%H%M%S")+"_"+uuid.uuid4().hex[:5];self.i=0
        self.services={};self.cpu={};self.router=None;self.owners=[];self.records=[];self.failures=0;self.unknown_yields=0;self.cooldown={};self.attempts={};self.last=0
        # An explicit foreign process is not an invitation to race the gap
        # between its training restarts. Wait 120 s before reconsidering.
        for f in (R/"coding_launches").glob("*.json"):
            q=read(f)
            if q.get("status")=="YIELDED" and q.get("reason")=="YIELD_FOREIGN" and q.get("finished_at"):
                age=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(q["finished_at"])).total_seconds()
                if age<120:self.cooldown[q["card"]]=max(self.cooldown.get(q["card"],0),time.monotonic()+120-age)
    def event(self,k,**v):
        z={"at":now(),"event":k,**v}
        with (X/"logs/coding_events.jsonl").open("a") as f:f.write(json.dumps(z,ensure_ascii=False)+"\n")
        print(z,flush=True)
    def name(self,kind):self.i+=1;return f"coding_{kind}_{self.id}_{self.i:02d}"
    def spawn(self,name,cmd,env,card=None,job=None,port=None,key=None):
        lf=X/"logs"/(name+".log");r={"name":name,"status":"RUNNING","card":card,"job":job,"command":cmd,"log":str(lf),"started_at":now(),"peak_mib":0}
        with lf.open("a") as o:p=subprocess.Popen(cmd,cwd=X,env=env,stdout=o,stderr=subprocess.STDOUT,start_new_session=True)
        owner=Owned(p);self.owners.append(owner);r["pid"]=p.pid
        t={"p":p,"owner":owner,"r":r,"start":time.monotonic(),"port":port,"key":key,"ready":False,"probe":0,"streak":0}
        self.records.append(t);self.record(t);self.event("launch",name=name,card=card,pid=p.pid,job=job);return t
    def record(self,t):
        t["r"]["owned_identities"]=t["owner"].descriptions();write(R/"coding_launches"/(t["r"]["name"]+".json"),t["r"])
    def finish(self,t,status,reason):
        if t["p"].poll() is None or t["owner"].members():t["owner"].stop()
        t["r"].update(status=status,reason=reason,finished_at=now(),returncode=t["p"].poll());self.record(t)
        self.event("exit",name=t["r"]["name"],status=status,reason=reason)
    def start_router(self):
        (R/"qwen_router_shutdown.json").unlink(missing_ok=True)
        for p in (X/"configs/qwen_endpoints").glob("*.json"):p.unlink()
        (X/"configs/qwen_endpoint.json").unlink(missing_ok=True)
        self.router=self.spawn(self.name("router"),["bash",str(X/"scripts/p4_env.sh"),"cvm","python",str(X/"scripts/qwen_router.py")],{**os.environ,"CUDA_VISIBLE_DEVICES":""})
    def start_service(self,card):
        assert card in ALLOWED and card not in self.services
        def poll():
            try:self.check(snapshot())
            except RuntimeError as e:
                if "No fresh per-device GPU inventory" not in str(e):raise
                for c in list(self.services):self.retire_service(c,"YIELDED","inventory unreadable during admission")
        pre=admissible_while_running(card,poll)
        if not pre:return False
        name=self.name("qwen")
        with socket.socket() as sk:sk.bind(("127.0.0.1",0));port=sk.getsockname()[1]
        key=secrets.token_urlsafe(32)
        env={**os.environ,"CUDA_VISIBLE_DEVICES":str(card),"CUDA_DEVICE_ORDER":"PCI_BUS_ID","VLLM_API_KEY":key,"VLLM_RPC_BASE_PATH":qwen_rpc_path(name),"VLLM_USE_FLASHINFER_SAMPLER":"0","VLLM_HOST_IP":"127.0.0.1"}
        t=self.spawn(name,["bash",str(X/"scripts/p4_env.sh"),"qwen","python",str(X/"scripts/qwen_entry.py"),str(card),*qwen_args(port)],env,card=card,port=port,key=key)
        t["r"]["preflight"]=pre;self.services[card]=t;self.peak_replicas=max(self.peak_replicas,len(self.services));self.record(t);return True
    def retire_service(self,card,status,reason):
        t=self.services.pop(card);(X/"configs/qwen_endpoints"/(t["r"]["name"]+".json")).unlink(missing_ok=True);self.finish(t,status,reason)
        if status=="FAIL":self.failures+=1
    def service_ready(self,t):
        if t["ready"]:return
        if time.monotonic()-t["probe"]<2:return
        t["probe"]=time.monotonic()
        req=urllib.request.Request(f"http://127.0.0.1:{t['port']}/v1/models",headers={"Authorization":"Bearer "+t["key"]})
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req,timeout=.8) as f:p=json.loads(f.read())
            if not any(a.get("id")=="qwen/qwen3.8-27b" for a in p.get("data",[])):return
            secret_file(X/"configs/qwen_endpoints"/(t["r"]["name"]+".json"),{"base_url":f"http://127.0.0.1:{t['port']}/v1","api_key":t["key"],"model":"qwen/qwen3.8-27b"})
            t["ready"]=True;t["r"]["ready_at"]=now();self.record(t);self.event("QWEN_READY",card=t["r"]["card"])
        except (OSError,ValueError,KeyError):pass
    def start_case(self,j):
        assert not terminal(j) and j["id"] not in self.cpu
        self.attempts[j["id"]]=self.attempts.get(j["id"],0)+1
        self.cpu[j["id"]]=self.spawn(self.name("case"),["bash",str(X/"scripts/p4_env.sh"),"cvm","python",str(X/"scripts/cvm_coding.py"),j["id"]],{**os.environ,"CUDA_VISIBLE_DEVICES":""},job=j["id"])
        self.peak_cases=max(self.peak_cases,len(self.cpu))
    def check(self,s):
        ps=table()
        for card,t in list(self.services.items()):
            r=t["r"];members=t["owner"].members(ps)
            if not readable(s,card):
                self.event("GPU_CARD_UNREADABLE_YIELD",card=card,details=s.get("read_errors",{}));self.retire_service(card,"YIELDED","assigned card unreadable");continue
            g=next(a for a in s["gpus"] if a["index"]==card);r["peak_mib"]=max(r["peak_mib"],g["used_mib"])
            if t["p"].poll() is not None:
                tail=Path(r["log"]).read_text(errors="replace")[-4000:];lost=t["p"].returncode==75 or "YIELD_BEFORE_CUDA" in tail
                self.retire_service(card,"YIELDED" if lost else "FAIL","admission race" if lost else f"server exit {t['p'].returncode}");continue
            c=conflict(s,card,members)
            if g["uuid"]!=r["preflight"]["uuid"]:c={"device_identity_changed":True}
            d,n=classify_guard(c,t["streak"]);t["streak"]=n
            if d=="DRIVER_INIT_JITTER":r["driver_jitter_observations"]=r.get("driver_jitter_observations",0)+1
            if d.startswith("YIELD_"):
                self.event("YIELD_GPU",card=card,decision=d,details=c);self.retire_service(card,"YIELDED",d)
                if d=="YIELD_FOREIGN":self.cooldown[card]=time.monotonic()+120
                if d=="YIELD_UNATTRIBUTED":
                    self.unknown_yields+=1;self.cooldown[card]=time.monotonic()+90
                    if self.unknown_yields>=5:raise RuntimeError("circuit breaker for unattributed memory yields")
                continue
            self.service_ready(t)
            if not t["ready"] and time.monotonic()-t["start"]>900:self.retire_service(card,"FAIL","Qwen startup timed out")
        for jid,t in list(self.cpu.items()):
            m=t["owner"].members(ps)
            if any(a["pid"] in m for a in s["compute_apps"]):self.finish(t,"FAIL","CPU-only CVM process opened GPU context");self.cpu.pop(jid);raise RuntimeError("CPU renderer GPU guard")
            if t["p"].poll() is not None:
                self.finish(t,"PASS" if t["p"].returncode==0 else "FAIL","case process exit");self.cpu.pop(jid)
                j=next(j for j in self.jobs if j["id"]==jid)
                if not terminal(j) and self.attempts[jid]>=2:
                    from coding_model import aggregate
                    base=X/"artifacts/coding"/jid
                    ck=read_maybe(base/"checkpoint.json");write(coding_path(j),{**j,"status":"FAIL","error":"two technical worker exits without terminal result","model_cost":aggregate(base/"turns"),"wall_seconds":ck.get("active_wall_seconds"),"finished_at":now()})
        if self.router and self.router["p"].poll() is not None:raise RuntimeError("local Qwen router exited unexpectedly")
    def report(self,s,force=False):
        if not force and time.monotonic()-self.last<5:return
        self.last=time.monotonic();done=sum(terminal(j) for j in self.jobs)
        z={"status":"RUNNING" if self.services else "WAITING_FOR_IDLE","at":now(),"phase":"CVM_CODING","planned_new":12,"delivered":0,"coding_terminal":done,"coding_pass":sum(read_maybe(coding_path(j)).get("status")=="PASS" for j in self.jobs),"active":[t["r"] for t in self.services.values()],"cpu_active":[{"id":k,"pid":t["p"].pid,"progress":read_maybe(X/"artifacts/coding"/k/"progress.json")} for k,t in self.cpu.items()],"idle_cards":[g["index"] for g in idle(s) if g["index"] not in self.services] if s else [],"gpu_snapshot":s,"excluded_cards":[6]}
        write(R/"coding_supervisor.json",z);write(R/"supervisor.json",z)
        for t in self.services.values():self.record(t)
    def scale_down(self,target):
        # Do not hold surplus cards for a long tail. Stop admitting requests
        # to an idle replica, then wait for a *later* router state to prove it
        # is drained before retiring its owned process group.
        path=R/"qwen_router.json";state=read_maybe(path);mtime=path.stat().st_mtime if path.exists() else 0
        for card,t in list(self.services.items()):
            if t.get("draining_at") and mtime>t["draining_at"] and state.get("active",{}).get(t["r"]["name"],0)==0:
                self.retire_service(card,"PASS","idle replica drained and released")
        excess=max(0,len(self.services)-sum(bool(t.get("draining_at")) for t in self.services.values())-target)
        for card,t in list(self.services.items()):
            if not excess:break
            if t.get("draining_at"):continue
            if not t["ready"]:
                self.retire_service(card,"PASS","surplus unready replica");excess-=1;continue
            if state.get("active",{}).get(t["r"]["name"],0)!=0:continue
            (X/"configs/qwen_endpoints"/(t["r"]["name"]+".json")).unlink(missing_ok=True)
            t["draining_at"]=time.time();t["r"]["draining_at"]=now();excess-=1
            self.record(t);self.event("DRAIN_IDLE_REPLICA",card=card)
    def run(self):
        self.start_router()
        while True:
            if (R/"STOP").exists():raise KeyboardInterrupt("STOP marker")
            try:s=snapshot()
            except Exception as e:
                self.event("GPU_QUERY_FAIL_CLOSED",error=str(e))
                for c in list(self.services):self.retire_service(c,"YIELDED","unreadable inventory")
                time.sleep(5);continue
            self.check(s);unfinished=[j for j in self.jobs if not terminal(j)]
            if not unfinished:break
            if self.failures>=6 and not self.services:raise RuntimeError("six real Qwen startup failures; preserve coding checkpoints")
            # Use every truly idle allowed card (at most seven), distribute 12
            # independent jobs across them; drain surplus replicas in the tail.
            # Each admitted card has two nvidia-smi confirmations and an
            # independent still-idle check at the entry point.
            target=min(7,max(1,len(unfinished)))
            self.scale_down(target)
            for g in idle(s):
                card=g["index"]
                if len(self.services)>=target:break
                if card in self.services or time.monotonic()<self.cooldown.get(card,0):continue
                if memory_available_gib()<100:break
                try:
                    self.start_service(card)
                except (OSError,ValueError,subprocess.SubprocessError) as e:
                    self.event("admission_retry",card=card,error=str(e))
                try:next_snapshot=snapshot()
                except Exception as e:
                    self.event("GPU_QUERY_FAIL_CLOSED",error=str(e))
                    for c in list(self.services):self.retire_service(c,"YIELDED","unreadable inventory during admission")
                    break
                self.check(next_snapshot)
            ready=sum(t["ready"] and not t.get("draining_at") for t in self.services.values())
            if ready and (X/"configs/qwen_endpoint.json").exists():
                for j in unfinished:
                    if j["id"] not in self.cpu and len(self.cpu)<min(12,max(2,ready*2)):self.start_case(j)
            self.report(s)
            time.sleep(1 if self.services or self.cpu else 5)
    def cleanup(self):
        for jid,t in list(self.cpu.items()):self.finish(t,"YIELDED","controller cleanup");self.cpu.pop(jid)
        for c in list(self.services):self.retire_service(c,"PASS","coding finished or stopped")
        if self.router:
            write(R/"qwen_router_shutdown.json",{"shutdown":True,"at":now()});self.finish(self.router,"PASS","coding router shutdown");self.router=None
        (X/"configs/qwen_endpoint.json").unlink(missing_ok=True)
        for p in (X/"configs/qwen_endpoints").glob("*.json"):p.unlink()
        remain=[];s=None;verified=False;leased={t["r"]["card"] for t in self.records if t["r"]["card"] is not None}
        for _ in range(12):
            for o in self.owners:
                if o.members():o.stop()
            try:
                s=snapshot();ps=table();m={}
                for o in self.owners:m.update(o.members(ps))
                recorded=set(m)
                for o in self.owners:
                    for z in o.known.values():
                        current=ident(z.pid)
                        if current is None or current.key==z.key:recorded.add(z.pid)
                remain=[a for a in s["compute_apps"] if a["pid"] in recorded]
                verified=release_verified(s,leased,recorded)
                if not remain and verified:break
            except Exception:s=None
            time.sleep(2)
        z={"status":"PASS" if s and not remain and verified else "FAIL","remaining_own_compute":remain,"verified_leased_cards":sorted(leased),"snapshot":s,"at":now(),"excluded_cards":[6]};write(R/"coding_gpu_release.json",z);return z
def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="" and read(R/"cpu_coding_ready.json")["status"]=="PASS" and read(R/"cpu_cvm_full_smoke.json")["status"]=="PASS"
    from gpu_helpers import BINDING
    qa=read(R/"gpu_monitor_cpu_audit.json")
    assert qa["status"]=="PASS" and sha(BINDING)==qa["binding_sha256"]
    prior=read(X.parent/"20261204-p8-v32-main20"/"reports/controller_done.json");assert prior["status"] in ("COMPLETE","PARTIAL") and prior["gpu_release"]=="PASS"
    lock=(X/"logs/coding_supervisor.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    jobs=read(X/"configs/coding_jobs.json");assert len(jobs)==12
    provenance=read(X/"configs/source_provenance.json")
    assert provenance["status"]=="PASS" and sha(X/"configs/source_provenance.json")==read(R/"cpu_coding_ready.json")["source_provenance_sha256"]
    for name,h in provenance["source_hashes"].items():assert sha(name)==h,"immutable CVM source changed: "+name
    for j in jobs:
        base=X/"artifacts/coding"/j["id"]
        for name,h in provenance["workspace_initial_hashes"][j["id"]].items():
            # On initial entry every file must match the CPU-prepared workspace;
            # on resume retain intentional scene edits, but not instruction edits.
            if (base/"checkpoint.json").exists() and name.startswith("case/"):continue
            assert sha(base/"workspace"/name)==h,"coding workspace input changed: "+j["id"]+"/"+name
    C=Coding(jobs);error=None
    (X/"logs/coding_supervisor.pid").write_text(str(os.getpid()))
    def stop(*args):raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    try:C.run()
    except BaseException as e:error=err(e);C.event("fatal",error=error)
    finally:
        release=C.cleanup();n=sum(terminal(j) for j in jobs);passed=sum(read_maybe(coding_path(j)).get("status")=="PASS" for j in jobs)
        z={"status":"PASS" if not error and n==12 and release["status"]=="PASS" else "BLOCKED","planned":12,"terminal":n,"coding_pass":passed,"at":now(),"started_at":C.started_at,"supervisor_wall_seconds":time.monotonic()-C.wall_start,"peak_live_replicas":C.peak_replicas,"peak_parallel_cases":C.peak_cases,"launches":len(C.records),"gpu_release":release["status"],"error":error}
        write(R/"coding_done.json",z);print(z,flush=True)
        return 0 if z["status"]=="PASS" else 1
if __name__=="__main__":raise SystemExit(main())
