"""Audited Qwen requests. A valid returned response is never resampled on merit."""
from common import *
from qwen_api import api
from coding_model import qwen_usage
import threading
MODEL="qwen/qwen3.8-27b"
def strict_json(s):
    s=s.rsplit("</think>",1)[-1].strip()
    if s.startswith("```"):s=s.split("\n",1)[1].rsplit("```",1)[0].strip()
    def pairs(x):
        out={}
        for k,v in x:
            if k in out:raise ValueError("duplicate JSON key "+k)
            out[k]=v
        return out
    return json.loads(s,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError("nonfinite "+x)))
def wait_service():
    if os.environ.get("P15_QWEN_ENDPOINT"):
        if Path(os.environ["P15_QWEN_ENDPOINT"]).exists() and Path("/proc",os.environ["P15_QWEN_PID"]).exists():return
        raise RuntimeError("owned P15 Qwen replica unavailable")
    raise RuntimeError("no stage-specific Qwen endpoint")
def request(messages,folder,*,schema=None,seed=42,phase="initial",temperature=1.0,raw=False,vision=False,low=False):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    p={"model":MODEL,"stream":False,"messages":messages,"seed":seed,"return_token_ids":True,
       "temperature":temperature,"top_p":.95,"top_k":20,"min_p":0.0,"presence_penalty":0.0,"repetition_penalty":1.0,
       "max_tokens":40000 if phase!="repair" else 30000,"reasoning_effort":"low" if low or phase=="repair" else "medium"}
    if schema is not None:p["structured_outputs"]={"json":schema,"disable_any_whitespace":True}
    if vision:
        p.pop("reasoning_effort",None);p.update(max_tokens=2048,temperature=0,chat_template_kwargs={"enable_thinking":False})
    digest=canonical(p);final=folder/"result.json"
    if final.exists():
        z=read(final);assert z["request_sha256"]==digest
        if z["status"]=="PASS":return (folder/"content.txt").read_text()
        if z["status"]=="MODEL_FAILURE":
            # A provider abort on lease interruption is not a model result.
            # Keep its receipt and retry only this unscored evaluation.
            r=load(z.get("receipt",""))
            if r.get("finish_reason")=="abort":
                final.rename(folder/("interrupted_result_"+str(time.time_ns())+".json"))
            else:raise ValueError(z["error"])
    attempt=len(list(folder.glob("attempt*")));transient=0
    while True:
        wait_service();attempt+=1;d=folder/f"attempt{attempt}";d.mkdir(exist_ok=True);write(d/"request.json",p)
        t=time.perf_counter();r={"status":"FAIL","phase":phase,"request_sha256":digest,"started_at":now(),"thinking_token_budget":None,"max_tokens":p["max_tokens"],"effort":p.get("reasoning_effort","nonthinking")}
        terminal=False;txt=""
        try:
            a=api(p,timeout=2000);write(d/"response.json",a)
            if a["http_status"]==200:
                b=a["body"];c=b["choices"][0];r["usage"]=qwen_usage(b);r["finish_reason"]=c.get("finish_reason")
                txt=c.get("message",{}).get("content") or ""
                # Successful API response with invalid/truncated content is a real model outcome.
                terminal=c.get("finish_reason")!="abort"
                if c.get("finish_reason")!="stop" or not txt:raise ValueError("model returned "+str(c.get("finish_reason"))+" / empty="+str(not txt))
                r["status"]="PASS";(d/"content.txt").write_text(txt);(folder/"content.txt").write_text(txt)
            elif a["http_status"] in (429,500,502,503,504):
                raise RuntimeError("transient HTTP "+str(a["http_status"]))
            else:
                terminal=True;raise ValueError("request HTTP "+str(a["http_status"])+": "+str(a["body"])[:300])
        except Exception as e:r["error"]=str(e)[:350]
        r.update(wall_seconds=time.perf_counter()-t,finished_at=now());write(d/"model_receipt.json",r)
        if r["status"]=="PASS":write(final,{"status":"PASS","request_sha256":digest,"receipt":str(d/"model_receipt.json")});return txt
        if terminal:
            write(final,{"status":"MODEL_FAILURE","request_sha256":digest,"error":r.get("error"),"receipt":str(d/"model_receipt.json")})
            raise ValueError(r.get("error","model failure"))
        transient+=1
        # A release due to a competing user is not a scientific sample. Persist attempt
        # bills and wait for the next owned service. Repeated live failures are explicit.
        if transient>=4:
            raise RuntimeError("six transient responses while service available; inspect receipts")
        time.sleep(min(30,5*transient))
def cost(folder):
    rows=[read(p) for p in Path(folder).rglob("model_receipt.json")] if Path(folder).is_dir() else []
    fields=("input_tokens","cached_input_tokens","output_tokens","reasoning_tokens")
    sums={k:sum(r.get("usage",{}).get(k) or 0 for r in rows) for k in fields}
    cov={k:sum(isinstance(r.get("usage",{}).get(k),(float,int)) for r in rows) for k in fields}
    return {"known_sums":sums,"coverage":cov,"calls":len(rows),"successful_calls":sum(r.get("status")=="PASS" for r in rows),"model_seconds_sum":sum(r.get("wall_seconds",0) for r in rows),"coding_tokens_known":sums["input_tokens"]+sums["output_tokens"]}
