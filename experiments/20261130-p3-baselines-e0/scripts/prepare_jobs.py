from common import *
m=read(X/"configs/pilot_20_manifest.json");jobs=[]
for row in m["rows"]:
 jobs.append({"id":"pure__"+row["id"],"type":"pure","pilot":row["id"],"benchmark":row["benchmark"],"prompt_path":row["prompt_path"],"prompt_sha256":row["prompt_sha256"],"seed":42,"steps":20,
  "output":str(X/"artifacts/videos"/("pure__"+row["id"])/"candidate.mp4")})
for row in m["rows"]:
 if not row["e0"]:continue
 for method in ("cvm","coda"):
  for backbone in ("qwen","closed"):
   id=f"e0__{method}__{backbone}__{row['id']}"
   jobs.append({"id":id,"type":"ref","pilot":row["id"],"benchmark":row["benchmark"],"method":method,"backbone":backbone,"prompt_path":row["prompt_path"],"prompt_sha256":row["prompt_sha256"],"seed":42,"steps":20,"keep":5,
    "coding_receipt":str(X/"reports/coding"/(id+".json")),"output":str(X/"artifacts/videos"/id/"candidate.mp4")})
assert len(jobs)==36
write(X/"configs/render_jobs.json",jobs)
for j in jobs:write(X/"configs/render_jobs"/(j["id"]+".json"),j)
print("prepared",len(jobs),"render jobs")
