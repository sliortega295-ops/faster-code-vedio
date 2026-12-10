"""P12 only: strict idle leases, Qwen replicas, smoke -> arms -> blind -> release.
No H3 code path. Every signal targets verified birth-identity-owned processes.
"""
from common import *
from gpu_helpers import ALLOWED,admissible_while_running,snapshot,idle,smi_card,readable
from owned_process import Owned,ident,table,classify_guard
import argparse,sys,threading,signal,socket,secrets,urllib.request,fcntl
from dataclasses import asdict
from pathlib import Path
R=X/"reports";R.mkdir(exist_ok=True)
END=X/"configs/endpoints";END.mkdir(exist_ok=True)
MAX_CARDS=4
SMI_INTERVAL=4.0
def freeport():
    with socket.socket() as s:s.bind(("127.0.0.1",0));return s.getsockname()[1]
def secure(path,data):
    tmp=path.with_name(path.name+".partial")
    fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    with os.fdopen(fd,"w") as f:json.dump(data,f)
    tmp.replace(path)
def say(*x):print(now(),*x,flush=True)
def conflict_owned(s,card,o,uuid):
    # nvidia-smi can retain the *already exited* just-verified owned PID.
    # Never treat a live reused PID as owned, never signal a PID from NVML.
    if not readable(s,card):return None
    g=next(x for x in s["gpus"] if x["index"]==card)
    ps=table();members=o.members(ps);known_pids={i.pid for i in o.known.values()}
    def mine(pid):
        if pid in members:return True
        i=ident(pid)
        if i is None:return pid in known_pids
        # Refresh the process tree if a just spawned engine registered after table().
        return pid in o.members()
    apps=[a for a in s["compute_apps"] if a["uuid"]==g["uuid"]]
    foreign=[a for a in apps if not mine(a["pid"])]
    wrong=[a for a in s["compute_apps"] if a["uuid"]!=g["uuid"] and a["pid"] in members]
    unexplained=not apps and (g["used_mib"]!=0 or g["util_pct"]!=0)
    changed=g["uuid"]!=uuid
    if foreign or wrong or unexplained or changed:return {"foreign_apps":foreign,"wrong_device_own":wrong,"unexplained_nonzero":bool(unexplained),"device_identity_changed":changed,"gpu":g}
    return None
class Replica:
    def __init__(self,card,proof,seq):
        self.card=card;self.proof=proof;self.id=f"gpu{card}_{seq:03d}";self.uuid=proof["uuid"];self.ready=False;self.started=time.monotonic();self.streak=0;self.smi_streak=0;self.last_seen=time.monotonic();self.stop_read=threading.Event();self.ready_probe=False;self.smi_sample=None;self.marker=END/(self.id+".json")
        pt=freeport();key=secrets.token_hex(24);self.base=f"http://127.0.0.1:{pt}/v1";self.ep={"id":self.id,"gpu":card,"base":self.base,"key":key}
        args=["serve",str(D/"models/Qwen3.8-27B"),"--host","127.0.0.1","--port",str(pt),"--api-key",key,"--served-model-name","qwen/qwen3.8-27b","--tensor-parallel-size","1","--gpu-memory-utilization","0.88","--max-model-len","65536","--max-num-seqs","12","--max-num-batched-tokens","16384","--enforce-eager","--reasoning-parser","qwen3","--gdn-prefill-backend","triton","--skip-mm-profiling","--limit-mm-per-prompt",json.dumps({"image":40,"video":2}),"--media-io-kwargs",json.dumps({"video":{"num_frames":-1}}),"--mm-processor-cache-gb","2","--enable-prompt-tokens-details","--enable-auto-tool-choice","--tool-call-parser","qwen3_xml"]
        rel=Path("artifacts/tmp")/("q_"+hashlib.sha256(self.id.encode()).hexdigest()[:10]);(X/rel).mkdir(parents=True,exist_ok=True)
        env={**os.environ,"CUDA_VISIBLE_DEVICES":str(card),"VLLM_USE_FLASHINFER_SAMPLER":"0","VLLM_RPC_BASE_PATH":str(rel)}
        log=X/"logs"/f"{self.id}_vllm.log"
        # Use actual frozen Qwen Python; no other CUDA-visible device.
        cmd=[sys.executable,str(X/"scripts/qwen_entry.py"),str(card),*args]
        with log.open("w") as f:p=subprocess.Popen(cmd,cwd=X,env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        self.owned=Owned(p);self.p=p
        write(R/"gpu_leases"/(self.id+".json"),{"id":self.id,"gpu":card,"proof":proof,"root":asdict(self.owned.root),"at":now(),"purpose":"Qwen3.8-27B only","cuda_visible_devices":str(card)})
        threading.Thread(target=self.read_smi,daemon=True,name="smi_"+self.id).start()
        threading.Thread(target=self.check_ready,daemon=True,name="ready_"+self.id).start()
        say("LEASE",self.id,"strict idle; PID",p.pid)
    def read_smi(self):
        while not self.stop_read.wait(SMI_INTERVAL):
            try:self.smi_sample=(time.monotonic(),smi_card(self.card))
            except Exception as e:self.smi_sample=(time.monotonic(),None)
    def check_ready(self):
        while not self.stop_read.wait(1):
            if self.p.poll() is not None:return
            try:
                req=urllib.request.Request(self.base+"/models",headers={"Authorization":"Bearer "+self.ep["key"]})
                with urllib.request.urlopen(req,timeout=2) as f:z=json.load(f)
                if any(x["id"]=="qwen/qwen3.8-27b" for x in z["data"]):
                    self.ready_probe=True;return
            except Exception:pass
    def stop(self,why):
        self.marker.unlink(missing_ok=True);self.stop_read.set()
        say("STOP_REPLICA",self.id,why)
        self.owned.stop(grace=3.0)
        write(R/"gpu_releases"/(self.id+".json"),{"gpu":self.card,"id":self.id,"why":why,"at":now(),"known":self.owned.descriptions(),"live":list(self.owned.members()),"returncode":self.p.poll()})
class Controller:
    def __init__(self):
        self.active={};self.all=[];self.recent={};self.seq=6 if (R/"recovery_smoke_logging/stage_done.json").exists() else 0;self.errors=[];self.closed=False;self.child=None;self.start=time.monotonic();self.phase="START";self.last_status=0;self.no_ready_since=None;self.lease_attempts={i:0 for i in ALLOWED}
        self.lk=open(R/"controller.lock","w")
        fcntl.flock(self.lk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        # Fail closed: never remove an existing marker from another live stage.
        if list(END.glob("*.json")):raise RuntimeError("existing endpoint markers; inspect ownership before restarting")
        write(R/"controller_pid.json",{"pid":os.getpid(),"identity":asdict(ident(os.getpid())),"at":now()})
    def status(self,force=False):
        if force or time.monotonic()-self.last_status>=5:
            self.last_status=time.monotonic()
            write(R/"progress.json",{"at":now(),"phase":self.phase,"active_replicas":[{"id":q.id,"card":q.card,"ready":q.ready,"pid":q.p.pid} for q in self.active.values()],"leased_cards":sorted(set(q.card for q in self.all)),"arms_done":len(list((R/"arms").glob("*.json"))),"blind_unique_done":len(list((R/"blind_unique").glob("*.json"))),"elapsed_seconds":time.monotonic()-self.start})
    def stop_one(self,card,why,detail=None):
        q=self.active.pop(card);q.stop(why);self.recent[card]=time.monotonic()+20
        self.errors.append({"replica":q.id,"at":now(),"why":why,"detail":detail})
        write(R/"gpu_guard_events.json",self.errors)
    def guard(self):
        if (R/"STOP").exists():raise KeyboardInterrupt("STOP marker")
        if not self.active:return
        try:s=snapshot()
        except Exception:s=None
        for card,q in list(self.active.items()):
            if s and readable(s,card):
                q.last_seen=time.monotonic();c=conflict_owned(s,card,q.owned,q.uuid);decision,q.streak=classify_guard(c,q.streak)
                if decision.startswith("YIELD"):
                    self.stop_one(card,decision,c);continue
            elif time.monotonic()-q.last_seen>4:
                self.stop_one(card,"YIELD_MONITOR_UNREADABLE");continue
            if q.smi_sample is not None:
                stamp,ss=q.smi_sample;q.smi_sample=None
                if ss and time.monotonic()-stamp<3.0:
                    c=conflict_owned(ss,card,q.owned,q.uuid);dec,q.smi_streak=classify_guard(c,q.smi_streak)
                    if dec.startswith("YIELD"):
                        self.stop_one(card,"SMI_"+dec,c);continue
            if q.p.poll() is not None:
                self.stop_one(card,"REPLICA_EXIT",{"rc":q.p.returncode});continue
            if not q.ready and q.ready_probe:
                q.ready=True;secure(q.marker,q.ep);say("QWEN_READY",q.id,round(time.monotonic()-q.started,1))
            elif not q.ready and time.monotonic()-q.started>420:
                self.stop_one(card,"QWEN_STARTUP_TIMEOUT");continue
        self.status()
    def fill(self):
        if self.closed or len(self.active)>=MAX_CARDS:return
        try:s=snapshot()
        except Exception:return
        for h in idle(s):
            if len(self.active)>=MAX_CARDS or self.closed:break
            i=h["index"]
            if i in self.active or self.recent.get(i,0)>time.monotonic() or self.lease_attempts[i]>=3:continue
            proof=admissible_while_running(i,self.guard)
            if not proof:continue
            self.seq+=1;self.lease_attempts[i]+=1
            q=Replica(i,proof,self.seq);self.active[i]=q;self.all.append(q);self.guard()
    def run_child(self,name,script,args=()):
        self.phase=name;self.status(True);say("STAGE",name)
        with (X/"logs"/(name+".log")).open("a") as log:
            p=subprocess.Popen([sys.executable,str(X/"scripts"/script),*args],cwd=X,env={**os.environ,"CUDA_VISIBLE_DEVICES":""},stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        self.child=Owned(p)
        t=time.monotonic();last_fill=0
        while p.poll() is None:
            self.guard()
            if time.monotonic()-last_fill>=10:
                self.fill();last_fill=time.monotonic()
            if any(q.ready for q in self.active.values()):self.no_ready_since=None
            elif self.no_ready_since is None:self.no_ready_since=time.monotonic()
            elif time.monotonic()-self.no_ready_since>1800:raise RuntimeError("No safe ready Qwen replica for 30 minutes")
            time.sleep(.35)
        rc=p.wait();self.child.stop(grace=.5);self.child=None;self.status(True)
        if rc!=0:raise RuntimeError(f"{name} exited {rc}; inspect {X/'logs'/(name+'.log')}")
        say("STAGE_DONE",name,round(time.monotonic()-t,1))
    def cleanup(self):
        self.closed=True;self.phase="CLEANUP";self.status(True)
        if self.child:self.child.stop();self.child=None
        for i,q in list(self.active.items()):
            q.stop("P12_TERMINAL_CLEANUP");self.active.pop(i,None)
        # Recheck all previously leased identities (including yielded replicas).
        for q in self.all:
            if q.owned.members():q.owned.stop(grace=1)
        for f in END.glob("*.json"):f.unlink(missing_ok=True)
        prior=R/"recovery_smoke_logging/cleanup.json";prior_clean=read(prior) if prior.exists() else {};cards=sorted(set(q.card for q in self.all)|set(prior_clean.get("leased_cards",[])));strict={};last={};own_live=[]
        for _ in range(90):
            own_live=[asdict(z) for q in self.all for z in q.owned.members().values()]
            for card in cards:
                try:
                    a=smi_card(card);g=a["gpus"][0];last[card]=a
                    strict[card]=(g["used_mib"]==0 and g["util_pct"]==0 and not a["compute_apps"])
                except Exception:strict[card]=False
            if not own_live and all(strict.get(i,False) for i in cards):break
            if not own_live and all(strict.get(i,False) or (last.get(i,{}).get("compute_apps") and all(ident(a["pid"]) is not None for a in last[i]["compute_apps"])) for i in cards):break
            time.sleep(1)
        # Explicitly distinguish unrelated users reoccupying cards from our cleanup.
        own_ids={z.key for q in self.all for z in q.owned.known.values()}
        owned_gpu_apps=[a for s in last.values() for a in s["compute_apps"] if ident(a["pid"]) is not None and ident(a["pid"]).key in own_ids]
        zero=all(strict.get(i,False) for i in cards)
        z={"status":"PASS" if not own_live and not owned_gpu_apps and zero else "FAIL" if own_live or owned_gpu_apps else "FOREIGN_OR_NONZERO_AFTER_OWN_RELEASE","at":now(),"leased_cards":cards,"strict_zero_all_leased":zero,"all_own_processes_gone":not own_live,"own_live":own_live,"owned_gpu_apps":owned_gpu_apps,"per_card_nvidia_smi":last,"zero_by_card":strict,"permanent_excluded":[0,6],"foreign_processes_never_signaled":True,"previous_launch_cleanup":prior_clean.get("status"),"previous_launch_owned_processes_gone":prior_clean.get("all_own_processes_gone")}
        write(R/"cleanup.json",z);say("CLEANUP",z["status"],strict);return z
    def run(self):
        success=False;error=None
        try:
            self.phase="WAIT_SAFE_IDLE";self.fill()
            until=time.monotonic()+1800;start_wait=time.monotonic()
            while not any(q.ready for q in self.active.values()):
                self.guard();self.fill();self.status()
                if time.monotonic()>=until:raise TimeoutError("no ready Qwen service after 30 minutes")
                time.sleep(1)
            if (R/"smoke_gate.json").exists() and read(R/"smoke_gate.json")["status"]=="PASS":
                say("REUSE_VERIFIED_SMOKE_GATE", "No repeat API calls")
            else:self.run_child("smoke","p12_smoke.py")
            assert read(R/"smoke_gate.json")["status"]=="PASS"
            self.run_child("arms","p12_run_arms.py",("--workers","16"))
            assert len(list((R/"arms").glob("*.json")))==100
            self.run_child("blind","p12_blind_eval.py",("--workers","16"))
            assert len([x for x in read(R/"blind_mapping.json")["links"] if x["kind"]=="main"])==120
            success=True
        except BaseException as e:
            error=err(e);say("FAIL",error["message"]);write(R/"controller_error.json",error)
        finally:
            clean=self.cleanup()
            from p12_freeze import verify
            integ=verify()
            if success:
                self.phase="REPORT";self.status(True)
                env={**os.environ,"CUDA_VISIBLE_DEVICES":"","MPLCONFIGDIR":str(X/"artifacts/cache/matplotlib")}
                with (X/"logs/report.log").open("w") as f:
                    rc=subprocess.run(["/usr/bin/python3",str(X/"scripts/p12_report.py")],cwd=X,env=env,stdout=f,stderr=subprocess.STDOUT).returncode
                if rc:success=False;error={"message":"report generation failed, see logs/report.log"}
            eval_ok=success and read(R/"blind_mapping.json")["status"]=="PASS"
            status="PASS" if success and eval_ok and clean["status"]=="PASS" and integ["status"]=="PASS" else "PARTIAL" if success else "FAIL"
            self.phase="DONE";self.status(True)
            prior=R/"recovery_smoke_logging/controller_pid.json"
            total_elapsed=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(read(prior)["at"])).total_seconds() if prior.exists() else time.monotonic()-self.start
            write(R/"stage_done.json",{"status":status,"at":now(),"elapsed_seconds":time.monotonic()-self.start,"elapsed_total_since_first_launch":total_elapsed,"no_h3":True,"arms":len(list((R/"arms").glob("*.json"))),"blind_unique":len(list((R/"blind_unique").glob("*.json"))),"cleanup":clean["status"],"input_integrity":integ["status"],"error":error})
            say("STAGE_DONE",status)
        return int(not success)
def main():
    assert os.environ.get("CUDA_VISIBLE_DEVICES","")=="" and tuple(ALLOWED)==(1,2,3,4,5,7)
    def stop(*_):raise KeyboardInterrupt("owned controller received stop")
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    return Controller().run()
if __name__=="__main__":raise SystemExit(main())
