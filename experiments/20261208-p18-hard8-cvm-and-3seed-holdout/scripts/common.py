import os,json,hashlib,subprocess,time,datetime,traceback
from pathlib import Path
from fractions import Fraction
X=Path(__file__).resolve().parents[1]
D=X.parents[1]
VG=D/"datasets/VGIF-Bench"
PH=D/"datasets/PhyGenBench"
P2=D/"experiments/20261130-p2-e1-bandwidth"
WIDTH,HEIGHT,FPS,FRAMES,STEPS,SEED=960,544,24,124,20,42
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p):return json.loads(Path(p).read_text(encoding="utf-8"))
def write(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+f".{os.getpid()}.partial")
 tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8");tmp.replace(p)
def sha(p):
 h=hashlib.sha256()
 with open(p,"rb") as f:
  for b in iter(lambda:f.read(8*1024*1024),b""):h.update(b)
 return h.hexdigest()
def canonical(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
def probe(p):
 p=Path(p);x=json.loads(subprocess.check_output([str(D/"tools/bin/ffprobe"),"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(p)]));v=[q for q in x["streams"] if q["codec_type"]=="video"];a=[q for q in x["streams"] if q["codec_type"]=="audio"];assert len(v)==1
 q=v[0];return {"path":str(p),"width":q["width"],"height":q["height"],"frames":int(q["nb_read_frames"]),"fps":float(Fraction(q["avg_frame_rate"])),"fps_rational":q["avg_frame_rate"],"duration_seconds":float(q.get("duration",x["format"]["duration"])),"codec":q["codec_name"],"pixel_format":q["pix_fmt"],"audio_streams":len(a),"audio_codecs":[v["codec_name"] for v in a],"bytes":p.stat().st_size,"sha256":sha(p)}
def err(e):return {"type":type(e).__name__,"message":str(e),"traceback":traceback.format_exc()}
W,H,N=WIDTH,HEIGHT,FRAMES
ALLOWED=(1,2,3,4,5,7)
def load(p):
 try:return read(p)
 except (OSError,ValueError):return {}
def check_shape(v):assert (v["width"],v["height"],v["frames"],v["fps"])==(WIDTH,HEIGHT,FRAMES,FPS)
def frames(p,idx=None):
 import numpy as np
 cmd=[str(D/"tools/bin/ffmpeg"),"-v","error","-nostdin","-hwaccel","none","-threads","1","-i",str(p),"-an"]
 if idx is not None:cmd+=["-vf","select="+ "+".join("eq(n\\,"+str(i)+")" for i in idx),"-vsync","0"]
 cmd+=["-f","rawvideo","-pix_fmt","rgb24","-threads","1","pipe:1"]
 return np.frombuffer(subprocess.check_output(cmd),np.uint8).reshape(-1,H,W,3)
