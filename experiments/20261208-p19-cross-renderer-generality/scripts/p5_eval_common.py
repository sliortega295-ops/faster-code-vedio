from common import *
import numpy as np
from PIL import Image
from tokenizers import Tokenizer
M=read(X/"configs/p5_manifest.json");PILOTS={r["id"]:r for r in M["rows"]};JOBS=read(X/"configs/render_jobs.json")
TOK=Tokenizer.from_file(str(D/"models/Qwen3.8-27B/tokenizer.json"))
def bound_diff(s):
 s=" ".join(str(s).split())
 while len(s.encode())>600 or len(TOK.encode(s,add_special_tokens=False).ids)>=200:
  s=s[:max(0,len(s)-max(2,len(s)//20))].rsplit(" ",1)[0] or s[:max(0,len(s)//2)]
 return s,len(TOK.encode(s,add_special_tokens=False).ids)
def write_gate(j,vr,passed,diff,secs,status="PASS",usage=None,evidence=None):
 s,n=bound_diff(diff if not passed else "")
 r=dict(pilot=j["pilot"],source_job=j["id"],source_video_sha256=vr.get("sha256") if vr else None,status=status,gate_pass=bool(passed),failure_diff=s,failure_diff_tokens=n,gate_seconds=secs,gate_usage=usage,evidence=evidence,at=now())
 r["self_digest"]=canonical(r);write(X/"reports/gates"/(j["pilot"]+".json"),r)
 return r
def sample(j,v,n=16,size=None):
 path=Path(v["path"]);assert sha(path)==v["sha256"];ids=np.linspace(0,v["frames"]-1,n,dtype=int).tolist()
 select="select="+ "+".join(f"eq(n\\,{i})" for i in ids);w,h=v["width"],v["height"]
 if size:w,h=size;select+=f",scale={w}:{h}:flags=lanczos"
 a=subprocess.check_output([str(D/"tools/bin/ffmpeg"),"-v","error","-threads","2","-i",str(path),"-an","-vf",select,"-vsync","0","-pix_fmt","rgb24","-f","rawvideo","pipe:1"])
 assert len(a)==n*w*h*3,(len(a),n*w*h*3)
 return ids,np.frombuffer(a,dtype=np.uint8).reshape(n,h,w,3).copy()
def run_path(j):return X/"reports/runs"/(j["id"]+".json")
def terminal(j):
 p=run_path(j)
 return p.exists() and read(p).get("status") in ("PASS","FAIL","SKIP")
