"""Trusted CPU execution with a bounded number of concurrent Chromium contexts."""
from common import *
import threading,sys
CPU=threading.Semaphore(5)
def shell(script,args,log):
    log=Path(log);log.parent.mkdir(parents=True,exist_ok=True)
    cmd=["bash",str(X/"scripts/p4_env.sh"),"cvm","python",str(X/"scripts"/script),*map(str,args)]
    with CPU,log.open("w") as f:
        return subprocess.run(cmd,cwd=X,env={**os.environ,"CUDA_VISIBLE_DEVICES":""},stdout=f,stderr=subprocess.STDOUT,timeout=300,check=False).returncode
def executable(v):
    return v.get("status")=="PASS" and bool(v.get("compile_ok")) and bool(v.get("preview")) and bool(v.get("fitted_ir"))
def validate_plan(inv,plan,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);p=out/"validation.json"
    a=out/"inventory.json";b=out/"plan.json";write(a,inv);write(b,plan)
    for trial in range(2):
        if p.exists():
            v=read(p)
            if v.get("inventory_sha256")==canonical(inv) and v.get("plan_sha256")==canonical(plan) and v.get("status") in ("PASS","INVALID_IR"):
                if executable(v):
                    for k in ("preview","fitted_ir"):assert sha(v[k]["path"])==v[k]["sha256"],(out,k)
                return v
            p.rename(out/f"failed_validation_{trial}.json")
        try:shell("p6_runner.py",["--inventory",a,"--plan",b,"--out",out],out/f"runner_{trial}.log")
        except subprocess.TimeoutExpired:pass
        if p.exists():
            v=read(p)
            assert v["inventory_sha256"]==canonical(inv) and v["plan_sha256"]==canonical(plan)
            if v["status"] in ("PASS","INVALID_IR"):
                if executable(v):
                    for k in ("preview","fitted_ir"):assert sha(v[k]["path"])==v[k]["sha256"]
                return v
    raise RuntimeError("CPU validation infrastructure failure: "+str(out))
def summarize(v):
    ok=executable(v)
    return {"status":v.get("status"),"compile_ok":ok,"world_pass":bool(ok and v.get("world_pass")),"projection_pass":bool(ok and v.get("projection_pass")),"dual_pass":bool(ok and v.get("world_pass") and v.get("projection_pass")),"extended_pass":bool(ok and v.get("extended_pass")),"gate_pass":bool(ok and v.get("gate_pass")),"world_failed":v.get("world_failed") if ok else None,"projection_failed":v.get("projection_failed") if ok else None,"extended_failed":v.get("extended_failed") if ok else None,"total_failed":sum(v[k] for k in ("world_failed","projection_failed","extended_failed")) if ok else None,"safe_margin":v.get("safe_margin") if ok else None,"preview":v.get("preview") if ok else None,"fitted_ir":v.get("fitted_ir") if ok else None}
def rank(v):
    # Exact varying part of frozen P6.5 rank within the SAME sample/inventory.
    return (int(executable(v)),int(bool(v.get("gate_pass"))),-sum(v.get(k,1000) for k in ("world_failed","projection_failed","extended_failed")),min(1.,float(v.get("safe_margin",0))))
