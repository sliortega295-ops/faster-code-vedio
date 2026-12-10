"""Fail-closed local GPU inventory. Physical GPU 6 is permanently inadmissible."""
from common import *
import csv,io
ALLOWED=(0,1,2,3,4,5,7)
ALL=set(range(8))
def lines(raw):
    return [tuple(x.strip() for x in r) for r in csv.reader(io.StringIO(raw)) if r and any(x.strip() for x in r)]
def parse_snapshot(gpu,apps):
    gr=[]
    for row in lines(gpu):
        if len(row)!=4 or not row[0].isdigit() or not row[1].startswith("GPU-") or not row[2].isdigit() or not row[3].isdigit():raise ValueError("unreadable GPU inventory")
        i,u,m,util=int(row[0]),row[1],int(row[2]),int(row[3])
        if not 0<=util<=100:raise ValueError("invalid utilization")
        gr.append(dict(index=i,uuid=u,used_mib=m,util_pct=util))
    if len(gr)!=8 or {g["index"] for g in gr}!=ALL or len({g["uuid"] for g in gr})!=8:raise ValueError("incomplete physical inventory")
    gg={r["uuid"] for r in gr};ar=[]
    for row in lines(apps):
        if row==("No running processes found",):continue
        if len(row)!=3 or row[0] not in gg or not row[1].isdigit() or int(row[1])<=0:raise ValueError("unreadable compute-process inventory")
        ar.append(dict(uuid=row[0],pid=int(row[1]),used_mib=int(row[2]) if row[2].isdigit() else None))
    return {"at":now(),"gpus":sorted(gr,key=lambda x:x["index"]),"compute_apps":ar}
def snapshot():
    g=subprocess.check_output(["nvidia-smi","--query-gpu=index,uuid,memory.used,utilization.gpu","--format=csv,noheader,nounits"],text=True,timeout=8)
    a=subprocess.check_output(["nvidia-smi","--query-compute-apps=gpu_uuid,pid,used_gpu_memory","--format=csv,noheader,nounits"],text=True,timeout=8)
    return parse_snapshot(g,a)
def idle(s):
    occupied={a["uuid"] for a in s["compute_apps"]}
    return [r for r in s["gpus"] if r["index"] in ALLOWED and r["used_mib"]==0 and r["util_pct"]==0 and r["uuid"] not in occupied]
def confirmed_idle(card,delay=.6):
    assert card in ALLOWED
    a=snapshot();g={r["index"]:r for r in idle(a)}.get(card)
    if g is None:return None
    time.sleep(delay)
    b=snapshot();h={r["index"]:r for r in idle(b)}.get(card)
    return {"first":a,"second":b,"uuid":g["uuid"]} if h and h["uuid"]==g["uuid"] else None
def admit(card,allow_own=False):
    assert card in ALLOWED and os.environ.get("CUDA_VISIBLE_DEVICES")==str(card)
    s=snapshot()
    if card in {r["index"] for r in idle(s)}:return s
    if allow_own:
        g=next(r for r in s["gpus"] if r["index"]==card)
        apps=[a for a in s["compute_apps"] if a["uuid"]==g["uuid"]]
        if apps and all(a["pid"]==os.getpid() for a in apps):return s
    print(now(),"YIELD_BEFORE_CUDA",card,flush=True);raise SystemExit(75)
