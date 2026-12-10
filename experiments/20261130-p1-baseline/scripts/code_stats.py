from common import *
import math, statistics
from transformers import AutoTokenizer
tokenizer=AutoTokenizer.from_pretrained(str(D/"models/Qwen3.8-27B"),local_files_only=True)
suffixes={".html",".htm",".js",".mjs",".cjs",".ts",".tsx",".jsx",".css",".glsl",".wgsl"}
case_root=DATA/"Cases"; program_root=DATA/"Programs"
rows=[]
case_ids=sorted({p.name for p in case_root.iterdir() if p.is_dir()} | {p.name for p in program_root.iterdir() if p.is_dir() and p.name!="shared"})
for case in case_ids:
    p=case_root/case
    s=program_root/case
    files=sorted(f for f in s.rglob("*") if f.is_file() and f.suffix.lower() in suffixes)
    stats=[]
    for f in files:
        t=f.read_bytes().decode("utf-8")
        stats.append({"path":str(f.relative_to(s)),"lines":len(t.splitlines()),"chars":len(t),
                      "utf8_bytes":len(t.encode("utf-8")),"qwen_token_count":len(tokenizer.encode(t,add_special_tokens=False)),
                      "sha256":sha(f)})
    required={k:{"present":q.is_file() and q.stat().st_size>0,"path":str(q)} for k,q in
        {"threejs_entry":s/"index.html","code_video":p/"code_video.mp4","reference":p/"reference.png","prompt":p/"prompt.txt"}.items()}
    js=sum(f.suffix.lower() in {".js",".mjs",".cjs",".ts",".tsx",".jsx"} for f in files)
    chars=sum(z["chars"] for z in stats)
    rows.append({"case":case,"complete":bool(js) and all(a["present"] for a in required.values()),
                 "required":required,"source_files":len(stats),"js_files":js,"total_lines":sum(z["lines"] for z in stats),
                 "total_chars":chars,"estimated_tokens_chars_div_4":math.ceil(chars/4),"qwen_token_count":sum(z["qwen_token_count"] for z in stats),"files":stats})
    print(case,len(stats),rows[-1]["total_lines"],rows[-1]["qwen_token_count"],flush=True)
order=sorted(rows,key=lambda r:(r["qwen_token_count"],r["case"]))
shared=sorted(str(f.relative_to(program_root)) for f in (program_root/"shared").rglob("*") if f.is_file())
keys=("source_files","js_files","total_lines","total_chars","estimated_tokens_chars_div_4","qwen_token_count")
def compact(r): return {k:r[k] for k in ("case",*keys)}
report={"created_at":now(),"dataset":str(DATA),"case_count":len(rows),"complete_count":sum(r["complete"] for r in rows),
        "method":{"scope":"case-local source files incl. HTML and JS/MJS; no shared library double-count or dataset metadata; instrumentation included",
                  "source_suffixes":sorted(suffixes),"lines":"physical lines via splitlines (including blank/comment lines)",
                  "chars":"Unicode code points including whitespace and newlines, decoded without newline normalization",
                  "estimated_tokens_chars_div_4":"ceil(case total_chars/4)",
                  "qwen_token_count":"sum of each complete file's local Qwen3.8-27B tokenizer encode(add_special_tokens=False); not chat/inference tokens",
                  "rank":"actual Qwen token count ascending; shared vendored files excluded","excluded_shared":shared},
        "totals":{k:sum(r[k] for r in rows) for k in keys},"means":{k:statistics.mean(r[k] for r in rows) for k in keys},
        "heaviest_top5":[compact(r) for r in order[-5:][::-1]],"lightest_top5":[compact(r) for r in order[:5]],"cases":rows}
write(X/"reports/cvb_code_stats.json",report)
assert len(rows)==22 and report["complete_count"]==22, report["complete_count"]

