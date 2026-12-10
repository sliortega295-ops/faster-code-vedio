"""P3 restricted renderer subprocess. Landlock ABI 4 + seccomp; no host project reads."""
from common import *
import ctypes as C,errno,struct,argparse,socket,signal,fcntl
from gpu_helpers import snapshot,idle
LIB=C.CDLL(None,use_errno=True);ABI=LIB.syscall(444,0,0,1)
READ_EXEC=1|4|8
HANDLED=(1<<15)-1
RW=HANDLED & ~(1<<6) & ~(1<<11) # forbid making char/block devices
FILE_RW=1|2|4|(1<<14)
class RuleSet(C.Structure):_fields_=[("handled_access_fs",C.c_uint64),("handled_access_net",C.c_uint64)]
class PathRule(C.Structure):
 _pack_=1;_fields_=[("allowed_access",C.c_uint64),("parent_fd",C.c_int32)]
class PortRule(C.Structure):_fields_=[("allowed_access",C.c_uint64),("port",C.c_uint64)]
def checked(n):
 if n<0:raise OSError(C.get_errno(),os.strerror(C.get_errno()))
 return n
def apply_landlock(workspace,read_paths,write_paths,port):
 assert ABI>=4,("Landlock ABI >=4 required",ABI)
 a=RuleSet(HANDLED,3);fd=checked(LIB.syscall(444,C.byref(a),C.sizeof(a),0))
 try:
  rules={}
  for p,perm in [(p,READ_EXEC) for p in read_paths]+[(p,RW) for p in write_paths]:
   p=Path(p)
   if not p.exists():continue
   real=p.resolve()
   if not real.is_dir():perm&=FILE_RW
   rules[real]=rules.get(real,0)|perm
  for q,perm in rules.items():
   target=os.open(q,os.O_PATH|os.O_CLOEXEC)
   try:r=PathRule(perm,target);checked(LIB.syscall(445,fd,1,C.byref(r),0))
   finally:os.close(target)
  if port:
   r=PortRule(3,int(port));checked(LIB.syscall(445,fd,2,C.byref(r),0))
  checked(LIB.prctl(38,1,0,0,0));checked(LIB.syscall(446,fd,0))
 finally:os.close(fd)
def apply_seccomp(port):
 lib=C.CDLL("libseccomp.so.2",use_errno=True);lib.seccomp_init.restype=C.c_void_p
 lib.seccomp_syscall_resolve_name.argtypes=[C.c_char_p];lib.seccomp_syscall_resolve_name.restype=C.c_int
 lib.seccomp_rule_add_array.argtypes=[C.c_void_p,C.c_uint32,C.c_int,C.c_uint,C.c_void_p]
 lib.seccomp_load.argtypes=[C.c_void_p];lib.seccomp_release.argtypes=[C.c_void_p]
 class Cmp(C.Structure):_fields_=[("arg",C.c_uint),("op",C.c_int),("datum_a",C.c_uint64),("datum_b",C.c_uint64)]
 ctx=lib.seccomp_init(0x7fff0000);assert ctx
 deny=0x00050000|errno.EPERM
 def rule(name,arg=None,op=None,a=0,b=0):
  nr=lib.seccomp_syscall_resolve_name(name.encode())
  if nr<0:return
  cmp=Cmp(arg,op,a,b) if arg is not None else None
  rc=lib.seccomp_rule_add_array(ctx,deny,nr,int(cmp is not None),C.byref(cmp) if cmp else None)
  if rc<0:raise OSError(-rc,os.strerror(-rc))
 try:
  # Deny packet/raw sockets, UDP, and IPv6; only CVM's own loopback TCP port may be used.
  for family in ([socket.AF_INET6,socket.AF_PACKET] if port else [socket.AF_INET,socket.AF_INET6,socket.AF_PACKET]):
   rule("socket",0,4,family,0)
  if port:
   rule("socket",1,7,0xf,socket.SOCK_DGRAM);rule("socket",1,7,0xf,socket.SOCK_RAW)
  else:
   rule("connect") # no network or external local IPC for Blender/ffmpeg
   for name in ("kill","tkill","pidfd_send_signal","pidfd_getfd","process_madvise","setsid","setpgid"):
    rule(name)
   rule("tgkill",0,1,os.getpid(),0)
   for n in ("sched_setaffinity","sched_setscheduler","sched_setparam"):rule(n,0,1,0,0)
  for name in ("ptrace","process_vm_readv","process_vm_writev","mount","umount2","pivot_root","setns","unshare","bpf","open_by_handle_at"):rule(name)
  r=lib.seccomp_load(ctx)
  if r<0:raise OSError(-r,os.strerror(-r))
 finally:lib.seccomp_release(ctx)
def child(config,command):
 work=Path(config["workspace"]).resolve();assert work.is_relative_to(X/"artifacts") and work.is_dir()
 localtmp=work/".p3_tmp";localtmp.mkdir(exist_ok=True);home=localtmp/"home";home.mkdir(exist_ok=True)
 readpaths=[Path(v) for v in ("/usr","/lib","/lib64","/bin","/etc/ld.so.cache","/etc/mime.types","/etc/ssl/openssl.cnf","/etc/fonts","/etc/xdg","/etc/localtime","/etc/machine-id","/etc/passwd","/etc/group","/etc/nsswitch.conf","/proc/self","/proc/cpuinfo","/proc/meminfo","/proc/version","/proc/sys/kernel","/proc/sys/vm","/proc/driver/nvidia","/sys","/dev/urandom","/dev/random")]
 writepaths=[work,Path("/dev/null"),Path("/dev/zero")]
 mode=config["mode"]
 if mode=="coda":
  readpaths+=[D/"envs/coda",D/"tools/bin",Path("/path/to/EXTERNAL_DATA/miniconda3/envs/wxy_GPT/lib"),Path("/path/to/EXTERNAL_DATA/miniconda3/envs/wxy_GPT/bin/ffmpeg"),Path("/path/to/EXTERNAL_DATA/miniconda3/envs/wxy_GPT/bin/ffprobe")]
 elif mode=="cvm":
  readpaths+=[Path("/proc"),Path("/etc/hosts"),Path("/etc/resolv.conf")]
  readpaths+=[D/"envs/cvm",D/"tools/python",D/"cache/playwright",D/"tools/bin",X/"scripts/cvm_render_guard.py",Path("/path/to/EXTERNAL_DATA/miniconda3/envs/wxy_GPT/lib"),Path("/path/to/EXTERNAL_DATA/miniconda3/envs/wxy_GPT/bin/ffmpeg"),Path("/path/to/EXTERNAL_DATA/miniconda3/envs/wxy_GPT/bin/ffprobe")]
 elif mode=="smoke":pass
 else:raise ValueError(mode)
 gpu=config.get("gpu")
 if gpu is not None:
  writepaths+=[Path("/proc/self/task"),Path("/proc/self/comm")]
  writepaths+=[Path(f"/dev/nvidia{config['minor']}"),Path("/dev/nvidiactl"),Path("/dev/nvidia-uvm"),Path("/dev/nvidia-uvm-tools"),Path("/dev/nvidia-modeset"),Path("/dev/nvidia-caps")]
 # Restrict inherited identity, secrets and shared cache paths.
 env={"PATH":f"{D}/tools/bin:/usr/bin:/bin","HOME":str(home),"TMPDIR":str(localtmp),"TMP":str(localtmp),"TEMP":str(localtmp),"LANG":"C.UTF-8",
      "PYTHONNOUSERSITE":"1","PYTHONDONTWRITEBYTECODE":"1","PYTHONUNBUFFERED":"1","CUDA_DEVICE_ORDER":"PCI_BUS_ID","CUDA_VISIBLE_DEVICES":config["gpu_uuid"] if gpu is not None else "",
      "CUDA_CACHE_PATH":str(localtmp/"cuda"),"PLAYWRIGHT_BROWSERS_PATH":str(D/"cache/playwright"),"OMP_NUM_THREADS":"8","OPENBLAS_NUM_THREADS":"4"}
 (localtmp/"cuda").mkdir(exist_ok=True)
 if mode=="coda":env["LD_LIBRARY_PATH"]=str(D/"envs/coda/blender/lib")
 if config.get("port"):env["P3_RENDER_PORT"]=str(config["port"])
 # Python executable is an exact permitted runtime. No arbitrary host cwd.
 os.chdir(work)
 apply_landlock(work,readpaths,writepaths,config.get("port"))
 apply_seccomp(config.get("port"))
 os.execvpe(command[0],command,env)
def reserve_gpu():
 lock=(X/"logs/gpu_alloc.lock").open("a")
 while True:
  with lock:
   fcntl.flock(lock,fcntl.LOCK_EX)
   s=snapshot();busy=set()
   for f in (X/"configs").glob("gpu_reservation_*.json"):
    q=read(f)
    if q.get("active"):busy.add(q["gpu"])
   q=X/"configs/qwen_reservation.json"
   if q.exists() and read(q).get("active"):busy.add(read(q)["gpu"])
   # In-flight generation launches with no visible allocation yet are also reserved.
   for f in (X/"reports/runs").glob("*.json"):
    if ".attempt" in f.name:continue
    q=read(f)
    if q.get("status")=="RUNNING":busy.add(q["gpu_id"])
   cards=[g for g in idle(s) if g["index"] not in busy]
   if cards:
    g=cards[0];path=X/"configs"/f"gpu_reservation_blender_{os.getpid()}.json"
    write(path,{"active":True,"gpu":g["index"],"uuid":g["uuid"],"pid":os.getpid(),"at":now()})
    fcntl.flock(lock,fcntl.LOCK_UN);break
   fcntl.flock(lock,fcntl.LOCK_UN)
  time.sleep(5)
 time.sleep(1.5);s2=snapshot()
 if g["index"] not in [x["index"] for x in idle(s2)] or any(q.get("status")=="RUNNING" and q.get("gpu_id")==g["index"] for f in (X/"reports/runs").glob("*.json") if ".attempt" not in f.name for q in [read(f)]):
  write(path,{"active":False,"gpu":g["index"],"reason":"became non-idle before renderer launch"});return reserve_gpu()
 try:
  from xml.etree import ElementTree as ET
  info=ET.fromstring(subprocess.check_output(["nvidia-smi","-q","-x"],text=True))
  minor=next(int(q.findtext("minor_number")) for q in info.findall("gpu") if q.findtext("uuid")==g["uuid"])
 except BaseException:
  write(path,{"active":False,"gpu":g["index"],"reason":"minor mapping failed"});raise
 return g,minor,path,s2
def supervisor(a,cmd):
 assert not a.gpu and a.mode=="cvm","P9 is CPU Three.js only"
 work=Path(a.workspace).resolve();assert work.is_relative_to(X/"artifacts") and work.is_dir()
 g=path=p=None;conflicts=[];peak=0;rec={"started_at":now(),"workspace":str(work),"mode":a.mode,"command":cmd,"sandbox":"Landlock ABI4 + seccomp"}
 def stop(sig,frame):raise KeyboardInterrupt(sig)
 signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGHUP,stop)
 try:
  cfg={"workspace":str(work),"mode":a.mode}
  if a.gpu:
   g,minor,path,before=reserve_gpu();cfg.update(gpu=g["index"],minor=minor,gpu_uuid=g["uuid"]);rec.update(gpu=g["index"],preflight=before)
  if a.mode=="cvm":
   with socket.socket() as s:s.bind(("127.0.0.1",0));cfg["port"]=s.getsockname()[1]
  # Serialize controlled config; no API secrets.
  call=[sys.executable,str(Path(__file__).resolve()),"--child",json.dumps(cfg),"--",*cmd]
  p=subprocess.Popen(call,cwd=work,start_new_session=True)
  while p.poll() is None:
   if g:
    s=snapshot();apps=[v for v in s["compute_apps"] if v["uuid"]==g["uuid"]]
    peak=max(peak,next(v["used_mib"] for v in s["gpus"] if v["uuid"]==g["uuid"]))
    foreign=[v for v in apps if not ours(v["pid"],p.pid)]
    if foreign:
     conflicts.extend(foreign);os.killpg(p.pid,signal.SIGTERM)
     try:p.wait(timeout=20)
     except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
     break
   time.sleep(.7)
  rc=p.wait();rec.update(returncode=rc,foreign_conflicts=conflicts,peak_vram_mib=peak)
  return rc if not conflicts else 86
 finally:
  if p is not None and p.poll() is None:
   from owned_process import Owned
   Owned(p).stop()
  if path:write(path,{"active":False,"gpu":g["index"],"at":now()})
  rec["finished_at"]=now();rec["wall_seconds"]=(datetime.datetime.fromisoformat(rec["finished_at"])-datetime.datetime.fromisoformat(rec["started_at"])).total_seconds()
  if g:rec["postflight"]=snapshot()
  target=work/".p3_render_receipts"/(str(time.time_ns())+".json");write(target,rec)
if __name__=="__main__":
 import sys
 p=argparse.ArgumentParser();p.add_argument("--child");p.add_argument("--workspace");p.add_argument("--mode",choices=("coda","cvm","smoke"));p.add_argument("--gpu",action="store_true")
 p.add_argument("command",nargs=argparse.REMAINDER);a=p.parse_args();cmd=a.command[1:] if a.command and a.command[0]=="--" else a.command
 if a.child:child(json.loads(a.child),cmd)
 else:raise SystemExit(supervisor(a,cmd))
