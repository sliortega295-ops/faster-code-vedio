import os,json,hashlib,datetime,time,subprocess,traceback
from pathlib import Path
from fractions import Fraction
X=Path(__file__).resolve().parents[1]
D=X.parents[1]
DATA=D/"datasets/CodeVideoBench"
W,H,FPS,N=960,544,24,124
WIDTH,HEIGHT,FRAMES,STEPS=W,H,N,20
ALLOWED=(1,2,3,4,5,7)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):
 h=hashlib.sha256()
 with Path(p).open("rb") as f:
  for b in iter(lambda:f.read(2**20),b""):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text())
def load(p):
 try:return read(p)
 except (OSError,ValueError):return {}
def write(p,v):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);q=p.with_name(p.name+f".{os.getpid()}.{time.time_ns()}.partial")
 q.write_text(json.dumps(v,ensure_ascii=False,allow_nan=False,indent=2)+"\n");q.replace(p)
def err(e):return {"type":type(e).__name__,"message":str(e),"traceback":traceback.format_exc()}
def probe(path):
 p=Path(path);d=json.loads(subprocess.check_output([str(D/"tools/bin/ffprobe"),"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(p)]))
 v,=[s for s in d["streams"] if s["codec_type"]=="video"]
 return dict(path=str(p),width=v["width"],height=v["height"],frames=int(v["nb_read_frames"]),fps=float(Fraction(v["avg_frame_rate"])),codec=v.get("codec_name"),pixel_format=v.get("pix_fmt"),audio_streams=len([s for s in d["streams"] if s["codec_type"]=="audio"]),sha256=sha(p),bytes=p.stat().st_size)
def check_shape(v):assert (v["width"],v["height"],v["frames"],v["fps"])==(W,H,N,FPS),v
def frames(p,idx=None):
 import numpy as np
 cmd=[str(D/"tools/bin/ffmpeg"),"-v","error","-nostdin","-hwaccel","none","-threads","1","-i",str(p)]
 if idx is not None:cmd+=["-vf","select="+ "+".join("eq(n\\,"+str(i)+")" for i in idx),"-vsync","0"]
 cmd+=["-f","rawvideo","-pix_fmt","rgb24","-threads","1","pipe:1"]
 a=np.frombuffer(subprocess.check_output(cmd),np.uint8)
 return a.reshape(-1,H,W,3)
