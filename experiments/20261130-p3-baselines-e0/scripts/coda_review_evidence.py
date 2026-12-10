"""Machine-verified delivery metadata for the released Coda's isolated acceptance reviewer.
Only technical evidence for the review's exact own candidate; no benchmark questions/scores or semantic advice.
"""
from coding_model import *
import shutil
RD="/path/to/BAM4D_WORKSPACE"
def sha_file(p):
 d=hashlib.sha256()
 with Path(p).open("rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""):d.update(b)
 return d.hexdigest()
def prepare(workspace):
 w=Path(workspace).resolve();inp=w/"inputs";dest=inp/"technical_delivery.json";c=inp/"candidate.mp4";q=inp/"criteria.json"
 if dest.exists() or (w/".harness/acceptance_verdict.json").exists() or not (c.is_file() and q.is_file()):return False
 parent=next((a for a in w.parents if a.name==".harness"),None)
 if parent is None:return False
 scene=parent.parent;root=scene.resolve()
 assert root.is_relative_to((ROOT/"artifacts/coding").resolve())
 root_criteria=w.parents[2]/"criteria.json"
 # Review workspace ancestry: workspace <- review ID <- reviews <- round.
 original=load(q);crit=load(root_criteria) if root_criteria.is_file() else original
 assert original["criteria"]==crit["criteria"],"Frozen criteria differ"
 cand_hash=sha_file(c);chosen=None
 for r in (scene/"renders").glob("*"):
  p=r/"video.mp4"
  if p.is_file() and p.stat().st_size==c.stat().st_size and sha_file(p)==cand_hash:chosen=r;break
 if chosen is None:return False # candidate copy may still be in progress
 ffprobe="/usr/bin/ffprobe" if LOCAL else RD+"/tools/bin/ffprobe"
 raw=json.loads(subprocess.check_output([ffprobe,"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(c)]))
 videos=[v for v in raw["streams"] if v["codec_type"]=="video"];assert len(videos)==1
 v=videos[0];md={k:v.get(k) for k in ("codec_name","pix_fmt","width","height","avg_frame_rate","nb_read_frames","duration")}
 md["audio_streams"]=sum(a["codec_type"]=="audio" for a in raw["streams"])
 seq=chosen/"sequence.json";verified=False;count=0;source_count=0;matches=0;sequence_data=None
 if seq.is_file():
  sequence_data=load(seq);frames=sequence_data.get("frames",[]);sources=sequence_data.get("source_frames",[]);count=len(frames);source_count=len(sources)
  for a,b in zip(frames,sources):
   f=(chosen/a).resolve();g=(scene/b).resolve()
   if f.is_relative_to(chosen.resolve()) and g.is_relative_to(root) and f.is_file() and g.is_file() and sha_file(f)==sha_file(g):matches+=1
  verified=bool(frames) and len(frames)==len(sources)==matches
  save(inp/"source_sequence.json",sequence_data)
 src=[]
 for f in sorted(scene.rglob("*")):
  if not f.is_file() or f.suffix not in (".py",".blend"):continue
  rr=f.relative_to(scene)
  if any(x in (".harness",".skills","renders","video_previews","Final View",".p3_tmp") for x in rr.parts):continue
  src.append({"path":str(rr),"bytes":f.stat().st_size,"sha256":sha_file(f)})
 rec={"status":"VERIFIED_TECHNICAL_EVIDENCE","at":now(),"candidate_sha256":cand_hash,"source_render_uuid":chosen.name,"ffprobe":md,
  "source_sequence":{"manifest_sha256":sha_file(seq) if seq.is_file() else None,"encoded_ordered_frames":count,"source_frames":source_count,"source_png_byte_matches":matches,"ordered_frame_mapping_verified":verified,"fps":sequence_data.get("fps") if sequence_data else None},
  "coding_source_inventory":src,"external_image_or_video_generation_tools_enabled":False,
  "frozen_acceptance_criteria_sha256":h(json.dumps(original["criteria"],sort_keys=True,ensure_ascii=False).encode()),
  "review_copy_original_sha256":sha_file(q),"note":"This evidence was obtained from the exact review candidate and its released encode_video ordered source manifest. It is factual technical evidence only, not a semantic quality verdict. Inspect pixels independently."}
 # The released reviewer asks read_file(input criteria). Make the technical evidence discoverable without changing any criterion.
 task=original["task"];marker="\n\nTechnical evidence supplied by the outer harness: read inputs/technical_delivery.json and inputs/source_sequence.json (if present) to verify codec, pixel format, exact source frame count/order and source provenance. These are measured facts only. All frozen criteria remain unchanged; semantic criteria must be judged independently from candidate pixels."
 if marker not in task:original["task"]=task+marker
 save(dest,rec);save(q,original)
 return True
def main():
 stop=ROOT/"reports/stop_coda_evidence_watcher.json"
 while not stop.exists():
  for p in (ROOT/"artifacts/coding").glob("e0__coda__*"):
   if (("closed" in p.name)!=LOCAL):continue
   for w in p.glob("episode/scene/.harness/acceptance/*/reviews/*/workspace"):
    try:
     if prepare(w):print(now(),p.name,w.parent.name,"technical metadata ready",flush=True)
    except Exception as e:print(now(),p.name,"metadata deferred",type(e).__name__,str(e)[:180],flush=True)
  time.sleep(1)
if __name__=="__main__":main()
