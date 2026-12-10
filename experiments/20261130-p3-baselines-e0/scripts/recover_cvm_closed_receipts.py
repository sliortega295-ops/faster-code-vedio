from common import *
from coding_model import aggregate
from datetime import datetime,timezone
import shutil
for id in ("e0__cvm__closed__vg_sample_0166","e0__cvm__closed__vg_sample_0082","e0__cvm__closed__phy_028","e0__cvm__closed__phy_131"):
 path=X/"reports/coding"/(id+".json");bad=read(path)
 assert bad["status"]=="FAIL" and bad["error"]["message"]=="This cell already has a terminal receipt"
 base=X/"artifacts/coding"/id;w=base/"workspace";audit=base/"turns";job=read(X/"configs/render_jobs"/(id+".json"))
 original_gen=read(X/"reports/runs"/(id+".json"));assert original_gen["status"]=="PASS"
 original_proxy=original_gen["worker"]["proxy"];proxy=probe(w/"proxy.mp4");assert proxy["sha256"]==original_proxy["sha256"]
 assert (proxy["width"],proxy["height"],proxy["frames"],proxy["fps"],proxy["audio_streams"])==(WIDTH,HEIGHT,FRAMES,FPS,0)
 render=[]
 for f in sorted((base/"render_evidence").glob("*.json")):
  render.append(read(f))
 assert len(render)>=6 and render[-1]["trusted_final"] and render[-1]["mode"]=="video" and render[-1]["status"]=="PASS"
 assert render[-1]["source_sha256"]==bad["source_sha256"]
 turns=sorted(audit.glob("turn_*"));tools=read(turns[-1]/"tool_results.json")
 assert any(q["name"]=="finish" and q["status"]=="PASS" for q in tools)
 result=read(w/"result.json");assert result["status"]=="candidate" and len(result["refinement_passes"])>=4
 costs=aggregate(audit);assert costs["attempted_model_calls"]==len(turns)
 start=min(read(f)["started_at"] for f in audit.rglob("model_receipt.json"))
 published=datetime.fromtimestamp((w/"proxy.mp4").stat().st_mtime,timezone.utc).isoformat()
 wall=(datetime.fromisoformat(published)-datetime.fromisoformat(start)).total_seconds()
 assert wall>0
 arch=X/"reports/coding_attempts"/(id+".duplicate_guard.json");write(arch,bad)
 rec={**job,"status":"PASS","started_at":start,"finished_at":published,"method":"cvm",
  "protocol":"released CVM agent/task instructions, common explicit file/render loop; recovery of original successful cell",
  "workspace":str(w),"proxy":proxy,"wall_seconds":wall,"timing_basis":"original first model request started_at to original proxy file publication mtime; exact observed interval, not lost original controller wall including final RPC overhead",
  "model_cost":costs,"interaction_rounds":len(turns),"tool_calls":len(tools),"tool_errors":sum(q["status"]!="PASS" for q in tools),
  "render_calls":len(render),"render_errors":sum(q["status"]!="PASS" for q in render),"render_seconds_sum":sum(q["wall_seconds"] for q in render),"render_records":render,"tool_records":tools,"source_sha256":render[-1]["source_sha256"],
  "receipt_recovery":{"at":now(),"reason":"delayed duplicate launcher hit terminal guard before executing any model or render; guard overwrote metadata only","duplicate_guard_receipt":str(arch),"verified_original_h3_proxy_sha256":original_proxy["sha256"],"raw_turns":str(audit),"raw_render_evidence":str(base/"render_evidence")}}
 write(path,rec);write(base/"finished.json",rec);print(id,"recovered",len(turns),wall,proxy["sha256"])
