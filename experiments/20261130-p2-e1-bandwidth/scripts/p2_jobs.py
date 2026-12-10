from common import *
def specs():return read(X/"configs/jobs.json")
def run_path(j):return X/"reports/runs"/(j["id"]+".json")
def current(j):return read(run_path(j)) if run_path(j).exists() else {"status":"NOT_RUN"}
def ready(j):
    if j["render_receipt"]:
        p=Path(j["render_receipt"])
        if not p.exists() or read(p).get("status")!="PASS":return False
    return all(Path(p).is_file() for p in (j["proxy"],j["generation_reference"],j["prompt"],*j["eval_inputs"].values()))
def available_runs():
    return [r for j in specs() if (r:=current(j))["status"]=="PASS" and r.get("worker",{}).get("video")]
def eval_pass(j):
    p=X/"artifacts/evaluation"/j["id"]
    return all((q:=p/f"{a}.judgment.json").exists() and read(q).get("status")=="PASS" for a in ("Structure","Style","Quality","prompt_anchored_structure"))

