"""Trusted finite render adapter. It runs official Coda Blender/FFmpeg work in the job's mirror, never a model service."""
from coding_model import *
import shlex,argparse,signal,fcntl,traceback
RD="/path/to/BAM4D_WORKSPACE";RX=REMOTE
RP=RD+"/envs/coda/lib/python3.12/site-packages"
def remote_cmd(args):return ["ssh","-S",str(ROOT/"ssh_control/socket"),"-o","BatchMode=yes","h200",shlex.join(map(str,args))] if LOCAL else list(map(str,args))
def run(args,**kw):return subprocess.run(remote_cmd(args),**kw)
def register_sync(src,dest,back=False):
 args=["rsync","-a","--safe-links","--no-links","--no-specials","--no-devices","--protect-args"]
 for pat in (".harness/",".p3_tmp/",".p3_render_receipts/","__pycache__/"):args+=["--exclude",pat]
 if back:
  for pat in ("/inputs/","/imports/","/.skills/"):args+=["--exclude",pat]
 else:args+=["--delete"]
 if LOCAL:
  args+=["-e","ssh -S "+str(ROOT/"ssh_control/socket")+" -o BatchMode=yes"]
  if back:src="h200:"+src
  else:dest="h200:"+dest
 subprocess.run(args+[src.rstrip("/")+"/",dest.rstrip("/")+"/"],check=True,stdout=subprocess.DEVNULL)
def main(spec_path):
 spec=load(spec_path);id=spec["job"]
 assert id.startswith("e0__coda__")
 base=ROOT/"artifacts/coding"/id
 work=Path(spec["workspace"]).resolve();assert work.is_relative_to((base/"episode").resolve())
 rel=str(work.relative_to(base/"episode"));mirror=f"{RX}/artifacts/coding/{id}/render_mirrors/{h(rel.encode())[:20]}"
 start=time.monotonic();receipt={"job":id,"workspace_relative":rel,"mirror":mirror,"started_at":now(),"status":"FAIL","command":spec["command"],"type":spec["type"]}
 lock=(base/"adapter_specs"/(h(rel.encode())[:20]+".lock"));lock.parent.mkdir(parents=True,exist_ok=True)
 result_path=Path(spec_path).with_suffix(".receipt.json");p=None
 def interrupted(sig,fr):raise KeyboardInterrupt(sig)
 signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGHUP,interrupted)
 try:
  with lock.open("a") as lf:
   fcntl.flock(lf,fcntl.LOCK_EX)
   run(["mkdir","-p",mirror],check=True)
   if spec["type"]=="blender":
    # Seed every task-local cache from the same trusted environment smoke, never from another coding job.
    warm="from pathlib import Path; import shutil,sys; p=Path(sys.argv[1]); q=p/'.p3_tmp/cuda'; src=Path(sys.argv[2]); q.parent.mkdir(parents=True,exist_ok=True); shutil.copytree(src,q) if not q.exists() else None"
    run(["python3","-c",warm,mirror,RX+"/artifacts/blender_smoke/.p3_tmp/cuda"],check=True)
   if LOCAL and spec["type"]=="ffmpeg" and "-i" in spec["command"]:
    # Released encode_video duplicates source PNGs into its ordered segment package.
    # Reuse the byte-identical remote source frames, then rsync only differences and metadata.
    inp=Path(spec["command"][spec["command"].index("-i")+1])
    if inp.name=="frame_%08d.png":
     manifest=inp.parent.parent/"sequence.json"
     if manifest.is_file() and manifest.resolve().is_relative_to(work):
      m=load(manifest);pairs=[]
      for a,b in zip(m.get("source_frames",[]),m.get("frames",[])):
       src=(work/a).resolve();dst=(manifest.parent/b).resolve()
       if src.is_relative_to(work) and dst.is_relative_to(work) and src.is_file() and dst.is_file() and src.stat().st_size==dst.stat().st_size:
        if h(src.read_bytes())==h(dst.read_bytes()):pairs.append([str(src.relative_to(work)),str(dst.relative_to(work)),dst.stat().st_mtime_ns,dst.stat().st_size])
      if pairs:
       helper="""from pathlib import Path
import os,sys,json,shutil
base=Path(sys.argv[1]).resolve()
for a,b,t,n in json.loads(sys.argv[2]):
 src=(base/a).resolve();dst=(base/b).resolve()
 assert src.is_relative_to(base) and dst.is_relative_to(base)
 if src.is_file() and src.stat().st_size==n and not dst.exists():
  dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst);os.utime(dst,ns=(t,t))
"""
       run(["python3","-c",helper,mirror,json.dumps(pairs)],check=True)
       receipt["remote_encode_frame_dedup_count"]=len(pairs)
   register_sync(str(work),mirror)
   cmd=[]
   for arg in spec["command"]:
    # Only paths from the released tool runner are translated. Scene script contents are untouched.
    v=str(arg).replace(str(work),mirror)
    if LOCAL:v=v.replace(str(ROOT/"local_coda_pkg"),RP)
    cmd.append(v)
   allowed={"blender":RD+"/envs/coda/blender/blender","ffmpeg":RD+"/tools/bin/ffmpeg","ffprobe":RD+"/tools/bin/ffprobe"};cmd[0]=allowed[spec["type"]]
   if spec["type"]=="blender":
    if "--threads" in cmd:
     i=cmd.index("--threads")+1;cmd[i]=str(max(1,min(8,int(cmd[i]) or 8)))
    else:cmd[1:1]=["--threads","8"]
   actual=["python3",RX+"/scripts/restricted_exec.py","--mode","coda","--workspace",mirror]
   if spec["type"]=="blender":actual+=["--gpu"]
   actual+=["--",*cmd];receipt["executed_command"]=cmd
   t=time.monotonic();p=subprocess.Popen(remote_cmd(actual),stdin=subprocess.DEVNULL)
   rc=p.wait();receipt["subprocess_wall_seconds"]=time.monotonic()-t;receipt["returncode"]=rc
   # Sync task-local generated artifacts only. Never sync credentials or harness records from renderer.
   if spec["type"]=="blender":print("P3 remote renderer finished; synchronizing this task output files for local official tool inspection/encoding.",flush=True)
   register_sync(mirror,str(work),back=True)
   if spec["type"]=="blender":print("P3 task output synchronization complete.",flush=True)
   if rc==0:receipt["status"]="PASS"
   return rc
 except BaseException as e:
  receipt["error"]=f"{type(e).__name__}: {e}"
  if p and p.poll() is None:
   p.terminate()
   try:p.wait(timeout=10)
   except subprocess.TimeoutExpired:p.kill();p.wait()
  print(receipt["error"],file=sys.stderr,flush=True)
  return 1
 finally:
  receipt["wall_seconds"]=time.monotonic()-start;receipt["finished_at"]=now();save(result_path,receipt)
if __name__=="__main__":raise SystemExit(main(sys.argv[1]))
