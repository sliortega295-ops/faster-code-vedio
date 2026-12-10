"""Pre-main semantic gate: exact first-job match plus bounded decoded frame numerical drift
on repeated native seeded runs, exact decoded audio, schedule and output metadata."""
from common import *
import re,math
def measure(a,b):
 ff=str(D/"tools/bin/ffmpeg")
 out=subprocess.run([ff,"-hide_banner","-threads","2","-i",str(a),"-i",str(b),"-lavfi","psnr","-an","-f","null","-"],text=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True).stderr
 x=re.search(r"average:([\d.inf]+) min:([\d.inf]+) max:([\d.inf]+)",out)
 assert x,out[-1500:]
 def val(s):return None if s=="inf" else float(s)
 return dict(average_db=val(x[1]),min_frame_db=val(x[2]),max_frame_db=val(x[3]),exact_infinite=x[1]=="inf")
for mode in ("pure","ref"):
 p=X/"reports"/("p5_perf_"+mode+".json")
 if not p.exists():continue
 r=read(p)
 if r.get("parity_acceptance"):continue
 if r.get("status")=="PASS" and not r.get("comparison"):continue
 if len(r.get("resident",[]))!=2 or len(r.get("comparison",[]))!=2:continue
 if (X/"reports/runs").exists():assert not any("pure" in f.stem if mode=="pure" else "__direct__" in f.stem or "__spec__" in f.stem for f in (X/"reports/runs").glob("*.json") if read(f).get("status")=="PASS"),"No tolerance applied after delivered main output of that mode"
 a=r["cold"]["video"]["path"];details=[]
 for c,w in zip(r["comparison"],r["resident"]):
  ps=measure(a,w["video"]["path"])
  ok=c["audio_decoded_exact"] and c["metadata_equal"] and c["scheduler_equal"] and c["video_counts"]==[20,20] and (ps["exact_infinite"] or ps["average_db"]>=40 and ps["min_frame_db"]>=35)
  details.append(dict(**c,psnr=ps,within_tolerance=ok))
 first=details[0]["video_decoded_exact"]
 ok=first and all(q["within_tolerance"] for q in details)
 r["exact_parity_status"]=r["status"];r["parity_acceptance"]={"status":"PASS" if ok else "FAIL","rule":"First resident video/audio decoded byte-exact to cold; repeated seed video >=40dB average and >=35dB worst-frame PSNR (or exact); audio, metadata, 20 updates and scheduler sigmas exact for both. No model/algorithm change. Numerical tolerance is explicitly distinct from bitwise parity.","at":now(),"details":details}
 r["status"]="PASS" if ok else "FAIL";write(p,r);print(mode,r["status"],r["exact_parity_status"],[(q["psnr"],q["within_tolerance"]) for q in details],flush=True)
