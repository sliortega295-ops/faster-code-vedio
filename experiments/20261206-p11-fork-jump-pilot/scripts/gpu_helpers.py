"""Strict nvidia-smi admission + independent read-only NVML ownership monitoring.
A blocked external device cannot invalidate another device's fresh inventory.
GPU 6 is permanently excluded from admission, never allocated or signaled.
"""
from common import *
import csv,io,threading,sys,importlib.util,math
ALLOWED=(1,2,3,4,5,7)
ALL=set(range(8))
BINDING=D/"envs/qwen/lib/python3.10/site-packages/pynvml.py"
FRESH_SECONDS=2.0
def lines(raw):
    return [tuple(x.strip() for x in r) for r in csv.reader(io.StringIO(raw)) if r and any(x.strip() for x in r)]
def parse_snapshot(gpu,apps,expected=ALL):
    expected=set(expected);gr=[]
    for row in lines(gpu):
        if len(row)!=4 or not row[0].isdigit() or not row[1].startswith("GPU-") or not row[2].isdigit() or not row[3].isdigit():raise ValueError("unreadable GPU inventory")
        i,u,m,util=int(row[0]),row[1],int(row[2]),int(row[3])
        if not 0<=util<=100:raise ValueError("invalid utilization")
        gr.append(dict(index=i,uuid=u,used_mib=m,util_pct=util))
    if len(gr)!=len(expected) or {g["index"] for g in gr}!=expected or len({g["uuid"] for g in gr})!=len(expected):raise ValueError("incomplete physical inventory")
    gg={r["uuid"] for r in gr};ar=[]
    for row in lines(apps):
        if row==("No running processes found",):continue
        if len(row)!=3 or row[0] not in gg or not row[1].isdigit() or int(row[1])<=0:raise ValueError("unreadable compute-process inventory")
        ar.append(dict(uuid=row[0],pid=int(row[1]),used_mib=int(row[2]) if row[2].isdigit() else None))
    return {"at":now(),"source":"nvidia-smi","gpus":sorted(gr,key=lambda x:x["index"]),"compute_apps":ar,"unreadable_cards":[]}
def smi_card(card):
    assert card in ALL
    base=["nvidia-smi","-i",str(card)]
    opt="--format=csv,noheader,nounits"
    g=subprocess.check_output(base+["--query-gpu=index,uuid,memory.used,utilization.gpu",opt],text=True,timeout=8)
    a=subprocess.check_output(base+["--query-compute-apps=gpu_uuid,pid,used_gpu_memory",opt],text=True,timeout=8)
    return parse_snapshot(g,a,{card})
def idle(s):
    occupied={a["uuid"] for a in s["compute_apps"]}
    return [r for r in s["gpus"] if r["index"] in ALLOWED and r["used_mib"]==0 and r["util_pct"]==0 and r["uuid"] not in occupied and r["index"] not in s.get("unreadable_cards",[])]
def readable(s,card):
    return card not in s.get("unreadable_cards",[]) and any(g["index"]==card for g in s["gpus"])
def mib(x):
    # NVML v2 excludes reserved bytes, as does nvidia-smi memory.used. Ceil,
    # never floor a nonzero byte count to zero. Not-available stays unknown.
    return (x+2**20-1)//2**20 if type(x)==int and 0<=x<2**64-1 else None
def text_uuid(x):return x.decode() if isinstance(x,bytes) else x
class DeviceSampler:
    def __init__(self,wanted):
        self.wanted=set(wanted);self.values={};self.errors={};self.lock=threading.Condition()
        threading.Thread(target=self.start,daemon=True,name="guard-nvml-init").start()
    def start(self):
        try:
            spec=importlib.util.spec_from_file_location("_stage_guard_nvml",BINDING)
            n=importlib.util.module_from_spec(spec);sys.modules[spec.name]=n;spec.loader.exec_module(n);n.nvmlInit()
            assert n.nvmlDeviceGetCount()==8
            for i in self.wanted:threading.Thread(target=self.sample_card,args=(n,i),daemon=True,name=f"guard-gpu{i}").start()
        except BaseException as e:
            with self.lock:
                for i in self.wanted:self.errors[i]=str(e)
                self.lock.notify_all()
    def sample_card(self,n,i):
        while True:
            try:
                h=n.nvmlDeviceGetHandleByIndex(i);u=text_uuid(n.nvmlDeviceGetUUID(h));m=n.nvmlDeviceGetMemoryInfo(h,version=n.nvmlMemory_v2);util=int(n.nvmlDeviceGetUtilizationRates(h).gpu)
                ps=n.nvmlDeviceGetComputeRunningProcesses(h)
                used=mib(m.used);assert used is not None and isinstance(u,str) and u.startswith("GPU-") and 0<=util<=100
                apps=[{"uuid":u,"pid":int(p.pid),"used_mib":mib(p.usedGpuMemory)} for p in ps];assert all(a["pid"]>0 for a in apps)
                g={"index":i,"uuid":u,"used_mib":used,"util_pct":util}
                with self.lock:
                    self.values[i]=(time.monotonic(),g,apps);self.errors.pop(i,None);self.lock.notify_all()
            except BaseException as e:
                with self.lock:
                    self.values.pop(i,None);self.errors[i]=str(e);self.lock.notify_all()
            time.sleep(.35)
    def snapshot(self,wait=2.5):
        until=time.monotonic()+wait
        with self.lock:
            while True:
                cur=time.monotonic();v={i:a for i,a in self.values.items() if cur-a[0]<=FRESH_SECONDS}
                if set(v)==self.wanted or cur>=until or all(i in v or i in self.errors for i in self.wanted):break
                self.lock.wait(min(.15,max(0,until-cur)))
            missing=sorted(self.wanted-set(v))
            if not v:raise RuntimeError("No fresh per-device GPU inventory: "+str(self.errors)[:600])
            return {"at":now(),"source":"NVML per-device live read","gpus":[dict(v[i][1]) for i in sorted(v)],"compute_apps":[dict(a) for i in sorted(v) for a in v[i][2]],"unreadable_cards":missing,"age_ms":{str(i):round((cur-v[i][0])*1000,1) for i in v},"read_errors":{str(i):self.errors.get(i,"stale or blocked query") for i in missing}}
_SAMPLER=None;_LOCK=threading.Lock()
def snapshot():
    global _SAMPLER
    cvd=os.environ.get("CUDA_VISIBLE_DEVICES","")
    single=int(cvd) if cvd.isdigit() and int(cvd) in ALLOWED else None
    # In a child, check only its assigned physical card before opening CUDA.
    # Parent admission was independently verified by nvidia-smi twice.
    if single is not None:
        try:return smi_card(single)
        except Exception as e:print(now(),"YIELD_BEFORE_CUDA unreadable card",single,str(e),flush=True);raise SystemExit(75)
    with _LOCK:
        if _SAMPLER is None:_SAMPLER=DeviceSampler(ALL)
        s=_SAMPLER
    return s.snapshot()
def confirmed_idle(card,delay=.6):
    assert card in ALLOWED
    try:
        a=smi_card(card);g={r["index"]:r for r in idle(a)}.get(card)
        if g is None:return None
        time.sleep(delay)
        b=smi_card(card);h={r["index"]:r for r in idle(b)}.get(card)
        if not h or h["uuid"]!=g["uuid"]:return None
        monitor=snapshot()
        if card not in {r["index"] for r in idle(monitor) if r["uuid"]==g["uuid"]}:return None
        return {"first":a,"second":b,"uuid":g["uuid"],"fresh_monitor_at":monitor["at"]}
    except (OSError,ValueError,subprocess.SubprocessError,RuntimeError):return None
def admissible_while_running(card,poll,delay=.6):
    # Admission queries can block in nvidia-smi. Keep checking current worker
    # ownership concurrently; no GPU work starts from this read-only thread.
    assert card in ALLOWED
    state={};done=threading.Event()
    def work():
        try:state["result"]=confirmed_idle(card,delay)
        except BaseException as e:state["error"]=e
        finally:done.set()
    threading.Thread(target=work,daemon=True,name=f"guard-admit-{card}").start()
    while not done.wait(.35):poll()
    poll()
    if "error" in state:raise RuntimeError(str(state["error"]))
    return state.get("result")
def admit(card,allow_own=False,initial_proof=None):
    assert card in ALLOWED and os.environ.get("CUDA_VISIBLE_DEVICES")==str(card)
    # The FIRST worker-side admission is always strict 0/0/no compute apps;
    # retry a processless driver-query transient without doing CUDA work.
    # After that verified admission, importing torch/diffusers may initialize
    # the driver and temporarily account 1-4 MiB before registering a PID.
    # That is a running owned lease, not preexisting external occupancy.
    if allow_own:
        assert initial_proof and card in {r["index"] for r in idle(initial_proof)}
        uuid0=next(g["uuid"] for g in idle(initial_proof) if g["index"]==card)
    else:uuid0=None
    deadline=time.monotonic()+12
    while True:
        s=snapshot()
        if card in {r["index"] for r in idle(s)}:return s
        if not readable(s,card):break
        g=next(r for r in s["gpus"] if r["index"]==card)
        apps=[a for a in s["compute_apps"] if a["uuid"]==g["uuid"]]
        foreign=[a for a in apps if a["pid"]!=os.getpid()]
        if foreign or (uuid0 and g["uuid"]!=uuid0):break
        if allow_own and apps and not foreign:return s
        if not apps and g["used_mib"]<=16 and g["util_pct"]==0:
            if allow_own:
                print(now(),"POST_STRICT_ADMISSION_DRIVER_INIT_JITTER",card,g["used_mib"],flush=True)
                return s
            if time.monotonic()<deadline:
                time.sleep(.4)
                continue
        break
    print(now(),"YIELD_BEFORE_CUDA",card,flush=True);raise SystemExit(75)
def release_verified(s,leased,recorded_pids):
    if not s or not all(readable(s,i) for i in leased):return False
    # No process with a recorded stage identity may remain. If a leased device
    # has no listed process, wait for allocations/utilization to clear as well;
    # only documented tiny no-PID driver jitter is admissible at cleanup.
    if any(a["pid"] in recorded_pids for a in s["compute_apps"]):return False
    for g in s["gpus"]:
        if g["index"] not in leased:continue
        apps=[a for a in s["compute_apps"] if a["uuid"]==g["uuid"]]
        if not apps and (g["used_mib"]!=0 or g["util_pct"]!=0):return False
    return True
