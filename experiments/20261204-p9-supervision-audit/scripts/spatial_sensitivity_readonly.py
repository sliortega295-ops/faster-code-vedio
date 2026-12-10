import json,hashlib
from pathlib import Path
E=Path.home()/"BAM4D_WORKSPACE/experiments";P5=E/"20261201-p5-video-first-holdout";P65=E/"20261202-p6_5-qwen-ir-v3_1";P8=E/"20261204-p8-v32-main20";P9=E/"20261204-p9-cvm-medium12-cost"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
entries={r["id"]:r for r in read(P8/"configs/p5_manifest.json")["rows"] if r["difficulty"]=="Medium" and r["id"].startswith("tc_spatial")}
assert len(entries)==4
rows=[]
for r in read(P9/"reports/p9_main_summary.json")["rows"]:
 if r["pilot"] not in entries:continue
 m=r["method"];p=entries[r["pilot"]];ep=Path(p["entry_path"]);assert sha(ep)==p["entry_sha256"];e=read(ep)
 root=P5 if m in ("pure","v2_qwen","v2_closed") else P65 if m in ("v3","v3_style") else P8 if m=="v32_final" else P9
 dest=root/"reports/objective"/(r["id"]+".json")
 if r["generation_status"]=="PASS":
  q=read(dest);assert q["status"]=="PASS" and q["video_sha256"]==r["video"]["sha256"];rows.append({"pilot":r["pilot"],"method":m,"entry":e,"receipt_path":str(dest),"receipt_sha256":sha(dest),"result":q["result"]})
 else:rows.append({"pilot":r["pilot"],"method":m,"entry":e,"result":None})
print(json.dumps(rows,ensure_ascii=False))
