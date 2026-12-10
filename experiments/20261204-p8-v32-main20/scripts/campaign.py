"""Durable serial handoff: P7.5 (finish/verify) -> P8 (main20) -> P9 (CVM12).
The campaign itself never opens CUDA; each stage owns and releases its workers.
All stages retain exact successful receipts. No repeated valid model/video cells.
"""
import datetime,fcntl,json,os,signal,subprocess,sys,time,traceback
from pathlib import Path
P8=Path(__file__).resolve().parents[1];E=P8.parent
P75=E/"20261204-p7_5-h3-fullframe-ref";P9=E/"20261204-p9-cvm-medium12-cost"
R=P8/"reports";CURRENT=None
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def read(p):
    try:return json.loads(p.read_text())
    except (OSError,ValueError):return {}
def mark(status,phase,**details):
    z={"status":status,"phase":phase,"at":now(),"pid":os.getpid(),**details}
    p=R/"campaign_status.json";q=p.with_suffix(".partial");q.write_text(json.dumps(z,ensure_ascii=False,indent=2)+"\n");q.replace(p)
    print(json.dumps(z,ensure_ascii=False),flush=True)
def run(root,script,*args):
    global CURRENT
    cmd=["bash",str(root/"scripts/p4_env.sh"),"cvm","python",str(root/"scripts"/script),*args]
    mark("RUNNING",root.name+"/"+script)
    env={**os.environ,"CUDA_VISIBLE_DEVICES":""}
    log=root/"logs"/("campaign_"+Path(script).stem+".log")
    with log.open("a") as f:
        CURRENT=subprocess.Popen(cmd,cwd=root,env=env,stdout=f,stderr=subprocess.STDOUT)
        rc=CURRENT.wait();CURRENT=None
    if rc:raise RuntimeError(f"{root.name}/{script} exit {rc}: {log}")
def check_done(root,require_full=False):
    d=read(root/"reports/controller_done.json")
    if not d or d.get("gpu_release")!="PASS" or not d.get("frozen_sources_unchanged"):return None
    if d.get("status") not in (("COMPLETE",) if require_full else ("COMPLETE","PARTIAL")):return None
    if d.get("report_error") or d.get("error"):return None
    return d
def wait_p75():
    while True:
        if (R/"STOP_CAMPAIGN").exists():raise KeyboardInterrupt("STOP_CAMPAIGN")
        d=check_done(P75,True)
        if d:return d
        s=read(P75/"reports/supervisor.json")
        mark("WAITING",P75.name,delivered=s.get("delivered"),evaluations=s.get("new_eval_pass"),predecessor_status=s.get("status"),reason="Require complete P7.5 and verified release; no GPU launched before that")
        time.sleep(20)
def main():
    assert not os.environ.get("CUDA_VISIBLE_DEVICES")
    lock=(P8/"logs/campaign.lock").open("a");fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    (P8/"logs/campaign.pid").write_text(str(os.getpid())+"\n")
    def stop(*args):raise KeyboardInterrupt("campaign termination requested")
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    try:
        wait_p75()
        assert read(P8/"reports/proxy_render_all.json").get("status")=="PASS"
        if not check_done(P8):
            run(P8,"prepare_jobs.py")
            run(P8,"preflight.py")
            run(P8,"controller.py")
        d8=check_done(P8);assert d8,"P8 did not complete a safe verified report; independent P9 inputs not frozen against a broken report"
        mark("PASS","P8_SEALED",delivered=d8["delivered"],status_p8=d8["status"])
        c=read(P9/"reports/coding_done.json")
        if c.get("status")!="PASS":run(P9,"coding_supervisor.py")
        if not check_done(P9):
            run(P9,"prepare_cvm_render.py")
            run(P9,"preflight.py")
            run(P9,"controller.py")
        d9=check_done(P9);assert d9,"P9 did not complete a safe verified report"
        mark("COMPLETE" if d8["status"]==d9["status"]=="COMPLETE" else "PARTIAL","FINISHED",p8=d8["delivered"],p9=d9["delivered"],all_gpus_released=True)
        return 0
    except BaseException as e:
        if CURRENT and CURRENT.poll() is None:
            # Only the direct owned stage process, with its own cleanup handler.
            CURRENT.send_signal(signal.SIGTERM);CURRENT.wait()
        mark("STOPPED" if isinstance(e,KeyboardInterrupt) else "BLOCKED","HANDOFF_ERROR",error=f"{type(e).__name__}: {e}",traceback=traceback.format_exc())
        return 1
if __name__=="__main__":raise SystemExit(main())
