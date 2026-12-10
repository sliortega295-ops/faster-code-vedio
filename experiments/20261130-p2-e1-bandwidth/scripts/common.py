import os, json, hashlib, subprocess, time, datetime, traceback
from pathlib import Path
from fractions import Fraction
X = Path(__file__).resolve().parents[1]
D = X.parents[1]
DATA = D / "datasets/CodeVideoBench"
CASES = {"product_cinematography_01": "sports_car", "scene_world_editing_01_a": "chair_placement", "physical_grounding_01": "domino_chain", "robotics_simulation_01_a": "humanoid_navigation"}
def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()
def write(path, value):
    path=Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp=path.with_name(path.name+f".{os.getpid()}.partial")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n",encoding="utf-8")
    tmp.replace(path)
def read(path): return json.loads(Path(path).read_text(encoding="utf-8"))
def sha(path):
    h=hashlib.sha256()
    with open(path,"rb") as f:
        for b in iter(lambda: f.read(8*1024*1024),b""): h.update(b)
    return h.hexdigest()
def probe(path):
    p=Path(path)
    info=json.loads(subprocess.check_output([str(D/"tools/bin/ffprobe"),"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(p)]))
    v=[s for s in info["streams"] if s["codec_type"]=="video"]
    a=[s for s in info["streams"] if s["codec_type"]=="audio"]
    assert len(v)==1,(p,len(v))
    v=v[0]
    return {"path":str(p),"width":v["width"],"height":v["height"],"frames":int(v["nb_read_frames"]),
            "fps":float(Fraction(v["avg_frame_rate"])),"fps_rational":v["avg_frame_rate"],
            "duration_seconds":float(v.get("duration",info["format"]["duration"])),
            "video_codec":v.get("codec_name"),"pixel_format":v.get("pix_fmt"),
            "audio_streams":len(a),"audio_codecs":[s.get("codec_name") for s in a],
            "bytes":p.stat().st_size,"sha256":sha(p)}
def record_error(e): return {"type":type(e).__name__,"message":str(e),"traceback":traceback.format_exc()}

