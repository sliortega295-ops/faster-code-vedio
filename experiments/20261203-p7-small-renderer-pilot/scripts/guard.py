"""Strict stage-local admission, including a second sample after imports.
A lost admission is a retryable yield, never a failed model sample."""
from common import *
from gpu_helpers import snapshot,idle
def admit(card,phase,already_admitted=False):
    assert card!=6 and os.environ.get("CUDA_VISIBLE_DEVICES")==str(card)
    samples=[]
    for _ in range(5):
        s=snapshot();samples.append(s)
        g=next((g for g in s["gpus"] if g["index"]==card),None)
        if g is not None:
            if card in [r["index"] for r in idle(s)]:return s
            apps=[p for p in s["compute_apps"] if p["uuid"]==g["uuid"]]
            # Imports in some libraries create their own CUDA context; the first
            # check was strictly zero and there must be no external process.
            if already_admitted and apps and all(p["pid"]==os.getpid() for p in apps):
                write(X/"reports/admission"/f"{os.getpid()}_{phase}.json",{"status":"OWN_CONTEXT_AFTER_INITIAL_ZERO","card":card,"samples":samples,"at":now()})
                return s
            if apps and any(p["pid"]!=os.getpid() for p in apps):break
        time.sleep(1)
    write(X/"reports/admission"/f"{os.getpid()}_{phase}.json",{"status":"YIELDED","card":card,"samples":samples,"at":now()})
    print("P7_ADMISSION_YIELD",phase,card,samples[-1],flush=True)
    raise SystemExit(75)
